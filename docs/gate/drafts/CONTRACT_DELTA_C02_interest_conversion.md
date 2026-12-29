# Contract Delta · C02 — an interest converted by an explicit action

**Status: approved by the user with the plan on 2026-12-29** (`docs/gate/C02_A03_PLAN.md`, §3 and
QC-1). Its text is ours, not independently reviewed.
**Kind:** a contract **ADDITION** of one operation. `openapi_v0.2.3.yaml` is not modified, and
`postInterests` does not change: expressing an interest still makes no request.
**Addendum:** `docs/contract/addenda/ADD-C02_interest_conversion.yaml`, bound to this text by its
sha256.
**Sources:** red-team C02 ("Conversion requires explicit user action and results in a new or linked
Request command"); the frozen `postInterests` ("may later offer an explicit convert-to-request
action"); Developer Reference Spec v0.1 §10.1.

## 1. `POST /interests/{interest_id}/convert-to-request`

`postInterestsInterestIdConvertToRequest`; CUSTOMER, ADMIN, OPERATOR; tag `Public`, as
`postInterests`; `Idempotency-Key` required.

**Body, closed.** Exactly one of `request` and `request_id`:

| Field | Meaning |
|---|---|
| `request` | a new request: the frozen `RequestCreate` without `party_id`, `management_mode` and `claim_status`, closed; `intent` and `transaction_intent` required |
| `request_id` | an existing request of the same party, to link |
| `consent_id` | staff only, and required from them: the party's `ASSISTED_ENTRY` grant |

No field may be `null` but the two that `RequestCreate` lets be.

**Answer:** `200 {interest_id, status, request_id, outcome}`. `status` is `CONVERTED_TO_REQUEST`;
`outcome` is `CREATED` or `LINKED`.

## 2. Rules

1. **Nothing is inferred.** No value is taken from the property. What a request says, the caller
   sent.
2. **Whose interest.** A CUSTOMER converts their own only. Another party's, or none, is one answer:
   `404 NOT_FOUND`, no detail, the denial recorded. Staff get `404` for an interest that does not
   exist.
3. **Which interest.** ACTIVE, else `409 INTEREST_NOT_ACTIVE`. The property may have been delisted
   since; the answer does not say.
4. **A new request** is `RAW`. A CUSTOMER's is `SELF_MANAGED` / `CLAIMED`, as in `POST /requests`;
   one made by staff is `ASSISTED` / `UNCLAIMED`, and the grant is bound to it.
5. **A linked request** must be the interest's party's: another's, or none, is `422
   LINKED_RECORD_NOT_FOUND`, the id not echoed. A CLOSED one is `409 REQUEST_CLOSED`. It is not
   changed, its version included. For staff the grant is bound to it, unless a binding in force
   already is.
6. **Staff's grant** is read under a lock in the command's transaction: `GRANTED`, unrevoked,
   `ASSISTED_ENTRY`, the interest's party's; else `409 CONSENT_NOT_CURRENT`.
7. **Every refusal writes nothing** and consumes no key.
8. **What is written:** the request, its criteria and its provenance (`CREATED` only); the binding;
   the interest's `status` and `converted_request_id`; the audit rows. Never a match, an
   opportunity, a task or an account.

`400`, `401`, `403 ROLE_NOT_PERMITTED` and `409 IDEMPOTENCY_KEY_CONFLICT` as everywhere.
