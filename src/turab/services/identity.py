"""Identity Lite — Slice 3, step 7.

Ref: the contract's `postIdentityCandidatesGenerate`, `getIdentityCandidates`
and `postIdentityCandidatesCandidateIdReview`; ADR-03; Developer Spec §8
(pipeline §8.1, signals §8.2, "no automatic merge"); red-team E01–E04;
`docs/gate/SLICE_3_PLAN.md` §3.10 and §6.3; `docs/gate/SLICE_3_STEP7_DELIVERY.md`.

**Signals propose; a reviewer decides.** Generation writes only
`PENDING_REVIEW` rows. No path sets `CONFIRMED_SAME` without a reviewing
account.

**`CONFIRMED_SAME` is one transaction of three steps, in the order the schema
dictates (ADR-03):**
1. the alias mapping FIRST;
2. then the candidate's status (`trg_identity_same_requires_alias` refuses the
   status without the alias);
3. then review work (`tasks`) for every open match or opportunity that points
   at the property that has just become an alias.

Nothing is deleted or rewritten: sources, offers, claims, matches and
opportunities stay as they are (E01, E04). Step 3 starts no matching and
writes no `match_candidates` row.

The alias triggers raise P0001, which carries no constraint name. So each is
preceded by a pre-check under row locks, in the same transaction, that turns
it into a typed 409 (plan §2.1). The trigger remains the backstop.
"""
from __future__ import annotations

import json
import re
import uuid
from decimal import Decimal
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import audit_rows

#: The FROZEN contract's default, and the first algorithm. The column's own
#: default is `rules-0.2.0`, and it is never allowed to decide (plan §3.10):
#: the version is always written explicitly.
CONTRACT_DEFAULT_VERSION = "rules-0.1.0"

#: The algorithms this code implements. A version names an algorithm, so
#: storing one we did not run would misdescribe the candidate.
#: `rules-0.3.0` (Slice 9 plan §5.4, §11.4) is not `rules-0.2.0`: the column's
#: default must never pass for a version we run.
ADVANCED_VERSION = "rules-0.3.0"
#: What an omitted version means: the EFFECTIVE contract's default
#: (CORRECTION-010; `test_the_code_runs_the_default_the_effective_contract_declares`).
DEFAULT_VERSION = ADVANCED_VERSION
KNOWN_VERSIONS = frozenset({CONTRACT_DEFAULT_VERSION, ADVANCED_VERSION})

#: rules-0.1.0 area thresholds, as the ratio of the larger area to the
#: smaller. Developer Spec §8.2 gives the categories ("مساحة متقاربة" medium;
#: "مساحة 270 مقابل 600" a contradiction), not the numbers. These numbers are
#: this version's, and changing them makes a new version.
AREA_CLOSE_MAX_RATIO = Decimal("1.10")
AREA_CONTRADICTION_MIN_RATIO = Decimal("1.50")

DECISIONS = ("CONFIRMED_SAME", "CONFIRMED_DISTINCT", "UNSURE")
#: Final decisions. UNSURE is not final: it may be reviewed again.
FINAL = frozenset({"CONFIRMED_SAME", "CONFIRMED_DISTINCT"})
REASON_CATEGORY = "IDENTITY"
CORRECTIVE_REASON = "IDENTITY_CONSOLIDATED"


class IdentityError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        self.code, self.detail = code, detail
        super().__init__(detail)


class NotFound(IdentityError):
    def __init__(self, what: str) -> None:
        super().__init__("NOT_FOUND", f"no such {what}")


class Invalid(IdentityError):
    def __init__(self, detail: str) -> None:
        super().__init__("VALIDATION_FAILED", detail)


class NotCanonical(IdentityError):
    """The three alias-structure refusals (ADR-03: no chains)."""

    def __init__(self, detail: str) -> None:
        super().__init__("IDENTITY_ALIAS_NOT_CANONICAL", detail)


class AlreadyDecided(IdentityError):
    def __init__(self) -> None:
        super().__init__(
            "IDENTITY_CANDIDATE_DECIDED",
            "this candidate carries a final decision (CONFIRMED_SAME or "
            "CONFIRMED_DISTINCT); a final decision is not reviewed again")


class ActorRequired(IdentityError):
    def __init__(self) -> None:
        super().__init__("ACTION_NOT_PERMITTED",
                         "an identity decision needs a reviewing account")


# --- rules-0.1.0 -----------------------------------------------------------

def _normalized(value: str | None) -> str | None:
    if value is None:
        return None
    collapsed = re.sub(r"\s+", " ", value).strip().casefold()
    return collapsed or None


def _area(a: Decimal | None, b: Decimal | None) -> str:
    if a is None and b is None:
        return "BOTH_UNKNOWN"
    if a is None or b is None:
        return "ONE_UNKNOWN"
    ratio = max(a, b) / min(a, b)
    if ratio <= AREA_CLOSE_MAX_RATIO:
        return "CLOSE"
    if ratio >= AREA_CONTRADICTION_MIN_RATIO:
        return "CONTRADICTION"
    return "APART"


def signals_for(a: Mapping[str, Any], b: Mapping[str, Any], *,
                shared_party: bool) -> tuple[dict, dict]:
    """rules-0.1.0: the signals and their explanation for one blocked pair.

    Pure and id-free: the same inputs give the same two objects, and no
    identifier or timestamp enters them, so two pairs with equal facts get
    equal signals (plan §3.10, reproducibility).
    """
    land = _area(a["land_area_m2"], b["land_area_m2"])
    built = _area(a["built_area_m2"], b["built_area_m2"])
    da, db = _normalized(a["local_location_detail"]), _normalized(b["local_location_detail"])
    detail = "UNKNOWN" if da is None or db is None else ("EQUAL" if da == db else "DIFFERENT")
    signals = {
        "blocking": {"same_property_type": True, "same_canonical_location": True},
        "land_area": land,
        "built_area": built,
        "shared_offer_party": shared_party,
        "local_location_detail": detail,
    }
    strong = ["shared_offer_party"] if shared_party else []
    medium = sorted(["same_canonical_location"]
                    + [f"{k}_close" for k, v in (("land_area", land), ("built_area", built))
                       if v == "CLOSE"]
                    + (["local_location_detail_equal"] if detail == "EQUAL" else []))
    contradictions = sorted(f"{k}_contradiction"
                            for k, v in (("land_area", land), ("built_area", built))
                            if v == "CONTRADICTION")
    explanation = {
        "algorithm_version": CONTRACT_DEFAULT_VERSION,
        "strong": strong,
        "medium": medium,
        "contradictions": contradictions,
        "note": "signals propose; a reviewer decides (Developer Spec §8.3)",
    }
    return signals, explanation


# --- rules-0.3.0 -----------------------------------------------------------

def _compared(a: Any, b: Any) -> str:
    if a is None and b is None:
        return "BOTH_UNKNOWN"
    if a is None or b is None:
        return "ONE_UNKNOWN"
    return "EQUAL" if a == b else "DIFFERENT"


def advanced_signals(signals: dict, explanation: dict, a: Mapping[str, Any],
                     b: Mapping[str, Any], *, shared_phone: bool,
                     common_images: int) -> tuple[dict, dict]:
    """rules-0.3.0: rules-0.1.0's two objects and four more signals of
    Developer Spec §8.2. Pure and id-free, as `signals_for`; a signal is
    named, and the number behind it is not given.

    §8.2 calls SEVERAL identical images strong («عدة صور متطابقة»). One is
    named and is no evidence: two units of one project may share its brochure
    (M-10).

    Another number of floors is no contradiction, and the same confirmed floor
    no evidence: §8.2 says neither.
    """
    floors = _compared(a["floors"], b["floors"])
    floor = _compared(a["confirmed_floor"], b["confirmed_floor"])
    images = ("UNKNOWN" if not (a["has_images"] and b["has_images"]) else
              "SEVERAL" if common_images > 1 else "ONE" if common_images else "NONE")
    return (
        {**signals, "shared_verified_phone": shared_phone, "floors": floors,
         "confirmed_floor_number": floor, "identical_images": images},
        {**explanation,
         "strong": sorted(explanation["strong"]
                          + (["shared_verified_phone"] if shared_phone else [])
                          + (["identical_images"] if images == "SEVERAL" else [])),
         "medium": sorted(explanation["medium"]
                          + (["floors_equal"] if floors == "EQUAL" else [])),
         "contradictions": sorted(explanation["contradictions"] + (
             ["floor_number_contradiction"] if floor == "DIFFERENT" else []))})


# Blocking (Developer Spec §8.1 step 2): the same property type and the same
# known canonical location. Each unordered pair appears once, as (LEAST,
# GREATEST). "Neither is an alias" is decided in `_lock_and_recheck`, AFTER
# the lock. A filter here, before the lock, read the same table earlier and
# was subsumed by it: its mutation survived, so it was removed (review of
# c3aac8a).
_BLOCKED_PAIRS = """
    SELECT LEAST(p.property_id, q.property_id)    AS a_id,
           GREATEST(p.property_id, q.property_id) AS b_id
      FROM turab.properties p
      JOIN turab.properties q
        ON q.property_id > p.property_id
       AND q.property_type = p.property_type
       AND q.canonical_location_id = p.canonical_location_id
     WHERE p.canonical_location_id IS NOT NULL
       AND (CAST(:focus AS uuid) IS NULL
            OR CAST(:focus AS uuid) IN (p.property_id, q.property_id))
     ORDER BY 1, 2
"""

_FACTS = """
    SELECT property_id, land_area_m2, built_area_m2, local_location_detail
      FROM turab.properties WHERE property_id = ANY(:ids)
"""

_SHARED_PARTY = """
    SELECT EXISTS (SELECT 1 FROM turab.property_offers oa
                     JOIN turab.property_offers ob ON ob.party_id = oa.party_id
                    WHERE oa.property_id = :a AND ob.property_id = :b)
"""

#: A floor is CONFIRMED when the current value is the one its source claim
#: holds, the claim is still ACTIVE, and a person matched its details or a
#: professional checked it. A resolution may cite a claim of another value.
_ADVANCED_FACTS = """
    SELECT p.property_id,
           (SELECT r.resolved_value FROM turab.resolved_values r
             WHERE r.property_id = p.property_id AND r.attribute_code = 'FLOORS'
               AND r.valid_to IS NULL AND r.resolution_status = 'CURRENT') AS floors,
           (SELECT r.resolved_value FROM turab.resolved_values r
              JOIN turab.claims c ON c.claim_id = r.source_claim_id
             WHERE r.property_id = p.property_id AND r.attribute_code = 'FLOOR_NUMBER'
               AND r.valid_to IS NULL AND r.resolution_status = 'CURRENT'
               AND c.status = 'ACTIVE' AND c.claimed_value = r.resolved_value
               AND c.effective_verification_level
                   IN ('DETAILS_MATCHED', 'PROFESSIONAL_CHECK')) AS confirmed_floor,
           EXISTS (SELECT 1 FROM turab.property_images i
                    WHERE i.property_id = p.property_id) AS has_images
      FROM turab.properties p WHERE p.property_id = ANY(:ids)
"""

#: Two DIFFERENT offering parties holding one phone whose control was
#: verified. One party offering both is `shared_offer_party` already.
_SHARED_PHONE = """
    SELECT EXISTS (SELECT 1 FROM turab.property_offers oa
                     JOIN turab.party_contact_points pa ON pa.party_id = oa.party_id
                     JOIN turab.contact_points cp
                       ON cp.contact_point_id = pa.contact_point_id
                      AND cp.kind = 'PHONE' AND cp.control_status = 'VERIFIED_CONTROL'
                     JOIN turab.party_contact_points pb
                       ON pb.contact_point_id = pa.contact_point_id
                      AND pb.party_id <> pa.party_id
                     JOIN turab.property_offers ob ON ob.party_id = pb.party_id
                    WHERE oa.property_id = :a AND ob.property_id = :b)
"""

#: The images of the same bytes both properties were seen with.
_COMMON_IMAGES = """
    SELECT count(*) FROM turab.property_images a
      JOIN turab.property_images b USING (content_hash)
     WHERE a.property_id = :a AND b.property_id = :b
"""

_COLUMNS = """identity_candidate_id, property_a_id, property_b_id, generated_at,
              signals, explanation, review_status::text AS review_status,
              review_reason_code, review_reason_text, reviewer_account_id,
              reviewed_at, algorithm_version"""


def _candidate_for_pair(session: Session, a: uuid.UUID, b: uuid.UUID):
    return session.execute(text(f"""
        SELECT {_COLUMNS} FROM turab.property_identity_candidates
         WHERE LEAST(property_a_id, property_b_id) = :a
           AND GREATEST(property_a_id, property_b_id) = :b"""),
        {"a": a, "b": b}).mappings().first()


def generate(session: Session, *, property_id: uuid.UUID | None,
             algorithm_version: str | None) -> list[Mapping[str, Any]]:
    """Propose candidates; return every PENDING_REVIEW candidate for the pairs
    considered, whether written now or already pending.

    - A pair that already has a DECIDED or UNSURE candidate is not re-opened
      and not returned; it is already in review or decided.
    - A pair already PENDING is returned unchanged: re-generation is
      idempotent (plan §3.10).
    - Two generators racing on one pair: `ux_identity_pair` admits one row.
      The other's INSERT fails inside a SAVEPOINT and reads the winner's row,
      so both calls succeed (plan §6.3, third row). Generation DOES lock
      rows: `_lock_and_recheck` takes `FOR SHARE` on every property it may
      pair. Two generators' `FOR SHARE` locks are compatible with each other
      (PostgreSQL 16 documentation, §13.3.2), so the locks do not serialise
      two generators. What decides between them is the pair index.
    """
    version = DEFAULT_VERSION if algorithm_version is None else algorithm_version
    if version not in KNOWN_VERSIONS:
        raise Invalid("algorithm_version names no implemented algorithm; the "
                      f"implemented ones are {', '.join(sorted(KNOWN_VERSIONS))}")
    if property_id is not None:
        exists = session.execute(text(
            "SELECT 1 FROM turab.properties WHERE property_id = :p"),
            {"p": property_id}).first()
        if exists is None:
            raise NotFound("property")
        # A focus that is an alias is refused in `_lock_and_recheck`, after
        # the lock. A check here, before it, was subsumed and removed.

    pairs = session.execute(text(_BLOCKED_PAIRS), {"focus": property_id}).all()
    pairs = _lock_and_recheck(session, pairs, property_id)
    facts = {r["property_id"]: r for r in session.execute(
        text(_FACTS), {"ids": list({x for pair in pairs for x in pair})}).mappings()}
    advanced = {} if version != ADVANCED_VERSION else {
        r["property_id"]: r for r in session.execute(
            text(_ADVANCED_FACTS), {"ids": list(facts)}).mappings()}

    out = []
    for a, b in pairs:
        existing = _candidate_for_pair(session, a, b)
        if existing is None:
            shared = session.execute(text(_SHARED_PARTY), {"a": a, "b": b}).scalar_one()
            signals, explanation = signals_for(facts[a], facts[b], shared_party=shared)
            if version == ADVANCED_VERSION:
                phone = session.execute(text(_SHARED_PHONE), {"a": a, "b": b}).scalar_one()
                images = session.execute(text(_COMMON_IMAGES), {"a": a, "b": b}).scalar_one()
                signals, explanation = advanced_signals(
                    signals, explanation, advanced[a], advanced[b], shared_phone=phone,
                    common_images=images)
            explanation = {**explanation, "algorithm_version": version}
            try:
                with session.begin_nested():
                    row = session.execute(text(f"""
                        INSERT INTO turab.property_identity_candidates
                               (property_a_id, property_b_id, signals, explanation,
                                review_status, algorithm_version)
                        VALUES (:a, :b, CAST(:s AS jsonb), CAST(:e AS jsonb),
                                'PENDING_REVIEW', :v)
                        RETURNING {_COLUMNS}"""),
                        {"a": a, "b": b, "s": json.dumps(signals, sort_keys=True),
                         "e": json.dumps(explanation, sort_keys=True), "v": version},
                    ).mappings().one()
            except IntegrityError as exc:
                if getattr(getattr(exc.orig, "diag", None), "constraint_name",
                           None) != "ux_identity_pair":
                    raise
                existing = _candidate_for_pair(session, a, b)
            else:
                audit_rows.write(session, "property_identity_candidates",
                                 row["identity_candidate_id"], "INSERT", None,
                                 audit_rows.row_json(session, "property_identity_candidates",
                                                     row["identity_candidate_id"]))
                out.append(row)
                continue
        if existing["review_status"] == "PENDING_REVIEW":
            out.append(existing)
    return out


def _lock_and_recheck(session: Session, pairs, focus: uuid.UUID | None):
    """Close the window between reading the pairs and inserting.

    Measured before each fix:
    - review of c3aac8a: a review committing B as an alias inside the window
      let generation insert a candidate pairing B;
    - review of 1935dc1: a PATCH committing a new `property_type` or
      `canonical_location_id` inside the window left a candidate whose signals
      claim a type and location that no longer matched.

    Under Read Committed the first read and a later lock may see two states,
    and a lock does not re-evaluate the earlier query's condition.

    So, in ONE statement, every involved property is locked in id order with
    `FOR SHARE`, and its blocking facts are read. A locking read that waited
    returns the row's newest committed version (PostgreSQL 16 documentation,
    §13.2.1), so the facts read are post-lock facts.
    - `FOR SHARE`, not `FOR KEY SHARE`: `FOR SHARE` conflicts with the
      `FOR NO KEY UPDATE` that any UPDATE of these non-key columns takes, and
      with the review's `FOR UPDATE` (§13.3.2). Until this transaction ends, no
      writer can change the type, location or alias status of a property it
      has proposed.
    - One ordered acquisition does not deadlock with a review, which also
      locks in id order.

    Then each pair is kept only if its blocking still holds on those facts
    (same type, same known location), and neither side is an alias. A focus
    that became an alias is the typed 409.
    """
    involved = sorted({x for pair in pairs for x in pair} | ({focus} if focus else set()))
    if not involved:
        return pairs
    facts = {r["property_id"]: r for r in session.execute(text("""
        SELECT property_id, property_type::text AS property_type, canonical_location_id
          FROM turab.properties
         WHERE property_id = ANY(:ids) ORDER BY property_id FOR SHARE"""),
        {"ids": involved}).mappings()}
    aliased = set(session.execute(text("""
        SELECT alias_property_id FROM turab.property_identity_aliases
         WHERE alias_property_id = ANY(:ids)"""), {"ids": involved}).scalars())
    if focus is not None and focus in aliased:
        raise NotCanonical("this property is an identity alias; generate "
                           "candidates for its canonical property")

    def still_blocked(a, b):
        fa, fb = facts[a], facts[b]
        return (fa["property_type"] == fb["property_type"]
                and fa["canonical_location_id"] is not None
                and fa["canonical_location_id"] == fb["canonical_location_id"])

    return [(a, b) for a, b in pairs
            if a not in aliased and b not in aliased and still_blocked(a, b)]


# --- review ------------------------------------------------------------------

def _reason(session: Session, code: str | None) -> None:
    if code is None:
        return
    ok = session.execute(text(
        "SELECT 1 FROM turab.reason_codes WHERE code = :c AND category = :k "
        "AND active"), {"c": code, "k": REASON_CATEGORY}).first()
    if ok is None:
        # The caller's text matched nothing: it is not echoed (step 5, §6.1).
        raise Invalid("reason_code is not an active IDENTITY reason code")


def review(session: Session, *, candidate_id: uuid.UUID, decision: str,
           canonical_property_id: uuid.UUID | None, reason_code: str | None,
           reason_text: str | None,
           reviewer_account_id: uuid.UUID | None) -> Mapping[str, Any]:
    if reviewer_account_id is None:
        raise ActorRequired()
    if decision not in DECISIONS:
        raise Invalid(f"decision must be one of {list(DECISIONS)}")
    candidate = session.execute(text(f"""
        SELECT {_COLUMNS} FROM turab.property_identity_candidates
         WHERE identity_candidate_id = :c FOR UPDATE"""),
        {"c": candidate_id}).mappings().first()
    if candidate is None:
        raise NotFound("identity candidate")
    if candidate["review_status"] in FINAL:
        raise AlreadyDecided()
    pair = (candidate["property_a_id"], candidate["property_b_id"])
    if decision == "CONFIRMED_SAME":
        if canonical_property_id is None:
            raise Invalid("canonical_property_id is required for CONFIRMED_SAME")
        if canonical_property_id not in pair:
            raise Invalid("canonical_property_id must be one of the candidate's pair")
    elif canonical_property_id is not None:
        raise Invalid("canonical_property_id is meaningful only for CONFIRMED_SAME; "
                      "omit it or send null")
    _reason(session, reason_code)

    # EVERY decision, not only CONFIRMED_SAME (review of c3aac8a): a pair
    # one of whose members has since become an alias is no longer a question
    # about two canonical records, and is not decided.
    _lock_pair_and_check(session, pair=pair, decision=decision,
                         canonical=canonical_property_id)
    before = audit_rows.row_json(session, "property_identity_candidates", candidate_id)
    tasks: list[uuid.UUID] = []
    if decision == "CONFIRMED_SAME":
        alias = pair[1] if canonical_property_id == pair[0] else pair[0]
        # 1. The alias FIRST (trg_identity_same_requires_alias).
        session.execute(text("""
            INSERT INTO turab.property_identity_aliases
                   (alias_property_id, canonical_property_id,
                    source_identity_candidate_id, reason_code, resolved_by_account_id)
            VALUES (:alias, :canon, :c, :r, :acct)"""),
            {"alias": alias, "canon": canonical_property_id, "c": candidate_id,
             "r": reason_code, "acct": reviewer_account_id})
        audit_rows.write(session, "property_identity_aliases", alias, "INSERT", None,
                         audit_rows.row_json(session, "property_identity_aliases", alias))

    # 2. The decision. What keeps a final decision from being overwritten is
    # the check above, made AFTER `FOR UPDATE`. Under Read Committed a
    # locking read that waited returns the row's newest committed version
    # (PostgreSQL 16 documentation, §13.2.1). So a concurrent reviewer that
    # waited sees the final state and is refused by the declared rule "a
    # final decision is not reviewed again". A second predicate here would
    # guard the same column of the same locked row, and no test could prove
    # it; it is deliberately absent.
    row = session.execute(text(f"""
        UPDATE turab.property_identity_candidates
           SET review_status = CAST(:d AS turab.identity_review_status),
               review_reason_code = :r, review_reason_text = :t,
               reviewer_account_id = :acct, reviewed_at = now()
         WHERE identity_candidate_id = :c
        RETURNING {_COLUMNS}"""),
        {"d": decision, "r": reason_code, "t": reason_text,
         "acct": reviewer_account_id, "c": candidate_id}).mappings().one()
    audit_rows.write(session, "property_identity_candidates", candidate_id, "UPDATE",
                     before, audit_rows.row_json(session, "property_identity_candidates",
                                                 candidate_id))

    if decision == "CONFIRMED_SAME":
        # 3. The corrective effect (ADR-03, E04).
        tasks = raise_review_work(session, alias=alias,
                                  canonical=canonical_property_id,
                                  candidate_id=candidate_id)
    return {**row, "review_tasks": tasks}


def _lock_pair_and_check(session: Session, *, pair, decision: str,
                         canonical: uuid.UUID | None) -> None:
    """Row locks on BOTH properties of the pair, in id order (no deadlock
    between two reviews, or with generation), then the checks, made AFTER the
    locks so that a concurrent review or generation cannot slip between them.

    For every decision: neither property may be an alias. For CONFIRMED_SAME
    also: the property that becomes the alias may not already be a canonical
    record (`enforce_identity_alias`, ADR-03: no chains).
    """
    session.execute(text("""
        SELECT property_id FROM turab.properties
         WHERE property_id IN (:x, :y) ORDER BY property_id FOR UPDATE"""),
        {"x": pair[0], "y": pair[1]})
    aliased = set(session.execute(text("""
        SELECT alias_property_id FROM turab.property_identity_aliases
         WHERE alias_property_id IN (:x, :y)"""), {"x": pair[0], "y": pair[1]}).scalars())
    if aliased:
        if decision == "CONFIRMED_SAME" and canonical in aliased:
            raise NotCanonical("the chosen canonical property is itself an identity "
                               "alias; choose its canonical record")
        raise NotCanonical("a property of this pair has become an identity alias; "
                           "the candidate is no longer decided; generate candidates "
                           "for its canonical record")
    if decision == "CONFIRMED_SAME":
        alias = pair[1] if canonical == pair[0] else pair[0]
        acts_as_canonical = session.execute(text("""
            SELECT EXISTS (SELECT 1 FROM turab.property_identity_aliases
                            WHERE canonical_property_id = :alias)"""),
            {"alias": alias}).scalar_one()
        if acts_as_canonical:
            raise NotCanonical("the other property of the pair already acts as a "
                               "canonical record; it cannot become an alias without "
                               "consolidating its aliases explicitly")


#: Open work pointing at the new alias.
#: - A match is open unless its LATEST review is REJECTED (the ordering
#:   `enforce_opportunity_gate()` itself uses: reviewed_at DESC,
#:   match_review_id DESC), or an opportunity has been created from it (the
#:   opportunity then carries it).
#: - An opportunity is open until CLOSED.
_OPEN_MATCHES = """
    SELECT m.match_id, m.request_id FROM turab.match_candidates m
     WHERE m.property_id = :alias
       AND (SELECT r.decision FROM turab.match_reviews r
             WHERE r.match_id = m.match_id
             ORDER BY r.reviewed_at DESC, r.match_review_id DESC
             LIMIT 1) IS DISTINCT FROM 'REJECTED'
       AND NOT EXISTS (SELECT 1 FROM turab.opportunities o
                        WHERE o.approved_match_id = m.match_id)
     ORDER BY m.match_id
"""
_OPEN_OPPORTUNITIES = """
    SELECT o.opportunity_id, o.request_id, o.approved_match_id,
           ARRAY(SELECT c.opportunity_id FROM turab.opportunities c
                  WHERE c.property_id = :canon AND c.request_id = o.request_id
                    AND c.status <> 'CLOSED' ORDER BY c.opportunity_id) AS duplicates
      FROM turab.opportunities o
     WHERE o.property_id = :alias AND o.status <> 'CLOSED'
     ORDER BY o.opportunity_id
"""


def raise_review_work(session: Session, *, alias: uuid.UUID, canonical: uuid.UUID,
                      candidate_id: uuid.UUID) -> list[uuid.UUID]:
    """One `RESOLVE_IDENTITY` task per open match or opportunity on the alias.

    It changes none of them. E04: when the canonical property already has an
    open opportunity for the same request, the task names it
    (`duplicate_open_opportunity_ids`), so the duplicate is surfaced as work
    rather than silently closed.
    """
    base = {"alias_property_id": str(alias), "canonical_property_id": str(canonical),
            "identity_candidate_id": str(candidate_id)}
    work = []
    for m in session.execute(text(_OPEN_MATCHES), {"alias": alias}).mappings():
        work.append((m["request_id"], m["match_id"],
                     {**base, "affected": "MATCH", "match_id": str(m["match_id"])}))
    for o in session.execute(text(_OPEN_OPPORTUNITIES),
                             {"alias": alias, "canon": canonical}).mappings():
        work.append((o["request_id"], o["approved_match_id"],
                     {**base, "affected": "OPPORTUNITY",
                      "opportunity_id": str(o["opportunity_id"]),
                      "duplicate_open_opportunity_ids": [str(d) for d in o["duplicates"]]}))
    created = []
    for request_id, match_id, payload in work:
        task_id = session.execute(text("""
            INSERT INTO turab.tasks (task_type, title, reason_code, request_id,
                                     property_id, match_id, payload)
            VALUES ('RESOLVE_IDENTITY', 'Review after identity consolidation',
                    :r, :req, :alias, :m, CAST(:p AS jsonb))
            RETURNING task_id"""),
            {"r": CORRECTIVE_REASON, "req": request_id, "alias": alias, "m": match_id,
             "p": json.dumps(payload, sort_keys=True)}).scalar_one()
        audit_rows.write(session, "tasks", task_id, "INSERT", None,
                         audit_rows.row_json(session, "tasks", task_id))
        created.append(task_id)
    return created


# --- list ----------------------------------------------------------------------

def list_candidates(session: Session, *, status: str | None, page: int,
                    page_size: int) -> tuple[list[Mapping[str, Any]], int]:
    """Newest first. `status` is compared as TEXT: the contract types it as a
    plain string with no enum, so a value naming no status returns nothing."""
    where = "(CAST(:s AS text) IS NULL OR review_status::text = CAST(:s AS text))"
    total = session.execute(text(
        f"SELECT count(*) FROM turab.property_identity_candidates WHERE {where}"),
        {"s": status}).scalar_one()
    rows = session.execute(text(f"""
        SELECT {_COLUMNS} FROM turab.property_identity_candidates WHERE {where}
         ORDER BY generated_at DESC, identity_candidate_id
         LIMIT :limit OFFSET :offset"""),
        {"s": status, "limit": page_size, "offset": (page - 1) * page_size}
    ).mappings().all()
    return list(rows), total


def view(row: Mapping[str, Any]) -> dict[str, Any]:
    """`IdentityCandidate`, field for field. Staff-only operations, so the
    audience is INTERNAL; `review_reason_text` is not in the schema and is
    not rendered."""
    return {
        "identity_candidate_id": str(row["identity_candidate_id"]),
        "property_a_id": str(row["property_a_id"]),
        "property_b_id": str(row["property_b_id"]),
        "signals": row["signals"],
        "explanation": row["explanation"],
        "review_status": row["review_status"],
        "review_reason_code": row["review_reason_code"],
        "generated_at": row["generated_at"].isoformat(),
        "algorithm_version": row["algorithm_version"],
    }
