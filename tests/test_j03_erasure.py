"""J03, `docs/gate/J03_PLAN.md` §6, step 3: the operator's command erases what is due, and
nothing else.

`db/ops/erase_archived_content.py` runs as the owner of the tables, here in this process but for
the tests of its own start. A message's age is written with it, by SQL: no command can. Every
test first runs the command once, so that what other tests left behind is not counted.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import threading
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.test_j03_reading import _binding, _summary_on  # noqa: F401
from tests.test_slice4_step7 import _all, _exec, _one
from tests.test_slice7_step2 import (  # noqa: F401
    _archive_consent, _headers, _message, _new_thread, _ok, _party, _stored,
    _wait_until_blocked, client, sink)
from turab.services import idempotency, retention

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMMAND = ROOT / "db" / "ops" / "erase_archived_content.py"
YEAR = "interval '8760 hours'"


@pytest.fixture
def command(monkeypatch, database_url):
    spec = importlib.util.spec_from_file_location("erase_archived_content", COMMAND)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setenv("TURAB_DATABASE_URL", database_url)
    assert module.main([]) == 0
    return module


@pytest.fixture
def run(command, capsys):
    """(exit status, {what: how many}) of one run."""
    capsys.readouterr()

    def go(*args):
        status = command.main(list(args))
        said = capsys.readouterr()
        assert said.err == ""
        return status, {k: int(v) for k, v in (
            line.rsplit(" ", 1) for line in said.out.splitlines() if "rule" not in line)}
    return go


@pytest.fixture
def talk(client, engine, ids):  # noqa: F811
    party = _party(engine)
    thread = _new_thread(client, ids, engine, party=party)
    return party, thread, _archive_consent(engine, party, thread)


def _secret():
    return f"SECRET-J03-{uuid.uuid4().hex}"


def _held(engine, thread, body, age="interval '0'", media=None):
    return _one(engine, f"""
        INSERT INTO turab.communication_messages
               (thread_id, direction, body_text, media_ref, occurred_at, created_at, metadata)
        VALUES (:t, 'OUTBOUND', :b, :r, now(), now() - ({age}), CAST(:m AS jsonb))
        RETURNING message_id""", t=thread, b=body, r=media, m=json.dumps(
            {"content_archived": True, "consent_binding_id": _binding(engine, thread)}))


def _revoke(engine, consent, ago="interval '0'"):
    _exec(engine, f"""UPDATE turab.consent_grants SET status = 'REVOKED',
                             granted_at = LEAST(granted_at, now() - ({ago})),
                             revoked_at = now() - ({ago}) WHERE consent_id = :c""", c=consent)


def _content(engine, message):
    row = _stored(engine, message)
    return row["body_text"], row["media_ref"], row["metadata"].get("content_erased_reason")


NOTHING = {"erased CONSENT_REVOKED": 0, "erased PERIOD_ENDED": 0, "expired replay records": 0}
FINE = {"overdue CONSENT_REVOKED": 0, "overdue PERIOD_ENDED": 0, "overdue replay records": 0}


# --- what is due ------------------------------------------------------------------------------

def test_it_erases_what_is_past_its_period_and_nothing_a_second_younger(engine, ids, talk, run):
    _, thread, _ = talk
    old = _held(engine, thread, "x", f"{YEAR} + interval '1 second'", "media://x")
    young = _held(engine, thread, "y", f"{YEAR} - interval '1 minute'", "media://y")
    assert run() == (0, NOTHING | {"erased PERIOD_ENDED": 1})
    assert _content(engine, old) == (None, None, "PERIOD_ENDED")
    assert _content(engine, young) == ("y", "media://y", None)


def test_it_erases_what_a_revoked_consent_covered_and_not_what_another_covers(
        client, engine, ids, talk, run):  # noqa: F811
    party, thread, consent = talk
    old = _held(engine, thread, "x")
    other_thread = _new_thread(client, ids, engine, party=party)
    _archive_consent(engine, party, other_thread)
    beside = _held(engine, other_thread, "beside")
    _revoke(engine, consent)
    _archive_consent(engine, party, thread)
    new = _held(engine, thread, "new")
    assert run() == (0, NOTHING | {"erased CONSENT_REVOKED": 1})
    assert _content(engine, old) == (None, None, "CONSENT_REVOKED")
    assert (_content(engine, new)[0], _content(engine, beside)[0]) == ("new", "beside")


def test_a_revoked_binding_is_enough(engine, talk, run):
    _, thread, _ = talk
    message = _held(engine, thread, "x")
    _exec(engine, "UPDATE turab.resource_consent_bindings SET revoked_at = now() "
                  "WHERE thread_id = :t", t=thread)
    assert run() == (0, NOTHING | {"erased CONSENT_REVOKED": 1})
    assert _content(engine, message)[2] == "CONSENT_REVOKED"


def test_a_second_run_does_nothing(engine, talk, run):
    _, thread, consent = talk
    message = _held(engine, thread, "x")
    _revoke(engine, consent)
    run()
    before = _stored(engine, message)
    audits = "SELECT count(*) FROM turab.audit_log WHERE entity_id = :m"
    assert _one(engine, audits, m=message) == 1
    assert run() == (0, NOTHING)
    assert _stored(engine, message) == before and _one(engine, audits, m=message) == 1


def test_what_is_due_is_what_nobody_may_read(engine, talk):
    """The two rules are each other's complement for content under a named consent, so that
    nothing hidden is kept and nothing shown is erased."""
    _, thread, consent = talk
    messages = [_held(engine, thread, "x", age) for age in (
        "interval '0'", f"{YEAR} - interval '1 minute'", f"{YEAR} + interval '1 second'")]
    states = []
    for _ in range(2):
        readable = {r["message_id"] for r in _all(engine, f"""
            SELECT m.message_id FROM turab.communication_messages m
             WHERE m.message_id = ANY(:ids) AND {retention.READABLE}""", ids=messages)}
        due = {r["message_id"] for r in _all(engine, retention.DUE)} & set(messages)
        assert readable | due == set(messages) and not readable & due
        states.append(len(due))
        _revoke(engine, consent)
    assert states == [1, 3]


# --- what a run leaves -------------------------------------------------------------------------

def test_each_erasure_is_audited_without_the_content(engine, talk, run):
    _, thread, consent = talk
    secret = _secret()
    message = _held(engine, thread, secret, media="media://" + secret)
    _revoke(engine, consent)
    run()
    [row] = _all(engine, "SELECT * FROM turab.audit_log WHERE entity_id = :m", m=message)
    assert (row["entity_table"], row["action"], row["actor_account_id"]) == (
        "communication_messages", "UPDATE", None)
    assert row["context"]["operation"] == "erase_archived_content"
    assert row["context"]["retention_rule"] == retention.VERSION
    assert row["old_row"]["metadata"]["content_archived"] is True
    assert row["new_row"]["metadata"]["content_erased_reason"] == "CONSENT_REVOKED"
    assert secret not in json.dumps([row["old_row"], row["new_row"], row["context"]])


def test_the_content_and_its_digest_are_nowhere_afterwards(  # noqa: F811
        client, engine, ids, talk, command, database_url, capfd):
    """The whole database is dumped before and after, and searched."""
    _, thread, consent = talk
    secret, key = _secret(), str(uuid.uuid4())
    body = {"direction": "OUTBOUND", "occurred_at": "2026-10-25T10:00:00Z", "body_text": secret,
            "media_ref": "media://" + secret}
    _ok(_message(client, thread, body, ids.ACC_OPERATOR, key))
    digest = _one(engine, "SELECT request_hash FROM turab.idempotency_records "
                          "WHERE idempotency_key = :k", k=key)

    def dump():
        done = subprocess.run(["pg_dump", "--data-only", database_url.replace("+psycopg", "")],
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done.stdout

    before = dump()
    assert before.count(secret) == 2 and digest in before
    _revoke(engine, consent)
    _exec(engine, "UPDATE turab.idempotency_records SET created_at = now() - interval '2 days', "
                  "expires_at = now() - interval '1 second' WHERE idempotency_key = :k", k=key)
    capfd.readouterr()
    assert command.main([]) == 0
    after, said = dump(), capfd.readouterr()
    assert secret not in after and digest not in after
    assert secret not in said.out + said.err


def test_expired_replay_records_go_and_live_ones_still_replay(client, engine, ids, talk, run):  # noqa: F811
    _, thread, _ = talk
    keys = [str(uuid.uuid4()) for _ in range(2)]
    body = {"direction": "OUTBOUND", "occurred_at": "2026-10-25T10:00:00Z"}
    first = [_ok(_message(client, thread, body, ids.ACC_OPERATOR, k)) for k in keys]
    _exec(engine, "UPDATE turab.idempotency_records SET created_at = now() - interval '2 days', "
                  "expires_at = now() WHERE idempotency_key = :k", k=keys[0])
    assert run() == (0, NOTHING | {"expired replay records": 1})
    left = {r["idempotency_key"] for r in _all(
        engine, "SELECT idempotency_key FROM turab.idempotency_records "
                "WHERE idempotency_key = ANY(:k)", k=keys)}
    assert left == {keys[1]}
    assert _ok(_message(client, thread, body, ids.ACC_OPERATOR, keys[1])) == first[1]
    assert idempotency.DEFAULT_TTL == dt.timedelta(hours=24), "what `expired` means"


def test_what_it_prints_is_counts_alone(engine, talk, command, capsys):
    capsys.readouterr()
    assert command.main([]) == 0
    assert capsys.readouterr().out == (
        "rule retention-0.1.0\nerased CONSENT_REVOKED 0\nerased PERIOD_ENDED 0\n"
        "expired replay records 0\n")


def test_the_dead_rows_are_vacuumed(engine, talk, run):
    """PostgreSQL 16, §25.1.2: an UPDATE "does not immediately remove the old version of the row"."""
    _, thread, consent = talk
    _held(engine, thread, "x")
    _revoke(engine, consent)
    sql = ("SELECT relname, last_vacuum FROM pg_stat_user_tables WHERE relname IN "
           "('communication_messages', 'idempotency_records') ORDER BY relname")
    before = {r["relname"]: r["last_vacuum"] for r in _all(engine, sql)}
    run()
    for _ in range(50):
        after = {r["relname"]: r["last_vacuum"] for r in _all(engine, sql)}
        if all(after[t] != before[t] for t in after):
            break
        threading.Event().wait(0.1)
    assert len(after) == 2 and all(after[t] and after[t] != before[t] for t in after)


# --- the check --------------------------------------------------------------------------------

@pytest.mark.parametrize("late, count", [
    ("interval '10 days' + interval '1 minute'", 1), ("interval '10 days' - interval '1 minute'", 0)])
def test_the_check_fails_ten_days_after_a_revocation_and_passes_after_a_run(
        engine, talk, run, late, count):
    _, thread, consent = talk
    message = _held(engine, thread, "x")
    _revoke(engine, consent, late)
    assert run("--check") == (count, FINE | {"overdue CONSENT_REVOKED": count})
    assert _content(engine, message)[0] == "x", "the check changes nothing"
    assert run()[1]["erased CONSENT_REVOKED"] == 1
    assert run("--check") == (0, FINE)


@pytest.mark.parametrize("late, count", [
    ("interval '1 day' + interval '1 minute'", 1), ("interval '1 day' - interval '1 minute'", 0)])
def test_the_check_fails_a_day_after_a_period_ended(engine, talk, run, late, count):
    """The command is run daily: `retention.RUN_EVERY`."""
    _, thread, consent = talk
    _held(engine, thread, "x", f"{YEAR} + {late}")
    assert run("--check") == (count, FINE | {"overdue PERIOD_ENDED": count})
    _revoke(engine, consent)
    status, said = run("--check")
    assert (status, sum(said.values())) == (count, count), "a revocation gives no more time"


def test_the_check_fails_a_day_after_a_replay_record_expired(client, engine, ids, talk, run):  # noqa: F811
    _, thread, _ = talk
    key = str(uuid.uuid4())
    _ok(_message(client, thread, {"direction": "OUTBOUND", "occurred_at": "2026-10-25T10:00:00Z"},
                 ids.ACC_OPERATOR, key))
    for late, count in (("23 hours", 0), ("25 hours", 1)):
        _exec(engine, "UPDATE turab.idempotency_records SET created_at = now() - interval "
                      f"'3 days', expires_at = now() - interval '{late}' "
                      "WHERE idempotency_key = :k", k=key)
        assert run("--check") == (count, FINE | {"overdue replay records": count})


# --- at the same moment -----------------------------------------------------------------------

def test_a_revocation_not_yet_committed_is_left_for_the_next_run(engine, talk, run):
    _, thread, consent = talk
    message = _held(engine, thread, "x")
    with Session(bind=engine) as other:
        other.execute(text("UPDATE turab.consent_grants SET status = 'REVOKED', "
                           "revoked_at = now() WHERE consent_id = :c"), {"c": consent})
        assert run() == (0, NOTHING)
        other.commit()
    assert run()[1]["erased CONSENT_REVOKED"] == 1
    assert _content(engine, message)[0] is None


def _beside(engine, holder, command):
    """The command, started while `holder` holds a message; it must wait."""
    pid = holder.execute(text("SELECT pg_backend_pid()")).scalar_one()
    out = {}
    thread = threading.Thread(target=lambda: out.setdefault("status", command.main([])))
    thread.start()
    assert _wait_until_blocked(engine, pid, thread), "it waits for the message"
    return thread, out


def test_a_delivery_status_arriving_meanwhile_is_waited_for_and_kept(engine, talk, command):
    _, thread, consent = talk
    message = _held(engine, thread, "x")
    _revoke(engine, consent)
    with Session(bind=engine) as holder:
        holder.execute(text("UPDATE turab.communication_messages SET delivery_status = 'READ' "
                            "WHERE message_id = :m"), {"m": message})
        running, out = _beside(engine, holder, command)
        holder.commit()
        running.join(20)
    assert out == {"status": 0}
    row = _stored(engine, message)
    assert (row["body_text"], row["delivery_status"]) == (None, "READ")


def test_two_runs_at_once_erase_and_audit_once(engine, talk, command):
    _, thread, consent = talk
    message = _held(engine, thread, "x")
    _revoke(engine, consent)
    with Session(bind=engine) as holder:
        holder.execute(text("SELECT 1 FROM turab.communication_messages WHERE message_id = :m "
                            "FOR UPDATE"), {"m": message})
        first, one = _beside(engine, holder, command)
        two = {}
        second = threading.Thread(target=lambda: two.setdefault("status", command.main([])))
        second.start()
        for _ in range(1000):                    # both have found it due, and both wait
            if _one(engine, "SELECT count(*) FROM pg_stat_activity WHERE datname = "
                            "current_database() AND wait_event_type = 'Lock'") == 2:
                break
            threading.Event().wait(0.02)
        else:
            pytest.fail("the second run does not wait")
        holder.commit()
        first.join(20), second.join(20)
    assert (one, two) == ({"status": 0}, {"status": 0})
    assert _one(engine, "SELECT count(*) FROM turab.audit_log WHERE entity_id = :m", m=message) == 1


# --- who may run it ----------------------------------------------------------------------------

def _start(url, *args):
    env = {k: v for k, v in os.environ.items() if k != "TURAB_DATABASE_URL"}
    return subprocess.run([sys.executable, str(COMMAND), *args], cwd=ROOT, capture_output=True,
                          text=True, env=env | ({"TURAB_DATABASE_URL": url} if url else {}))


def test_the_applications_role_cannot_run_it(engine, talk, command, app_database_url):
    _, thread, consent = talk
    message = _held(engine, thread, "x")
    _revoke(engine, consent)
    done = _start(app_database_url)
    assert (done.returncode, done.stdout) == (2, "")
    assert done.stderr == "refused, nothing erased: the database answered 42501\n"
    assert _content(engine, message)[0] == "x"


@pytest.mark.parametrize("url, said", [
    (None, "refused: TURAB_DATABASE_URL is not set; give the owner's\n"),
    ("postgresql+psycopg://nobody:hidden@127.0.0.1:1/none",
     "refused, nothing erased: the database answered no connection\n")])
def test_a_refusal_names_no_address(url, said):
    done = _start(url)
    assert (done.returncode, done.stdout, done.stderr) == (2, "", said)


def test_it_runs_as_the_owner_from_the_command_line(database_url):
    for args in ([], ["--check"]):
        done = _start(database_url, *args)
        assert (done.returncode, done.stderr) == (0, "")
        assert done.stdout.startswith("rule retention-0.1.0\n")
