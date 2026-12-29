"""Direct Interest — Slice 8 step 4 (G8-7; plan §5A.5) — and its conversion (C02).

Ref: the contract's `postInterests` and `InterestCreate`; API_CONTRACTS v0.2
§3 "Public"; `services/interests.py`; `docs/gate/SLICE_8_STEP4_DELIVERY.md`.

Like every route module: no session, no repository, no SQLAlchemy. The order:
1. the role (`x-roles`: CUSTOMER, ADMIN, OPERATOR), refused 403 as elsewhere;
2. the party: a CUSTOMER names only their own party; another party is
   concealed, `404 NOT_FOUND` with no detail (§5A.5 item 2);
3. the command: replay, then `prepare` (the party exists, the property is
   listed now), then the key, then the one write.

The conversion follows its Delta (`CONTRACT_DELTA_C02_interest_conversion.md`):
the body, the role, who names a consent, whose interest, then the command.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, model_validator

from ...services import interests as interest_service
from ...services import requests as request_service
from ..deps import Command
from ..exact_json import ExactJsonBody, validated
from ..problems import ProblemCode, coded, for_denial, trace_id_of
from .external_leads import RequestConversionPayload
from .parties import _run

router = APIRouter(tags=["Public"])


class InterestCreate(BaseModel):
    """The frozen `InterestCreate`: both ids required, closed as the
    component is (`additionalProperties: false`)."""

    model_config = ConfigDict(extra="forbid")

    party_id: uuid.UUID
    property_id: uuid.UUID


@router.post("/interests", operation_id="postInterests", status_code=201)
def create_interest(request: Request, body: InterestCreate, command: Command):
    """One ACTIVE interest of a party in a publicly listed property:
    `201 {interest_id, status: "ACTIVE"}`. Absent and not listed are the same
    `404`; a second ACTIVE interest is `409 INTEREST_ALREADY_ACTIVE`."""
    decision = command.authorize("postInterests")
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request),
                          customer_scoped=False, detail=decision.detail)
    scope = command.authorize_party_scope(body.party_id)
    if not scope.allowed:
        return for_denial(scope.reason, trace_id_of(request), customer_scoped=True)

    def prepare(session):
        return interest_service.prepare(session, party_id=body.party_id,
                                        property_id=body.property_id)

    def handler(session, eligible):
        return 201, interest_service.record(session, eligible)

    return _run(request, command, "postInterests", "POST /interests",
                body.model_dump(mode="json"), handler, 201,
                extra_errors=interest_service.InterestError, prepare=prepare)


class InterestConversion(BaseModel):
    """The Delta's body, §1: a new request or the id of one, never both, never `null`."""

    model_config = ConfigDict(extra="forbid")

    request: RequestConversionPayload = None  # type: ignore[assignment]
    request_id: uuid.UUID = None  # type: ignore[assignment]
    consent_id: uuid.UUID = None  # type: ignore[assignment]

    @model_validator(mode="after")
    def _one_of(self):
        if (self.request is None) == (self.request_id is None):
            raise ValueError("exactly one of request and request_id is given")
        return self


@router.post("/interests/{interest_id}/convert-to-request",
             operation_id="postInterestsInterestIdConvertToRequest", status_code=200)
def convert_interest(request: Request, interest_id: uuid.UUID, raw: ExactJsonBody,
                     command: Command):
    """Red-team C02: the explicit action that makes a request of an interest, or links it
    to one the party has. Another party's interest and none are the same `404`."""
    operation = "postInterestsInterestIdConvertToRequest"
    body = validated(InterestConversion, raw)
    decision = command.authorize(operation)
    if not decision.allowed:
        return for_denial(decision.reason, trace_id_of(request),
                          customer_scoped=False, detail=decision.detail)
    if command.is_staff != (body.consent_id is not None):
        return coded(ProblemCode.VALIDATION_FAILED, trace_id_of(request),
                     "consent_id is required from staff, and from nobody else")
    scope = command.authorize_interest_scope(interest_id, operation)
    if not scope.allowed:
        return for_denial(scope.reason, trace_id_of(request), customer_scoped=True)
    given = body.model_dump(exclude_unset=True)

    def handler(session):
        return 200, interest_service.convert(
            session, interest_id=interest_id, account_id=command.subject.account_id,
            by_staff=command.is_staff, consent_id=body.consent_id,
            request=given.get("request"), linked_request_id=body.request_id)

    return _run(request, command, operation,
                f"POST /interests/{interest_id}/convert-to-request", given, handler, 200,
                extra_errors=(interest_service.InterestError, request_service.RequestError))
