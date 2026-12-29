# Contract Delta · D05 — an owner's willingness to sell a POTENTIAL property

**Status: approved by the user with the plan on 2026-12-29** (`docs/gate/D05_PLAN.md`, §3, QD-1 (a)
and QD-2 (a)). Its text is ours, not independently reviewed.
**Kind:** a contract **ADDITION** of two operations. `openapi_v0.2.3.yaml` is not modified: its
match and its opportunity already allow a null offer id.
**Addendum:** `docs/contract/addenda/ADD-D05_willingness.yaml`, bound to this text by its sha256.
**Sources:** red-team D05 ("structured willingness/commercial context"); Implementation Slices v0.2,
Slice 4, test 6; ADR-01; Developer Reference Spec v0.1 §15.2, §28.

## 1. `POST /properties/{property_id}/willingness-statements`

`postPropertiesPropertyIdWillingnessStatements`; ADMIN, OPERATOR; tag `Properties`;
`Idempotency-Key` required.

**Body, closed. No field may be `null`.**

| Field | Meaning |
|---|---|
| `party_id` | who said it; required |
| `transaction_type` | `SALE`, and nothing else; required |
| `stance` | `WILLING` or `NOT_WILLING`; required. A withdrawal is a new `NOT_WILLING` |
| `expected_price_dzd` | the price the party expects: private; refused with `NOT_WILLING` |
| `price_negotiable` | `YES`, `NO`; `UNKNOWN` if omitted |
| `permission_scope` | how much may be shared; `SUMMARY_ONLY` if omitted |
| `stated_at` | when it was said, with an offset; the server's clock if omitted; never the future |

**Answer:** `201`, the statement: its id, the fields above, `recorded_at`, and `in_force`.

## 2. `GET /properties/{property_id}/willingness-statements`

`getPropertiesPropertyIdWillingnessStatements`; ADMIN, OPERATOR, REVIEWER; `page`, `page_size`.
Every statement of the property, the latest said first; none is hidden.

## 3. Rules

1. **In force** is each party's latest statement, by `stated_at` and then by `recorded_at`, while
   that party has a relation to the property in force. A statement entered late with an earlier
   date does not replace a later one.
2. **Refused, in this order,** each writing nothing and consuming no key: no such property (`404
   NOT_FOUND`); an alias (`409 IDENTITY_ALIAS_NOT_CANONICAL`); not POTENTIAL (`409
   PROPERTY_NOT_POTENTIAL`); it has an offer, in any state (`409 PROPERTY_HAS_OFFER`); the party has
   no relation to it in force, or does not exist (`409 PARTY_NOT_RELATED`).
3. **Nothing is changed or deleted.** Confirming again is stating again.
4. **A statement grants no authority** and is no consent: no match is approved without a
   `PRIVATE_MATCHING_ONLY` or `PUBLIC_LISTING_ALLOWED` consent bound to the property.
5. **`expected_price_dzd` is never in a customer's or a public answer,** a log, or a provenance row,
   which says only whether a price was stated. The audit log keeps the row whole.
6. **What is written:** the statement, its provenance (`STAFF_RECORDED`) and its audit row. Never a
   match, an opportunity, a task, an offer or a change of the property.

`400`, `401`, `403 ROLE_NOT_PERMITTED`, `409 IDEMPOTENCY_KEY_CONFLICT` and `422` as everywhere.
