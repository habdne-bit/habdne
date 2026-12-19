"""The external-lead workflow — Slice 8, steps 1 and 2 (plan §5A.1, §5A.8;
Delta §3.1 to §3.4).

Ref: `docs/gate/SLICE_8_PLAN.md` §5A.1 (the status machine and its guards),
§5A.2 (the reason codes), the approved Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_SLICE8_external_lead_workflow.DRAFT.md`,
§3.1 contact attempts, §3.2 status), migration `0009`.

Two commands, each run inside the caller's transaction:

* **`record_contact_attempt`** writes one row of the append-only
  `external_lead_contact_attempts` and DERIVES the lead's status from the
  outcome (§5A.1's first table): a status is never set by hand here.
  `0009`'s trigger audits the attempt; the lead's UPDATE is audited here
  (step 2, Delta §4).
* **`change_lead_status`** moves a lead along §5A.1's second table.
  `CONSENTED` re-checks the grant under a `FOR SHARE` lock (F8-13, M4): a
  revocation committed before the lock is seen, and one attempted after it
  waits for this transaction. `CONSENTED` records that a current grant was
  seen; it authorizes nothing later (the conversion re-checks).

Where each rule lives (§5A.1): the service enforces the whole table; `0009`'s
trigger enforces the transition pairs, `CONSENTED`'s party and the closure
reasons as well; only the service derives a status from an attempt and
checks the grant under its lock. Neither is K06 (EN-02).

Step 2 adds the two reads, each one statement (one snapshot under READ
COMMITTED, PostgreSQL 16 §13.2.1):

* **`call_brief`** (Delta §3.3): what TURAB holds as records about a lead at
  the read. It carries no `raw_text`, URL, reference, `raw_payload`,
  metadata or contact point value: none is selected.
* **`queue_page`** (Delta §3.4): the open leads after a cursor, oldest first;
  the cursor is the key of the page's last item, nothing more.

Step 3 adds the conversion:

* **`convert_to_request`** (plan §5A.6, CORRECTION-009): a REQUEST lead,
  `CONSENTED` or `PENDING_INFO`, becomes one `RAW` assisted request of its
  party, the grant re-checked `FOR SHARE` and bound to it, its provenance
  carrying the lead's source, the lead `CONVERTED`. A PROPERTY conversion
  stays refused (G3-10 Q-2 (b)).

The routes are `api/routes/lead_workflow.py` and, for the conversion,
`api/routes/external_leads.py`; each refuses an unknown lead `403
OBJECT_NOT_AUTHORIZED` before calling these (Delta §3.0; Q-C2 for the
conversion).
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.orm import Session

from . import audit_rows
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
    before = audit_rows.row_json(session, "external_leads", lead_id)
    session.execute(
        text("""UPDATE turab.external_leads
                   SET status = CAST(:s AS turab.external_lead_status),
                       last_contact_at = GREATEST(last_contact_at, CAST(:t AS timestamptz))
                 WHERE external_lead_id = :l"""),
        {"s": status, "t": occurred_at, "l": lead_id})
    _audit_update(session, lead_id, before)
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
    before = audit_rows.row_json(session, "external_leads", lead_id)
    session.execute(
        text("""UPDATE turab.external_leads
                   SET status = CAST(:s AS turab.external_lead_status),
                       party_id = COALESCE(CAST(:p AS uuid), party_id),
                       close_reason_code = :r
                 WHERE external_lead_id = :l"""),
        {"s": to, "p": party_id, "r": reason_code, "l": lead_id})
    _audit_update(session, lead_id, before)
    return {"lead_id": lead_id, "status": to}


def _audit_update(session: Session, lead_id: uuid.UUID, before: str) -> None:
    """Delta §4: the lead's row before and after, as the frozen trigger would
    write it; `external_leads` has none (`audit_rows`). Capture already audits
    the row whole on INSERT; this adds no column capture does not."""
    audit_rows.write(session, "external_leads", lead_id, "UPDATE", before,
                     audit_rows.row_json(session, "external_leads", lead_id))


# --- step 2: the Call Brief (Delta §3.3) ------------------------------------------------

#: What TURAB can hold as a record about a lead, in the Delta's order.
KNOWN_FACTS = ("PARTY_IDENTIFIED", "CONTACT_POINT_VERIFIED", "CONSENT_CURRENT")

#: CORRECTION-009 §2.2: the conversion payload's required fields, for a
#: REQUEST lead. No record holds them before the conversion, so they are
#: always missing; each is named by its place in the conversion's body.
REQUEST_PAYLOAD_REQUIRED = ("payload.intent", "payload.transaction_intent")


def call_brief(session: Session, lead_id: uuid.UUID) -> dict[str, Any] | None:
    """Delta §3.3, computed in one statement; `None` when no lead has this id.

    `CONSENT_CURRENT` is the status command's own predicate (an
    `ASSISTED_ENTRY` grant of the lead's party, `GRANTED`, `revoked_at` null),
    read at the read and under no lock: it authorizes nothing, and every
    command re-checks the grant itself under its lock."""
    row = session.execute(
        text("""
            SELECT el.external_lead_id, el.lead_kind::text AS lead_kind,
                   el.status::text AS status, s.kind::text AS source_kind,
                   el.discovered_at, statement_timestamp() AS as_of,
                   el.party_id IS NOT NULL AS party_identified,
                   (SELECT count(*) FROM turab.external_lead_contact_attempts a
                     WHERE a.external_lead_id = el.external_lead_id) AS attempt_count,
                   last.outcome_code AS last_outcome_code,
                   last.occurred_at AS last_occurred_at,
                   EXISTS (SELECT 1 FROM turab.party_contact_points pcp
                             JOIN turab.contact_points cp
                               ON cp.contact_point_id = pcp.contact_point_id
                            WHERE pcp.party_id = el.party_id
                              AND cp.control_status = 'VERIFIED_CONTROL')
                     AS contact_point_verified,
                   EXISTS (SELECT 1 FROM turab.consent_grants g
                            WHERE g.party_id = el.party_id
                              AND g.scope = 'ASSISTED_ENTRY' AND g.status = 'GRANTED'
                              AND g.revoked_at IS NULL) AS consent_current
              FROM turab.external_leads el
              JOIN turab.sources s ON s.source_id = el.source_id
              LEFT JOIN LATERAL (
                   SELECT a.outcome_code, a.occurred_at
                     FROM turab.external_lead_contact_attempts a
                    WHERE a.external_lead_id = el.external_lead_id
                    ORDER BY a.occurred_at DESC, a.recorded_at DESC, a.attempt_id DESC
                    LIMIT 1) last ON true
             WHERE el.external_lead_id = :l"""),
        {"l": lead_id}).mappings().first()
    if row is None:
        return None
    held = {"PARTY_IDENTIFIED": row["party_identified"],
            "CONTACT_POINT_VERIFIED": row["contact_point_verified"],
            "CONSENT_CURRENT": row["consent_current"]}
    known = [fact for fact in KNOWN_FACTS if held[fact]]
    missing = [fact for fact in KNOWN_FACTS if not held[fact]]
    if row["lead_kind"] == "REQUEST":
        missing += REQUEST_PAYLOAD_REQUIRED
    permission_needed = [] if held["CONSENT_CURRENT"] else ["ASSISTED_ENTRY"]
    if row["lead_kind"] == "PROPERTY":
        permission_needed.append("PROPERTY_CONVERSION_NOT_AVAILABLE")
    return {
        "lead_id": str(row["external_lead_id"]),
        "lead_kind": row["lead_kind"],
        "status": row["status"],
        "source_kind": row["source_kind"],
        "discovered_at": row["discovered_at"].isoformat(),
        "attempts": {
            "count": row["attempt_count"],
            "last_outcome_code": row["last_outcome_code"],
            "last_occurred_at": (None if row["last_occurred_at"] is None
                                 else row["last_occurred_at"].isoformat()),
        },
        "known": known,
        "missing": missing,
        "permission_needed": permission_needed,
        "as_of": row["as_of"].isoformat(),
    }


# --- step 2: the paged queue (Delta §3.4) -----------------------------------------------

PAGE_DEFAULT, PAGE_MIN, PAGE_MAX = 50, 1, 200
CURSOR_MAX_LENGTH = 512
_CURSOR_ALPHABET = re.compile(r"[A-Za-z0-9_-]+", re.ASCII)
_CURSOR_KEYS = frozenset({"v", "at", "id"})


class CursorInvalid(LeadError):
    def __init__(self) -> None:
        super().__init__("VALIDATION_FAILED", "cursor is not one this queue issued")


def encode_cursor(discovered_at: datetime, lead_id: uuid.UUID) -> str:
    """Delta §3.4: base64url of `{"v":1,"at":…,"id":…}`, the key of the
    page's last item, `at` to the microsecond, in UTC. No padding."""
    payload = json.dumps(
        {"v": 1,
         "at": discovered_at.astimezone(timezone.utc).isoformat(timespec="microseconds"),
         "id": str(lead_id)},
        separators=(",", ":"))
    return base64.urlsafe_b64encode(payload.encode("ascii")).rstrip(b"=").decode("ascii")


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    """The key a cursor carries, or `CursorInvalid` (422): anything but the
    exact shape `encode_cursor` writes."""
    if len(cursor) > CURSOR_MAX_LENGTH or not _CURSOR_ALPHABET.fullmatch(cursor):
        raise CursorInvalid()
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        doc = json.loads(raw.decode("ascii"))
    except (binascii.Error, ValueError):
        raise CursorInvalid() from None
    if not isinstance(doc, dict) or set(doc) != _CURSOR_KEYS:
        raise CursorInvalid()
    version, at, lead = doc["v"], doc["at"], doc["id"]
    if type(version) is not int or version != 1 or not isinstance(at, str) \
            or not isinstance(lead, str):
        raise CursorInvalid()
    try:
        instant, lead_id = datetime.fromisoformat(at), uuid.UUID(lead)
    except ValueError:
        raise CursorInvalid() from None
    if instant.tzinfo is None:
        raise CursorInvalid()
    return instant, lead_id


def queue_page(session: Session, *, limit: int,
               after: tuple[datetime, uuid.UUID] | None) -> tuple[list[Mapping[str, Any]],
                                                                  str | None]:
    """Delta §3.4: one statement, so one snapshot. Returns the page's rows
    and the next cursor, `None` when no row followed."""
    if after is None:
        rows = session.execute(
            text("""SELECT external_lead_id, lead_kind::text AS lead_kind,
                           status::text AS status, discovered_at
                      FROM turab.external_leads
                     WHERE status NOT IN ('CONVERTED', 'DECLINED', 'CLOSED')
                     ORDER BY discovered_at, external_lead_id
                     LIMIT :n"""),
            {"n": limit + 1}).mappings().all()
    else:
        rows = session.execute(
            text("""SELECT external_lead_id, lead_kind::text AS lead_kind,
                           status::text AS status, discovered_at
                      FROM turab.external_leads
                     WHERE status NOT IN ('CONVERTED', 'DECLINED', 'CLOSED')
                       AND (discovered_at, external_lead_id)
                           > (CAST(:at AS timestamptz), CAST(:id AS uuid))
                     ORDER BY discovered_at, external_lead_id
                     LIMIT :n"""),
            {"at": after[0], "id": after[1], "n": limit + 1}).mappings().all()
    if len(rows) <= limit:
        return list(rows), None
    page = list(rows[:limit])
    last = page[-1]
    return page, encode_cursor(last["discovered_at"], last["external_lead_id"])


# --- step 3: the REQUEST conversion (plan §5A.6; CORRECTION-009) -------------------------

#: The statuses a lead is converted from (§5A.1's second table; `0009`'s
#: transition pairs).
CONVERTIBLE = frozenset({"CONSENTED", "PENDING_INFO"})

#: The request's scalar fields a conversion payload may carry (CORRECTION-009:
#: the frozen `RequestCreate` without `party_id`, `management_mode`,
#: `claim_status`; `criteria` apart). Each one given is recorded through
#: `provenance`, carrying the lead's `source_id`.
REQUEST_FIELDS = ("transaction_intent", "intent", "payment", "desired_property_type",
                  "property_type_importance", "primary_location_id", "location_importance",
                  "local_location_detail", "budget_target_dzd", "budget_max_dzd",
                  "budget_importance", "budget_flexibility")


def convert_to_request(session: Session, *, lead_id: uuid.UUID, target: str,
                       party_id: uuid.UUID, consent_id: uuid.UUID,
                       payload: Mapping[str, Any],
                       account_id: uuid.UUID) -> Mapping[str, Any]:
    """Plan §5A.6, in its order, inside the caller's transaction. Every
    refusal is raised before the first write, so it writes nothing and, the
    transaction rolled back, consumes no idempotency key.

    `payload` is the conversion payload as validated by the route (its
    budgets exact integers, its criteria values exact). Returns
    `{request_id, status}`, `status` the lead's, `CONVERTED`.

    1. The lead, locked `FOR UPDATE`: a PROPERTY target or a PROPERTY lead is
       `409 EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE` (G3-10 Q-2 (b)); a terminal
       lead `EXTERNAL_LEAD_TERMINAL`; any status but `CONSENTED` /
       `PENDING_INFO` `EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED`.
    2. The grant, locked `FOR SHARE` (F8-13, M4): `GRANTED`, not revoked,
       `ASSISTED_ENTRY`, its party the lead's party and the body's
       `party_id`; otherwise `409 CONSENT_NOT_CURRENT`. The lead's
       `CONSENTED` is not evidence (§5A.1). A revocation committed before
       the lock is seen; one attempted after it waits for this transaction.
    3. The request: the lead's party, `ASSISTED` / `UNCLAIMED`, `RAW` (the
       column's default); nothing moves it further (never activated).
    4. The grant bound to the request, purpose `ASSISTED_ENTRY`.
    5. Provenance: one observation and a claim per field given, then each
       criterion through `requests.add_criterion`; every row carries the
       lead's `source_id` (G3-10 Q-4 (c)).
    6. The lead: `CONVERTED`, `converted_request_id` set; its UPDATE audited
       here as the other commands audit it (Delta §4).
    """
    from . import consent as consent_service
    from . import requests as request_service
    from .external_leads import ConversionNotAvailable

    lead = session.execute(
        text("""SELECT lead_kind::text AS lead_kind, status::text AS status, party_id,
                       source_id
                  FROM turab.external_leads WHERE external_lead_id = :l FOR UPDATE"""),
        {"l": lead_id}).mappings().first()
    if lead is None:
        raise LeadNotFound()
    if target != "REQUEST" or lead["lead_kind"] != "REQUEST":
        raise ConversionNotAvailable()
    if lead["status"] in TERMINAL:
        raise LeadTerminal()
    if lead["status"] not in CONVERTIBLE:
        raise TransitionNotAllowed(lead["status"], "CONVERTED")
    if lead["party_id"] is None or lead["party_id"] != party_id:
        raise ConsentNotCurrent()
    grant = session.execute(
        text("""SELECT party_id, scope::text AS scope, status::text AS status, revoked_at
                  FROM turab.consent_grants WHERE consent_id = :c FOR SHARE"""),
        {"c": consent_id}).mappings().first()
    if (grant is None or grant["status"] != "GRANTED" or grant["revoked_at"] is not None
            or grant["scope"] != "ASSISTED_ENTRY" or grant["party_id"] != party_id):
        raise ConsentNotCurrent()

    given = {name: payload[name] for name in REQUEST_FIELDS
             if payload.get(name) is not None}
    row = request_service.create_request(
        session, party_id=party_id, management_mode="ASSISTED", claim_status="UNCLAIMED",
        created_by_account_id=account_id, **given)
    request_id = row["request_id"]
    consent_service.bind_consent(
        session, consent_id=consent_id, purpose="ASSISTED_ENTRY", resource_type="REQUEST",
        resource_id=request_id, bound_by_account_id=account_id)
    request_service.record_provenance(
        session, request_id=request_id, party_id=party_id, changes=given, previous=None,
        recorded_by_account_id=account_id, channel=request_service.UpdateChannel.STAFF_RECORDED,
        source_reference=lead["source_id"])
    for criterion in payload.get("criteria") or ():
        request_service.add_criterion(
            session, request_id=request_id, criterion_code=criterion["criterion_code"],
            importance=criterion["importance"], operator=criterion["operator"],
            value=criterion["value"], unit=criterion.get("unit"),
            blocking_if_unknown=criterion.get("blocking_if_unknown", False),
            sort_order=criterion.get("sort_order", 100),
            request_criterion_id=criterion.get("request_criterion_id"),
            recorded_by_account_id=account_id,
            channel=request_service.UpdateChannel.STAFF_RECORDED,
            source_reference=lead["source_id"])

    before = audit_rows.row_json(session, "external_leads", lead_id)
    session.execute(
        text("""UPDATE turab.external_leads
                   SET status = 'CONVERTED', converted_request_id = :r
                 WHERE external_lead_id = :l"""),
        {"r": request_id, "l": lead_id})
    _audit_update(session, lead_id, before)
    return {"request_id": request_id, "status": "CONVERTED"}
