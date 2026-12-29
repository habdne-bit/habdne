"""SOURCE endpoints — external leads (Slice 3, step 3; plan §1.5).

Ref: `ExternalLeadCreate`, `postExternalLeads`, `postExternalLeadsLeadIdConvert`,
`getBackofficeQueuesExternalLeads`; API_CONTRACTS_v0.2 §4.3;
`docs/gate/G3-10_external_lead_conversion.md`; for the conversion since Slice 8
step 3, CORRECTION-009 (`docs/contract/CORRECTION-009-lead-conversion-payload.md`)
and the Slice 8 plan §5A.6, §5A.7, Q-C2.

Like every route module: no session, no repository, no SQLAlchemy. All three
are staff-only by `x-roles`, and each command checks it again as the second
lock. The payloads carry `raw_text`, `external_url` and `metadata`, which are
on the R9.2 floor; nothing here renders to a customer.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ...auth import contract
from ...services import external_leads as lead_service
from ...services import lead_workflow as workflow
from ...services import properties as property_service
from ...services import relations as relation_service
from ...services import requests as request_service
from ..deps import Access, Command
from ..exact_json import ExactJsonBody, validated
from ..json_types import BIGINT_MAX, ExactPositiveArea, FiniteJsonObject, JsonInteger
from ..problems import for_denial, trace_id_of
from .lead_workflow import LeadVanished, _first_refusal
from .parties import _run
from .properties import AVAILABILITY_PATTERN, SUPPLY_MODE_PATTERN
from .relations import RELATION_CODE_PATTERN
from .requests import IMPORTANCE, PROPERTY_TYPE_PATTERN, RequestCriterionInput, _budget_conflict

router = APIRouter(tags=["ExternalLeads"])

#: RFC 3986 §3.1: a URI begins with a scheme. `format: uri` is an absolute URI
#: (JSON Schema 2020-12 Validation §7.3.5), so a relative reference is refused.
#: The value is stored VERBATIM: a URL type that normalises it would record a
#: different string from the one the source actually showed.
_URI_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:\S+$")


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceInput(_Body):
    """The inline `source` object of `ExternalLeadCreate`.

    Open in the contract (no `additionalProperties: false`); unknown keys are
    refused all the same, the choice already made for `RequestCriterion` and
    the offer-source link. Every optional field is omissible and none is
    nullable in the contract.
    """

    kind: str = Field(pattern="^(" + "|".join(lead_service.SOURCE_KINDS) + ")$")
    external_url: str = None  # type: ignore[assignment]
    external_ref: str = None  # type: ignore[assignment]
    title: str = None  # type: ignore[assignment]
    raw_text: str = None  # type: ignore[assignment]
    captured_at: datetime = None  # type: ignore[assignment]
    metadata: FiniteJsonObject = None  # type: ignore[assignment]

    @field_validator("external_url")
    @classmethod
    def _absolute_uri(cls, value: str):
        if not _URI_SCHEME.match(value):
            raise ValueError("must be an absolute URI with a scheme (RFC 3986 §3)")
        return value

    @field_validator("captured_at")
    @classmethod
    def _an_instant(cls, value: datetime):
        if value.tzinfo is None:
            raise ValueError(
                "must carry a timezone offset (for example 2026-01-01T12:00:00Z)")
        return value


class ExternalLeadCreate(_Body):
    lead_kind: str = Field(pattern="^(PROPERTY|REQUEST)$")
    source: SourceInput
    raw_payload: FiniteJsonObject = None  # type: ignore[assignment]


#: The conversion's operation id. Its decorator keeps the literal: Slice 3's
#: gate script (`db/gate/stop_gate_c_evidence.py`) finds a route's operation
#: by the literal `operation_id="..."` only.
CONVERT = "postExternalLeadsLeadIdConvert"


class ExternalLeadConvert(_Body):
    """The convert body as CORRECTION-009 narrows it: `target` and `payload`
    required. Closed, as every body here (the contract leaves the top level
    open; an unknown key is refused all the same)."""

    party_id: uuid.UUID
    consent_id: uuid.UUID
    target: Literal["REQUEST", "PROPERTY"]
    payload: FiniteJsonObject


class RequestConversionPayload(_Body):
    """CORRECTION-009 §2.2: the frozen `RequestCreate` without `party_id`,
    `management_mode` and `claim_status`, closed. Field for field
    `routes.requests.RequestCreate`'s, the storage bounds included
    (`le=BIGINT_MAX`, decision F-3); a test compares the two."""

    transaction_intent: str = Field(pattern="^(BUY|RENT)$")
    intent: str = Field(pattern="^(EXPLORING|ACTIVE_SEARCH|READY_TO_ACT)$")
    payment: str | None = Field(default=None, pattern="^(CASH|BANK_FINANCING|MIXED|UNDECIDED)$")
    desired_property_type: str | None = Field(default=None, pattern=PROPERTY_TYPE_PATTERN)
    property_type_importance: str | None = Field(default=None, pattern=IMPORTANCE)
    primary_location_id: uuid.UUID | None = None
    location_importance: str | None = Field(default=None, pattern=IMPORTANCE)
    local_location_detail: str | None = None
    budget_target_dzd: JsonInteger | None = Field(default=None, ge=0, le=BIGINT_MAX)
    budget_max_dzd: JsonInteger | None = Field(default=None, ge=0, le=BIGINT_MAX)
    budget_importance: str | None = Field(default=None, pattern=IMPORTANCE)
    budget_flexibility: str | None = Field(
        default=None, pattern="^(STRICT|LOW|MODERATE|HIGH|UNSPECIFIED)$"
    )
    criteria: list[RequestCriterionInput] | None = None

    @model_validator(mode="after")
    def _budgets_are_coherent(self):
        """`CHECK (budget_target_dzd <= budget_max_dzd)`, as `RequestCreate`."""
        conflict = _budget_conflict(self.budget_target_dzd, self.budget_max_dzd)
        if conflict:
            raise ValueError(conflict)
        return self


#: One message of `contract.body_violations`: its place in the body, then
#: what is wrong there (`body.payload.criteria[0].value: required`).
_VIOLATION = re.compile(r"^body((?:\.[^.\[]+|\[[0-9]+\])*): (.*)$", re.S)
_STEP = re.compile(r"\.([^.\[]+)|\[([0-9]+)\]")


class PropertyConversionPayload(_Body):
    """CORRECTION-009 as amended: the frozen `PropertyCreate` without
    `management_mode` and `claim_status`, closed, plus the relation the
    operator states. Field for field `routes.properties.PropertyCreate`'s, a
    test compares the two; the areas are exact, as every number of this body."""

    property_type: str = Field(pattern=PROPERTY_TYPE_PATTERN)
    supply_mode: str = Field(pattern=SUPPLY_MODE_PATTERN)
    relation_code: str = Field(pattern=RELATION_CODE_PATTERN)
    canonical_location_id: uuid.UUID | None = None
    #: Omissible, never null; `model_dump(exclude_unset=True)` drops what was not sent.
    local_location_detail: str = ""
    land_area_m2: ExactPositiveArea = 0
    built_area_m2: ExactPositiveArea = 0
    current_availability: str = Field(default="", pattern=AVAILABILITY_PATTERN)


def _judged(raw: Any) -> None:
    """The contract's verdict on the exact body, before anything else reads
    it (CORRECTION-009 §4: the runtime's judge on the effective body). A
    refusal is the `RequestValidationError` FastAPI raises for a body model:
    `422 VALIDATION_FAILED`, the places named, no value echoed; an unknown
    key is `UNKNOWN_FIELD`, as for a closed model."""
    refusals = contract.body_violations(contract.effective_request_body(CONVERT), raw,
                                        contract.load_contract())
    if not refusals:
        return
    errors = []
    for message in refusals:
        found = _VIOLATION.match(message)
        path, what = (found.group(1), found.group(2)) if found else ("", message)
        loc = tuple(name if index == "" else int(index)
                    for name, index in _STEP.findall(path))
        errors.append({"type": "extra_forbidden" if what == "not allowed" else "contract",
                       "loc": ("body", *loc), "msg": what})
    raise RequestValidationError(errors)


@router.post("/external-leads", operation_id="postExternalLeads", status_code=201)
def capture_lead(request: Request, body: ExternalLeadCreate, command: Command):
    """A discovery record only — never an active REQUEST or PROPERTY (§4.3)."""
    decision = command.authorize("postExternalLeads")
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request),
                          customer_scoped=False, detail=decision.detail)
    staff = command.authorize_staff_only("postExternalLeads",
                                         "capturing a lead is a staff action")
    if not staff.allowed:
        return for_denial(staff.reason, trace_id_of(request),
                          customer_scoped=False, detail=staff.detail)

    source = body.source.model_dump(exclude_unset=True)

    def handler(session):
        row = lead_service.capture(
            session, lead_kind=body.lead_kind, source=source,
            raw_payload=body.raw_payload,
            created_by_account_id=command.subject.account_id,
        )
        return 201, {"external_lead_id": str(row["external_lead_id"]),
                     "status": row["status"], "source_id": str(row["source_id"])}

    return _run(request, command, "postExternalLeads", "POST /external-leads",
                body.model_dump(mode="json", exclude_unset=True), handler, 201,
                extra_errors=lead_service.LeadError)


@router.post("/external-leads/{lead_id}/convert",
             operation_id="postExternalLeadsLeadIdConvert", status_code=201)
def convert_lead(request: Request, lead_id: uuid.UUID, raw: ExactJsonBody, command: Command):
    """A REQUEST lead converted to one `RAW` assisted request (plan §5A.6), a
    PROPERTY lead to one assisted property and its party's relation to it
    (red-team A03; `docs/gate/C02_A03_PLAN.md` §4).

    **The order of the checks**, each before the command's transaction, so a
    refusal writes nothing and consumes no idempotency key:
    1. the body parsed from its bytes, its numbers exact (`ExactJsonBody`,
       before this function runs): `400`/`422 VALIDATION_FAILED`;
    2. the contract's verdict on it (`_judged`): `422`;
    3. the route's models (`validated`): unknown keys, and the columns'
       storage bounds the schema does not state (F-3): `422`;
    4. the role, then the staff-only second lock: `403 ROLE_NOT_PERMITTED`;
    5. the lead (Q-C2): a `lead_id` naming no lead is `403
       OBJECT_NOT_AUTHORIZED`, the denial recorded with the kind and the id,
       never 404 (it was 404 until Slice 8 step 3).
    Then the command (`lead_workflow.convert`).
    """
    _judged(raw)
    body = validated(ExternalLeadConvert, raw)
    model = RequestConversionPayload if body.target == "REQUEST" else PropertyConversionPayload
    payload = validated(model, raw["payload"], at=("payload",)).model_dump(exclude_unset=True)
    refused = _first_refusal(request, (
        lambda: command.authorize(CONVERT),
        lambda: command.authorize_staff_only(CONVERT, "converting a lead is a staff action"),
        lambda: command.authorize_lead_exists(lead_id, CONVERT)))
    if refused is not None:
        return refused

    def handler(session):
        try:
            row = workflow.convert(
                session, lead_id=lead_id, target=body.target, party_id=body.party_id,
                consent_id=body.consent_id, payload=payload,
                account_id=command.subject.account_id)
        except lead_service.LeadNotFound:
            raise LeadVanished() from None
        return 201, {name: None if row[name] is None else str(row[name])
                     for name in ("request_id", "property_id", "status")}

    # The fingerprint is of the validated body, its numbers exact: a budget
    # an exact int, a criterion's value as parsed (services.idempotency).
    return _run(request, command, CONVERT, f"POST /external-leads/{lead_id}/convert",
                {**body.model_dump(exclude_unset=True), "payload": payload}, handler, 201,
                extra_errors=(lead_service.LeadError, request_service.RequestError,
                              property_service.PropertyError, relation_service.RelationError))


@router.get("/backoffice/queues/external-leads",
            operation_id="getBackofficeQueuesExternalLeads")
def lead_queue(request: Request, access: Access):
    decision = access.authorize_operation("getBackofficeQueuesExternalLeads")
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request),
                          customer_scoped=False, detail=decision.detail)
    rows = access.external_lead_queue(operation_id="getBackofficeQueuesExternalLeads")
    return {"items": [lead_service.queue_item(r) for r in rows], "next_cursor": None}
