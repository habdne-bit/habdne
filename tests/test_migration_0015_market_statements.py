"""Migration 0015: what a customer said of the market is kept as said.

Ref: `docs/gate/PILOT_RULE.md` §5. The database is the second layer: these tests write by SQL,
past the service (`tests/test_q10_5_market.py` is the first). A trigger's refusal is never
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

from tests.test_slice4_step3 import _one, _request

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "db" / "migrations" / "versions" / "0015_market_statements.py"
REVISION, BEFORE = "0015_market_statements", "0014_content_erasure"
IMMUTABLE = "append-only|immutable|history"
SCRATCH = os.environ.get("TURAB_MIGRATION_0015_DB", "turab_m0015_scratch")

SAID = """INSERT INTO turab.request_market_statements
              (request_id, searching_since, suitable_found_30_days, stated_at,
               recorded_by_account_id)
          VALUES (:r, :since, :found, now() - interval '1 day', :by)
       RETURNING market_statement_id"""


def _refused(session, sql, match, **p):
    savepoint = session.begin_nested()
    with pytest.raises(DBAPIError, match=match):
        session.execute(text(sql), p)
    savepoint.rollback()


@pytest.fixture
def said(session, ids):
    return {"r": _request(session, ids), "since": "3_TO_12_MONTHS", "found": 2,
            "by": ids.ACC_OPERATOR}


@pytest.mark.parametrize("assignment", [
    "searching_since = 'NOT_SAID'", "suitable_found_30_days = 0", "stated_at = now()"])
def test_a_market_statement_cannot_be_rewritten(session, said, assignment):
    one = _one(session, SAID, **said)
    _refused(session, f"UPDATE turab.request_market_statements SET {assignment} "
                      "WHERE market_statement_id = :i", IMMUTABLE, i=one)


def test_a_market_statement_cannot_be_deleted(session, said):
    one = _one(session, SAID, **said)
    _refused(session, "DELETE FROM turab.request_market_statements "
                      "WHERE market_statement_id = :i", IMMUTABLE, i=one)


@pytest.mark.parametrize("over, constraint", [
    ({"since": "SOMETIME"}, "ck_market_searching_since"),
    ({"found": -1}, "ck_market_suitable_found")])
def test_a_market_statement_out_of_shape_is_refused(session, said, over, constraint):
    _refused(session, SAID, constraint, **(said | over))


def test_a_market_statement_is_audited_whole_on_insert(session, said):
    one = _one(session, SAID, **said)
    row = session.execute(text("""
        SELECT action, old_row, new_row FROM turab.audit_log
         WHERE entity_table = 'request_market_statements' AND entity_id = :i"""),
        {"i": one}).one()
    assert (row.action, row.old_row) == ("INSERT", None)
    assert (row.new_row["searching_since"], row.new_row["suitable_found_30_days"]) == (
        "3_TO_12_MONTHS", 2)


def test_the_request_and_the_recorder_of_a_market_statement_are_kept(session):
    rules = dict(session.execute(text("""
        SELECT confrelid::regclass::text, confdeltype::text FROM pg_constraint
         WHERE conrelid = 'turab.request_market_statements'::regclass
           AND contype = 'f'""")).all())
    assert {k.removeprefix("turab."): v for k, v in rules.items()} == {
        "requests": "r", "user_accounts": "r"}


# --- the downgrade ---------------------------------------------------------------------------

ENV = {"PGHOST": os.environ.get("PGHOST", "127.0.0.1"),
       "PGUSER": os.environ.get("PGUSER", "turab"),
       "PGPASSWORD": os.environ.get("PGPASSWORD", "turab")}
URL = f"postgresql+psycopg://{ENV['PGUSER']}:{ENV['PGPASSWORD']}@{ENV['PGHOST']}/{SCRATCH}"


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


def test_the_downgrade_is_refused_while_a_market_statement_is_held(scratch):
    """And, with none, it leaves nothing of 0015 behind."""
    with scratch.connect() as c:                         # rolled back at the end
        c.execute(text("""
            INSERT INTO turab.request_market_statements
                   (request_id, searching_since, stated_at, recorded_by_account_id)
            SELECT (SELECT request_id FROM turab.requests LIMIT 1), 'NOT_SAID', now(),
                   (SELECT account_id FROM turab.user_accounts LIMIT 1)"""))
        spec = importlib.util.spec_from_file_location("m0015", MIGRATION)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert (module.revision, module.down_revision) == (REVISION, BEFORE)
        with pytest.raises(DBAPIError, match=r"0015 downgrade refused: 1 statement\(s\)"):
            c.execute(text(module.DOWNGRADE[0]))
        c.rollback()
    done = subprocess.run([str(ROOT / ".venv" / "bin" / "alembic"), "downgrade", BEFORE], cwd=ROOT,
                          capture_output=True, text=True,
                          env={**os.environ, **ENV, "TURAB_DATABASE_URL": URL})
    assert done.returncode == 0, done.stderr
    with scratch.connect() as c:
        assert c.execute(text(
            "SELECT to_regclass('turab.request_market_statements')")).scalar_one() is None
