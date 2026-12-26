"""Migration 0009: the external-lead workflow's attempts, transitions and codes.

Ref: `docs/gate/SLICE_8_PLAN.md` §5A.1 to §5A.3, §6.6 (the tests of `0009`'s
consequences); the text approved in the review of `5054bd0`; step 1,
authorized under the delegation of 2026-12-18 (plan revision 12).

The trigger is the second layer: these tests write by SQL, past the service
(`tests/test_slice8_step1.py` is the first). A scratch database,
`turab_migration_0009_test`, carries what only a migration run shows: the
pre-check, and the downgrade refused with data.

Not K06 (EN-02): the application role is a superuser that owns every table.
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import pathlib
import re
import subprocess
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

ROOT = pathlib.Path(__file__).resolve().parents[1]
DRAFT = ROOT / "docs" / "gate" / "drafts" / "0009_external_lead_workflow.DRAFT.py"
MIGRATION = ROOT / "db" / "migrations" / "versions" / "0009_external_lead_workflow.py"
APPROVED_SHA256 = "8fe94b9fb3340a0def238612ba8730c3dfa3066ff8e98ac23b8cfa726d39f146"
REVISION, PREVIOUS = "0009_external_lead_workflow", "0008_communication_records"
STATUSES = ("DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED", "CONSENT_PENDING",
            "CONSENTED", "PENDING_INFO", "CONVERTED", "DECLINED", "CLOSED")


def _load(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _normal(sql: str) -> str:
    return re.sub(r"\s+", " ", sql).strip()


# ======================================================================================
# The text: the migration executes the approved draft
# ======================================================================================

def test_the_approved_draft_is_the_one_reviewed():
    """The review of 5054bd0 approved the draft by its content; a change to it
    would make the comparison below compare against another text."""
    assert hashlib.sha256(DRAFT.read_bytes()).hexdigest() == APPROVED_SHA256


def test_the_migration_executes_the_approved_text():
    """`UPGRADE` and `DOWNGRADE` are the draft's, statement by statement, in
    their order; so are the codes and the transition table they are built
    from. Below its docstring, the file is the draft's code byte for byte."""
    draft, applied = _load(DRAFT, "draft_0009"), _load(MIGRATION, "applied_0009")
    assert [_normal(s) for s in applied.UPGRADE] == [_normal(s) for s in draft.UPGRADE]
    assert [_normal(s) for s in applied.DOWNGRADE] == [_normal(s) for s in draft.DOWNGRADE]
    assert applied.LEAD_CODES == draft.LEAD_CODES and applied.TRANSITIONS == draft.TRANSITIONS
    code = lambda p: p.read_text(encoding="utf-8").split("from __future__ import annotations", 1)[1]
    assert code(MIGRATION) == code(DRAFT)
    assert (applied.revision, applied.down_revision) == (REVISION, PREVIOUS)


# ======================================================================================
# Fixtures: rows written by SQL in a rolled-back session
# ======================================================================================

def _source(session) -> uuid.UUID:
    return session.execute(text("""INSERT INTO turab.sources (kind, title, raw_text)
                                   VALUES ('FACEBOOK_POST', 'post', 'synthetic raw text 0009')
                                   RETURNING source_id""")).scalar_one()


def _request(session, party) -> uuid.UUID:
    return session.execute(text("""INSERT INTO turab.requests (party_id, transaction_intent,
                                          intent, management_mode, claim_status)
                                   VALUES (:p, 'BUY', 'EXPLORING', 'ASSISTED', 'UNCLAIMED')
                                   RETURNING request_id"""), {"p": party}).scalar_one()


def _party(session) -> uuid.UUID:
    return session.execute(text("INSERT INTO turab.parties (kind) VALUES ('PERSON') "
                                "RETURNING party_id")).scalar_one()


def _lead(session, ids, status="DISCOVERED", party=None) -> uuid.UUID:
    party = party or (ids.AMINA if status in ("CONSENTED", "PENDING_INFO", "CONVERTED") else None)
    reason = "LEAD_DUPLICATE" if status in ("DECLINED", "CLOSED") else None
    request = _request(session, party) if status == "CONVERTED" else None
    return session.execute(
        text("""INSERT INTO turab.external_leads (lead_kind, source_id, status, party_id,
                       close_reason_code, converted_request_id, raw_payload)
                VALUES ('REQUEST', :s, CAST(:st AS turab.external_lead_status), :p, :r, :q,
                        '{"m": "synthetic payload 0009"}')
                RETURNING external_lead_id"""),
        {"s": _source(session), "st": status, "p": party, "r": reason, "q": request}
    ).scalar_one()


def _refused(session, sql, params, match):
    nested = session.begin_nested()
    with pytest.raises(DBAPIError, match=match):
        session.execute(text(sql), params)
    nested.rollback()


def _attempt_sql(**over):
    values = {"channel": "'PHONE'", "outcome": "'LEAD_NO_ANSWER'",
              "occurred": "now() - interval '1 minute'", "recorded": None}
    values.update(over)
    cols = "external_lead_id, channel, outcome_code, occurred_at, operator_account_id"
    vals = f":l, {values['channel']}, {values['outcome']}, {values['occurred']}, :a"
    if values["recorded"]:
        cols, vals = cols + ", recorded_at", vals + f", {values['recorded']}"
    return f"INSERT INTO turab.external_lead_contact_attempts ({cols}) VALUES ({vals}) RETURNING attempt_id"


# ======================================================================================
# A. The eight codes
# ======================================================================================

def test_a_the_eight_codes_are_in_their_categories(session):
    rows = dict(session.execute(text("SELECT code, category FROM turab.reason_codes "
                                     "WHERE code LIKE 'LEAD\\_%'")).all())
    applied = _load(MIGRATION, "applied_0009_codes")
    assert rows == {code: category for code, category, *_ in applied.LEAD_CODES}
    assert sorted(rows.values()) == ["LEAD_CLOSURE"] * 4 + ["LEAD_CONTACT"] * 4


# ======================================================================================
# B. The attempts record
# ======================================================================================

def test_b_recorded_at_is_the_servers_clock_whatever_is_supplied(session, ids):
    """M13: an explicit recorded_at in the INSERT does not survive."""
    lead = _lead(session, ids)
    attempt = session.execute(text(_attempt_sql(recorded="'2001-01-01T00:00:00Z'")),
                              {"l": lead, "a": ids.ACC_OPERATOR}).scalar_one()
    recorded, now = session.execute(text(
        "SELECT recorded_at, clock_timestamp() FROM turab.external_lead_contact_attempts "
        "WHERE attempt_id = :a"), {"a": attempt}).one()
    assert recorded.year != 2001 and recorded <= now


@pytest.mark.parametrize("recorded", [None, "'2099-01-01T00:00:00Z'"], ids=["none", "2099"])
def test_b_a_future_occurrence_is_refused_whatever_recorded_at_says(session, ids, recorded):
    lead = _lead(session, ids)
    _refused(session, _attempt_sql(occurred="now() + interval '1 hour'", recorded=recorded),
             {"l": lead, "a": ids.ACC_OPERATOR}, "ck_lead_attempt_not_future")


@pytest.mark.parametrize("which", ["a LEAD_CLOSURE code", "a code of another category"])
def test_b_the_outcome_must_be_a_lead_contact_code(session, ids, which):
    code = "LEAD_DUPLICATE" if which == "a LEAD_CLOSURE code" else session.execute(text(
        "SELECT code FROM turab.reason_codes WHERE category NOT LIKE 'LEAD\\_%' "
        "ORDER BY code LIMIT 1")).scalar_one()
    lead = _lead(session, ids)
    _refused(session, _attempt_sql(outcome=f"'{code}'"), {"l": lead, "a": ids.ACC_OPERATOR},
             "is not a LEAD_CONTACT code")


@pytest.mark.parametrize("statement", [
    "UPDATE turab.external_lead_contact_attempts SET channel = 'SMS' WHERE attempt_id = :t",
    "DELETE FROM turab.external_lead_contact_attempts WHERE attempt_id = :t",
], ids=["update", "delete"])
def test_b_an_attempt_cannot_be_changed_or_deleted(session, ids, statement):
    lead = _lead(session, ids)
    attempt = session.execute(text(_attempt_sql()), {"l": lead, "a": ids.ACC_OPERATOR}).scalar_one()
    _refused(session, statement, {"t": attempt}, "append-only")


def test_b_an_attempt_is_audited_whole_on_insert(session, ids):
    lead = _lead(session, ids)
    attempt = session.execute(text(_attempt_sql()), {"l": lead, "a": ids.ACC_OPERATOR}).scalar_one()
    action, row = session.execute(text(
        "SELECT action, new_row FROM turab.audit_log WHERE entity_table = "
        "'external_lead_contact_attempts' AND entity_id = :a"), {"a": attempt}).one()
    assert action == "INSERT" and row["attempt_id"] == str(attempt)


def test_b_the_table_holds_no_free_text(session):
    """Q-A4: the audit copies the whole row, so the row holds no text a
    contact could put there."""
    columns = dict(session.execute(text(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'turab' AND table_name = 'external_lead_contact_attempts'")).all())
    assert columns == {"attempt_id": "uuid", "external_lead_id": "uuid",
                       "channel": "USER-DEFINED", "outcome_code": "text",
                       "occurred_at": "timestamp with time zone",
                       "operator_account_id": "uuid", "recorded_at": "timestamp with time zone"}
    keys = dict(session.execute(text(
        "SELECT c.relname, k.confdeltype FROM pg_constraint k JOIN pg_class c "
        "ON c.oid = k.confrelid WHERE k.conrelid = "
        "'turab.external_lead_contact_attempts'::regclass AND k.contype = 'f'")).all())
    # 'r' RESTRICT on the lead and the account; 'a' NO ACTION on the code.
    assert keys == {"external_leads": "r", "user_accounts": "r", "reason_codes": "a"}


def test_b_the_attempts_are_indexed_by_lead_then_time(session):
    """The index the attempts list reads (step 2: a lead's attempts in order)."""
    definition = session.execute(text(
        "SELECT pg_get_indexdef('turab.idx_lead_attempts_lead'::regclass)")).scalar_one()
    assert definition.endswith(
        "ON turab.external_lead_contact_attempts USING btree "
        "(external_lead_id, occurred_at, attempt_id)")


def test_b_a_lead_with_attempts_cannot_be_deleted(session, ids):
    lead = _lead(session, ids)
    session.execute(text(_attempt_sql()), {"l": lead, "a": ids.ACC_OPERATOR})
    _refused(session, "DELETE FROM turab.external_leads WHERE external_lead_id = :l",
             {"l": lead}, "external_lead_contact_attempts_external_lead_id_fkey")


# ======================================================================================
# C. The lead's transitions: the whole matrix (M8), each pair by SQL
# ======================================================================================

#: The oracle, written out from plan §5A.1 (both of its tables, and the
#: conversion's two sources), independent of the migration under test: a
#: mutant that adds or drops a pair in `TRANSITIONS` changes the trigger,
#: not this list. (`test_the_migration_executes_the_approved_text` holds the
#: migration's `TRANSITIONS` to the approved draft.)
DECIDED = {
    ("DISCOVERED", "CONTACT_ATTEMPTED"), ("DISCOVERED", "UNREACHABLE"), ("DISCOVERED", "CONTACTED"),
    ("CONTACT_ATTEMPTED", "UNREACHABLE"), ("CONTACT_ATTEMPTED", "CONTACTED"),
    ("UNREACHABLE", "CONTACT_ATTEMPTED"), ("UNREACHABLE", "CONTACTED"),
    ("CONTACTED", "CONSENT_PENDING"), ("CONTACTED", "CONSENTED"),
    ("CONSENT_PENDING", "CONSENTED"),
    ("CONSENTED", "PENDING_INFO"), ("CONSENTED", "CONVERTED"),
    ("PENDING_INFO", "CONVERTED"),
} | {(s, t) for s in ("DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED",
                      "CONSENT_PENDING", "CONSENTED", "PENDING_INFO")
     for t in ("DECLINED", "CLOSED")}


def _allowed():
    return DECIDED


PAIRS = [(a, b) for a in STATUSES for b in STATUSES if a != b]


@pytest.mark.parametrize("old, new", PAIRS, ids=[f"{a}->{b}" for a, b in PAIRS])
def test_c_the_trigger_allows_exactly_the_decided_transitions(session, ids, old, new):
    lead = _lead(session, ids, old)
    sets = ["status = CAST(:new AS turab.external_lead_status)"]
    params = {"new": new, "l": lead}
    if old in ("DECLINED", "CLOSED"):
        # The lead keeps its own reason: only the pair rule may refuse, not
        # the frozen columns (DECLINED -> CLOSED with the same reason).
        pass
    elif new in ("DECLINED", "CLOSED"):
        sets.append("close_reason_code = 'LEAD_STALE'")
    else:
        sets.append("close_reason_code = NULL")
    if new in ("CONSENTED", "PENDING_INFO", "CONVERTED"):
        sets.append("party_id = :p")
        params["p"] = ids.AMINA
    if new == "CONVERTED":
        sets.append("converted_request_id = :q")
        params["q"] = _request(session, ids.AMINA)
    sql = f"UPDATE turab.external_leads SET {', '.join(sets)} WHERE external_lead_id = :l"
    if (old, new) in _allowed():
        session.execute(text(sql), params)
        assert session.execute(text("SELECT status::text FROM turab.external_leads "
                                    "WHERE external_lead_id = :l"), {"l": lead}).scalar_one() == new
    else:
        _refused(session, sql, params, "is not allowed")


def test_c_the_table_has_twenty_seven_pairs_and_no_way_out_of_a_terminal():
    allowed = _allowed()
    assert len(allowed) == 27
    assert not {a for a, _ in allowed} & {"CONVERTED", "DECLINED", "CLOSED"}


def test_c_consented_requires_a_party(session, ids):
    lead = _lead(session, ids, "CONTACTED")
    _refused(session, "UPDATE turab.external_leads SET status = 'CONSENTED' "
                      "WHERE external_lead_id = :l", {"l": lead}, "CONSENTED requires party_id")


@pytest.mark.parametrize("status, reason, match", [
    ("DECLINED", None, "requires a LEAD_CLOSURE reason code"),
    ("CLOSED", "LEAD_REACHED", "requires a LEAD_CLOSURE reason code"),
    ("CONTACTED", "LEAD_STALE", "belongs to a DECLINED or CLOSED lead only"),
], ids=["declined without", "closed with a contact code", "a reason elsewhere"])
def test_c_closure_reasons_are_the_closures_and_only_theirs(session, ids, status, reason, match):
    lead = _lead(session, ids, "DISCOVERED")
    _refused(session, "UPDATE turab.external_leads SET status = CAST(:s AS turab.external_lead_status), "
                      "close_reason_code = :r WHERE external_lead_id = :l",
             {"s": status, "r": reason, "l": lead}, match)


@pytest.mark.parametrize("status, assignment", [
    ("DECLINED", "close_reason_code = 'LEAD_STALE'"), ("CLOSED", "close_reason_code = 'LEAD_STALE'"),
    ("DECLINED", "party_id = :other"), ("CLOSED", "party_id = :other"),
    ("CONVERTED", "party_id = :other"),
], ids=["DECLINED, the reason", "CLOSED, the reason", "DECLINED, re-pointing the party",
        "CLOSED, re-pointing the party", "CONVERTED, re-pointing the party"])
def test_c_a_terminal_leads_workflow_columns_are_frozen(session, ids, status, assignment):
    """§6.6, Q-B1 (a), "in each": re-pointing the party is refused for every
    terminal status; so is changing a closed lead's reason."""
    lead = _lead(session, ids, status, party=ids.AMINA)
    _refused(session, f"UPDATE turab.external_leads SET {assignment} WHERE external_lead_id = :l",
             {"l": lead, "other": ids.BRAHIM}, "frozen")


def test_c_a_converted_leads_request_cannot_be_repointed(session, ids):
    lead = _lead(session, ids, "CONVERTED")
    _refused(session, "UPDATE turab.external_leads SET converted_request_id = :q "
                      "WHERE external_lead_id = :l", {"l": lead, "q": ids.REQ_AMINA}, "frozen")


def test_c_a_terminal_property_leads_target_cannot_be_set(session, ids):
    """The fourth frozen column: a DECLINED PROPERTY lead cannot be given a
    property afterwards (the conversion-kind CHECK allows the column on a
    PROPERTY lead, so only the trigger refuses)."""
    lead = session.execute(text(
        "INSERT INTO turab.external_leads (lead_kind, source_id, status, close_reason_code) "
        "VALUES ('PROPERTY', :s, 'DECLINED', 'LEAD_DUPLICATE') RETURNING external_lead_id"),
        {"s": _source(session)}).scalar_one()
    _refused(session, "UPDATE turab.external_leads SET converted_property_id = :p "
                      "WHERE external_lead_id = :l",
             {"l": lead, "p": ids.VILLA_SELF_MANAGED}, "frozen")


@pytest.mark.parametrize("status", ["DECLINED", "CLOSED", "CONVERTED"])
def test_c_a_terminal_leads_party_may_become_null(session, ids, status):
    """Q-B1 (a): the frozen ON DELETE SET NULL keeps working; a NULL written
    by hand passes too, for every terminal status, CONVERTED included (§6.6:
    measured here for CONVERTED for the first time). Declared, not wanted:
    no service statement writes one (`test_slice8_step1.py`'s inventory)."""
    lead = _lead(session, ids, status, party=ids.AMINA)
    session.execute(text("UPDATE turab.external_leads SET party_id = NULL "
                         "WHERE external_lead_id = :l"), {"l": lead})
    assert session.execute(text("SELECT party_id FROM turab.external_leads "
                                "WHERE external_lead_id = :l"), {"l": lead}).scalar_one() is None


# ======================================================================================
# Q-B1 (a), §6.6: a party's deletion, each terminal status with its own verdict
# ======================================================================================

@pytest.mark.parametrize("status", ["DECLINED", "CLOSED"])
def test_qb1_a_closed_leads_party_can_be_deleted_and_nothing_captured_goes(session, ids, status):
    """DECLINED measured (M9, M14); CLOSED measured here for the first time:
    the same guard rule, the same verdict. The lead's party_id becomes NULL;
    its raw_payload and its source's raw_text stay."""
    party = _party(session)
    lead = _lead(session, ids, status, party=party)
    session.execute(text("DELETE FROM turab.parties WHERE party_id = :p"), {"p": party})
    row = session.execute(text(
        "SELECT l.party_id, l.raw_payload, s.raw_text FROM turab.external_leads l "
        "JOIN turab.sources s USING (source_id) WHERE l.external_lead_id = :l"),
        {"l": lead}).one()
    assert row.party_id is None
    assert row.raw_payload == {"m": "synthetic payload 0009"}
    assert row.raw_text == "synthetic raw text 0009"


def test_qb1_a_converted_leads_party_cannot_be_deleted(session, ids):
    """M14: the conversion gives the request the lead's party, and the
    request's party_id is ON DELETE RESTRICT."""
    party = _party(session)
    _lead(session, ids, "CONVERTED", party=party)
    _refused(session, "DELETE FROM turab.parties WHERE party_id = :p", {"p": party},
             "requests_party_id_fkey")


def test_qb1_a_converted_leads_request_cannot_be_deleted(session, ids):
    """M14: the frozen schema's prevent_core_delete keeps the target."""
    lead = _lead(session, ids, "CONVERTED")
    request = session.execute(text("SELECT converted_request_id FROM turab.external_leads "
                                   "WHERE external_lead_id = :l"), {"l": lead}).scalar_one()
    _refused(session, "DELETE FROM turab.requests WHERE request_id = :q", {"q": request},
             "Hard delete prohibited")


def test_qb1_a_converted_leads_target_cannot_become_null(session, ids):
    lead = _lead(session, ids, "CONVERTED")
    _refused(session, "UPDATE turab.external_leads SET converted_request_id = NULL "
                      "WHERE external_lead_id = :l", {"l": lead}, "ck_external_lead_converted_target")


# ======================================================================================
# The migration run: the pre-check, the downgrade refused with data, then run
# ======================================================================================

PGHOST = os.environ.get("PGHOST", "127.0.0.1")
PGUSER = os.environ.get("PGUSER", "turab")
PGPASSWORD = os.environ.get("PGPASSWORD", "turab")
SCRATCH = os.environ.get("TURAB_MIGRATION_0009_DB", "turab_migration_0009_test")
SCRATCH_URL = f"postgresql+psycopg://{PGUSER}:{PGPASSWORD}@{PGHOST}/{SCRATCH}"


def _alembic(*args):
    exe = ROOT / ".venv" / "bin" / "alembic"
    return subprocess.run([str(exe) if exe.exists() else "alembic", *args], cwd=ROOT,
                          capture_output=True, text=True,
                          env={**os.environ, "PGHOST": PGHOST, "PGUSER": PGUSER,
                               "PGPASSWORD": PGPASSWORD, "TURAB_DATABASE_URL": SCRATCH_URL})


@pytest.fixture(scope="module")
def scratch():
    """A scratch database built as `db/dev/reset_db.sh` builds one (the frozen
    schema, the seed, stamped, upgraded to head), brought down to this
    revision (a later migration, 0010 on, is not what these tests measure),
    dropped afterwards."""
    env = {**os.environ, "PGDATABASE": SCRATCH, "PGHOST": PGHOST, "PGUSER": PGUSER,
           "PGPASSWORD": PGPASSWORD, "PATH": f"{ROOT / '.venv' / 'bin'}:{os.environ['PATH']}"}
    built = subprocess.run([str(ROOT / "db" / "dev" / "reset_db.sh")], env=env,
                           capture_output=True, text=True)
    assert built.returncode == 0, built.stdout + built.stderr
    down = _alembic("downgrade", REVISION)
    assert down.returncode == 0, (down.stdout + down.stderr)[-800:]
    eng = create_engine(SCRATCH_URL, future=True)
    yield eng
    eng.dispose()
    subprocess.run(["dropdb", "-h", PGHOST, "-U", PGUSER, "--if-exists", SCRATCH],
                   env={**os.environ, "PGPASSWORD": PGPASSWORD}, check=False)


def _version(eng):
    with eng.connect() as c:
        return c.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()


def _output(run) -> str:
    return run.stdout + run.stderr


def test_the_upgrade_refuses_if_a_lead_code_already_exists(scratch):
    assert _version(scratch) == REVISION
    assert _alembic("downgrade", PREVIOUS).returncode == 0
    try:
        with scratch.begin() as c:
            c.execute(text("INSERT INTO turab.reason_codes (code, category, label_ar, label_en) "
                           "VALUES ('LEAD_PREEXISTING', 'OTHER', 'x', 'x')"))
        refused = _alembic("upgrade", REVISION)
        assert refused.returncode != 0
        assert "0009: 1 reason code(s) named LEAD_* already exist" in _output(refused)
        assert _version(scratch) == PREVIOUS
    finally:
        with scratch.begin() as c:
            c.execute(text("DELETE FROM turab.reason_codes WHERE code = 'LEAD_PREEXISTING'"))
        applied = _alembic("upgrade", REVISION)
    assert applied.returncode == 0, _output(applied)[-800:]
    assert _version(scratch) == REVISION


def test_the_downgrade_is_refused_with_data_and_runs_without(scratch):
    """M11, M12: with an attempt recorded, Alembic's downgrade is refused by
    the pre-check, naming the counts, and every object stays; so it is with
    no attempt and one lead closed with a LEAD_* reason. Without data it
    runs: no table, no trigger, no LEAD_* code; then upgrade again."""
    with scratch.begin() as c:
        source = c.execute(text("INSERT INTO turab.sources (kind) VALUES ('OTHER') "
                                "RETURNING source_id")).scalar_one()
        lead = c.execute(text("INSERT INTO turab.external_leads (lead_kind, source_id) "
                              "VALUES ('REQUEST', :s) RETURNING external_lead_id"),
                         {"s": source}).scalar_one()
        # The scratch database holds no fixtures: the test makes its own account.
        account = c.execute(text("INSERT INTO turab.user_accounts DEFAULT VALUES "
                                 "RETURNING account_id")).scalar_one()
        c.execute(text("INSERT INTO turab.external_lead_contact_attempts (external_lead_id, "
                       "channel, outcome_code, occurred_at, operator_account_id) VALUES "
                       "(:l, 'PHONE', 'LEAD_NO_ANSWER', now() - interval '1 minute', :a)"),
                  {"l": lead, "a": account})
    refused = _alembic("downgrade", PREVIOUS)
    assert refused.returncode != 0
    assert "0009 downgrade refused: 1 attempt(s), 0 lead(s) with a LEAD_* reason" in _output(refused)
    assert _version(scratch) == REVISION
    with scratch.begin() as c:
        # The attempt is append-only by trigger; the test removes its own row
        # with the trigger set aside, as the superuser it runs as (EN-02).
        c.execute(text("ALTER TABLE turab.external_lead_contact_attempts "
                       "DISABLE TRIGGER trg_lead_attempt_immutable"))
        c.execute(text("DELETE FROM turab.external_lead_contact_attempts"))
        c.execute(text("ALTER TABLE turab.external_lead_contact_attempts "
                       "ENABLE TRIGGER trg_lead_attempt_immutable"))
        # The second count: a lead closed with a LEAD_* reason, no attempt.
        c.execute(text("UPDATE turab.external_leads SET status = 'DECLINED', "
                       "close_reason_code = 'LEAD_DUPLICATE' WHERE external_lead_id = :l"),
                  {"l": lead})
    refused = _alembic("downgrade", PREVIOUS)
    assert refused.returncode != 0
    assert "0009 downgrade refused: 0 attempt(s), 1 lead(s) with a LEAD_* reason" in _output(refused)
    assert _version(scratch) == REVISION
    with scratch.begin() as c:
        c.execute(text("DELETE FROM turab.external_leads WHERE external_lead_id = :l"), {"l": lead})
    down = _alembic("downgrade", PREVIOUS)
    assert down.returncode == 0, _output(down)[-800:]
    assert _version(scratch) == PREVIOUS
    with scratch.connect() as c:
        assert c.execute(text("SELECT to_regclass('turab.external_lead_contact_attempts')")).scalar() is None
        assert c.execute(text("SELECT count(*) FROM turab.reason_codes "
                              "WHERE code LIKE 'LEAD\\_%'")).scalar_one() == 0
        assert c.execute(text("SELECT count(*) FROM pg_trigger "
                              "WHERE tgname = 'trg_external_lead_transition'")).scalar_one() == 0
    up = _alembic("upgrade", REVISION)
    assert up.returncode == 0, _output(up)[-800:]
    assert _version(scratch) == REVISION
