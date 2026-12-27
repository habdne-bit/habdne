"""K06 step 2, the guard: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_k06_step2.py [G1 G5 ...] > /outside/the/tree.txt

G1-G31, against `tests/test_k06_guard.py`. The privileges themselves are
`mutate_k06_grants.py`'s.

**A mutation that removes the guard from the application is also refused by
nothing else in the suite:** every other test is given the limited role.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROLE = "src/turab/db/app_role.py"
SESSION = "src/turab/db/session.py"
APP = "src/turab/app.py"
PASS = "db/dev/run_freshness_pass.py"
RESET = "db/dev/reset_db.sh"
TESTS = "tests/test_k06_guard.py"

MUTATIONS = [
 # the five conditions
 ("G1 a superuser accepted", ROLE,
  '    if superuser:\n        return ["is, or can become, a superuser"]       # which implies every other\n',
  "    if superuser:\n        return []\n"),
 ("G2 an owner accepted", ROLE, "    if owner:\n", "    if False:\n"),
 ("G3 a power on the six accepted", ROLE, " on {t}\" for t in tables]", " on {t}\" for t in ()]"),
 ("G4 a rewritten audit log accepted", ROLE, "    if audit:\n", "    if False:\n"),
 ("G5 temporary tables accepted", ROLE, "    if temporary:\n", "    if False:\n"),
 ("G6 objects in turab accepted", ROLE, "    if create:\n", "    if False:\n"),
 # what each condition covers
 ("G7 what it can become not judged", ROLE, "pg_has_role(session_user, oid, 'MEMBER')",
  "rolname IN (session_user, current_user)"),
 ("G8 only who it has become is judged", ROLE, "pg_has_role(session_user, oid, 'MEMBER')",
  "pg_has_role(current_user, oid, 'MEMBER')"),
 ("G9 only what it inherits is judged", ROLE, "pg_has_role(session_user, oid, 'MEMBER')",
  "pg_has_role(session_user, oid, 'USAGE')"),
 ("G10 the schema's owner accepted", ROLE,
  "SELECT nspowner AS owner FROM pg_namespace WHERE nspname = '{SCHEMA}'",
  "SELECT 0::oid AS owner"),
 ("G11 a relation's owner accepted", ROLE, "UNION SELECT relowner FROM pg_class WHERE",
  "UNION SELECT relowner FROM pg_class WHERE false AND"),
 ("G12 a function's owner accepted", ROLE, "UNION SELECT proowner FROM pg_proc WHERE",
  "UNION SELECT proowner FROM pg_proc WHERE false AND"),
 ("G13 DELETE on the six accepted", ROLE, "t, 'DELETE, TRUNCATE, TRIGGER')",
  "t, 'TRUNCATE, TRIGGER')"),
 ("G14 TRUNCATE on the six accepted", ROLE, "t, 'DELETE, TRUNCATE, TRIGGER')",
  "t, 'DELETE, TRIGGER')"),
 ("G15 TRIGGER on the six accepted", ROLE, "t, 'DELETE, TRUNCATE, TRIGGER')",
  "t, 'DELETE, TRUNCATE')"),
 ("G16 one of the six not judged", ROLE, "(list(PROTECTED),)", "(list(PROTECTED[1:]),)"),
 ("G17 a column of the audit log not judged", ROLE, "has_any_column_privilege(oid,",
  "has_table_privilege(oid,"),
 ("G18 TRUNCATE of the audit log accepted", ROLE,
  ".audit_log', 'DELETE, TRUNCATE, TRIGGER')", ".audit_log', 'DELETE, TRIGGER')"),
 ("G19 TRIGGER on the audit log accepted", ROLE,
  ".audit_log', 'DELETE, TRUNCATE, TRIGGER')", ".audit_log', 'DELETE, TRUNCATE')"),
 ("G20 DELETE of the audit log accepted", ROLE,
  ".audit_log', 'DELETE, TRUNCATE, TRIGGER')", ".audit_log', 'TRUNCATE, TRIGGER')"),
 # where and when it is asked
 ("G31 a refused connection left open", ROLE,
  "        connection.close()      # not every SQLAlchemy 2 closes one refused here\n", ""),
 ("G21 our own engine not judged", SESSION, "return guard(create_engine(", "return (create_engine("),
 ("G22 an engine given to create_app not judged", APP, "guard(engine or create_app_engine())",
  "engine or create_app_engine()"),
 ("G23 only the first connection judged", ROLE, 'event.listen(engine, "connect", _judge)',
  'event.listen(engine, "connect", _judge, once=True)'),
 ("G24 judged twice", ROLE, 'event.listen(engine, "connect", _judge)',
  'event.listen(engine, "connect", lambda c, r: _judge(c, r))'),
 ("G25 the connections already open kept", ROLE, "    engine.dispose()\n", ""),
 ("G26 a type's owner accepted", ROLE, "UNION SELECT typowner FROM pg_type WHERE",
  "UNION SELECT typowner FROM pg_type WHERE false AND"),
 ("G27 the refusal names the connection", ROLE,
  'return ["is, or can become, a superuser"]',
  'return [f"is, or can become, a superuser, {cursor.connection.info.user}"]'),
 ("G28 the freshness pass not judged", PASS, "create_app_engine(url) ",
  "__import__('sqlalchemy').create_engine(url) "),
 ("G29 a reset database not provisioned", RESET,
  '--role turab_app\nfi', '--help > /dev/null\nfi'),
 ("G30 an earlier revision provisioned", RESET,
  'if [[ "${TURAB_RESET_REVISION:-head}" == head ]]; then', "if true; then"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — K06 step 2: the application refuses a stronger role",
                    TESTS, MUTATIONS, sys.argv[1:])
    sys.exit(1 if survivors else 0)
