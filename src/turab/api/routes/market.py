"""MARKET STATEMENT endpoint — Q10-5, the pilot's comparison.

Ref: `docs/contract/addenda/ADD-Q10-5_market_statement.yaml`, bound by sha256 to
the Contract Delta (`docs/gate/drafts/CONTRACT_DELTA_Q10-5_market_statement.md`).

Like every route module: no session, no repository, no SQLAlchemy.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ...services import market as market_service
from ..deps import Command
from ..exact_json import ExactJsonBody, validated
from ..json_types import JsonInteger
from ..problems import for_denial, trace_id_of
from .parties import _run

router = APIRouter(tags=["Requests"])

OPERATION = "postRequestsRequestIdMarketStatement"
#: The column's type, PostgreSQL's `integer`.
_INTEGER_MAX = 2**31 - 1


class MarketStatementInput(BaseModel):
    """`MarketStatementInput`, field for field. None may be null: what was not
    said is omitted, and answered as null."""

    model_config = ConfigDict(extra="forbid")

    searching_since: Literal["LESS_THAN_1_MONTH", "1_TO_3_MONTHS", "3_TO_12_MONTHS",
                             "MORE_THAN_12_MONTHS", "NOT_SAID"]
    suitable_found_30_days: JsonInteger = Field(
        default=None, ge=0, le=_INTEGER_MAX)  # type: ignore[assignment]
    stated_at: datetime = None  # type: ignore[assignment]

    @field_validator("stated_at")
    @classmethod
    def _an_instant(cls, value: datetime):
        if value.tzinfo is None:
            raise ValueError("must carry a timezone offset (for example 2026-01-01T12:00:00Z)")
        return value


@router.post("/requests/{request_id}/market-statement", operation_id=OPERATION, status_code=201)
def record_market_statement(request: Request, request_id: uuid.UUID, raw: ExactJsonBody,
                            command: Command):
    body = validated(MarketStatementInput, raw)
    for decision in (command.authorize(OPERATION), command.authorize_staff_only(
            OPERATION, "recording what a customer said of the market is a staff action")):
        if not decision.allowed:
            return for_denial(decision.reason, trace_id_of(request),
                              customer_scoped=False, detail=decision.detail)

    def handler(session):
        return 201, market_service.record(
            session, request_id=request_id, searching_since=body.searching_since,
            suitable_found_30_days=body.suitable_found_30_days, stated_at=body.stated_at,
            recorded_by_account_id=command.subject.account_id)

    return _run(request, command, OPERATION, f"POST /requests/{request_id}/market-statement",
                body.model_dump(exclude_unset=True), handler, 201,
                extra_errors=market_service.MarketError)
