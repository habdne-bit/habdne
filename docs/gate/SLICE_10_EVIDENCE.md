# Slice 10 — closure evidence

**Generated** by `db/gate/slice10_evidence.py` from `docs/gate/evidence/junit-run.xml`. **Do not edit.**

> Slice 10, Pilot Instrumentation. **Not a STOP GATE.** **It proves the instrument, not the hypothesis: there are no real data.** **R-1 is UNMET: no real event may be received.** **K06 UNPROVEN.** **SALE only.** The limits of §4 are never PASS. **Not a release authorization.**

- The JUnit run is recorded at commit `99e672fdd2070b668be8cbfeb6f4c56d421ebf4c`, source fingerprint `f8e8048238a1aebde6e846db3abeaba5762f4f358405f9850d06ad3a7b5baec0`, report sha256 `4c710caef7fb443b1d7b656ed4eb895ab3cc1bf888b8fe72ba09cbf32241d81f` (`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`, which names the server too).
- Counted in the report: 5818 test cases, 0 failures, 0 errors, 0 skipped (none is accepted).
- Binding (`db/gate/run_binding.py`): the report's digest and counts are the recorded ones, and the current tree's source fingerprint is the run's and the gate run's.
- Tests are named `module::name`.
- These are our runs. Nobody else has re-run them, and no step of Slice 10 has been independently reviewed.

## 1. The eleven frozen metrics (plan §3)

In the slices document's words and order. What each one counts is defined in the Contract Delta (§5).

| Metric | In the answer |
|---|---|
| Active Qualified Requests | `volume.active_qualified_requests` |
| Active / Potential Properties | `volume.active_properties, volume.potential_properties` |
| Candidate Matches generated | `volume.candidate_matches` |
| AI/rule Candidate Approval Rate | `work.candidate_approval` |
| Opportunities created | `quality.opportunities_created` |
| Time to First Opportunity | `quality.time_to_first_opportunity` |
| Actionable Unknown resolution time | `work.actionable_unknowns` |
| Opportunity acceptance / rejection reasons | `quality.responses, quality.closures` |
| Stale Opportunity rate | `quality.stale` |
| identity-resolution review outcomes | `work.identity_reviews` |
| source contribution by Facebook / WhatsApp / broker / self-service / other | `sources` |

| Metric | Test | Status |
|---|---|---|
| Active Qualified Requests | `test_slice10_step3::test_active_requests_are_qualified_only_while_fresh` | PASS |
| Active / Potential Properties | `test_slice10_step3::test_the_properties_are_the_engines_own` | PASS |
| Candidate Matches generated | `test_slice10_step3::test_one_pair_evaluated_three_times_is_one_pair_by_its_latest` | PASS |
| Candidate Matches generated | `test_slice10_step3::test_a_world_built_by_the_real_commands` | PASS |
| AI/rule Candidate Approval Rate | `test_slice10_step3::test_approval_is_over_final_reviews_per_generator` | PASS |
| AI/rule Candidate Approval Rate | `test_slice10_step3::test_a_world_built_by_the_real_commands` | PASS |
| Opportunities created | `test_slice10_step3::test_the_opportunities_created_less_the_duplicates` | PASS |
| Opportunities created | `test_slice10_step3::test_a_world_built_by_the_real_commands` | PASS |
| Time to First Opportunity | `test_slice10_step3::test_the_time_to_the_first_opportunity` | PASS |
| Time to First Opportunity | `test_slice10_step3::test_a_request_reactivated_in_the_window_did_not_start_in_it` | PASS |
| Time to First Opportunity | `test_slice10_step3::test_a_request_still_waiting_never_moves_the_median` | PASS |
| Time to First Opportunity | `test_slice10_step3::test_the_requests_first_active_is_read_from_the_real_state_command` | PASS |
| Actionable Unknown resolution time | `test_slice10_step3::test_an_unknown_is_resolved_only_by_information_obtained` | PASS |
| Opportunity acceptance / rejection reasons | `test_slice10_step3::test_the_latest_answer_counts_once_and_no_answer_lowers_acceptance` | PASS |
| Opportunity acceptance / rejection reasons | `test_slice10_step3::test_the_opportunities_created_less_the_duplicates` | PASS |
| Opportunity acceptance / rejection reasons | `test_slice10_step3::test_a_world_built_by_the_real_commands` | PASS |
| Opportunity acceptance / rejection reasons | `test_slice10_step1::test_each_answer_of_each_role_is_recorded` | PASS |
| Opportunity acceptance / rejection reasons | `test_slice10_step1::test_each_reason_is_kept_with_any_answer` | PASS |
| Opportunity acceptance / rejection reasons | `test_slice10_step1::test_a_refusal_without_a_reason_is_refused` | PASS |
| Stale Opportunity rate | `test_slice10_step3::test_an_opportunity_valid_in_its_column_may_be_stale` | PASS |
| Stale Opportunity rate | `test_slice10_step3::test_the_stale_count_is_the_engines_rule_at_the_boundary` | PASS |
| identity-resolution review outcomes | `test_slice10_step3::test_identity_reviews_per_version_and_the_pending_now` | PASS |
| source contribution by Facebook / WhatsApp / broker / self-service / other | `test_slice10_step3::test_a_property_and_its_alias_count_once_with_both_their_sources` | PASS |
| source contribution by Facebook / WhatsApp / broker / self-service / other | `test_slice10_step3::test_a_requests_and_an_opportunitys_origins` | PASS |
| source contribution by Facebook / WhatsApp / broker / self-service / other | `test_slice10_step3::test_every_source_kind_has_a_group` | PASS |

## 2. The other rules (plan §5)

| Rule | Test | Status |
|---|---|---|
| no vanity metric replaces Opportunity quality: quality is first, and no score is given | `test_slice10_step3::test_quality_is_first_and_the_envelope_says_what_was_read` | PASS |
| no vanity metric replaces Opportunity quality: quality is first, and no score is given | `test_slice10_step3::test_the_answer_is_the_contracts_and_names_nobody` | PASS |
| nothing to count is `null`, never a 0 that reads as a result | `test_slice10_step3::test_an_empty_market_has_no_rate_and_no_median` | PASS |
| the window's ends; SALE only; no freshness policy, no report | `test_slice10_step3::test_a_row_at_from_is_in_and_a_row_at_to_is_out` | PASS |
| the window's ends; SALE only; no freshness policy, no report | `test_slice10_step3::test_a_window_out_of_shape_is_422` | PASS |
| the window's ends; SALE only; no freshness policy, no report | `test_slice10_step3::test_rent_is_out_of_every_number` | PASS |
| the window's ends; SALE only; no freshness policy, no report | `test_slice10_step3::test_without_an_active_policy_the_answer_is_typed` | PASS |
| the report is ADMIN's, names nobody, is recorded once and writes nothing | `test_slice10_step3::test_the_addendum_is_bound_and_the_report_is_for_admin_only` | PASS |
| the report is ADMIN's, names nobody, is recorded once and writes nothing | `test_slice10_step3::test_nobody_else_reads_it` | PASS |
| the report is ADMIN's, names nobody, is recorded once and writes nothing | `test_slice10_step3::test_the_answer_is_the_contracts_and_names_nobody` | PASS |
| the report is ADMIN's, names nobody, is recorded once and writes nothing | `test_slice10_step3::test_it_is_recorded_once_and_writes_nothing` | PASS |
| the customer's answer: who, on what, and which answers engage (Q10-1) | `test_slice10_step1::test_q10_1_only_interest_and_a_question_engage` | PASS |
| the customer's answer: who, on what, and which answers engage (Q10-1) | `test_slice10_step1::test_the_customers_three_refusals_are_one_answer` | PASS |
| the customer's answer: who, on what, and which answers engage (Q10-1) | `test_slice10_step1::test_a_reviewer_does_not_record_answers` | PASS |
| the customer's answer: who, on what, and which answers engage (Q10-1) | `test_slice10_step1::test_a_closed_opportunity_is_not_answered` | PASS |
| the customer's answer: who, on what, and which answers engage (Q10-1) | `test_slice10_step1::test_a_retry_writes_once_and_another_body_conflicts` | PASS |
| the customer's answer: who, on what, and which answers engage (Q10-1) | `test_slice10_step1::test_an_answer_that_waited_for_a_close_is_refused` | PASS |
| an answer rewrites nothing and is never rewritten; its comment is in its own row only | `test_slice10_step1::test_no_answer_rewrites_the_request_or_what_was_matched` | PASS |
| an answer rewrites nothing and is never rewritten; its comment is in its own row only | `test_slice10_step1::test_the_comment_is_kept_in_its_row_and_nowhere_else` | PASS |
| an answer rewrites nothing and is never rewritten; its comment is in its own row only | `test_migration_0012_opportunity_responses::test_an_answer_cannot_be_rewritten` | PASS |
| an answer rewrites nothing and is never rewritten; its comment is in its own row only | `test_migration_0012_opportunity_responses::test_an_answer_cannot_be_deleted` | PASS |
| the two answers that were empty (Q10-3): the reason codes, and the requests queue | `test_slice10_step2::test_every_active_code_in_the_contracts_shape` | PASS |
| the two answers that were empty (Q10-3): the reason codes, and the requests queue | `test_slice10_step2::test_each_row_of_the_plans_table` | PASS |
| the two answers that were empty (Q10-3): the reason codes, and the requests queue | `test_slice10_step2::test_both_sides_of_the_threshold_agree_with_the_freshness_rule` | PASS |
| the two answers that were empty (Q10-3): the reason codes, and the requests queue | `test_slice10_step2::test_the_queue_is_recorded_once_with_its_count_and_writes_nothing` | PASS |

## 3. Computed from the tree

An inventory of the application's statements under `src/`, read by this generator. **It is not a guarantee against a superuser's writes** (K06).

| Table | Kind | Decided | Found | |
|---|---|---|---|---|
| `opportunity_responses` | INSERT | `src/turab/services/opportunity_responses.py` | `src/turab/services/opportunity_responses.py` | as decided |
| `opportunity_responses` | UPDATE | none | none | as decided |
| `opportunity_responses` | DELETE | none | none | as decided |

- **Statements that write or lock, in the report's modules** (`src/turab/services/pilot_report.py`, `src/turab/api/routes/pilot.py`): none.

## 4. Limits (never PASS)

- **the hypothesis is not proven and not refuted:** every row counted here is synthetic and ours; no figure of this document is a pilot result.
- **no comparison with the market outside TURAB** (F10-9): no frozen metric measures it; targets, the pilot's start and the baseline are the user's (Q10-5).
- **`NOT_RECORDED` will be large at first** (F10-8): a request typed by staff carries no source, and the contract has no field for one.
- **the *state* numbers have no history:** whoever needs a trend keeps the answers.
- **no dashboard and no export**, and no notice to staff that a customer answered.
- **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`): no real event may be received.
- **K06 is UNPROVEN** (EN-02): `0012`'s refusals are a trigger's, never counted as K06.
- **G4-5R is open:** the scope is SALE only; **OQ8-1:** `raw_text` capture is not widened.
- **The results are ours;** no step and no run has been independently reviewed or re-run.

## 5. The contract

- **ADD-SLICE10** is bound to `docs/gate/drafts/CONTRACT_DELTA_SLICE10_pilot_report.md` (sha256 `be0b068ca997d8834d99e11935c3d9148cbc96a5390fb06e7c49408afd6d2037`), our text, not independently reviewed.
- **The definitions' version** in the code is the one that text defines.
- **CORRECTION-011** requires a reason with `NOT_SUITABLE` (`docs/contract/CORRECTION-011-response-reason.md`).
- **The operations:** `postOpportunitiesOpportunityIdResponses` routed, `getReasonCodes` routed, `getBackofficeQueuesRequests` routed, `getBackofficePilotReport` routed.

**This document is not a release authorization.**
