# Contract Delta · Q10-5 — what a customer said of the market

**Status: approved by the user on 2026-12-31** (`docs/gate/PILOT_RULE.md` §5: QP-1 (a), QP-2 (a),
QP-3 (a)). Its text is ours, not independently reviewed.
**Kind:** a contract **ADDITION** of one operation, and one part added to the answer of our own
`getBackofficePilotReport`. `openapi_v0.2.3.yaml` is not modified.
**Addendum:** `docs/contract/addenda/ADD-Q10-5_market_statement.yaml`, bound to this text by its
sha256.

## 1. `POST /requests/{request_id}/market-statement`

`postRequestsRequestIdMarketStatement`; ADMIN, OPERATOR; tag `Requests`; `Idempotency-Key` required.

**Body, closed. No field may be `null`: what was not said is omitted.**

| Field | Meaning |
|---|---|
| `searching_since` | how long the customer has been searching; required. `LESS_THAN_1_MONTH`; `1_TO_3_MONTHS`, 1 or more and less than 3; `3_TO_12_MONTHS`, 3 or more and less than 12; `MORE_THAN_12_MONTHS`, 12 or more; `NOT_SAID` |
| `suitable_found_30_days` | how many properties the customer calls suitable they found in the last 30 days; a whole number from 0 |
| `stated_at` | when it was said, with an offset; the server's clock if omitted; never the future |

**Answer:** `201`: `market_statement_id`, `request_id`, the fields above, `recorded_at`.
`suitable_found_30_days` is `null` when it was not said.

## 2. Rules

1. **What was not said is never a 0.**
2. **Refused, in this order,** each writing nothing and consuming no key: no such request (`404
   NOT_FOUND`); a request that is not `BUY` (`409 REQUEST_NOT_A_PURCHASE`), because rent is outside
   the pilot and its answer would never be read. The request's state is not looked at.
3. **Nothing is changed or deleted.** A correction is one more statement.
4. **It decides nothing.** What is written is the statement and its audit row: never the request, its
   version, its freshness, a claim, a match or a task. A request becomes `ACTIVE` without one.
5. **No free text,** and no name.

## 3. The pilot report's `market`

The `definitions_version`, `pilot-0.3.0`, replaces `pilot-0.2.0`. One part is added, the last of the
answer; **every other number is counted as before.**

`market`: `{asked, searching_since{}, found_suitable: rate}`; a *window* part, over the requests that
`time_to_first_opportunity` calls *started*. Of each, the statement said last counts, by `stated_at`
and then by `recorded_at`.

| Field | Definition |
|---|---|
| `asked` | those with a statement, `NOT_SAID` and no number included |
| `searching_since` | a count per value, a 0 included |
| `found_suitable` | those who found at least one, over those who gave a number |

It is indicative. Whoever found what they wanted elsewhere seldom comes, so it makes the market look
worse than it is.

`400`, `401`, `403 ROLE_NOT_PERMITTED`, `409 IDEMPOTENCY_KEY_CONFLICT` and `422` as everywhere.
