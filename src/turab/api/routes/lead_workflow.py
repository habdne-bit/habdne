"""The external-lead workflow's four operations (Slice 8, step 2).

Ref: the approved Contract Delta
`docs/gate/drafts/CONTRACT_DELTA_SLICE8_external_lead_workflow.DRAFT.md`
(approved in the review of `5054bd0`, amended on 2026-12-29), carried by
`docs/contract/addenda/ADD-SLICE8_external_lead_workflow.yaml`; the Slice 8
plan §5A.1, §5A.7, §5A.8, §6.3, §6.8; `services/lead_workflow.py`.

Like every route module: no session, no repository, no SQLAlchemy.

**The order of the checks** (Delta §3.0), each evaluated only if the one
before it allowed, so a refused role reads no lead:
1. the role (`authorize` / `authorize_operation`): a CUSTOMER, or a REVIEWER
   on a command, is `403 ROLE_NOT_PERMITTED`;
2. on a command, the staff-only second lock;
3. the lead: a `lead_id` naming no lead is `403 OBJECT_NOT_AUTHORIZED`, the
   denial recorded with the kind and the id; never 404. On a command this
   runs before the command's transaction, so nothing is written and no key
   is consumed.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from ...services import external_leads as lead_service
from ...services import lead_workflow as workflow
from ...services.access import AccessDenied
from ..deps import Access, Command
from ..problems import ProblemCode, coded, for_denial, trace_id_of
from .parties import _run

router = APIRouter(tags=["External Leads"])

ATTEMPT = "postExternalLeadsLeadIdContactAttempts"
STATUS = "postExternalLeadsLeadIdStatus"
BRIEF = "getExternalLeadsLeadIdCallBrief"
PAGE = "getBackofficeQueuesExternalLeadsPage"

#: The answer to an unknown lead, the same on every path (Delta §3.0).
NOT_AVAILABLE = "not an available lead"

#: A query `limit` as the addendum's `integer`: an optional sign and digits,
#: bounded so no conversion of a long string is attempted.
_INTEGER = re.compile(r"-?[0-9]{1,9}", re.ASCII)

#: RFC 3339 §5.6 `date-time`: full-date "T" full-time, the offset required.
_DATE_TIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?"
    r"([Zz]|[+-][0-9]{2}:[0-9]{2})", re.ASCII)


class LeadVanished(lead_service.LeadError):
    """A lead found by the check and gone at the command's lock: only a
    deletion by hand does this, no application path deletes a lead. Answered
    as the check answers, never 404 (Delta §3.0)."""

    def __init__(self) -> None:
        super().__init__("OBJECT_NOT_AUTHORIZED", NOT_AVAILABLE)


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LeadContactAttemptInput(_Body):
    """The addendum's `LeadContactAttemptInput`, field for field, closed. No
    free text: the row is audited whole (plan Q-A4)."""

    channel: Literal["PHONE", "WHATSAPP", "SMS", "IN_PERSON", "OTHER"]
    outcome_code: Literal["LEAD_NO_ANSWER", "LEAD_REACHED", "LEAD_WRONG_NUMBER",
                          "LEAD_NUMBER_NOT_IN_SERVICE"]
    occurred_at: datetime

    @field_validator("occurred_at", mode="before")
    @classmethod
    def _an_rfc3339_string(cls, value):
        """`type: string, format: date-time` (RFC 3339 §5.6, `date-time`): a
        string with a `T` and an offset. Read before the parser, which would
        also take a number of seconds or a time without an offset."""
        if not isinstance(value, str) or not _DATE_TIME.fullmatch(value):
            raise ValueError("must be an RFC 3339 date-time with an offset "
                             "(for example 2026-01-01T12:00:00Z)")
        return value


class LeadStatusChangeInput(_Body):
    """The addendum's `LeadStatusChangeInput`, field for field, closed; every
    optional field omissible and none nullable. Its `allOf` is checked below,
    on the fields the body actually carries."""

    to: Literal["CONSENT_PENDING", "CONSENTED", "PENDING_INFO", "DECLINED", "CLOSED"]
    party_id: uuid.UUID = None  # type: ignore[assignment]
    consent_id: uuid.UUID = None  # type: ignore[assignment]
    reason_code: Literal["LEAD_DECLINED_BY_PERSON", "LEAD_DUPLICATE", "LEAD_NOT_RELEVANT",
                         "LEAD_STALE"] = None  # type: ignore[assignment]

    @model_validator(mode="after")
    def _the_all_of(self):
        carried = self.model_fields_set
        if self.to == "CONSENTED":
            if not {"party_id", "consent_id"} <= carried:
                raise ValueError("CONSENTED requires party_id and consent_id")
        elif carried & {"party_id", "consent_id"}:
            raise ValueError("party_id and consent_id belong to CONSENTED only")
        if self.to in ("DECLINED", "CLOSED"):
            if "reason_code" not in carried:
                raise ValueError(f"{self.to} requires a reason_code")
        elif "reason_code" in carried:
            raise ValueError("a reason_code belongs to DECLINED or CLOSED only")
        return self


def _first_refusal(request: Request, checks):
    """§3.0's order: each check is called only after the one before it
    allowed. The checks are written in each route, where the architecture
    guard (tests/test_architecture.py) can see them."""
    for check in checks:
        decision = check()
        if not decision.allowed:
            return for_denial(decision.reason, trace_id_of(request),
                              customer_scoped=False, detail=decision.detail)
    return None


@router.post("/external-leads/{lead_id}/contact-attempts", operation_id=ATTEMPT)
def record_contact_attempt(request: Request, lead_id: uuid.UUID,
                           body: LeadContactAttemptInput, command: Command):
    """Delta §3.1: one attempt, the lead's status derived from its outcome.
    Sends nothing to anyone."""
    refused = _first_refusal(request, (
        lambda: command.authorize(ATTEMPT),
        lambda: command.authorize_staff_only(
            ATTEMPT, "recording a contact attempt is a staff action"),
        lambda: command.authorize_lead_exists(lead_id, ATTEMPT)))
    if refused is not None:
        return refused

    def handler(session):
        try:
            row = workflow.record_contact_attempt(
                session, lead_id=lead_id, channel=body.channel,
                outcome_code=body.outcome_code, occurred_at=body.occurred_at,
                operator_account_id=command.subject.account_id)
        except lead_service.LeadNotFound:
            raise LeadVanished() from None
        return 201, {"attempt_id": str(row["attempt_id"]), "lead_id": str(row["lead_id"]),
                     "lead_status": row["lead_status"]}

    return _run(request, command, ATTEMPT, f"POST /external-leads/{lead_id}/contact-attempts",
                body.model_dump(mode="json", exclude_unset=True), handler, 201,
                extra_errors=lead_service.LeadError)


@router.post("/external-leads/{lead_id}/status", operation_id=STATUS)
def change_lead_status(request: Request, lead_id: uuid.UUID,
                       body: LeadStatusChangeInput, command: Command):
    """Delta §3.2: the lead moved along the status table. CONSENTED re-checks
    the grant FOR SHARE in this transaction; CONVERTED is never set here."""
    refused = _first_refusal(request, (
        lambda: command.authorize(STATUS),
        lambda: command.authorize_staff_only(STATUS, "moving a lead is a staff action"),
        lambda: command.authorize_lead_exists(lead_id, STATUS)))
    if refused is not None:
        return refused

    def handler(session):
        try:
            row = workflow.change_lead_status(
                session, lead_id=lead_id, to=body.to, party_id=body.party_id,
                consent_id=body.consent_id, reason_code=body.reason_code)
        except lead_service.LeadNotFound:
            raise LeadVanished() from None
        return 200, {"lead_id": str(row["lead_id"]), "status": row["status"]}

    return _run(request, command, STATUS, f"POST /external-leads/{lead_id}/status",
                body.model_dump(mode="json", exclude_unset=True), handler, 200,
                extra_errors=lead_service.LeadError)


@router.get("/external-leads/{lead_id}/call-brief", operation_id=BRIEF)
def call_brief(request: Request, lead_id: uuid.UUID, access: Access):
    """Delta §3.3: computed at the read, stored nowhere, audited once."""
    decision = access.authorize_operation(BRIEF)
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request),
                          customer_scoped=False, detail=decision.detail)
    brief = access.read_call_brief(lead_id, BRIEF)
    if isinstance(brief, AccessDenied):
        return for_denial(brief.reason, trace_id_of(request), customer_scoped=False,
                          detail=NOT_AVAILABLE)
    return brief


@router.get("/backoffice/queues/external-leads/page", operation_id=PAGE)
def lead_queue_page(request: Request, access: Access,
                    cursor: Annotated[str | None, Query()] = None,
                    limit: Annotated[str | None, Query()] = None):
    """Delta §3.4: one page of the open leads, oldest first; audited once per
    page. The role is checked before the parameters are read."""
    decision = access.authorize_operation(PAGE)
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request),
                          customer_scoped=False, detail=decision.detail)
    trace = trace_id_of(request)
    if limit is None:
        size = workflow.PAGE_DEFAULT
    elif _INTEGER.fullmatch(limit) and workflow.PAGE_MIN <= int(limit) <= workflow.PAGE_MAX:
        size = int(limit)
    else:
        return coded(ProblemCode.VALIDATION_FAILED, trace,
                     f"limit must be an integer from {workflow.PAGE_MIN} to "
                     f"{workflow.PAGE_MAX}",
                     field_errors=[{"field": "limit", "code": "VALIDATION_FAILED",
                                    "message": "not an integer in range"}])
    try:
        after = None if cursor is None else workflow.decode_cursor(cursor)
    except workflow.CursorInvalid as exc:
        return coded(ProblemCode.VALIDATION_FAILED, trace, exc.detail,
                     field_errors=[{"field": "cursor", "code": "VALIDATION_FAILED",
                                    "message": "not a cursor this queue issued"}])
    rows, next_cursor = access.external_lead_page(operation_id=PAGE, limit=size, after=after)
    return {"items": [lead_service.queue_item(r) for r in rows], "next_cursor": next_cursor}
