# CORRECTION-009, amended — the PROPERTY conversion's payload

| | |
|---|---|
| **Status of this text** | The amendment is `docs/gate/C02_A03_PLAN.md` §4, approved by the user on 2026-12-29 with QA-2 (a). This text is ours, **not independently reviewed** |
| **Classification** | the same narrowing of the same frozen operation's request body, with a second branch. The mechanism allows one narrowing per operation, so the entry is amended and not joined by another |
| **Operation** | `postExternalLeadsLeadIdConvert` (`POST /external-leads/{lead_id}/convert`) |
| **What it replaces** | §2.3 of `CORRECTION-009-lead-conversion-payload.md` ("`target = PROPERTY` is not narrowed here. It stays refused by decision") and G3-10 Q-2 (b), which refused it "until an explicit path for the relation and the consent binding is defined". Everything else that document says of a REQUEST holds |

## 1. The branch

When `target = PROPERTY`, `payload` must match the frozen `PropertyCreate` without
`management_mode` and `claim_status`, closed (`additionalProperties: false`), plus one field:

- **`relation_code`, required:** one of the seven codes `party_property_relations` knows. The
  operator states what the consenting party is to the property; the conversion infers nothing.

`property_type` and `supply_mode` stay required, as in `PropertyCreate`. The conversion sets the
two removed fields itself: `ASSISTED`, `UNCLAIMED`.

**Why it is a narrowing:** the frozen `payload` is an open object, so every body this branch
accepts, the frozen schema accepts. A test compares each field with the frozen one
(`test_the_payload_is_the_frozen_property_without_what_the_server_sets`).

**A code that is no longer a blanket refusal:** `409 EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE` now
means one thing, that `target` is not the lead's kind.

## 2. Two things the schema does not say

- **An area.** `exclusiveMinimum: 0` admits `0.004` and `10**30`. The column is `numeric(12,2)`
  with a check above 0, and PostgreSQL rounds to two places before it checks
  (PostgreSQL 16 documentation, §8.1.2). So what it cannot store as a positive value is refused
  `422` as not storable (decision F-3), before any key. The number is read exactly, as every
  number of this body.
- **`exclusiveMinimum` itself** was not read by the narrowing mechanism. Its validator now reads
  it as JSON Schema 2020-12 states it (Validation §6.2.5): a number, compared strictly.

## 3. The entry, literally

As it stands in `request_body_narrowings` in `docs/contract/CONTRACT_CORRECTIONS.yaml`:

```yaml
  - id: CORRECTION-009
    decision: 'G3-10 Q-3 (b); Slice 8 plan G8-5 (REQUEST conversion only), Q-A5 and Q-B3 (a). Approved
      as in the row 0b package under the delegation of 2026-12-18 (Slice 8 plan revision 12), applied
      in step 3; not independently reviewed. Amended on 2026-12-29 with the PROPERTY branch, which
      replaces G3-10 Q-2 (b): docs/gate/C02_A03_PLAN.md §4 and QA-2 (a), approved by the user on that
      day; its text is ours, not independently reviewed.'
    approved: "2026-12-18"
    operation_id: postExternalLeadsLeadIdConvert
    require:
    - target
    - payload
    add_all_of:
    - if:
        properties:
          target:
            const: REQUEST
        required:
        - target
      then:
        properties:
          payload:
            type: object
            additionalProperties: false
            required:
            - intent
            - transaction_intent
            properties:
              intent:
                type: string
                enum:
                - EXPLORING
                - ACTIVE_SEARCH
                - READY_TO_ACT
              payment:
                type: string
                enum:
                - CASH
                - BANK_FINANCING
                - MIXED
                - UNDECIDED
              desired_property_type:
                anyOf:
                - type: string
                  enum:
                  - HOUSE_VILLA
                  - APARTMENT
                  - LAND
                  - SHOP_COMMERCIAL
                  - AGRICULTURAL_PROPERTY
                  - BUILDING
                  - OTHER
                - type: 'null'
              property_type_importance:
                type: string
                enum:
                - REQUIRED
                - PREFERRED
                - FLEXIBLE
              primary_location_id:
                anyOf:
                - type: string
                  format: uuid
                - type: 'null'
              location_importance:
                type: string
                enum:
                - REQUIRED
                - PREFERRED
                - FLEXIBLE
              local_location_detail:
                type: string
              budget_target_dzd:
                type: integer
                minimum: 0
              budget_max_dzd:
                type: integer
                minimum: 0
              budget_importance:
                type: string
                enum:
                - REQUIRED
                - PREFERRED
                - FLEXIBLE
              budget_flexibility:
                type: string
                enum:
                - STRICT
                - LOW
                - MODERATE
                - HIGH
                - UNSPECIFIED
              criteria:
                type: array
                items:
                  $ref: '#/components/schemas/RequestCriterion'
              transaction_intent:
                type: string
                enum:
                - BUY
                - RENT
    - if:
        properties:
          target:
            const: PROPERTY
        required:
        - target
      then:
        properties:
          payload:
            type: object
            additionalProperties: false
            required:
            - property_type
            - supply_mode
            - relation_code
            properties:
              property_type:
                type: string
                enum:
                - HOUSE_VILLA
                - APARTMENT
                - LAND
                - SHOP_COMMERCIAL
                - AGRICULTURAL_PROPERTY
                - BUILDING
                - OTHER
              canonical_location_id:
                anyOf:
                - type: string
                  format: uuid
                - type: 'null'
              local_location_detail:
                type: string
              land_area_m2:
                type: number
                exclusiveMinimum: 0
              built_area_m2:
                type: number
                exclusiveMinimum: 0
              current_availability:
                type: string
                enum:
                - AVAILABLE
                - POTENTIALLY_AVAILABLE
                - UNDER_DISCUSSION
                - TEMPORARILY_UNAVAILABLE
                - UNAVAILABLE
                - NEEDS_CONFIRMATION
                - UNKNOWN
              supply_mode:
                type: string
                enum:
                - PUBLIC
                - PRIVATE
                - POTENTIAL
              relation_code:
                type: string
                enum:
                - OWNER_DECLARED
                - BROKER
                - AGENCY
                - DEVELOPER
                - OCCUPANT
                - CONTACT_PERSON
                - OTHER
    frozen_defaults: {}
    rationale: 'The payload is an open object, and G3-10 Q-3 (b) requires its schema to be declared before
      a conversion exists. Each target has its branch. The relation is stated in the PROPERTY payload,
      never inferred (G3-10 Q-2).'
    runtime_rule: The body is parsed from its bytes, its numbers exact (Slice 8 plan Q-C1 (a)). A body
      without target or payload, or a payload outside its target's schema, is refused 422 VALIDATION_FAILED;
      a budget the bigint column cannot hold, or an area the numeric(12,2) column cannot store as a
      positive value, is refused 422 VALIDATION_FAILED as not storable (decision F-3), though the schema
      admits it. A target that is not the lead's kind is refused 409. A refusal writes nothing and
      consumes no idempotency key.
    reference: docs/contract/CORRECTION-009-A-property-payload.md
```
