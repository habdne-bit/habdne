# Slice 9 — closure evidence

**Generated** by `db/gate/slice9_evidence.py` from `docs/gate/evidence/junit-run.xml`. **Do not edit.**

> Slice 9, AI Assistance / Advanced Identity Signals. **Not a STOP GATE.** **No language model is connected.** **R-1 is UNMET: no real event may be received.** **K06 UNPROVEN.** **SALE only.** The limits of §6 are never PASS. **Not a release authorization.**

- The JUnit run is recorded at commit `297616302397951576d11dbc4e36455435d620d0`, source fingerprint `1df806c5b7c1d7b54262cef494a5f63e6dbae5a97d8709732eb9a7076f8fe4c9`, report sha256 `249c4d666287eb5e0a79c545e78caee2f1778b55c5ccc9679d7618fb0b2775ef` (`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`, which names the server too).
- Counted in the report: 5442 test cases, 0 failures, 0 errors, 0 skipped (none is accepted).
- Binding (`db/gate/run_binding.py`): the report's digest and counts are the recorded ones, and the current tree's source fingerprint is the run's and the gate run's.
- Tests are named `module::name`.
- These are our runs. Nobody else has re-run them, and no step of Slice 9 has been independently reviewed.

## 1. The allowed scope (plan §3)

| Slices document's wording | Test | Status |
|---|---|---|
| extract proposed structured fields from Arabic/French/Algerian text | `test_slice9_step1::test_attribute_is_read` | PASS |
| extract proposed structured fields from Arabic/French/Algerian text | `test_slice9_step1::test_area_is_read_with_its_unit_and_its_basis` | PASS |
| extract proposed structured fields from Arabic/French/Algerian text | `test_slice9_step1::test_a_whole_advertisement` | PASS |
| extract proposed structured fields from Arabic/French/Algerian text | `test_slice9_step5::test_the_state_of_construction_is_read` | PASS |
| extract proposed structured fields from Arabic/French/Algerian text | `test_slice9_step5::test_what_does_not_say_the_buildings_state_proposes_none` | PASS |
| extract proposed structured fields from Arabic/French/Algerian text | `test_slice9_step2::test_propose_answers_every_proposal_in_the_addendums_shape` | PASS |
| normalize local expressions and prices | `test_slice9_step1::test_price_with_its_unit_is_read_in_dinars` | PASS |
| normalize local expressions and prices | `test_slice9_step1::test_price_without_its_unit_is_ambiguous` | PASS |
| normalize local expressions and prices | `test_slice9_step1::test_f3_is_three_rooms_and_says_nothing_of_bedrooms` | PASS |
| propose location mapping | `test_slice9_step1::test_location_is_mapped_to_one_existing_place` | PASS |
| propose location mapping | `test_slice9_step1::test_location_the_bare_name_tililane_is_never_settled_by_the_parser` | PASS |
| propose location mapping | `test_slice9_step1::test_propose_leaves_out_an_inactive_location_and_an_unconfirmed_alias` | PASS |
| propose semantic candidate discovery | `test_slice9_step6::test_a_concept_is_read_in_arabic_dialect_and_french` | PASS |
| propose semantic candidate discovery | `test_slice9_step6::test_a_property_is_found_by_what_its_words_mean` | PASS |
| propose semantic candidate discovery | `test_slice9_step6::test_a_property_that_fails_a_required_criterion_never_appears` | PASS |
| propose semantic candidate discovery | `test_slice9_step6::test_only_the_words_behind_an_active_claim_speak_for_the_property` | PASS |
| propose semantic candidate discovery | `test_slice9_step6::test_discovery_is_recorded_once_and_writes_nothing` | PASS |
| propose property-identity candidates | `test_slice9_step3::test_a_verified_phone_shared_by_two_offerers_is_strong` | PASS |
| propose property-identity candidates | `test_slice9_step3::test_the_same_number_of_floors_is_medium_and_another_is_no_contradiction` | PASS |
| propose property-identity candidates | `test_slice9_step3::test_two_confirmed_floors_that_differ_are_a_contradiction` | PASS |
| propose property-identity candidates | `test_slice9_step5::test_several_identical_images_are_strong_evidence_and_one_is_none` | PASS |
| propose property-identity candidates | `test_slice9_step5::test_an_omitted_version_is_the_new_default` | PASS |
| propose property-identity candidates | `test_slice9_step3::test_the_first_version_answers_as_before_whatever_the_new_one_would_see` | PASS |
| summarize calls/messages | `test_slice9_step6::test_a_thread_is_counted_and_dated` | PASS |
| summarize calls/messages | `test_slice9_step6::test_the_facts_and_topics_of_archived_messages_and_of_calls` | PASS |
| summarize calls/messages | `test_slice9_step6::test_what_the_opportunitys_commands_record_is_on_its_buyers_thread_only` | PASS |
| summarize calls/messages | `test_slice9_step6::test_no_body_is_read_without_a_consent_in_force_now` | PASS |
| verbalize deterministic explanation | `test_slice9_step2::test_the_narrative_has_one_line_for_the_verdict_and_each_criterion_and_reason` | PASS |
| verbalize deterministic explanation | `test_slice9_step2::test_a_real_match_is_narrated_without_a_number` | PASS |
| flag contradictions/missing information | `test_slice9_step2::test_a_bare_property_misses_the_four` | PASS |
| flag contradictions/missing information | `test_slice9_step2::test_two_claims_that_differ_are_flagged_once_for_their_attribute` | PASS |
| flag contradictions/missing information | `test_slice9_step2::test_m14_three_rejections_in_one_place_are_flagged_and_the_request_unchanged` | PASS |

## 2. The prohibitions (plan §3)

| Prohibited | Test | Status |
|---|---|---|
| creating Opportunity autonomously | `test_slice9_step1::test_propose_stores_the_trace_of_the_frozen_list` | PASS |
| creating Opportunity autonomously | `test_slice9_step1::test_approving_anything_else_changes_nothing_but_the_record` | PASS |
| creating Opportunity autonomously | `test_slice9_step2::test_propose_changes_no_other_table_but_the_key` | PASS |
| changing REQUEST criteria silently | `test_slice9_step1::test_approving_anything_else_changes_nothing_but_the_record` | PASS |
| changing REQUEST criteria silently | `test_slice9_step2::test_m14_three_rejections_in_one_place_are_flagged_and_the_request_unchanged` | PASS |
| declaring legal verification | `test_slice9_step1::test_approving_an_attribute_writes_one_declared_claim_with_its_trace` | PASS |
| declaring legal verification | `test_slice9_step2::test_an_approved_attribute_becomes_one_declared_claim` | PASS |
| merging properties autonomously | `test_slice9_step3::test_v3_proposes_and_a_reviewer_still_decides` | PASS |
| merging properties autonomously | `test_slice3_identity::test_generation_only_ever_writes_pending_review` | PASS |
| exposing private commercial facts | `test_slice9_step2::test_the_narrative_does_not_tell_a_private_expectation_from_a_public_price` | PASS |
| exposing private commercial facts | `test_slice9_step6::test_no_word_of_either_side_is_answered` | PASS |
| exposing private commercial facts | `test_slice9_step6::test_no_stored_word_is_quoted_and_nothing_is_written` | PASS |
| exposing private commercial facts | `test_slice9_step6::test_who_may_not_read_and_an_unknown_id` | PASS |
| exposing private commercial facts | `test_slice9_step2::test_propose_answers_no_word_of_the_text` | PASS |
| exposing private commercial facts | `test_slice9_step2::test_a_role_outside_the_contract_is_refused_before_any_object_is_read` | PASS |
| sending sensitive communications without approved workflow | `test_slice9_step1::test_the_module_opens_nothing` | PASS |
| sending sensitive communications without approved workflow | `test_slice9_step6::test_the_layer_itself_opens_nothing` | PASS |
| sending sensitive communications without approved workflow | `test_slice9_step6::test_a_summary_never_goes_to_a_provider` | PASS |

## 3. The data to retain

| Item | Kept in |
|---|---|
| model/provider/version | `ai_proposals.provider`, `.model`, `.model_version` |
| parser/prompt version | `ai_proposals.parser_version`: the rules' version, and before it the prompt's when a provider read the text |
| source observation | `ai_proposals.observation_id` |
| extraction confidence | `ai_proposals.extraction_confidence` |
| proposal | `ai_proposals.value`, `.candidates` |
| human confirmation/correction/rejection | `ai_proposal_decisions` |
| final outcome where applicable | `ai_proposal_decisions.claim_id` |

Held by: `test_slice9_step1::test_propose_stores_the_trace_of_the_frozen_list` PASS; `test_slice9_step1::test_approving_an_attribute_writes_one_declared_claim_with_its_trace` PASS; `test_slice9_step1::test_a_rejection_writes_no_claim` PASS; `test_slice9_step6::test_a_models_reading_is_stored_with_its_trace_and_its_place_in_the_text` PASS.

## 4. The other rules (plan §5)

| Rule | Test | Status |
|---|---|---|
| the switch: off, nothing is generated and a person's work goes on; the core answers alike on or off | `test_slice9_step2::test_only_the_exact_word_on_switches_on` | PASS |
| the switch: off, nothing is generated and a person's work goes on; the core answers alike on or off | `test_slice9_step2::test_off_the_four_that_generate_answer_503_and_write_nothing` | PASS |
| the switch: off, nothing is generated and a person's work goes on; the core answers alike on or off | `test_slice9_step2::test_off_a_person_still_reads_and_decides` | PASS |
| the switch: off, nothing is generated and a person's work goes on; the core answers alike on or off | `test_slice9_step2::test_the_core_answers_alike_with_the_assistance_off` | PASS |
| each operation's roles, and the separation of duties (INV-2) | `test_slice9_step2::test_the_policy_table_enforces_the_six_operations_with_their_roles` | PASS |
| each operation's roles, and the separation of duties (INV-2) | `test_slice9_step2::test_each_role_of_the_contract_is_answered` | PASS |
| each operation's roles, and the separation of duties (INV-2) | `test_slice9_step2::test_an_account_holding_both_roles_is_refused_on_a_command` | PASS |
| an id that names nothing: 403, recorded, never 404 | `test_slice9_step2::test_an_id_that_names_nothing_is_403_recorded_and_writes_nothing` | PASS |
| an id that names nothing: 403, recorded, never 404 | `test_slice9_step2::test_a_property_that_names_nothing_is_403_recorded` | PASS |
| an ambiguous proposal is never approved; a decision is final | `test_slice9_step1::test_an_ambiguous_proposal_cannot_be_approved_and_can_be_corrected` | PASS |
| an ambiguous proposal is never approved; a decision is final | `test_slice9_step1::test_a_decision_is_final` | PASS |
| an ambiguous proposal is never approved; a decision is final | `test_slice9_step2::test_a_decision_replays_with_its_key_and_is_final_without` | PASS |
| two people at once: one decision and one claim; one row for each field | `test_slice9_step1::test_two_people_deciding_at_once_leave_one_decision_and_one_claim` | PASS |
| two people at once: one decision and one claim; one row for each field | `test_slice9_step1::test_two_people_proposing_at_once_leave_one_row_each_field` | PASS |
| an image's digest is the server's, and the image is kept nowhere | `test_slice9_step5::test_an_images_digest_type_and_size_are_recorded` | PASS |
| an image's digest is the server's, and the image is kept nowhere | `test_slice9_step5::test_the_image_itself_is_kept_nowhere` | PASS |
| an image's digest is the server's, and the image is kept nowhere | `test_slice9_step5::test_what_is_no_image_is_422_and_writes_nothing` | PASS |
| an image's digest is the server's, and the image is kept nowhere | `test_slice9_step5::test_two_people_at_once_leave_one_image_and_one_evidence` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_no_provider_is_connected` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_any_other_name_is_503_and_never_the_rules_in_its_place` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_phones_and_addresses_are_masked_before_the_text_leaves` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_what_a_model_invents_is_dropped_and_the_rest_kept` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_where_our_rules_read_the_quote_their_reading_stands` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_a_denial_outside_the_quote_is_still_a_denial` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_an_answer_out_of_shape_is_503_and_writes_nothing` | PASS |
| the provider layer (a stand-in written in the test): what a model may not do | `test_slice9_step6::test_a_person_decides_a_models_proposal_as_any_other` | PASS |

## 5. Computed from the tree

An inventory of the application's statements under `src/`, read by this generator. **It is not a guarantee against a superuser's writes** (K06).

| Table | Kind | Decided | Found | |
|---|---|---|---|---|
| `ai_proposals` | INSERT | `src/turab/services/ai_proposals.py` | `src/turab/services/ai_proposals.py` | as decided |
| `ai_proposals` | UPDATE | none | none | as decided |
| `ai_proposals` | DELETE | none | none | as decided |
| `ai_proposal_decisions` | INSERT | `src/turab/services/ai_proposals.py` | `src/turab/services/ai_proposals.py` | as decided |
| `ai_proposal_decisions` | UPDATE | none | none | as decided |
| `ai_proposal_decisions` | DELETE | none | none | as decided |
| `property_images` | INSERT | `src/turab/services/property_images.py` | `src/turab/services/property_images.py` | as decided |
| `property_images` | UPDATE | none | none | as decided |
| `property_images` | DELETE | none | none | as decided |
| `opportunities` | INSERT | `src/turab/services/match_review.py` | `src/turab/services/match_review.py` | as decided |
| `request_criteria` | INSERT | `src/turab/services/requests.py` | `src/turab/services/requests.py` | as decided |
| `request_criteria` | UPDATE | `src/turab/services/requests.py` | `src/turab/services/requests.py` | as decided |
| `verification_events` | INSERT | `src/turab/services/truth.py` | `src/turab/services/truth.py` | as decided |
| `property_identity_aliases` | INSERT | `src/turab/services/identity.py` | `src/turab/services/identity.py` | as decided |
| `property_identity_aliases` | UPDATE | none | none | as decided |
| `property_identity_aliases` | DELETE | none | none | as decided |

- **`truth.record_claim`,** the one way from a proposal to a claim, is called by: `src/turab/api/routes/truth.py`, `src/turab/services/ai_proposals.py`.
- **Modules under `src/` that import a network client, an AI provider's library, or a way to start another program:** none. The names searched for are listed in the generator; the database driver is reached through SQLAlchemy and is not one of them.
- **Connected providers** (`CONNECTED` in `src/turab/assistance/provider.py`): none.

## 6. Limits (never PASS)

**Declared, not delivered:**

- **no language model is connected** (Q9-1, decided by the user on 2026-12-26): the layer is complete and tested with stand-ins written in the tests; connecting a real one waits for R-1 and is a decision of its own, and how well one would read is unknown.
- **pgvector, pg_trgm and a perceptual image hash** (frozen deferral, Spec §28): discovery is by a closed vocabulary, and only images of the same bytes are found identical.

**Carried:**

- **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`): no real event may be received, so every text read here is synthetic and ours; no accuracy figure is claimed.
- **K06 is UNPROVEN** (EN-02): `0010`'s and `0011`'s refusals are trigger- and constraint-level, never counted as K06.
- **G4-5R is open:** the scope is SALE only; a text that speaks of renting proposes no price.
- **OQ8-1:** `raw_text` capture is not widened.
- **The results are ours;** no step and no run has been independently reviewed or re-run.
- **The earlier slices' records stay their trees' records.** This generator reads none of them.

## 7. The contract

- **ADD-SLICE9** is bound to `docs/gate/drafts/CONTRACT_DELTA_SLICE9_ai_assistance.md` (sha256 `97db32296cee20299a974fb312e22cb906dddbe220827db8a0e9659d29a3f426`), our text, not independently reviewed.
- **ADD-SLICE9-B** is bound to `docs/gate/drafts/CONTRACT_DELTA_SLICE9_deferred_rows.md` (sha256 `7204ebcb676d045a4ec9ca753985207ec75af4f21b93674f2b2cb7ab500e0383`), our text, not independently reviewed.
- **CORRECTION-010** changes the default of `algorithm_version` to `rules-0.3.0` (`docs/contract/CORRECTION-010-identity-default-version.md`).
- **The operations:** `postObservationsObservationIdAiProposals` routed, `getObservationsObservationIdAiProposals` routed, `postAiProposalsProposalIdDecision` routed, `getMatchesMatchIdNarrative` routed, `getPropertiesPropertyIdAssistanceFlags` routed, `getRequestsRequestIdAssistanceFlags` routed, `postPropertiesPropertyIdImages` routed, `getRequestsRequestIdDiscovery` routed, `getCommunicationThreadsThreadIdSummary` routed.

**This document is not a release authorization.**
