"""Direct Interest — Slice 8 step 4 (G8-7; plan §5A.5).

Ref: the contract's `postInterests` and `InterestCreate`; API_CONTRACTS v0.2
§3 "Public"; `services/interests.py`; `docs/gate/SLICE_8_STEP4_DELIVERY.md`.

Like every route module: no session, no repository, no SQLAlchemy. The order:
1. the role (`x-roles`: CUSTOMER, ADMIN, OPERATOR), refused 403 as elsewhere;
2. the party: a CUSTOMER names only their own party; another party is
   concealed, `404 NOT_FOUND` with no detail (§5A.5 item 2);
3. the command: replay, then `prepare` (the party exists, the property is
   listed now), then the key, then the one write.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict

from ...services import interests as interest_service
from ..deps import Command
from ..problems import for_denial, trace_id_of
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
