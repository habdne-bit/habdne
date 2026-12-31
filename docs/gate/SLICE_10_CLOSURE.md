# Slice 10 — Closure record

**Slice 10 — Pilot Instrumentation**

**Status: Slice 10 is closed at `70f59d0` on the user's word of 2026-12-26 (§0),
not by a review.** Within the SALE scope only, with the limits of §1. **None of
steps 1 to 4 has been independently reviewed.** A review may reopen any of it.

**This is not a release authorization.** R-1 stays UNMET, a condition before
any real event, and K06 stays UNPROVEN.

**It closes the instrument, not the question.** The slice's objective is to
"measure whether TURAB proves the foundational hypothesis". The measuring is
built and tested; **no measurement has been made, because there are no real
data** (R-1), and no frozen metric measures the market TURAB is compared with
(F10-9).

**Baseline:** Developer Handoff v1.0.3, technical pack v0.2.3, frozen.

**Plan:** `docs/gate/SLICE_10_PLAN.md`; revision 3 recorded the proposal, revision 4
records this closure.

---

## 0. On whose authority

- **The plan:** «أبدأ بكتابة خطة الشريحة 10 ومراجعتها» ("start writing the plan of
  Slice 10 and review it").
- **The execution:** «نعم واصل» ("yes, continue"), 2026-12-26, to the question
  whether the user approves the plan with its first four recommendations and the
  start of its four steps.
- **The closure:** proposed at `f3542a2`. Asked «هل توافق على إغلاق الشريحة 10
  عند `70f59d0` بحدودها المذكورة أعلاه؟» ("do you approve closing Slice 10 at
  `70f59d0` with its limits stated above?"), the user answered «موافق»
  ("agreed"), 2026-12-26. The limits stated in that message were: the hypothesis
  neither proven nor refuted; no comparison with the market outside; the two
  departures from the plan (one evidence round for four steps; most of the
  report's figures tested on rows written by SQL); no queue that shows a
  customer's answer; many origins not recorded; no independent review.
- **We do not read either answer as covering** R-1, K06, OQ8-1, Q10-5, a scope
  beyond SALE, a release, a deployment or a pull request.

## 1. The limits the slice carries

1. **The hypothesis is neither proven nor refuted.** Every row counted is
   synthetic and ours.
2. **No comparison with the market outside** (Q10-5, the user's).
3. **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`).
4. **K06 is UNPROVEN** (EN-02). The application role is a superuser and owns
   every table. `0012`'s refusals are a trigger's, never counted as K06.
5. **G4-5R is open.** SALE only.
6. **OQ8-1 is open:** `raw_text` capture is not widened.
7. **Many origins will be `NOT_RECORDED`:** a request typed by staff carries no
   source, and the contract has no field for one (F10-8).
8. **The *state* numbers have no history.**
9. **No queue tells staff that a customer answered,** and no operation gives the
   customer's comment back (step 1's note, §3).
10. **No row is marked as pilot or test:** the pilot needs a database of its own.
11. **An unhandled database error:** TURAB's own log line no longer carries a
    statement's values; what a web server would print beside it was not
    measured (step 1's note, §3).
12. **Three operations of the contract are still not served:** `getAudit`,
    `getLocations`, `getMasterCriterionDefinitions` (F10-10).
13. **The inventory of writes reads the statements** under `src/`. It is not a
    guarantee against a superuser's writes.
14. **The results are ours.** No independent run exists.
15. **The four steps share one bound run** (step 3's note, §6), where the plan
    gave each its own. The round made for step 1 alone failed on an older
    test's assumption (step 1's note, §6).

## 2. The steps

| Step | Content | Code; bound run | Delivery note | Mutations (own script) |
|---|---|---|---|---|
| 1 | migration `0012`; the customer's answer; CORRECTION-011 | `73c0c28`, `8ca0b8b`; `737eb97` | `SLICE_10_STEP1_DELIVERY.md` | 28/28, and `0012` 9/9, each twice |
| 2 | the reason codes; the requests queue | `a269852`; `737eb97` | `SLICE_10_STEP2_DELIVERY.md` | 18/18, twice |
| 3 | the pilot report | `c294ec9`; `737eb97` | `SLICE_10_STEP3_DELIVERY.md` | 64/64, twice |
| 4 | the closure evidence; this record | `70f59d0`; `737eb97` | this record | 14/14, twice |

## 3. The acceptance conditions (plan §7), and where each is held

| Condition | Held by |
|---|---|
| each answer of each role; the customer's three refusals are one answer; a retry writes once | the evidence's §2; `test_slice10_step1.py` |
| two answers at once are both kept; an answer against a close leaves one winner | `test_two_answers_at_once_are_both_kept_in_the_order_they_took_effect`, `test_an_answer_that_waited_for_a_close_is_refused` |
| request, property, offer and match unchanged; UPDATE and DELETE refused; the comment in its own row only | the evidence's §2, §3 |
| every active code and no inactive one; each row of the queue's table; both sides of the threshold; one access record | the evidence's §2; `test_slice10_step2.py` |
| parity at 81 operations | `verify_policy_parity.py`; the evidence's §5 |
| each number checked against a count worked out by hand | the evidence's §1. **Partly otherwise than the plan said:** the plan asked for a world built through the real commands. Two tests do that; the others write their rows by SQL, because a request 90 days old cannot be made through a command |
| the twelve results a plausible wrong report would give | `test_slice10_step3.py`, one or more tests for each |
| every frozen metric linked to a passing test | the evidence's §1; the generator fails otherwise |

## 4. The Definition of Done (IMPLEMENTATION_SLICES v0.2), line by line

| Line | State |
|---|---|
| unit and integration tests pass | 5668 passed, 0 failed, 0 skipped; `bound` |
| authorization tests, positive and negative | the matrix, S10-1 to S10-3 |
| idempotency and retry for commands | step 1's; the other steps add no command |
| audit and provenance not silently skipped | an answer is audited and names who recorded it; the queue and the report are recorded once |
| OpenAPI synchronized | `generate_effective_contract.py --check`, `verify_policy_parity.py`, at `70f59d0` |
| migration can rebuild an empty environment | the PostgreSQL gate |
| no feature bypasses Foundation or Design Ledger | plan §4 |
| data for future learning kept, without early ML | each answer is kept as given, with its reason; nothing learns from it |

## 5. The evidence

| Evidence | Result | Record |
|---|---|---|
| Closure evidence (not a STOP GATE) | generated from the bound run; `slice10_evidence.py --check` exits 0 | `SLICE_10_EVIDENCE.md` (`846de87`) |
| Suite | 5668 passed, 0 failed, 0 errors, 0 skipped; `bound` | `evidence/TEST-RUN-PROVENANCE.txt` (`737eb97`) |
| PostgreSQL gate | PASS | `evidence/gate-run.txt` (`09bd356`) |
| Authorization matrix | 5668/5668 (2453 distinct test functions) | `AUTHORIZATION_EVIDENCE_MATRIX.md` (`5830aec`) |

**These results are ours.** Nobody else has re-run them.

## 6. What building the slice corrected

- **A log line that carried a database statement's values** (`b2913e3`), older
  than this slice.
- **An operation of the frozen contract that no slice had built,** and two that
  answered an empty list (F10-1, F10-4).
- **An older test that depended on the order of the suite** (`8ca0b8b`).
- **The draft Contract Delta,** in three places (step 3's note, §7).

## 7. Reserved for the user

- **Q10-5** (*decided on 2026-12-31, in `PILOT_RULE.md`; the record below is as closed*): when the hypothesis is proven: the targets, the pilot's start, and
  what TURAB is compared with. Needed before a real pilot.
- **R-1, K06's remedy and OQ8-1,** as before.

## 8. Next

- **It is the last slice of the implementation plan.** What still stands before
  a pilot is not another slice. It includes R-1, K06's remedy, Q10-5 and a
  deployment, none of which this record authorizes.
- **This is not a release authorization.**
