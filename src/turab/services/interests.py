"""Direct Interest — Slice 8 step 4 (G8-7) — and its conversion (red-team C02).

Ref: the contract's `postInterests` and `InterestCreate`; schema_v0.2.3.sql
`interests` and `ux_active_interest_per_pair`; `docs/gate/SLICE_8_PLAN.md`
§5A.5, §5A.7, §6.1 rows 2 and 4; `docs/gate/SLICE_8_STEP4_DELIVERY.md`.

**Eligibility, at the moment of writing, for every caller** (§5A.5 item 1).
The property must be publicly listed by the whole rule of
`public_listing.py`, evaluated inside the command's transaction
(`public_listing.is_listed`). Staff are held to the same rule: G8-7's review
direction recommends it "to everyone", applied under the delegation. An
interest written while the property was listed stays if it is delisted later:
it records a moment, and nothing here re-reads it.

**Absent and not eligible are one answer** (item 3). Both are refused by
`prepare`, before the idempotency key is claimed and before any write, with
the same exception and no message: `404 NOT_FOUND`, no detail, no row, no key
consumed, no audit row.

**One write** (item 6): an `interests` row and its command-layer audit row.
Never a request, a match, a task, an opportunity or a thread.

**One ACTIVE interest per pair** (item 5). A second one with a new key is
`409 INTEREST_ALREADY_ACTIVE`. Two concurrent inserts are serialized by the
partial unique index `ux_active_interest_per_pair`: the second waits for the
first and, once it commits, fails 23505, mapped to the same 409. No lock is
taken: the index is the guard.

**`convert`** (`docs/gate/drafts/CONTRACT_DELTA_C02_interest_conversion.md`) is the
only path from an interest to a request, and somebody asks for it: a new request of
the interest's party, or one the party has. It reads nothing of the property.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import audit_rows
from . import consent as consent_service
from . import parties as party_service
from . import requests as request_service
from .public_listing import is_listed

#: The partial unique index that serializes concurrent inserts (frozen schema).
ACTIVE_PAIR_INDEX = "ux_active_interest_per_pair"


class InterestError(Exception):
    """A typed refusal; `code` names its `ProblemCode`."""

    code = "VALIDATION_FAILED"


class PropertyNotListed(InterestError):
    """The property does not exist, or is not publicly listed now. One class,
    raised without a message, so the two cannot be told apart."""

    code = "NOT_FOUND"


class InterestAlreadyActive(InterestError):
    code = "INTEREST_ALREADY_ACTIVE"

    def __init__(self) -> None:
        super().__init__("An active interest already exists for this party and property.")


class InterestNotFound(InterestError):
    """Raised without a message: the answer another party's interest gives."""

    code = "NOT_FOUND"


class InterestNotActive(InterestError):
    code = "INTEREST_NOT_ACTIVE"

    def __init__(self) -> None:
        super().__init__("The interest was already converted or closed.")


class RequestNotLinkable(InterestError):
    """No request of the interest's party under that id: another's and none alike."""

    code = "LINKED_RECORD_NOT_FOUND"

    def __init__(self) -> None:
        super().__init__("the request to link does not exist")


class LinkedRequestClosed(InterestError):
    code = "REQUEST_CLOSED"

    def __init__(self) -> None:
        super().__init__("a closed request is not linked")


@dataclass(frozen=True, slots=True)
class Eligible:
    party_id: uuid.UUID
    property_id: uuid.UUID


def prepare(session: Session, *, party_id: uuid.UUID, property_id: uuid.UUID) -> Eligible:
    """Reads only, inside the command's transaction and before the key is
    claimed. The party first: a party that does not exist is `PartyNotFound`
    (404, no detail, as every party route). Then the property's eligibility."""
    exists = session.execute(
        text("SELECT 1 FROM turab.parties WHERE party_id = :id"), {"id": party_id},
    ).scalar_one_or_none()
    if exists is None:
        raise party_service.PartyNotFound()
    if not is_listed(session, property_id):
        raise PropertyNotListed()
    return Eligible(party_id=party_id, property_id=property_id)


def record(session: Session, eligible: Eligible) -> dict[str, Any]:
    """The one write. Under a savepoint, so a unique or foreign-key violation
    leaves the transaction usable long enough to be mapped and rolled back."""
    savepoint = session.begin_nested()
    try:
        row = session.execute(text("""
            INSERT INTO turab.interests (party_id, property_id)
            VALUES (:party, :property)
            RETURNING interest_id, status::text AS status"""),
            {"party": eligible.party_id, "property": eligible.property_id},
        ).mappings().one()
        savepoint.commit()
    except IntegrityError as exc:
        savepoint.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "")
        if constraint == ACTIVE_PAIR_INDEX:
            raise InterestAlreadyActive() from exc
        # Removed between `prepare` and the INSERT: the same answers as if
        # they had been absent from the start.
        if constraint == "interests_property_id_fkey":
            raise PropertyNotListed() from exc
        if constraint == "interests_party_id_fkey":
            raise party_service.PartyNotFound() from exc
        raise
    interest_id = row["interest_id"]
    audit_rows.write(session, "interests", interest_id, "INSERT", None,
                     audit_rows.row_json(session, "interests", interest_id))
    return {"interest_id": str(interest_id), "status": row["status"]}


def _lock_linkable(session: Session, request_id: uuid.UUID, party_id: uuid.UUID) -> None:
    """The request to link, locked as its closure's UPDATE locks it: a closure under way is
    waited for and seen, and two links by staff bind their grant one after the other."""
    row = session.execute(
        text("""SELECT party_id, status::text AS status FROM turab.requests
                 WHERE request_id = :r FOR NO KEY UPDATE"""),
        {"r": request_id}).mappings().first()
    if row is None or row["party_id"] != party_id:
        raise RequestNotLinkable()
    if row["status"] == "CLOSED":
        raise LinkedRequestClosed()


def _bound(session: Session, consent_id: uuid.UUID, request_id: uuid.UUID) -> bool:
    return session.execute(
        text("""SELECT 1 FROM turab.resource_consent_bindings
                 WHERE consent_id = :c AND request_id = :r AND purpose = 'ASSISTED_ENTRY'
                   AND revoked_at IS NULL"""),
        {"c": consent_id, "r": request_id}).first() is not None


def convert(session: Session, *, interest_id: uuid.UUID, account_id: uuid.UUID,
            by_staff: bool, consent_id: uuid.UUID | None,
            request: Mapping[str, Any] | None,
            linked_request_id: uuid.UUID | None) -> dict[str, Any]:
    """The Delta's rules 3 to 8, inside the command's transaction; `request` or
    `linked_request_id`, never both. Locks, in order: the interest, staff's grant, the
    request to link."""
    interest = session.execute(
        text("""SELECT party_id, status::text AS status FROM turab.interests
                 WHERE interest_id = :i FOR UPDATE"""), {"i": interest_id}).mappings().first()
    if interest is None:
        raise InterestNotFound()
    if interest["status"] != "ACTIVE":
        raise InterestNotActive()
    party_id = interest["party_id"]
    if by_staff:
        consent_service.require_current_grant(session, consent_id=consent_id,
                                              party_id=party_id, scope="ASSISTED_ENTRY")

    if linked_request_id is None:
        request_id = request_service.create_by_conversion(
            session, party_id=party_id, given=request, assisted=by_staff,
            account_id=account_id)
    else:
        request_id = linked_request_id
        _lock_linkable(session, request_id, party_id)
    if by_staff and not _bound(session, consent_id, request_id):
        consent_service.bind_consent(
            session, consent_id=consent_id, purpose="ASSISTED_ENTRY", resource_type="REQUEST",
            resource_id=request_id, bound_by_account_id=account_id)

    before = audit_rows.row_json(session, "interests", interest_id)
    session.execute(
        text("""UPDATE turab.interests
                   SET status = 'CONVERTED_TO_REQUEST', converted_request_id = :r
                 WHERE interest_id = :i"""), {"r": request_id, "i": interest_id})
    audit_rows.write(session, "interests", interest_id, "UPDATE", before,
                     audit_rows.row_json(session, "interests", interest_id))
    return {"interest_id": str(interest_id), "status": "CONVERTED_TO_REQUEST",
            "request_id": str(request_id),
            "outcome": "CREATED" if linked_request_id is None else "LINKED"}
