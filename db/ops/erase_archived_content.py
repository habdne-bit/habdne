#!/usr/bin/env python3
"""Erase the content of archived messages that may no longer be kept (J03).

    TURAB_DATABASE_URL=<the OWNER's> .venv/bin/python db/ops/erase_archived_content.py [--check]

An operator's command, **run every day**, by the owner of the tables: the application's role may
not change a message's content (`turab/db/app_role.py`). Plan: `docs/gate/J03_PLAN.md` §6.

**What it does,** in one transaction:
1. erases `body_text` and `media_ref` of every message that `retention.DUE` names: its period
   has ended, or the consent it was stored under was revoked. The message stays, with the reason
   and the time (migration `0014`), and one audit row, which holds no content;
2. deletes the expired records that recognize a repeated request: each keeps a digest of the
   whole request, a typed message included.
Then it runs VACUUM on both tables: "an UPDATE or DELETE of a row does not immediately remove the
old version of the row" (PostgreSQL 16, §25.1.2).

What is due is already hidden from every reader: `retention.READABLE`, the same rule. A
revocation or a message committed while it runs is left for the next run.

**`--check` changes nothing.** It counts what is late: content whose consent was revoked more than
ten days ago, and what ended by itself more than a day ago.

**It does not reach** a backup, a copy of the server's log of changes, or WhatsApp's own copy
(the plan, §7).

Exit status: 0 when done, or when nothing is late; 1 when `--check` finds something late, or when
the erasure was done and VACUUM was not; 2 when refused, nothing erased. It prints the rule's
version and counts: no message, no id, no content, no address.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.exc import SQLAlchemyError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from turab.db.session import audited_transaction  # noqa: E402
from turab.services import audit_rows, retention  # noqa: E402

MESSAGES = "communication_messages"
REASONS = ("CONSENT_REVOKED", "PERIOD_ENDED")


def erase(session: Session) -> dict[str, int]:
    done = {f"erased {reason}": 0 for reason in REASONS}
    context = {"trace_id": f"erasure-{uuid.uuid4().hex}", "operation": "erase_archived_content",
               "retention_rule": retention.VERSION}
    # READ COMMITTED: a message that another transaction holds is waited for, and judged again.
    with audited_transaction(session, None, context, require_actor=False,
                             isolation="READ COMMITTED"):
        due = session.execute(text(
            f"{retention.DUE} ORDER BY m.message_id FOR UPDATE OF m")).all()
        for message, reason, _latest in due:
            before = audit_rows.row_json(session, MESSAGES, message)
            session.execute(text("""
                UPDATE turab.communication_messages
                   SET body_text = NULL, media_ref = NULL,
                       metadata = metadata || jsonb_build_object('content_archived', false,
                           'content_erased_reason', CAST(:reason AS text),
                           'content_erased_at', now())
                 WHERE message_id = :m"""), {"m": message, "reason": reason})
            audit_rows.write(session, MESSAGES, message, "UPDATE", before,
                             audit_rows.row_json(session, MESSAGES, message))
            done[f"erased {reason}"] += 1
        done["expired replay records"] = session.execute(
            text(f"DELETE {retention.EXPIRED_REPLAYS}")).rowcount
    return done


def late(session: Session) -> dict[str, int]:
    found = {f"overdue {reason}": 0 for reason in REASONS}
    with session.begin():
        session.execute(text("SET TRANSACTION READ ONLY"))
        found |= {f"overdue {reason}": n for reason, n in session.execute(text(
            f"SELECT reason, count(*) FROM ({retention.DUE}) d WHERE latest < now() "
            "GROUP BY reason"))}
        found["overdue replay records"] = session.execute(
            text(f"SELECT count(*) {retention.EXPIRED_REPLAYS_LATE}")).scalar_one()
    return found


def _code(error: SQLAlchemyError) -> str:
    """The driver's text can name the host, the user or a row; its code cannot."""
    return getattr(getattr(error, "orig", None), "sqlstate", None) or "no connection"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="change nothing; fail if anything is late")
    check = parser.parse_args(argv).check
    url = os.environ.get("TURAB_DATABASE_URL")
    if not url:
        print("refused: TURAB_DATABASE_URL is not set; give the owner's", file=sys.stderr)
        return 2
    engine = create_engine(url, future=True, hide_parameters=True)
    try:
        with Session(bind=engine) as session:
            counts = late(session) if check else erase(session)
        print(f"rule {retention.VERSION}")
        for what, n in counts.items():
            print(f"{what} {n}")
        if check:
            return 1 if any(counts.values()) else 0
        try:
            with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
                conn.execute(text(f"VACUUM turab.{MESSAGES}, turab.idempotency_records"))
        except SQLAlchemyError as e:
            print(f"erased, but VACUUM was not done: the database answered {_code(e)}",
                  file=sys.stderr)
            return 1
        return 0
    except SQLAlchemyError as e:
        print(f"refused, nothing erased: the database answered {_code(e)}", file=sys.stderr)
        return 2
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
