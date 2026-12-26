"""The customer's answer to an opportunity (Slice 10, step 1).

Ref: the contract's `postOpportunitiesOpportunityIdResponses` (CUSTOMER, ADMIN,
OPERATOR), narrowed by CORRECTION-011; `docs/gate/SLICE_10_PLAN.md` §5.1, with
Q10-1 and Q10-2 as the user decided them on 2026-12-26; API_CONTRACTS v0.2
§4.11; Developer Reference Spec v0.1 §5.4, §20, §28.

- **An answer is an outcome.** It changes no request, criterion, property,
  offer or match; it closes nothing, sends nothing and raises no task.
- **Several answers are kept, and the latest counts.** `0012` refuses to
  rewrite or delete one. The time is read AFTER the opportunity's row lock, so
  that the latest is the one that took effect last: a transaction's own time
  (`now()`) is older than its wait.
- **The comment is in its own row only:** `audit_rows.WITHHELD` leaves it out of
  the audit row, and the interaction does not carry it.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.orm import Session

from . import audit_rows
from .opportunity_commands import OpportunityRefused, _lock, _record

OPERATION = "postOpportunitiesOpportunityIdResponses"
#: Spec §28, "Request feedback". The first five are `0012`'s; `OTHER` is the
#: frozen seed's. A test pins this tuple to the seed.
REASONS = ("PRICE", "LOCATION", "AREA", "CONDITION", "DOCUMENT", "OTHER")
#: Q10-1: the answers that move SHARED to ENGAGED. A refusal does not.
ENGAGING = frozenset({"INTERESTED", "NEED_MORE_INFORMATION"})


@dataclass(frozen=True, slots=True)
class Prepared:
    """What `prepare` decided, under the opportunity lock."""

    opportunity: Mapping[str, Any]
    response: str
    reason_code: str | None


def prepare(session: Session, *, opportunity_id: uuid.UUID, response: str,
            reason_code: str | None) -> Prepared:
    """Read-only. The reason (input, 422), then the lock and the state (409):
    CLOSED, then never shared."""
    if reason_code is not None and reason_code not in REASONS:
        raise OpportunityRefused(
            "RESPONSE_REASON_NOT_ALLOWED", "reason_code must be one of the feedback reasons",
            [{"field": "reason_code", "code": "RESPONSE_REASON_NOT_ALLOWED",
              "message": f"one of {list(REASONS)}"}])
    opportunity = _lock(session, opportunity_id)
    if opportunity["status"] == "NEW":
        raise OpportunityRefused("OPPORTUNITY_NOT_SHARED",
                                 "this opportunity was never shared; there is nothing to answer")
    return Prepared(opportunity, response, reason_code)


def record(session: Session, prepared: Prepared, *, comment: str | None,
           staff_account_id: uuid.UUID | None) -> dict[str, Any]:
    """The answer, the opportunity's move and one interaction, in the command's
    transaction. `staff_account_id` is None when the customer answers."""
    opportunity = prepared.opportunity
    row = session.execute(text("""
        INSERT INTO turab.opportunity_responses
               (opportunity_id, party_id, response, reason_code, comment, responded_at)
        SELECT :o, r.party_id, CAST(:response AS turab.opportunity_response), :reason,
               :comment, clock_timestamp()
          FROM turab.requests r WHERE r.request_id = :r
        RETURNING opportunity_response_id, responded_at"""),
        {"o": opportunity["opportunity_id"], "r": opportunity["request_id"],
         "response": prepared.response, "reason": prepared.reason_code,
         "comment": comment}).mappings().one()
    audit_rows.write(session, "opportunity_responses", row["opportunity_response_id"], "INSERT",
                     None, audit_rows.row_json(session, "opportunity_responses",
                                               row["opportunity_response_id"]))
    engages = opportunity["status"] == "SHARED" and prepared.response in ENGAGING
    session.execute(text("""
        UPDATE turab.opportunities
           SET status = CASE WHEN :engages THEN 'ENGAGED'::turab.opportunity_status
                             ELSE status END,
               engaged_at = CASE WHEN :engages THEN :at ELSE engaged_at END,
               last_activity_at = :at
         WHERE opportunity_id = :o"""),
        {"engages": engages, "at": row["responded_at"], "o": opportunity["opportunity_id"]})
    _record(session, opportunity,
            kind="INFO_REQUEST" if prepared.response == "NEED_MORE_INFORMATION" else "OTHER",
            channel=None, note=None, outcome_code=prepared.reason_code, at=row["responded_at"],
            operator_account_id=staff_account_id,
            metadata={"source_operation": OPERATION, "response": prepared.response,
                      "recorded_by": "CUSTOMER" if staff_account_id is None else "STAFF",
                      "status_before": opportunity["status"],
                      "status_after": "ENGAGED" if engages else opportunity["status"]})
    return {"opportunity_response_id": str(row["opportunity_response_id"]),
            "response": prepared.response}
