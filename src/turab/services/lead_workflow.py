"""The external-lead workflow — Slice 8, step 1 (plan §5A.1, Delta §3.1, §3.2).

Ref: `docs/gate/SLICE_8_PLAN.md` §5A.1 (the status machine and its guards),
§5A.2 (the reason codes), the approved Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_SLICE8_external_lead_workflow.DRAFT.md`,
§3.1 contact attempts, §3.2 status), migration `0009`.

Two commands, each run inside the caller's transaction:

* **`record_contact_attempt`** writes one row of the append-only
  `external_lead_contact_attempts` and DERIVES the lead's status from the
  outcome (§5A.1's first table): a status is never set by hand here.
* **`change_lead_status`** moves a lead along §5A.1's second table.
  `CONSENTED` re-checks the grant under a `FOR SHARE` lock (F8-13, M4): a
  revocation committed before the lock is seen, and one attempted after it
  waits for this transaction. `CONSENTED` records that a current grant was
  seen; it authorizes nothing later (the conversion re-checks).

Where each rule lives (§5A.1): the service enforces the whole table; `0009`'s
trigger enforces the transition pairs, `CONSENTED`'s party and the closure
reasons as well; only the service derives a status from an attempt and
checks the grant under its lock. Neither is K06 (EN-02).

No route uses these yet: the Delta's operations are step 2.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.orm import Session

from .external_leads import LeadError, LeadNotFound

TERMINAL = frozenset({"CONVERTED", "DECLINED", "CLOSED"})

#: Delta §3.1: the channels an attempt may name (the column's type has more).
ATTEMPT_CHANNELS = frozenset({"PHONE", "WHATSAPP", "SMS", "IN_PERSON", "OTHER"})

#: §5A.1, first table: the status an outcome leads to, from the statuses in
#: `REACHABLE_FROM`. From any other non-terminal status, the status is unchanged.
OUTCOME_STATUS = {
    "LEAD_NO_ANSWER": "CONTACT_ATTEMPTED",
    "LEAD_WRONG_NUMBER": "UNREACHABLE",
    "LEAD_NUMBER_NOT_IN_SERVICE": "UNREACHABLE",
    "LEAD_REACHED": "CONTACTED",
}
REACHABLE_FROM = frozenset({"DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE"})

#: §5A.1, second table: the moves the status command makes, target -> sources.
#: `CONVERTED` is never one: the conversion alone reaches it (§5A.6).
NON_TERMINAL = frozenset({"DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED",
                          "CONSENT_PENDING", "CONSENTED", "PENDING_INFO"})
COMMAND_MOVES = {
    "CONSENT_PENDING": frozenset({"CONTACTED"}),
    "CONSENTED": frozenset({"CONTACTED", "CONSENT_PENDING"}),
    "PENDING_INFO": frozenset({"CONSENTED"}),
    "DECLINED": NON_TERMINAL,
    "CLOSED": NON_TERMINAL,
}


class LeadTerminal(LeadError):
    def __init__(self) -> None:
        super().__init__("EXTERNAL_LEAD_TERMINAL", "the lead is closed; nothing is recorded on it")


class TransitionNotAllowed(LeadError):
    def __init__(self, source: str, target: str) -> None:
        super().__init__("EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED",
                         f"a lead does not move from {source} to {target}")


class ConsentNotCurrent(LeadError):
    def __init__(self) -> None:
        super().__init__("CONSENT_NOT_CURRENT",
                         "no current ASSISTED_ENTRY grant of that party under that id")


class LeadInputInvalid(LeadError):
    def __init__(self, detail: str) -> None:
        super().__init__("VALIDATION_FAILED", detail)


def _locked_lead(session: Session, lead_id: uuid.UUID) -> Mapping[str, Any]:
    row = session.execute(
        text("""SELECT status::text AS status, last_contact_at
                  FROM turab.external_leads WHERE external_lead_id = :l FOR UPDATE"""),
        {"l": lead_id}).mappings().first()
    if row is None:
        raise LeadNotFound()
    return row


def _code_in(session: Session, code: str, category: str) -> bool:
    return session.execute(
        text("SELECT 1 FROM turab.reason_codes WHERE code = :c AND category = :k"),
        {"c": code, "k": category}).first() is not None


def record_contact_attempt(session: Session, *, lead_id: uuid.UUID, channel: str,
                           outcome_code: str, occurred_at: datetime,
                           operator_account_id: uuid.UUID) -> Mapping[str, Any]:
    """Delta §3.1: one attempt recorded, the lead's status derived from it.
    Returns `{attempt_id, lead_id, lead_status}`. Every refusal raises before
    anything is written."""
    lead = _locked_lead(session, lead_id)
    if lead["status"] in TERMINAL:
        raise LeadTerminal()
    if channel not in ATTEMPT_CHANNELS:
        raise LeadInputInvalid("channel is not one an attempt may name")
    if outcome_code not in OUTCOME_STATUS or not _code_in(session, outcome_code, "LEAD_CONTACT"):
        raise LeadInputInvalid("outcome_code is not a LEAD_CONTACT code")
    now = session.execute(text("SELECT clock_timestamp()")).scalar_one()
    if occurred_at > now:
        raise LeadInputInvalid("occurred_at is in the future")
    attempt_id = session.execute(
        text("""INSERT INTO turab.external_lead_contact_attempts
                  (external_lead_id, channel, outcome_code, occurred_at, operator_account_id)
                VALUES (:l, CAST(:c AS turab.communication_channel), :o, :t, :a)
                RETURNING attempt_id"""),
        {"l": lead_id, "c": channel, "o": outcome_code, "t": occurred_at,
         "a": operator_account_id}).scalar_one()
    status = (OUTCOME_STATUS[outcome_code] if lead["status"] in REACHABLE_FROM
              else lead["status"])
    session.execute(
        text("""UPDATE turab.external_leads
                   SET status = CAST(:s AS turab.external_lead_status),
                       last_contact_at = GREATEST(last_contact_at, CAST(:t AS timestamptz))
                 WHERE external_lead_id = :l"""),
        {"s": status, "t": occurred_at, "l": lead_id})
    return {"attempt_id": attempt_id, "lead_id": lead_id, "lead_status": status}


def change_lead_status(session: Session, *, lead_id: uuid.UUID, to: str,
                       party_id: uuid.UUID | None = None,
                       consent_id: uuid.UUID | None = None,
                       reason_code: str | None = None) -> Mapping[str, Any]:
    """Delta §3.2: the lead moved to `to`, or a refusal raised before any
    write. Returns `{lead_id, status}`."""
    if to not in COMMAND_MOVES:
        raise LeadInputInvalid("to is not a status the command sets")
    closing = to in ("DECLINED", "CLOSED")
    if closing and reason_code is None:
        raise LeadInputInvalid(f"{to} requires a reason_code")
    if not closing and reason_code is not None:
        raise LeadInputInvalid("a reason_code belongs to DECLINED or CLOSED only")
    consenting = to == "CONSENTED"
    if consenting and (party_id is None or consent_id is None):
        raise LeadInputInvalid("CONSENTED requires party_id and consent_id")
    if not consenting and (party_id is not None or consent_id is not None):
        raise LeadInputInvalid("party_id and consent_id belong to CONSENTED only")
    lead = _locked_lead(session, lead_id)
    if lead["status"] not in COMMAND_MOVES[to]:
        raise TransitionNotAllowed(lead["status"], to)
    if closing and not _code_in(session, reason_code, "LEAD_CLOSURE"):
        raise LeadInputInvalid("reason_code is not a LEAD_CLOSURE code")
    if consenting:
        # F8-13, M4: FOR SHARE conflicts with the revocation's UPDATE, so the
        # grant read here stays as read until this transaction ends.
        grant = session.execute(
            text("""SELECT party_id, scope::text AS scope, status::text AS status, revoked_at
                      FROM turab.consent_grants WHERE consent_id = :c FOR SHARE"""),
            {"c": consent_id}).mappings().first()
        if (grant is None or grant["status"] != "GRANTED" or grant["revoked_at"] is not None
                or grant["scope"] != "ASSISTED_ENTRY" or grant["party_id"] != party_id):
            raise ConsentNotCurrent()
    session.execute(
        text("""UPDATE turab.external_leads
                   SET status = CAST(:s AS turab.external_lead_status),
                       party_id = COALESCE(CAST(:p AS uuid), party_id),
                       close_reason_code = :r
                 WHERE external_lead_id = :l"""),
        {"s": to, "p": party_id, "r": reason_code, "l": lead_id})
    return {"lead_id": lead_id, "status": to}
