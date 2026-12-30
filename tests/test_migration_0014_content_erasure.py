"""Migration 0014: a message's content may be erased, once, with the reason and the time, and
nothing else about a message changes. And the application's role may not do it.

Ref: `docs/gate/J03_PLAN.md` §6, step 2. The guard is tested by SQL as the owner of the tables;
the privilege as the application's own role. A trigger's refusal is never counted as K06.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

ROOT = pathlib.Path(__file__).resolve().parents[1]
REVISION, BEFORE = "0014_content_erasure", "0013_willingness_statements"
SCRATCH = os.environ.get("TURAB_MIGRATION_0014_DB", "turab_m0014_scratch")
FROZEN = "only delivery_status may change"
BINDING = str(uuid.uuid4())
STORED = {"content_archived": True, "consent_binding_id": BINDING}

#: As `db/ops/erase_archived_content.py` erases.
MARK = ("jsonb_build_object('content_archived', false, 'content_erased_reason', "
        "CAST(:reason AS text), 'content_erased_at', now())")
ERASE = ("UPDATE turab.communication_messages SET body_text = NULL, media_ref = NULL, "
         f"metadata = metadata || {MARK} WHERE message_id = :m")


def _message(session, body="SECRET-0014", media="media://0014", meta=None):
    thread = session.execute(text(
        "INSERT INTO turab.communication_threads (channel) VALUES ('PHONE') "
        "RETURNING thread_id")).scalar_one()
    return session.execute(text("""
        INSERT INTO turab.communication_messages (thread_id, direction, body_text, media_ref,
                                                  occurred_at, delivery_status, metadata)
        VALUES (:t, 'OUTBOUND', :b, :r, now(), 'SENT', CAST(:meta AS jsonb))
        RETURNING message_id"""), {"t": thread, "b": body, "r": media,
                                   "meta": json.dumps(STORED if meta is None else meta)}
                           ).scalar_one()


def _row(session, message):
    return dict(session.execute(text("SELECT * FROM turab.communication_messages "
                                     "WHERE message_id = :m"), {"m": message}).mappings().one())


def _refused(session, sql, match, **p):
    savepoint = session.begin_nested()
    with pytest.raises(DBAPIError, match=match):
        session.execute(text(sql), p)
    savepoint.rollback()


@pytest.mark.parametrize("reason", ["PERIOD_ENDED", "CONSENT_REVOKED"])
@pytest.mark.parametrize("body, media", [("x", "media://x"), ("x", None), (None, "media://x")])
def test_the_content_is_erased_with_its_reason_and_time(session, reason, body, media):
    message = _message(session, body, media)
    before = _row(session, message)
    session.execute(text(ERASE), {"m": message, "reason": reason})
    after = _row(session, message)
    now = session.execute(text("SELECT to_jsonb(now())")).scalar_one()
    assert after == before | {"body_text": None, "media_ref": None, "metadata": {
        "content_archived": False, "consent_binding_id": BINDING,
        "content_erased_reason": reason, "content_erased_at": now}}


@pytest.mark.parametrize("wrong", [
    "body_text = NULL, media_ref = NULL",                                     # no mark at all
    f"body_text = NULL, metadata = metadata || {MARK}",                       # the media stays
    f"body_text = 'other', media_ref = NULL, metadata = metadata || {MARK}",
    f"metadata = metadata || {MARK}",                                         # marked, not erased
    f"body_text = NULL, media_ref = NULL, metadata = {MARK}",                 # the consent lost
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK} || '{{\"x\": 1}}'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK} - 'content_erased_at'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK} - 'content_erased_reason'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK} "
    "|| '{\"content_archived\": true}'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK} "
    "|| '{\"content_erased_at\": \"2020-01-01\"}'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK}, "
    "delivery_status = 'READ'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK}, message_type = 'IMAGE'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK}, "
    "created_at = created_at - interval '1 day'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK}, direction = 'INBOUND'",
    f"body_text = NULL, media_ref = NULL, metadata = metadata || {MARK}, "
    "occurred_at = occurred_at - interval '1 day'",
])
def test_anything_but_that_erasure_is_refused(session, wrong):
    _refused(session, f"UPDATE turab.communication_messages SET {wrong} WHERE message_id = :m",
             FROZEN, m=_message(session), **({"reason": "PERIOD_ENDED"} if MARK in wrong else {}))


@pytest.mark.parametrize("with_it", [
    "message_id = gen_random_uuid()", "external_message_ref = 'wamid.other'",
    "external_message_ref = NULL, provider = NULL", "sent_by_account_id = :account",
    "thread_id = (SELECT thread_id FROM turab.communication_threads WHERE thread_id <> "
    "communication_messages.thread_id LIMIT 1)"])
def test_the_erasure_of_a_providers_message_changes_nothing_that_names_it(session, ids, with_it):
    _message(session)                                       # another thread, to be moved to
    thread = session.execute(text(
        "INSERT INTO turab.communication_threads (channel, external_thread_ref) "
        "VALUES ('WHATSAPP', :r) RETURNING thread_id"), {"r": f"m0014:{uuid.uuid4().hex}"}
        ).scalar_one()
    message = session.execute(text("""
        INSERT INTO turab.communication_messages (thread_id, provider, external_message_ref,
                                                  direction, body_text, occurred_at, metadata)
        VALUES (:t, 'whatsapp', :r, 'INBOUND', 'x', now(), CAST(:m AS jsonb))
        RETURNING message_id"""), {"t": thread, "r": f"wamid.{uuid.uuid4().hex}",
                                   "m": json.dumps(STORED)}).scalar_one()
    params = {"account": ids.ACC_OPERATOR} if ":account" in with_it else {}
    _refused(session, ERASE.replace("SET ", f"SET {with_it}, ", 1), FROZEN, m=message,
             reason="PERIOD_ENDED", **params)
    session.execute(text(ERASE), {"m": message, "reason": "PERIOD_ENDED"})


def test_a_message_without_a_provider_gains_none_by_its_erasure(session):
    _refused(session, ERASE.replace("SET ", "SET provider = 'whatsapp', ", 1), FROZEN,
             m=_message(session), reason="PERIOD_ENDED")


@pytest.mark.parametrize("reason", ["", "OTHER", "period_ended", None])
def test_only_the_two_reasons_are_accepted(session, reason):
    _refused(session, ERASE, FROZEN, m=_message(session), reason=reason)


def test_what_was_erased_is_not_erased_again_and_never_comes_back(session):
    message = _message(session)
    session.execute(text(ERASE), {"m": message, "reason": "CONSENT_REVOKED"})
    _refused(session, ERASE, FROZEN, m=message, reason="PERIOD_ENDED")
    for back in ("body_text = 'SECRET-0014'", "media_ref = 'media://0014'",
                 f"metadata = CAST('{json.dumps(STORED)}' AS jsonb)",
                 "body_text = 'SECRET-0014', media_ref = 'media://0014', "
                 f"metadata = CAST('{json.dumps(STORED)}' AS jsonb)"):
        _refused(session, f"UPDATE turab.communication_messages SET {back} WHERE message_id = :m",
                 FROZEN, m=message)


def test_a_message_that_had_no_content_is_not_marked_erased(session):
    message = _message(session, None, None, {"content_archived": False})
    _refused(session, ERASE, FROZEN, m=message, reason="PERIOD_ENDED")


def test_a_status_still_advances_after_an_erasure_and_never_goes_back(session):
    message = _message(session)
    session.execute(text(ERASE), {"m": message, "reason": "PERIOD_ENDED"})
    move = ("UPDATE turab.communication_messages SET delivery_status = "
            "CAST(:s AS turab.delivery_status) WHERE message_id = :m")
    session.execute(text(move), {"m": message, "s": "READ"})
    assert _row(session, message)["delivery_status"] == "READ"
    _refused(session, move, "delivery_status READ -> SENT refused", m=message, s="SENT")


def test_an_erased_message_is_still_not_deleted(session):
    message = _message(session)
    session.execute(text(ERASE), {"m": message, "reason": "PERIOD_ENDED"})
    _refused(session, "DELETE FROM turab.communication_messages WHERE message_id = :m",
             "DELETE refused", m=message)


# --- the privilege ---------------------------------------------------------------------------

def test_the_applications_role_is_refused_the_erasure_by_privilege(session, app_engine):
    """`permission denied`, before the guard is asked: SQLSTATE 42501."""
    with app_engine.connect() as c:
        for column in ("body_text = NULL", "media_ref = NULL", "metadata = '{}'",
                       "message_type = 'IMAGE'"):
            with pytest.raises(DBAPIError) as refused:
                c.execute(text(f"UPDATE turab.communication_messages SET {column}"))
            assert refused.value.orig.sqlstate == "42501", column
            c.rollback()
        c.execute(text("UPDATE turab.communication_messages SET delivery_status = "
                       "delivery_status WHERE false"))
        c.execute(text("SELECT 1 FROM turab.communication_messages LIMIT 1 FOR UPDATE"))
        c.rollback()


# --- the downgrade ---------------------------------------------------------------------------

ENV = {"PGHOST": os.environ.get("PGHOST", "127.0.0.1"),
       "PGUSER": os.environ.get("PGUSER", "turab"),
       "PGPASSWORD": os.environ.get("PGPASSWORD", "turab")}
URL = f"postgresql+psycopg://{ENV['PGUSER']}:{ENV['PGPASSWORD']}@{ENV['PGHOST']}/{SCRATCH}"


def _alembic(*args):
    return subprocess.run([str(ROOT / ".venv" / "bin" / "alembic"), *args], cwd=ROOT,
                          capture_output=True, text=True,
                          env={**os.environ, **ENV, "TURAB_DATABASE_URL": URL})


@pytest.fixture(scope="module")
def scratch():
    built = subprocess.run(
        [str(ROOT / "db" / "dev" / "reset_db.sh"), "--fixtures"], capture_output=True, text=True,
        env={**os.environ, **ENV, "TURAB_RESET_REVISION": REVISION, "PGDATABASE": SCRATCH,
             "PATH": f"{ROOT / '.venv' / 'bin'}:{os.environ['PATH']}"})
    assert built.returncode == 0, built.stdout + built.stderr
    engine = create_engine(URL, future=True)
    yield engine
    engine.dispose()
    subprocess.run(["dropdb", "-h", ENV["PGHOST"], "-U", ENV["PGUSER"], "--if-exists", SCRATCH],
                   env={**os.environ, **ENV}, check=False)


def _guard(c):
    return c.execute(text("SELECT prosrc FROM pg_proc WHERE oid = "
                          "'turab.guard_communication_message'::regproc")).scalar_one()


def test_the_downgrade_restores_0008s_guard_and_is_refused_once_anything_was_erased(scratch):
    from importlib import util

    spec = util.spec_from_file_location(
        "m0008", ROOT / "db" / "migrations" / "versions" / "0008_communication_records.py")
    m0008 = util.module_from_spec(spec)
    spec.loader.exec_module(m0008)
    down = _alembic("downgrade", BEFORE)
    assert down.returncode == 0, down.stderr
    [first] = [s for s in m0008.UPGRADE if s.startswith("CREATE FUNCTION turab.guard_communication_message")]
    with scratch.connect() as c:
        assert _guard(c) == first.split("$$")[1]
    assert _alembic("upgrade", REVISION).returncode == 0
    with scratch.begin() as c:
        message = _message(c)
        c.execute(text(ERASE), {"m": message, "reason": "PERIOD_ENDED"})
        ours = _guard(c)
    refused = _alembic("downgrade", BEFORE)
    assert refused.returncode != 0
    assert "0014 downgrade refused: 1 message(s) erased" in refused.stderr
    with scratch.connect() as c:
        assert _guard(c) == ours
        assert c.execute(text("SELECT version_num FROM public.alembic_version")
                         ).scalar_one() == REVISION
