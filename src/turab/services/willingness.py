"""What an owner said about selling a POTENTIAL property (red-team D05).

Ref: `docs/gate/D05_PLAN.md` §3; the Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_D05_willingness.md`), whose rules the comments
number; migration `0013`.

**A statement grants no authority and is no consent.** It is DECLARED: who said
it, when, and who wrote it down. Nothing here can tell whether it was said.

`expected_price_dzd` is private: it stays in the statement and in its audit row.
The provenance row says only whether a price was stated.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Iterable, Mapping

from sqlalchemy import text
from sqlalchemy.orm import Session

from . import provenance
from .relations import CURRENT

STANCES = WILLING, NOT_WILLING = ("WILLING", "NOT_WILLING")
OPTIONAL = ("expected_price_dzd", "price_negotiable", "permission_scope")
_CASTS = {"transaction_type": "turab.transaction_type",
          "price_negotiable": "turab.price_negotiability",
          "permission_scope": "turab.sharing_scope"}

_COLUMNS = """s.willingness_statement_id, s.property_id, s.party_id,
              s.transaction_type::text AS transaction_type, s.stance, s.expected_price_dzd,
              s.price_negotiable::text AS price_negotiable,
              s.permission_scope::text AS permission_scope, s.stated_at, s.recorded_at"""
_LATEST = "s.stated_at DESC, s.recorded_at DESC, s.willingness_statement_id DESC"

#: Rule 1, stated once: each party's latest statement, while that party has a
#: relation to the property in force.
_IN_FORCE = f"""
    SELECT DISTINCT ON (s.property_id, s.party_id) {_COLUMNS}
      FROM turab.property_willingness_statements s
     WHERE s.property_id = ANY(:ids)
       AND EXISTS (SELECT 1 FROM turab.party_property_relations r
                    WHERE r.property_id = s.property_id AND r.party_id = s.party_id
                      AND {CURRENT})
     ORDER BY s.property_id, s.party_id, {_LATEST}"""


class WillingnessError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(detail)


def in_force(session: Session, property_id: uuid.UUID) -> list[Mapping[str, Any]]:
    """The statements in force on a property, one a party, the latest first."""
    return in_force_by_property(session, [property_id]).get(property_id, [])


def in_force_by_property(session: Session, property_ids: Iterable[uuid.UUID],
                         ) -> dict[uuid.UUID, list[Mapping[str, Any]]]:
    """The same, for many properties at once; one without any is not listed."""
    rows = session.execute(text(_IN_FORCE), {"ids": list(property_ids)}).mappings().all()
    found: dict[uuid.UUID, list[Mapping[str, Any]]] = {}
    for row in sorted(rows, key=lambda r: (r["stated_at"], r["recorded_at"],
                                           r["willingness_statement_id"]), reverse=True):
        found.setdefault(row["property_id"], []).append(row)
    return found


def spoken(session: Session, statement_id: uuid.UUID) -> dict[str, Any] | None:
    """One statement in full, with what the party who made it is to the property
    now. A relation is a stated fact here, never a permission (RFC-001 R4.5)."""
    row = session.execute(text(f"""
        SELECT {_COLUMNS},
               ARRAY(SELECT r.relation_code FROM turab.party_property_relations r
                      WHERE r.property_id = s.property_id AND r.party_id = s.party_id
                        AND {CURRENT}
                      ORDER BY r.relation_code COLLATE "C") AS relation_codes
          FROM turab.property_willingness_statements s
         WHERE s.willingness_statement_id = :s"""), {"s": statement_id}).mappings().first()
    return None if row is None else dict(row)


def _lock_property(session: Session, property_id: uuid.UUID) -> str:
    """The property's supply mode, under a lock an approval of it also takes."""
    supply = session.execute(
        text("SELECT supply_mode::text FROM turab.properties WHERE property_id = :p "
             "FOR NO KEY UPDATE"), {"p": property_id}).scalar_one_or_none()
    if supply is None:
        raise WillingnessError("NOT_FOUND", "no such property")
    return supply


def record(session: Session, *, property_id: uuid.UUID, party_id: uuid.UUID,
           transaction_type: str, stance: str, stated_at: datetime | None,
           recorded_by_account_id: uuid.UUID, **optional: Any) -> dict[str, Any]:
    """One more statement; none is changed (rule 3). The refusals are rule 2's,
    in its order, before anything is written."""
    from .properties import AliasNotCanonical, refuse_alias

    supply = _lock_property(session, property_id)
    try:
        refuse_alias(session, property_id)
    except AliasNotCanonical as exc:
        raise WillingnessError(exc.code, exc.detail) from exc
    if supply != "POTENTIAL":
        raise WillingnessError("PROPERTY_NOT_POTENTIAL",
                               "a willingness statement is about a POTENTIAL property")
    if session.execute(text("SELECT EXISTS (SELECT 1 FROM turab.property_offers "
                            "WHERE property_id = :p)"), {"p": property_id}).scalar_one():
        raise WillingnessError("PROPERTY_HAS_OFFER",
                               "this property has an offer; its terms belong there")
    if not session.execute(
            text("SELECT EXISTS (SELECT 1 FROM turab.party_property_relations "
                 f"WHERE property_id = :p AND party_id = :party AND {CURRENT})"),
            {"p": property_id, "party": party_id}).scalar_one():
        raise WillingnessError("PARTY_NOT_RELATED",
                               "the party has no relation to this property in force")

    now = session.execute(text("SELECT clock_timestamp()")).scalar_one()
    if stated_at is not None and stated_at > now:
        raise WillingnessError("VALIDATION_FAILED", "stated_at must not be in the future")
    columns = {"property_id": property_id, "party_id": party_id,
               "transaction_type": transaction_type, "stance": stance,
               "stated_at": stated_at or now, "recorded_by_account_id": recorded_by_account_id,
               **{name: optional[name] for name in OPTIONAL if name in optional}}
    values = ", ".join(f"CAST(:{c} AS {_CASTS[c]})" if c in _CASTS else f":{c}" for c in columns)
    statement_id = session.execute(
        text(f"INSERT INTO turab.property_willingness_statements ({', '.join(columns)}) "
             f"VALUES ({values}) RETURNING willingness_statement_id"), columns).scalar_one()
    row = session.execute(
        text(f"SELECT {_COLUMNS} FROM turab.property_willingness_statements s "
             "WHERE s.willingness_statement_id = :i"), {"i": statement_id}).mappings().one()
    provenance.record(
        session,
        subject=provenance.Subject.PROPERTY,
        subject_id=property_id,
        party_id=party_id,
        changes={"willingness_statement": {
            "willingness_statement_id": str(statement_id),
            "transaction_type": transaction_type,
            "stance": stance,
            "price_stated": row["expected_price_dzd"] is not None,
            "stated_at": row["stated_at"].isoformat(),
        }},
        previous=None,
        recorded_by_account_id=recorded_by_account_id,
        channel=provenance.UpdateChannel.STAFF_RECORDED,
    )
    return view(row, _ids_in_force(session, property_id))


def _ids_in_force(session: Session, property_id: uuid.UUID) -> set[uuid.UUID]:
    return {r["willingness_statement_id"] for r in in_force(session, property_id)}


def list_statements(session: Session, *, property_id: uuid.UUID, page: int,
                    page_size: int) -> tuple[list[dict[str, Any]], int]:
    """Every statement, the latest said first; `in_force` says which ones count."""
    if session.execute(text("SELECT 1 FROM turab.properties WHERE property_id = :p"),
                       {"p": property_id}).first() is None:
        raise WillingnessError("NOT_FOUND", "no such property")
    total = session.execute(
        text("SELECT count(*) FROM turab.property_willingness_statements "
             "WHERE property_id = :p"), {"p": property_id}).scalar_one()
    rows = session.execute(
        text(f"SELECT {_COLUMNS} FROM turab.property_willingness_statements s "
             f"WHERE s.property_id = :p ORDER BY {_LATEST} LIMIT :limit OFFSET :offset"),
        {"p": property_id, "limit": page_size, "offset": (page - 1) * page_size},
    ).mappings().all()
    counting = _ids_in_force(session, property_id)
    return [view(r, counting) for r in rows], total


def view(row: Mapping[str, Any], counting: set[uuid.UUID]) -> dict[str, Any]:
    """`WillingnessStatement`, for staff only (rule 5)."""
    return {
        "willingness_statement_id": str(row["willingness_statement_id"]),
        "property_id": str(row["property_id"]),
        "party_id": str(row["party_id"]),
        "transaction_type": row["transaction_type"],
        "stance": row["stance"],
        "expected_price_dzd": row["expected_price_dzd"],
        "price_negotiable": row["price_negotiable"],
        "permission_scope": row["permission_scope"],
        "stated_at": row["stated_at"].isoformat(),
        "recorded_at": row["recorded_at"].isoformat(),
        "in_force": row["willingness_statement_id"] in counting,
    }
