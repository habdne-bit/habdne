"""Engine, session factory and the audited transaction wrapper.

Ref: RFC-001 R6.2 (audit context per transaction), Slice 0 deliverable
"database transaction wrapper setting app.account_id and audit context".

`audit_row_change()` in the frozen schema reads `app.account_id` and
`app.audit_context` via current_setting(), so a write outside this wrapper is
recorded with a NULL actor. The wrapper is therefore the only supported way to
open a writing transaction.
"""
from __future__ import annotations

import json
import os
import uuid
from contextlib import contextmanager
from typing import Any, Iterator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from .app_role import guard

DEFAULT_DSN = "postgresql+psycopg:///turab_dev"


def database_url() -> str:
    return os.environ.get("TURAB_DATABASE_URL", DEFAULT_DSN)


def create_app_engine(url: str | None = None, **kwargs: Any) -> Engine:
    # `hide_parameters`: a statement's values (a customer's words) are never in
    # an error's text, which a log may carry (Slice 10 step 1).
    # `guard`: the application runs under the limited role, or not at all (K06).
    return guard(create_engine(url or database_url(), future=True, hide_parameters=True,
                               **kwargs))


def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)


#: The isolation levels a command may ask for. Closed, because the value is
#: written into SQL.
_ISOLATIONS = frozenset({None, "REPEATABLE READ", "READ COMMITTED"})


class MissingAuditActor(RuntimeError):
    """A writing transaction was opened with no actor. Refused."""


@contextmanager
def audited_transaction(
    session: Session,
    account_id: uuid.UUID | None,
    context: dict[str, Any] | None = None,
    *,
    require_actor: bool = True,
    isolation: str | None = None,
) -> Iterator[Session]:
    """Run inside a transaction that carries the audit actor.

    S23: a write with `app.account_id` unset is refused rather than recorded
    anonymously. `require_actor=False` is for genuinely actor-less system work
    and is not reachable from a request path.

    `isolation="REPEATABLE READ"` makes every statement of the transaction
    read one snapshot (PostgreSQL 16 documentation, §13.2.2). It is set by
    the transaction's FIRST statement, as `SET TRANSACTION` requires. The
    matching run uses it (Slice 4 plan §3.3, measured D7). The default stays
    the server's, Read Committed, for every other command.

    `isolation="READ COMMITTED"` imposes Read Committed whatever the
    connection's default, for work whose correctness rests on each statement
    seeing what others committed before it (§13.2.1). The message backfill
    uses it (R-S7-4-01, review of a659587): under a Repeatable Read default
    its snapshot, taken by `set_config` below, predated its advisory lock,
    and two backfills wrote every interaction twice (measured).
    """
    if isolation not in _ISOLATIONS:
        raise ValueError(f"isolation must be one of {sorted(i for i in _ISOLATIONS if i)}")
    if require_actor and account_id is None:
        raise MissingAuditActor(
            "a writing transaction needs an actor; audit_row_change() would "
            "otherwise attribute the change to nobody"
        )

    # The session must be pristine: nothing may have opened a transaction on
    # it yet. The subject is resolved on the read session for exactly this
    # reason, so the command owns its transaction outright and the idempotency
    # claim, the work and the stored result commit together.
    with session.begin():
        if isolation is not None:
            session.execute(text(f"SET TRANSACTION ISOLATION LEVEL {isolation}"))
        session.execute(
            text("SELECT set_config('app.account_id', :v, true)"),
            {"v": str(account_id) if account_id else ""},
        )
        session.execute(
            text("SELECT set_config('app.audit_context', :v, true)"),
            {"v": json.dumps(context or {}, ensure_ascii=False)},
        )
        session.execute(text("SET LOCAL search_path = turab, public"))
        yield session


@contextmanager
def read_session(session: Session) -> Iterator[Session]:
    """A read-only unit of work. No actor is set: nothing is written."""
    session.execute(text("SET LOCAL search_path = turab, public"))
    try:
        yield session
    finally:
        session.rollback()
