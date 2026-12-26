# Contract Delta · Slice 10 — the pilot report

**Status: approved by the user with the plan on 2026-12-26** (its step 3;
Q10-4). Written with plan revision 1; §5 lists what building it corrected. Its
text is ours, not independently reviewed.
**Kind:** a contract **ADDITION** of one operation. `openapi_v0.2.3.yaml` is not
modified, and no existing operation changes here.
**Addendum:** `docs/contract/addenda/ADD-SLICE10_pilot_report.yaml`,
bound to this text by its sha256.

This text is also **the definition of the eleven metrics**. The answer carries
`definitions_version`, `pilot-0.1.0`. Changing what a metric counts is a new
version and a new Delta, never a silent edit.

## 1. `GET /backoffice/pilot-report`

`getBackofficePilotReport`; ADMIN (plan Q10-4); tag `BackOffice`.

| Parameter | Meaning |
|---|---|
| `from` | required; an instant with its offset |
| `to` | optional; the instant of the read if absent |

- The window is `[from, to)`: a row at `from` counts, a row at `to` does not.
- `422 VALIDATION_FAILED`: no offset; `from` not before `to`; `to` in the future;
  a parameter that is not one of the two.
- `500 MATCHING_POLICY_NOT_ACTIVE`, as for a matching run: no active policy, so no freshness threshold.
- `401`, `403 ROLE_NOT_PERMITTED` as everywhere. There is no object to refuse.
- **It writes nothing** but one access record, as a list: the operation and
  which parameters were given, by name as every list; no value and no result.

## 2. Rules common to every number

1. **One snapshot.** Every number of one answer comes from one SQL statement.
   Under Read Committed a statement sees one snapshot (PostgreSQL 16
   documentation, §13.2.1). `as_of` is that statement's time.
2. **State or window.** A *state* number is as of `as_of` and ignores the
   window. A *window* number counts what happened in `[from, to)`.
3. **A rate is `{numerator, denominator, rate}`.** `rate` is `null` when the
   denominator is 0, never 0. It has four decimals, halves rounded up.
4. **A duration is `{started, reached, waiting, ended_without, median_hours,
   within_horizon}`.** `median_hours` covers the reached ones only, has two
   decimals, and says nothing of those waiting. `within_horizon` is a rate over
   what started at least `horizon_days` before `as_of`: of those, how many were
   reached within
   `horizon_days`. The window says which ones **started** in it; what became
   of them is read as of `as_of`, so the last weeks of a window look worse than
   they will.
5. **`horizon_days`** is the active policy's request freshness threshold (30
   today), read and not written in code.
6. **SALE only.** Requests with `transaction_intent = 'BUY'`; offers with
   `transaction_type = 'SALE'`. An opportunity, a match, a review and a task
   follow their request; a task without one counts. A pair of the identity review
   has no transaction and counts. The answer says `scope: "SALE"`.
7. **An identity alias is not a property.** What belongs to it is counted under
   its canonical record, once.
8. **No person and no record is named.** No id, name, number, free text or
   price is in the answer. No number is given per employee.
9. **Nothing is rounded into a verdict.** There is no overall score, no target
   and no word such as "good".

## 3. The answer, quality first

`{definitions_version, as_of, window, horizon_days, scope, quality, work,
volume, sources}`, in that order. The number in brackets is the frozen metric's
place in the slice's list.

### 3.1 `quality`

| Field | Kind | Definition |
|---|---|---|
| `opportunities_created` (5) | window | opportunities by `created_at`, less those closed as `DUPLICATE_OPPORTUNITY_CONSOLIDATED`, which are given beside it; and by `status` |
| `time_to_first_opportunity` (6) | window | *started*: the request's first `ACTIVE` in the window, the earliest `audit_log` row of the request whose `new_row` says so. *Reached*: its earliest opportunity's `created_at`. *Ended without*: `CLOSED` now with none. Reactivation does not start the clock again |
| `responses` (8) | window | over the opportunities whose `shared_at` is in the window: `shared`; `no_response`; the **latest** response of each, by kind; `acceptance`, a rate of `INTERESTED` over **shared**; `reasons`, a count per response and `reason_code`, `null` being "not given" |
| `closures` (8) | window | opportunities by `closed_at`, per `close_reason_code` |
| `stale` (9) | state | a rate over the opportunities not `CLOSED`: those with at least one of the request, the property or the opportunity's offer not `FRESH` at `as_of`, by the thresholds their approved match recorded, the comparison of `freshness.state@1`. Beside it, the three counts, and the stored `validity_status` counts |

### 3.2 `work`

| Field | Kind | Definition |
|---|---|---|
| `candidate_approval` (4) | window | per `generated_by`: a rate of `APPROVED` over final reviews (`APPROVED` and `REJECTED`) by `reviewed_at`; the `NEED_MORE_INFORMATION` reviews beside it, in neither |
| `actionable_unknowns` (7) | window | tasks by `created_at` raised by a diagnostic (`payload.source = 'DIAGNOSTIC'`) or by a review asking for more information (`payload.match_review_id`). *Reached*: completed with `TASK_INFORMATION_OBTAINED`. *Ended without*: completed with any other outcome, or cancelled. `outcomes` counts every completion per outcome code, `null` being "not given" |
| `identity_reviews` (10) | window | candidate pairs by `reviewed_at`, per `algorithm_version` and `review_status`; `pending` as of now |

### 3.3 `volume`

Activity, not quality: it comes after both on purpose.

| Field | Kind | Definition |
|---|---|---|
| `active_qualified_requests` (1) | state | requests `ACTIVE` **and** `FRESH`. Beside it: `ACTIVE` but stale, and `ACTIVE` never confirmed |
| `active_properties` (2) | state | canonical, not `UNAVAILABLE`, with at least one `ACTIVE` SALE offer: what the matching engine may evaluate |
| `potential_properties` (2) | state | canonical, not `UNAVAILABLE`, `supply_mode = 'POTENTIAL'`, with no offer at all: what it cannot evaluate yet (G4-9) |
| `candidate_matches` (3) | window | by `evaluated_at`: distinct request and canonical property **pairs**, by the eligibility of the pair's latest evaluation; `evaluations` beside it |

### 3.4 `sources` (11)

Window. For `requests` (first `ACTIVE`), `properties` (canonical, by
`created_at`; one whose offers are all RENT is not counted) and
`opportunities` (those of `opportunities_created`; their request's origin and
their property's, apart): `total`, and a count per group.

| Group | A record is in it when |
|---|---|
| `FACEBOOK` | a source of kind `FACEBOOK_POST` |
| `WHATSAPP` | a source of kind `WHATSAPP` |
| `BROKER` | a source of kind `BROKER` |
| `SELF_SERVICE` | a source of kind `USER_FORM`, or its own account created it (`payload.channel = 'SELF_SERVICE'` on the observation that created it) |
| `OTHER` | a source of any other kind, those kinds counted beside it |
| `NOT_RECORDED` | none of these |

- **A property's sources** are those of its offers and of its aliases' offers. A
  request's are the source of the lead converted into it, and that of the
  observation that created it.
- **A record with two sources counts in both groups** (M-08), so the groups may
  add up to more than `total`.
- **`NOT_RECORDED` is never spread over the others.**
- **The observation that created a record** is the earliest one behind its claims.

## 4. The shape

```
quality.opportunities_created      {total, by_status{}, duplicates_consolidated}
quality.time_to_first_opportunity  duration
quality.responses                  {shared, no_response, latest{}, acceptance: rate,
                                    reasons: [{response, reason_code, count}]}
quality.closures                   [{reason_code, count}]
quality.stale                      {rate: rate, request, property, offer, stored_validity{}}
work.candidate_approval            [{generated_by, approval: rate, need_more_information}]
work.actionable_unknowns           duration, and outcomes: [{outcome_code, count}]
work.identity_reviews              {reviewed: [{algorithm_version, review_status, count}], pending}
volume.active_qualified_requests   {total, stale, never_confirmed}
volume.active_properties           integer
volume.potential_properties        integer
volume.candidate_matches           {pairs, by_eligibility{}, evaluations}
sources.requests | properties      {total, groups{}, other_kinds{}}
sources.opportunities              {by_request: as above, by_property: as above}
```

Every `{}` over a closed vocabulary names all of its values, a 0 included. A list
holds only what occurred, in a fixed order.

## 5. Corrected while building it (step 3)

- **The missing policy's status:** the draft said 409. The code has answered it
  `500 MATCHING_POLICY_NOT_ACTIVE` since Slice 4, and one code has one status.
- **The access record:** the draft said it held the two instants. A list's record
  keeps the names of its parameters, never their values, and this one is no
  exception.
- **Said, where the draft was silent:** the decimals of a rate and of a median;
  what SALE means for a task and for an identity pair; that a pair's property is
  the canonical one; that a property for rent only is not counted among the
  sources; the exact shape (§4).
