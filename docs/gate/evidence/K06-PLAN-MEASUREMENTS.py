"""K06 plan: the facts it rests on, measured before any code. Not part of the
suite: run as a test file of a throwaway worktree. It creates a probe role with
the plan's matrix (its password guards nothing: synthetic data, a local server),
and drops it at the end. Every attempt is rolled back."""
import time, psycopg, pytest
from sqlalchemy import text
from tests.conftest import PGHOST, PGUSER, PGPASSWORD, TEST_DB
from tests.test_slice5_step5 import client, sink  # noqa
from tests.test_slice5_step4 import _opportunity

R = str.split
INSERT=R("""ai_proposal_decisions ai_proposals audit_log claims communication_messages communication_threads
consent_grants contact_points evidence_artifacts external_lead_contact_attempts external_leads idempotency_records
interactions interests match_candidates match_criterion_results match_diagnostic_runs match_reviews observations
opportunities opportunity_responses parties party_contact_points party_property_relations properties
property_attributes property_identity_aliases property_identity_candidates property_images property_offer_sources
property_offers record_claim_events request_criteria requests resolved_values resource_consent_bindings sources
task_completion_events tasks user_account_roles verification_events webhook_events""")
UPDATE=R("""communication_messages communication_threads consent_grants external_leads idempotency_records
opportunities parties party_contact_points party_property_relations properties property_identity_candidates
property_offer_sources property_offers request_criteria requests resolved_values tasks user_accounts webhook_events
claims property_attributes contact_points""")
DELETE=["idempotency_records"]
LOCK={"ai_proposals":"proposal_id","match_candidates":"match_id","resource_consent_bindings":"consent_binding_id","observations":"observation_id"}
def sql(role, lock=()):
    o=[f"GRANT USAGE ON SCHEMA turab TO {role}", f"GRANT SELECT ON ALL TABLES IN SCHEMA turab TO {role}",
       f"GRANT USAGE ON SEQUENCE turab.audit_log_audit_id_seq TO {role}"]
    for v,l in (("INSERT",INSERT),("UPDATE",[*UPDATE,*lock]),("DELETE",DELETE)):
        o.append(f"GRANT {v} ON "+", ".join("turab."+t for t in l)+f" TO {role}")
    o+=[f"GRANT UPDATE ({c}) ON turab.{t} TO {role}" for t,c in LOCK.items()]
    o.append("DO $$ BEGIN EXECUTE format('REVOKE TEMPORARY ON DATABASE %I FROM PUBLIC', current_database()); END $$")
    return ";\n".join(o)+";"

SIX = ["requests", "properties", "property_offers", "claims", "resolved_values", "opportunities"]
OWNER = dict(user=PGUSER, password=PGPASSWORD)
PROBE = dict(user="turab_app_probe", password="probe")

def say(k, v): print(f"MEASURE {k}: {v}")

def attempt(who, *stmts):
    """Run the statements in one transaction, report the last, roll back."""
    with psycopg.connect(host=PGHOST, dbname=TEST_DB, **who) as c:
        try:
            for s in stmts: cur = c.execute(s)
            n = cur.rowcount
            c.rollback(); return f"ACCEPTED ({n})" if n >= 0 else "ACCEPTED"
        except psycopg.Error as e:
            c.rollback(); return f"refused {e.sqlstate} {e.diag.message_primary}"

@pytest.fixture
def probe(engine):
    with psycopg.connect(host=PGHOST, dbname=TEST_DB, autocommit=True, **OWNER) as c:
        c.execute("CREATE ROLE turab_app_probe LOGIN PASSWORD 'probe' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT")
        try:
            c.execute(sql("turab_app_probe"))
            yield
        finally:
            c.execute("DROP OWNED BY turab_app_probe; DROP ROLE turab_app_probe")

def test_all(client, engine, ids, probe):
    _opportunity(client, engine, ids)
    with engine.begin() as c:  # the fixture world resolves nothing: one row, by SQL
        c.execute(text("INSERT INTO turab.resolved_values (property_id, attribute_code, resolved_value) "
                       "SELECT property_id, 'ROOMS', '4' FROM turab.properties LIMIT 1"))
    with engine.connect() as c:
        rows = {t: c.execute(text(f"SELECT count(*) FROM turab.{t}")).scalar() for t in SIX}
        say("rows present", rows); assert all(rows.values())
        say("role", tuple(c.execute(text("SELECT current_user, rolsuper FROM pg_roles WHERE rolname=current_user")).one()))
    for label, who in (("M1 today's role", OWNER), ("M2 probe role", PROBE)):
        for t in SIX:
            q = f"turab.{t}"
            say(f"{label} {t} DELETE", attempt(who, f"DELETE FROM {q}"))
            say(f"{label} {t} DISABLE TRIGGER then count", attempt(who, f"ALTER TABLE {q} DISABLE TRIGGER USER", f"SELECT count(*) FROM {q}"))
            say(f"{label} {t} replica then DELETE", attempt(who, "SET LOCAL session_replication_role = replica", f"DELETE FROM {q}"))
            say(f"{label} {t} TRUNCATE CASCADE", attempt(who, f"TRUNCATE {q} CASCADE"))
            say(f"{label} {t} DROP TABLE CASCADE", attempt(who, f"DROP TABLE {q} CASCADE"))
        say(f"{label} replace the guard function", attempt(who, "CREATE OR REPLACE FUNCTION turab.prevent_core_delete() RETURNS trigger LANGUAGE plpgsql AS 'BEGIN RETURN OLD; END'"))
        say(f"{label} CREATE TRIGGER on requests", attempt(who, "CREATE TRIGGER x BEFORE DELETE ON turab.requests FOR EACH ROW EXECUTE FUNCTION turab.prevent_core_delete()"))
        say(f"{label} CREATE TABLE in turab", attempt(who, "CREATE TABLE turab.x (a int)"))
        say(f"{label} CREATE TABLE in public", attempt(who, "CREATE TABLE public.x (a int)"))
        say(f"{label} CREATE TEMP TABLE", attempt(who, "CREATE TEMP TABLE x (a int)"))
        say(f"{label} SET ROLE to the owner", attempt(who, f"SET ROLE {PGUSER}"))
        say(f"{label} DELETE audit_log", attempt(who, "DELETE FROM turab.audit_log"))
        say(f"{label} UPDATE audit_log", attempt(who, "UPDATE turab.audit_log SET action = action"))
        say(f"{label} DELETE parties", attempt(who, "DELETE FROM turab.parties"))
        say(f"{label} read alembic_version", attempt(who, "SELECT * FROM public.alembic_version"))
    # M3: a temporary table named like the audit log, and an audited change.
    shadow = ["CREATE TEMP TABLE audit_log (LIKE turab.audit_log INCLUDING DEFAULTS)",
              "SET LOCAL search_path = turab, public",
              "UPDATE turab.requests SET budget_max_dzd = budget_max_dzd + 1 WHERE budget_max_dzd IS NOT NULL"]
    def diverted():
        with psycopg.connect(host=PGHOST, dbname=TEST_DB, **PROBE) as c:
            try:
                before = c.execute("SELECT count(*) FROM turab.audit_log").fetchone()[0]
                for s in shadow: c.execute(s)
                real = c.execute("SELECT count(*) FROM turab.audit_log").fetchone()[0] - before
                temp = c.execute("SELECT count(*) FROM pg_temp.audit_log").fetchone()[0]
                return f"rows written to the real audit log {real}, to the temporary one {temp}"
            except psycopg.Error as e: return f"refused {e.sqlstate} {e.diag.message_primary}"
            finally: c.rollback()
    with psycopg.connect(host=PGHOST, dbname=TEST_DB, autocommit=True, **OWNER) as c:
        c.execute(f'GRANT TEMPORARY ON DATABASE "{TEST_DB}" TO PUBLIC')  # PostgreSQL's default
    say("M3 probe role, audit log shadowed by a temporary table", diverted())
    with psycopg.connect(host=PGHOST, dbname=TEST_DB, autocommit=True, **OWNER) as c:
        c.execute(f'REVOKE TEMPORARY ON DATABASE "{TEST_DB}" FROM PUBLIC')
    say("M3 the same after REVOKE TEMPORARY FROM PUBLIC", diverted())
    with psycopg.connect(host=PGHOST, dbname=TEST_DB, **PROBE) as c:
        n = 200; t0 = time.perf_counter()
        for _ in range(n):
            c.execute("SELECT rolsuper FROM pg_roles WHERE rolname IN (session_user, current_user)").fetchall()
        say("M4 one role check, mean ms", round((time.perf_counter() - t0) / n * 1000, 2))
