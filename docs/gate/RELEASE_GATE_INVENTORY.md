# Core Release Gate — Inventory of the 49 red-team scenarios

**Status: an inventory, not a release authorization.** It was made by the same party that wrote
the code and the tests, and **has not been independently reviewed**. On the user's «نعم» ("yes") of 2026-12-27, to a proposal for an
inventory that changes no code and is not a release authorization.

**Revision 2, 2026-12-28.** On the user's «واصل» ("continue") to three named repairs: the
workflow on GitHub, the missing tests of six scenarios, and the `500` for a party that does not
exist. All three are done (§3, §2, §4). No verdict changed without a test.

**Revision 3, 2026-12-28.** On the user's «موافق» ("agreed") to two named items: an optional
field for the date a property's availability changed (F05, §2.1), and the fields that still
answered `500` (§4). F05 is now evidenced.

**Revision 4, 2026-12-29.** On the user's approval of `C02_A03_PLAN.md`: the conversion of an
interest to a request (C02), and the entry of a property after consent (A03). Both are now
evidenced, with the limits of §2.2.

**Revision 5, 2026-12-30.** On the user's approval of `D05_PLAN.md`: a POTENTIAL property is
evaluated on its owner's recorded willingness, with no offer (D05). It is now evidenced, and G03's
alternative with it, with the limits of §2.3.

**Revision 6, 2026-12-30.** On the user's approval of `J03_PLAN.md`: the content of archived
messages is kept for one year, hidden at once when its consent is revoked, and erased (J03). It is
now evidenced in the test environment only; **the legal review that the scenario names has not been
done** (§2.4).

**Revision 7, 2026-12-31.** On the user's approval of `C01_PLAN.md`: rent is outside the first
release. C01's rent half is **an exception by the user's decision, not a proof** (§2.5).

**Revision 8, 2026-12-31.** On the user's decision of OQ8-1 and Q10-5: a captured post leaves its link,
kind and date alone before its author's consent (`docs/contract/CORRECTION-013-lead-capture-fields.md`),
and the pilot has a rule (`PILOT_RULE.md`). **No verdict changed.**

**Revision 9, 2026-12-31.** On the user's «موافق» ("agreed"): the answers to the comparison's two
questions are kept beside the purchase request and counted in the pilot report (`PILOT_RULE.md` §5).
**No verdict changed.**

**Result: the Core Release Gate is met for SALE in the test environment, with one recorded
exception: C01's rent half, which is not built.** Of the 37 scenarios A–H, 36 are evidenced in full
and 1 is excepted. All 6 K scenarios are evidenced, K06 in the test environment only. All 6 I and J
scenarios are evidenced, J03 in the test environment only and without its legal review. The sentence
is never to be shortened to "the gate is met". It is **not a release authorization**: §5 lists what
remains before one.

**The gate's text** (`docs/handoff/07_QA_ACCEPTANCE/RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`): "The
implementation may pass Core Release Gate only when all A–H scenarios pass and all critical K
scenarios pass. I/J may be deferred only until their slices are implemented". **It has no exception
for A–H.** Judging the first release on SALE changes how it is applied, by the product owner's
decision; the frozen file is not edited. No frozen document
says which K scenarios are "critical"; **all six are treated as critical here**. Slices 6 and 7
are implemented, so I and J are no longer deferrable and are counted too.

---

## 1. How it was made, and its limits

- **What counts as evidence:** a test that passed in the bound run, at `b04a935`, 6454 passed
  (`evidence/junit-run.xml`, `evidence/TEST-RUN-PROVENANCE.txt`). Every test named below was
  looked up in that file by a script and is recorded there as passed. That a test asserts its
  clause was judged by reading.
- **Verdicts.** *Evidenced*: a test asserts each clause. *Partial*: a clause is not built,
  by a recorded deferral or an open question; no scenario is in this state since revision 7.
  *Excepted*: a clause is not built, and the user has decided that the first release is judged
  without it. *Not met*: the behaviour is missing; no scenario is in this state since revision 3.
- **A probe is not evidence.** The probes named below ran once, on a development database.
  They are not in the repository, and nobody can repeat them from it.
- The bound run is local, on one machine; GitHub ran the same suite (§3). K06 is
  proved in the test environment only.

| Group | Scenarios | Evidenced | Excepted | Partial | Not met |
|---|---|---|---|---|---|
| A–H | 37 | 36 | 1 | 0 | 0 |
| I, J | 6 | 6 | 0 | 0 | 0 |
| K | 6 | 6 | 0 | 0 | 0 |
| **All** | **49** | **48** | **1** | **0** | **0** |

The 59 deliberate faults of `db/dev/mutate_red_team_gate.py` (`evidence/RED-TEAM-GATE-MUTATIONS.txt`,
at `fe15861`) are each refused by the test they name. So are the 31 of
`db/dev/mutate_correction_012.py` (`evidence/CORRECTION-012-MUTATIONS.txt`, at `69a0223`).

---

## 2. Scenario by scenario

A test is written `file::test`, under `tests/`, without `.py`.

### A. Party, contact, account

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| A01 | Evidenced | `test_slice1_mandatory::test_one_phone_can_reach_two_parties_without_merging`, `test_slice1_mandatory::test_reusing_a_contact_point_does_not_transfer_its_verified_control` |
| A02 | Evidenced | `test_slice1_mandatory::test_verify_phone_control_creates_no_account` |
| A03 | Evidenced | Request half: `test_slice8_step5::test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account`. Property half: `test_a03_property_conversion::test_a_property_is_entered_after_consent_and_no_account_is_made`, `test_a03_property_conversion::test_no_property_before_consent_nor_after_the_end`, `test_a03_property_conversion::test_without_the_partys_current_grant_no_property_is_entered`. See §2.2 |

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
| C01 | **Exception by the user's decision; the rent half not built** | BUY, evidenced: `test_slice4_step8::test_a_buy_request_never_evaluates_a_rent_offer`, `test_slice4_step3::test_a_request_evaluates_only_offers_of_its_transaction_type`. **RENT:** a run is refused, so no rent request evaluates anything: `test_slice4_step7::test_a_rent_request_is_refused`. The database refuses the mix both ways: `test_slice4_step3::test_the_schema_refuses_a_buy_match_on_a_rent_offer`, `test_slice4_step3::test_the_schema_refuses_a_rent_match_on_a_sale_offer`. See §2.5 |
| C02 | Evidenced | An interest makes no request: `test_c02_interest_conversion::test_expressing_an_interest_still_makes_no_request`. Converted on request to a new one or to one the party has: `test_c02_interest_conversion::test_a_customer_converts_their_interest_to_a_new_request`, `test_c02_interest_conversion::test_a_customer_links_their_interest_to_a_request_they_have`, `test_c02_interest_conversion::test_only_the_explicit_operation_writes_a_conversion`. See §2.2 |
| C03 | Evidenced | `test_slice4_step8::test_a_required_unknown_is_need_more_information_never_pass_or_fail` |
| C04 | Evidenced | `test_slice4_step8::test_c04_changing_criteria_makes_a_new_match_and_keeps_the_old` |
| C05 | Evidenced | `test_slice8_step5::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id` |

### D. Property, offer

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| D01 | Evidenced | `test_slice3_offers::test_owner_sale_broker_sale_and_rent_coexist_on_one_property`, `test_red_team_gate::test_d01_a_change_to_one_offer_leaves_the_others_untouched` |
| D02 | Evidenced | `test_slice4_step8::test_seller_expectation_can_pass_price_and_is_never_exposed`, `test_slice5_step4::test_no_private_value_reaches_the_customer_at_any_scope`, `test_slice3_public::test_seller_expectation_never_appears_in_the_public_list` |
| D03 | Evidenced | `test_red_team_gate::test_d03_each_reconfirmation_moves_its_own_clock_only`, in both directions |
| D04 | Evidenced | `test_slice3_public::test_d04_a_public_property_whose_offers_are_all_withdrawn_is_absent` |
| D05 | Evidenced | Only if a context exists: `test_d05_evaluation::test_without_a_statement_it_is_not_evaluated`, `test_d05_evaluation::test_a_willing_owner_is_evaluated_with_no_offer_against_the_exact_statement`, `test_d05_evaluation::test_a_refusal_in_force_stops_it_even_beside_a_willing_party`. Structured: `test_d05_willingness::test_a_statement_is_recorded_whole`, `test_migration_0013_willingness_statements::test_a_statement_cannot_be_rewritten`. Re-confirmation: `test_d05_evaluation::test_willingness_is_fresh_for_the_window_of_an_offers_terms`, `test_d05_opportunity::test_a_fact_changed_since_the_run_refuses_the_approval`. Permission: `test_d05_evaluation::test_without_a_current_consent_it_is_not_eligible`, `test_d05_evaluation::test_another_partys_consent_does_not_count`. See §2.3 |

### E. Property identity

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| E01 | Evidenced | `test_slice3_identity::test_e01_confirming_same_deletes_and_rewrites_nothing`, `test_red_team_gate::test_e01_confirming_same_keeps_every_source_offer_and_claim_as_it_was` |
| E02 | Evidenced | `test_slice4_step8::test_an_alias_is_never_a_candidate`, `test_slice4_step8::test_the_schema_refuses_a_match_on_an_alias` |
| E03 | Evidenced | `test_red_team_gate::test_e03_units_that_share_images_confirmed_distinct_get_no_alias` |
| E04 | Evidenced | `test_slice5_step6::test_e04_consolidation_with_two_real_open_opportunities_surfaces_work_and_closes_none` |

### F. Truth, evidence

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| F01 | Evidenced | `test_slice3_truth::test_a_claim_cannot_be_created_already_verified`, `test_slice3_truth::test_a_claim_is_born_declared` |
| F02 | Evidenced | `test_slice3_truth::test_only_a_confirmed_verification_event_raises_the_level`, `test_slice3_truth::test_a_non_confirmed_outcome_records_the_event_and_changes_nothing` |
| F03 | Evidenced | `test_slice3_truth::test_a_resolution_cannot_cite_a_claim_about_another_subject` |
| F04 | Evidenced | `test_slice3_truth::test_a_resolution_cannot_cite_a_claim_about_another_attribute` |
| F05 | Evidenced | `test_correction_012::test_f05_the_date_of_the_sale_is_kept_apart_from_the_date_it_was_recorded`. See §2.1 |

### G. Matching

| # | Verdict | Evidence |
|---|---|---|
| G01 | Evidenced | `test_slice4_step8::test_a_hard_fail_is_rejected_whatever_the_soft_score` |
| G02 | Evidenced | `test_slice4_step8::test_negotiable_above_max_is_unknown_not_pass` |
| G03 | Evidenced | The offer: `test_slice4_step8::test_g03_each_match_names_its_evaluated_offer_and_version`. The potential commercial snapshot: `test_d05_evaluation::test_a_willing_owner_is_evaluated_with_no_offer_against_the_exact_statement` |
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
| J03 | Evidenced, **in the test environment only; the legal review has not been done** | Consent: `test_slice7_step5::test_j03_content_reaches_the_timeline_only_under_the_consent`, `test_j03_reading::test_a_revocation_hides_the_content_from_both_readers_at_once`, `test_j03_reading::test_a_new_consent_does_not_bring_back_what_a_revoked_one_covered`. Retention: `test_j03_reading::test_the_period_ends_the_reading_in_both`, `test_j03_erasure::test_it_erases_what_is_past_its_period_and_nothing_a_second_younger`, `test_j03_erasure::test_it_erases_what_a_revoked_consent_covered_and_not_what_another_covers`, `test_j03_erasure::test_the_content_and_its_digest_are_nowhere_afterwards`. See §2.4 |

### K. Security, API boundaries

| # | Verdict | Evidence, and what is missing |
|---|---|---|
| K01 | Evidenced | `test_slice1_http::test_customer_cannot_read_a_party_internally` |
| K02 | Evidenced | `test_authorization_integration::test_customer_cannot_read_another_customers_request`. Delegation is not implemented (RFC-001, decision 4) |
| K03 | Evidenced | `test_slice3_public::test_no_field_below_the_r9_2_floor_is_rendered`, `test_dto_boundaries::test_dto_field_sets_are_exactly_the_allow_list` |
| K04 | Evidenced | `test_red_team_gate::test_k04_a_generic_patch_refuses_the_field_and_changes_nothing`, the named fields on the four PATCH routes; `test_red_team_gate::test_k04_the_contract_has_no_other_patch` |
| K05 | Evidenced | All 42 operations that take a key, over HTTP. 22 in `test_red_team_gate::test_k05_the_key_replays_its_body_and_refuses_another`, the other 20 in the tests that `test_red_team_gate::test_k05_no_keyed_operation_is_left_out` lists; it fails if the contract gains one |
| K06 | Evidenced, **test environment only** | `K06_EVIDENCE.md`. The same proof on the deployed server is a condition before any deployment |

### 2.1 F05, closed on 2026-12-28

The scenario: on Sep 20 the owner says the property was sold on Sep 5; `recorded_at` and
`valid_from` must keep the two apart. M-15 of the Developer Reference Spec v0.1 (line 723) says
the same, and its §7 (line 210) gives the example: `valid_from` of `UNAVAILABLE` = Sep 5.

- **It was not met until revision 3.** `POST /properties/{property_id}/reconfirm` had no field
  for the date, in the frozen contract or in the code, and refused one.
- **What closed it:** the user's approval of an optional field, added as CORRECTION-012
  (`docs/contract/CORRECTION-012-availability-valid-from.md`). The frozen package is unchanged.
  The field's name, `valid_from`, and its bounds are our reading, not independently reviewed.
- **What is kept:** the date of the sale in `valid_from` of the availability's claim; the date
  TURAB was told in its `recorded_at`; the date of the confirmation on the property.
- **What it does not do:** no operation returns this history, which is read in the database; and
  a caller who gives no date gets none supposed.

### 2.2 A03 and C02, closed on 2026-12-29, and what they do not cover

- **A03.** A lead of kind PROPERTY, whose party gave a current consent for assisted entry, becomes
  one property and the party's relation to it. The operator states the relation; TURAB infers
  none. No account is made. The property has no offer, so it is neither listed nor matched.
- **A03's limit, kept on the user's decision (QA-1 (a)):** `POST /properties` and
  `POST /requests` still let staff enter an assisted record directly, and **they check no consent**.
  On that path, recording the consent rests on the staff, not on the system.
- **C02.** One operation, `POST /interests/{interest_id}/convert-to-request`, makes a new request or
  links one the party has. The customer may ask for it, and so may staff who name the party's
  current consent (QC-1 (a)). Nothing of the property is copied into the request.
- The operation, the payload's fields and the error codes are our reading, not independently
  reviewed. The frozen package is unchanged.
- The deliberate faults: `evidence/C02-A03-MUTATIONS.txt`, its first run's survivors included.

### 2.3 D05, closed on 2026-12-30, and what it does not cover

- **What is recorded:** staff write down what a party with a relation in force said: willing or
  not, the price they expect, whether it can be discussed, how far it may be shared, and when. A
  statement is never changed; a later one takes its place. It is asked for by
  `POST /properties/{property_id}/willingness-statements`.
- **What it allows:** a POTENTIAL property that never had an offer is evaluated for SALE, with no
  offer id, against that exact statement. A refusal in force stops it, even beside a willing party.
- **The gates:** a statement older than an offer's terms may be asks for the owner to be contacted;
  without the same party's current consent the match is not eligible. Both are read again at
  approval and at sharing.
- **What it does not cover, as the approved plan says (§7).** A property that ever had an offer is
  not evaluated on a statement. The system contacts nobody. A POTENTIAL property without a statement
  raises no task. **Whether the staff wrote down what was really said cannot be checked by the
  system.** Semantic suggestions keep to offers. How long statements are kept is J03's question.
- The operations, the fields and the thresholds are the approved plan's, not independently
  reviewed. The frozen package is unchanged.
- The deliberate faults, 70 of them, each refused by a test: `evidence/D05-MUTATIONS.txt`, its first
  run's two survivors included.

### 2.4 J03, closed on 2026-12-30, and what it does not cover

- **The scenario's words:** "Communication archive behavior respects relevant consent policy and
  retention rules defined for pilot/legal review."
- **The rule** (`retention-0.1.0`): content is kept one year from the time TURAB stored it. Each
  message records the consent it was stored under. When that consent is revoked the content is hidden
  at once and erased within ten days. The message stays, with the reason and the time.
- **Who erases:** an operator, with `db/ops/erase_archived_content.py`, every day. The application
  cannot. `--check` fails when something is late. **Nothing runs it by itself:** no deployment exists.
- **One year is our reading, by analogy, and the user's decision. No legal text we read says it of
  messages.** Four questions wait for a lawyer (`J03_PLAN.md` §5), and must be answered before
  the first real message.
- **What it does not cover** (`J03_PLAN.md` §7): WhatsApp's own copy, backups, PostgreSQL's log of
  changes and the raw disk; a hold for a dispute; a person's request to erase everything about them;
  names, numbers and notes. Of a captured post only the link is kept since revision 8 (OQ8-1).
- The deliberate faults, 56 of them, each refused by a test: `evidence/J03-MUTATIONS.txt`, its first
  run's six survivors included.

### 2.5 C01, excepted on 2026-12-31, and what that means

- **The scenario:** "BUY request can evaluate SALE offers only. RENT request can evaluate RENT offers
  only." The first sentence is evidenced. The second is not: a rent request evaluates nothing.
- **The ground:** the Foundation Baseline v1.0, §6.1, the highest authority on what the product
  covers, puts sale and purchase first and defers rent until a strong experimental reason appears.
  Its decision log calls that a preliminary direction, so the user decided (`C01_PLAN.md`, §5).
- **What changed in the code:** a rent offer is no longer published. Its price had been shown with
  nothing saying per month or per year. A property offered only for rent is absent from the public
  list, and an interest in it answers as for an absent one. Tests:
  `test_slice3_public::test_a_rent_offer_is_not_published`,
  `test_slice3_public::test_a_property_offered_only_for_rent_is_absent_from_the_public_list`,
  `test_slice8_step4::test_an_ineligible_property_answers_exactly_as_an_absent_one`.
- **What stays:** rent requests and offers are recorded, so D01 stands. **Whoever has a rent request
  recorded must be told that rent is not served yet.** No screen says it; until one does, the staff
  member who records it must.
- **Reopening rent** is a new decision of the user. The figure to look at is how many rent requests
  were recorded beside the purchase requests.
- The deliberate faults, 47 of them, each refused by a test: `evidence/C01-MUTATIONS.txt`.

---

## 3. The suite on GitHub

The frozen Developer Handoff Master v1.0.3 (§16, the first successful milestone, line 472) asks
that the red-team tests of the finished slices pass **in CI**.

- **From `d9e65b7` (2026-09-19) to `f265834` no run succeeded**, and the job that runs the suite
  had never run. No closure record said so. The causes and the repair are in
  `ENVIRONMENT_NOTES.md`, EN-04.
- **The repaired workflow ran the suite there: 5940 of 5940 passed** at `303b04c` (run
  52299937203, 2026-12-28), the same number as the bound run. That run's last step then failed,
  because the committed authorization matrix still held the previous counts; the commit that
  adds this line updates it. The first attempt, at `fe15861`, passed 5934 of 5938 and showed two
  faults, repaired in `303b04c` (EN-04).
- **Revision 3's code passed there too: 5991 of 5991** at `fc76fc8` (run 52363093689,
  2026-12-28), the same number as the bound run. Its last step failed for the same reason, and
  the commit that adds this line updates the matrix.
- **Revision 4's code passed there too: 6134 of 6134** at `0432eb6` (run 52596899794,
  2026-12-29), the same number as the bound run. Its last step failed for the same reason, and
  the commit that adds this line updates the matrix.
- **Revision 5's code passed there too: 6290 of 6290** at `f4c788e` (run 52658652056,
  2026-12-30), the same number as the bound run. Its last step failed for the same reason, and
  the commit that adds this line updates the matrix.
- **Revision 6's code passed there too: 6367 of 6367** at `bb21415` (run 52762113870,
  2026-12-30), the same number as the bound run. Every step passed, the matrix's included.
- **Revision 7's code passed there too: 6374 of 6374** at `41579a1` (run 52929573325,
  2026-12-31), the same number as the bound run. Its last step failed, because the committed
  matrix still held the previous counts; the commit that adds this line updates it.
- **Revision 8's code passed there too: 6402 of 6402** at `389bb38` (run 53010943696,
  2026-12-31), the same number as the bound run. Its last step failed for the same reason, and
  the commit that adds this line updates the matrix.
- **Revision 9's code passed there too: 6454 of 6454** at `b04a935` (run 53023798728,
  2026-12-31), the same number as the bound run. Its last step failed for the same reason, and
  the commit that adds this line updates the matrix.
- The project fixes no package version, so a later run of the same commit can meet newer
  packages.

---

## 4. Also found, outside the 49 scenarios

- **Repaired:** a command naming a party that does not exist answered `500 INTERNAL_ERROR`. The
  two routes that name it in the path, `POST /parties/{party_id}/consents` and
  `POST /parties/{party_id}/contact-points/phone`, answer the contract's `404`. `POST /requests`,
  which names it in the body, answers `422`, as an offer's `party_id` does. Tests:
  `test_missing_party_404::test_staff_get_404_and_nothing_is_written`,
  `test_missing_party_404::test_a_request_for_a_party_that_does_not_exist_is_422_and_writes_nothing`.
- **Repaired in revision 3:** five fields naming a record that does not exist answered `500` too.
  `primary_location_id` in `POST /requests`, `PATCH /requests/{request_id}` and
  `POST /external-leads/{lead_id}/convert` answers `422 VALIDATION_FAILED`, as a property's
  location does. `evidence_observation_id` in `POST /parties/{party_id}/consents` and
  `POST /consents/{consent_id}/revoke` answers `422 EVIDENCE_OBSERVATION_NOT_FOUND`, as a task's
  completion does. Tests: `tests/test_missing_reference_422.py`. The conversion was missed by
  the probe behind revision 2, which did not read a payload declared under a condition.
- **No `500` was left by the probe repeated in revision 3**, over the identifiers of the POST and
  PATCH bodies, nested payloads included. It reaches only the calls the tests make, and is not
  in the repository.

---

## 5. What would close each gap, in the order recommended

| | Gap | What closes it | Whose decision |
|---|---|---|---|
| 1 | J03's legal review | The four questions of `J03_PLAN.md` §5, answered before the first real message | **A lawyer**, asked by the user |

C01's rent half is not in this list: it is excepted, and only a new decision of the user reopens it.

Beyond this gate and unchanged by it: R-1 is UNMET; K06 must be proved again on the deployed
server. OQ8-1 and Q10-5 were decided on 2026-12-31; whether a post's link may be kept waits for the
lawyer. No real event, deployment or secret is allowed by this
document.
