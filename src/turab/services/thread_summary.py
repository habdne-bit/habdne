"""What a communication thread holds, computed at the read.

Ref: the Contract Delta `docs/gate/drafts/CONTRACT_DELTA_SLICE9_deferred_rows.md`
§3; `docs/gate/SLICE_9_PLAN.md` §11.4, §11.6 (21, 22); Developer Reference
Spec v0.1 §26 (H).

**Always the rules, never a provider,** whatever is configured: no consent of
the frozen five covers sending a message to a third party. A body is read only
while the consent it was stored under stands and its period has not passed
(`retention.READABLE`, J03), and no stored word is quoted.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..assistance import concepts
from ..assistance import extract as rules
from .ai_proposals import _json, _locations
from .communication import _archive_consent_holds
from .retention import READABLE


def _facts(texts: list[tuple[str, uuid.UUID, str]], places: list) -> list[dict[str, Any]]:
    """What the texts say, in their order. Said twice, it is given once, from
    where it was said last."""
    facts: dict[str, dict[str, Any]] = {}
    for origin, origin_id, words in texts:
        for p in rules.extract(words, places):
            said = {"kind": p.kind, "attribute_code": p.attribute_code,
                    "value": p.value, "candidates": p.candidates}
            key = _json(said)
            facts.pop(key, None)
            facts[key] = {**json.loads(key), "origin": origin, "origin_id": str(origin_id)}
    return list(facts.values())


def summary(session: Session, thread_id: uuid.UUID) -> dict[str, Any] | None:
    """The contract's `ThreadSummary`, or None for a thread that is not there."""
    thread = session.execute(
        text("SELECT party_id, opportunity_id FROM turab.communication_threads "
             "WHERE thread_id = :t"), {"t": thread_id}).mappings().first()
    if thread is None:
        return None
    # The consent is read first and `FOR SHARE`, as at the writing of a body:
    # a revocation that commits before it is seen, and one after it waits.
    consent = _archive_consent_holds(session, thread_id=thread_id, party_id=thread["party_id"])
    messages = session.execute(
        text(f"""SELECT m.message_id, m.direction::text AS direction, m.occurred_at,
                       CASE WHEN {READABLE} THEN m.body_text END AS body
                  FROM turab.communication_messages m WHERE m.thread_id = :t
              ORDER BY m.occurred_at, m.created_at, m.message_id"""),
        {"t": thread_id}).mappings().all()
    # A command on an opportunity records its note and outcome there, with the
    # request's party and no thread. A message's own interaction holds no note.
    recorded = session.execute(
        text("""SELECT interaction_id, interaction_type::text AS type, outcome_code, occurred_at,
                       CASE WHEN metadata->>'message_id' IS NULL THEN summary END AS note
                  FROM turab.interactions
                 WHERE thread_id = :t OR (thread_id IS NULL AND opportunity_id = :o
                                          AND party_id = :party)
              ORDER BY occurred_at, created_at, interaction_id"""),
        {"t": thread_id, "o": thread["opportunity_id"], "party": thread["party_id"]}
        ).mappings().all()

    calls = [r for r in recorded if r["type"] == "CALL"]
    times = [r["occurred_at"] for r in (*messages, *calls)]
    spoken = [m["direction"] for m in messages if m["direction"] != "INTERNAL"]
    outcomes = [r["outcome_code"] for r in recorded if r["outcome_code"] is not None]
    bodies = [(m["occurred_at"], "MESSAGE", m["message_id"], m["body"])
              for m in messages if m["body"] and m["body"].strip()]
    notes = [(r["occurred_at"], "NOTE", r["interaction_id"], r["note"])
             for r in recorded if r["note"]]
    texts = [t[1:] for t in sorted([*bodies, *notes], key=lambda t: t[0])]
    return {
        "thread_id": str(thread_id),
        "messages": {d.lower(): sum(m["direction"] == d for m in messages)
                     for d in ("INBOUND", "OUTBOUND", "INTERNAL")},
        "calls": len(calls),
        "first_at": min(times).isoformat() if times else None,
        "last_at": max(times).isoformat() if times else None,
        "awaiting_reply": spoken[-1:] == ["INBOUND"],
        "last_outcome": outcomes[-1] if outcomes else None,
        "content": "NO_CONSENT" if consent is None else "READ" if bodies else "NONE",
        "topics": sorted({c for _, _, words in texts for c in concepts.read(words)}),
        "facts": _facts(texts, _locations(session)),
    }
