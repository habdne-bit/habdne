#!/usr/bin/env python3
"""Give the application's role its privileges, and take back every other (K06).

    TURAB_DATABASE_URL=<the OWNER's> .venv/bin/python db/ops/provision_app_role.py --role turab_app

An operator's command, run by the owner of the schema after every
`alembic upgrade head`. Plan: `docs/gate/K06_PLAN.md` §4.

**It creates no role and reads no password.** Whoever runs the server creates
the role: `CREATE ROLE turab_app LOGIN`, and sets its password there.

**What it does,** in one transaction:
1. refuses the role if it is missing, holds a power of the server's, owns
   anything (in any database of the server), or is a member of another role;
2. refuses if a relation of `turab` is not in the matrix, or the reverse;
3. revokes what the role and PUBLIC hold on the tables, sequences, schemas and
   the database. PUBLIC loses TEMPORARY: a temporary table named `audit_log`
   is found before the real one, and diverted the audit trail (plan, F4);
4. grants the matrix of `turab/db/app_role.py`;
5. reads the catalog back. Any difference, and nothing is kept.

It can be run again at any time: the result depends on the matrix alone.

Exit status: 0 when the catalog equals the matrix; 2 when refused, nothing
changed. It prints counts and names of roles and tables, never the connection.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.exc import SQLAlchemyError  # noqa: E402

from turab.db import app_role  # noqa: E402

#: Powers of the server's that no matrix can take back.
ATTRIBUTES = {"rolsuper": "SUPERUSER", "rolcreatedb": "CREATEDB", "rolcreaterole": "CREATEROLE",
              "rolbypassrls": "BYPASSRLS", "rolreplication": "REPLICATION"}


class Refused(Exception):
    """Nothing is changed."""


def check_role(conn, role: str) -> None:
    row = conn.execute(text(f"SELECT oid, {', '.join(ATTRIBUTES)} FROM pg_roles "
                            "WHERE rolname = :r"), {"r": role}).mappings().first()
    if row is None:
        raise Refused(f"the role {role} does not exist; this command creates none")
    held = [name for column, name in ATTRIBUTES.items() if row[column]]
    if held:
        raise Refused(f"the role {role} is {', '.join(held)}")
    owned = conn.execute(text(
        "SELECT count(*) FROM pg_shdepend WHERE refclassid = 'pg_authid'::regclass "
        "AND refobjid = :o AND deptype = 'o'"), {"o": row["oid"]}).scalar_one()
    if owned:
        raise Refused(f"the role {role} owns {owned} object(s): an owner can undo any refusal")
    groups = conn.execute(text(
        "SELECT roleid::regrole::text FROM pg_auth_members WHERE member = :o ORDER BY 1"),
        {"o": row["oid"]}).scalars().all()
    if groups:
        raise Refused(f"the role {role} is a member of {', '.join(groups)}")


def check_relations(conn) -> None:
    there = set(conn.execute(text(
        "SELECT relname FROM pg_class WHERE relnamespace = CAST(:s AS regnamespace) "
        "AND relkind IN ('r', 'v', 'm', 'p', 'f')"), {"s": app_role.SCHEMA}).scalars())
    undecided, absent = there - app_role.decided(), app_role.decided() - there
    if undecided:
        raise Refused(f"not in the matrix: {', '.join(sorted(undecided))}")
    if absent:
        raise Refused(f"in the matrix and not in the database: {', '.join(sorted(absent))}")


def revoke(conn, role: str) -> None:
    quote = conn.dialect.identifier_preparer.quote_identifier
    database = quote(conn.execute(text("SELECT current_database()")).scalar_one())
    for who in (quote(role), "PUBLIC"):
        for schema in (app_role.SCHEMA, "public"):
            conn.execute(text(f"REVOKE ALL ON ALL TABLES IN SCHEMA {schema} FROM {who}"))
            conn.execute(text(f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA {schema} FROM {who}"))
            conn.execute(text(f"REVOKE CREATE ON SCHEMA {schema} FROM {who}"))
        conn.execute(text(f"REVOKE CREATE, TEMPORARY ON DATABASE {database} FROM {who}"))


def read_back(conn, role: str) -> None:
    """The catalog, the role's own privileges and PUBLIC's, against the matrix."""
    held = {tuple(r) for r in conn.execute(text("""
        WITH who AS (SELECT oid FROM pg_roles WHERE rolname = :r UNION ALL SELECT 0)
        SELECT c.relname, NULL, a.privilege_type
          FROM pg_class c, aclexplode(c.relacl) a
         WHERE c.relnamespace = CAST(:s AS regnamespace) AND a.grantee IN (TABLE who)
        UNION
        SELECT c.relname, t.attname, a.privilege_type
          FROM pg_class c JOIN pg_attribute t ON t.attrelid = c.oid, aclexplode(t.attacl) a
         WHERE c.relnamespace = CAST(:s AS regnamespace) AND a.grantee IN (TABLE who)
        """), {"r": role, "s": app_role.SCHEMA})}
    wrong = held ^ app_role.matrix()
    if wrong:
        raise Refused("the catalog differs from the matrix: " + ", ".join(
            f"{p} on {t}{f'({c})' if c else ''} {'extra' if (t, c, p) in held else 'missing'}"
            for t, c, p in sorted(wrong, key=str)))
    more = conn.execute(text("""
        SELECT concat_ws(', ',
          CASE WHEN has_database_privilege(:r, current_database(), 'TEMPORARY')
               THEN 'TEMPORARY on the database' END,
          CASE WHEN has_database_privilege(:r, current_database(), 'CREATE')
               THEN 'CREATE on the database' END,
          CASE WHEN has_schema_privilege(:r, :s, 'CREATE') THEN 'CREATE on ' || :s END,
          CASE WHEN has_schema_privilege(:r, 'public', 'CREATE') THEN 'CREATE on public' END)
        """), {"r": role, "s": app_role.SCHEMA}).scalar_one()
    if more:
        raise Refused(f"the role {role} still holds {more}")


def provision(conn, role: str) -> None:
    check_role(conn, role)
    check_relations(conn)
    revoke(conn, role)
    for statement in app_role.grant_statements(role):
        conn.execute(text(statement))
    read_back(conn, role)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--role", required=True, help="the application's role, already created")
    role = parser.parse_args(argv).role
    url = os.environ.get("TURAB_DATABASE_URL")
    if not url:
        print("refused: TURAB_DATABASE_URL is not set; give the owner's", file=sys.stderr)
        return 2
    engine = create_engine(url, future=True, hide_parameters=True)
    try:
        with engine.begin() as conn:
            provision(conn, role)
    except Refused as e:
        print(f"refused, nothing changed: {e}", file=sys.stderr)
        return 2
    except SQLAlchemyError as e:
        # The driver's text can name the host and the user; its code cannot.
        code = getattr(getattr(e, "orig", None), "sqlstate", None) or "no connection"
        print(f"refused, nothing changed: the database answered {code}", file=sys.stderr)
        return 2
    finally:
        engine.dispose()
    print(f"{role}: {len(app_role.matrix())} privileges on {len(app_role.decided())} relations, "
          "as the matrix says")
    return 0


if __name__ == "__main__":
    sys.exit(main())
