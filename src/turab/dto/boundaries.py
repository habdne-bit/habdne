"""Public / Customer / Internal DTO boundaries.

Ref: ADR-06; API_CONTRACTS v0.2 §3, §8; RFC-001 R9.1-R9.5, R8.2, R8.2a;
red-team K03 and D02.

R9.1 is the load-bearing rule: these are SEPARATE TYPES, not one entity with
fields deleted. A delete-keys approach fails open the moment a column is added
to the table — the new column is serialized until someone remembers to remove
it. Building the target type explicitly fails closed instead: a new column is
simply not in the model, and nothing happens.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict

#: R9.2 / R8.2a. Never rendered to a public or customer audience at ANY sharing
#: scope. Scope raises the ceiling; it never opens this floor.
NEVER_SERIALIZED: frozenset[str] = frozenset(
    {
        # internal pricing expectations
        "seller_expectation_dzd", "expected_price_dzd",
        # consent internals
        "consent_id", "consent_binding_id", "current_permission_binding_id",
        "permission_snapshot",
        # management metadata
        "management_mode", "claim_status", "created_by_account_id",
        "recorded_by_account_id", "resolved_by_account_id", "reviewer_account_id",
        # staff notes and free internal text
        "notes", "staff_notes", "review_reason_text", "source_note",
        # provenance internals
        "observation_id", "claim_id", "resolved_claim_id", "source_id",
        "raw_text", "payload", "external_url", "external_ref", "metadata",
        "evidence_observation_id",
        # matching internals
        "approved_match_id", "request_snapshot", "property_snapshot",
        "commercial_context_snapshot", "freshness_snapshot", "input_hash",
        "soft_score", "matching_policy_id",
        # AI internals
        "ai_trace_ref", "extraction_model_version", "extraction_confidence",
        "generated_by",
    }
)


class Audience(StrEnum):
    PUBLIC = "PUBLIC"
    CUSTOMER = "CUSTOMER"
    INTERNAL = "INTERNAL"


class SharingScope(StrEnum):
    SUMMARY_ONLY = "SUMMARY_ONLY"
    PROPERTY_DETAILS_ALLOWED = "PROPERTY_DETAILS_ALLOWED"
    CONTACT_AFTER_CONFIRMATION = "CONTACT_AFTER_CONFIRMATION"


class PriceVisibility(StrEnum):
    PUBLIC = "PUBLIC"
    ON_REQUEST = "ON_REQUEST"
    PRIVATE = "PRIVATE"


class FieldLeak(AssertionError):
    """A forbidden field reached an outward-facing payload."""


@dataclass(frozen=True, slots=True)
class FloorException:
    """A NUMBERED, bounded exception to the R9.2 floor.

    ADR-06 forbids management metadata in customer DTOs "unless explicitly
    approved by the relevant sharing contract". An exception names the
    fields, the operations whose declared response carries them, and the
    decision that approved it. It applies ONLY to the top-level keys of those
    operations' responses — never to a nested object, never to another
    operation, never to a `/me` read or the public list. The fields stay in
    `NEVER_SERIALIZED`: the floor is not lowered, a hole is cut in it with an
    edge a test can find.
    """

    number: str
    fields: frozenset[str]
    operations: frozenset[str]
    basis: str


#: The register. Adding to it is a decision, not an implementation choice.
FLOOR_EXCEPTIONS: tuple[FloorException, ...] = (
    FloorException(
        number="R9.2-EX-01",
        fields=frozenset({"management_mode", "claim_status"}),
        # Every operation whose `x-roles` admits CUSTOMER and whose 2xx
        # response is `Property` or `Request` — both `allOf` a create body that
        # REQUIRES the two fields. Derived from the contract and asserted equal
        # to this set by a test, so neither can drift from the other.
        operations=frozenset({
            "postProperties", "patchPropertiesPropertyId",
            "postPropertiesPropertyIdReconfirm",
            "postRequests", "patchRequestsRequestId",
            "postRequestsRequestIdState", "postRequestsRequestIdReconfirm",
        }),
        basis=(
            "Decision F-1: the declared response schema of these commands is "
            "the explicit sharing approval ADR-06 permits. The basis is the "
            "schema, NOT that the customer supplied the values at creation: "
            "the response may carry state changed since."
        ),
    ),
)


def exempted_fields(operation_id: str | None) -> frozenset[str]:
    """The floor fields an operation's TOP-LEVEL response may carry."""
    if operation_id is None:
        return frozenset()
    allowed: set[str] = set()
    for exception in FLOOR_EXCEPTIONS:
        if operation_id in exception.operations:
            allowed |= exception.fields
    return frozenset(allowed)


def assert_no_forbidden_fields(
    payload: Any, audience: Audience, *, operation_id: str | None = None
) -> None:
    """Belt-and-braces check on a rendered payload.

    The types already make a leak hard; this makes it loud. Internal payloads
    are exempt by definition — they are the audience the fields exist for.

    `operation_id` admits the numbered `FLOOR_EXCEPTIONS` for that operation,
    at the top level of the payload only.
    """
    if audience is Audience.INTERNAL:
        return
    exempt = exempted_fields(operation_id)
    found: list[str] = []

    def walk(node: Any, path: str = "") -> None:
        if isinstance(node, Mapping):
            for key, value in node.items():
                if key in NEVER_SERIALIZED and not (path == "" and key in exempt):
                    found.append(f"{path}{key}")
                walk(value, f"{path}{key}.")
        elif isinstance(node, (list, tuple)):
            for item in node:
                walk(item, path)

    walk(payload)
    if found:
        raise FieldLeak(
            f"{audience.value} payload contains {sorted(found)}: these are "
            "internal fields (ADR-06, API_CONTRACTS §3)"
        )


class _Strict(BaseModel):
    """Extra fields are an error, not silently dropped.

    Dropping them would let a caller build a view from a row containing
    internal columns and never know the boundary had been tested.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)


# --- Public ----------------------------------------------------------------

class PublicOfferSummary(_Strict):
    offer_id: uuid.UUID
    transaction_type: str
    asking_price_dzd: int | None = None
    price_visibility: str
    price_negotiable: str

    @classmethod
    def render(cls, row: Mapping[str, Any]) -> "PublicOfferSummary":
        """R9.4. `price_visibility` redacts the price regardless of scope."""
        visibility = str(row["price_visibility"])
        price = row.get("asking_price_dzd")
        if visibility != PriceVisibility.PUBLIC:
            price = None
        return cls(
            offer_id=row["offer_id"],
            transaction_type=str(row["transaction_type"]),
            asking_price_dzd=int(price) if price is not None else None,
            price_visibility=visibility,
            price_negotiable=str(row["price_negotiable"]),
        )


#: `PublicPropertySummary.availability` in the effective contract.
#: `TEMPORARILY_UNAVAILABLE` and `UNAVAILABLE` are not in it, so they are never
#: rendered here (the public list does not list such a property at all).
PUBLIC_AVAILABILITY: frozenset[str] = frozenset({
    "AVAILABLE", "POTENTIALLY_AVAILABLE", "UNDER_DISCUSSION",
    "NEEDS_CONFIRMATION", "UNKNOWN",
})


class PublicPropertySummary(_Strict):
    """Slice 3 step 6 corrected three renderings (step-6 note, §2).

    - `availability` passed through any value, including
      `TEMPORARILY_UNAVAILABLE` and `UNAVAILABLE`, which the contract's enum
      does not declare. A value outside that enum is now omitted, never
      rendered. The column is `NOT NULL`, so there is no null case.
    - The areas were `Decimal`, which serializes to a JSON STRING. The
      contract declares `number`. They are now `float`, so they serialize as
      JSON numbers. What the tests establish is that the JSON number written
      equals the value shown (`220.0`, `9999999999.99`). They claim nothing
      about binary representation.
    - `local_location_detail` was copied unconditionally. Developer Spec §23,
      invariant 11: "Public visibility does not mean every detail may be
      shared; sharing_scope governs the detail." Approved decision G3-12:
      this free text is withheld, and the numeric areas are kept, in the
      public list. The field stays declared, because the contract declares it.
      The opportunity display policy is a separate, open matter.
    """

    property_id: uuid.UUID
    property_type: str
    canonical_location_id: uuid.UUID | None = None
    local_location_detail: str | None = None
    land_area_m2: float | None = None
    built_area_m2: float | None = None
    supply_mode: str
    availability: str | None = None
    offers: tuple[PublicOfferSummary, ...] = ()

    @classmethod
    def render(
        cls, row: Mapping[str, Any], offers: list[Mapping[str, Any]] | None = None
    ) -> "PublicPropertySummary":
        availability = row.get("current_availability")
        if availability is not None and str(availability) not in PUBLIC_AVAILABILITY:
            availability = None
        return cls(
            property_id=row["property_id"],
            property_type=str(row["property_type"]),
            canonical_location_id=row.get("canonical_location_id"),
            # Approved decision G3-12: withheld from the public projection.
            local_location_detail=None,
            # `float` fields: Pydantic converts the column's Decimal.
            land_area_m2=row.get("land_area_m2"),
            built_area_m2=row.get("built_area_m2"),
            supply_mode=str(row["supply_mode"]),
            availability=None if availability is None else str(availability),
            offers=tuple(PublicOfferSummary.render(o) for o in (offers or [])),
        )

    def to_json(self) -> dict[str, Any]:
        """The JSON body, with the two fields that must be ABSENT rather than
        null removed: `availability` is not nullable in the contract, and a
        withheld `local_location_detail` is not a recorded "no detail"."""
        body = self.model_dump(mode="json")
        for key in ("availability", "local_location_detail"):
            if body[key] is None:
                del body[key]
        return body


# --- Customer --------------------------------------------------------------

class CustomerPartyView(_Strict):
    """v0.2.2 (D2) adds `version`, so a CUSTOMER can obtain the value that
    PATCH /parties/{party_id} requires in If-Match-Version. Without it the
    contract demanded a version the customer had no way to read."""

    party_id: uuid.UUID
    display_name: str | None = None
    contact_points: tuple[str, ...] = ()
    version: int

    @classmethod
    def render(cls, row: Mapping[str, Any],
               contact_points: list[str] | None = None) -> "CustomerPartyView":
        return cls(
            party_id=row["party_id"],
            display_name=row.get("display_name"),
            contact_points=tuple(contact_points or ()),
            version=int(row["version"]),
        )


class CustomerPropertyView(_Strict):
    property_id: uuid.UUID
    property_type: str
    canonical_location_id: uuid.UUID | None = None
    local_location_detail: str | None = None
    land_area_m2: Decimal | None = None
    built_area_m2: Decimal | None = None
    current_availability: str
    availability_last_confirmed_at: datetime | None = None
    supply_mode: str
    version: int

    @classmethod
    def render(cls, row: Mapping[str, Any]) -> "CustomerPropertyView":
        return cls(
            property_id=row["property_id"],
            property_type=str(row["property_type"]),
            canonical_location_id=row.get("canonical_location_id"),
            local_location_detail=row.get("local_location_detail"),
            land_area_m2=row.get("land_area_m2"),
            built_area_m2=row.get("built_area_m2"),
            current_availability=str(row.get("current_availability", "UNKNOWN")),
            availability_last_confirmed_at=row.get("availability_last_confirmed_at"),
            supply_mode=str(row["supply_mode"]),
            version=int(row["version"]),
        )


class CustomerRequestView(_Strict):
    request_id: uuid.UUID
    status: str
    transaction_intent: str
    intent: str | None = None
    payment: str | None = None
    desired_property_type: str | None = None
    primary_location_id: uuid.UUID | None = None
    budget_target_dzd: int | None = None
    budget_max_dzd: int | None = None
    budget_flexibility: str | None = None
    last_confirmed_at: datetime | None = None
    criteria: tuple[dict[str, Any], ...] = ()

    @classmethod
    def render(cls, row: Mapping[str, Any],
               criteria: list[dict[str, Any]] | None = None) -> "CustomerRequestView":
        return cls(
            request_id=row["request_id"],
            status=str(row["status"]),
            transaction_intent=str(row["transaction_intent"]),
            intent=str(row["intent"]) if row.get("intent") else None,
            payment=str(row["payment"]) if row.get("payment") else None,
            desired_property_type=(
                str(row["desired_property_type"])
                if row.get("desired_property_type") else None
            ),
            primary_location_id=row.get("primary_location_id"),
            budget_target_dzd=row.get("budget_target_dzd"),
            budget_max_dzd=row.get("budget_max_dzd"),
            budget_flexibility=(
                str(row["budget_flexibility"]) if row.get("budget_flexibility") else None
            ),
            last_confirmed_at=row.get("last_confirmed_at"),
            criteria=tuple(criteria or ()),
        )


class CustomerPropertySummary(_Strict):
    """Slice 5, G5-6 (a), decided in the review of 60b0152: the property of an
    opportunity at SUMMARY_ONLY. Four fields of the frozen
    `CustomerPropertyView`, and no area: R8.2's "area bands" have no field
    in the frozen type (F5-3)."""

    property_id: uuid.UUID
    property_type: str
    supply_mode: str
    canonical_location_id: uuid.UUID | None = None

    @classmethod
    def render(cls, row: Mapping[str, Any]) -> "CustomerPropertySummary":
        return cls(property_id=row["property_id"], property_type=str(row["property_type"]),
                   supply_mode=str(row["supply_mode"]),
                   canonical_location_id=row.get("canonical_location_id"))


class CustomerOpportunityPropertyView(_Strict):
    """The property of an opportunity at PROPERTY_DETAILS_ALLOWED and
    CONTACT_AFTER_CONFIRMATION: the frozen `CustomerPropertyView` WITHOUT
    `local_location_detail` (review of d0e0bc9).

    That field is free text with no constraint on its content, so it can carry
    a phone number or an address of a person. RFC-001 Appendix B releases no
    contact through this response at any scope, and a missing `contact` key
    does not prove that. The field is optional in the frozen type, so leaving
    it out narrows the response and widens nothing. It stays in the staff
    property read, and in `CustomerPropertyView`, the owner's view of their
    own property."""

    property_id: uuid.UUID
    property_type: str
    canonical_location_id: uuid.UUID | None = None
    land_area_m2: Decimal | None = None
    built_area_m2: Decimal | None = None
    current_availability: str
    availability_last_confirmed_at: datetime | None = None
    supply_mode: str
    version: int

    @classmethod
    def render(cls, row: Mapping[str, Any]) -> "CustomerOpportunityPropertyView":
        return cls(
            property_id=row["property_id"],
            property_type=str(row["property_type"]),
            canonical_location_id=row.get("canonical_location_id"),
            land_area_m2=row.get("land_area_m2"),
            built_area_m2=row.get("built_area_m2"),
            current_availability=str(row.get("current_availability", "UNKNOWN")),
            availability_last_confirmed_at=row.get("availability_last_confirmed_at"),
            supply_mode=str(row["supply_mode"]),
            version=int(row["version"]),
        )


class CustomerOpportunityView(_Strict):
    """The frozen `CustomerOpportunityView` (`additionalProperties: false`),
    key for key (Slice 5, G5-6 (a)). It has no `contact` field: F5-1, and
    RFC-001 Appendix B. Its `property` is the frozen `CustomerPropertyView`
    narrowed: `CustomerPropertySummary` at SUMMARY_ONLY (F5-2), and
    `CustomerOpportunityPropertyView`, without the free-text location
    detail, above it (review of d0e0bc9)."""

    opportunity_id: uuid.UUID
    status: str
    validity_status: str
    sharing_scope: str
    why_real: Any
    known_differences: Any = None
    property: CustomerOpportunityPropertyView | CustomerPropertySummary | None = None
    created_at: datetime | None = None
    shared_at: datetime | None = None


def render_opportunity_for_scope(
    row: Mapping[str, Any],
    *,
    property_row: Mapping[str, Any] | None = None,
) -> CustomerOpportunityView:
    """R8.2 / R8.2a, as amended by RFC-001 Appendix B (Slice 5, G5-6 (a)).
    The scope ladder, applied server-side, within the frozen type:
    - SUMMARY_ONLY: the property's four summary fields, no area;
    - PROPERTY_DETAILS_ALLOWED and CONTACT_AFTER_CONFIRMATION: the
      `CustomerPropertyView` without `local_location_detail`, free text that
      can carry a contact (review of d0e0bc9).

    No rung adds a contact or an offer term: the frozen type has no field
    for either (Slice 0's renderer emitted a `contact` key and the public
    summary's `availability` and `offers`: F5-1, F5-2). None reaches the
    NEVER_SERIALIZED floor. `why_real` and `known_differences` are rendered
    as given: the caller applies [R4-2]'s withholding first
    (`services.opportunity_views`)."""
    scope = SharingScope(str(row["sharing_scope"]))

    property_view: CustomerOpportunityPropertyView | CustomerPropertySummary | None = None
    if property_row is not None:
        if scope is SharingScope.SUMMARY_ONLY:
            property_view = CustomerPropertySummary.render(property_row)
        else:
            property_view = CustomerOpportunityPropertyView.render(property_row)

    return CustomerOpportunityView(
        opportunity_id=row["opportunity_id"],
        status=str(row["status"]),
        validity_status=str(row["validity_status"]),
        sharing_scope=scope.value,
        why_real=row.get("why_real"),
        known_differences=row.get("known_differences"),
        property=property_view,
        created_at=row.get("created_at"),
        shared_at=row.get("shared_at"),
    )
