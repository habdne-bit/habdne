"""Migration 0013: what an owner said about selling is kept as said.

Ref: `docs/gate/D05_PLAN.md` §3. The database is the second layer: these tests write by SQL,
past the service (`tests/test_d05_willingness.py` is the first). A trigger's refusal is never
counted as K06.
"""
from __future__ import annotations

import importlib.util
import os
import pathlib
import subprocess

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "db" / "migrations" / "versions" / "0013_willingness_statements.py"
REVISION, BEFORE = "0013_willingness_statements", "0012_opportunity_responses"
IMMUTABLE = "append-only|immutable|history"
SCRATCH = os.environ.get("TURAB_MIGRATION_0013_DB", "turab_m0013_scratch")

SAID = """INSERT INTO turab.property_willingness_statements
              (property_id, party_id, transaction_type, stance, expected_price_dzd, stated_at,
               recorded_by_account_id)
          VALUES (:p, :party, CAST(:type AS turab.transaction_type), :stance, :price,
                  now() - interval '1 day', :by) RETURNING willingness_statement_id"""


def _one(session, sql, **p):
    return session.execute(text(sql), p).scalar_one()


def _refused(session, sql, match, **p):
    savepoint = session.begin_nested()
    with pytest.raises(DBAPIError, match=match):
        session.execute(text(sql), p)
    savepoint.rollback()


@pytest.fixture
def said(session, ids):
    prop = _one(session, """
        INSERT INTO turab.properties (property_type, supply_mode, management_mode, claim_status)
        VALUES ('LAND', 'POTENTIAL', 'ASSISTED', 'UNCLAIMED') RETURNING property_id""")
    return {"p": prop, "party": ids.BRAHIM, "type": "SALE", "stance": "WILLING", "price": 5,
            "by": ids.ACC_OPERATOR}


@pytest.mark.parametrize("assignment", [
    "stance = 'NOT_WILLING'", "expected_price_dzd = 6", "stated_at = now()",
    "permission_scope = 'PROPERTY_DETAILS_ALLOWED'"])
def test_a_statement_cannot_be_rewritten(session, said, assignment):
    one = _one(session, SAID, **said)
    _refused(session, f"UPDATE turab.property_willingness_statements SET {assignment} "
                      "WHERE willingness_statement_id = :i", IMMUTABLE, i=one)


def test_a_statement_cannot_be_deleted(session, said):
    one = _one(session, SAID, **said)
    _refused(session, "DELETE FROM turab.property_willingness_statements "
                      "WHERE willingness_statement_id = :i", IMMUTABLE, i=one)


@pytest.mark.parametrize("over, constraint", [
    ({"type": "RENT"}, "ck_willingness_sale"),
    ({"stance": "PERHAPS", "price": None}, "ck_willingness_stance"),
    ({"price": -1}, "ck_willingness_price"),
    ({"stance": "NOT_WILLING"}, "ck_willingness_refusal_without_terms"),
])
def test_a_statement_out_of_shape_is_refused(session, said, over, constraint):
    _refused(session, SAID, constraint, **(said | over))


def test_a_refusal_with_no_price_is_kept(session, said):
    _one(session, SAID, **(said | {"stance": "NOT_WILLING", "price": None}))


def test_a_statement_is_audited_whole_on_insert(session, said):
    one = _one(session, SAID, **said)
    row = session.execute(text("""
        SELECT action, old_row, new_row FROM turab.audit_log
         WHERE entity_table = 'property_willingness_statements' AND entity_id = :i"""),
        {"i": one}).one()
    assert (row.action, row.old_row) == ("INSERT", None)
    assert row.new_row["stance"] == "WILLING" and row.new_row["expected_price_dzd"] == 5


def test_the_property_the_party_and_the_recorder_are_kept(session):
    rules = dict(session.execute(text("""
        SELECT confrelid::regclass::text, confdeltype::text FROM pg_constraint
         WHERE conrelid = 'turab.property_willingness_statements'::regclass
           AND contype = 'f'""")).all())
    assert {k.removeprefix("turab."): v for k, v in rules.items()} == {
        "properties": "r", "parties": "r", "user_accounts": "r"}


def test_the_reason_code_is_the_specs(session):
    row = session.execute(text("SELECT category, label_ar, label_en, active FROM turab.reason_codes "
                               "WHERE code = 'OWNER_WILLINGNESS_UNKNOWN'")).one()
    assert tuple(row) == ("FRESHNESS", "استعداد المالك للبيع غير مؤكَّد",
                          "Owner's willingness needs reconfirmation", True)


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


def test_the_downgrade_is_refused_while_a_statement_is_held(scratch):
    """And, with none, it leaves nothing of 0013 behind."""
    with scratch.connect() as c:                         # rolled back at the end
        c.execute(text("""
            INSERT INTO turab.property_willingness_statements
                   (property_id, party_id, transaction_type, stance, stated_at,
                    recorded_by_account_id)
            SELECT (SELECT property_id FROM turab.properties LIMIT 1),
                   (SELECT party_id FROM turab.parties LIMIT 1), 'SALE', 'WILLING', now(),
                   (SELECT account_id FROM turab.user_accounts LIMIT 1)"""))
        spec = importlib.util.spec_from_file_location("m0013", MIGRATION)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert (module.revision, module.down_revision) == (REVISION, BEFORE)
        with pytest.raises(DBAPIError, match=r"0013 downgrade refused: 1 statement\(s\)"):
            c.execute(text(module.DOWNGRADE[0]))
        c.rollback()
    done = _alembic("downgrade", BEFORE)
    assert done.returncode == 0, done.stderr
    with scratch.connect() as c:
        assert c.execute(text(
            "SELECT to_regclass('turab.property_willingness_statements')")).scalar_one() is None
        assert c.execute(text("SELECT count(*) FROM turab.reason_codes "
                              "WHERE code = 'OWNER_WILLINGNESS_UNKNOWN'")).scalar_one() == 0
