# Core Release Gate — Inventory of the 49 red-team scenarios

**Status: an inventory, not a release authorization.** It changes no code, no test, no schema
and no scenario. It was made by the same party that wrote the code and the tests, and **has not
been independently reviewed**. On the user's «نعم» ("yes") of 2026-12-27, to a proposal for an
inventory that changes no code and is not a release authorization.

**Result: the Core Release Gate is not met.** Of the 37 scenarios A–H, 28 are evidenced in
full, 4 have a part that is not built, 4 behave as written but a clause has no test, and 1
(F05) is not met. Of the 6 K scenarios, 4 are evidenced and 2 have a clause without a test. And
the suite these results come from **has never run in GitHub's CI** (§3).

**The gate's text** (`docs/handoff/07_QA_ACCEPTANCE/RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`): "The
implementation may pass Core Release Gate only when all A–H scenarios pass and all critical K
scenarios pass. I/J may be deferred only until their slices are implemented". No frozen document
says which K scenarios are "critical"; **all six are treated as critical here**. Slices 6 and 7
are implemented, so I and J are no longer deferrable and are counted too.

---

## 1. How it was made, and its limits

- **What counts as evidence:** a test that passed in the bound run, at `7f6a83d`, 5878 passed
  (`evidence/junit-run.xml`, `evidence/TEST-RUN-PROVENANCE.txt`). Every test named below was
  looked up in that file by a script and is recorded there as passed. That a test asserts its
  clause was judged by reading.
- **Verdicts.** *Evidenced*: a test asserts each clause. *Test gap*: a clause has no test; a
  throwaway probe saw the right behaviour. *Partial*: a clause is not built, by a recorded
  deferral or an open question. *Not met*: the behaviour is missing.
- **A probe is not evidence.** The probes ran on 2026-12-27 at `9ab72df` on a development
  database. They are not in the repository, and nobody can repeat them from it.
- The run is local, on one machine. K06 is proved in the test environment only.

| Group | Scenarios | Evidenced | Test gap | Partial | Not met |
|---|---|---|---|---|---|
| A–H | 37 | 28 | 4 | 4 | 1 |
| I, J | 6 | 5 | 0 | 1 | 0 |
| K | 6 | 4 | 2 | 0 | 0 |
| **All** | **49** | **37** | **6** | **5** | **1** |

---

## 2. Scenario by scenario

A test is written `file::test`, under `tests/`, without `.py`.

### A. Party, contact, account

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| A01 | Evidenced | `test_slice1_mandatory::test_one_phone_can_reach_two_parties_without_merging`, `test_slice1_mandatory::test_reusing_a_contact_point_does_not_transfer_its_verified_control` |
| A02 | Evidenced | `test_slice1_mandatory::test_verify_phone_control_creates_no_account` |
| A03 | **Partial** | Request half: `test_slice8_step5::test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account`. **Property half:** entry after consent is not built (PROPERTY conversion refused, G3-10 Q-2). Staff can create the property directly, and that path checks no consent. No test asserts that it makes no account; the probe saw none made |

### B. Consent, permission

| # | Verdict | Evidence |
|---|---|---|
| B01 | Evidenced | `test_slice1_mandatory::test_consent_of_party_a_cannot_bind_to_request_of_party_b` |
| B02 | Evidenced | `test_slice1_mandatory::test_purpose_must_equal_the_granted_scope` |
| B03 | Evidenced | `test_slice5_step5::test_b03_h05_a_share_after_a_revocation_is_refused_and_changes_nothing`, `test_slice4_step8::test_an_old_match_replays_from_its_snapshots_after_everything_changed` |
| B04 | Evidenced | `test_slice4_step8::test_b04_a_private_matching_only_binding_admits_internal_matching`, `test_slice3_public::test_a_binding_for_another_purpose_does_not_list` |

### C. Request

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| C01 | **Partial** | BUY: `test_slice4_step8::test_a_buy_request_never_evaluates_a_rent_offer`, `test_slice4_step3::test_a_request_evaluates_only_offers_of_its_transaction_type`. **RENT:** its evaluation is refused, by scope (SALE only, G4-5R open) |
| C02 | **Partial** | An interest makes no request: `test_slice8_step5::test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest`. **The explicit conversion of an interest does not exist** (G8-8, deferred) |
| C03 | Evidenced | `test_slice4_step8::test_a_required_unknown_is_need_more_information_never_pass_or_fail` |
| C04 | Evidenced | `test_slice4_step8::test_c04_changing_criteria_makes_a_new_match_and_keeps_the_old` |
| C05 | Evidenced | `test_slice8_step5::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id` |

### D. Property, offer

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| D01 | **Test gap** | The three offers coexist: `test_slice3_offers::test_owner_sale_broker_sale_and_rent_coexist_on_one_property`; each is its own candidate: `test_slice4_step3::test_every_qualifying_offer_of_a_property_is_its_own_candidate`. **No test asserts "each remains independent"** under a change. Probe: a new price, state and confirmation on one left the other two rows unchanged |
| D02 | Evidenced | `test_slice4_step8::test_seller_expectation_can_pass_price_and_is_never_exposed`, `test_slice5_step4::test_no_private_value_reaches_the_customer_at_any_scope`, `test_slice3_public::test_seller_expectation_never_appears_in_the_public_list` |
| D03 | **Test gap** | **No test asserts it, in either direction.** Probe: reconfirming the property left the offer's row unchanged, and reconfirming the offer left the property's row unchanged |
| D04 | Evidenced | `test_slice3_public::test_d04_a_public_property_whose_offers_are_all_withdrawn_is_absent` |
| D05 | **Partial** | Refused without a willingness context: `test_slice4_step8::test_a_potential_property_without_willingness_context_is_not_evaluated`. **Never evaluated with one:** the schema has nowhere to record it (G4-9) |

### E. Property identity

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| E01 | **Test gap** | Offers, claims and both rows remain: `test_slice3_identity::test_e01_confirming_same_deletes_and_rewrites_nothing`. **Sources are not asserted.** Probe: sources and their links to offers unchanged |
| E02 | Evidenced | `test_slice4_step8::test_an_alias_is_never_a_candidate`, `test_slice4_step8::test_the_schema_refuses_a_match_on_an_alias` |
| E03 | **Test gap** | No alias is made: `test_slice3_identity::test_e03_similar_units_confirmed_distinct_create_no_alias`. **Its pair shares no image**, as the scenario requires. Probe, with one identical image on both: the signal is reported and no alias is made |
| E04 | Evidenced | `test_slice5_step6::test_e04_consolidation_with_two_real_open_opportunities_surfaces_work_and_closes_none` |

### F. Truth, evidence

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| F01 | Evidenced | `test_slice3_truth::test_a_claim_cannot_be_created_already_verified`, `test_slice3_truth::test_a_claim_is_born_declared` |
| F02 | Evidenced | `test_slice3_truth::test_only_a_confirmed_verification_event_raises_the_level`, `test_slice3_truth::test_a_non_confirmed_outcome_records_the_event_and_changes_nothing` |
| F03 | Evidenced | `test_slice3_truth::test_a_resolution_cannot_cite_a_claim_about_another_subject` |
| F04 | Evidenced | `test_slice3_truth::test_a_resolution_cannot_cite_a_claim_about_another_attribute` |
| F05 | **Not met** | See §2.1 |

### G. Matching

| # | Verdict | Evidence |
|---|---|---|
| G01 | Evidenced | `test_slice4_step8::test_a_hard_fail_is_rejected_whatever_the_soft_score` |
| G02 | Evidenced | `test_slice4_step8::test_negotiable_above_max_is_unknown_not_pass` |
| G03 | Evidenced | `test_slice4_step8::test_g03_each_match_names_its_evaluated_offer_and_version`. Its alternative, a potential commercial snapshot, belongs to D05 |
| G04 | Evidenced | `test_slice4_step8::test_an_old_match_replays_from_its_snapshots_after_everything_changed` |
| G05 | Evidenced | `test_slice4_step8::test_g05_a_match_names_an_existing_policy_and_its_version` |
| G06 | Evidenced | `test_slice4_step7::test_no_candidate_is_a_valid_run`, `test_slice4_step8::test_m01_a_required_location_fail_rejects_whatever_else` |

### H. Human review, opportunity

| # | Verdict | Evidence |
|---|---|---|
| H01 | Evidenced | `test_slice5_step3::test_mandatory_1_nmi_then_approved_keeps_both_decisions` |
| H02 | Evidenced | `test_slice5_step3::test_mandatory_2_a_gate_not_pass_is_refused_before_any_write` |
| H03 | Evidenced | `test_slice5_step3::test_mandatory_3_there_is_no_generic_opportunity_creation`, `test_slice5_step3::test_the_approved_review_is_the_one_writer_of_opportunities` |
| H04 | Evidenced | `test_slice5_step3::test_mandatory_6_a_second_offers_match_is_refused_while_one_is_open`, `test_slice5_step3::test_mandatory_6_an_open_opportunity_on_an_alias_blocks_its_canonical`, `test_slice5_step3::test_mandatory_6_two_concurrent_approvals_of_one_pair_make_one_opportunity` |
| H05 | Evidenced | `test_slice5_step5::test_b03_h05_a_share_after_a_revocation_is_refused_and_changes_nothing` |

### I and J. Diagnostic and tasks; communication

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| I01 | Evidenced | `test_slice6_step5::test_mandatory_1_over_http_the_document_task_outranks_the_new_location` |
| I02 | Evidenced | `test_slice6_step2::test_a_completion_appends_its_event_and_marks_the_task_done`, `test_slice6_step2::test_i02_a_failure_between_the_two_writes_leaves_neither` |
| I03 | Evidenced | `test_slice6_step5::test_i03_a_scenario_changes_no_request_and_an_explicit_criterion_does` |
| J01 | Evidenced | `test_slice7_step5::test_mandatory_1_the_same_envelope_twice_makes_one_event_one_message_one_interaction` |
| J02 | Evidenced | `test_slice7_step5::test_mandatory_2_staff_first_then_the_webhook_into_another_thread_writes_nothing`, `test_slice7_step5::test_mandatory_2_the_webhook_first_then_staff_into_another_thread_is_409` |
| J03 | **Partial** | Consent: `test_slice7_step5::test_j03_content_reaches_the_timeline_only_under_the_consent`. **Retention: no source defines its rules** (OQ7-1) |

### K. Security, API boundaries

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| K01 | Evidenced | `test_slice1_http::test_customer_cannot_read_a_party_internally` |
| K02 | Evidenced | `test_authorization_integration::test_customer_cannot_read_another_customers_request`. Delegation is not implemented (RFC-001, decision 4) |
| K03 | Evidenced | `test_slice3_public::test_no_field_below_the_r9_2_floor_is_rendered`, `test_dto_boundaries::test_dto_field_sets_are_exactly_the_allow_list` |
| K04 | **Test gap** | Some fields on some PATCH routes: `test_slice1_http::test_patch_rejects_an_undeclared_field`, `test_slice3_offers::test_patch_cannot_change_what_the_contract_does_not_declare`. **`consent_id` is sent by no test, and none of the named fields to the request's PATCH.** Probe: the four named fields and an invented one, on all four PATCH routes, are each `422` and change nothing |
| K05 | **Test gap** | The mechanism is one shared piece of code with its own tests, `test_idempotency::test_same_key_same_payload_replays_the_result`. Of the 41 operations that take a key, tests show both halves over HTTP for **19**. See §2.2 |
| K06 | Evidenced, **test environment only** | `K06_EVIDENCE.md`. The same proof on the deployed server is a condition before any deployment |

### 2.1 F05, not met

The scenario: on Sep 20 the owner says the property was sold on Sep 5; `recorded_at` and
`valid_from` must keep the two apart. M-15 of the Developer Reference Spec v0.1 (line 723) says
the same, and its §7 (line 210) gives the example: `valid_from` of `UNAVAILABLE` = Sep 5.

- **A property's availability cannot carry the date it changed.** The command that records it,
  `POST /properties/{property_id}/reconfirm`, has no `valid_from` in the contract, and refuses
  one with `422`. The claim it writes has `valid_from` empty. "Sold on Sep 5" can only be put in
  the free-text note.
- `POST /claims` accepts `valid_from`, but only for a registered attribute, and
  `current_availability` is not one of the eight: refused with `422`.
- For a registered attribute (`ROOMS` was tried) `recorded_at` and `valid_from` are both kept
  and differ. No test asserts that either.

Closing it needs a decision on the contract, because the frozen contract gives the date no
place. No earlier gate record names this gap.

### 2.2 K05, the 22 operations not shown in full over HTTP

Measured by recording every request the whole suite sends through its HTTP client. Tests that
call a service directly are not counted.

- **Replay shown, the `409` for a changed body not shown (5):** `POST /external-leads`,
  `/identity/candidates/{candidate_id}/review`, `/offers/{offer_id}/state`,
  `/properties/{property_id}/relations`, `/ai-proposals/{proposal_id}/decision`.
- **Neither shown (17):** `POST /parties/{party_id}/consents`,
  `/parties/{party_id}/contact-points/phone`, `/consents/bindings`,
  `/consents/{consent_id}/revoke`, `/requests/{request_id}/state`,
  `/requests/{request_id}/reconfirm`, `/properties`, `/properties/{property_id}/reconfirm`,
  `/properties/{property_id}/relations/{relation_id}/end`, `/offers/{offer_id}/sources`,
  `/offers/{offer_id}/reconfirm`, `/observations`, `/claims`,
  `/claims/{claim_id}/verification-events`, `/resolutions`, `/identity/candidates/generate`,
  `/records/claim`.

Probe, on all 22: the same call again gave the same answer and added no row to any table, and a
changed body gave `409 IDEMPOTENCY_KEY_CONFLICT`.

---

## 3. The suite has never run in CI

The frozen Developer Handoff Master v1.0.3 (§16, the first successful milestone, line 472) asks
that the red-team tests of the finished slices pass **in CI**. They do not run there.

- The workflow "PostgreSQL Execution Gate" has 352 recorded runs. **Five succeeded, all on
  2026-09-18**, before the job that runs the suite existed.
- **Since `d9e65b7` (2026-09-19) no run has succeeded**: up to and including `9ab72df`, 345
  failed at the step "Install client tooling" and one was cancelled. The job that runs the
  suite, `authorization`, waits for the job with that step and has been skipped every time.
- **Causes read in the logs:** the first job uses Python 3.11, and `pyproject.toml` requires
  3.12 or later. On the newer runner image the package `postgresql-client-16` is also not
  found, and that now stops it first. Logs of the September runs have expired, so their cause
  is inferred from the files.
- **Expected next, not observed:** the checkout is shallow, and part of the suite needs the full
  git history (`ENVIRONMENT_NOTES.md`, EN-03). Others may appear once these are fixed.

**Records this corrects:** `GATE_RUN_REPORT.md` ("CI runs the identical script … on every push",
and its preflight rows marked "Done") and `SLICE_0_CLOSURE_PACK.md` §2 were written about the
runs of 2026-09-18. `README.md`'s line on `.github/workflows/` describes what the workflow is
meant to do. None describes the present state, and no closure record said that CI was failing.
Every result reported since is from local runs.

---

## 4. Also found, outside the 49 scenarios

`POST /parties/{party_id}/consents` and `POST /parties/{party_id}/contact-points/phone` answer
**`500 INTERNAL_ERROR`** when staff name a party that does not exist. The contract declares
`404`. Nothing is written and the answer reveals no internals. It is a defect, not repaired here.
Of the operations probed that name a record in their path, only these two did so. Identifiers
inside bodies were not examined.

---

## 5. What would close each gap, in the order recommended

| | Gap | What closes it | Whose decision |
|---|---|---|---|
| 1 | CI (§3) | Repair the workflow, then see the whole suite pass there | The user approves the change |
| 2 | D01, D03, E01, E03, K04, K05 | Write the missing tests. No behaviour is expected to change | The user approves the work |
| 3 | The two `500` answers (§4) | A test that fails first, then the repair to `404` | The user approves the work |
| 4 | F05 | Decide where the date of an availability change is recorded: a contract addition, then code and a test | **The user** |
| 5 | A03 (property), C01 (RENT), C02, D05, J03 | Build each one, or record it as outside the first release. **The gate's text has no exception for A–H**, so leaving one out changes the gate itself | **The user** |

Beyond this gate and unchanged by it: R-1 is UNMET; K06 must be proved again on the deployed
server; OQ8-1 and Q10-5 are open. No real event, deployment or secret is allowed by this
document.
