"""K06: "Application role cannot hard-delete protected REQUEST/PROPERTY/OFFER/
CLAIM/RESOLUTION/OPPORTUNITY history" (RED_TEAM_ACCEPTANCE_TESTS v0.2).

Plan: `docs/gate/K06_PLAN.md`, step 1. `app_engine` is the role the application
connects with; `engine` is the owner's. A refusal here is SQLSTATE 42501, the
PRIVILEGE's: a trigger's refusal (P0001) is never counted as K06 (EN-02).
"""
from __future__ import annotations

import os
import subprocess
import sys

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.conftest import APP_ROLE, REPO_ROOT, TEST_DB
from tests.test_slice5_step4 import _opportunity
from tests.test_slice5_step5 import client, sink  # noqa: F401

#: K06's six, as the frozen test names them.
SIX = ("requests", "properties", "property_offers", "claims", "resolved_values",
       "opportunities")
WAYS = {
    "delete": ["DELETE FROM turab.{t}"],
    "truncate": ["TRUNCATE turab.{t} CASCADE"],
    "disable-trigger": ["ALTER TABLE turab.{t} DISABLE TRIGGER USER", "DELETE FROM turab.{t}"],
    "replica": ["SET LOCAL session_replication_role = replica", "DELETE FROM turab.{t}"],
    "drop": ["DROP TABLE turab.{t} CASCADE"],
}
DENIED = "42501"


def _refusal(eng, *statements: str) -> str | None:
    """The SQLSTATE that stopped the statements, or None if all were accepted.
    Always rolled back."""
    with eng.connect() as c:
        try:
            for s in statements:
                c.execute(text(s))
            return None
        except DBAPIError as e:
            return e.orig.sqlstate
        finally:
            c.rollback()


def _count(engine, table: str) -> int:
    with engine.connect() as c:
        return c.execute(text(f"SELECT count(*) FROM turab.{table}")).scalar_one()


@pytest.fixture
def populated(client, engine, ids):  # noqa: F811
    """Every protected table holds a row: a refusal on an empty table is weak."""
    if not _count(engine, "opportunities"):
        _opportunity(client, engine, ids)
    if not _count(engine, "resolved_values"):
        with engine.begin() as c:
            c.execute(text("INSERT INTO turab.resolved_values (property_id, attribute_code, "
                           "resolved_value) SELECT property_id, 'ROOMS', '4' "
                           "FROM turab.properties LIMIT 1"))
    counts = {t: _count(engine, t) for t in SIX}
    assert all(counts.values()), counts
    return counts


# --- K06 itself --------------------------------------------------------------

@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("table", SIX)
def test_k06_a_protected_table_cannot_be_emptied(app_engine, engine, populated, table, way):
    assert _refusal(app_engine, *(s.format(t=table) for s in WAYS[way])) == DENIED
    assert _count(engine, table) == populated[table]


def test_k06_the_refusal_is_the_privilege_not_the_trigger(app_engine, engine, populated):
    """With every trigger of the six disabled by the owner, DELETE is refused still."""
    def switch(word):
        with engine.begin() as c:
            for t in SIX:
                c.execute(text(f"ALTER TABLE turab.{t} {word} TRIGGER USER"))
    switch("DISABLE")
    try:
        assert {t: _refusal(app_engine, f"DELETE FROM turab.{t}") for t in SIX} == \
            dict.fromkeys(SIX, DENIED)
    finally:
        switch("ENABLE")


@pytest.mark.parametrize("table", SIX)
def test_the_owner_still_can(engine, populated, table):
    """The deliberate administrative procedure (Handoff Master, §9) remains; and
    the refusals above are not those of a broken setup."""
    assert _refusal(engine, *(s.format(t=table) for s in WAYS["replica"])) is None
    assert _refusal(engine, f"DELETE FROM turab.{table}") == "P0001"


@pytest.mark.parametrize("statement", [
    "CREATE OR REPLACE FUNCTION turab.prevent_core_delete() RETURNS trigger "
    "LANGUAGE plpgsql AS 'BEGIN RETURN OLD; END'",
    "DROP FUNCTION turab.prevent_core_delete() CASCADE",
    "DROP TRIGGER prevent_delete_requests ON turab.requests",
    "CREATE TRIGGER k06 BEFORE DELETE ON turab.requests FOR EACH ROW "
    "EXECUTE FUNCTION turab.prevent_core_delete()",
    "CREATE TABLE turab.k06 (a int)",
    "CREATE TABLE public.k06 (a int)",
    "CREATE SCHEMA k06",
    "SELECT version_num FROM public.alembic_version",
], ids=["replace-guard", "drop-guard", "drop-trigger", "create-trigger", "table-in-turab",
        "table-in-public", "schema", "alembic-version"])
def test_the_guards_cannot_be_replaced(app_engine, statement):
    assert _refusal(app_engine, statement) == DENIED


def test_the_role_cannot_become_the_owner(app_engine, engine):
    owner = engine.url.username
    assert _refusal(app_engine, f'SET ROLE "{owner}"') == DENIED
    assert _refusal(app_engine, f'SET SESSION AUTHORIZATION "{owner}"') == DENIED


# --- the audit log -----------------------------------------------------------

@pytest.mark.parametrize("statement", [
    "DELETE FROM turab.audit_log", "UPDATE turab.audit_log SET action = action",
    "TRUNCATE turab.audit_log"])
def test_the_audit_log_cannot_be_rewritten(app_engine, statement):
    assert _refusal(app_engine, statement) == DENIED


def test_the_audit_log_cannot_be_diverted(app_engine, populated):
    """F4: a temporary table named `audit_log` is found before the real one, and
    seven audited changes left no row in it."""
    assert _refusal(app_engine, "CREATE TEMP TABLE audit_log (LIKE turab.audit_log)") == DENIED
    with app_engine.connect() as c:
        c.execute(text("SET LOCAL search_path = turab, public"))
        before = c.execute(text("SELECT count(*) FROM turab.audit_log")).scalar_one()
        changed = c.execute(text(
            "UPDATE turab.requests SET budget_max_dzd = budget_max_dzd + 1 "
            "WHERE budget_max_dzd < 1000000000")).rowcount
        after = c.execute(text("SELECT count(*) FROM turab.audit_log")).scalar_one()
        c.rollback()
    assert changed > 0 and after - before == changed


# --- the matrix --------------------------------------------------------------

def _held(engine, role: str = APP_ROLE) -> set[tuple[str, str | None, str]]:
    """Every privilege the role holds in `turab`, its own or PUBLIC's, from the
    catalog: (relation, column or None, privilege)."""
    with engine.connect() as c:
        return {tuple(r) for r in c.execute(text("""
            SELECT c.relname, NULL, a.privilege_type
              FROM pg_class c, aclexplode(c.relacl) a
             WHERE c.relnamespace = 'turab'::regnamespace
               AND a.grantee IN (0, (SELECT oid FROM pg_roles WHERE rolname = :r))
            UNION ALL
            SELECT c.relname, t.attname, a.privilege_type
              FROM pg_class c JOIN pg_attribute t ON t.attrelid = c.oid,
                   aclexplode(t.attacl) a
             WHERE c.relnamespace = 'turab'::regnamespace
               AND a.grantee IN (0, (SELECT oid FROM pg_roles WHERE rolname = :r))"""),
            {"r": role})}


def test_the_catalog_equals_the_matrix(app_engine, engine):
    """Both directions, against the plan's §3 written out here, not the module."""
    from turab.db import app_role as m

    with engine.connect() as c:
        relations = {r[0] for r in c.execute(text(
            "SELECT relname FROM pg_class WHERE relnamespace = 'turab'::regnamespace "
            "AND relkind IN ('r', 'v')"))}
    held = _held(engine)
    of = lambda p: {t for t, col, priv in held if priv == p and col is None}  # noqa: E731
    assert of("SELECT") == relations
    assert of("INSERT") == set(m.INSERT) and of("UPDATE") == set(m.UPDATE)
    assert of("DELETE") == {"idempotency_records"}
    assert of("USAGE") == {"audit_log_audit_id_seq"}
    assert {(t, col, p) for t, col, p in held if col} == {
        ("communication_messages", "delivery_status", "UPDATE"),            # J03
        ("ai_proposals", "proposal_id", "UPDATE"), ("match_candidates", "match_id", "UPDATE"),
        ("observations", "observation_id", "UPDATE"),
        ("resource_consent_bindings", "consent_binding_id", "UPDATE")}
    assert {p for _, _, p in held} == {"SELECT", "INSERT", "UPDATE", "DELETE", "USAGE"}


def test_every_table_is_decided(engine, app_engine):
    from turab.db import app_role as m

    with engine.connect() as c:
        there = {r[0] for r in c.execute(text(
            "SELECT relname FROM pg_class WHERE relnamespace = 'turab'::regnamespace "
            "AND relkind IN ('r', 'v', 'm', 'p', 'f')"))}
    assert there == m.decided()
    assert not m.SELECT_ONLY & (m.INSERT | m.UPDATE | m.DELETE | set(m.LOCK_ONLY))
    assert not m.UPDATE & (set(m.LOCK_ONLY) | set(m.UPDATE_COLUMN))
    assert m.UPDATE_COLUMN == {"communication_messages": "delivery_status"}, "J03"
    assert m.PROTECTED == SIX and not m.DELETE & (set(SIX) | {"audit_log"})


def test_no_cascade_reaches_a_protected_table(engine):
    """A DELETE allowed elsewhere cannot reach one of the six, or the audit log."""
    with engine.connect() as c:
        reached = {r[0] for r in c.execute(text("""
            WITH RECURSIVE r AS (
              SELECT conrelid FROM pg_constraint
               WHERE contype = 'f' AND confdeltype = 'c'
              UNION
              SELECT k.conrelid FROM r JOIN pg_constraint k ON k.confrelid = r.conrelid
               WHERE k.contype = 'f' AND k.confdeltype = 'c')
            SELECT relname FROM r JOIN pg_class ON oid = conrelid"""))}
    assert "request_criteria" in reached, "the query must find the cascades there are"
    assert not reached & (set(SIX) | {"audit_log"})


# --- the command -------------------------------------------------------------

def _provision(database_url: str, role: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "db/ops/provision_app_role.py", "--role", role], cwd=REPO_ROOT,
        env={**os.environ, "TURAB_DATABASE_URL": database_url}, capture_output=True, text=True)


@pytest.fixture
def scratch_role(engine):
    """Roles of this test alone, dropped with what they hold. A role is the
    server's: the name carries the database's, so two suites cannot meet."""
    made: list[str] = []

    def make(suffix: str, attributes: str = "") -> str:
        name = f"k06_{suffix}_{TEST_DB}"[:63]
        with engine.begin() as c:
            if c.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": name}).first():
                c.execute(text(f'DROP OWNED BY "{name}" CASCADE'))
                c.execute(text(f'DROP ROLE "{name}"'))
            c.execute(text(f'CREATE ROLE "{name}" LOGIN {attributes}'))
        made.append(name)
        return name

    yield make
    with engine.begin() as c:
        for name in made:
            c.execute(text(f'DROP OWNED BY "{name}" CASCADE'))
        for name in made:
            c.execute(text(f'DROP ROLE "{name}"'))


def test_a_role_left_by_an_interrupted_run_is_replaced(engine, scratch_role):
    """A run that was stopped drops nothing, and every later test of the same
    name failed on it."""
    with engine.begin() as c:
        c.execute(text(f'CREATE ROLE "k06_left_{TEST_DB}" SUPERUSER'))
        c.execute(text(f'GRANT DELETE ON turab.claims TO "k06_left_{TEST_DB}"'))
    role = scratch_role("left")
    with engine.connect() as c:
        assert c.execute(text(
            "SELECT rolsuper, has_table_privilege(oid, 'turab.claims', 'DELETE') "
            "FROM pg_roles WHERE rolname = :r"), {"r": role}).one() == (False, False)


def test_provisioning_grants_the_matrix_and_twice_changes_nothing(
        engine, database_url, scratch_role):
    from turab.db import app_role as m

    role = scratch_role("fresh")
    first = _provision(database_url, role)
    assert first.returncode == 0, first.stderr
    once = _held(engine, role)
    assert {t for t, col, p in once if p == "INSERT"} == set(m.INSERT)
    assert _provision(database_url, role).returncode == 0
    assert _held(engine, role) == once


def test_provisioning_removes_an_extra_grant(engine, database_url, scratch_role):
    role = scratch_role("extra")
    with engine.begin() as c:
        c.execute(text(f'GRANT DELETE, TRUNCATE, TRIGGER ON turab.requests TO "{role}"'))
        c.execute(text(f'GRANT DELETE ON turab.claims TO "{role}" WITH GRANT OPTION'))
        c.execute(text(f'GRANT UPDATE (action) ON turab.audit_log TO "{role}"'))
        c.execute(text(f'GRANT CREATE ON SCHEMA turab, public TO "{role}"'))
        c.execute(text(f'GRANT CREATE, TEMPORARY ON DATABASE "{TEST_DB}" TO "{role}"'))
        c.execute(text(f'GRANT SELECT ON public.alembic_version TO "{role}"'))
        c.execute(text(f'GRANT TEMPORARY ON DATABASE "{TEST_DB}" TO PUBLIC'))
        c.execute(text("GRANT DELETE ON turab.opportunities TO PUBLIC"))
        c.execute(text("GRANT CREATE ON SCHEMA public TO PUBLIC"))
    done = _provision(database_url, role)
    assert done.returncode == 0, done.stderr
    with engine.connect() as c:
        can = lambda q: c.execute(text(q), {"r": role, "d": TEST_DB}).scalar_one()  # noqa: E731
        for table in SIX + ("audit_log",):
            for privilege in ("DELETE", "TRUNCATE", "TRIGGER", "REFERENCES"):
                assert not can(f"SELECT has_table_privilege(:r, 'turab.{table}', '{privilege}')")
        assert not can("SELECT has_any_column_privilege(:r, 'turab.audit_log', 'UPDATE')")
        assert not can("SELECT has_schema_privilege(:r, 'turab', 'CREATE')")
        assert not can("SELECT has_schema_privilege(:r, 'public', 'CREATE')")
        assert not can("SELECT has_database_privilege(:r, :d, 'TEMPORARY')")
        assert not can("SELECT has_database_privilege(:r, :d, 'CREATE')")
        assert not can("SELECT has_table_privilege(:r, 'public.alembic_version', 'SELECT')")


@pytest.mark.parametrize("attribute", ["SUPERUSER", "CREATEDB", "CREATEROLE", "BYPASSRLS",
                                       "REPLICATION"])
def test_provisioning_refuses_a_powerful_role(engine, database_url, scratch_role, attribute):
    role = scratch_role("attr", attribute)
    done = _provision(database_url, role)
    assert done.returncode == 2 and attribute in done.stderr, done.stderr
    assert not {h for h in _held(engine, role)}


def test_provisioning_refuses_a_missing_role(database_url):
    done = _provision(database_url, "k06_nobody")
    assert done.returncode == 2 and "does not exist" in done.stderr


def test_provisioning_refuses_an_owner(engine, database_url, scratch_role):
    role = scratch_role("owner")
    with engine.begin() as c:
        c.execute(text(f'CREATE SCHEMA k06_owned AUTHORIZATION "{role}"'))
    done = _provision(database_url, role)
    assert done.returncode == 2 and "owns" in done.stderr
    assert not _held(engine, role)


def test_provisioning_refuses_a_member_of_another_role(engine, database_url, scratch_role):
    role, other = scratch_role("member"), scratch_role("group")
    with engine.begin() as c:
        c.execute(text(f'GRANT "{other}" TO "{role}"'))
    done = _provision(database_url, role)
    assert done.returncode == 2 and "member" in done.stderr
    assert not _held(engine, role)


def test_provisioning_refuses_a_table_nobody_decided(engine, database_url, scratch_role):
    role = scratch_role("table")
    with engine.begin() as c:
        c.execute(text("CREATE TABLE turab.k06_undecided (a int)"))
    try:
        done = _provision(database_url, role)
        assert done.returncode == 2 and "k06_undecided" in done.stderr
        assert not _held(engine, role)
    finally:
        with engine.begin() as c:
            c.execute(text("DROP TABLE turab.k06_undecided"))


def test_provisioning_refuses_a_matrix_the_database_does_not_match(
        engine, database_url, scratch_role):
    role = scratch_role("absent")
    with engine.begin() as c:
        definition = c.execute(text(
            "SELECT pg_get_viewdef('turab.latest_match_reviews'::regclass)")).scalar_one()
        c.execute(text("DROP VIEW turab.latest_match_reviews"))
    try:
        done = _provision(database_url, role)
        assert done.returncode == 2 and "latest_match_reviews" in done.stderr
        assert "not in the database" in done.stderr
    finally:
        with engine.begin() as c:
            c.execute(text("SET LOCAL search_path = turab, public"))
            c.execute(text(f"CREATE VIEW turab.latest_match_reviews AS {definition}"))
            c.execute(text(f'GRANT SELECT ON turab.latest_match_reviews TO "{APP_ROLE}"'))
    assert not _held(engine, role)


@pytest.mark.parametrize("what,said,kept", [
    ("DELETE ON turab.requests", ("DELETE", "requests"), {("requests", None, "DELETE")}),
    ("UPDATE (action) ON turab.audit_log", ("UPDATE", "audit_log(action)"),
     {("audit_log", "action", "UPDATE")}),
    ("TEMPORARY ON DATABASE {d}", ("TEMPORARY on the database",), set()),
    ("CREATE ON DATABASE {d}", ("CREATE on the database",), set()),
    ("CREATE ON SCHEMA turab", ("CREATE on turab",), set()),
    ("CREATE ON SCHEMA public", ("CREATE on public",), set()),
], ids=["table", "column", "temporary", "database", "turab", "public"])
def test_provisioning_refuses_what_it_could_not_take_back(
        engine, database_url, scratch_role, what, said, kept):
    """A privilege granted by a third role outlives the owner's REVOKE. The
    command reads the catalog back, and refuses rather than report success."""
    role, third = scratch_role("kept"), scratch_role("grantor")
    what = what.format(d=f'"{TEST_DB}"')
    with engine.begin() as c:
        c.execute(text(f'GRANT USAGE ON SCHEMA turab TO "{third}"'))
        c.execute(text(f'GRANT {what} TO "{third}" WITH GRANT OPTION'))
        c.execute(text(f'SET LOCAL ROLE "{third}"'))
        c.execute(text(f'GRANT {what} TO "{role}"'))
    done = _provision(database_url, role)
    assert done.returncode == 2 and all(s in done.stderr for s in said), done.stderr
    assert _held(engine, role) == kept, "the whole transaction is undone"


def test_provisioning_needs_the_owners_address():
    env = {k: v for k, v in os.environ.items() if k != "TURAB_DATABASE_URL"}
    done = subprocess.run([sys.executable, "db/ops/provision_app_role.py", "--role", APP_ROLE],
                          cwd=REPO_ROOT, env=env, capture_output=True, text=True)
    assert done.returncode == 2 and "TURAB_DATABASE_URL is not set" in done.stderr


def test_the_command_says_nothing_of_the_connection(engine, database_url, scratch_role):
    role = scratch_role("quiet")
    runs = [_provision(database_url, role), _provision(database_url, "k06_nobody"),
            _provision(database_url.replace(TEST_DB, "k06_no_such_database"), role)]
    assert [done.returncode for done in runs] == [0, 2, 2]
    assert "the database answered" in runs[2].stderr
    for done in runs:
        said = done.stdout + done.stderr
        assert "postgresql" not in said and "Traceback" not in said
        assert (engine.url.password or "") not in said.replace("turab.", "").split()
        assert engine.url.host not in said


# --- the lock-only columns (plan §7) ------------------------------------------

@pytest.mark.parametrize("table,key", [
    ("ai_proposals", "proposal_id"), ("match_candidates", "match_id"),
    ("observations", "observation_id"), ("resource_consent_bindings", "consent_binding_id")])
def test_a_lock_only_table_can_be_locked_and_no_other_column_changed(
        app_engine, engine, table, key):
    assert _refusal(app_engine, f"SELECT {key} FROM turab.{table} FOR UPDATE") is None
    with engine.connect() as c:
        others = [r[0] for r in c.execute(text(
            "SELECT attname FROM pg_attribute WHERE attrelid = CAST(:t AS regclass) "
            "AND attnum > 0 AND NOT attisdropped AND attname <> :k"),
            {"t": f"turab.{table}", "k": key})]
    assert others and {c: _refusal(app_engine, f"UPDATE turab.{table} SET {c} = {c}")
                       for c in others} == dict.fromkeys(others, DENIED)


def _renumbered(engine, table: str, key: str, insert: str) -> str:
    """What becomes of a row nobody refers to, when the application changes its
    key. In the owner's connection, as the application's role; rolled back."""
    with engine.connect() as c:
        c.execute(text("SET LOCAL search_path = turab, public"))
        if insert.startswith("INSERT"):     # alone, without what it would refer to
            c.execute(text("SET LOCAL session_replication_role = replica"))
            new = c.execute(text(f"{insert} RETURNING {key}")).scalar_one()
            c.execute(text("SET LOCAL session_replication_role = origin"))
        else:
            new = c.execute(text(f"{insert} LIMIT 1")).scalar_one()
        c.execute(text(f"SET LOCAL ROLE {APP_ROLE}"))
        try:
            done = c.execute(text(f"UPDATE {table} SET {key} = gen_random_uuid() "
                                  f"WHERE {key} = :k"), {"k": new}).rowcount
            return f"changed {done}"
        except DBAPIError as e:
            return e.orig.sqlstate
        finally:
            c.rollback()


def test_what_a_lock_grant_still_allows(app_engine, engine, populated):
    """A KNOWN LIMIT, measured (plan §7). A row lock needs UPDATE on a column,
    and the key is the column granted. A trigger refuses it on two tables; on the
    other two, the key of a row that nothing refers to can be changed. Its
    content cannot (the test above), and none of the four is one of K06's six."""
    proposal = ("INSERT INTO ai_proposals (observation_id, property_id, kind, value, span_start, "
                "span_end, provider, model, model_version, parser_version, "
                "extraction_confidence, created_by_account_id) VALUES (gen_random_uuid(), "
                "gen_random_uuid(), 'PRICE', '1', 0, 1, 'x', 'x', 'x', 'x', 1, gen_random_uuid())")
    assert _renumbered(engine, "ai_proposals", "proposal_id", proposal) == "P0001"
    assert _renumbered(engine, "match_candidates", "match_id",
                       "SELECT match_id FROM match_candidates") == "P0001"
    assert _renumbered(engine, "observations", "observation_id",
                       "INSERT INTO observations (kind) VALUES ('OTHER')") == "changed 1"
    assert _renumbered(engine, "resource_consent_bindings", "consent_binding_id",
                       "SELECT consent_binding_id FROM resource_consent_bindings b JOIN "
                       "consent_grants g USING (consent_id) WHERE g.revoked_at IS NULL "
                       "AND NOT EXISTS (SELECT 1 FROM opportunities o "
                       "WHERE o.current_permission_binding_id = b.consent_binding_id)") == "changed 1"
