"""K06 step 2: the application runs under the limited role, and refuses to run
under anything stronger. Plan: `docs/gate/K06_PLAN.md` §4.
"""
from __future__ import annotations

import logging
import os
import subprocess
import sys
import time
import uuid

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from tests.conftest import (APP_PASSWORD, APP_ROLE, PGHOST, PGPASSWORD, PGUSER, REPO_ROOT,
                            TEST_DB)
from tests.test_k06_application_role import _provision, scratch_role  # noqa: F401
from tests.test_slice2_mandatory import _committed_active_request, _status

pytestmark = pytest.mark.usefixtures("app_database_url")

PASSWORD = "k06-guard-password"
SIX = ("requests", "properties", "property_offers", "claims", "resolved_values",
       "opportunities")


@pytest.fixture
def role(engine, database_url, scratch_role):  # noqa: F811
    """A role provisioned like the application's, for a test to spoil."""
    name = scratch_role("guard", f"PASSWORD '{PASSWORD}'")
    done = _provision(database_url, name)
    assert done.returncode == 0, done.stderr
    return name


def _url(role: str) -> str:
    return f"postgresql+psycopg://{role}:{PASSWORD}@{PGHOST}/{TEST_DB}"


def _reasons(url: str, **kwargs) -> list[str]:
    """The reasons the application gives for refusing this address; [] if none."""
    from turab.db.app_role import PrivilegedRoleRefused
    from turab.db.session import create_app_engine

    eng = create_app_engine(url, **kwargs)
    try:
        with eng.connect() as c:
            c.execute(text("SELECT 1"))
        return []
    except PrivilegedRoleRefused as e:
        return e.reasons
    finally:
        eng.dispose()


SPOILS = {
    "superuser": ('ALTER ROLE "{r}" SUPERUSER', "is, or can become, a superuser"),
    "owner": ('ALTER VIEW turab.latest_match_reviews OWNER TO "{r}"', "owns, or can become the owner of"),
    # a sequence has no row type, and an enumerated type no relation
    "owner-sequence": ('CREATE SEQUENCE turab.k06_probe; '
                       'ALTER SEQUENCE turab.k06_probe OWNER TO "{r}"',
                       "owns, or can become the owner of"),
    "owner-type": ('CREATE TYPE turab.k06_probe_type AS ENUM (); '
                   'ALTER TYPE turab.k06_probe_type OWNER TO "{r}"',
                   "owns, or can become the owner of"),
    "owner-function": ('ALTER FUNCTION turab.prevent_core_delete() OWNER TO "{r}"',
                       "owns, or can become the owner of"),
    "owner-schema": ('ALTER SCHEMA turab OWNER TO "{r}"', "owns, or can become the owner of"),
    **{f"{p.lower()}-{t}": (f'GRANT {p} ON turab.{t} TO "{{r}}"',
                            f"holds DELETE, TRUNCATE or TRIGGER on {t}")
       for t in SIX for p in ("DELETE", "TRUNCATE", "TRIGGER")},
    "audit-delete": ('GRANT DELETE ON turab.audit_log TO "{r}"', "can rewrite audit_log"),
    "audit-update": ('GRANT UPDATE ON turab.audit_log TO "{r}"', "can rewrite audit_log"),
    "audit-update-column": ('GRANT UPDATE (action) ON turab.audit_log TO "{r}"',
                            "can rewrite audit_log"),
    "audit-truncate": ('GRANT TRUNCATE ON turab.audit_log TO "{r}"', "can rewrite audit_log"),
    "audit-trigger": ('GRANT TRIGGER ON turab.audit_log TO "{r}"', "can rewrite audit_log"),
    "temporary": (f'GRANT TEMPORARY ON DATABASE "{TEST_DB}" TO "{{r}}"',
                  "can create temporary tables"),
    "temporary-public": (f'GRANT TEMPORARY ON DATABASE "{TEST_DB}" TO PUBLIC',
                         "can create temporary tables"),
    "create": ('GRANT CREATE ON SCHEMA turab TO "{r}"', "can create objects in turab"),
}


def test_a_provisioned_role_is_accepted(role):
    assert _reasons(_url(role)) == []


@pytest.mark.parametrize("spoil", SPOILS)
def test_the_application_refuses(engine, database_url, role, spoil):
    """One power too many, one reason: that power's."""
    statement, reason = SPOILS[spoil]
    owner = engine.url.username
    with engine.begin() as c:
        c.execute(text(statement.format(r=role)))
    try:
        found = _reasons(_url(role))
        # An owner holds every privilege on what it owns, so more may be said.
        assert any(r.startswith(reason) for r in found), found
        if not spoil.startswith("owner"):
            assert len(found) == 1, found
    finally:
        with engine.begin() as c:
            c.execute(text(f'ALTER ROLE "{role}" NOSUPERUSER'))
            c.execute(text(f'ALTER VIEW turab.latest_match_reviews OWNER TO "{owner}"'))
            c.execute(text(f'ALTER FUNCTION turab.prevent_core_delete() OWNER TO "{owner}"'))
            c.execute(text(f'ALTER SCHEMA turab OWNER TO "{owner}"'))
            c.execute(text("DROP SEQUENCE IF EXISTS turab.k06_probe"))
            c.execute(text("DROP TYPE IF EXISTS turab.k06_probe_type"))
            c.execute(text(f'REVOKE TEMPORARY ON DATABASE "{TEST_DB}" FROM PUBLIC'))
        # An ownership returned leaves the view's grants as the owner had them.
        assert _provision(database_url, APP_ROLE).returncode == 0


def test_a_member_of_the_owner_is_refused(engine, role, scratch_role):  # noqa: F811
    group = scratch_role("group")
    with engine.begin() as c:
        c.execute(text(f'ALTER VIEW turab.latest_match_reviews OWNER TO "{group}"'))
        c.execute(text(f'GRANT "{group}" TO "{role}" WITH INHERIT FALSE, SET FALSE'))
    try:
        assert [r for r in _reasons(_url(role)) if "become the owner of" in r]
    finally:
        with engine.begin() as c:
            c.execute(text("ALTER VIEW turab.latest_match_reviews OWNER TO "
                           f'"{engine.url.username}"'))


@pytest.mark.parametrize("attributes, grant, reason", [
    ("SUPERUSER", None, "is, or can become, a superuser"),
    ("", 'GRANT DELETE ON turab.claims TO "{g}"', "holds DELETE, TRUNCATE or TRIGGER on claims"),
    ("", f'GRANT TEMPORARY ON DATABASE "{TEST_DB}" TO "{{g}}"', "can create temporary tables"),
], ids=["superuser", "delete", "temporary"])
def test_a_role_is_judged_by_what_it_can_become(
        engine, role, scratch_role, attributes, grant, reason):  # noqa: F811
    """A power not inherited is one SET ROLE away. The superuser here owns
    nothing of `turab`: being its member is not being the owner's."""
    group = scratch_role("reach", attributes)
    with engine.begin() as c:
        if grant:
            c.execute(text(grant.format(g=group)))
        c.execute(text(f'GRANT "{group}" TO "{role}" WITH INHERIT FALSE'))
    assert _reasons(_url(role)) == [reason]


def test_a_role_is_judged_by_who_connected(database_url):
    """`SET ROLE` limits a superuser only until it says RESET ROLE."""
    assert _reasons(database_url, connect_args={"options": f"-c role={APP_ROLE}"}) == [
        "is, or can become, a superuser"]


def test_a_role_is_judged_by_who_it_has_become(engine, role):
    """The other way round: a limited login the server turns into another."""
    from turab.db.app_role import privileged_reasons

    with engine.connect() as c:
        c.execute(text(f'SET LOCAL SESSION AUTHORIZATION "{role}"'))
        cursor = c.connection.cursor()
        assert privileged_reasons(cursor) == []
        cursor.close()
        c.rollback()
        c.execute(text(f'GRANT "{engine.url.username}" TO "{role}"'))
        c.execute(text(f'SET LOCAL SESSION AUTHORIZATION "{role}"'))
        c.execute(text(f'SET LOCAL ROLE "{engine.url.username}"'))
        cursor = c.connection.cursor()
        assert "is, or can become, a superuser" in privileged_reasons(cursor)
        cursor.close()
        c.rollback()


def test_every_new_connection_is_judged(engine, role):
    """Not the first alone: a role is spoiled while the application runs."""
    from turab.db.app_role import PrivilegedRoleRefused
    from turab.db.session import create_app_engine

    eng = create_app_engine(_url(role))
    try:
        with eng.connect() as first:
            first.execute(text("SELECT 1"))
            with engine.begin() as c:
                c.execute(text(f'GRANT DELETE ON turab.claims TO "{role}"'))
            with pytest.raises(PrivilegedRoleRefused):
                eng.connect()
    finally:
        eng.dispose()


def _connections(engine, user: str) -> int:
    with engine.connect() as c:
        return c.execute(text("SELECT count(*) FROM pg_stat_activity WHERE usename = :u "
                              "AND datname = :d"), {"u": user, "d": TEST_DB}).scalar_one()


def test_a_refused_connection_is_closed(engine, role):
    """A refusal repeated by every request must not fill the server."""
    from turab.db.app_role import PrivilegedRoleRefused
    from turab.db.session import create_app_engine

    with engine.begin() as c:
        c.execute(text(f'GRANT DELETE ON turab.claims TO "{role}"'))
    eng = create_app_engine(_url(role))
    kept = []
    try:
        for _ in range(5):
            with pytest.raises(PrivilegedRoleRefused) as caught:
                eng.connect()
            kept.append(caught)         # its traceback keeps every frame alive
        for _ in range(50):             # the server notices a closed socket soon after
            if not _connections(engine, role):
                break
            time.sleep(0.05)
        assert _connections(engine, role) == 0
    finally:
        eng.dispose()


def test_the_guard_closes_what_it_refuses(database_url):
    """By itself: the installed SQLAlchemy also closes it, another may not."""
    from turab.db import app_role

    raw = psycopg.connect(database_url.replace("+psycopg", ""))
    with pytest.raises(app_role.PrivilegedRoleRefused):
        app_role._judge(raw, None)
    assert raw.closed


def test_an_engine_already_in_use_is_judged_again(engine, database_url):
    """`create_app(engine=...)`: a connection opened before the guard was
    attached is not reused."""
    from turab.app import create_app

    ours = create_engine(database_url, future=True)
    try:
        with ours.connect() as c:
            c.execute(text("SELECT 1"))
        with TestClient(create_app(engine=ours), raise_server_exceptions=False) as client:
            assert client.get("/ready").status_code == 503
    finally:
        ours.dispose()


def test_the_guard_is_attached_once(app_engine, monkeypatch):
    from turab.app import create_app
    from turab.db import app_role

    calls = []
    monkeypatch.setattr(app_role, "privileged_reasons", lambda cursor: calls.append(1) or [])
    eng = app_role.guard(create_engine(app_engine.url, future=True))
    try:
        create_app(engine=eng)
        eng.connect().close()
    finally:
        eng.dispose()
    assert calls == [1]


def test_a_refusal_names_no_connection_detail(
        engine, scratch_role, ids, caplog):  # noqa: F811
    """The error, the log's lines and both answers; and nothing is written."""
    name = scratch_role("detail", f"SUPERUSER PASSWORD '{PASSWORD}'")
    from turab.app import create_app
    from turab.db.app_role import PrivilegedRoleRefused
    from turab.db.session import create_app_engine
    from turab.observability import JsonFormatter

    def rows():
        with engine.connect() as c:
            return c.execute(text("SELECT (SELECT count(*) FROM turab.requests), "
                                  "(SELECT count(*) FROM turab.idempotency_records), "
                                  "(SELECT count(*) FROM turab.audit_log)")).one()

    owners = create_app_engine(_url(name))
    before = rows()
    said = []
    try:
        with pytest.raises(PrivilegedRoleRefused) as caught:
            owners.connect()
        said.append(str(caught.value))
        with caplog.at_level(logging.DEBUG), \
                TestClient(create_app(engine=owners), raise_server_exceptions=False) as client:
            ready = client.get("/ready")
            asked = client.post("/requests", headers={
                "Authorization": f"Bearer {ids.ACC_OPERATOR}",
                "Idempotency-Key": uuid.uuid4().hex}, json={"intent": "SALE"})
        said += [ready.text, asked.text, *(JsonFormatter().format(r) for r in caplog.records
                                           if r.name.startswith("turab"))]
    finally:
        owners.dispose()
    assert ready.status_code == 503 and ready.json()["database"] == "unavailable"
    assert asked.status_code == 500
    assert rows() == before
    assert "is, or can become, a superuser" in said[0]
    for text_ in said:
        for detail in ("postgresql", TEST_DB, PGHOST, name, PASSWORD):
            assert detail not in text_


# --- the entry points --------------------------------------------------------

COMMANDS = {
    "backfill": ["db/ops/backfill_message_interactions.py"],
    "recovery": ["db/ops/recover_webhook_events.py", "--delay-seconds", "3600"],
    "freshness-request": ["db/dev/run_freshness_pass.py", "--limit", "1"],
    "freshness-property": ["db/dev/run_freshness_pass.py", "--kind", "property", "--limit", "1"],
}


def _command(url: str, name: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *COMMANDS[name]], cwd=REPO_ROOT, capture_output=True,
                          text=True, env={**os.environ, "TURAB_DATABASE_URL": url})


@pytest.mark.parametrize("name", COMMANDS)
def test_an_operator_command_refuses_the_owner(database_url, name):
    done = _command(database_url, name)
    assert done.returncode != 0 and "is, or can become, a superuser" in done.stderr, done.stderr


@pytest.mark.parametrize("name", COMMANDS)
def test_an_operator_command_works_under_the_limited_role(app_database_url, name):
    done = _command(app_database_url, name)
    assert done.returncode == 0, done.stderr


def test_the_freshness_pass_moves_a_request_under_the_limited_role(
        engine, app_database_url, ids):
    rid = _committed_active_request(engine, ids, confirmed_days_ago=40)
    done = subprocess.run([sys.executable, "db/dev/run_freshness_pass.py"], cwd=REPO_ROOT,
                          capture_output=True, text=True,
                          env={**os.environ, "TURAB_DATABASE_URL": app_database_url})
    assert done.returncode == 0, done.stderr
    assert _status(engine, rid) == "NEEDS_CONFIRMATION"


def test_the_application_built_from_the_environment_is_guarded(database_url, monkeypatch):
    from turab.app import create_app

    monkeypatch.setenv("TURAB_DATABASE_URL", database_url)
    app = create_app()
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            assert client.get("/ready").status_code == 503
    finally:
        app.state.engine.dispose()


def test_no_engine_is_built_outside_the_guard():
    """`create_engine` is called in `src` once, inside `create_app_engine`; and
    in `db/ops` by the two commands that are the owner's: the provisioning, and
    the erasure of archived content (J03). The
    driver itself is called by one command, which counts rows in a read-only
    transaction and takes no address of the application's."""
    calls = {str(p.relative_to(REPO_ROOT)): p.read_text().count("create_engine(")
             for d in ("src", "db/ops") for p in (REPO_ROOT / d).rglob("*.py")}
    assert {f: n for f, n in calls.items() if n} == {
        "src/turab/db/session.py": 1, "db/ops/provision_app_role.py": 1,
        "db/ops/erase_archived_content.py": 1}
    assert [str(p.relative_to(REPO_ROOT)) for d in ("src", "db/ops")
            for p in (REPO_ROOT / d).rglob("*.py") if "psycopg.connect(" in p.read_text()
            ] == ["db/ops/count_webhook_events.py"]
    assert "create_engine(" not in (REPO_ROOT / "db/dev/run_freshness_pass.py").read_text()


def test_the_fixtures_keep_the_two_roles_apart(engine, app_engine):
    with engine.connect() as c, app_engine.connect() as a:
        assert c.execute(text("SELECT current_user")).scalar_one() != APP_ROLE
        assert a.execute(text("SELECT current_user")).scalar_one() == APP_ROLE


# --- the development database -------------------------------------------------

@pytest.fixture
def reset():
    """`db/dev/reset_db.sh` on a database of this test's own."""
    name = f"{TEST_DB}_k06reset"
    env = {k: v for k, v in os.environ.items() if k != "TURAB_DATABASE_URL"}
    env |= {"PGHOST": PGHOST, "PGUSER": PGUSER, "PGPASSWORD": PGPASSWORD, "PGDATABASE": name}

    def run(**more) -> str:
        done = subprocess.run(["bash", "db/dev/reset_db.sh"], cwd=REPO_ROOT, env=env | more,
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout

    yield name, run
    subprocess.run(["dropdb", "--if-exists", name], env=env, check=True, capture_output=True)


def test_a_reset_database_accepts_the_application_and_refuses_the_owner(reset):
    name, run = reset
    assert f"Provisioning the application's role: {APP_ROLE}" in run()
    at = f"{PGHOST}/{name}"
    assert _reasons(f"postgresql+psycopg://{APP_ROLE}:{APP_PASSWORD}@{at}") == []
    assert _reasons(f"postgresql+psycopg://{PGUSER}:{PGPASSWORD}@{at}") == ["is, or can become, a superuser"]


def test_a_database_reset_to_an_earlier_revision_is_not_provisioned(reset):
    """The matrix is head's: an earlier revision has not all its tables."""
    name, run = reset
    assert "Provisioning" not in run(TURAB_RESET_REVISION="0008_communication_records")
    owner = create_engine(f"postgresql+psycopg://{PGUSER}:{PGPASSWORD}@{PGHOST}/{name}")
    try:
        with owner.connect() as c:
            assert not c.execute(text("SELECT has_schema_privilege(:r, 'turab', 'USAGE')"),
                                 {"r": APP_ROLE}).scalar_one()
    finally:
        owner.dispose()
