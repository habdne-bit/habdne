"""AI proposals: what the extractor proposes, and what a person decides.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.1 to §5.3; the Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_SLICE9_ai_assistance.md`, §2 to §4);
migration `0010`; Developer Reference Spec v0.1 §17.

* **`propose`** runs `assistance.extract`, or the provider `assistance.provider`
  has connected (none), on one observation about one property and stores what
  it finds. It changes nothing else.
* **`decide`** records one final human decision. An ATTRIBUTE approved or
  corrected becomes one claim through `truth.record_claim`, `DECLARED`, its
  origin the observation. No other kind changes anything.
* **`listed`** is the person's reading: each proposal with the words it was
  read from, cut from the stored text at the read, and how it compares with
  what the property holds.

The rows hold a code, a number or a location id, and a span; never the words.
Each function runs inside the caller's transaction.
"""
from __future__ import annotations

import json
import math
import uuid
from decimal import Decimal
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..assistance import extract as rules
from ..assistance import provider as providers
from . import truth

MAX_TEXT = 20_000
BIGINT_MAX = 2**63 - 1
AREA_KINDS = frozenset({"LAND_AREA", "BUILT_AREA", "AREA"})
DECISIONS = frozenset({"APPROVED", "CORRECTED", "REJECTED"})


class AssistanceError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        self.code, self.detail = code, detail
        super().__init__(detail)


class NotFound(AssistanceError):
    """Answered as the route's own check answers: never a 404 (Delta §1.2)."""

    def __init__(self, what: str) -> None:
        super().__init__("OBJECT_NOT_AUTHORIZED", f"not an available {what}")


class ProposalNotFound(NotFound):
    def __init__(self) -> None:
        super().__init__("proposal")


class Invalid(AssistanceError):
    def __init__(self, detail: str) -> None:
        super().__init__("VALIDATION_FAILED", detail)


def _json(value: Any) -> str | None:
    """A Decimal area as a JSON number; two decimals at most, so exact."""
    if value is None:
        return None
    return json.dumps(value, default=lambda d: int(d) if d == d.to_integral_value() else float(d))


# --- proposing ----------------------------------------------------------------

def _locations(session: Session) -> list[rules.LocationName]:
    """The canonical names and confirmed aliases of the places a person may
    select."""
    return [rules.LocationName(str(r.location_id),
                               str(r.parent_id) if r.parent_id else None, r.name)
            for r in session.execute(text(
                """SELECT l.location_id, l.parent_id, n.name
                     FROM turab.locations l
                     JOIN LATERAL (SELECT l.canonical_ar AS name
                                   UNION SELECT l.canonical_fr
                                   UNION SELECT alias_text FROM turab.location_aliases a
                                          WHERE a.location_id = l.location_id
                                            AND a.is_confirmed) n ON n.name IS NOT NULL
                    WHERE l.active_for_selection"""))]


def _registered(session: Session, property_type: str, found: rules.Proposal) -> bool:
    """Whether every reading is one the registry takes for this property."""
    try:
        for value in [found.value] if found.value is not None else found.candidates:
            truth.validate_attribute(session, property_type=property_type,
                                     attribute_code=found.attribute_code, value=value)
    except truth.Invalid:
        return False
    return True


def _vocabulary(session: Session) -> dict[str, tuple[str, list[str]]]:
    """The attributes a model may give: those whose values can hold no words."""
    return {r.code: (r.value_type, r.options) for r in session.execute(text(
        """SELECT d.code, d.value_type,
                  ARRAY(SELECT o.option_code FROM turab.attribute_options o
                         WHERE o.attribute_definition_id = d.attribute_definition_id AND o.active
                      ORDER BY o.sort_order, o.option_code) AS options
             FROM turab.attribute_definitions d
            WHERE d.active AND d.value_type IN ('ENUM', 'NUMBER', 'BOOLEAN')"""))}


def _read(session: Session, words: str) -> tuple[list[rules.Proposal], dict[str, str]]:
    """What the words say, and the trace of what read them (Spec §17.3)."""
    try:
        model = providers.chosen()
        if model is None:
            return rules.extract(words, _locations(session)), {
                "provider": rules.PROVIDER, "model": rules.MODEL,
                "model_version": rules.MODEL_VERSION, "parser": rules.PARSER_VERSION}
        return providers.read(model, words, _locations(session), _vocabulary(session)), {
            "provider": model.provider, "model": model.model, "model_version": model.version,
            "parser": model.parser_version}
    except providers.NotConnected:
        raise AssistanceError("AI_PROVIDER_NOT_CONNECTED",
                              "the configured provider is not connected") from None
    except providers.Failed:
        raise AssistanceError("AI_PROVIDER_FAILED",
                              "the provider gave no answer that can be used") from None


def propose(session: Session, *, observation_id: uuid.UUID, property_id: uuid.UUID,
            created_by_account_id: uuid.UUID) -> list[Mapping[str, Any]]:
    """Every proposal of this observation, property and parser version,
    written now or before."""
    observation = session.execute(
        text("SELECT raw_text FROM turab.observations WHERE observation_id = :o"),
        {"o": observation_id}).mappings().first()
    if observation is None:
        raise NotFound("observation")
    subject = _property(session, property_id)
    words = observation["raw_text"]
    if words is None or not words.strip():
        raise AssistanceError("OBSERVATION_HAS_NO_TEXT", "the observation holds no text to read")
    if len(words) > MAX_TEXT:
        raise Invalid(f"the observation's text is longer than {MAX_TEXT} characters")

    proposals, trace = _read(session, words)
    for found in proposals:
        if found.kind == "ATTRIBUTE" and not _registered(session, subject["property_type"], found):
            continue
        # Two callers at once: the second waits on the unique index, writes
        # nothing, and reads the first one's row below.
        session.execute(
            text("""INSERT INTO turab.ai_proposals
                           (observation_id, property_id, kind, attribute_code, value, candidates,
                            span_start, span_end, provider, model, model_version, parser_version,
                            extraction_confidence, created_by_account_id)
                    VALUES (:o, :p, :kind, :code, CAST(:value AS jsonb), CAST(:candidates AS jsonb),
                            :start, :end, :provider, :model, :model_version, :parser, :confidence, :a)
               ON CONFLICT DO NOTHING"""),
            {"o": observation_id, "p": property_id, "kind": found.kind,
             "code": found.attribute_code, "value": _json(found.value),
             "candidates": _json(found.candidates), "start": found.span_start,
             "end": found.span_end, **trace,
             "confidence": found.confidence, "a": created_by_account_id})
    return _rows(session, "p.observation_id = :o AND p.property_id = :p AND p.parser_version = :v",
                 {"o": observation_id, "p": property_id, "v": trace["parser"]})


def _property(session: Session, property_id: uuid.UUID) -> Mapping[str, Any]:
    try:
        return truth._subject(session, "PROPERTY", property_id)
    except truth.NotFound as exc:
        raise NotFound("property") from exc
    except truth.TruthError as exc:
        raise AssistanceError(exc.code, exc.detail) from exc


def _rows(session: Session, where: str, params: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = session.execute(
        text(f"""SELECT p.*, d.decision AS decided, d.corrected_value, d.reason_code, d.claim_id,
                        d.decided_at
                   FROM turab.ai_proposals p
                   LEFT JOIN turab.ai_proposal_decisions d USING (proposal_id)
                  WHERE {where}
               ORDER BY p.property_id, p.span_start, p.span_end, p.kind, p.attribute_code,
                        p.parser_version"""), params).mappings()
    out = []
    for row in rows:
        row = dict(row)
        decision = {"decision": row.pop("decided"),
                    **{k: row.pop(k) for k in ("corrected_value", "reason_code", "claim_id",
                                               "decided_at")}}
        out.append({**row, "decision": decision if decision["decision"] else None})
    return out


def view(row: Mapping[str, Any]) -> dict[str, Any]:
    """A row of `propose` or `listed` as the contract's type."""
    out = {k: row[k] for k in ("kind", "attribute_code", "value", "candidates", "provider",
                               "model", "model_version", "parser_version", "matched_text",
                               "comparison") if k in row}
    decision = row["decision"]
    if decision is not None:
        claim = decision["claim_id"]
        decision = {**decision, "claim_id": None if claim is None else str(claim),
                    "decided_at": decision["decided_at"].isoformat()}
    return {**{k: str(row[k]) for k in ("proposal_id", "observation_id", "property_id")}, **out,
            "extraction_confidence": float(row["extraction_confidence"]),
            "created_at": row["created_at"].isoformat(), "decision": decision}


# --- reading ------------------------------------------------------------------------

def listed(session: Session, observation_id: uuid.UUID) -> list[dict[str, Any]]:
    """The proposals of an observation, for the person who decides."""
    words = session.execute(
        text("SELECT raw_text FROM turab.observations WHERE observation_id = :o"),
        {"o": observation_id}).scalar_one_or_none()
    return [{**row,
             "matched_text": (words[row["span_start"]:row["span_end"]]
                              if words is not None and row["span_end"] <= len(words) else None),
             "comparison": _comparison(session, row)}
            for row in _rows(session, "p.observation_id = :o", {"o": observation_id})]


def _comparison(session: Session, row: Mapping[str, Any]) -> str | None:
    if row["value"] is None or row["kind"] == "PRICE":
        return None
    if row["kind"] == "ATTRIBUTE":
        held = session.execute(
            text("""SELECT resolved_value FROM turab.resolved_values
                     WHERE property_id = :p AND attribute_code = :c AND valid_to IS NULL
                       AND resolution_status = 'CURRENT'"""),
            {"p": row["property_id"], "c": row["attribute_code"]}).scalars().all()
        proposed = row["value"]
    else:
        location, land, built = session.execute(
            text("""SELECT canonical_location_id, land_area_m2, built_area_m2
                      FROM turab.properties WHERE property_id = :p"""),
            {"p": row["property_id"]}).one()
        if row["kind"] == "LOCATION":
            held, proposed = [str(location) if location else None], row["value"]["location_id"]
        else:
            held = {"LAND_AREA": [land], "BUILT_AREA": [built], "AREA": [land, built]}[row["kind"]]
            proposed = Decimal(str(row["value"]["area_m2"]))
        held = [h for h in held if h is not None]
    if not held:
        return "NO_CURRENT_VALUE"
    return "SAME" if proposed in held else "DIFFERENT"


# --- deciding -----------------------------------------------------------------------

def decide(session: Session, *, proposal_id: uuid.UUID, decision: str,
           corrected_value: Any = None, reason_code: str | None = None,
           decided_by_account_id: uuid.UUID) -> Mapping[str, Any]:
    if decision not in DECISIONS:
        raise Invalid(f"decision must be one of {sorted(DECISIONS)}")
    if (corrected_value is not None) != (decision == "CORRECTED"):
        raise Invalid("corrected_value goes with CORRECTED, and only with it")
    if (reason_code is not None) != (decision != "APPROVED"):
        raise Invalid("reason_code goes with CORRECTED and REJECTED, and only with them")
    if reason_code is not None and session.execute(
            text("SELECT 1 FROM turab.reason_codes WHERE code = :c AND category = 'AI_PROPOSAL' "
                 "AND active"), {"c": reason_code}).first() is None:
        raise Invalid("reason_code is not an active AI_PROPOSAL code")

    # The lock: two people deciding at once leave one decision and one claim.
    row = session.execute(
        text("SELECT * FROM turab.ai_proposals WHERE proposal_id = :q FOR UPDATE"),
        {"q": proposal_id}).mappings().first()
    if row is None:
        raise ProposalNotFound()
    if session.execute(text("SELECT 1 FROM turab.ai_proposal_decisions WHERE proposal_id = :q"),
                       {"q": proposal_id}).first() is not None:
        raise AssistanceError("AI_PROPOSAL_DECIDED", "this proposal already has its decision")
    if decision == "APPROVED" and row["value"] is None:
        raise AssistanceError("AI_PROPOSAL_AMBIGUOUS",
                              "an ambiguous proposal is corrected or rejected, never approved")
    if decision == "CORRECTED" and row["kind"] != "ATTRIBUTE":
        corrected_value = _corrected(session, row["kind"], corrected_value)

    claim_id = None
    if row["kind"] == "ATTRIBUTE" and decision != "REJECTED":
        claim_id = _claim(session, row, decision, corrected_value, decided_by_account_id)
    session.execute(
        text("""INSERT INTO turab.ai_proposal_decisions
                       (proposal_id, decision, corrected_value, reason_code, claim_id,
                        decided_by_account_id)
                VALUES (:q, :d, CAST(:v AS jsonb), :r, :c, :a)"""),
        {"q": proposal_id, "d": decision, "v": _json(corrected_value), "r": reason_code,
         "c": claim_id, "a": decided_by_account_id})
    return {"proposal_id": proposal_id, "decision": decision, "claim_id": claim_id}


def _claim(session: Session, row: Mapping[str, Any], decision: str, corrected_value: Any,
           account_id: uuid.UUID) -> uuid.UUID:
    """One DECLARED claim. Approved, it says who extracted it; corrected, the
    value is the person's and says nothing of the extractor."""
    source_id, observed_at = session.execute(
        text("SELECT source_id, observed_at FROM turab.observations WHERE observation_id = :o"),
        {"o": row["observation_id"]}).one()
    trace = {} if decision == "CORRECTED" else {
        "extracted_by": f"{row['provider']}/{row['model']}",
        "extraction_model_version": f"{row['model_version']}+{row['parser_version']}",
        "extraction_confidence": row["extraction_confidence"]}
    try:
        return truth.record_claim(
            session, subject_type="PROPERTY", subject_id=row["property_id"],
            attribute_code=row["attribute_code"],
            claimed_value=corrected_value if decision == "CORRECTED" else row["value"],
            source_id=source_id, observation_id=row["observation_id"], observed_at=observed_at,
            recorded_by_account_id=account_id, **trace)["claim_id"]
    except truth.TruthError as exc:
        raise AssistanceError(exc.code, exc.detail) from exc


def _corrected(session: Session, kind: str, value: Any) -> dict[str, Any]:
    """The person's value, in the shape of its kind (Delta §2)."""
    field = {"PRICE": "amount_dzd", "LOCATION": "location_id"}.get(kind, "area_m2")
    if not isinstance(value, dict) or set(value) != {field}:
        raise Invalid(f"a corrected {kind} is an object with {field} and nothing else")
    given = value[field]
    if kind == "PRICE":
        if type(given) is not int or not 0 < given <= BIGINT_MAX:
            raise Invalid("amount_dzd is a positive whole number of dinars")
    elif kind == "LOCATION":
        try:
            place = uuid.UUID(given)
        except (ValueError, TypeError, AttributeError):
            raise Invalid("location_id is not an identifier") from None
        if session.execute(text("SELECT 1 FROM turab.locations WHERE location_id = :l "
                                "AND active_for_selection"), {"l": place}).first() is None:
            raise Invalid("location_id is not an active location")
        return {field: str(place)}
    else:
        if type(given) not in (int, float) or not math.isfinite(given):
            raise Invalid("area_m2 is a number")
        area = Decimal(str(given))
        if not 0 < area <= rules.AREA_MAX or area != round(area, 2):
            raise Invalid("area_m2 is above zero, with two decimals at most")
    return {field: given}
