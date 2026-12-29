"""WILLINGNESS STATEMENTS endpoints — red-team D05.

Ref: `docs/contract/addenda/ADD-D05_willingness.yaml`, bound by sha256 to the
Contract Delta (`docs/gate/drafts/CONTRACT_DELTA_D05_willingness.md`).

Like every route module: no session, no repository, no SQLAlchemy. Both are
staff-only: the answer carries a private price.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ...services import timeline as timeline_service
from ...services import willingness as willingness_service
from ..deps import Access, Command
from ..exact_json import ExactJsonBody, validated
from ..json_types import BIGINT_MAX, JsonInteger
from ..problems import ProblemCode, coded, for_denial, trace_id_of
from .offers import NEGOTIABLE_PATTERN, SCOPE_PATTERN
from .parties import _run

router = APIRouter(tags=["Properties"])


class WillingnessStatementInput(BaseModel):
    """`WillingnessStatementInput`, field for field. An omitted field takes the
    default the contract states; none may be null."""

    model_config = ConfigDict(extra="forbid")

    party_id: uuid.UUID
    transaction_type: Literal["SALE"]
    stance: Literal["WILLING", "NOT_WILLING"]
    expected_price_dzd: JsonInteger = Field(default=0, ge=0, le=BIGINT_MAX)
    price_negotiable: str = Field(default="UNKNOWN", pattern=NEGOTIABLE_PATTERN)
    permission_scope: str = Field(default="SUMMARY_ONLY", pattern=SCOPE_PATTERN)
    stated_at: datetime = None  # type: ignore[assignment]

    @field_validator("stated_at")
    @classmethod
    def _an_instant(cls, value: datetime):
        if value.tzinfo is None:
            raise ValueError("must carry a timezone offset (for example 2026-01-01T12:00:00Z)")
        return value

    @model_validator(mode="after")
    def _a_refusal_names_no_price(self):
        if self.stance == "NOT_WILLING" and "expected_price_dzd" in self.model_fields_set:
            raise ValueError("expected_price_dzd is not accepted with NOT_WILLING")
        return self


@router.post("/properties/{property_id}/willingness-statements",
             operation_id="postPropertiesPropertyIdWillingnessStatements", status_code=201)
def record_statement(request: Request, property_id: uuid.UUID, raw: ExactJsonBody,
                     command: Command):
    operation = "postPropertiesPropertyIdWillingnessStatements"
    body = validated(WillingnessStatementInput, raw)
    for decision in (command.authorize(operation), command.authorize_staff_only(
            operation, "recording a willingness statement is a staff action")):
        if not decision.allowed:
            return for_denial(decision.reason, trace_id_of(request),
                              customer_scoped=False, detail=decision.detail)
    sent = body.model_dump(exclude_unset=True)
    given = {name: sent[name] for name in willingness_service.OPTIONAL if name in sent}

    def handler(session):
        return 201, willingness_service.record(
            session, property_id=property_id, party_id=body.party_id,
            transaction_type=body.transaction_type, stance=body.stance,
            stated_at=body.stated_at, recorded_by_account_id=command.subject.account_id,
            **given)

    return _run(request, command, operation,
                f"POST /properties/{property_id}/willingness-statements", sent, handler, 201,
                extra_errors=willingness_service.WillingnessError)


@router.get("/properties/{property_id}/willingness-statements",
            operation_id="getPropertiesPropertyIdWillingnessStatements")
def list_statements(
    request: Request,
    property_id: uuid.UUID,
    access: Access,
    page: Annotated[int, Query()] = 1,
    page_size: Annotated[int, Query()] = timeline_service.DEFAULT_PAGE_SIZE,
):
    operation = "getPropertiesPropertyIdWillingnessStatements"
    decision = access.authorize_operation(operation)
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request),
                          customer_scoped=False, detail=decision.detail)
    try:
        page, page_size = timeline_service.validate_pagination(page, page_size)
    except timeline_service.InvalidPagination as exc:
        return coded(ProblemCode.VALIDATION_FAILED, trace_id_of(request), str(exc))
    try:
        items, total = access.list_willingness_statements(
            property_id, page=page, page_size=page_size, operation_id=operation)
    except willingness_service.WillingnessError:
        return coded(ProblemCode.NOT_FOUND, trace_id_of(request))
    return {"items": items, "page": page, "page_size": page_size, "total": total}
