"""Internal staff reads and a back-office queue.

Ref: RFC-001 §6, R5.3b, R6.3c.

Staff failures return 403 with OBJECT_NOT_AUTHORIZED rather than 404: a staff
caller is already trusted to know that objects exist, so concealment buys
nothing and a precise error is more useful.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Request

from ..deps import Access
from ..problems import for_denial, problem, trace_id_of

router = APIRouter(tags=["BackOffice"])


@router.get("/reason-codes", operation_id="getReasonCodes")
def get_reason_codes(request: Request, access: Access):
    """Decision 5: ADMIN, OPERATOR, REVIEWER. Not CUSTOMER."""
    decision = access.authorize_operation("getReasonCodes")
    if not decision.allowed:
        return for_denial(
            decision.reason, trace_id_of(request), customer_scoped=False,
            detail=decision.detail,
        )
    # Master data: no per-resource read audit (R6.3). An array, as the contract
    # declares (Slice 10 step 2; until then an empty object's `items`).
    return access.reason_codes()


@router.get("/backoffice/queues/requests", operation_id="getBackofficeQueuesRequests")
def get_requests_queue(request: Request, access: Access):
    """The requests requiring qualification or reconfirmation (Slice 10 step 2;
    until then always empty). A bulk list: audited ONCE for the access, never
    per row (R6.3c). The whole queue, `next_cursor` null, as the others."""
    decision = access.authorize_operation("getBackofficeQueuesRequests")
    if not decision.allowed:
        return for_denial(
            decision.reason, trace_id_of(request), customer_scoped=False,
            detail=decision.detail,
        )
    return {"items": access.request_queue(operation_id="getBackofficeQueuesRequests"),
            "next_cursor": None}
