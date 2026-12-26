"""The pilot report (Slice 10, step 3).

Ref: `docs/gate/drafts/CONTRACT_DELTA_SLICE10_pilot_report.md`, `ADD-SLICE10`.
A read for ADMIN; the numbers are `services.pilot_report`'s.
"""
from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ...services.freshness import NoActiveFreshnessPolicy
from ...services.pilot_report import WindowRefused
from ..deps import Access
from ..problems import ProblemCode, coded, for_denial, trace_id_of
from ..responses import ExactJSONResponse

router = APIRouter(tags=["BackOffice"])

OPERATION = "getBackofficePilotReport"
#: RFC 3339 §5.6: a date, a time and an offset. Without this, a number of
#: seconds or a bare date would be read as an instant.
_INSTANT = re.compile(r"\d{4}-\d\d-\d\d[Tt ]\d\d:\d\d:\d\d(\.\d+)?([Zz]|[+-]\d\d:\d\d)",
                      re.ASCII)


class Window(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: datetime = Field(alias="from")
    end: datetime = Field(alias="to", default=None)  # type: ignore[assignment]

    @field_validator("start", "end", mode="before")
    @classmethod
    def _an_instant(cls, value):
        if not isinstance(value, str) or not _INSTANT.fullmatch(value):
            raise ValueError("must be an instant with its offset "
                             "(for example 2026-01-01T12:00:00Z)")
        return value

    @field_validator("start", "end")
    @classmethod
    def _in_utc(cls, value: datetime):
        """In UTC, as it is answered; the first hours of year 1 and the last of
        9999 may have none."""
        try:
            return value.astimezone(UTC)
        except OverflowError:
            raise ValueError("is outside the years 1 to 9999 in UTC") from None


@router.get("/backoffice/pilot-report", operation_id=OPERATION)
def get_pilot_report(request: Request, access: Access, window: Annotated[Window, Query()]):
    decision = access.authorize_operation(OPERATION)
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request), customer_scoped=False,
                          detail=decision.detail)
    try:
        report = access.pilot_report(start=window.start, end=window.end, operation_id=OPERATION)
    except WindowRefused as refused:
        return coded(ProblemCode.VALIDATION_FAILED, trace_id_of(request), str(refused))
    except NoActiveFreshnessPolicy:
        return coded(ProblemCode.MATCHING_POLICY_NOT_ACTIVE, trace_id_of(request),
                     "no matching policy is active; no freshness threshold can be read")
    return ExactJSONResponse(report)
