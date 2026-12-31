"""What a customer said of the market when their request was registered (Q10-5).

Ref: `docs/gate/PILOT_RULE.md` §5; the Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_Q10-5_market_statement.md`), whose rules the
comments number; migration `0015`.

**It decides nothing** (rule 4): no match, state, freshness or priority reads it.
Only the pilot report counts it.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class MarketError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(detail)


def record(session: Session, *, request_id: uuid.UUID, searching_since: str,
           suitable_found_30_days: int | None, stated_at: datetime | None,
           recorded_by_account_id: uuid.UUID) -> dict[str, Any]:
    """One more statement; none is changed (rule 3). The refusals are rule 2's,
    before anything is written. The row says who recorded it and when, so it has
    no claim beside it."""
    intent = session.execute(
        text("SELECT transaction_intent::text FROM turab.requests WHERE request_id = :r"),
        {"r": request_id}).scalar_one_or_none()
    if intent is None:
        raise MarketError("NOT_FOUND", "no such request")
    if intent != "BUY":
        raise MarketError("REQUEST_NOT_A_PURCHASE",
                          "the comparison is asked of purchase requests only")
    now = session.execute(text("SELECT clock_timestamp()")).scalar_one()
    if stated_at is not None and stated_at > now:
        raise MarketError("VALIDATION_FAILED", "stated_at must not be in the future")
    row = session.execute(text("""
        INSERT INTO turab.request_market_statements
               (request_id, searching_since, suitable_found_30_days, stated_at,
                recorded_by_account_id)
        VALUES (:r, :since, :found, :stated, :by)
        RETURNING market_statement_id, stated_at, recorded_at"""),
        {"r": request_id, "since": searching_since, "found": suitable_found_30_days,
         "stated": stated_at or now, "by": recorded_by_account_id}).mappings().one()
    return {
        "market_statement_id": str(row["market_statement_id"]),
        "request_id": str(request_id),
        "searching_since": searching_since,
        "suitable_found_30_days": suitable_found_30_days,
        "stated_at": row["stated_at"].isoformat(),
        "recorded_at": row["recorded_at"].isoformat(),
    }
