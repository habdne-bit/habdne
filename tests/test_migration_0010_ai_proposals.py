"""Migration 0010: the AI proposals and the human decisions on them.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.1. The database is the second layer:
these tests write by SQL, past the service (`tests/test_slice9_step1.py` is
the first). A scratch database, `turab_migration_0010_test`, carries the
downgrade.

Not K06 (EN-02): the application role is a superuser that owns every table.
"""
from __future__ import annotations

import os
import pathlib
import subprocess

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

ROOT = pathlib.Path(__file__).resolve().parents[1]
REVISION, PREVIOUS = "0010_ai_proposals", "0009_external_lead_workflow"
CODES = {"AI_VALUE_WRONG", "AI_NOT_IN_SOURCE", "AI_AMBIGUOUS_SOURCE", "AI_OTHER_PROPERTY"}


def _needs_0010(session):
    present = session.execute(text("SELECT to_regclass('turab.ai_proposals')")).scalar_one()
    assert present is not None, "0010 is not applied: turab.ai_proposals does not exist"


@pytest.fixture
def world(session, ids):
    """An observation and a property; the test then asserts 0010 itself."""
    observation = session.execute(text(
        "INSERT INTO turab.observations (kind, raw_text) VALUES ('TEXT', 'synthetic 0010') "
        "RETURNING observation_id")).scalar_one()
    prop = session.execute(text(
        "INSERT INTO turab.properties (property_type, management_mode, claim_status) "
        "VALUES ('APARTMENT', 'ASSISTED', 'UNCLAIMED') RETURNING property_id")).scalar_one()
    return {"o": observation, "p": prop, "a": ids.ACC_OPERATOR}


_COLUMNS = {
    "observation_id": ":o", "property_id": ":p", "created_by_account_id": ":a",
    "kind": "'ATTRIBUTE'", "attribute_code": "'ROOMS'", "value": "'4'", "candidates": "'[]'",
    "span_start": "0", "span_end": "2", "provider": "'turab-rules'", "model": "'m'",
    "model_version": "'1'", "parser_version": "'p'", "extraction_confidence": "0.9"}


def _proposal_sql(**over):
    values = {**_COLUMNS, **over}
    return (f"INSERT INTO turab.ai_proposals ({', '.join(values)}) "
            f"VALUES ({', '.join(values.values())}) RETURNING proposal_id")


def _propose(session, world, **over):
    return session.execute(text(_proposal_sql(**over)), world).scalar_one()


def _refused(session, sql, params, match):
    nested = session.begin_nested()
    with pytest.raises(DBAPIError, match=match):
        session.execute(text(sql), params)
    nested.rollback()


AMBIGUOUS = {"value": "NULL", "candidates": "'[3, 4]'", "attribute_code": "'FLOORS'"}


def _decision_sql(**over):
    values = {"proposal_id": ":q", "decision": "'APPROVED'", "decided_by_account_id": ":a", **over}
    return (f"INSERT INTO turab.ai_proposal_decisions ({', '.join(values)}) "
            f"VALUES ({', '.join(values.values())}) RETURNING proposal_id")


def test_the_four_codes_are_in_their_category(session):
    assert set(session.execute(text("SELECT code FROM turab.reason_codes "
                                    "WHERE category = 'AI_PROPOSAL'")).scalars()) == CODES


@pytest.mark.parametrize("over, match", [
    ({"kind": "'OTHER'", "attribute_code": "NULL"}, "ck_ai_proposal_kind"),
    ({"attribute_code": "NULL"}, "ck_ai_proposal_attribute"),
    ({"kind": "'PRICE'"}, "ck_ai_proposal_attribute"),
    ({"extraction_confidence": "1.1"}, "ck_ai_proposal_confidence"),
    ({"extraction_confidence": "-0.1"}, "ck_ai_proposal_confidence"),
    ({"extraction_confidence": "NULL"}, "not-null"),
    ({"span_start": "-1"}, "ck_ai_proposal_span"),
    ({"span_end": "0"}, "ck_ai_proposal_span"),
    ({"value": "NULL"}, "ck_ai_proposal_value"),
    ({"value": "NULL", "candidates": "'[4]'"}, "ck_ai_proposal_value"),
    ({"candidates": "'[3, 4]'"}, "ck_ai_proposal_value"),
    ({"candidates": "'{}'"}, "ck_ai_proposal_value"),
    ({"provider": "NULL"}, "not-null"), ({"model": "NULL"}, "not-null"),
    ({"model_version": "NULL"}, "not-null"), ({"parser_version": "NULL"}, "not-null"),
    ({"observation_id": "NULL"}, "not-null"), ({"property_id": "NULL"}, "not-null"),
])
def test_a_proposal_out_of_shape_is_refused(session, world, over, match):
    _needs_0010(session)
    _refused(session, _proposal_sql(**over), world, match)


def test_one_proposal_for_a_field_and_a_parser_version(session, world):
    _needs_0010(session)
    _propose(session, world)
    _refused(session, _proposal_sql(), world, "ux_ai_proposal_field")
    _propose(session, world, parser_version="'p2'")
    _propose(session, world, kind="'PRICE'", attribute_code="NULL")
    _refused(session, _proposal_sql(kind="'PRICE'", attribute_code="NULL"), world,
             "ux_ai_proposal_field")


def test_a_proposal_is_never_changed_or_deleted(session, world):
    _needs_0010(session)
    q = {"q": _propose(session, world)}
    _refused(session, "UPDATE turab.ai_proposals SET value = '5' WHERE proposal_id = :q", q,
             "ai_proposals is append-only")
    _refused(session, "DELETE FROM turab.ai_proposals WHERE proposal_id = :q", q,
             "ai_proposals is append-only")


@pytest.mark.parametrize("table, column, key", [
    ("observations", "observation_id", "o"), ("properties", "property_id", "p")])
def test_the_source_and_the_subject_of_a_proposal_are_kept(session, world, table, column, key):
    _needs_0010(session)
    rule = session.execute(text(
        "SELECT confdeltype::text FROM pg_constraint WHERE conrelid = 'turab.ai_proposals'::regclass "
        "AND confrelid = CAST(:t AS regclass)"), {"t": f"turab.{table}"}).scalar_one()
    assert rule == "r", "ON DELETE RESTRICT"


def test_a_decision_and_its_shape(session, world):
    _needs_0010(session)
    p = {**world, "q": _propose(session, world)}
    for over, match in (
            ({"decision": "'MAYBE'"}, "ck_ai_decision_shape"),
            ({"reason_code": "'AI_VALUE_WRONG'"}, "ck_ai_decision_shape"),
            ({"corrected_value": "'3'"}, "ck_ai_decision_shape"),
            ({"decision": "'REJECTED'"}, "ck_ai_decision_shape"),
            ({"decision": "'REJECTED'", "reason_code": "'AI_VALUE_WRONG'",
              "corrected_value": "'3'"}, "ck_ai_decision_shape"),
            ({"decision": "'CORRECTED'", "reason_code": "'AI_VALUE_WRONG'"}, "ck_ai_decision_shape"),
            ({"decision": "'CORRECTED'", "corrected_value": "'3'"}, "ck_ai_decision_shape"),
            ({"decision": "'REJECTED'", "reason_code": "'OTHER'"}, "not an AI_PROPOSAL code"),
            ({"decided_by_account_id": "NULL"}, "not-null")):
        _refused(session, _decision_sql(**over), p, match)
    session.execute(text(_decision_sql()), p)
    _refused(session, _decision_sql(), p, "ai_proposal_decisions_pkey")
    _refused(session, "UPDATE turab.ai_proposal_decisions SET decided_at = now() "
                      "WHERE proposal_id = :q", p, "ai_proposal_decisions is append-only")
    _refused(session, "DELETE FROM turab.ai_proposal_decisions WHERE proposal_id = :q", p,
             "ai_proposal_decisions is append-only")


def test_a_rejection_carries_no_claim(session, world):
    _needs_0010(session)
    claim = session.execute(text(
        "INSERT INTO turab.claims (property_id, attribute_code, claimed_value) "
        "VALUES (:p, 'ROOMS', '4') RETURNING claim_id"), world).scalar_one()
    p = {**world, "q": _propose(session, world), "c": claim}
    _refused(session, _decision_sql(decision="'REJECTED'", reason_code="'AI_VALUE_WRONG'",
                                    claim_id=":c"), p, "ck_ai_decision_shape")
    session.execute(text(_decision_sql(claim_id=":c")), p)


def test_an_ambiguous_proposal_is_not_approved_by_sql_either(session, world):
    _needs_0010(session)
    p = {**world, "q": _propose(session, world, **AMBIGUOUS)}
    _refused(session, _decision_sql(), p, "an ambiguous proposal cannot be approved")
    session.execute(text(_decision_sql(decision="'CORRECTED'", corrected_value="'3'",
                                       reason_code="'AI_AMBIGUOUS_SOURCE'")), p)


def test_both_records_are_audited_on_insert(session, world):
    _needs_0010(session)
    q = _propose(session, world)
    session.execute(text(_decision_sql()), {**world, "q": q})
    rows = session.execute(text(
        "SELECT entity_table, action, new_row->>'proposal_id' AS id FROM turab.audit_log "
        "WHERE entity_id = :q ORDER BY entity_table"), {"q": q}).all()
    assert [tuple(r) for r in rows] == [("ai_proposal_decisions", "INSERT", str(q)),
                                        ("ai_proposals", "INSERT", str(q))]


def test_neither_table_has_room_for_free_text(session):
    """The text columns are the closed codes and the versions (plan §5.1)."""
    _needs_0010(session)
    found = {tuple(r) for r in session.execute(text(
        "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'turab' "
        "AND table_name IN ('ai_proposals', 'ai_proposal_decisions') AND data_type = 'text'"))}
    assert found == {("ai_proposals", c) for c in (
        "kind", "attribute_code", "provider", "model", "model_version", "parser_version")} | {
        ("ai_proposal_decisions", c) for c in ("decision", "reason_code")}


# ======================================================================================
# The migration run
# ======================================================================================

PGHOST = os.environ.get("PGHOST", "127.0.0.1")
PGUSER = os.environ.get("PGUSER", "turab")
PGPASSWORD = os.environ.get("PGPASSWORD", "turab")
SCRATCH = os.environ.get("TURAB_MIGRATION_0010_DB", "turab_migration_0010_test")
SCRATCH_URL = f"postgresql+psycopg://{PGUSER}:{PGPASSWORD}@{PGHOST}/{SCRATCH}"


def _alembic(*args):
    exe = ROOT / ".venv" / "bin" / "alembic"
    return subprocess.run([str(exe) if exe.exists() else "alembic", *args], cwd=ROOT,
                          capture_output=True, text=True,
                          env={**os.environ, "PGHOST": PGHOST, "PGUSER": PGUSER,
                               "PGPASSWORD": PGPASSWORD, "TURAB_DATABASE_URL": SCRATCH_URL})


@pytest.fixture(scope="module")
def scratch():
    """Built as `db/dev/reset_db.sh` builds one, brought down to this revision
    (a later migration, 0011 on, is not what these tests measure), dropped
    afterwards."""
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


def test_the_downgrade_is_refused_with_a_proposal_and_runs_without(scratch):
    assert _version(scratch) == REVISION
    with scratch.begin() as c:
        world = {
            "o": c.execute(text("INSERT INTO turab.observations (kind) VALUES ('TEXT') "
                                "RETURNING observation_id")).scalar_one(),
            "p": c.execute(text("INSERT INTO turab.properties (property_type, management_mode, "
                                "claim_status) VALUES ('LAND', 'ASSISTED', 'UNCLAIMED') "
                                "RETURNING property_id")).scalar_one(),
            "a": c.execute(text("INSERT INTO turab.user_accounts DEFAULT VALUES "
                                "RETURNING account_id")).scalar_one()}
        c.execute(text(_proposal_sql()), world)
    refused = _alembic("downgrade", PREVIOUS)
    assert refused.returncode != 0
    assert "0010 downgrade refused: 1 proposal(s)" in refused.stdout + refused.stderr
    assert _version(scratch) == REVISION
    with scratch.begin() as c:
        # Append-only by trigger; the test removes its own row with the
        # trigger set aside, as the superuser it runs as (EN-02).
        c.execute(text("ALTER TABLE turab.ai_proposals DISABLE TRIGGER trg_ai_proposal_immutable"))
        c.execute(text("DELETE FROM turab.ai_proposals"))
        c.execute(text("ALTER TABLE turab.ai_proposals ENABLE TRIGGER trg_ai_proposal_immutable"))
    down = _alembic("downgrade", PREVIOUS)
    assert down.returncode == 0, (down.stdout + down.stderr)[-800:]
    with scratch.connect() as c:
        for table in ("ai_proposals", "ai_proposal_decisions"):
            assert c.execute(text("SELECT to_regclass(:t)"), {"t": f"turab.{table}"}).scalar() is None
        assert c.execute(text("SELECT count(*) FROM turab.reason_codes "
                              "WHERE category = 'AI_PROPOSAL'")).scalar_one() == 0
        assert c.execute(text("SELECT count(*) FROM pg_proc WHERE proname LIKE '%ai_%propos%' OR "
                              "proname LIKE '%ai_decision%'")).scalar_one() == 0
    up = _alembic("upgrade", REVISION)
    assert up.returncode == 0, (up.stdout + up.stderr)[-800:]
    assert _version(scratch) == REVISION
