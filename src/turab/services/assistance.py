"""The assistance's switch, and what it computes at a read.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.3; the Contract Delta §1.3, §5 to §7;
Developer Reference Spec v0.1 §24 (M-14), §26 (H).

Nothing here writes. The narrative and the flags are computed at each read
and stored nowhere.
"""
from __future__ import annotations

import os
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..assistance import narrative
from ..matching.criteria import NOT_KNOWN_OPTIONS

SWITCH_VARIABLE = "TURAB_AI_ASSISTANCE"
#: M-14: "Buyer rejects 3 opportunities".
REJECTIONS = 3


def enabled() -> bool:
    """Off unless the variable is exactly `on`; read at each request."""
    return os.environ.get(SWITCH_VARIABLE) == "on"


def _labels(session: Session, table: str) -> dict[str, str]:
    rows = session.execute(text(f"SELECT code, label_ar FROM turab.{table}"))
    return {row.code: row.label_ar for row in rows}


def match_narrative(session: Session, match_id: uuid.UUID) -> dict[str, Any] | None:
    row = session.execute(
        text("SELECT eligibility::text AS eligibility, explanation FROM turab.match_candidates "
             "WHERE match_id = :m"), {"m": match_id}).mappings().first()
    if row is None:
        return None
    return {"match_id": str(match_id), "eligibility": row["eligibility"],
            "language": narrative.LANGUAGE,
            "lines": narrative.lines(row["eligibility"], row["explanation"],
                                     _labels(session, "criterion_definitions"),
                                     _labels(session, "reason_codes"))}


def property_flags(session: Session, property_id: uuid.UUID) -> list[dict[str, Any]]:
    """Delta §6, for a canonical property that exists."""
    location, land, built = session.execute(
        text("SELECT canonical_location_id, land_area_m2, built_area_m2 FROM turab.properties "
             "WHERE property_id = :p"), {"p": property_id}).one()
    known = {"p": property_id, "unknown": list(NOT_KNOWN_OPTIONS)}
    resolved = session.execute(
        text("""SELECT attribute_code FROM turab.resolved_values
                 WHERE property_id = :p AND valid_to IS NULL AND resolution_status = 'CURRENT'
                   AND resolved_value #>> '{}' <> ALL(:unknown)"""), known).scalars().all()
    # A resolution settles the claims recorded before it.
    contradicted = session.execute(
        text("""WITH current AS (
                  SELECT attribute_code, resolved_value, created_at FROM turab.resolved_values
                   WHERE property_id = :p AND valid_to IS NULL AND resolution_status = 'CURRENT'),
                held AS (
                  SELECT attribute_code, resolved_value AS value FROM current
                   UNION
                  SELECT c.attribute_code, c.claimed_value FROM turab.claims c
                    LEFT JOIN current r USING (attribute_code)
                   WHERE c.property_id = :p AND c.status = 'ACTIVE'
                     AND (c.valid_from IS NULL OR c.valid_from <= now())
                     AND (c.valid_to IS NULL OR c.valid_to > now())
                     AND (r.created_at IS NULL OR c.recorded_at > r.created_at))
                SELECT attribute_code FROM held WHERE value #>> '{}' <> ALL(:unknown)
                 GROUP BY attribute_code HAVING count(*) > 1 ORDER BY attribute_code"""),
        known).scalars().all()
    flags = []
    if location is None:
        flags.append(("MISSING_LOCATION", None))
    if land is None and built is None:
        flags.append(("MISSING_AREA", None))
    flags += [("MISSING_ATTRIBUTE", code) for code in ("DOCUMENT_TYPE", "RIGHT_TYPE")
              if code not in resolved]
    flags += [("CONTRADICTORY_CLAIMS", code) for code in contradicted]
    return [{"code": code, "attribute_code": attribute} for code, attribute in flags]


def request_flags(session: Session, request_id: uuid.UUID) -> list[dict[str, Any]]:
    """Delta §7 (M-14): different properties of one place the buyer rejected."""
    rows = session.execute(
        text("""SELECT p.canonical_location_id AS location_id,
                       count(DISTINCT p.property_id) AS count
                  FROM turab.opportunities o
                  LEFT JOIN turab.property_identity_aliases a
                         ON a.alias_property_id = o.property_id
                  JOIN turab.properties p
                    ON p.property_id = coalesce(a.canonical_property_id, o.property_id)
                 WHERE o.request_id = :r AND o.close_reason_code = 'BUYER_REJECTED'
                   AND p.canonical_location_id IS NOT NULL
              GROUP BY p.canonical_location_id HAVING count(DISTINCT p.property_id) >= :n
              ORDER BY p.canonical_location_id"""),
        {"r": request_id, "n": REJECTIONS}).mappings()
    return [{"code": "POSSIBLE_LOCATION_PREFERENCE_MISMATCH",
             "location_id": str(r["location_id"]), "count": r["count"]} for r in rows]
