"""Properties whose words mean what a request's words ask for.

Ref: the Contract Delta `docs/gate/drafts/CONTRACT_DELTA_SLICE9_deferred_rows.md`
§2; `docs/gate/SLICE_9_PLAN.md` §11.4; Developer Reference Spec v0.1 §12.3,
§26 (I).

**Rules constrain; semantics discover.** The candidates are the matching
engine's own, and one that fails a REQUIRED criterion is left out whatever its
words say. Nothing is written, and no score is given.
"""
from __future__ import annotations

import uuid
from typing import Any, Iterator

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..assistance import concepts
from ..matching import candidates, criteria, hard_gate, snapshots
from .matching_run import RunRefused

LIMIT = 20


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for inner in value.values():
            yield from _strings(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from _strings(inner)


def _asked(place: str | None, request: dict) -> str:
    """The request's own words, a clause for each."""
    free = [s for c in request["criteria"]
            if c["criterion_code"] == "CUSTOM_ATTRIBUTE" or c["operator"] == "TEXT_SEMANTIC"
            for s in _strings(c["value"])]
    return "\n".join([place or "", *free])


def _words(session: Session, properties: list[uuid.UUID]) -> dict[uuid.UUID, tuple[str | None,
                                                                                   list[str]]]:
    """Each property's place detail, and the texts behind its claims in force:
    a text only proposed for it may speak of another one (`AI_OTHER_PROPERTY`)."""
    return {r.property_id: (r.local_location_detail, r.texts) for r in session.execute(
        text("""SELECT p.property_id, p.local_location_detail,
                       ARRAY(SELECT o.raw_text FROM turab.observations o
                              WHERE o.raw_text IS NOT NULL AND o.observation_id IN (
                                    SELECT c.observation_id FROM turab.claims c
                                     WHERE c.property_id = p.property_id AND c.status = 'ACTIVE'
                                       AND (c.valid_from IS NULL OR c.valid_from <= now())
                                       AND (c.valid_to IS NULL OR c.valid_to > now()))) AS texts
                  FROM turab.properties p WHERE p.property_id = ANY(:ids)"""),
        {"ids": properties})}


def discover(session: Session, request_id: uuid.UUID) -> dict[str, Any]:
    """The contract's `Discovery`, for a request that exists. Refuses what the
    matching run refuses, with its codes."""
    try:
        # A property its owner only spoke of (D05) is not suggested: plan §7.
        found = [c for c in candidates.candidate_set(session, request_id).candidates
                 if c.offer_id is not None]
    except candidates.RequestNotMatchable as exc:
        raise RunRefused("REQUEST_NOT_MATCHABLE", "G4-8", str(exc)) from None
    request = snapshots.request_snapshot(session, request_id)
    try:
        plan = criteria.criteria_of(request, criteria.read_vocabulary(session, request))
    except criteria.CriterionRefused as exc:
        raise RunRefused("MATCHING_INPUT_REFUSED", exc.decision,
                         str(exc).removeprefix(f"{exc.decision}: ")) from None
    place = session.execute(
        text("SELECT local_location_detail FROM turab.requests WHERE request_id = :r"),
        {"r": request_id}).scalar_one()
    wanted = concepts.read(_asked(place, request))

    alike = []
    words = _words(session, sorted({c.property_id for c in found}))
    for candidate in found:
        detail, texts = words[candidate.property_id]
        shared = sorted(set(wanted) & set(concepts.read("\n".join([detail or "", *texts]))))
        similar = concepts.alike(place, detail)
        if shared or similar:
            alike.append((candidate, shared, similar))
    alike.sort(key=lambda a: (-len(a[1]), not a[2], a[0].property_id, a[0].offer_id))

    properties: list[dict[str, Any]] = []
    for candidate, shared, similar in alike:
        if len(properties) == LIMIT:
            break
        gate = hard_gate.evaluate(
            plan, request, snapshots.property_snapshot(session, candidate.property_id),
            snapshots.commercial_context_snapshot(session, candidate.offer_id))
        if gate.hard_gate_status != "FAIL":
            properties.append({
                "property_id": str(candidate.property_id), "offer_id": str(candidate.offer_id),
                "concepts": shared, "similar_place": similar,
                "hard_gate_status": gate.hard_gate_status})
    return {"request_id": str(request_id), "vocabulary_version": concepts.VERSION,
            "wanted": wanted, "properties": properties}
