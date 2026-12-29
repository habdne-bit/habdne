"""REQUEST: creation, typed updates with provenance, criteria, state — Slice 2.

Ref: IMPLEMENTATION_SLICES_v0.2.md Slice 2; Developer Reference Spec §5.2
(state machine), §15.1 (freshness); API_CONTRACTS `RequestCreate`,
`RequestPatch`, `RequestCriterion`, `RequestStateCommand`, `StateReconfirm`.

Three separations this module exists to keep, because collapsing any of them
is how a request stops being a real operational entity and becomes a saved
filter:

  * **data update** (`patch`) changes what the buyer wants;
  * **state transition** (`transition`) changes where the request is in its
    workflow;
  * **reconfirmation** (`reconfirm`) changes only when the information was
    last confirmed.

They are three commands, they take three different bodies in the contract,
and none of them silently performs another's job.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.orm import Session

from .. import exact_json
from . import freshness, parties, provenance

# --- the documented state machine -----------------------------------------
#
# Reference Spec §5.2, transcribed edge for edge:
#
#     RAW -> CONTACTED -> QUALIFIED -> ACTIVE
#     ACTIVE -> NEEDS_CONFIRMATION -> ACTIVE | PAUSED | CLOSED
#     PAUSED/CLOSED -> ACTIVE only by explicit reactivation or materially new
#                      request logic
#
# The contract's `RequestStateCommand` accepts any of six target states, so it
# permits transitions the state machine does not define. Those are REFUSED
# here and reported as an undefined transition rather than guessed at — see
# `UndefinedTransition`.

TRANSITIONS: dict[str, frozenset[str]] = {
    "RAW": frozenset({"CONTACTED"}),
    "CONTACTED": frozenset({"QUALIFIED"}),
    "QUALIFIED": frozenset({"ACTIVE"}),
    # ACTIVE -> PAUSED and ACTIVE -> CLOSED are ADOPTED additions: a request
    # is not required to pass through NEEDS_CONFIRMATION in order to be
    # paused or closed. Recorded in docs/gate/REQUEST_STATE_TRANSITIONS.md.
    "ACTIVE": frozenset({"NEEDS_CONFIRMATION", "PAUSED", "CLOSED"}),
    "NEEDS_CONFIRMATION": frozenset({"ACTIVE", "PAUSED", "CLOSED"}),
    "PAUSED": frozenset({"ACTIVE"}),
    "CLOSED": frozenset({"ACTIVE"}),
}

#: §5.2: "PAUSED/CLOSED -> ACTIVE only by explicit reactivation".
#:
#: The explicit act IS the command: a caller sending `target_status=ACTIVE` to
#: `/requests/{id}/state` from PAUSED or CLOSED has said so. An earlier draft
#: added a `reactivate` flag for the same meaning — an undeclared field, and a
#: second way of saying something the contract already expresses.
REACTIVATION_FROM = frozenset({"PAUSED", "CLOSED"})

#: The columns `RequestPatch` may touch. Anything else is not patchable, and
#: `status`, `claim_status`, `management_mode`, `version` and
#: `last_confirmed_at` are absent on purpose: each has its own command.
PATCHABLE = (
    "intent", "payment", "desired_property_type", "primary_location_id",
    "local_location_detail", "budget_target_dzd", "budget_max_dzd",
    "budget_flexibility",
)

#: Criterion importance values a non-human actor may never set or change.
#: Reference Spec: Required/Preferred/Flexible are the buyer's own words about
#: what is negotiable, and an inference engine rewriting them silently rewrites
#: the buyer's intent.
IMPORTANCE_VALUES = ("REQUIRED", "PREFERRED", "FLEXIBLE")


class RequestError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


class RequestNotFound(RequestError):
    def __init__(self) -> None:
        super().__init__("NOT_FOUND", "no such request")


class InvalidManagementCombination(RequestError):
    """The schema's own CHECK, surfaced as a typed error.

    ASSISTED must be UNCLAIMED; SELF_MANAGED and SHARED_MANAGEMENT must be
    CLAIMED. An assisted request inserted as CLAIMED would assert that a
    customer is managing a record they have never claimed.
    """

    def __init__(self, management_mode: str, claim_status: str) -> None:
        super().__init__(
            "VALIDATION_FAILED",
            f"{management_mode} cannot be {claim_status}: an assisted record is "
            "UNCLAIMED until it is claimed, and a self-managed one is CLAIMED",
        )


class UnknownParty(RequestError):
    """`party_id` names no party. In the body, so a refused field, as in
    `offers.UnknownParty` and a relation's."""

    def __init__(self, party_id: uuid.UUID) -> None:
        super().__init__("VALIDATION_FAILED",
                         f"party_id {party_id} is not a known party")


class UnknownLocation(RequestError):
    """`primary_location_id` names no location. Its foreign key was the only
    check, and answered 500; now as `properties.UnknownLocation`."""

    def __init__(self, location_id: uuid.UUID) -> None:
        super().__init__("VALIDATION_FAILED",
                         f"primary_location_id {location_id} is not a known location")


def _require_location(session: Session, location_id: uuid.UUID | None) -> None:
    """Before the write, so that a refusal writes nothing. No lock: no command
    deletes a location, and the application's role may not (K06)."""
    if location_id is None:
        return
    if session.execute(text("SELECT 1 FROM turab.locations WHERE location_id = :l"),
                       {"l": location_id}).scalar_one_or_none() is None:
        raise UnknownLocation(location_id)


class UnknownCriterionCode(RequestError):
    """The code is not in the master criteria registry.

    `request_criteria.criterion_code` is FK-constrained to
    `criterion_definitions`, which is what makes criteria STRUCTURED rather
    than free text: a criterion nothing can interpret is not a criterion, it
    is a note. Surfaced as a typed error so the caller learns which codes
    exist instead of receiving a constraint violation.
    """

    def __init__(self, code: str, known: list[str]) -> None:
        super().__init__(
            "VALIDATION_FAILED",
            # `code` is the caller's text and matched nothing: not echoed.
            "criterion_code is not a criterion in the master registry; "
            f"GET /master/criterion-definitions lists them ({len(known)} active)",
        )


#: Adopted closure reasons (migration 0002). A request is closed with one of
#: these and no other: an OPPORTUNITY code describes a different entity, and
#: the historical GENERAL/OTHER keeps its own meaning untouched.
CLOSURE_CATEGORY = "REQUEST_CLOSURE"

#: Requires a note, by its own definition ("another reason, explained in a
#: mandatory note"). A free-text escape hatch with nothing written in it is
#: the same as no reason at all.
CLOSURE_REASON_NEEDING_NOTE = "REQUEST_CLOSED_OTHER"


class UnknownReasonCode(RequestError):
    """`close_reason_code` is FK-constrained to `reason_codes`."""

    def __init__(self, code: str, known: list[str]) -> None:
        super().__init__(
            "VALIDATION_FAILED",
            # `code` is the caller's text and matched nothing: not echoed.
            "close_reason_code is not a REQUEST_CLOSURE reason; the adopted codes are "
            f"{known}",
        )


class ClosureReasonRequired(RequestError):
    def __init__(self) -> None:
        super().__init__(
            "VALIDATION_FAILED",
            "closing a request requires a reason_code from the REQUEST_CLOSURE "
            "category",
        )


class ClosureNoteRequired(RequestError):
    def __init__(self) -> None:
        super().__init__(
            "VALIDATION_FAILED",
            f"{CLOSURE_REASON_NEEDING_NOTE} requires a note explaining it",
        )


class ReactivationNeedsConfirmation(RequestError):
    """Reactivation is subject to the freshness policy, as decided.

    The closing decision permitted `/state` with `target_status=ACTIVE` to BE
    the explicit reactivation request, "with reactivation remaining subject to
    the activation and freshness conditions". The transition table alone does
    not deliver the second half: a request paused two years ago would come
    back ACTIVE carrying a confirmation nobody has checked since.

    So reactivation reads the ACTIVE policy. A request whose information is
    stale, or was never confirmed, stays where it is until someone reconfirms
    it — and `/reconfirm` deliberately does not move it, so the operator has
    to take both steps explicitly.

    Found by independent review (R-S2-04).
    """

    def __init__(self, state: str, threshold_days: int, policy_version: str) -> None:
        self.state = state
        detail = (
            "never confirmed" if state == "NEVER_CONFIRMED"
            else f"last confirmed more than {threshold_days} days ago"
        )
        super().__init__(
            "VALIDATION_FAILED",
            f"this request cannot be reactivated: it was {detail} "
            f"(policy {policy_version}). Reconfirm it first, then reactivate.",
        )


class ConfirmationInTheFuture(RequestError):
    """`confirmed_at` is after now.

    A confirmation is a record that someone checked — it cannot have happened
    later than the moment it is being recorded. Accepting one would let a
    single call place a request outside the freshness window indefinitely.
    Historical confirmations are still accepted: only the future is refused.
    """

    def __init__(self) -> None:
        super().__init__(
            "VALIDATION_FAILED",
            "confirmed_at cannot be in the future; a confirmation records "
            "something that has already happened",
        )


class CriterionNotOnThisRequest(RequestError):
    """The criterion id names nothing on this request.

    One message whether the id does not exist or belongs to a DIFFERENT
    request: distinguishing them would let a caller probe which criteria
    belong to which request.
    """

    def __init__(self, request_criterion_id: uuid.UUID) -> None:
        super().__init__(
            "NOT_FOUND",
            f"criterion {request_criterion_id} is not a criterion of this request",
        )


class DuplicateCriterionSlot(RequestError):
    """`UNIQUE(request_id, criterion_code, sort_order)` already taken.

    Surfaced as a typed error rather than a constraint violation, and it
    points at the change path: a caller who wants to alter an existing
    criterion sends its `request_criterion_id`.
    """

    def __init__(self, criterion_code: str, sort_order: int) -> None:
        super().__init__(
            "DUPLICATE_CRITERION_SLOT",
            f"this request already has {criterion_code!r} at sort_order "
            f"{sort_order}; to change it, send its request_criterion_id",
        )


class UndefinedTransition(RequestError):
    """The contract permits the target; the documented state machine does not.

    Reported rather than guessed. Inventing an edge here would add a workflow
    rule to TURAB by implementation accident.
    """

    def __init__(self, current: str, target: str) -> None:
        self.current, self.target = current, target
        allowed = sorted(TRANSITIONS.get(current, frozenset()))
        super().__init__(
            "VALIDATION_FAILED",
            f"{current} -> {target} is not a transition defined by the request "
            f"state machine; from {current} the defined targets are {allowed}",
        )


def _row(
    session: Session, request_id: uuid.UUID, *, for_update: bool = False
) -> Mapping[str, Any]:
    """Read a request. With `for_update`, lock it first.

    Every command that DECIDES from the row it reads must lock it (R-S2-02):
    under Read Committed a plain read is a snapshot, so a decision taken from
    it can be applied after another transaction has changed the thing the
    decision was about. A read for rendering does not need the lock and does
    not take it.
    """
    return _read_row(session, request_id, for_update)


def _read_row(session: Session, request_id: uuid.UUID, for_update: bool):
    row = session.execute(
        text(
            """SELECT request_id, party_id, status::text AS status,
                      transaction_intent::text AS transaction_intent,
                      intent::text AS intent, payment::text AS payment,
                      desired_property_type::text AS desired_property_type,
                      property_type_importance::text AS property_type_importance,
                      primary_location_id, location_importance::text AS location_importance,
                      local_location_detail, budget_target_dzd, budget_max_dzd,
                      budget_importance::text AS budget_importance,
                      budget_flexibility::text AS budget_flexibility,
                      last_confirmed_at,
                      management_mode::text AS management_mode,
                      claim_status::text AS claim_status,
                      version, created_by_account_id, created_at, updated_at
                 FROM turab.requests WHERE request_id = :r"""
            + (" FOR UPDATE" if for_update else "")
        ),
        {"r": request_id},
    ).mappings().first()
    if row is None:
        raise RequestNotFound()
    return row


# --- creation --------------------------------------------------------------

def create_request(
    session: Session,
    *,
    party_id: uuid.UUID,
    transaction_intent: str,
    intent: str,
    management_mode: str,
    claim_status: str,
    created_by_account_id: uuid.UUID | None,
    **optional: Any,
) -> Mapping[str, Any]:
    """Create a REQUEST, self-managed or assisted.

    The management pair is validated here as well as by the schema's CHECK, so
    the caller gets a typed error naming the rule rather than a constraint
    violation. Both are kept: the CHECK is what makes the rule true of data
    written by anything, including a future importer.
    """
    if management_mode == "ASSISTED" and claim_status != "UNCLAIMED":
        raise InvalidManagementCombination(management_mode, claim_status)
    if management_mode in ("SELF_MANAGED", "SHARED_MANAGEMENT") and claim_status != "CLAIMED":
        raise InvalidManagementCombination(management_mode, claim_status)
    try:
        parties.require_party(session, party_id)
    except parties.PartyNotFound:
        raise UnknownParty(party_id) from None
    _require_location(session, optional.get("primary_location_id"))

    columns = {
        "party_id": party_id,
        "transaction_intent": transaction_intent,
        "intent": intent,
        "management_mode": management_mode,
        "claim_status": claim_status,
        "created_by_account_id": created_by_account_id,
    }
    for name in (
        "payment", "desired_property_type", "property_type_importance",
        "primary_location_id", "location_importance", "local_location_detail",
        "budget_target_dzd", "budget_max_dzd", "budget_importance",
        "budget_flexibility",
    ):
        if optional.get(name) is not None:
            columns[name] = optional[name]

    casts = {
        "transaction_intent": "turab.request_transaction_intent",
        "intent": "turab.intent_stage",
        "payment": "turab.payment_method",
        "desired_property_type": "turab.property_type",
        "property_type_importance": "turab.criterion_importance",
        "location_importance": "turab.criterion_importance",
        "budget_importance": "turab.criterion_importance",
        "budget_flexibility": "turab.budget_flexibility",
        "management_mode": "turab.management_mode",
        "claim_status": "turab.account_claim_status",
    }
    names = ", ".join(columns)
    values = ", ".join(
        f"CAST(:{c} AS {casts[c]})" if c in casts else f":{c}" for c in columns
    )
    request_id = session.execute(
        text(f"INSERT INTO turab.requests ({names}) VALUES ({values}) "
             "RETURNING request_id"),
        columns,
    ).scalar_one()
    return _row(session, request_id)


#: The request's scalar fields a conversion may carry: the frozen `RequestCreate` without
#: `party_id`, `management_mode` and `claim_status`, `criteria` apart.
CONVERSION_FIELDS = ("transaction_intent", "intent", "payment", "desired_property_type",
                     "property_type_importance", "primary_location_id", "location_importance",
                     "local_location_detail", "budget_target_dzd", "budget_max_dzd",
                     "budget_importance", "budget_flexibility")


def create_by_conversion(session: Session, *, party_id: uuid.UUID, given: Mapping[str, Any],
                         assisted: bool, account_id: uuid.UUID,
                         source_reference: uuid.UUID | None = None) -> uuid.UUID:
    """A `RAW` request from what a lead's or an interest's conversion was given: a claim per
    field and per criterion, carrying `source_reference`. `ASSISTED` / `UNCLAIMED` when staff
    make it, `SELF_MANAGED` / `CLAIMED` when its party does. Nothing moves it further."""
    channel = UpdateChannel.STAFF_RECORDED if assisted else UpdateChannel.SELF_SERVICE
    fields = {name: given[name] for name in CONVERSION_FIELDS if given.get(name) is not None}
    request_id = create_request(
        session, party_id=party_id,
        management_mode="ASSISTED" if assisted else "SELF_MANAGED",
        claim_status="UNCLAIMED" if assisted else "CLAIMED",
        created_by_account_id=account_id, **fields)["request_id"]
    record_provenance(
        session, request_id=request_id, party_id=party_id, changes=fields, previous=None,
        recorded_by_account_id=account_id, channel=channel, source_reference=source_reference)
    for criterion in given.get("criteria") or ():
        add_criterion(
            session, request_id=request_id, criterion_code=criterion["criterion_code"],
            importance=criterion["importance"], operator=criterion["operator"],
            value=criterion["value"], unit=criterion.get("unit"),
            blocking_if_unknown=criterion.get("blocking_if_unknown", False),
            sort_order=criterion.get("sort_order", 100),
            request_criterion_id=criterion.get("request_criterion_id"),
            recorded_by_account_id=account_id, channel=channel,
            source_reference=source_reference)
    return request_id


def read_request(session: Session, request_id: uuid.UUID) -> Mapping[str, Any]:
    return _row(session, request_id)


# --- provenance ------------------------------------------------------------

#: Re-exported, not redefined: `provenance` owns it, so a channel added there
#: cannot be missing here. Importers of `requests.UpdateChannel` are unaffected.
UpdateChannel = provenance.UpdateChannel


def record_provenance(
    session: Session,
    *,
    request_id: uuid.UUID,
    party_id: uuid.UUID,
    changes: Mapping[str, Any],
    previous: Mapping[str, Any] | None,
    recorded_by_account_id: uuid.UUID | None,
    channel: UpdateChannel,
    source_reference: uuid.UUID | None = None,
    note: str | None = None,
    observation_kind: str = "FORM_SUBMISSION",
) -> uuid.UUID:
    """Record WHO acted, WHAT changed, WHEN, HOW it arrived — and whether any
    source backs it.

    The distinction this function exists to keep, and the reason it takes
    `channel` and `source_reference` separately:

        **A staff member typing a value is not evidence that the customer
        asked for it.**

    So an `observations` row carries:

      * `recorded_by_account_id` — the authenticated actor. Never inferred.
      * `channel` — SELF_SERVICE when the party's own account submitted it,
        STAFF_RECORDED when a member of staff did.
      * `source_reference` — an id for the call, message or document the staff
        member was working from, when there is one, and NULL when there is
        not. A NULL here is the honest statement that nobody recorded where
        this came from.
      * `payload.before` / `payload.after` — the previous and new values, so a
        reader can see what actually changed rather than only what it is now.

    And `claims.effective_verification_level` is left at its schema default of
    `DECLARED` for every row written here. **Nothing in this path raises a
    verification level.** Raising it is what `verification_events` is for, and
    a staff member retyping a value is not a verification of it.

    **Contractual gap, surfaced not filled.** `RequestPatch` carries no field
    for a source reference, so a client cannot attach the call or message it
    was working from. `source_reference` is therefore NULL on every update
    that arrives through the contract as frozen today — which the read
    surfaces as `source_recorded: false` rather than hiding. Accepting one
    needs a contract change.
    """
    return provenance.record(
        session,
        subject=provenance.Subject.REQUEST,
        subject_id=request_id,
        party_id=party_id,
        changes=changes,
        previous=previous,
        recorded_by_account_id=recorded_by_account_id,
        channel=channel,
        source_reference=source_reference,
        note=note,
        observation_kind=observation_kind,
    )


def provenance_for(session: Session, request_id: uuid.UUID) -> list[Mapping[str, Any]]:
    return provenance.read(
        session, subject=provenance.Subject.REQUEST, subject_id=request_id
    )


# --- typed update ----------------------------------------------------------

def patch_request(
    session: Session,
    *,
    request_id: uuid.UUID,
    changes: Mapping[str, Any],
    recorded_by_account_id: uuid.UUID | None,
    channel: UpdateChannel,
    source_reference: uuid.UUID | None = None,
    note: str | None = None,
) -> Mapping[str, Any]:
    """Change what the buyer wants. Never the status, never the confirmation.

    The version bump comes from `trg_requests_version`, so it happens for any
    update including one issued by something that forgets to ask.
    """
    unknown = set(changes) - set(PATCHABLE)
    if unknown:
        raise RequestError(
            "VALIDATION_FAILED",
            f"not updatable through this command: {sorted(unknown)}",
        )
    if not changes:
        raise RequestError("VALIDATION_FAILED", "no fields to update")

    before = _row(session, request_id)
    _require_location(session, changes.get("primary_location_id"))
    casts = {
        "intent": "turab.intent_stage",
        "payment": "turab.payment_method",
        "desired_property_type": "turab.property_type",
        "budget_flexibility": "turab.budget_flexibility",
    }
    assignments = ", ".join(
        f"{c} = CAST(:{c} AS {casts[c]})" if c in casts else f"{c} = :{c}"
        for c in changes
    )
    session.execute(
        text(f"UPDATE turab.requests SET {assignments} WHERE request_id = :request_id"),
        {**changes, "request_id": request_id},
    )
    record_provenance(
        session, request_id=request_id, party_id=before["party_id"],
        changes=changes, previous=before,
        recorded_by_account_id=recorded_by_account_id,
        channel=channel, source_reference=source_reference, note=note,
    )
    return _row(session, request_id)


# --- criteria --------------------------------------------------------------

def add_criterion(
    session: Session,
    *,
    request_id: uuid.UUID,
    criterion_code: str,
    importance: str,
    operator: str,
    value: Any,
    unit: str | None = None,
    blocking_if_unknown: bool = False,
    sort_order: int = 100,
    request_criterion_id: uuid.UUID | None = None,
    recorded_by_account_id: uuid.UUID | None = None,
    channel: UpdateChannel = UpdateChannel.STAFF_RECORDED,
    source_reference: uuid.UUID | None = None,
) -> Mapping[str, Any]:
    """Add a structured criterion, or CHANGE one, and bump the request version.

    `API_CONTRACTS_v0.2` §`POST /requests/{request_id}/criteria`: "Adds/changes
    structured criteria." The change half is selected by
    `request_criterion_id`, which `RequestCriterion` declares — so no new field
    is invented to carry an identifier the contract already has.

    Found by independent review (R-S2-03): the earlier implementation always
    inserted, so changing a criterion's value was impossible — a resend hit
    `UNIQUE(request_id, criterion_code, sort_order)`, and changing
    `sort_order` to get around it left the old criterion in place and
    duplicated the meaning.

    The bump is explicit. `request_criteria` has its own `set_updated_at`
    trigger and does NOT touch `requests.version`, so without it a criteria
    change would leave the request's version unmoved — and every consumer that
    uses the version to detect change, optimistic concurrency included, would
    miss it.
    """
    if importance not in IMPORTANCE_VALUES:
        raise RequestError("VALIDATION_FAILED", f"importance must be one of {IMPORTANCE_VALUES}")
    known = session.execute(
        text("SELECT code FROM turab.criterion_definitions WHERE active ORDER BY code")
    ).scalars().all()
    if criterion_code not in known:
        raise UnknownCriterionCode(criterion_code, list(known))

    # The PARENT request is locked before the slot is inspected. That is what
    # makes the check below meaningful under concurrency: two criteria
    # commands on the same request serialise here, so neither can read "the
    # slot is free" while the other is about to take it. Locking the criterion
    # row (the CHANGE branch does) protects that row, not the slot a second
    # command is racing for. Found by follow-up review.
    before = _row(session, request_id, for_update=True)

    params = {
        "request_id": request_id, "code": criterion_code,
        "importance": importance, "operator": operator,
        # Exact (P2's delivery §6): a Decimal stays a JSON number in the jsonb,
        # where `json.dumps(default=str)` made it a string. The jsonb value of
        # any other criterion is unchanged.
        "value": exact_json.dumps(value, default=str), "unit": unit,
        "blocking": blocking_if_unknown, "sort_order": sort_order,
    }
    def _write(run):
        """Run the write inside a SAVEPOINT and map the one constraint we
        expect to a typed 409.

        The pre-check under the parent lock is the primary guarantee; this is
        the second lock. It exists because a pre-check is a statement about a
        moment, and because a `UNIQUE` violation escaping here reaches the
        generic handler as a 500 — which is exactly what the follow-up review
        reproduced by injection.

        A SAVEPOINT is what makes catching it safe: without one the failed
        statement poisons the whole transaction, so the caller could not
        continue to a clean rollback of just this work. ONLY the criteria
        slot constraint is mapped; every other database error propagates
        unchanged, because turning all of them into 409 would hide real
        faults.
        """
        from sqlalchemy.exc import IntegrityError

        savepoint = session.begin_nested()
        try:
            result = run()
            savepoint.commit()
            return result
        except IntegrityError as exc:
            savepoint.rollback()
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", "")
            if constraint == "request_criteria_request_id_criterion_code_sort_order_key":
                raise DuplicateCriterionSlot(criterion_code, sort_order) from exc
            raise

    returning = """RETURNING request_criterion_id, criterion_code,
                             importance::text AS importance,
                             operator::text AS operator,
                             value::text AS value, unit, blocking_if_unknown,
                             sort_order, created_at"""

    # One slot check for BOTH branches. The earlier version checked only on
    # ADD, so MOVING a criterion onto an occupied slot reached the UNIQUE
    # constraint and surfaced as a 500 (follow-up review, R-S2-03).
    # `request_criterion_id` is excluded from the check on CHANGE: a criterion
    # does not collide with itself.
    occupied = session.execute(
        text(
            """SELECT 1 FROM turab.request_criteria
                WHERE request_id = :request_id
                  AND criterion_code = :code
                  AND sort_order = :sort_order
                  AND (CAST(:cid AS uuid) IS NULL
                       OR request_criterion_id <> CAST(:cid AS uuid))"""
        ),
        {"request_id": request_id, "code": criterion_code,
         "sort_order": sort_order, "cid": request_criterion_id},
    ).first()
    if occupied is not None:
        raise DuplicateCriterionSlot(criterion_code, sort_order)

    if request_criterion_id is not None:
        # CHANGE. The id is matched together with the request id, so a
        # criterion belonging to another request simply does not match —
        # ownership is part of the predicate, not a separate check that could
        # be skipped.
        previous = session.execute(
            text(
                """SELECT criterion_code, importance::text AS importance,
                          operator::text AS operator, value::text AS value, unit,
                          blocking_if_unknown, sort_order
                     FROM turab.request_criteria
                    WHERE request_criterion_id = :cid AND request_id = :request_id
                    FOR UPDATE"""
            ),
            {"cid": request_criterion_id, "request_id": request_id},
        ).mappings().first()
        if previous is None:
            raise CriterionNotOnThisRequest(request_criterion_id)

        row = _write(lambda: session.execute(
            text(
                f"""UPDATE turab.request_criteria
                       SET criterion_code = :code,
                           importance = CAST(:importance AS turab.criterion_importance),
                           operator = CAST(:operator AS turab.criterion_operator),
                           value = CAST(:value AS jsonb),
                           unit = :unit,
                           blocking_if_unknown = :blocking,
                           sort_order = :sort_order
                     WHERE request_criterion_id = :cid AND request_id = :request_id
                    {returning}"""
            ),
            {**params, "cid": request_criterion_id},
        ).mappings().one())
        change = {
            "importance": importance, "operator": operator, "value": value,
            "sort_order": sort_order,
        }
        was = {
            "importance": previous["importance"], "operator": previous["operator"],
            # The value replaced, as it was stored (Slice 8 step 7): read by
            # the driver, it would be recorded as the nearest double.
            "value": exact_json.loads(previous["value"]),
            "sort_order": previous["sort_order"],
        }
    else:
        # ADD. The slot was checked above, under the parent lock.
        row = _write(lambda: session.execute(
            text(
                f"""INSERT INTO turab.request_criteria
                           (request_id, criterion_code, importance, operator, value,
                            unit, blocking_if_unknown, sort_order)
                    VALUES (:request_id, :code,
                            CAST(:importance AS turab.criterion_importance),
                            CAST(:operator AS turab.criterion_operator),
                            CAST(:value AS jsonb), :unit, :blocking, :sort_order)
                   {returning}"""
            ),
            params,
        ).mappings().one())
        change = {
            "importance": importance, "operator": operator, "value": value,
            "sort_order": sort_order,
        }
        was = None

    _touch_request(session, request_id)
    record_provenance(
        session, request_id=request_id, party_id=before["party_id"],
        changes={f"criterion.{criterion_code}": change},
        previous=({f"criterion.{criterion_code}": was} if was is not None else None),
        recorded_by_account_id=recorded_by_account_id,
        channel=channel, source_reference=source_reference,
    )
    return {**row, "value": exact_json.loads(row["value"])}


def criteria_for(session: Session, request_id: uuid.UUID) -> list[Mapping[str, Any]]:
    """A request's criteria, each value as it is stored (Slice 8 step 8), not
    as the nearest double."""
    rows = session.execute(
        text(
            """SELECT request_criterion_id, criterion_code,
                      importance::text AS importance, operator::text AS operator,
                      value::text AS value, unit, blocking_if_unknown, sort_order
                 FROM turab.request_criteria
                WHERE request_id = :r ORDER BY sort_order, criterion_code"""
        ),
        {"r": request_id},
    ).mappings().all()
    return [{**row, "value": exact_json.loads(row["value"])} for row in rows]


def _touch_request(session: Session, request_id: uuid.UUID) -> None:
    """Force `trg_requests_version` to fire without changing a field's meaning."""
    session.execute(
        text("UPDATE turab.requests SET updated_at = updated_at WHERE request_id = :r"),
        {"r": request_id},
    )


# --- state transitions -----------------------------------------------------

def transition(
    session: Session,
    *,
    request_id: uuid.UUID,
    target_status: str,
    reason_code: str | None = None,
    note: str | None = None,
    recorded_by_account_id: uuid.UUID | None = None,
    channel: UpdateChannel = UpdateChannel.STAFF_RECORDED,
) -> Mapping[str, Any]:
    """Move a request through the documented state machine, and nowhere else.

    Reactivation from PAUSED or CLOSED is this command with
    `target_status=ACTIVE`; that IS the explicit act §5.2 requires. It does
    **not** refresh `last_confirmed_at`: a request paused for six months is
    not made current by restarting it, and the freshness rules apply to it
    from the moment it is active again exactly as they do to any other.
    """
    # Locked: this command DECIDES from `current`, and the decision must
    # still hold when the UPDATE lands (R-S2-02).
    before = _row(session, request_id, for_update=True)
    current = before["status"]

    if target_status == current:
        raise RequestError("VALIDATION_FAILED", f"the request is already {current}")
    if target_status not in TRANSITIONS.get(current, frozenset()):
        raise UndefinedTransition(current, target_status)
    if current in REACTIVATION_FROM and target_status == "ACTIVE":
        # Reactivation is subject to the freshness condition, per the closing
        # decision. Read from the ACTIVE policy, never a constant here.
        state = freshness.evaluate(
            session, last_confirmed_at=before["last_confirmed_at"]
        )
        if state.state is not freshness.FreshnessState.FRESH:
            raise ReactivationNeedsConfirmation(
                state.state.value, state.threshold_days, state.policy_version
            )
    closing = target_status == "CLOSED"
    if closing:
        known = session.execute(
            text("""SELECT code FROM turab.reason_codes
                     WHERE category = :cat AND active ORDER BY code"""),
            {"cat": CLOSURE_CATEGORY},
        ).scalars().all()
        if reason_code is None:
            raise ClosureReasonRequired()
        if reason_code not in known:
            raise UnknownReasonCode(reason_code, list(known))
        if reason_code == CLOSURE_REASON_NEEDING_NOTE and not (note or "").strip():
            raise ClosureNoteRequired()
    session.execute(
        text(
            """UPDATE turab.requests
                  SET status = CAST(:status AS turab.request_status),
                      closed_at = CASE WHEN :closing THEN clock_timestamp() ELSE NULL END,
                      close_reason_code = CASE WHEN :closing THEN :reason ELSE NULL END
                WHERE request_id = :r
                  AND status = CAST(:expected AS turab.request_status)"""
        ),
        {"status": target_status, "closing": closing,
         "reason": reason_code if closing else None, "r": request_id,
         "expected": current},
    )
    record_provenance(
        session, request_id=request_id, party_id=before["party_id"],
        changes={"status": {"from": current, "to": target_status,
                            "reason_code": reason_code}},
        previous=None, recorded_by_account_id=recorded_by_account_id,
        channel=channel, note=note,
        observation_kind="SYSTEM_IMPORT" if not note else "CALL_NOTE",
    )
    return _row(session, request_id)


# --- reconfirmation --------------------------------------------------------

def reconfirm(
    session: Session,
    *,
    request_id: uuid.UUID,
    confirmed_at: datetime | None = None,
    notes: str | None = None,
    recorded_by_account_id: uuid.UUID | None = None,
    channel: UpdateChannel = UpdateChannel.STAFF_RECORDED,
) -> Mapping[str, Any]:
    """Record that the information is still current.

    This moves `last_confirmed_at` and nothing else about what the buyer
    wants. It DOES return a NEEDS_CONFIRMATION request to ACTIVE, because
    §5.2 defines that edge and reconfirming is precisely how it is taken —
    the transition is a consequence of the confirmation, not a separate
    caller-chosen state change.
    """
    if confirmed_at is not None:
        now = session.execute(text("SELECT clock_timestamp()")).scalar_one()
        if confirmed_at > now:
            raise ConfirmationInTheFuture()

    # Locked: the decision below is taken from `before["status"]`, so the row
    # must not change between reading it and acting on it (R-S2-02).
    before = _row(session, request_id, for_update=True)
    session.execute(
        text(
            """UPDATE turab.requests
                  SET last_confirmed_at = COALESCE(:at, clock_timestamp())
                WHERE request_id = :r"""
        ),
        {"at": confirmed_at, "r": request_id},
    )
    if before["status"] == "NEEDS_CONFIRMATION":
        # ONLY from NEEDS_CONFIRMATION. A PAUSED or CLOSED request is not
        # returned to ACTIVE by confirming that its details are still true —
        # it was stopped for a reason unrelated to freshness, and undoing that
        # implicitly would reverse a decision nobody revisited.
        #
        # The predicate is repeated in the UPDATE, not only checked in Python:
        # the row is locked here, but restating it means this statement is
        # correct on its own terms and cannot reopen a CLOSED request if it is
        # ever reached with a weaker guarantee.
        session.execute(
            text("""UPDATE turab.requests SET status = 'ACTIVE'
                     WHERE request_id = :r AND status = 'NEEDS_CONFIRMATION'"""),
            {"r": request_id},
        )
    record_provenance(
        session, request_id=request_id, party_id=before["party_id"],
        changes={"last_confirmed_at": (confirmed_at.isoformat()
                                       if confirmed_at else "now")},
        previous=before, recorded_by_account_id=recorded_by_account_id,
        channel=channel, note=notes,
    )
    return _row(session, request_id)


def stale_active_requests(
    session: Session, *, now: datetime | None = None, limit: int = 500
) -> list[uuid.UUID]:
    """Which ACTIVE requests the current policy considers stale. Reads only."""
    days, _ = freshness.request_threshold_days(session)
    return list(session.execute(
        text(
            """SELECT request_id FROM turab.requests
                WHERE status = 'ACTIVE'
                  AND last_confirmed_at IS NOT NULL
                  AND last_confirmed_at
                      < COALESCE(:now, clock_timestamp()) - make_interval(days => :days)
                ORDER BY last_confirmed_at
                LIMIT :limit"""
        ),
        {"now": now, "days": days, "limit": limit},
    ).scalars().all())


#: Slice 10 plan §5.2: the queue's order.
_PRIORITIES = ("HIGH", "NORMAL")


def queue(session: Session, *, now: datetime | None = None) -> list[dict[str, Any]]:
    """`QueueItem`s: the requests requiring qualification or reconfirmation, by
    priority, then age, then id. Reads only: a stale request is listed, and
    `mark_stale_as_needing_confirmation` alone moves it.

    Stale is `stale_active_requests`' condition, on the same instant for every
    row. An ACTIVE, fresh request with a missing or vague field is not listed:
    no rule defines "missing". No paging: the contract declares no parameter.
    """
    days, _ = freshness.request_threshold_days(session)
    rows = session.execute(text("""
        SELECT * FROM (
            SELECT request_id, created_at,
                   CASE WHEN status = 'NEEDS_CONFIRMATION' THEN 'NEEDS_CONFIRMATION'
                        WHEN status = 'ACTIVE' AND last_confirmed_at IS NULL
                             THEN 'NEVER_CONFIRMED'
                        WHEN status = 'ACTIVE' AND last_confirmed_at
                             < COALESCE(:now, statement_timestamp()) - make_interval(days => :days)
                             THEN 'REQUEST_STALE'
                        WHEN status IN ('RAW', 'CONTACTED', 'QUALIFIED') THEN 'QUALIFICATION'
                   END AS reason
              FROM turab.requests) q
         WHERE reason IS NOT NULL
         ORDER BY (reason = 'QUALIFICATION'), created_at, request_id"""),
        {"now": now, "days": days}).mappings()
    return [{"id": str(row["request_id"]), "kind": "REQUEST",
             "priority": _PRIORITIES[row["reason"] == "QUALIFICATION"],
             "created_at": row["created_at"].isoformat(), "reason": row["reason"]}
            for row in rows]


def mark_stale_as_needing_confirmation(
    session: Session, *, now: datetime | None = None, limit: int = 500
) -> list[uuid.UUID]:
    """ACTIVE requests past the configured window become NEEDS_CONFIRMATION.

    Slice 2's mandatory test: "stale request becomes NEEDS_CONFIRMATION
    according to policy/workflow". Only ACTIVE requests are moved, because
    §5.2 defines the edge only from ACTIVE.

    **This does not run by itself.** There is no scheduler in this version:
    the contract declares no scheduled-job operation and the handoff names no
    schedule, so none was invented. The documented way to run it is
    `db/dev/run_freshness_pass.py`, and a request becomes NEEDS_CONFIRMATION
    when someone runs that — not before. What runs it, and how often, is
    still open.
    """
    days, _ = freshness.request_threshold_days(session)
    # The subquery SELECTS candidates; the outer UPDATE RE-ASSERTS the
    # conditions on the row it is about to change (R-S2-02).
    #
    # Selecting ids and then updating by id alone is not enough. Between the
    # select and the write, another transaction can reconfirm the request or
    # close it — the row this pass then marks stale would be one that is no
    # longer stale, or no longer active. `FOR UPDATE SKIP LOCKED` takes the
    # candidates that are free, and repeating the predicates makes the write
    # correct on the row as it stands rather than as it was sampled.
    moved = session.execute(
        text(
            """UPDATE turab.requests r
                  SET status = 'NEEDS_CONFIRMATION'
                 FROM (
                      SELECT request_id FROM turab.requests
                       WHERE status = 'ACTIVE'
                         AND last_confirmed_at IS NOT NULL
                         AND last_confirmed_at < COALESCE(:now, clock_timestamp())
                             - make_interval(days => :days)
                       ORDER BY last_confirmed_at
                       LIMIT :limit
                       FOR UPDATE SKIP LOCKED) AS candidate
                WHERE r.request_id = candidate.request_id
                  AND r.status = 'ACTIVE'
                  AND r.last_confirmed_at IS NOT NULL
                  AND r.last_confirmed_at < COALESCE(:now, clock_timestamp())
                      - make_interval(days => :days)
            RETURNING r.request_id"""
        ),
        {"now": now, "days": days, "limit": limit},
    ).scalars().all()
    return list(moved)
