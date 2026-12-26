"""The AI assistance's operations: six of Slice 9's step 2, two of its step 6.

Ref: the Contract Delta `docs/gate/drafts/CONTRACT_DELTA_SLICE9_ai_assistance.md`,
carried by `docs/contract/addenda/ADD-SLICE9_ai_assistance.yaml`; for the two,
`CONTRACT_DELTA_SLICE9_deferred_rows.md` and `ADD-SLICE9-B`; the plan
`docs/gate/SLICE_9_PLAN.md` §5.3; `services/ai_proposals.py`,
`services/assistance.py`.

Like every route module: no session, no repository, no SQLAlchemy.

**The order of the checks** (Delta §1.1), each evaluated only if the one before
it allowed: the role; on a command, the staff-only second lock; the switch,
for all but the list and the decision; the object, an unknown one `403
OBJECT_NOT_AUTHORIZED` and recorded, never 404. A command's checks run before
its transaction, so a refusal writes nothing and leaves the key free.
"""
from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, model_validator

from ...services import ai_proposals, assistance, matching_run
from ...services.access import AccessDenied
from ..deps import Access, Command
from ..json_types import FiniteJson
from ..problems import ProblemCode, coded, for_denial, trace_id_of
from .parties import _run

router = APIRouter(tags=["AI Assistance"])

PROPOSE = "postObservationsObservationIdAiProposals"
LIST = "getObservationsObservationIdAiProposals"
DECIDE = "postAiProposalsProposalIdDecision"
NARRATIVE = "getMatchesMatchIdNarrative"
PROPERTY_FLAGS = "getPropertiesPropertyIdAssistanceFlags"
REQUEST_FLAGS = "getRequestsRequestIdAssistanceFlags"
DISCOVERY = "getRequestsRequestIdDiscovery"
SUMMARY = "getCommunicationThreadsThreadIdSummary"


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AiProposeInput(_Body):
    property_id: uuid.UUID


class AiProposalDecisionInput(_Body):
    """The addendum's type, field for field, its `allOf` below: on the fields
    the body carries, so a null is a value given."""

    decision: Literal["APPROVED", "CORRECTED", "REJECTED"]
    corrected_value: FiniteJson = None
    reason_code: Literal["AI_VALUE_WRONG", "AI_NOT_IN_SOURCE", "AI_AMBIGUOUS_SOURCE",
                         "AI_OTHER_PROPERTY"] = None  # type: ignore[assignment]

    @model_validator(mode="after")
    def _the_all_of(self):
        carried = self.model_fields_set
        if ("corrected_value" in carried) != (self.decision == "CORRECTED"):
            raise ValueError("corrected_value goes with CORRECTED, and only with it")
        if self.decision == "CORRECTED" and self.corrected_value is None:
            raise ValueError("corrected_value may not be null")
        if ("reason_code" in carried) != (self.decision != "APPROVED"):
            raise ValueError("reason_code goes with CORRECTED and REJECTED, and only with them")
        return self


def _refused(request: Request, decision):
    if decision.allowed:
        return None
    return for_denial(decision.reason, trace_id_of(request),
                      customer_scoped=False, detail=decision.detail)


def _switched_off(request: Request):
    if assistance.enabled():
        return None
    return coded(ProblemCode.AI_ASSISTANCE_DISABLED, trace_id_of(request),
                 "the AI assistance is switched off")


def _answer(request: Request, result):
    """A read's result, or the denial it already recorded."""
    if isinstance(result, AccessDenied):
        return for_denial(result.reason, trace_id_of(request), customer_scoped=False,
                          detail=result.detail)
    return result


@router.post("/observations/{observation_id}/ai-proposals", operation_id=PROPOSE,
             status_code=201)
def propose(request: Request, observation_id: uuid.UUID, body: AiProposeInput,
            command: Command):
    """Delta §2: reads the text, stores proposals, changes nothing else."""
    refused = (_refused(request, command.authorize(PROPOSE))
               or _refused(request, command.authorize_staff_only(
                   PROPOSE, "reading an observation for proposals is a staff action"))
               or _switched_off(request)
               or _refused(request, command.authorize_observation_exists(
                   observation_id, PROPOSE))
               or _refused(request, command.authorize_property_exists(
                   body.property_id, PROPOSE)))
    if refused is not None:
        return refused

    def handler(session):
        rows = ai_proposals.propose(
            session, observation_id=observation_id, property_id=body.property_id,
            created_by_account_id=command.subject.account_id)
        return 201, {"proposals": [ai_proposals.view(r) for r in rows]}

    return _run(request, command, PROPOSE, f"POST /observations/{observation_id}/ai-proposals",
                body.model_dump(mode="json", exclude_unset=True), handler, 201,
                extra_errors=ai_proposals.AssistanceError)


@router.get("/observations/{observation_id}/ai-proposals", operation_id=LIST)
def list_proposals(request: Request, observation_id: uuid.UUID, access: Access):
    """Delta §3: works while the assistance is switched off."""
    refused = _refused(request, access.authorize_operation(LIST))
    if refused is not None:
        return refused
    return _answer(request, access.read_ai_proposals(observation_id, LIST))


@router.post("/ai-proposals/{proposal_id}/decision", operation_id=DECIDE, status_code=201)
def decide(request: Request, proposal_id: uuid.UUID, body: AiProposalDecisionInput,
           command: Command):
    """Delta §4: final. Works while the assistance is switched off."""
    refused = (_refused(request, command.authorize(DECIDE))
               or _refused(request, command.authorize_staff_only(
                   DECIDE, "deciding a proposal is a staff action"))
               or _refused(request, command.authorize_proposal_exists(proposal_id, DECIDE)))
    if refused is not None:
        return refused

    def handler(session):
        done = ai_proposals.decide(
            session, proposal_id=proposal_id, decision=body.decision,
            corrected_value=body.corrected_value, reason_code=body.reason_code,
            decided_by_account_id=command.subject.account_id)
        claim = done["claim_id"]
        return 201, {"proposal_id": str(proposal_id), "decision": done["decision"],
                     "claim_id": None if claim is None else str(claim)}

    return _run(request, command, DECIDE, f"POST /ai-proposals/{proposal_id}/decision",
                body.model_dump(mode="json", exclude_unset=True), handler, 201,
                extra_errors=ai_proposals.AssistanceError)


@router.get("/matches/{match_id}/narrative", operation_id=NARRATIVE)
def narrative(request: Request, match_id: uuid.UUID, access: Access):
    """Delta §5: the stored explanation, in words. It decides nothing."""
    refused = (_refused(request, access.authorize_operation(NARRATIVE))
               or _switched_off(request))
    if refused is not None:
        return refused
    return _answer(request, access.read_match_narrative(match_id, NARRATIVE))


@router.get("/properties/{property_id}/assistance-flags", operation_id=PROPERTY_FLAGS)
def property_flags(request: Request, property_id: uuid.UUID, access: Access):
    """Delta §6."""
    refused = (_refused(request, access.authorize_operation(PROPERTY_FLAGS))
               or _switched_off(request))
    if refused is not None:
        return refused
    return _answer(request, access.read_property_flags(property_id, PROPERTY_FLAGS))


@router.get("/requests/{request_id}/assistance-flags", operation_id=REQUEST_FLAGS)
def request_flags(request: Request, request_id: uuid.UUID, access: Access):
    """Delta §7 (M-14): the request is never changed."""
    refused = (_refused(request, access.authorize_operation(REQUEST_FLAGS))
               or _switched_off(request))
    if refused is not None:
        return refused
    return _answer(request, access.read_request_flags(request_id, REQUEST_FLAGS))


@router.get("/requests/{request_id}/discovery", operation_id=DISCOVERY)
def discovery(request: Request, request_id: uuid.UUID, access: Access):
    """Delta of the deferred rows §2: a pointer for a person; it stores nothing."""
    refused = (_refused(request, access.authorize_operation(DISCOVERY))
               or _switched_off(request))
    if refused is not None:
        return refused
    try:
        return _answer(request, access.read_discovery(request_id, DISCOVERY))
    except matching_run.RunRefused as exc:
        return coded(ProblemCode[exc.code], trace_id_of(request), str(exc))


@router.get("/communication/threads/{thread_id}/summary", operation_id=SUMMARY)
def thread_summary(request: Request, thread_id: uuid.UUID, access: Access):
    """Delta of the deferred rows §3: by the rules, whatever provider is configured."""
    refused = (_refused(request, access.authorize_operation(SUMMARY))
               or _switched_off(request))
    if refused is not None:
        return refused
    return _answer(request, access.read_thread_summary(thread_id, SUMMARY))
