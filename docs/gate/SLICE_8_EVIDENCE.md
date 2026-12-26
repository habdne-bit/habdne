# Slice 8 — closure evidence

**Generated** by `db/gate/slice8_evidence.py` from `docs/gate/evidence/junit-run.xml`. **Do not edit.**

> Slice 8, External Acquisition / Assisted Operations / Self-service (plan §6.4). **Not a STOP GATE.** **R-1 is UNMET: no real event may be received.** **K06 UNPROVEN.** **SALE only.** The deferred rows and the carried limits of §6 are never PASS. **Not a release authorization.**

- The JUnit run is recorded at commit `b50b1ab73f4f2087ed073aa892d12e3dfd96ac52`, source fingerprint `f35c58b646c0f0a481d4249130e8b35a3224ee115d88885e8fa3cb2381650c52`, report sha256 `0f4e8875e86cad20a5982c37db2c0ff917339527d2783efc505f75c60a75a594`, test database `turab_authz_test` on host `127.0.0.1`, destination `host=127.0.0.1 hostaddr=- port=5432 dbname=turab_authz_test`, server reached `system_identifier=7710960827700648775 address=127.0.0.1 port=5432 database=turab_authz_test` (`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`).
- Counted in the report: 5090 test cases, 0 failures, 0 errors, 0 skipped (none is accepted).
- Binding (`db/gate/run_binding.py`): the report's digest and counts are the recorded ones, and the current tree's source fingerprint is the run's and the gate run's.
- Tests are named `module::name`.
- These are our runs, accepted under the delegation of 2026-12-18; nobody else has re-run them, and no step of Slice 8 has been independently reviewed.

## 1. The four mandatory tests (plan §6.1)

The end-to-end tests (`test_slice8_step5`) are listed first; the earlier steps' tests follow. **What goes over HTTP:** the operations each test proves: the capture, the contact attempts, the status changes, the conversion, the claim, the interest and the public list. **What does not:** the rows they start from are set up directly in SQL: the fixture accounts and parties `tests/conftest.py` loads; `_party` (a party) and `_grant` (a consent grant, which no TURAB operation records), from `tests/test_slice8_step2.py`; `_listed_world` (a PUBLIC property, its ACTIVE offer and its listing binding), from `tests/test_slice3_public.py`; and step 4's ineligibility cases, each one UPDATE of one fact. SQL also reads the results, comparing every table of the schema before and after.

| # | Slices document's wording | Test | Status |
|---|---|---|---|
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step5::test_mandatory_1_a_discovery_walked_short_of_consent_becomes_no_record` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step5::test_mandatory_1_consent_is_reached_only_with_a_current_grant_of_the_party` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step5::test_mandatory_1_a_property_lead_with_a_current_consent_still_becomes_no_property` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step5::test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step5::test_mandatory_1_consented_is_history_a_grant_revoked_since_refuses_the_conversion` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice3_sources::test_capture_writes_a_discovery_record_and_nothing_else` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step3::test_a_property_conversion_stays_refused` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step3::test_a_property_lead_is_not_converted_to_a_request` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step3::test_nothing_is_converted_before_consented` | PASS |
| 1 | external Facebook/Ouedkniss discovery cannot become active property without consent/workflow | `test_slice8_step3::test_a_conversion_activates_nothing_and_matches_nothing` | PASS |
| 2 | Direct Interest remains INTEREST until explicit REQUEST conversion | `test_slice8_step5::test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest` | PASS |
| 2 | Direct Interest remains INTEREST until explicit REQUEST conversion | `test_slice8_step5::test_mandatory_2_no_operation_converts_an_interest` | PASS |
| 2 | Direct Interest remains INTEREST until explicit REQUEST conversion | `test_slice8_step4::test_one_interest_row_its_audit_row_and_the_key_nothing_else` | PASS |
| 2 | Direct Interest remains INTEREST until explicit REQUEST conversion | `test_slice8_step4::test_two_concurrent_inserts_make_one_row_and_one_already_active` | PASS |
| 3 | assisted record claim reuses existing domain id | `test_slice8_step5::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id` | PASS |
| 3 | assisted record claim reuses existing domain id | `test_slice8_step5::test_mandatory_3_a_property_claim_stays_refused_and_writes_nothing` | PASS |
| 3 | assisted record claim reuses existing domain id | `test_slice8_step3::test_a_converted_request_is_claimed_in_place` | PASS |
| 3 | assisted record claim reuses existing domain id | `test_slice2_http::test_the_rightful_claimant_converts_the_record_in_place` | PASS |
| 3 | assisted record claim reuses existing domain id | `test_slice2_http::test_two_concurrent_claims_produce_one_claim_and_no_ambiguity` | PASS |
| 3 | assisted record claim reuses existing domain id | `test_slice2_http::test_property_claiming_fails_closed` | PASS |
| 4 | public browsing requires publication eligibility, not supply_mode=PUBLIC alone | `test_slice8_step5::test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough` | PASS |
| 4 | public browsing requires publication eligibility, not supply_mode=PUBLIC alone | `test_slice8_step4::test_an_ineligible_property_answers_exactly_as_an_absent_one` | PASS |
| 4 | public browsing requires publication eligibility, not supply_mode=PUBLIC alone | `test_slice8_step4::test_is_listed_agrees_with_the_public_list` | PASS |
| 4 | public browsing requires publication eligibility, not supply_mode=PUBLIC alone | `test_slice3_public::test_d04_a_public_property_whose_offers_are_all_withdrawn_is_absent` | PASS |
| 4 | public browsing requires publication eligibility, not supply_mode=PUBLIC alone | `test_slice3_public::test_a_public_property_with_an_active_consented_offer_is_listed` | PASS |

## 2. Red-team cases (plan §6.2)

| Case | Statement | Test | Status |
|---|---|---|---|
| A03 | an assisted party is given no login: the conversion makes no account, role or contact point | `test_slice8_step5::test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account` | PASS |
| C02 | an interest is not a request | `test_slice8_step5::test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest` | PASS |
| C02 | an interest is not a request | `test_slice8_step5::test_mandatory_2_no_operation_converts_an_interest` | PASS |
| C05 | an assisted request, converted from a lead, is claimed in place | `test_slice8_step5::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id` | PASS |
| C05 | an assisted request, converted from a lead, is claimed in place | `test_slice8_step3::test_a_converted_request_is_claimed_in_place` | PASS |
| D04 | a PUBLIC property without an ACTIVE public offer is not listed and takes no interest | `test_slice3_public::test_d04_a_public_property_whose_offers_are_all_withdrawn_is_absent` | PASS |
| D04 | a PUBLIC property without an ACTIVE public offer is not listed and takes no interest | `test_slice8_step5::test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough` | PASS |
| K02 | a customer reaches their own party only; another party's is concealed | `test_slice8_step4::test_a_customer_naming_another_party_is_concealed_as_absent` | PASS |
| K02 | a customer reaches their own party only; another party's is concealed | `test_slice8_step2::test_a_customer_is_refused_at_the_role_stage` | PASS |
| K02 | a customer reaches their own party only; another party's is concealed | `test_slice8_step3::test_a_customer_or_reviewer_is_refused_before_any_lead_is_read` | PASS |
| K03 | no new projection carries a floor field | `test_slice8_step2::test_the_brief_never_carries_the_floor` | PASS |
| K03 | no new projection carries a floor field | `test_slice8_step2::test_the_brief_has_exactly_the_schemas_fields` | PASS |
| K03 | no new projection carries a floor field | `test_slice3_public::test_no_field_below_the_r9_2_floor_is_rendered` | PASS |
| K04 | every new command's body is closed and typed (Slice 8 adds no PATCH) | `test_slice8_step2::test_the_attempt_body_is_judged_as_the_addendum_judges_it` | PASS |
| K04 | every new command's body is closed and typed (Slice 8 adds no PATCH) | `test_slice8_step2::test_the_status_body_is_judged_as_the_addendum_judges_it` | PASS |
| K04 | every new command's body is closed and typed (Slice 8 adds no PATCH) | `test_slice8_step3::test_a_request_payload_with_a_field_it_does_not_declare_is_422` | PASS |
| K04 | every new command's body is closed and typed (Slice 8 adds no PATCH) | `test_slice8_step4::test_the_body_is_closed_and_both_ids_are_required` | PASS |
| K05 | each new command replays with its key; another body on the key is 409 | `test_slice8_step2::test_an_attempt_replays_with_its_key_and_conflicts_with_another_body` | PASS |
| K05 | each new command replays with its key; another body on the key is 409 | `test_slice8_step2::test_a_move_replays_with_its_key` | PASS |
| K05 | each new command replays with its key; another body on the key is 409 | `test_slice8_step3::test_a_replay_answers_the_first_conversion_and_writes_nothing_more` | PASS |
| K05 | each new command replays with its key; another body on the key is 409 | `test_slice8_step3::test_a_key_reused_with_a_number_and_then_its_string_is_a_conflict` | PASS |
| K05 | each new command replays with its key; another body on the key is 409 | `test_slice8_step4::test_the_same_key_replays_the_first_result` | PASS |
| K05 | each new command replays with its key; another body on the key is 409 | `test_slice8_step4::test_the_same_key_with_another_body_is_a_conflict` | PASS |

**K06 — UNPROVEN.** The application role is a superuser and owns every table (EN-02). The refusals below are trigger- and constraint-level (`0009`), and are never counted as K06:

- `test_migration_0009_external_lead_workflow::test_c_the_trigger_allows_exactly_the_decided_transitions` passes (trigger-level)
- `test_migration_0009_external_lead_workflow::test_c_the_table_has_twenty_seven_pairs_and_no_way_out_of_a_terminal` passes (trigger-level)
- `test_migration_0009_external_lead_workflow::test_c_consented_requires_a_party` passes (trigger-level)
- `test_migration_0009_external_lead_workflow::test_c_a_terminal_leads_workflow_columns_are_frozen` passes (trigger-level)
- `test_migration_0009_external_lead_workflow::test_c_a_terminal_property_leads_target_cannot_be_set` passes (trigger-level)
- `test_migration_0009_external_lead_workflow::test_b_an_attempt_cannot_be_changed_or_deleted` passes (trigger-level)
- `test_migration_0009_external_lead_workflow::test_b_a_future_occurrence_is_refused_whatever_recorded_at_says` passes (trigger-level)

**The races** (plan §6.2a, and those the steps added):

| Race | Test | Status |
|---|---|---|
| a revocation committed while a conversion holds the grant FOR SHARE: the conversion first, the revocation after | `test_slice8_step3::test_a_revocation_waits_for_the_conversion_that_read_the_grant` | PASS |
| a revocation in progress when the conversion starts: it waits, then refuses 409 CONSENT_NOT_CURRENT, writing nothing | `test_slice8_step3::test_a_conversion_waits_for_a_revocation_in_progress_then_refuses` | PASS |
| a lead CONSENTED whose grant is revoked afterwards: the conversion refuses | `test_slice8_step5::test_mandatory_1_consented_is_history_a_grant_revoked_since_refuses_the_conversion` | PASS |
| a lead CONSENTED whose grant is revoked afterwards: the conversion refuses | `test_slice8_step3::test_without_a_current_grant_of_the_leads_party_nothing_is_converted` | PASS |
| a revocation and the CONSENTED command that read the grant | `test_slice8_step1::test_a_revocation_waits_for_the_consented_command_that_read_the_grant` | PASS |
| two attempts on one lead at once | `test_slice8_step1::test_two_attempts_at_once_derive_from_the_committed_status` | PASS |
| two conversions of one lead at once | `test_slice8_step3::test_two_conversions_of_one_lead_at_once_make_one_request` | PASS |
| two interests on one pair at once; an HTTP insert racing an uncommitted one | `test_slice8_step4::test_two_concurrent_inserts_make_one_row_and_one_already_active` | PASS |
| two interests on one pair at once; an HTTP insert racing an uncommitted one | `test_slice8_step4::test_over_http_an_insert_racing_an_uncommitted_one_is_409` | PASS |
| a lead committed behind the paging cursor (M6) | `test_slice8_step2::test_m6_a_lead_committed_behind_the_cursor_is_not_in_this_walk` | PASS |

The fourth item of §6.2a, a mutation removing the `FOR SHARE` lock killed, is a mutation record, not a test: step 3's (`evidence/SLICE8-STEP3-MUTATIONS.txt` and `-REPEAT.txt`).

## 3. Authorization (plan §6.3)

| Rule | Test | Status |
|---|---|---|
| each new operation's roles, as the addendum and the contract give them | `test_slice8_step2::test_the_policy_table_enforces_the_four_operations_with_their_roles` | PASS |
| each new operation's roles, as the addendum and the contract give them | `test_slice8_step2::test_without_a_token_every_operation_is_401` | PASS |
| each new operation's roles, as the addendum and the contract give them | `test_slice8_step4::test_without_a_token_it_is_401_and_nothing_is_written` | PASS |
| each new operation's roles, as the addendum and the contract give them | `test_slice8_step4::test_a_role_outside_x_roles_is_403_and_nothing_is_written` | PASS |
| a CUSTOMER refused on every staff operation; a REVIEWER on the commands before any lead is read | `test_slice8_step2::test_a_customer_is_refused_at_the_role_stage` | PASS |
| a CUSTOMER refused on every staff operation; a REVIEWER on the commands before any lead is read | `test_slice8_step2::test_a_reviewer_on_a_command_is_refused_before_any_lead_is_read` | PASS |
| a CUSTOMER refused on every staff operation; a REVIEWER on the commands before any lead is read | `test_slice8_step3::test_a_customer_or_reviewer_is_refused_before_any_lead_is_read` | PASS |
| an unknown lead: 403 OBJECT_NOT_AUTHORIZED, one recorded denial, nothing written, the key free; no brief | `test_slice8_step2::test_an_unknown_lead_is_403_recorded_and_writes_nothing` | PASS |
| an unknown lead: 403 OBJECT_NOT_AUTHORIZED, one recorded denial, nothing written, the key free; no brief | `test_slice8_step2::test_an_unknown_lead_has_no_brief_and_the_denial_is_recorded` | PASS |
| an unknown lead: 403 OBJECT_NOT_AUTHORIZED, one recorded denial, nothing written, the key free; no brief | `test_slice8_step3::test_an_unknown_lead_is_403_recorded_before_any_write_or_key` | PASS |
| a CUSTOMER's interest for another party refused without disclosing it | `test_slice8_step4::test_a_customer_naming_another_party_is_concealed_as_absent` | PASS |
| the architecture test of DEFECT-001: every command route performs an object check | `test_architecture::test_every_command_route_performs_an_object_check` | PASS |
| the architecture test of DEFECT-001: every command route performs an object check | `test_architecture::test_the_guard_check_is_not_vacuous` | PASS |

## 4. The acceptance conditions (plan §7), and where each is held

| # | Condition | Held by | Status | Not claimed |
|---|---|---|---|---|
| 1 | the four mandatory tests pass, with mutation pairs killing each guard | `test_slice8_step5::test_mandatory_1_a_discovery_walked_short_of_consent_becomes_no_record`<br>`test_slice8_step5::test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest`<br>`test_slice8_step5::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id`<br>`test_slice8_step5::test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough` | PASS | the mutation pairs are the steps' records (`evidence/SLICE8-STEP*-MUTATIONS*.txt`), not this generator's reading |
| 2 | no path creates an active PROPERTY or REQUEST from a lead without contact and consent | `test_slice8_step5::test_mandatory_1_a_discovery_walked_short_of_consent_becomes_no_record`<br>`test_slice8_step5::test_mandatory_1_consent_is_reached_only_with_a_current_grant_of_the_party`<br>`test_slice8_step5::test_mandatory_1_a_property_lead_with_a_current_consent_still_becomes_no_property`<br>`test_slice8_step5::test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account` | PASS | the callers of `create_request` and `create_property` (§5) are read from `src/`, not a guarantee against a superuser (K06) |
| 3 | no path creates a REQUEST from an interest implicitly | `test_slice8_step5::test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest`<br>`test_slice8_step5::test_mandatory_2_no_operation_converts_an_interest` | PASS | the explicit conversion is deferred (G8-8) |
| 4 | no new path creates a duplicate on claim | `test_slice8_step5::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id`<br>`test_slice8_step3::test_a_converted_request_is_claimed_in_place` | PASS | PROPERTY claim deferred (G3-2) |
| 5 | no new projection exposes a floor field (K03) | `test_slice8_step2::test_the_brief_never_carries_the_floor`<br>`test_slice8_step2::test_the_brief_has_exactly_the_schemas_fields`<br>`test_slice3_public::test_no_field_below_the_r9_2_floor_is_rendered` | PASS | — |
| 6 | every new operation is in an approved addendum bound by digest | `test_slice8_step2::test_the_delta_is_the_approved_text_and_the_addendum_is_bound_to_it`<br>`test_slice8_step2::test_the_addendum_carries_the_drafts_operations_and_components_unchanged`<br>`test_slice8_step3::test_correction_009_is_the_drafts_entry_with_its_decision_and_approval_set` | PASS | approved under the delegation of 2026-12-18 where the plan says so; not independently reviewed |
| 6a | every conversion re-checks the grant's current validity under FOR SHARE, in its transaction; CONSENTED is never evidence | `test_slice8_step3::test_a_revocation_waits_for_the_conversion_that_read_the_grant`<br>`test_slice8_step3::test_a_conversion_waits_for_a_revocation_in_progress_then_refuses`<br>`test_slice8_step5::test_mandatory_1_consented_is_history_a_grant_revoked_since_refuses_the_conversion`<br>`test_slice8_step3::test_without_a_current_grant_of_the_leads_party_nothing_is_converted` | PASS | — |
| 6b | an interest's refusal for a property not eligible is indistinguishable from one for a property that does not exist | `test_slice8_step5::test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough`<br>`test_slice8_step4::test_an_ineligible_property_answers_exactly_as_an_absent_one` | PASS | — |
| 6c | the deferred rows of §0.4 are listed as limits; none is reported delivered | this document | stated | §6 of this document; the closure record |
| 7 | the limits of §0.3 are carried | this document | stated | §6 of this document; the closure record |
| 8 | not a release authorization | this document | stated | stated here and in the closure record |

## 5. The writes, computed from the tree

An inventory of the application's statements under `src/`, read by this generator. **It is not a guarantee against a superuser's writes** (K06).

| Table | Kind | Decided | Found | |
|---|---|---|---|---|
| `external_lead_contact_attempts` | INSERT | `src/turab/services/lead_workflow.py` | `src/turab/services/lead_workflow.py` | as decided |
| `external_lead_contact_attempts` | UPDATE | none | none | as decided |
| `external_lead_contact_attempts` | DELETE | none | none | as decided |
| `interests` | INSERT | `src/turab/services/interests.py` | `src/turab/services/interests.py` | as decided |
| `interests` | UPDATE | none | none | as decided |
| `interests` | DELETE | none | none | as decided |
| `external_leads` | INSERT | `src/turab/services/external_leads.py` | `src/turab/services/external_leads.py` | as decided |
| `external_leads` | UPDATE | `src/turab/services/lead_workflow.py` | `src/turab/services/lead_workflow.py` | as decided |
| `external_leads` | DELETE | none | none | as decided |
| `requests` | INSERT | `src/turab/services/requests.py` | `src/turab/services/requests.py` | as decided |
| `properties` | INSERT | `src/turab/services/properties.py` | `src/turab/services/properties.py` | as decided |

**The columns each UPDATE of a lead sets** (never `converted_property_id`: PROPERTY conversion is refused):

| Table | Decided | Found |
|---|---|---|
| `external_leads` | `close_reason_code`, `converted_request_id`, `last_contact_at`, `party_id`, `status` | `close_reason_code`, `converted_request_id`, `last_contact_at`, `party_id`, `status` |

**Who calls the function that holds a record's INSERT** (a new caller is a new path to a record, §3.1 and §3.2):

- `create_request` (in `src/turab/services/requests.py`) is called by: `src/turab/api/routes/requests.py`, `src/turab/services/lead_workflow.py`.
- `create_property` (in `src/turab/services/properties.py`) is called by: `src/turab/api/routes/properties.py`.

## 6. Limits (never PASS)

**The rows §0.4 declares deferred: declared not delivered, never reported complete** (acceptance 6c):

- **assisted PROPERTY entry after consent:** PROPERTY conversion stays refused (G3-10 Q-2 (b)); no relation path is decided.
- **self-service create:** works only for accounts nothing in TURAB can create (DL-07); fixture accounts prove nothing about it.
- **self-service PROPERTY claim** (G3-2); the REQUEST claim is CORRECTION-003's, as it existed.
- **INTEREST → REQUEST conversion** (G8-8): mandatory test 2 holds because the conversion does not exist.
- **mandatory test 3 for a PROPERTY** (G3-2).

**Carried unchanged from §0.3, and the plan's own** (acceptance 7):

- **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`): no real WhatsApp event may be received; a contact attempt by WhatsApp is recorded by staff, never received.
- **K06 is UNPROVEN** (EN-02): `0009`'s refusals are trigger- and constraint-level, never counted as K06.
- **G4-5R is open:** the scope is SALE only (a RENT request may be recorded; its matching run stays refused).
- **G3-10's decisions:** Q-1 (b), Q-2 (b), Q-3 (b) (CORRECTION-009), Q-4 (c), and Q-5 to Q-8 for Slice 3 only, with Q-8's condition.
- **G3-2 is open:** PROPERTY claim eligibility; `POST /records/claim` with a PROPERTY fails closed.
- **D7 / CORRECTION-001:** `POST /parties` is ADMIN and OPERATOR only.
- **DL-07:** nothing in TURAB creates a `user_accounts` row, binds an account to a party, or sets its login contact point.
- **Slice 3's publication rule** and the precautionary R6-P1, accepted "for now".
- **the frozen unpaged queue is not for operational volume** (G3-10 Q-8; Q-B2 (b)): the paged operation is the operating path.
- **OQ8-1:** `raw_text` capture is not widened.
- **The results are ours,** accepted under the delegation; no step and no run has been independently reviewed or re-run.
- **The earlier slices' records stay their trees' records:** `SLICE_3_STOP_GATE_C.md`, `SLICE_5_STOP_GATE_E.md`, `SLICE_6_EVIDENCE.md` and `SLICE_7_EVIDENCE.md` are not regenerated; this generator reads none of them.

## 7. The contract's correction and the operations

- **CORRECTION-009:** approved 2026-12-18, under the delegation of 2026-12-18; not independently reviewed.
- **The operations:** `postExternalLeadsLeadIdContactAttempts` routed, `postExternalLeadsLeadIdStatus` routed, `getExternalLeadsLeadIdCallBrief` routed, `getBackofficeQueuesExternalLeadsPage` routed, `postExternalLeadsLeadIdConvert` routed, `postInterests` routed.
- The remaining conditions are argued in the steps' delivery notes, which this document does not replace.

**This document is not a release authorization.**
