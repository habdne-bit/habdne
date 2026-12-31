# Slice 10 — Pilot Instrumentation
## Implementation plan — **revision 4**

**Status: APPROVED by the user on 2026-12-26, with Q10-1 to Q10-4 settled as
recommended (§10), and its four steps ordered.** Asked «هل توافق على الخطة
بالتوصيات الأربع الأولى، وعلى أن أبدأ تنفيذ خطواتها الأربع؟» ("do you approve the
plan with its first four recommendations, and that I start its four steps?"),
the user answered «نعم واصل» ("yes, continue"). **The four steps are delivered,
and the slice is closed at `70f59d0` on the user's word of 2026-12-26, not by a
review (`SLICE_10_CLOSURE.md` §0).** The approval covers neither R-1,
K06, OQ8-1, a scope beyond SALE, a release nor a pull request. The plan is written
and reviewed by us (§9); **nothing here is independently reviewed.**

**Standing conditions, unchanged:** R-1 UNMET (no real event, no deployment, no
secret); K06 UNPROVEN; OQ8-1 open; SALE only; **not a release authorization.**

| Rev | Commit | What changed |
|---|---|---|
| 1 | `b824578` | the plan, with our own review (§9); the measurements; the draft Contract Delta |
| 2 | `0317a9a` | the user's approval; Q10-1 to Q10-4 settled as recommended; Q10-5 stays open. No design change |
| 3 | `995ca6f` | the four steps delivered; one bound run for the four, a departure from §7 (`SLICE_10_STEP3_DELIVERY.md` §6); the closure proposed at `70f59d0`, for the user to decide (`SLICE_10_CLOSURE.md`) |
| 4 | `a1f6e9a` | Slice 10 closed at `70f59d0` on the user's word, with its limits. No code change |

---

## 0. The short version

- **The slice is one report:** the eleven frozen metrics, each with an exact,
  versioned definition, read from the records that already exist. No metric is
  stored, and no person is named or ranked.
- **One metric has no data at all today.** The customer's answer to an
  opportunity (interested, needs information, not suitable) is in the frozen
  contract and was never built: Slice 5 moved it to Slice 7, whose plan and
  closure do not mention it. It comes first (§5.1).
- **Two older operations answer an empty list while the data exist** (F10-4).
  We propose to correct them here, since no slice follows this one (Q10-3).
- **Opportunity quality leads the answer; volume comes last.** The frozen text
  asks that no vanity metric replace it.
- **The slice builds the instrument, not the proof.** There are no real data
  (R-1). And no frozen metric measures the market outside TURAB, while the
  hypothesis compares the two (F10-9, Q10-5).

## 1. Sources

| What | Where |
|---|---|
| Objective, the eleven metrics, "No vanity metric should replace Opportunity quality"; the cross-slice Definition of Done | `docs/handoff/06_IMPLEMENTATION/IMPLEMENTATION_SLICES_v0.2.md`, Slice 10 and after |
| The hypothesis: «... إلى فرصة عقارية ذات معنى بصورة أفضل وأكثر تنظيمًا من السوق المجزأ الحالي؟» | `TURAB_Project_Instructions_v1.0.md`, line 231 |
| The customer's three answers "produce interaction/outcome data", and never rewrite the REQUEST | `API_CONTRACTS_v0.2.md` §4.11 |
| «سبب سريع + تعليق اختياري» on «غير مناسب» | Developer Reference Spec v0.1, §20 |
| Request feedback codes: PRICE, LOCATION, AREA, CONDITION, DOCUMENT, OTHER; analytics do not rest on free text alone | the same, §28 |
| Status and validity are separate; NEW → SHARED → ENGAGED → CLOSED | the same, §5.4 |
| "No valid Opportunity" is a correct output | the same, §23, invariant 8 |
| Metrics without leaking sensitive content; thresholds not hard-coded | the same, §27 |
| Which requests the queue shows | the same, §19; the contract's summary of `getBackofficeQueuesRequests` |
| Not to build: advanced investment analytics, full Event Sourcing | Handoff Master v1.0.3, §9 |
| A change of Opportunity semantics needs a Change Proposal | the same, §13 |
| A list read is audited once, with its shape and no content | RFC-001, R6.3b, R6.3c |
| A median of finished cases alone misleads while others still wait; the reduced-sample estimate | Kaplan and Meier (1958), *JASA* 53(282), 457–481, doi:10.1080/01621459.1958.10501452 (abstract) |

## 2. What was found

Measured at `1dc1d0c`: `evidence/SLICE10-PLAN-MEASUREMENTS.txt`, rows M1 to M10;
the probe is beside it.

| # | Finding | Consequence |
|---|---|---|
| **F10-1** | `postOpportunitiesOpportunityIdResponses` is not served (M1, M2). Nothing in `src/` writes `opportunity_responses` | metric 8 has only the staff's close reasons; `ENGAGED` is never reached |
| **F10-2** | a stored response can be rewritten and deleted by an ordinary statement (M3) | an outcome could be changed after the fact: `0012` (§5.1) |
| **F10-3** | no reason code says why a customer refuses; the five of Spec §28 are not seeded | `0012` adds them |
| **F10-4** | `GET /reason-codes` answers `{"items": []}` while 45 active codes are stored (M10); the contract declares an array. `GET /backoffice/queues/requests` answers no item while active requests exist (M10). Slice 3's closure declared the second; no record declares the first | a false answer, not a missing one (Q10-3) |
| **F10-5** | `validity_status` moves only by the revalidate command: with a request last confirmed 40 days ago, the opportunity stays `VALID` and the opportunity queue does not show it (M5) | a stale rate read from that column would be too low; it is computed from the dates |
| **F10-6** | one pair gives a new match row each time its inputs change (M6) | counting rows would overstate; pairs are counted |
| **F10-7** | `requests` holds no time of becoming `ACTIVE`; `audit_log` does (M7) | metric 6 starts from the audit log |
| **F10-8** | a request or property a staff member types has no source (M8), and the contract cannot carry one on a request | many origins will be `NOT_RECORDED`. The report says so and does not guess |
| **F10-9** | the hypothesis says "better than the current fragmented market"; the eleven metrics measure TURAB alone | the report cannot settle the comparison (Q10-5) |
| **F10-10** | `getAudit`, `getLocations` and `getMasterCriterionDefinitions` are also in the contract and not served (M1) | declared (§6) |

## 3. Scope, row by row

| Frozen metric | Data today | Delivered as (Delta §3) |
|---|---|---|
| 1. Active Qualified Requests | yes | `ACTIVE` and fresh; the stale beside them |
| 2. Active / Potential Properties | yes | two disjoint counts, by the matching engine's own rule |
| 3. Candidate Matches generated | yes | distinct pairs, evaluations beside |
| 4. AI/rule Candidate Approval Rate | rules only; no AI generates a candidate | per generator, over final reviews |
| 5. Opportunities created | yes | duplicates apart |
| 6. Time to First Opportunity | yes, through the audit log | median of the reached, those waiting, and the share within the horizon |
| 7. Actionable Unknown resolution time | yes | the same; only "information obtained" is a resolution |
| 8. Opportunity acceptance / rejection reasons | **no** (F10-1) | the customer's latest answer and reason; the close reasons |
| 9. Stale Opportunity rate | yes, computed | from the dates (F10-5) |
| 10. identity-resolution review outcomes | yes | per algorithm version |
| 11. source contribution | partly (F10-8) | five groups and `NOT_RECORDED` |

## 4. Change Proposal (Handoff Master §13)

1. **Problem.** The hypothesis cannot be examined: nothing counts, and the
   customer's answer is not kept.
2. **Why the present design does not suffice.** §2.
3. **Effect.** Foundation: none. Data model: migration `0012`, guards and five
   reason codes, no table and no column. API: one addition; one frozen operation
   built; CORRECTION-011 if Q10-2 is approved. Tests: §7.
4. **Design Ledger.** *Adopt now:* the report, the customer's answer. *Prepare:*
   nothing. *Defer:* a dashboard, stored history, targets. *Exclude:* a score, a
   ranking of people.
5. **Risks.** §8.
6. **The product owner's decision:** asked in §10. `ENGAGED` is Opportunity
   semantics, so it is not ours to settle.

## 5. Design

### 5.1 The customer's answer

**Migration `0012_opportunity_responses`:**
- **A.** `opportunity_responses` is append-only: UPDATE and DELETE refused by the
  frozen `prevent_immutable_history_change()`, as `0007` did for completions.
  A consequence to be measured in step 1: deleting a party named in a response
  is refused.
- **B.** Reason codes of category `REQUEST_FEEDBACK`, Spec §28's own words:
  `PRICE`, `LOCATION`, `AREA`, `CONDITION`, `DOCUMENT`. `OTHER` exists already.
- **Downgrade refused,** as in `0007`.

**The command,** `services/opportunity_responses.py`, with `prepare` and `record`:
- **Who.** The customer, on an opportunity of their own request that was shared.
  Unknown, someone else's and not yet shared are one answer: `404`, recorded. Or
  ADMIN and OPERATOR, writing down what the customer told them: an unknown id is
  `403`, recorded.
- **Order.** Role; object; reason (`422 RESPONSE_REASON_NOT_ALLOWED`); then,
  under the opportunity's row lock, its state: `409 OPPORTUNITY_CLOSED`, `409
  OPPORTUNITY_NOT_SHARED` (staff only). A refusal writes nothing and leaves the
  key free.
- **Reason.** One of the six, with any answer: the frozen metric names
  acceptance reasons too. Required with `NOT_SUITABLE` (Q10-2):
  its absence is then the body's own `422 VALIDATION_FAILED`.
- **Writes, in one transaction:** the response, for the request's party; the
  status, per Q10-1; `last_activity_at`; one interaction, `INFO_REQUEST` for
  `NEED_MORE_INFORMATION` and `OTHER` for the two others, its metadata naming
  the answer and whether the customer or staff recorded it.
- **An invalid or stale opportunity can be answered.** The answer is an outcome,
  not a decision that the opportunity holds.
- **Several answers are kept;** the latest counts.
- **It changes no request, criterion, property, offer or match, closes nothing
  and sends nothing.**
- **The comment** stays in its own row: not in the answer, the audit row, the
  interaction or a log. `audit_rows.WITHHELD` gains it.

### 5.2 The two false answers (Q10-3)

- **`getReasonCodes`:** the active codes as the contract's array, ordered by
  category then code. Roles unchanged; customers stay refused (decision 5), so a
  customer screen must carry the six feedback codes itself.
- **`getBackofficeQueuesRequests`:** "requests requiring
  qualification/reconfirmation":

| Request | `priority` | `reason` |
|---|---|---|
| `NEEDS_CONFIRMATION` | HIGH | `NEEDS_CONFIRMATION` |
| `ACTIVE`, stale now | HIGH | `REQUEST_STALE` |
| `ACTIVE`, never confirmed | HIGH | `NEVER_CONFIRMED` |
| `RAW`, `CONTACTED`, `QUALIFIED` | NORMAL | `QUALIFICATION` |

  By priority, then `created_at`, then id. An `ACTIVE`, fresh request with a
  missing or vague field is not listed: no rule defines "missing", as Slice 3's
  closure found for properties.

### 5.3 The report

- **`GET /backoffice/pilot-report`,** ADMIN (Q10-4). The draft
  `drafts/CONTRACT_DELTA_SLICE10_pilot_report.md` defines every number.
- **`services/pilot_report.py`:** `report(session, *, start, end) -> dict`, one
  SQL statement for one snapshot, and a pure `shape(row) -> dict`.
  `AccessService.pilot_report` audits it once.
- **It reuses the engine's rules by test, not by copy.** The stale count is
  compared with `freshness.state@1` at the boundary; the two property counts
  with `candidates.candidate_set`. A rule that moves later breaks the test.
- **No cache, no table, no scheduled job.** A past window can be read again, but
  not the past value of a *state* number.

## 6. Declared, not delivered

1. **Any proof of the hypothesis.** Synthetic data only (R-1).
2. **A comparison with the market outside** (F10-9, Q10-5).
3. A dashboard, a chart or an export: the answer is JSON.
4. History of the *state* numbers: whoever needs a trend keeps the answers.
5. Marking rows as pilot or test. The pilot needs a database of its own; `from`
   sets its start.
6. **A notice to staff that a customer answered.** No queue shows it: G5-11
   fixed the opportunity queue's members. It is on the person's timeline.
7. `getAudit`, `getLocations`, `getMasterCriterionDefinitions` (F10-10).
8. A source on a request typed by staff (F10-8): needs a contract change
   (DL-11).
9. AI-generated candidates; RENT; metrics per employee.

## 7. Steps and acceptance

Each step: tests first and seen to fail; the before record twice; mutations
twice; matrix, gate and a bound suite; a delivery note; a plan revision.

| Step | Delivers | Files | Accepted when |
|---|---|---|---|
| **1** | §5.1 | `0012_opportunity_responses.py`; `services/opportunity_responses.py`; the route in `routes/matching.py`; CORRECTION-011; `test_migration_0012.py`, `test_slice10_step1.py` | each answer of each role; the customer's three refusals are one answer; a retry writes once; two answers at once are both kept, and an answer against a close leaves one winner; the status moves as Q10-1 says and never back; request, property, offer and match byte for byte unchanged; the comment found in no audit row, interaction, response or log; UPDATE and DELETE refused |
| **2** | §5.2 | `routes/internal.py`; `services/requests.py`; `test_slice10_step2.py` | every active code and no inactive one, in the contract's shape; each row of the table in and an `ACTIVE` fresh request out; both sides of the threshold; one access record |
| **3** | §5.3 | the addendum; `services/pilot_report.py`; `routes/pilot.py`; `test_slice10_step3.py` | parity at 81 operations; each number checked on a world built through the real commands, with its count worked out by hand in the test; the tests below |
| **4** | the closure evidence and record; README | `db/gate/slice10_evidence.py`; `SLICE_10_EVIDENCE.md`; `SLICE_10_CLOSURE.md` | every frozen metric linked to a passing test; the generator fails otherwise |

**Step 3's tests that a plausible wrong report would fail:**
- an empty database: every rate `null`, every median `null`, no `0` in their
  place;
- one pair evaluated three times is one pair;
- a request paused and reactivated keeps its first start;
- a request still waiting moves `waiting`, never the median;
- an opportunity `VALID` in its column with a stale offer counts as stale;
- a customer who answers twice counts once, by the latest;
- an unanswered opportunity lowers acceptance, and is not left out;
- a task completed as unavailable is not a resolution;
- a property and its alias count once, with both their sources;
- a property known from Facebook and a broker counts in both groups and once in
  `total`;
- a row at `from` in, a row at `to` out;
- no id, name, phone, price or free text of the world appears in the answer.

## 8. Risks

| Risk | Answer |
|---|---|
| a synthetic number is quoted as a pilot result | the closure says there are no real data; the answer carries its window and its counts |
| few cases make a rate look firm | a rate always carries its counts; none is given alone |
| a metric becomes a target and is worked towards | no target, no score, nothing per employee; quality first |
| missing origins make self-service or Facebook look small | `NOT_RECORDED` is its own group |
| staff write down answers the customer did not give | the interaction and the audit row name who recorded it |
| a definition changes and old and new numbers are compared | `definitions_version` in the answer; the text bound by its sha256 |

## 9. Our own review

Made against §1's sources and the measurements, before this revision was
committed:

| # | The obvious design | Why not | Settled as |
|---|---|---|---|
| 1 | build the report and leave metric 8 to the close reasons | they are the staff's word, not the customer's, and hold no reason for an acceptance | the frozen operation first (§5.1) |
| 2 | a stale rate from `validity_status` | F10-5: too low | from the dates now |
| 3 | count match rows | F10-6 | pairs; evaluations beside |
| 4 | the median time of the finished cases, alone | those still waiting are the slow ones, so it flatters | those waiting beside it, and a share over the cases old enough to judge: the reduced-sample estimate of Kaplan and Meier |
| 5 | their product-limit estimate | it assumes that leaving is unrelated to the waiting time; a person who closes a request because nothing came breaks that | not used |
| 6 | acceptance over those who answered | silence would vanish from the rate | over all that were shared; silence shown |
| 7 | clock starts at `created_at` | a request may wait for qualification long before it can match | first `ACTIVE`, from the audit log |
| 8 | a property's document source is its origin | it verified the property; it did not bring it | offers' sources only |
| 9 | one origin per record | M-08: one property, several sources | counted in each; `total` beside |
| 10 | several SQL queries | two of them could see different data | one statement |
| 11 | store the numbers daily | a second truth, and a job nobody runs (DL-10) | computed at the read |
| 12 | `NOT_SUITABLE` closes the opportunity | closing is a staff command with its own reasons (G5-10) | recorded only |
| 13 | leave the two empty answers to a later slice | none follows; an empty queue reads as "nothing to do" | Q10-3 |
| 14 | the report open to all staff | widening access later is easy, narrowing it is not | ADMIN (Q10-4) |
| 15 | a target per metric | no source gives one | none; Q10-5 |

**Coverage.** All eleven frozen metrics appear in §3, in the Delta and in step 4's
condition; each line of the Definition of Done is in §7's preamble or step rows,
except "migration can rebuild an empty environment", which the gate and the
suite's own database build prove at each step.

## 10. Reserved for the user

**Q10-1 to Q10-4: settled as recommended, 2026-12-26. Q10-5: decided by the user on 2026-12-31,
in `PILOT_RULE.md`.**

- **Q10-1. Which answers move an opportunity to `ENGAGED`?** The frozen text
  names the status and does not define it. *Recommended:* `INTERESTED` and
  `NEED_MORE_INFORMATION`. A refusal is recorded and the opportunity stays
  `SHARED` until staff close it. *Alternative:* any answer.
- **Q10-2. Is a reason required with `NOT_SUITABLE`?** The contract leaves it
  optional; the Spec says "quick reason + optional comment". *Recommended:* yes,
  by CORRECTION-011, which only narrows; `OTHER` is always available.
  *Alternative:* optional, the missing ones counted as "not given".
- **Q10-3. Correct the two empty answers in this slice (step 2)?**
  *Recommended:* yes. They are not among the slice's metrics.
- **Q10-4. Who reads the report?** *Recommended:* ADMIN only.
- **Q10-5. When is the hypothesis proven?** Targets, the pilot's start, and what
  TURAB is compared with are yours. **It blocks no step;** it is needed before a
  real pilot, not before the instrument.
