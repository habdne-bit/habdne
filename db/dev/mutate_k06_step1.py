"""K06 step 1, the role's matrix and the command: which test refuses which
weakening.

    .venv/bin/python db/dev/mutate_k06_step1.py [A1 C5 ...] > /outside/the/tree.txt

A1-A15 give the application one privilege too many, in the matrix, so that the
command's own reading of the catalog agrees with it: only K06's tests can
object. C1-C22 weaken the command.

**Not here, with the reason:** the removal of each UPDATE and DELETE grant, one
by one. Only a request served under this role can miss a privilege, and the
application is moved to it in step 2: `mutate_k06_step2.py`.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROLE = "src/turab/db/app_role.py"
OPS = "db/ops/provision_app_role.py"
TESTS = "tests/test_k06_application_role.py"
SIX = ("requests", "properties", "property_offers", "claims", "resolved_values",
       "opportunities")

_DELETE = 'DELETE = frozenset({"idempotency_records"})\n'
_MATRIX = "            | {(s, None, \"USAGE\") for s in SEQUENCES})\n"


def _more(table: str, privilege: str) -> tuple[str, str]:
    return (_MATRIX, '            | {(s, None, "USAGE") for s in SEQUENCES}\n'
                     f'            | {{("{table}", None, "{privilege}")}})\n')


MUTATIONS = [
 *[(f"A{i} DELETE granted on {t}", ROLE, _DELETE,
    f'DELETE = frozenset({{"idempotency_records", "{t}"}})\n')
   for i, t in enumerate(SIX, 1)],
 *[(f"A{i} TRUNCATE granted on {t}", ROLE, *_more(t, "TRUNCATE")) for i, t in enumerate(SIX, 7)],
 ("A13 DELETE granted on audit_log", ROLE, _DELETE,
  'DELETE = frozenset({"idempotency_records", "audit_log"})\n'),
 ("A14 UPDATE granted on audit_log", ROLE, 'UPDATE = frozenset({\n    "claims",',
  'UPDATE = frozenset({\n    "audit_log", "claims",'),
 ("A15 TRIGGER granted on requests", ROLE, *_more("requests", "TRIGGER")),
 ("C1 PUBLIC keeps TEMPORARY", OPS, "REVOKE CREATE, TEMPORARY ON DATABASE",
  "REVOKE CREATE ON DATABASE"),
 ("C2 PUBLIC's privileges left", OPS, 'for who in (quote(role), "PUBLIC"):',
  "for who in (quote(role),):"),
 ("C3 the role's own extras left", OPS, 'for who in (quote(role), "PUBLIC"):',
  'for who in ("PUBLIC",):'),
 ("C4 the schema public left", OPS, 'for schema in (app_role.SCHEMA, "public"):',
  "for schema in (app_role.SCHEMA,):"),
 ("C5 CREATE on the schemas left", OPS,
  '            conn.execute(text(f"REVOKE CREATE ON SCHEMA {schema} FROM {who}"))\n', ""),
 ("C6 the catalog not read back", OPS, "    if wrong:\n", "    if False:\n"),
 ("C7 columns not read back", OPS, "aclexplode(t.attacl) a\n         WHERE c.relnamespace",
  "aclexplode(t.attacl) a\n         WHERE t.attname = 'x' AND c.relnamespace"),
 ("C8 the database and schemas not read back", OPS, "    if more:\n", "    if False:\n"),
 ("C9 a superuser accepted", OPS, '"rolsuper": "SUPERUSER", ', ""),
 ("C10 CREATEDB accepted", OPS, '"rolcreatedb": "CREATEDB", ', ""),
 ("C11 CREATEROLE accepted", OPS, '"rolcreaterole": "CREATEROLE",\n', "\n"),
 ("C12 BYPASSRLS accepted", OPS, '"rolbypassrls": "BYPASSRLS", ', ""),
 ("C13 REPLICATION accepted", OPS, ', "rolreplication": "REPLICATION"', ""),
 ("C14 an owner accepted", OPS, "    if owned:\n", "    if False:\n"),
 ("C15 a member of another role accepted", OPS, "    if groups:\n", "    if False:\n"),
 ("C16 a relation nobody decided accepted", OPS, "    if undecided:\n", "    if False:\n"),
 ("C17 a relation that is absent not named", OPS, "    if absent:\n", "    if False:\n"),
 ("C18 each statement kept by itself", OPS, "        with engine.begin() as conn:\n",
  '        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:\n'),
 ("C19 the driver's text printed", OPS, "the database answered {code}", "{e}"),
 ("C20 a role's absence not named", OPS, "    if row is None:\n", "    if False:\n"),
 ("C21 no address needed", OPS, "    if not url:\n", "    if False:\n"),
 ("C22 the lock-only tables granted whole", ROLE,
  'what = f"{privilege} ({column})" if column else privilege', "what = privilege"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — K06 step 1: the application role's matrix, and the command",
                    TESTS, MUTATIONS, sys.argv[1:])
    sys.exit(1 if survivors else 0)
