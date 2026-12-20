"""Direct Interest — Slice 8 step 4 (G8-7).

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
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import audit_rows
from . import parties as party_service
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
