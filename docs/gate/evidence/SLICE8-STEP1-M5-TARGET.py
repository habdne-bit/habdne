"""Slice 8 step 1: M5 repeated on the database 0009 is applied to (plan §6.5,
"Before `0009` is applied: M5 repeated on the target database, its counts
recorded"; §6.6).

There is no deployed database (R-1 UNMET). The target measured here is the
development database as a real one is built BEFORE 0009 exists: the base
commit's own `db/dev/reset_db.sh --fixtures` (frozen schema, seed, stamp,
upgrade to that commit's head, 0008), run by the caller in a worktree of the
base. This script then counts M5's rows (the queries of
`SLICE8-PLAN-MEASUREMENTS.py`'s `_counts`, unchanged), applies `0009` through
Alembic from this tree, and counts again.

    PGHOST=127.0.0.1 PGUSER=turab PGPASSWORD=turab \
      .venv/bin/python docs/gate/evidence/SLICE8-STEP1-M5-TARGET.py <database>

Counts only: no row's content is printed.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[3]
HOST = os.environ.get("PGHOST", "127.0.0.1")
USER = os.environ.get("PGUSER", "turab")
PASSWORD = os.environ.get("PGPASSWORD", "turab")

QUERIES = [
    ("SELECT status::text, count(*) FROM external_leads GROUP BY 1 ORDER BY 1", "leads by status"),
    ("SELECT count(*) FROM external_leads WHERE party_id IS NOT NULL "
     "OR converted_request_id IS NOT NULL OR converted_property_id IS NOT NULL "
     "OR last_contact_at IS NOT NULL OR close_reason_code IS NOT NULL",
     "leads with any workflow column set"),
    ("SELECT status::text, count(*) FROM interests GROUP BY 1 ORDER BY 1", "interests by status"),
    ("SELECT count(*) FROM (SELECT party_id, property_id FROM interests "
     "WHERE status = 'ACTIVE' GROUP BY 1, 2 HAVING count(*) > 1) d",
     "ACTIVE interest pairs held twice"),
    ("SELECT count(*) FROM reason_codes WHERE code LIKE 'LEAD\\_%'", "reason codes named LEAD_*"),
    ("SELECT to_regclass('turab.external_lead_contact_attempts')::text",
     "table external_lead_contact_attempts"),
]


def counts(db: str) -> None:
    with psycopg.connect(f"host={HOST} user={USER} password={PASSWORD} dbname={db}") as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        conn.execute("SET search_path TO turab, public")
        version = conn.execute("SELECT version_num FROM public.alembic_version").fetchone()[0]
        print(f"    alembic version: {version}")
        for sql, label in QUERIES:
            rows = conn.execute(sql).fetchall()
            value = rows[0][0] if len(rows) == 1 and len(rows[0]) == 1 else rows
            print(f"    {label}: {value if value not in ([], None) else 'none'}")
        conn.rollback()


def main(db: str) -> int:
    print(f"M5 on {db}, before 0009:")
    counts(db)
    exe = ROOT / ".venv" / "bin" / "alembic"
    run = subprocess.run(
        [str(exe) if exe.exists() else "alembic", "upgrade", "head"], cwd=ROOT,
        capture_output=True, text=True,
        env={**os.environ, "TURAB_DATABASE_URL":
             f"postgresql+psycopg://{USER}:{PASSWORD}@{HOST}/{db}"})
    print(f"alembic upgrade head: exit {run.returncode}")
    for line in (run.stdout + run.stderr).splitlines():
        if "Running upgrade" in line:
            print("    " + line.split("] ", 1)[-1])
    print(f"M5 on {db}, after 0009:")
    counts(db)
    return run.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
