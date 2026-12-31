#!/usr/bin/env python3
"""Generate the Authorization Evidence Matrix from a real test run.

Each RFC-001 rule and implementation invariant is mapped to the tests that
prove it. The status column comes from `reports/junit.xml`, so the matrix
reports what actually ran rather than what someone believed.

Two failure modes are treated as errors, because either makes the matrix a
claim instead of evidence:
  * a rule whose mapping matches no test  -> the rule is unproven;
  * a mapped test that failed or errored  -> the rule is disproven.

Usage:
  db/gate/authorization_evidence.py            # run tests, write the matrix
  db/gate/authorization_evidence.py --check    # regenerate and fail if stale
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass

ROOT = pathlib.Path(__file__).resolve().parents[2]
JUNIT = ROOT / "reports" / "junit.xml"
OUT = ROOT / "docs" / "gate" / "AUTHORIZATION_EVIDENCE_MATRIX.md"


@dataclass(frozen=True)
class Rule:
    ref: str
    statement: str
    tests: tuple[str, ...]


#: (rule reference, what it guarantees, substrings identifying its tests)
RULES: tuple[Rule, ...] = (
    # --- actor resolution --------------------------------------------------
    Rule("R3.1", "A null party matches nobody; explicit guard, not NULL semantics",
         ("test_customer_with_no_party_is_refused", "test_staff_account_has_no_party")),
    Rule("R3.2", "Party, roles and status are read per request, never from the token",
         ("test_subject_reads_party_and_roles_from_the_database",)),
    Rule("R3.3", "Mixed staff/customer roles are evaluated per operation",
         ("test_staff_cannot_use_me_endpoints", "test_customer_cannot_use_internal_endpoints")),
    Rule("R4.11a", "Only ACTIVATED accounts carry authority",
         ("test_non_activated_account_resolves_to_no_authority",
          # §5.1 S16i / S16j over HTTP: denied at authentication, 401
          # (G3-15, decided: 401; RFC-001's scenario table corrected)
          "test_s16i_an_owner_whose_account_is_later_disabled_is_denied",
          "test_s16j_an_invited_or_suspended_account_is_denied")),
    # --- roles -------------------------------------------------------------
    Rule("R2.1 / INV-2", "OPERATOR+REVIEWER rejected at role-assignment time",
         ("test_granting_reviewer_to_an_operator_is_rejected",
          "test_granting_operator_to_a_reviewer_is_rejected",
          "test_rejected_grant_writes_nothing")),
    Rule("INV-2", "Existing anomalies fail closed for separation-sensitive actions",
         ("test_separation_sensitive_actions_fail_closed",
          "test_non_sensitive_operations_still_work_under_an_anomaly")),
    Rule("INV-2", "The configuration anomaly is audited",
         ("test_the_anomaly_is_audited", "test_anomaly_in_existing_data_is_detected")),
    Rule("R2.3 / decision 3", "Roles are literal; no ADMIN/REVIEWER/OPERATOR inheritance",
         ("test_roles_are_literal_with_no_inheritance",
          "test_invalid_role_combination_detection")),
    Rule("§2.1 / decision 8", "Maker-checker split preserved exactly",
         ("test_roles_are_literal_with_no_inheritance",
          "test_separation_sensitive_operations_all_exist")),
    # --- policy layer ------------------------------------------------------
    Rule("R10.1 / decision 7", "Deny by default: no policy entry, no access",
         ("test_unknown_operation_is_denied", "test_empty_policy_table_denies_everything")),
    Rule("R10.2", "Policy table equals the frozen contract, role for role",
         ("test_policy_matches_the_frozen_contract",
          "test_every_contract_operation_has_a_policy")),
    Rule("R10.3a / decision 5", "getReasonCodes: ADMIN/OPERATOR/REVIEWER, not CUSTOMER",
         ("test_reason_codes_is_the_only_role_exception",
          "test_customer_is_refused_reason_codes_and_staff_allowed",
          "test_customer_reason_codes_is_403_staff_is_200")),
    Rule("R10.4", "Unauthenticated operations are a closed list of six",
         ("test_unauthenticated_operations_are_a_closed_list_of_six",)),
    # --- object authority --------------------------------------------------
    Rule("R4.1", "PROPERTY authority: creator account OR a recorded claim",
         ("test_claim_event_grants_property_access",
          "test_claim_grants_authority_that_did_not_exist_before",
          # Slice 3 step 8, §5.1 over HTTP: S10, S15
          "test_s10_a_customer_reads_a_property_they_created",
          "test_s15_the_same_record_after_a_successful_claim_is_allowed")),
    Rule("R4.2", "PROPERTY authority is account-scoped, not party-scoped",
         ("test_property_authority_is_account_scoped_not_party_scoped",
          "test_s16b_a_second_account_of_the_same_party_is_denied")),
    Rule("R4.3", "A NULL creator matches nobody",
         ("test_orphan_property_with_null_creator_matches_nobody",
          "test_s11_a_property_whose_creator_is_null_is_denied_to_every_customer")),
    Rule("R4.5 / decision 1", "Relations are never an authorization source",
         ("test_relationship_alone_never_grants_property_access",
          "test_authorization_sql_never_reads_party_property_relations",
          "test_the_relations_check_would_catch_a_violation",
          "test_s12_a_relation_alone_grants_nothing",
          "test_s12_end_to_end_a_relation_created_through_the_api_grants_nothing",
          "test_s16h_a_relation_row_grants_nothing",
          "test_s16h_end_to_end_a_relation_opens_no_offer")),
    Rule("R4.6", "An expired relation cannot revoke a claimed owner",
         ("test_expired_relation_does_not_revoke_a_claimed_owner",
          "test_s16a_an_expired_relation_does_not_revoke_a_claimed_owner")),
    Rule("R4.7 / S16", "A relation only DECLARED does not block a claimant",
         ("test_s16_a_declared_unverified_relation_does_not_block_a_claimant",)),
    Rule("R4.8", "REQUEST needs party match AND CLAIMED",
         ("test_party_match_alone_is_not_enough_for_an_assisted_request",
          "test_customer_reads_own_claimed_request")),
    Rule("R4.9", "Aliases resolve to canonical before the authority check",
         ("test_alias_resolves_to_canonical_before_the_authority_check",
          "test_s13_authority_resolves_through_an_alias_to_the_canonical")),
    Rule("R4.10", "ASSISTED+UNCLAIMED has no authorized customer",
         ("test_assisted_unclaimed_property_has_no_authorized_customer",
          "test_s14_a_customer_cannot_read_an_assisted_unclaimed_property")),
    # --- Q9 ----------------------------------------------------------------
    Rule("§4.6 cond.1 / Q9", "Offer creator account is authorized",
         ("test_offer_creator_is_authorized",
          "test_s16f_a_creator_commands_their_offer_without_any_claim")),
    Rule("§4.6 cond.2 / Q9", "Parent claim + party match + parent CLAIMED",
         ("test_claimant_reads_own_offer_on_claimed_property",
          "test_unclaimed_parent_blocks_condition_two",
          "test_s16d_an_owner_who_claimed_the_property_commands_their_own_offer")),
    Rule("R4.12 / Q9", "offer.party_id alone, and relations, never grant",
         ("test_offer_party_match_alone_never_grants",
          "test_relations_never_grant_offer_access",
          "test_s16g_a_party_match_alone_grants_nothing")),
    Rule("R4.13 / Q9", "A property claim never opens another party's offer",
         ("test_property_claim_does_not_open_another_partys_offer",
          "test_s16e_the_same_owner_cannot_command_anothers_offer_on_that_property")),
    # --- Slice 3 steps 6 and 7 ----------------------------------------------
    Rule("R10.4 / step 6", "The public list needs no credential and reads none",
         ("test_no_credential_is_needed_or_read",
          "test_public_reads_refuse_an_operation_that_is_not_public")),
    Rule("R6.3 / step 6", "The public list records no per-request access audit",
         ("test_the_public_list_records_no_access_audit",)),
    Rule("C01 / QC-2 (a)",
         "A RENT offer is not published: the list shows the property's SALE offers alone, a "
         "property offered only for rent is absent, and an interest in it answers as for an "
         "absent one, writing nothing",
         ("test_a_rent_offer_is_not_published",
          "test_a_property_offered_only_for_rent_is_absent_from_the_public_list",
          "test_an_ineligible_property_answers_exactly_as_an_absent_one")),
    Rule("OQ8-1 (b) / CORRECTION-013",
         "Before its author's consent, a captured post leaves its kind, web link and date alone: "
         "its text, title, reference and open fields are refused, written nowhere, the audit log "
         "included, and not repeated in the answer",
         ("test_a_field_that_can_hold_the_post_is_refused",
          "test_only_a_web_link_is_a_link",
          "test_a_lead_keeps_the_kind_the_link_and_the_date_alone",
          "test_the_service_writes_none_of_the_refused_fields")),
    Rule("§2.1 / step 7", "Identity decisions: REVIEWER or ADMIN, never OPERATOR",
         ("test_an_operator_cannot_review",
          "test_an_operator_generates_and_a_reviewer_cannot")),
    # --- INV-1 -------------------------------------------------------------
    Rule("INV-1 read", "Two distinct claimants grant authority to nobody",
         ("test_two_distinct_claimants_grant_authority_to_nobody",
          "test_duplicate_claim_rows_by_the_same_account_are_not_a_conflict",
          "test_requests_conflict_the_same_way_as_properties")),
    Rule("INV-1 audit", "CLAIM_AUTHORITY_CONFLICT is audited and surfaced",
         ("test_conflict_is_audited_and_surfaces_as_a_conflict",)),
    Rule("INV-1 write", "Second claim rejected; same-actor replay is idempotent",
         ("test_second_claim_by_another_account_is_rejected",
          "test_replay_by_the_same_actor_is_idempotent",
          "test_claiming_an_already_conflicted_resource_is_rejected")),
    # --- concealment -------------------------------------------------------
    Rule("R5.3 / decision 2", "404 conceals on /me/*; 403 only where the action is barred",
         ("test_another_customers_request_is_404_not_403",
          "test_a_nonexistent_id_is_indistinguishable_from_an_unowned_one",
          "test_customer_on_an_internal_endpoint_is_403")),
    Rule("K01 / K02", "No cross-account read by raw UUID, any resource",
         ("test_cross_account_uuid_access_is_refused_for_every_resource",
          "test_customer_cannot_read_another_customers_request")),
    # --- structural (Q6) ---------------------------------------------------
    Rule("R10.3 / Q6", "Routes import no session, repository or SQLAlchemy",
         ("test_routes_do_not_import_sessions_or_repositories",
          "test_routes_reach_data_only_through_the_access_service")),
    Rule("R10.3 / Q6", "No loader accepts an id without a subject",
         ("test_no_loader_accepts_an_id_without_a_subject",)),
    # --- audit (Q4) --------------------------------------------------------
    Rule("R6.3 / Q4", "Staff individual reads audited; customer self-reads are not",
         ("test_staff_read_of_an_individual_resource_is_audited",
          "test_customer_self_read_is_not_audited_as_a_staff_read")),
    Rule("R6.3a / Q4", "Denials audited for every actor class",
         ("test_denials_are_audited_for_every_actor_class", "test_denied_request_is_audited")),
    Rule("R6.3b / Q4", "Audit metadata carries references, never payloads",
         ("test_audit_metadata_cannot_carry_sensitive_payloads",
          "test_access_records_carry_references_not_content")),
    Rule("R6.3c / Q4", "A list is audited once, never per row",
         ("test_a_list_is_audited_once_not_per_row", "test_list_endpoint_audits_once",
          # Slice 3: the property review queue (step 8)
          "test_the_queue_is_audited_once_and_refused_to_customers")),
    Rule("R6.3 / Q4", "Public and master-data reads need no per-resource audit",
         ("test_public_and_master_data_reads_are_not_audited",)),
    # --- transactions / contract ------------------------------------------
    Rule("R6.2 / S23", "A write with no actor is refused, not recorded anonymously",
         ("test_write_without_an_actor_is_refused",
          "test_actor_and_context_are_visible_to_the_audit_trigger",
          "test_a_write_inside_the_wrapper_is_attributed")),
    Rule("R14.1-R14.2", "Generated OpenAPI is checked against the frozen contract",
         ("test_generated_paths_exist_in_the_frozen_contract",
          "test_nothing_writes_to_the_frozen_contract")),
    Rule("§12", "Problem responses carry the contract fields and leak no DB text",
         ("test_problem_responses_carry_the_required_fields",
          "test_problem_detail_never_leaks_database_text")),
    # --- INV-1 disclosure (clarification of 2026-09-19) --------------------
    Rule("INV-1 disclosure", "A conflicting claimant or staff may learn a conflict exists",
         ("test_conflicting_claimant_is_told", "test_the_other_claimant_is_also_told",
          "test_authorized_staff_are_told", "test_http_claimant_gets_409")),
    Rule("INV-1 disclosure", "An unrelated actor gets ordinary concealment (404)",
         ("test_an_unrelated_customer_is_not_told",
          "test_http_unrelated_customer_gets_404")),
    Rule("INV-1 disclosure", "The 409 reveals no claimant identity or conflict detail",
         ("test_the_409_body_discloses_no_claimant_and_no_details",
          "test_conflict_detail_is_a_fixed_string")),
    Rule("INV-1 disclosure", "Internally explicit regardless of what the caller saw",
         ("test_audit_is_full_even_when_the_caller_is_told_nothing",
          "test_audit_marks_when_the_caller_was_told",
          "test_conflict_is_audited_at_http_level")),
    # --- Slice 0 foundation ------------------------------------------------
    Rule("§2.5 / §8", "Error contract: stable codes, no DB or sensitive text",
         ("test_every_catalogued_code_has_one_status",
          "test_required_fields_match_the_frozen_problem_schema",
          "test_detail_refuses_implementation_and_sensitive_text",
          "test_an_unhandled_error_returns_a_code_and_a_trace_id")),
    Rule("§2.5", "Transport status is preserved, never rewritten from a code",
         ("test_transport_status_is_preserved_not_rewritten",
          "test_method_not_allowed_is_problem_json")),
    Rule("K04", "Validation echoes field locations, never input values",
         ("test_validation_errors_carry_field_errors_not_values",)),
    Rule("§2.3 / ADR-09", "Same key + same payload replays the stored result",
         ("test_same_key_same_payload_replays_the_result",
          "test_key_order_does_not_change_the_hash")),
    Rule("§2.3 / ADR-09", "Same key + different payload is a 409 conflict",
         ("test_same_key_different_payload_is_a_conflict",
          "test_a_claimed_but_incomplete_key_is_a_conflict")),
    Rule("§2.3", "Idempotency scope is per actor and per route",
         ("test_the_same_key_is_independent_per_actor",
          "test_the_same_key_is_independent_per_route",
          "test_the_record_lands_in_the_frozen_table")),
    Rule("§2.4", "If-Match required; stale version rejected with nothing applied",
         ("test_a_missing_header_is_rejected", "test_stale_version_is_rejected",
          "test_a_concurrent_bump_makes_the_held_version_stale")),
    Rule("§2.4 / D1", "Canonical header is If-Match-Version, integer-typed, no alias",
         ("test_header_name_follows_the_openapi_contract",
          "test_parse_accepts_a_version_integer",
          "test_etag_forms_are_no_longer_accepted",
          "test_the_old_if_match_alias_is_gone")),
    Rule("§2.4 / D2", "PARTY is versioned; the version is bumped and unforgeable",
         ("test_parties_is_now_versioned", "test_updating_a_party_bumps_its_version",
          "test_the_parties_version_check_constraint_holds",
          "test_a_client_cannot_forge_a_party_version")),
    Rule("D2", "CustomerPartyView exposes version so a CUSTOMER can PATCH",
         ("test_customer_party_view_exposes_version",)),
    Rule("ADR-06 / R9.1", "Public/Customer/Internal are separate types, extras refused",
         ("test_constructing_a_dto_with_an_internal_field_is_an_error",
          "test_no_dto_declares_a_forbidden_field")),
    Rule("R9.5 / K03", "DTO allow-lists are exact and match the frozen contract",
         ("test_dto_field_sets_are_exactly_the_allow_list",
          "test_the_public_schema_matches_the_frozen_contract",
          "test_a_new_column_does_not_silently_reach_the_public_dto")),
    Rule("D02", "Seller expectation never reaches a public or customer payload",
         ("test_public_offer_never_carries_seller_expectation",
          "test_public_render_from_a_real_property_row_leaks_nothing")),
    Rule("R9.4 / S35", "price_visibility redacts price independently of scope",
         ("test_price_is_redacted_when_visibility_is_not_public",
          "test_public_price_is_shown_when_visibility_is_public")),
    Rule("R8.2 / R8.2a", "Scope ladder adds; no scope lifts the never-serialized floor",
         ("test_summary_only_withholds_property_detail",
          "test_property_details_allowed_adds_the_customer_view",
          "test_no_scope_lifts_the_never_serialized_floor")),
    Rule("R8.3 / S34 (Appendix B)",
         "No contact is ever released through the customer opportunity view: the "
         "frozen type has no field for one (G5-6 (a)), at any scope",
         ("test_the_customer_view_has_no_contact_at_any_scope",)),
    Rule("§8", "Structured logs redact OTP codes and sensitive payloads",
         ("test_sensitive_keys_are_redacted", "test_redaction_reaches_nested_structures",
          "test_exceptions_log_type_and_message_not_a_traceback")),
    # --- Slice 1 --------------------------------------------------------
    Rule("Slice 1 / A02", "Phone verification alone creates no party and no account",
         ("test_verify_phone_control_creates_no_account",
          "test_login_purpose_creates_no_account_when_none_exists",
          "test_otp_is_unauthenticated_and_creates_nothing")),
    Rule("Slice 1 / provider boundary",
         "The provider owns the challenge; TURAB stores none of it",
         ("test_turab_stores_no_challenge_state",
          "test_challenge_id_is_the_providers_verification_id",
          "test_attempt_limits_belong_to_the_provider",
          "test_a_provider_outage_is_503_not_a_rejection")),
    Rule("Slice 1 / fail closed",
         "An unestablished purpose never yields a session",
         ("test_an_unestablished_purpose_fails_closed",
          "test_a_rejected_code_changes_nothing",
          "test_an_unknown_verification_is_rejected")),
    Rule("Slice 1", "LOGIN activates only an account that already exists",
         ("test_login_activates_an_existing_invited_account",
          "test_login_does_not_resurrect_a_disabled_account")),
    Rule("Slice 1 / A01", "One phone reaches two parties without merging them",
         ("test_one_phone_can_reach_two_parties_without_merging",
          "test_the_same_number_in_a_different_format_is_the_same_contact_point",
          "test_reusing_a_contact_point_does_not_transfer_its_verified_control")),
    Rule("Slice 1 / B03", "Revoked consent authorizes nothing new; history survives",
         ("test_revoked_consent_cannot_bind", "test_revocation_leaves_history_intact",
          "test_revoking_twice_is_not_an_error")),
    Rule("Slice 1 / B01-B02", "Consent binds only to its own party, scope and resource",
         ("test_consent_of_party_a_cannot_bind_to_request_of_party_b",
          "test_purpose_must_equal_the_granted_scope",
          "test_property_binding_requires_an_active_party_property_relation",
          "test_property_binding_succeeds_with_an_active_relation",
          "test_an_expired_relation_does_not_authorize_a_property_binding")),
    Rule("§2.3 applied", "Idempotency is enforced on the commands that declare it",
         ("test_missing_idempotency_key_is_rejected",
          "test_same_key_same_payload_replays",
          "test_same_key_different_payload_is_409",
          "test_a_replay_creates_no_second_row")),
    Rule("§2.4 applied", "If-Match-Version is enforced; a stale version applies nothing",
         ("test_patch_requires_the_version_header",
          "test_patch_with_the_current_version_succeeds_and_bumps_it",
          "test_patch_with_a_stale_version_is_409_and_changes_nothing",
          "test_the_old_if_match_header_is_not_accepted")),
    Rule("Slice 1 / K01, K04", "Role boundaries and typed PATCH hold on the new surface",
         ("test_customer_cannot_read_a_party_internally",
          "test_reviewer_can_read_but_not_create",
          "test_patch_rejects_an_undeclared_field",
          "test_customer_cannot_create_a_consent_binding",
          "test_customer_cannot_revoke_another_partys_consent")),
    # --- Slice 1 object gate on the command surface (defect of 2026-09-19) --
    Rule("R4.4 / K01 applied",
         "A CUSTOMER cannot mutate a party that is not their own",
         ("test_customer_cannot_patch_another_partys_record",
          "test_customer_cannot_attach_a_phone_to_another_party",
          "test_customer_cannot_grant_consent_on_another_party")),
    Rule("R10.1 applied / decision 4",
         "Party creation is staff-only; a CUSTOMER cannot mint a party",
         ("test_customer_cannot_create_an_arbitrary_party",
          "test_staff_may_still_create_parties")),
    Rule("R3.1 applied",
         "A CUSTOMER with no party is authorized over nothing, not everything",
         ("test_a_customer_with_no_party_can_act_on_nothing",)),
    Rule("R4.4 positive",
         "The object gate still permits the legitimate caller",
         ("test_customer_may_patch_their_own_party",
          "test_customer_may_grant_consent_on_their_own_party",
          "test_staff_may_act_on_any_party")),
    Rule("R6.3a applied", "Every command refusal is audited",
         ("test_every_refusal_is_audited",)),
    Rule("R10.3 / Q6 applied",
         "The object gate is structural: a command route without one fails the build",
         ("test_every_command_route_performs_an_object_check",
          "test_the_guard_check_is_not_vacuous",
          "test_there_are_command_routes_to_check")),
    # --- Slice 1 timeline ---------------------------------------------------
    Rule("Slice 1 / timeline scope",
         "A timeline holds one party's interactions and nobody else's",
         ("test_the_timeline_holds_only_that_partys_interactions",
          "test_an_orphaned_interaction_belongs_to_nobody",
          "test_a_party_with_no_interactions_gets_an_empty_page")),
    Rule("R4.4 / R5.3b applied",
         "A list about an object still runs that object's gate",
         ("test_an_unknown_party_is_refused_not_answered_empty",
          "test_a_customer_cannot_read_any_timeline",
          "test_a_reviewer_may_read_it",
          "test_the_timeline_is_not_reachable_unauthenticated")),
    Rule("R9.1 applied",
         "An open contract schema is delegation, not permission: the field set "
         "is an allow-list and interaction metadata is outside it",
         ("test_interaction_metadata_never_reaches_the_response",
          "test_the_item_field_set_is_exactly_the_allow_list",
          "test_a_new_column_does_not_silently_reach_the_response")),
    Rule("PageMeta / PageSize",
         "Pagination partitions the timeline, is totally ordered, and is capped",
         ("test_pages_partition_the_timeline_without_overlap",
          "test_the_ordering_is_total_so_pages_cannot_repeat_a_row",
          "test_pagination_outside_the_contracts_bounds_is_rejected",
          "test_the_page_size_cap_is_the_contracts_maximum")),
    Rule("R6.3c / R6.3b applied",
         "The page is audited once, by shape and count, never by row",
         ("test_the_page_is_audited_once_not_per_row",
          "test_the_audit_records_the_query_shape_not_the_rows")),
    Rule("Slice 1 / A01 x A02",
         "A party contact-point link is not a login path",
         ("test_attaching_a_phone_to_a_party_creates_no_login_path",
          "test_a_shared_line_does_not_authenticate_as_the_party_that_shares_it")),
    Rule("D6 / baseline hygiene",
         "Version drift in any single claim is caught mechanically",
         ("test_a_consistent_package_passes",
          "test_drift_in_any_single_place_is_caught",
          "test_a_missing_artifact_is_an_error")),
    # --- migrations (R14.4-R14.7) -------------------------------------------
    Rule("R14.4", "The frozen schema IS the initial migration; it rebuilds an "
                  "empty environment and stamps at head",
         ("test_a_migration_rebuilds_an_empty_environment",
          "test_there_is_exactly_one_head")),
    Rule("R14.4 / R14.7",
         "The migrated catalog agrees with the static audit's own parse",
         ("test_the_migrated_catalog_matches_the_static_audit",)),
    Rule("R14.6", "A baseline that is not the frozen one refuses to migrate",
         ("test_the_migration_refuses_a_baseline_that_is_not_the_frozen_one",
          "test_the_declared_digest_is_the_frozen_one")),
    Rule("R14.4 / R14.5",
         "Autogenerate is refused; there is no metadata to diff the baseline against",
         ("test_autogenerate_is_refused",
          "test_env_declares_no_metadata_to_diff_against",
          "test_there_is_no_downgrade_from_the_baseline")),
    Rule("R14.4 stamp",
         "A database built from the frozen SQL is stamped at the BASELINE, so "
         "the baseline is not re-applied; the first upgrade then applies the "
         "later revisions and the second changes nothing",
         ("test_a_stamped_database_is_at_the_baseline_not_head",
          "test_the_first_upgrade_after_stamping_applies_the_later_revisions",
          "test_the_dev_reset_script_stamps_through_the_guard")),
    # --- CORRECTION-001 / decision D7 ---------------------------------------
    Rule("D7 / CORRECTION-001",
         "POST /parties succeeds for ADMIN and OPERATOR only",
         ("test_an_authorized_staff_role_creates_a_party",
          "test_a_customer_is_refused_403",
          "test_an_unauthenticated_caller_is_refused_401",
          "test_a_reviewer_is_also_refused")),
    Rule("D7 acceptance",
         "A refusal creates no party, no account and no role, and frees its key",
         ("test_a_refusal_creates_no_party_no_account_and_no_role",
          "test_a_refusal_claims_no_idempotency_record_in_its_own_scope",
          "test_the_refusal_is_audited")),
    Rule("D7 acceptance",
         "Idempotency and the customer's own REQUEST path are unaffected",
         ("test_idempotency_is_unchanged_for_an_authorized_caller",
          "test_the_key_is_still_required",
          "test_the_customer_may_still_create_their_own_request",
          "test_no_other_operation_lost_a_role")),
    Rule("DL-03 / R14.1",
         "A correction may only narrow, must name a decision, and the frozen "
         "package is never edited",
         ("test_a_correction_may_only_narrow",
          "test_a_correction_must_name_a_decision",
          "test_a_correction_cannot_empty_an_operation",
          "test_the_committed_correction_describes_the_contract_as_it_stands",
          "test_the_frozen_contract_is_not_edited",
          "test_the_policy_table_still_matches_the_contract_as_corrected",
          "test_the_correction_touched_exactly_one_operation")),
    Rule("Effective contract",
         "Frozen package + approved corrections is derived, current, and "
         "equals what is enforced",
         ("test_the_effective_contract_is_current",
          "test_the_effective_contract_matches_the_policy_table",
          "test_the_effective_contract_changes_nothing_else",
          "test_annotations_appear_only_where_a_correction_names_them",
          "test_the_adopted_workflow_is_recorded_in_the_effective_contract",
          "test_every_corrected_operation_carries_its_correction_identity",
          "test_the_api_inventory_is_generated_from_the_effective_contract")),
    Rule("D7 defence in depth",
         "The object gate on party creation is retained, not deleted as redundant",
         ("test_the_object_gate_on_party_creation_is_still_present",
          "test_customer_cannot_create_an_arbitrary_party")),
    # --- migration structural evidence --------------------------------------
    Rule("R14.4 structural",
         "The migrated database is structurally identical to the frozen schema, "
         "function bodies included",
         ("test_revision_0001_is_structurally_identical_to_the_frozen_schema",
          "test_the_fingerprint_notices_a_changed_function_body",
          "test_the_version_table_is_pinned_to_public")),
    Rule("R14.4 stamp guard",
         "A database that is not the baseline cannot be stamped as if it were",
         ("test_stamping_a_database_that_is_not_the_baseline_is_refused",
          "test_stamping_the_real_baseline_succeeds",
          "test_the_dev_reset_script_stamps_through_the_guard")),
    # --- Slice 2 ------------------------------------------------------------
    Rule("Slice 2 mandatory 1", "INTEREST never silently creates a REQUEST",
         ("test_recording_an_interest_creates_no_request",
          "test_no_application_code_creates_a_request_from_an_interest")),
    Rule("Slice 2 mandatory 2", "Criteria mutation bumps the request version",
         ("test_adding_a_criterion_bumps_the_request_version",
          "test_the_criterion_is_actually_stored")),
    Rule("Slice 2 mandatory 3",
         "Required/Preferred/Flexible are the buyer's word; no code path chooses one",
         ("test_importance_is_restricted_to_the_three_declared_values",
          "test_no_code_path_rewrites_importance_from_an_inference",
          "test_patch_cannot_reach_importance_fields")),
    Rule("Slice 2 mandatory 4",
         "A stale ACTIVE request becomes NEEDS_CONFIRMATION per the active policy",
         ("test_a_stale_active_request_becomes_needs_confirmation",
          "test_a_fresh_request_is_left_alone",
          "test_only_active_requests_are_moved",
          "test_a_never_confirmed_request_is_not_stale")),
    Rule("Slice 2 / §15.1",
         "The freshness window is read from the active policy, never hard-coded",
         ("test_the_threshold_comes_from_the_active_policy_not_from_code",
          "test_a_request_past_the_window_is_stale",
          "test_a_missing_policy_is_an_error_not_a_default",
          "test_staff_read_carries_derived_freshness")),
    Rule("Slice 2 mandatory 5", "An assisted request cannot be CLAIMED",
         ("test_the_management_pair_is_refused_when_incoherent",
          "test_the_database_refuses_it_too",
          "test_an_assisted_request_is_created_unclaimed",
          "test_an_assisted_record_cannot_be_created_claimed")),
    Rule("CORRECTION-002 / §5.2",
         "The adopted transition table is enforced; undefined edges are refused",
         ("test_the_documented_path_works_end_to_end",
          "test_an_undefined_transition_is_refused_not_guessed",
          "test_an_undefined_transition_is_refused_over_http",
          "test_an_active_request_may_be_paused_or_closed_directly")),
    Rule("CORRECTION-002 / reactivation",
         "Reactivation is the state command itself; it refreshes no "
         "confirmation, and reconfirming never resurrects PAUSED or CLOSED",
         ("test_reactivation_is_the_explicit_command_itself",
          "test_reactivation_does_not_refresh_the_confirmation",
          "test_reconfirming_does_not_resurrect_a_paused_or_closed_request")),
    Rule("CORRECTION-002 / closure reasons",
         "Closing requires an adopted REQUEST_CLOSURE reason; OTHER needs a note",
         ("test_the_adopted_closure_reasons_exist",
          "test_closing_requires_a_reason",
          "test_a_reason_from_another_category_is_refused",
          "test_the_other_closure_reason_requires_a_note",
          "test_closing_is_not_a_substitute_for_staleness_or_pausing",
          "test_the_closure_reason_migration_is_additive",
          "test_0002_body_re_executed_inserts_nothing_twice")),
    Rule("G-1 corrected",
         "The actor is distinguished from the source: channel, asserted party, "
         "whether a source was recorded, and the previous value",
         ("test_a_self_service_change_is_attributed_to_the_party",
          "test_a_staff_recorded_change_asserts_nothing_about_the_party",
          "test_the_absence_of_a_source_is_recorded_as_such",
          "test_a_recorded_source_is_carried_when_one_exists",
          "test_the_previous_value_is_recorded",
          "test_no_update_raises_the_verification_level")),
    Rule("G-5 corrected",
         "The freshness pass is an administrative command that must be RUN; "
         "re-running is safe and reconfirmed requests are untouched",
         ("test_the_freshness_command_moves_stale_requests",
          "test_running_it_twice_moves_nothing_the_second_time",
          "test_a_reconfirmed_request_is_left_alone_by_the_pass",
          "test_the_dry_run_changes_nothing",
          "test_nothing_in_the_application_calls_the_pass_by_itself")),
    Rule("R14.4 / revision ids",
         "Every revision id fits alembic_version.version_num",
         ("test_every_revision_id_fits_the_version_column",)),
    Rule("Slice 2 separation",
         "Data update, state transition and reconfirmation are three commands",
         ("test_a_data_update_does_not_touch_status_or_confirmation",
          "test_a_state_transition_does_not_touch_the_data_or_confirmation",
          "test_a_reconfirmation_does_not_change_what_the_buyer_wants",
          "test_reconfirming_returns_a_needs_confirmation_request_to_active",
          "test_the_three_commands_are_three_endpoints")),
    Rule("Slice 2 provenance",
         "A typed update records who said what, when, one observation per update",
         ("test_a_typed_update_records_who_said_what_and_when",
          "test_each_changed_field_gets_its_own_claim",
          "test_one_update_is_one_observation",
          "test_a_state_change_is_also_recorded")),
    Rule("CORRECTION-003 / contract x-authorization",
         "Claim eligibility is enforced: own party, own verified login contact "
         "point, and that point reaches the record's party",
         ("test_the_rightful_claimant_converts_the_record_in_place",
          "test_an_account_of_a_different_party_cannot_claim",
          "test_a_contact_point_of_another_account_does_not_prove_control",
          "test_staff_roles_alone_do_not_confer_the_right_to_claim")),
    Rule("CORRECTION-003 / DL-02",
         "A phone shared by two parties does not make one party the other",
         ("test_a_shared_phone_does_not_make_one_party_the_other",
          "test_a_customer_cannot_create_a_request_for_another_party",
          "test_a_shared_line_does_not_authenticate_as_the_party_that_shares_it")),
    Rule("CORRECTION-003 / concurrency",
         "Eligibility and state are checked inside the write transaction, under "
         "a row lock; a race yields one claim and no ambiguity",
         ("test_two_concurrent_claims_produce_one_claim_and_no_ambiguity",
          "test_a_second_eligible_claim_is_still_rejected")),
    Rule("CORRECTION-003 / no blocking trace",
         "A refused claim writes no claim event and does not block the rightful "
         "claimant",
         ("test_a_refused_attempt_does_not_block_the_rightful_claimant",)),
    Rule("CORRECTION-003 / fail closed",
         "PROPERTY claiming is refused until its eligibility rule is decided",
         ("test_property_claiming_fails_closed",)),
    Rule("Slice 2 / K01 applied",
         "A customer commands only their own request; staff reads are audited",
         ("test_a_customer_cannot_command_another_partys_request",
          "test_a_customer_cannot_read_a_request_internally",
          "test_the_staff_read_is_audited",
          "test_a_stale_version_applies_nothing")),
    Rule("Slice 2 registry",
         "Criteria are structured: an unknown code is refused, not stored",
         ("test_an_unknown_criterion_code_is_a_typed_error",)),
    Rule("STOP GATE B",
         "An operator can state what the buyer wants, what is hard vs preferred, "
         "and when it was last confirmed — from one staff read",
         ("test_stop_gate_b_a_staff_operator_can_understand_the_request",
          "test_the_gate_scenario_would_fail_if_importance_were_not_carried")),
    # --- independent review R-S2-01 .. R-S2-05 ------------------------------
    Rule("R-S2-01",
         "The version guard locks the row, so two patches holding the same "
         "version yield one success and one 409 on real PostgreSQL",
         ("test_two_patches_holding_the_same_version_yield_one_success_and_one_409",
          "test_the_refused_patch_leaves_the_value_it_tried_to_write_absent")),
    Rule("R-S2-02",
         "State and staleness decisions hold their conditions at write time, "
         "under two connections",
         ("test_reconfirm_racing_a_close_does_not_reopen_the_closed_request",
          "test_two_transitions_from_the_same_state_do_not_both_apply",
          "test_the_staleness_pass_does_not_mark_a_concurrently_reconfirmed_request",
          "test_the_staleness_pass_does_not_reopen_a_concurrently_closed_request")),
    Rule("R-S2-03 follow-up",
         "The slot collision is a typed 409 in BOTH branches, under a parent "
         "lock, with no partial change and no key consumed",
         ("test_moving_a_criterion_onto_an_occupied_slot_is_409",
          "test_the_refused_move_records_no_provenance_and_frees_its_key",
          "test_a_move_to_a_free_slot_still_succeeds",
          "test_two_concurrent_adds_of_the_same_slot_yield_one_success_and_one_409",
          "test_a_concurrent_move_onto_a_slot_being_taken_is_refused")),
    Rule("R-S2-05 follow-up",
         "An empty string is not a null, and a datetime without an offset is "
         "a 4xx rather than a 500",
         ("test_an_empty_free_text_field_is_accepted",
          "test_null_clears_a_nullable_field",
          "test_omitting_a_field_leaves_it_unchanged",
          "test_null_is_still_refused_for_a_non_nullable_field",
          "test_a_confirmation_without_a_timezone_is_refused",
          "test_a_historical_confirmation_with_an_offset_is_accepted",
          "test_a_future_confirmation_with_an_offset_is_still_refused")),
    # --- G3-7 / 0003: relation currency in the consent gate ---------------
    Rule("G3-7 / R4.6",
         "The property-scoped consent gate implements RFC-001 R4.6's currency "
         "predicate: a future, unstarted or expired relation backs nothing",
         ("test_a_current_relation_permits_a_property_consent_binding",
          "test_a_future_relation_is_refused",
          "test_a_relation_with_no_start_is_refused",
          "test_an_open_ended_relation_is_still_current",
          "test_an_expired_relation_is_refused",
          "test_no_relation_at_all_is_refused",
          "test_another_partys_relation_is_refused",
          "test_the_migrated_function_reads_valid_from")),
    Rule("R14.7 / gate attribution",
         "A gate log names the tree it ran against, and an uncommitted path is "
         "labelled by whether the gate READS it — derived from the call chain, "
         "not from a hand-kept list",
         ("test_the_gate_input_list_follows_the_scripts_the_gate_invokes",
          "test_the_contract_corrections_file_is_a_gate_input",
          "test_the_recorder_derives_its_labels_rather_than_declaring_them",
          "test_the_gate_recorder_takes_one_snapshot_for_the_count_and_the_list")),
    Rule("R14.4-R14.7 / baseline guarantee",
         "Revision 0001 is structurally identical to the frozen schema, with "
         "no delta permitted against it",
         ("test_revision_0001_is_structurally_identical_to_the_frozen_schema",
          "test_no_delta_is_ever_declared_against_the_baseline_revision")),
    Rule("R14.4-R14.7 / head guarantee",
         "head is the frozen baseline plus named, digested, approved deltas "
         "and no undeclared difference",
         ("test_head_is_the_baseline_plus_exactly_the_declared_deltas",
          "test_the_delta_check_catches_an_undeclared_structural_change",
          "test_every_delta_names_a_revision_object_reason_and_proving_test",
          "test_the_only_declared_delta_for_0003_is_the_consent_binding_function")),
    Rule("0003 migration safety",
         "Re-running is safe, stepwise equals direct, and downgrade is refused "
         "because reverting restores the weaker gate",
         ("test_0003_is_re_runnable",
          "test_building_from_0001_then_upgrading_head_matches_a_direct_upgrade",
          "test_0003_refuses_to_downgrade")),
    Rule("0004 under contention",
         "Two concurrent overlapping inserts leave exactly one row; the loser "
         "fails with SQLSTATE 23P01, on two connections with the wait witnessed",
         ("test_two_concurrent_overlapping_inserts_leave_exactly_one_row",)),
    Rule("0004 / btree_gist placement",
         "The extension is in public, and a pre-existing one elsewhere is "
         "refused before the constraint is added",
         ("test_btree_gist_is_installed_in_public",
          "test_0004_refuses_a_btree_gist_installed_outside_public")),
    Rule("R14.7 / fingerprint coverage",
         "The structural check sees a column precision change and an added "
         "function overload, which a type-name or bare-name view would miss",
         ("test_the_detector_catches_a_column_precision_change",
          "test_the_detector_catches_an_added_function_overload")),
    Rule("R-S3-P01 empty string on CREATE",
         "An empty free-text field survives creation as '' in the response and "
         "in the column, and is distinguishable from an omitted field",
         ("test_creating_with_an_empty_free_text_field_keeps_it_empty",
          "test_omitting_the_field_is_distinct_from_sending_it_empty",
          "test_a_zero_area_is_refused_rather_than_silently_dropped")),
    Rule("R-S3-P01 contract fidelity",
         "PropertyCreate refuses null for its omissible fields, the response "
         "omits them when absent, and carries no undeclared key",
         ("test_create_refuses_an_explicit_null_for_an_omissible_field",
          "test_create_accepts_a_null_canonical_location",
          "test_an_omitted_optional_field_is_absent_from_the_response",
          "test_the_response_carries_no_undeclared_key")),
    Rule("R-S3-P02 unknown location",
         "An unknown canonical_location_id is a typed 4xx, not a 500, and the "
         "refusal consumes no key and changes no row, version or trail",
         ("test_creating_with_an_unknown_location_is_a_typed_4xx",
          "test_the_refused_creation_consumes_no_idempotency_key",
          "test_patching_to_an_unknown_location_changes_nothing",
          "test_the_patch_command_declares_no_idempotency_key",
          "test_a_known_location_still_works")),
    Rule("G3-6 §6 / 0004",
         "At most one current relation per (party, property, relation_code), "
         "enforced in the database rather than only in the service",
         ("test_two_overlapping_relations_for_one_triple_are_refused",
          "test_a_relation_resumed_after_the_previous_one_ended_is_allowed",
          "test_a_different_relation_code_never_conflicts",
          "test_a_different_party_never_conflicts",
          "test_a_relation_with_no_start_still_participates_in_the_guard",
          "test_the_guard_is_a_database_constraint_not_a_service_check")),
    # --- Slice 3, step 1: the physical PROPERTY ---------------------------
    Rule("S3-1 PROPERTY create",
         "A customer creates a SELF_MANAGED property; assisted records are "
         "staff-created and UNCLAIMED; an incoherent management pair is refused",
         ("test_a_customer_creates_a_self_managed_property",
          "test_a_customer_cannot_create_an_assisted_property",
          "test_staff_create_an_assisted_unclaimed_property",
          "test_an_incoherent_management_pair_is_refused")),
    Rule("S3-1 / G3-6",
         "No party-property relation is inferred from creating a property, and "
         "a property observation names no party",
         ("test_creation_writes_no_party_property_relation",
          "test_a_property_claim_is_attributed_to_no_party")),
    Rule("S3-1 / G3-3",
         "Availability is not reachable through PATCH — refused by the contract "
         "model AND by the service, which names where it IS changed",
         ("test_patch_cannot_change_availability",
          "test_patch_cannot_change_a_create_only_field",
          "test_the_service_refuses_availability_even_without_the_model")),
    Rule("S3-1 R4.1/R4.2/R4.9/R4.10",
         "PROPERTY authority is the creator account or a recorded claim, "
         "account-scoped, resolved through an alias; a relation grants nothing",
         ("test_s10_a_customer_reads_a_property_they_created",
          "test_s12_a_relation_alone_grants_nothing",
          "test_s13_authority_resolves_through_an_alias_to_the_canonical",
          "test_s14_a_customer_cannot_read_an_assisted_unclaimed_property",
          "test_a_customer_cannot_patch_another_accounts_property")),
    Rule("S3-1 R6.2/R6.3",
         "The internal property read is staff-only, audited, and does not "
         "distinguish a missing property from an unauthorized one",
         ("test_a_customer_cannot_use_the_internal_property_read",
          "test_the_internal_read_is_audited",
          "test_the_customer_path_cannot_be_used_to_enumerate_properties",
          "test_a_customer_on_the_staff_path_is_refused_identically",
          "test_on_the_staff_path_an_unknown_property_is_403")),
    Rule("Concurrency evidence",
         "Interleaving is observed in pg_stat_activity or by ordering, and an "
         "unexpected worker error fails the assertions",
         ("test_an_unexpected_worker_error_fails_the_assertions",)),
    Rule("R-S2-03",
         "The criteria endpoint adds AND changes, by the contract's declared id",
         ("test_the_contracts_criterion_id_is_accepted",
          "test_changing_a_criterion_does_not_duplicate_it",
          "test_changing_a_criterion_bumps_the_request_version",
          "test_a_criterion_id_from_another_request_is_refused",
          "test_an_unknown_criterion_id_is_refused",
          "test_re_adding_the_same_slot_points_at_the_change_path",
          "test_the_change_is_recorded_with_its_previous_value")),
    Rule("R-S2-04",
         "Reactivation applies the active freshness policy; a future "
         "confirmation is refused and a historical one accepted",
         ("test_a_stale_paused_request_cannot_be_reactivated",
          "test_a_never_confirmed_paused_request_cannot_be_reactivated",
          "test_reconfirm_then_reactivate_is_the_two_step_path",
          "test_the_freshness_check_on_reactivation_reads_the_active_policy",
          "test_a_future_confirmation_is_refused",
          "test_a_historical_confirmation_is_still_accepted")),
    Rule("R-S2-05",
         "Input models match the contract; expected errors are 4xx, write "
         "nothing, consume no key and leak no database text",
         ("test_a_null_non_nullable_field_is_a_422_not_a_500",
          "test_an_unknown_enum_value_is_a_422_not_a_500",
          "test_an_incoherent_budget_pair_is_refused_on_create",
          "test_the_budget_pair_is_checked_on_the_merged_values",
          "test_a_refused_input_consumes_no_idempotency_key",
          "test_a_refused_input_leaks_no_database_text")),
    Rule("Slice 0", "Health is liveness; readiness checks the database and fails 503",
         ("test_health_is_liveness_only", "test_readiness_checks_the_database",
          "test_readiness_reports_503_when_the_database_is_unreachable")),
    # --- Slice 4: matching is staff-only; its reads are recorded -------------
    Rule("S4 / R9.2", "Matching is staff-only: a customer can neither run it nor read a "
         "match or a diagnostic, and no customer or public operation returns one",
         ("test_a_customer_cannot_run_matching", "test_a_customer_cannot_read_a_match",
          "test_a_customer_cannot_read_a_diagnostic",
          "test_no_customer_or_public_operation_returns_a_match_or_a_diagnostic")),
    Rule("S4 / R6.3", "A staff read of a match or of a diagnostic is an access record; "
         "an unknown id is refused as every staff read is, and recorded",
         ("test_a_match_read_is_recorded", "test_a_diagnostic_read_is_recorded",
          "test_an_unknown_match_is_refused_as_every_staff_read",
          "test_the_diagnostic_of_an_unknown_request_is_refused_as_every_staff_read")),
    # --- Slice 5, step 2: the human match review ---------------------------
    Rule("S5-2 / RFC-001 §2.1 / R6.3a",
         "Only ADMIN and REVIEWER review a match (maker–checker: not the OPERATOR); "
         "the reviewer is the subject; an unknown match id is 403 and recorded",
         ("test_only_admin_and_reviewer_may_review", "test_admin_and_reviewer_may_review",
          "test_an_unknown_match_is_403_and_recorded")),
    Rule("S5-2 / G5-3 (a)",
         "REJECTED and APPROVED are final, NEED_MORE_INFORMATION is not; a later "
         "review of a decided match is 409; the input is narrowed before any write "
         "and consumes no key",
         ("test_a_malformed_review_is_refused_before_any_write",
          "test_rejected_refuses_a_reason_outside_its_categories",
          "test_rejected_is_final", "test_a_match_with_an_opportunity_is_decided",
          "test_an_opportunity_decides_even_when_the_latest_review_is_not_final",
          "test_nmi_is_not_final", "test_an_inactive_reason_is_refused",
          "test_a_refused_review_does_not_consume_its_key")),
    Rule("S5-2 / API_CONTRACTS §2.3",
         "A review with the same key as a call committed while it waited on the "
         "match lock is answered by the key (replay, or IDEMPOTENCY_KEY_CONFLICT), "
         "not refused as decided; with another key the refusal stands",
         ("test_a_same_key_review_waiting_on_the_match_lock_is_answered_by_the_key",
          "test_a_replay_returns_the_original_and_writes_nothing_more")),
    Rule("S5-2 / G5-4 (a) / R6-1",
         "Each NEED_MORE_INFORMATION review raises one specific task; an unspecific "
         "reason, and ACTIONABLE_UNKNOWN without a specific next action, are refused",
         ("test_the_nmi_mapping_is_g5_4s_table", "test_nmi_raises_one_task_of_the_reasons_type",
          "test_the_task_title_is_fixed_and_never_the_reviewers_text",
          "test_two_nmi_reviews_give_two_tasks_each_linked_to_its_own_review",
          "test_nmi_refuses_a_reason_that_names_no_specific_task",
          "test_actionable_unknown_is_refused_without_a_specific_next_action",
          "test_actionable_unknown_refuses_every_unspecific_next_action")),
    Rule("S5-2 / §3.1 [R3-1]",
         "The match is locked first and each review is stamped strictly after every "
         "earlier one; the waiting review sees the first",
         ("test_an_equal_clock_reading_still_stamps_strictly_after",
          "test_a_previous_stamp_in_the_future_is_still_exceeded",
          "test_a5_the_waiting_review_committed_last_is_the_latest",
          "test_a_review_waiting_behind_a_rejection_is_refused_as_decided",
          "test_a3_twenty_sequences_end_with_the_last_decision")),
    Rule("S5-2/3 / writers",
         "Only the review command writes a review, and only the APPROVED review "
         "creates an opportunity (H03); NMI and REJECTED never do",
         ("test_only_the_review_command_writes_match_reviews_and_opportunities",
          "test_the_approved_review_is_the_one_writer_of_opportunities",
          "test_mandatory_3_there_is_no_generic_opportunity_creation",
          "test_nmi_and_rejected_never_write_an_opportunity")),
    # --- Slice 5, step 3: APPROVED and the one opportunity ------------------
    Rule("S5-3 / H02 / mandatory 2",
         "APPROVED is refused, before any write, unless the match was evaluated "
         "ELIGIBLE with all four gates PASS; the frozen trigger is the backstop",
         ("test_mandatory_2_a_gate_not_pass_is_refused_before_any_write",
          "test_mandatory_2_the_schema_refuses_the_same_when_the_service_check_is_bypassed")),
    Rule("S5-3 / G5-2 (a) / §3.7",
         "APPROVED requires the current evaluation of its offer and a VALID check "
         "of the facts now (the table, exhaustively); every failing fact is named",
         ("test_every_combination_is_the_worst_fact_and_names_every_failing_fact",
          "test_a_fact_that_changed_after_the_run_refuses_the_approval",
          "test_every_failing_fact_is_named_and_the_worst_decides",
          "test_a_needs_confirmation_request_is_matched_eligible_but_not_approved",
          "test_the_approval_is_accepted_exactly_when_the_check_is_valid",
          "test_a_fact_being_changed_is_waited_for_and_read_after_its_commit",
          "test_a_new_evaluation_supersedes_its_own_offers_match_only")),
    Rule("S5-3 / §3.3 / H04 / mandatory 6",
         "One open opportunity per request and canonical property: a second "
         "approval, an alias's open opportunity, an alias now, and two concurrent "
         "approvals are refused; the index is the backstop; a close frees the pair",
         ("test_mandatory_6_a_second_offers_match_is_refused_while_one_is_open",
          "test_mandatory_6_an_open_opportunity_on_an_alias_blocks_its_canonical",
          "test_mandatory_6_a_match_on_a_property_that_is_now_an_alias_is_refused",
          "test_mandatory_6_two_concurrent_approvals_of_one_pair_make_one_opportunity",
          "test_mandatory_6_the_index_backstop_maps_to_the_same_refusal",
          "test_mandatory_6_after_close_the_other_match_is_approvable")),
    Rule("S5-3 / G5-5 (a) / mandatory 1, 4",
         "The opportunity is NEW and VALID on the evaluated offer and context, with "
         "the offer's scope at approval; NMI then APPROVED keeps both decisions",
         ("test_approved_creates_one_opportunity_with_the_decided_content",
          "test_the_scope_is_the_offers_permission_scope_at_approval",
          "test_the_binding_recorded_is_offer_bound_before_property_bound",
          "test_mandatory_4_the_schema_refuses_another_initial_offer",
          "test_mandatory_1_nmi_then_approved_keeps_both_decisions",
          "test_mandatory_1_across_matches_of_one_pair")),
    Rule("S5-3 / §3.4 / R9.2 (stored)",
         "The stored why_real and known_differences hold only the decided codes per "
         "scope, without value, delta, claim or rule, whatever a claim says",
         ("test_only_the_decided_codes_are_ever_shown",
          "test_whether_a_claim_stands_behind_a_result_changes_nothing_shown",
          "test_each_shown_rule_reads_only_its_rendered_field_and_links_no_claim",
          "test_the_stored_content_follows_the_scope_and_carries_no_private_value")),
    # --- Slice 5, step 4: the reads and the match queue ---------------------
    Rule("S5-4 / G5-7 (a) / RFC-001 §4",
         "A customer reads an opportunity only through its request's party, and only "
         "once shared; otherwise the answer an unknown id gets; a relation grants nothing",
         ("test_an_unshared_opportunity_is_answered_as_an_unknown_id",
          "test_another_partys_opportunity_is_answered_as_an_unknown_id",
          "test_a_relation_to_the_property_grants_nothing")),
    Rule("S5-4 / G5-6 (a) / R9.5 / Appendix B",
         "The customer body is the frozen type at every scope: four property fields at "
         "SUMMARY_ONLY, the view less its free text above it, no contact in any "
         "field, numbers exact",
         ("test_the_customer_body_is_the_frozen_type_at_each_scope",
          "test_an_area_is_an_exact_json_number",
          "test_free_location_text_never_reaches_the_customer")),
    Rule("S5-4 / mandatory 5 / R8.2a / R9.3",
         "No seller expectation, claim, document value, staff field or rule reaches the "
         "customer at any scope; a claim or an expectation behind a result changes nothing "
         "shown; LOCATION is never named",
         ("test_no_private_value_reaches_the_customer_at_any_scope",
          "test_a_claim_behind_the_document_changes_nothing_the_customer_sees",
          "test_a_claim_behind_the_rooms_changes_nothing_the_customer_sees",
          "test_a_budget_decided_by_the_expectation_leaves_no_trace",
          "test_location_is_never_named")),
    Rule("S5-4 / R4-2",
         "An entry is withheld from the customer when its field's value changed since the "
         "evaluation, outcome changed or not, re-checked at each render; the stored row "
         "and the internal view are unchanged",
         ("test_the_withholding_follows_the_current_area",
          "test_a_changed_property_type_withholds_property_type_at_every_scope",
          "test_at_summary_only_an_area_change_cannot_show",
          "test_an_unknown_difference_stays_while_the_area_is_still_unknown",
          "test_the_withholding_compares_exact_values_and_fails_closed")),
    Rule("S5-4 / R6.2 / R6.3",
         "The internal opportunity read is staff-only and recorded; an unknown id is 403 "
         "and recorded",
         ("test_staff_read_the_stored_opportunity_and_the_read_is_recorded",
          "test_an_unknown_opportunity_is_403_for_staff_and_recorded",
          "test_a_customer_cannot_use_the_internal_read")),
    Rule("S5-4 / G5-11 / R6.3c",
         "The match queue holds the matches awaiting a decision, per offer, canonical, "
         "with G5-11's priority and reason; staff-only, audited once with its count",
         ("test_the_queue_holds_the_matches_awaiting_a_decision",
          "test_the_queue_keeps_each_offers_current_match_only",
          "test_a_match_with_an_opportunity_leaves_the_queue_whatever_its_latest_review",
          "test_an_aliased_propertys_match_leaves_the_queue",
          "test_the_queue_is_ordered_high_first_and_audited_once_with_its_count",
          "test_a_customer_cannot_read_the_match_queue")),
    # --- Slice 5, step 5: revalidate, share, close, the opportunity queue ---------
    Rule("S5-5 / x-roles / R6.3a",
         "Share is ADMIN and OPERATOR, revalidate and close add REVIEWER; a customer, the "
         "request's own party included, is refused and nothing is written; an unknown "
         "opportunity is 403 and recorded",
         ("test_the_roles_are_the_contracts",
          "test_an_unknown_opportunity_is_refused_and_recorded")),
    Rule("S5-5 / G5-9 / §3.7",
         "Revalidate is the one writer of validity and stores exactly what the check "
         "returns, not monotonic; only a VALID check confirms; the current binding is "
         "recorded; agreement with the approval at a pinned instant",
         ("test_revalidate_right_after_approval_is_valid_and_changes_no_validity",
          "test_with_the_clock_pinned_approval_and_revalidate_agree",
          "test_revalidate_stores_exactly_what_the_check_returns",
          "test_a_fact_changed_after_creation_is_recorded_by_revalidate",
          "test_validity_returns_to_valid_when_the_facts_do",
          "test_revalidate_records_the_current_binding_and_null_when_none",
          "test_revalidate_is_audited_once_with_its_actor")),
    Rule("S5-5 / G5-8 / H05 / B03 / R8.4",
         "A share checks the recorded validity, the facts now, the scope and the consent "
         "before any write; a refusal changes nothing, writes no audit row and consumes "
         "no key; the check is never persisted by a share",
         ("test_b03_h05_a_share_after_a_revocation_is_refused_and_changes_nothing",
          "test_a_stored_needs_confirmation_is_refused_until_revalidate_records_valid",
          "test_a_share_on_facts_that_are_not_valid_now_is_refused",
          "test_a_revoked_consent_and_another_failing_fact_answer_consent_revoked",
          "test_a_narrowed_scope_refuses_the_share_and_a_wider_one_does_not",
          "test_a_refused_share_consumes_no_key_and_the_same_key_is_evaluated_afresh",
          "test_share_writes_no_validity_binding_or_confirmation",
          "test_share_moves_new_to_shared_once_and_a_later_share_moves_activity_only")),
    Rule("S5-5 / G5-8 (iii)",
         "A CURRENT CONTACT_BEFORE_SHARING binding refuses the share; a revoked one does "
         "not; the share's own interaction is not a recorded contact",
         ("test_g5_8_iii_a_current_contact_before_sharing_binding_refuses_the_share",
          "test_g5_8_iii_an_interaction_recorded_by_a_share_is_not_a_recorded_contact")),
    Rule("S5-5 / R-S5-5-01",
         "A consent binding created while a share runs is serialized with it, on the offer "
         "and on the property: a binding waits for a held share, and a share waits for a "
         "binding in flight, reads it, and is refused without writing or consuming its key",
         ("test_r_s5_5_01_a_binding_created_while_a_share_is_held_waits_for_it",
          "test_r_s5_5_01_b_a_share_waits_for_a_binding_in_flight_and_reads_it",
          "test_a_matching_run_on_the_property_waits_for_a_held_share_and_completes",
          "test_an_approval_on_the_same_property_waits_for_a_held_share_and_both_succeed",
          "test_two_shares_on_one_property_serialize_and_both_succeed")),
    Rule("S5-5 / G5-8 (i)",
         "Each successful share writes one STATUS_CHANGE interaction with its channel, note, "
         "operator, opportunity and party; a replay or a refusal writes none; the note is in "
         "no audit row and no response",
         ("test_g5_8_i_a_share_writes_one_status_change_interaction",
          "test_g5_8_i_a_share_without_channel_or_note_records_nulls",
          "test_g5_8_i_each_successful_share_records_its_own_channel_and_note",
          "test_g5_8_i_a_replay_writes_no_second_interaction_and_a_refusal_none",
          "test_g5_8_i_the_note_is_kept_in_the_interaction_only",
          "test_g5_8_i_the_share_is_the_one_writer_of_interactions")),
    Rule("S5-5 / G5-10 note / review of 1f8a8df",
         "Each successful close writes one STATUS_CHANGE interaction with its reason and "
         "note; a revalidate writes one NOTE interaction only when a note is given; a "
         "replay or a refusal writes none; the note is in no audit row and no response",
         ("test_close_note_is_kept_in_one_status_change_interaction",
          "test_close_without_a_note_still_records_the_status_change",
          "test_close_from_shared_records_its_own_status_before",
          "test_close_note_replay_and_refusal_write_no_interaction",
          "test_revalidate_note_is_kept_in_one_note_interaction",
          "test_revalidate_without_a_note_writes_no_interaction",
          "test_revalidate_note_replay_and_refusal_write_no_interaction",
          "test_a_revalidate_note_is_not_a_recorded_contact")),
    Rule("S5-5 / G5-10",
         "Close takes one of the eight reasons and writes status, time, reason and "
         "activity together from NEW, SHARED or ENGAGED; CLOSED is final for every "
         "command; the real close frees the pair",
         ("test_close_from_new_writes_status_time_reason_and_activity_together",
          "test_close_from_shared_and_from_engaged_keeps_the_event_stamps",
          "test_a_close_reason_outside_the_eight_is_refused",
          "test_the_eight_are_the_seeded_category_opportunity_and_other",
          "test_closed_is_final_for_every_command",
          "test_a_close_waits_for_a_command_holding_the_opportunity_and_reads_its_result",
          "test_mandatory_6_the_real_close_frees_the_pair")),
    Rule("S5-5 / G5-12 B10",
         "No Slice 5 command writes current_offer_id: no UPDATE names it, and revalidate, "
         "share and close keep the evaluated offer when another ACTIVE offer exists",
         ("test_b10_static_no_update_of_an_opportunity_names_current_offer_id",
          "test_b10_the_offer_is_never_switched_by_any_command")),
    Rule("S5-5 / G5-11 (a) / R6.3c",
         "The opportunity queue holds the open INVALID, NEEDS_CONFIRMATION and unshared "
         "opportunities with G5-11's priority and reason, no time-based membership; "
         "staff-only, audited once with its count",
         ("test_the_queue_holds_exactly_the_three_cases_with_their_vocabulary",
          "test_an_unshared_invalid_opportunity_is_high_and_named_by_its_validity",
          "test_the_queue_has_no_time_based_membership",
          "test_the_queue_is_ordered_by_priority_then_creation",
          "test_the_queue_is_staff_only_and_audited_once")),
    # --- Slice 5, step 6: the carried limits, the red-team cases, STOP GATE E ---------
    Rule("S5-6 / L-S5-3a / G5-2",
         "Supersession is per policy: a later match under another policy supersedes "
         "nothing, for the approval and the queue; under the same policy it does",
         ("test_l_s5_3a_a_later_match_under_another_policy_supersedes_nothing",
          "test_l_s5_3a_a_later_match_under_the_same_policy_still_supersedes")),
    Rule("S5-6 / L-S5-3b",
         "No matching run commits between the approval's supersession check and its "
         "commit: a run waits for a held approval; an approval waits for a run in flight "
         "and is refused as superseded, writing nothing",
         ("test_l_s5_3b_a_run_while_an_approval_is_held_waits_for_it",
          "test_l_s5_3b_an_approval_waits_for_a_run_in_flight_and_is_refused_superseded",
          "test_a_revalidate_waits_for_a_request_writer_and_reads_its_commit")),
    Rule("S5-6 / E04 / K05",
         "Consolidating two properties with real open opportunities raises one task "
         "naming the duplicate and closes nothing; each Slice 5 POST replays and a "
         "changed body on its key is 409",
         ("test_e04_consolidation_with_two_real_open_opportunities_surfaces_work_and_closes_none",
          "test_k05_each_slice_5_post_replays_and_a_changed_body_is_409")),
    Rule("S5-6 / trigger-level, not K06",
         "Trigger-level refusals of a change or delete of a review or an opportunity, never "
         "counted as K06. K06's status is `docs/gate/K06_EVIDENCE.md`'s alone",
         ("test_trigger_level_a_review_row_cannot_be_changed_or_deleted",
          "test_the_frozen_delete_guard_is_unchanged")),
    Rule("S5-6 / STOP GATE E",
         "One SALE over HTTP from a new party to the customer's view, reconstructed; the "
         "generator refuses a missing, failed or unbound proof, a new writer and a general "
         "opportunity create",
         ("test_stop_gate_e_a_sale_from_a_new_party_to_the_customer_view_over_http",
          "test_e_a_mapped_test_that_is_absent_is_a_problem",
          "test_e_an_unbound_report_is_not_evidence",
          "test_e_a_new_writer_is_a_problem",
          "test_e_a_general_opportunity_create_is_a_problem",
          "test_e_a_proof_of_another_transaction_type_is_a_problem")),
    # --- Slice 6, step 2: the task list and the completion --------------------------
    Rule("S6-2 / §6.3 / R6.3a",
         "The task list and the completion are staff-only: ADMIN, OPERATOR and REVIEWER "
         "each allowed; a customer refused 403 and recorded, writing nothing; anonymous "
         "refused 401",
         ("test_each_staff_role_lists_and_completes",
          "test_a_customer_is_refused_both_and_the_refusal_is_recorded",
          "test_an_anonymous_caller_is_refused_both")),
    Rule("S6-2 / R6.3a",
         "A completion on an unknown task is 403 OBJECT_NOT_AUTHORIZED, and the denial is "
         "recorded with its kind and id",
         ("test_an_unknown_task_is_403_and_the_denial_is_recorded",)),
    Rule("S6-2 / G6-9 / R6.3c / R9.3",
         "The list returns every writer's tasks, audited once with its count; no seller "
         "expectation, claim value or free text reaches it",
         ("test_the_list_read_is_audited_once_with_its_count",
          "test_every_writers_task_is_listed_and_no_payload_carries_a_private_value",
          "test_assigned_to_me_keeps_the_callers_tasks_only")),
    Rule("S6-2 / G6-8 (iv) / F6-18",
         "The completion locks the task, then the cited observation FOR SHARE, before its "
         "event: a change after the lock waits and is refused; one before it is the body "
         "cited; a delete before it is a typed 422 that writes nothing",
         ("test_the_task_is_locked_before_the_observation",
          "test_r2a_r2c_a_change_after_the_lock_waits_and_is_refused",
          "test_r2b_an_update_before_the_lock_is_the_body_cited",
          "test_r2d_a_delete_before_the_lock_is_refused_typed_writing_nothing")),
    Rule("S6-2 / G6-8 (i), (v), (vii) / §3.6 / §3.7 / I02 / K05",
         "One transaction appends the event and marks the task DONE, or neither; a closed "
         "task is 409 and stays as it is; a second concurrent completion is refused; no "
         "fact changes; both rows audited, the note withheld; a replay writes nothing",
         ("test_a_completion_appends_its_event_and_marks_the_task_done",
          "test_i02_a_failure_between_the_two_writes_leaves_neither",
          "test_a_closed_task_is_409_and_nothing_is_written",
          "test_a_second_concurrent_completion_waits_and_is_refused",
          "test_information_obtained_changes_no_fact",
          "test_both_rows_are_audited_and_the_note_is_withheld",
          "test_k05_a_replay_returns_the_first_response_and_writes_nothing")),
    Rule("S6-2 / CORRECTION-005 / F6-19",
         "The completion's body is the effective contract's: the route refuses exactly "
         "what the effective schema refuses; the enum is the active TASK_OUTCOME codes; "
         "the extended loader narrows only",
         ("test_the_route_refuses_exactly_what_the_effective_schema_refuses",
          "test_the_enum_is_the_active_task_outcome_codes_of_the_database",
          "test_the_extended_loader_refuses",
          "test_a_component_another_operation_also_uses_is_refused")),
    # --- Slice 7, step 2: the staff thread and the staff message --------------------
    Rule("S7-2 / §1 / R5.3b / R6.3a",
         "The thread and the message commands are ADMIN and OPERATOR only: each allowed; a "
         "reviewer and a customer refused 403, writing nothing; anonymous refused 401; a "
         "message on an unknown thread is 403 OBJECT_NOT_AUTHORIZED, recorded with its kind "
         "and id",
         ("test_admin_and_operator_create_a_thread_and_a_message",
          "test_a_reviewer_and_a_customer_are_refused_both_writing_nothing",
          "test_an_anonymous_caller_is_refused_both",
          "test_an_unknown_thread_is_403_and_the_denial_is_recorded")),
    Rule("S7-2 / G7-6 / mandatory test 3 / CORRECTION-006",
         "A thread's links are checked at creation by the service: a party is required; "
         "every id names a row; a named opportunity is a SALE, checked; the party is the "
         "opportunity's buyer or seller, the request's party, or an offer's party of the "
         "property; a link the opportunity lacks is refused; the links are frozen after",
         ("test_correction_006_a_thread_without_a_party_is_refused",
          "test_rule_4_an_id_naming_no_row_is_refused_by_field",
          "test_rule_0_a_named_opportunity_must_be_a_sale",
          "test_rule_1_the_opportunitys_buyer_and_seller_are_accepted_with_its_own_links",
          "test_rule_1_a_link_the_opportunity_does_not_have_is_refused",
          "test_rule_2_a_request_without_an_opportunity_needs_its_own_party",
          "test_rule_3_a_property_without_an_opportunity_needs_one_of_its_offers_party",
          "test_the_links_are_frozen_after_creation")),
    Rule("S7-2 / CORRECTION-006",
         "The thread's body is the effective contract's: the route refuses exactly what the "
         "effective schema refuses; the extended loader narrows only",
         ("test_the_route_refuses_exactly_what_the_effective_schema_refuses",
          "test_the_effective_body_is_the_frozen_component_with_party_id_required_and_not_null",
          "test_the_anyof_extension_refuses_what_would_not_narrow")),
    Rule("S7-2 / G7-3",
         "A WHATSAPP thread's reference is scoped and held by one thread: an unscoped one is "
         "422, a taken one 409, also when taken between the check and the write; other "
         "channels are free",
         ("test_g7_3_an_unscoped_whatsapp_reference_is_refused",
          "test_g7_3_a_taken_whatsapp_reference_is_409_and_other_channels_are_free",
          "test_g7_3_a_reference_taken_after_the_check_is_the_same_409")),
    Rule("S7-2 / G7-4 / J02 / mandatory test 2",
         "A provider message identity is global: a reference only in a WHATSAPP thread, its "
         "provider set by the service, never on an INTERNAL message; a recorded reference is "
         "409 in any thread, also when recorded between the check and the write",
         ("test_g7_4_an_internal_message_carries_no_reference",
          "test_g7_4_a_reference_outside_a_whatsapp_thread_is_refused",
          "test_g7_4_in_a_whatsapp_thread_the_service_sets_the_provider",
          "test_g7_4_a_recorded_reference_is_409_in_any_thread",
          "test_g7_4_a_reference_recorded_after_the_check_is_the_same_409")),
    Rule("S7-2 / G7-16 (i), (ii), (iii), (v)",
         "A staff message is OUTBOUND or INTERNAL; an OUTBOUND keeps the status it states, an "
         "INTERNAL states none but UNKNOWN; metadata is absent or empty (but a "
         "CONFIRMATION_LINK's, since step 4); the types G7-10 gives a meaning are INTERNAL "
         "and PHONE only (reserved until step 4)",
         ("test_i_inbound_is_refused",
          "test_ii_an_outbound_message_keeps_the_status_it_states",
          "test_ii_an_internal_message_states_no_status_but_unknown",
          "test_iii_metadata_is_absent_or_empty_and_the_service_writes_its_own",
          "test_v_the_types_g7_10_gives_a_meaning_are_internal_phone_only",
          "test_v_any_other_type_is_free_text_and_text_is_the_default")),
    Rule("S7-2 / G7-9 / J03",
         "No content is stored without the archive consent of the thread's party, bound to "
         "the thread and current, read FOR SHARE: a revocation in flight is waited for, then "
         "seen; a staff message with content is otherwise refused, writing nothing",
         ("test_g7_9_content_without_the_archive_consent_is_refused",
          "test_g7_9_with_the_archive_consent_content_is_archived",
          "test_g7_9_a_consent_that_does_not_hold_archives_nothing",
          "test_g7_9_an_internal_note_is_held_to_the_same_rule",
          "test_g7_9_a_revocation_in_flight_is_waited_for_then_seen")),
    Rule("S7-2 / R-S7-2-01 / G7-9 (3)",
         "A consent binding in flight and a message are serialized by the thread row "
         "(fk_consent_binding_thread's FOR KEY SHARE against the message's FOR UPDATE): a "
         "message holding the thread makes the binding wait, and stores no content; a "
         "binding inserted and held makes the message wait, which then sees it if committed "
         "and archives, and is refused if rolled back; responses, rows and keys asserted",
         ("test_r_s7_2_01_a_message_holding_the_thread_makes_a_new_binding_wait",
          "test_r_s7_2_01_a_binding_in_flight_makes_the_message_wait_then_is_seen")),
    Rule("S7-2 / G7-16 (iv)",
         "The thread row is locked FOR UPDATE before the message is inserted: two concurrent "
         "messages serialize on it and last_message_at keeps the later time, in either order",
         ("test_iv_last_message_at_moves_to_the_later_time_only",
          "test_iv_two_concurrent_messages_serialize_on_the_thread_and_keep_the_later")),
    Rule("S7-2 / G7-11 / G7-16 (vi) / K05",
         "Threads and messages are audited, the content withheld and absent from logs; no "
         "refusal carries a row id or database text; a replay writes nothing",
         ("test_g7_11_the_content_never_reaches_the_audit_log_or_a_log",
          "test_no_refusal_carries_an_id_or_database_text",
          "test_a_thread_is_audited_and_a_replay_writes_nothing",
          "test_a_message_and_its_thread_move_are_audited_and_a_replay_writes_nothing")),
    # --- Slice 7, step 3: the webhook (G7-2, G7-17, CORRECTION-007, CORRECTION-008) -------
    Rule("S7-3 / R10.4",
         "The webhook stays in the closed list of six public operations and reads no bearer: "
         "the relay's signature alone decides",
         ("test_the_webhook_stays_in_the_closed_public_list_and_reads_no_bearer",)),
    Rule("S7-3 / G7-17 (ii) / CORRECTION-008",
         "A missing or empty signing secret is 503 WEBHOOK_NOT_READY with no event row and "
         "nothing written, after the size and before the signature, logged without the body",
         ("test_ii_a_missing_or_empty_secret_is_503_with_no_event_row",
          "test_ii_the_503_comes_after_the_size_and_before_the_signature")),
    Rule("S7-3 / S41 / G7-17 (ii) / R10.5",
         "A missing or wrong relay signature is 401 before any write: sha256= and 64 "
         "lower-case hex of the HMAC over the raw bytes under the UTF-8 secret, compared in "
         "constant time. It proves the relay's origin, not Meta's",
         ("test_ii_s41_a_missing_or_wrong_signature_is_401_writing_nothing",
          "test_ii_the_signature_is_over_the_raw_bytes",
          "test_ii_the_secret_is_read_as_utf_8",
          "test_ii_the_signature_is_compared_in_constant_time")),
    Rule("S7-3 / G7-15 / G7-17 (iii)",
         "Before T1, in order: a body over 64 KiB is 400 (on Content-Length, compared "
         "without an unbounded conversion, and while reading); the signature; an invalid envelope or a known type's missing or mistyped "
         "key is 400, a time without a zone included; each writes nothing; an unknown type "
         "is stored, then IGNORED",
         ("test_g7_15_a_body_over_64_kib_is_400_and_one_of_64_kib_is_read",
          "test_g7_15_the_limit_holds_without_a_content_length",
          "test_g7_15_a_false_content_length_does_not_pass_the_limit",
          "test_g7_15_a_declared_length_over_the_limit_is_refused_before_reading",
          "test_g7_15_the_declared_length_is_compared_without_an_unbounded_conversion",
          "test_g7_15_an_overlong_declared_length_is_400_unread_and_writes_nothing",
          "test_g7_15_a_small_body_under_an_odd_declared_length_is_processed",
          "test_iii_the_order_size_signature_envelope",
          "test_iii_an_invalid_envelope_is_400_writing_nothing",
          "test_iii_a_known_type_with_a_missing_or_mistyped_key_is_400",
          "test_iii_an_rfc_3339_instant_with_a_zone_is_accepted",
          "test_iii_an_unknown_type_is_stored_then_ignored")),
    Rule("S7-3 / G7-9 / J03",
         "The event store holds the allow-list only, never content; a webhook message keeps "
         "its content only under the archive consent of the thread's party, bound and "
         "current, and is otherwise stored without it (NO_ARCHIVE_CONSENT); no content, "
         "signature, secret or envelope reference reaches a log, an access record or an "
         "answer",
         ("test_g7_9_1_the_event_store_holds_the_allow_list_only",
          "test_g7_9_a_message_without_the_archive_consent_is_stored_without_content",
          "test_g7_9_with_the_archive_consent_the_content_is_archived",
          "test_g7_9_a_webhook_content_under_a_consent_that_does_not_hold_is_withheld",
          "test_a_message_without_content_carries_no_withheld_reason",
          "test_j03_nothing_of_the_body_reaches_a_log_or_an_access_record")),
    Rule("S7-3 / G7-3 / G7-4 / J02 / mandatory test 2",
         "A message is an INBOUND message of the WHATSAPP thread holding its thread_ref, "
         "else IGNORED UNKNOWN_THREAD; a recorded reference is IGNORED MESSAGE_REF_TAKEN in "
         "any thread, also when recorded between the check and the insert, with no row; the "
         "thread is locked before the insert, so a new binding waits for it, and moves to "
         "the later time only",
         ("test_g7_3_a_message_is_an_inbound_message_of_its_whatsapp_thread",
          "test_g7_3_a_thread_ref_of_no_whatsapp_thread_is_ignored",
          "test_g7_4_mandatory_test_2_a_recorded_reference_is_ignored_in_any_thread",
          "test_g7_4_a_reference_recorded_after_the_check_is_the_same_ignored",
          "test_g7_16_iv_the_thread_moves_to_the_later_time_only",
          "test_g7_16_iv_the_thread_is_locked_before_the_message_is_inserted",
          "test_g7_16_iv_a_webhook_holding_the_thread_makes_a_new_binding_wait")),
    Rule("S7-3 / G7-5",
         "A status event applies only G7-5's transitions, checked on the message read FOR "
         "UPDATE before the UPDATE, "
         "equal to 0008 part B's set; any other, a same status included, is IGNORED "
         "STATUS_TRANSITION_NOT_ACCEPTED; a status for no message is IGNORED UNKNOWN_MESSAGE",
         ("test_g7_5_an_accepted_transition_updates_the_message_and_is_audited",
          "test_g7_5_another_transition_is_ignored_and_writes_nothing",
          "test_g7_5_the_table_is_the_triggers",
          "test_g7_5_a_status_change_in_flight_is_waited_for_then_seen",
          "test_g7_5_a_status_for_no_recorded_message_is_ignored",
          "test_g7_5_a_webhook_message_takes_its_statuses")),
    Rule("S7-3 / S42 / J01 / mandatory test 1 / G7-2 (v)",
         "A replay of a PROCESSED or IGNORED event is an empty 200 and writes nothing; the "
         "same envelope delivered concurrently makes one event and one message",
         ("test_s42_a_replay_of_a_completed_event_is_200_and_writes_nothing",
          "test_s42_a_replay_of_an_ignored_event_writes_nothing",
          "test_mandatory_test_1_concurrent_deliveries_make_one_message")),
    Rule("S7-3 / G7-2 (iv) / CORRECTION-007",
         "The four failure tests: a failure in processing is FAILED PROCESSING_FAILED in the "
         "same T2, nothing of it kept, answered 500 WEBHOOK_PROCESSING_FAILED without "
         "exception text; a stop after T1 is completed once by a redelivery, with content, "
         "or by the recovery, without; a failure of the status update loses T2 whole; a "
         "replay during the claim is 200 and writes nothing. A T1 that raised, before or "
         "after its COMMIT took effect, is CORRECTION-008's 503; a T2 whose COMMIT's answer "
         "is lost is CORRECTION-007's 500; each redelivery makes no second message",
         ("test_iv_1_a_failure_in_processing_is_failed_with_its_code_and_answers_500",
          "test_iv_1_a_python_exception_in_processing_is_failed_likewise",
          "test_iv_2_a_stop_after_t1_is_completed_by_a_redelivery",
          "test_iv_2_a_stop_after_t1_is_completed_by_the_recovery_without_content",
          "test_iv_3_a_failure_of_the_status_update_loses_t2_whole",
          "test_iv_4_a_replay_while_t2_holds_the_claim_is_200_and_writes_nothing",
          "test_iv_t1_failing_before_its_commit_is_503_then_a_redelivery_completes_it",
          "test_iv_t1_whose_commit_answer_is_lost_is_503_then_a_redelivery_completes_it_once",
          "test_iv_t2_whose_commit_answer_is_lost_is_500_then_a_redelivery_is_a_replay")),
    Rule("S7-3 / review of 3dfb717",
         "archived_at alone refuses nothing: an archived thread is resolved by its reference "
         "and its consent checked as any other, its archived_at unchanged (0008 freezes it)",
         ("test_archived_at_alone_refuses_nothing",)),
    # --- Slice 7, step 4: interactions, the backfill, the timeline, the link (G7-18) ----
    Rule("S7-4 / G7-8 (a) / G7-18 (i)-(iii) / G7-11",
         "Each message writes one interaction in its own transaction: NOTE for INTERNAL, "
         "else by the thread's channel (OTHER for WEB and OTHER); the thread's links, the "
         "message's time, the sender as operator, a fixed summary, metadata the message's "
         "id alone; audited with the command's actor or none, the summary withheld",
         ("test_i_an_outbound_message_writes_its_channels_interaction",
          "test_i_an_internal_message_is_a_note_in_every_channel",
          "test_iii_the_interaction_carries_the_threads_links_and_the_messages_time",
          "test_iii_a_webhook_message_writes_an_inbound_interaction_with_no_operator")),
    Rule("S7-4 / G7-18 (iv) / J01 / mandatory test 1",
         "Within the service's paths, one interaction per message: a refused message, a "
         "failed webhook processing, an IGNORED event and every replay write none; no "
         "message has two. Not a database constraint",
         ("test_iv_a_webhook_replay_and_an_ignored_event_write_no_interaction",
          "test_iv_a_failed_webhook_processing_leaves_no_interaction",
          "test_iv_a_refused_staff_message_writes_no_interaction",
          "test_iv_a_replayed_staff_command_writes_no_second_interaction",
          "test_ix_no_message_has_two_interactions_and_each_names_an_existing_message")),
    Rule("S7-4 / G7-17 (i) / G7-18 (iv), (v)",
         "The backfill writes one interaction per earlier message, actor-less, its "
         "created_at its own time; a re-run writes none; two at once serialize on the "
         "advisory lock; one concurrent with a message makes no duplicate; it prints "
         "counts only; it runs READ COMMITTED whatever the connection's default, and "
         "refuses to write under another level (R-S7-4-01)",
         ("test_v_the_backfill_writes_one_interaction_per_earlier_message_and_a_rerun_none",
          "test_v_two_backfills_at_once_write_each_interaction_once",
          "test_v_a_backfill_concurrent_with_a_message_makes_no_duplicate",
          "test_v_the_backfill_script_prints_counts_only",
          "test_v_the_backfill_runs_read_committed_whatever_the_connections_default",
          "test_v_two_backfills_on_a_repeatable_read_default_write_each_interaction_once",
          "test_v_the_backfill_refuses_to_write_under_another_level")),
    Rule("S7-4 / G7-8 (a) / G7-18 (vi) / G7-9 / R9.5",
         "A message item carries one added key, message, with exact keys for ADMIN, "
         "OPERATOR and REVIEWER; body_text and media_ref only when archived and still "
         "readable (J03 below); every other "
         "item keeps Slice 1's exact keys; interactions.metadata stays withheld; the "
         "status is read live; a customer reads no timeline",
         ("test_vi_an_unarchived_message_shows_no_content_to_any_role",
          "test_vi_webhook_content_withheld_at_write_is_absent_for_every_role",
          "test_vi_archived_content_is_shown_to_every_role",
          "test_vi_an_archived_message_without_media_shows_both_keys",
          "test_vi_any_other_interaction_keeps_slice_1s_exact_keys",
          "test_vi_the_delivery_status_is_read_live",
          "test_vi_a_customer_still_cannot_read_a_timeline")),
    Rule("S7-4 / G7-10 / G7-18 (vii), (viii) / mandatory test 4",
         "A phone decision is linked to a later written confirmation: INTERNAL, PHONE "
         "only; the link's metadata exactly its two uuids; the decision an INTERNAL "
         "PHONE_DECISION of the thread; the observation a MESSAGE of the thread's party, "
         "timed, not before the decision; both read FOR SHARE; each refusal before any "
         "write or key; an inbound decision never linkable; valid at its writing only",
         ("test_vii_mandatory_test_4_a_phone_decision_is_linked_to_a_later_written_confirmation",
          "test_vii_an_observation_at_the_decisions_time_is_accepted_and_links_may_repeat",
          "test_vii_a_links_metadata_must_be_exactly_its_two_uuids",
          "test_vii_metadata_on_any_other_type_is_still_refused",
          "test_vii_a_phone_decision_and_a_link_are_internal_and_phone_only",
          "test_vii_the_decision_must_be_an_internal_phone_decision_of_this_thread",
          "test_viii_an_inbound_phone_decision_is_never_linkable",
          "test_vii_the_observation_must_be_linkable",
          "test_vii_a_link_with_content_needs_the_archive_consent",
          "test_vii_a_change_to_the_observation_in_flight_is_waited_for_then_seen",
          "test_vii_the_link_is_valid_at_its_writing_only")),
    Rule("S7-3 / G7-2 (v)",
         "The operator recovery command re-runs T2 on FAILED events and on RECEIVED ones "
         "older than 5 minutes, skips a held row, and prints counts only",
         ("test_recovery_completes_a_failed_event_and_skips_a_fresh_received_one",
          "test_recovery_skips_a_row_another_processor_holds",
          "test_t2_on_a_final_event_is_final_and_writes_nothing",
          "test_the_recovery_script_prints_counts_only")),
    Rule("S7-3 / G7-11 / G7-17 (vii)",
         "The webhook's message insert and the thread's actual move are audited with a NULL "
         "actor, the content withheld; the event is not audited twice; one access record per "
         "answer",
         ("test_vii_the_message_and_the_thread_move_are_audited_with_a_null_actor",
          "test_vii_a_thread_not_moved_is_not_audited",
          "test_j03_nothing_of_the_body_reaches_a_log_or_an_access_record")),
    Rule("S7-3 / CORRECTION-007 / CORRECTION-008 / G7-17 (vi)",
         "The two added responses are exactly the entries', annotated, the frozen operation "
         "unchanged; each code is a ProblemCode of its status; the loader refuses what is not "
         "one error response added to one (operation, status)",
         ("test_the_effective_operation_is_the_frozen_one_with_the_two_responses",
          "test_each_code_is_a_problem_code_of_the_entrys_status",
          "test_the_loader_refuses_what_is_not_one_added_error_response",
          "test_the_loader_refuses_a_status_the_operation_already_declares",
          "test_the_loader_refuses_a_package_whose_statuses_changed")),
    # --- Slice 7, step 5: the mandatory and red-team tests end to end (G7-19) ------------
    Rule("S7-5 / §6.1 / J01 / S42 / mandatory test 1",
         "Over HTTP, one signed envelope delivered twice, eight times at once, or again "
         "after a FAILED processing makes one event, one message and one interaction",
         ("test_mandatory_1_the_same_envelope_twice_makes_one_event_one_message_one_interaction",
          "test_mandatory_1_concurrent_deliveries_make_one_event_one_message_one_interaction",
          "test_mandatory_1_a_failed_event_is_completed_by_the_redelivery_once")),
    Rule("S7-5 / §6.1 / J02 / mandatory test 2",
         "Over HTTP, a provider reference recorded in one thread is IGNORED by the webhook "
         "and 409 for staff in another, writing nothing and no key; a reference without a "
         "provider is refused by the service and by 0008 (constraint level, not K06)",
         ("test_mandatory_2_staff_first_then_the_webhook_into_another_thread_writes_nothing",
          "test_mandatory_2_the_webhook_first_then_staff_into_another_thread_is_409",
          "test_mandatory_2_the_null_provider_path_is_refused_by_the_service_and_by_0008")),
    Rule("S7-5 / §6.1 / mandatory test 3",
         "Over HTTP, the seller's thread naming the buyer's SALE opportunity is accepted, an "
         "inconsistent link refused writing nothing, the links frozen (trigger level)",
         ("test_mandatory_3_the_sellers_thread_about_the_buyers_opportunity_is_accepted_and_frozen",)),
    Rule("S7-5 / §6.1 / mandatory test 4",
         "Over HTTP, a phone decision, a later written confirmation (the observation "
         "command) and their link; the decision and the link read back through the "
         "timeline, each as a NOTE (the party is set up in SQL)",
         ("test_mandatory_4_over_http_the_decision_the_confirmation_the_link_and_the_timeline",)),
    Rule("S7-5 / §6.2 / J03 / S41 / K05",
         "Content reaches a message and the timeline only under the archive consent, never "
         "the event store; an unsigned or missigned delivery writes nothing (the relay's "
         "origin, not Meta's); each staff POST replays and refuses another body on its key",
         ("test_j03_content_reaches_the_timeline_only_under_the_consent",
          "test_s41_an_unsigned_or_missigned_delivery_writes_nothing",
          "test_k05_the_thread_command_replays_and_refuses_another_body_on_its_key",
          "test_k05_the_message_command_replays_and_refuses_another_body_on_its_key")),
    # --- Slice 8, step 5: the mandatory tests end to end (plan §6.1, §6.4) ------------------
    Rule("S8-5 / §6.1 / §3.1 / mandatory test 1",
         "Over HTTP, a Facebook or Ouedkniss discovery of either kind, walked through every "
         "status short of CONSENTED and closed, writes no record in any table; the "
         "conversion is refused at each status; CONSENTED needs a current grant of the "
         "party; a PROPERTY lead becomes a property by the conversion alone, with no offer; "
         "CONSENTED with a grant revoked since refuses",
         ("test_mandatory_1_a_discovery_walked_short_of_consent_becomes_no_record",
          "test_mandatory_1_consent_is_reached_only_with_a_current_grant_of_the_party",
          "test_mandatory_1_a_property_is_made_only_by_consent_and_the_conversion",
          "test_mandatory_1_consented_is_history_a_grant_revoked_since_refuses_the_conversion")),
    Rule("S8-5 / §6.2 / A03 / §3.5",
         "Only contact, consent and the conversion make a request: RAW, ASSISTED, UNCLAIMED, "
         "its grant bound; of every table only the conversion's own change: no account, "
         "role or contact point for the party",
         ("test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account",)),
    Rule("S8-5 / §6.1 / §3.2 / C02 / mandatory test 2",
         "Over HTTP, an interest on a listed property is one ACTIVE interests row and "
         "nothing else; it replays, and a new key is 409 writing nothing; one operation, "
         "asked for by id, converts an interest, and one service updates one",
         ("test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest",
          "test_mandatory_2_only_the_explicit_operation_converts_an_interest")),
    Rule("S8-5 / §6.1 / §3.3 / C05 / mandatory test 3",
         "Over HTTP, from the discovery to the claim, the converted request is claimed in "
         "place: the same id, one claim event, no copy; a PROPERTY claim is 403 "
         "CLAIM_NOT_ELIGIBLE writing nothing (G3-2)",
         ("test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id",
          "test_mandatory_3_a_property_claim_stays_refused_and_writes_nothing")),
    Rule("S8-5 / §6.1 / §3.4 / D04 / 6b / mandatory test 4",
         "For each ineligibility, the public list omits the property and the interest "
         "answers as for an absent one, writing nothing; a property still PUBLIC is not "
         "listed by PUBLIC alone",
         ("test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough",)),
    # --- Slice 9, step 2: the AI assistance's six operations (plan §5.3) --------------------
    Rule("S9-2 / Delta §1.1 / INV-1, INV-2",
         "The six operations are enforced with the contract's roles; without a token 401; a "
         "role outside them is refused before any object is read; an account holding the "
         "separated roles is refused on both commands",
         ("test_the_policy_table_enforces_the_six_operations_with_their_roles",
          "test_the_two_commands_are_separation_sensitive_and_the_reads_are_not",
          "test_a_role_outside_the_contract_is_refused_before_any_object_is_read",
          "test_each_role_of_the_contract_is_answered",
          "test_an_account_holding_both_roles_is_refused_on_a_command",
          "test_the_routes_write_their_checks_in_the_deltas_order")),
    Rule("S9-2 / Delta §1.2 / RFC-001 R5.3b",
         "An id that names nothing is 403 OBJECT_NOT_AUTHORIZED, recorded once with its kind, "
         "never 404; nothing is written and the key stays free",
         ("test_an_id_that_names_nothing_is_403_recorded_and_writes_nothing",
          "test_a_property_that_names_nothing_is_403_recorded",
          "test_a_row_gone_after_the_check_is_answered_as_the_check_answers")),
    Rule("S9-2 / Delta §1.3 / H (Spec §26)",
         "Off unless the variable is exactly `on`: the four that generate answer 503 after "
         "the role check and write nothing; a person still reads and decides; the core "
         "answers alike with the assistance on or off",
         ("test_only_the_exact_word_on_switches_on",
          "test_off_the_four_that_generate_answer_503_and_write_nothing",
          "test_off_the_role_is_still_checked_first",
          "test_off_a_person_still_reads_and_decides",
          "test_the_core_answers_alike_with_the_assistance_off")),
    Rule("S9-2 / Delta §2, §4 / A person decides",
         "Proposing changes no table but its own and the key's; the decision is final; only "
         "an approved or corrected ATTRIBUTE writes, one DECLARED claim; an ambiguous "
         "proposal is not approved",
         ("test_propose_changes_no_other_table_but_the_key",
          "test_an_approved_attribute_becomes_one_declared_claim",
          "test_approving_anything_else_changes_nothing_but_the_record",
          "test_a_decision_replays_with_its_key_and_is_final_without",
          "test_an_ambiguous_proposal_is_not_approved")),
    Rule("S9-2 / Delta §2, §5 / Privacy",
         "The command answers no word of the observation's text; the narrative holds no "
         "number, and does not tell a private expectation from a public price",
         ("test_propose_answers_no_word_of_the_text",
          "test_no_stored_row_copies_the_text",
          "test_a_real_match_is_narrated_without_a_number",
          "test_the_narrative_does_not_tell_a_private_expectation_from_a_public_price")),
    Rule("S9-2 / Delta §7 / M-14",
         "Three different properties of one place rejected by the buyer are flagged as a "
         "possible mismatch; the request is unchanged",
         ("test_m14_three_rejections_in_one_place_are_flagged_and_the_request_unchanged",
          "test_what_is_not_a_third_rejection_in_the_place",
          "test_a_property_and_its_alias_count_once",
          "test_one_property_rejected_three_times_counts_once")),
    # --- Slice 9, step 5: the images of a property (plan §11.3) ------------------------------
    Rule("S9-5 / Delta (deferred rows) §1 / INV-1, INV-2",
         "Recording an image is for ADMIN and OPERATOR, separation-sensitive; an unknown "
         "property is 403, recorded; an alias 409; the digest is the server's and the image "
         "is kept nowhere",
         ("test_the_addendum_is_bound_and_its_operation_enforced_with_its_roles",
          "test_who_may_not_and_what_is_not_there",
          "test_a_property_gone_after_the_check_is_answered_as_the_check_answers",
          "test_an_alias_is_409",
          "test_a_body_out_of_shape_is_422",
          "test_the_image_itself_is_kept_nowhere",
          "test_both_rows_are_audited_with_the_person")),
    Rule("S9-5 / §8.2, §8.3 / M-10",
         "Several identical images are strong evidence and one is none; the candidate names "
         "no digest and no count, and a person still decides",
         ("test_several_identical_images_are_strong_evidence_and_one_is_none",
          "test_the_signal_names_no_digest_and_no_count")),
    Rule("S9-6 / Delta (deferred rows) §2, §3 / INV-1, R5.3b, R6.3",
         "Discovery is for ADMIN, OPERATOR and REVIEWER, the thread's summary for ADMIN and "
         "OPERATOR; off, both answer 503 after the role check; an unknown id is 403, recorded; "
         "each read is recorded once and writes nothing",
         ("test_the_two_reads_are_enforced_with_their_roles",
          "test_who_may_not_read_and_an_unknown_id",
          "test_discovery_is_recorded_once_and_writes_nothing",
          "test_no_stored_word_is_quoted_and_nothing_is_written")),
    Rule("S9-6 / Spec §12.3 / Rules constrain, semantics discover",
         "Only the matching engine's candidates are read, and one that fails a REQUIRED "
         "criterion never appears; no word of either side is answered",
         ("test_only_the_engines_candidates_are_read",
          "test_a_property_that_fails_a_required_criterion_never_appears",
          "test_no_word_of_either_side_is_answered")),
    Rule("S9-6 / G7-9 / Message content",
         "A body is read for a summary only while an archive consent is in force now, and "
         "never goes to a provider",
         ("test_no_body_is_read_without_a_consent_in_force_now",
          "test_a_body_not_marked_archived_is_not_read",
          "test_a_summary_never_goes_to_a_provider")),
    # --- Slice 10, step 1: the customer's answer (plan §5.1) ---------------------------------
    Rule("S10-1 / plan §5.1 / INV-1, INV-2, G5-7 (a)",
         "A customer answers only a shared opportunity of their own request, and its three "
         "refusals are one answer, recorded; staff are told 403; a REVIEWER does not record "
         "answers",
         ("test_each_answer_of_each_role_is_recorded",
          "test_the_customers_three_refusals_are_one_answer",
          "test_staff_are_told_an_unknown_opportunity_is_not_theirs",
          "test_a_reviewer_does_not_record_answers",
          "test_closed_before_it_was_shared_is_closed_for_staff_and_unknown_to_the_customer")),
    Rule("S10-1 / API_CONTRACTS §4.11",
         "An answer rewrites no request, property, offer or match, and is itself never "
         "rewritten or deleted",
         ("test_no_answer_rewrites_the_request_or_what_was_matched",
          "test_an_answer_cannot_be_rewritten",
          "test_an_answer_cannot_be_deleted")),
    Rule("S10-1 / API_CONTRACTS §8 / Privacy",
         "The customer's comment is in its own row only, and no value of a statement reaches "
         "the log of a database error",
         ("test_the_comment_is_kept_in_its_row_and_nowhere_else",
          "test_an_answer_is_audited_once_with_who_recorded_it",
          "test_a_database_error_puts_no_value_in_the_log")),
    # --- Slice 10, step 2: the two empty answers corrected (plan §5.2) -------------------------
    Rule("S10-2 / plan §5.2 / Decision 5, R6.3c",
         "The reason codes and the requests queue are for staff; the queue is recorded once "
         "with its count, names no person and writes nothing",
         ("test_a_customer_does_not_read_the_codes",
          "test_a_customer_does_not_read_the_queue",
          "test_an_item_is_the_contracts_and_says_nothing_of_the_person",
          "test_the_queue_is_recorded_once_with_its_count_and_writes_nothing")),
    # --- Slice 10, step 3: the pilot report (plan §5.3, Q10-4) --------------------------------
    Rule("S10-3 / Q10-4 / R14",
         "The pilot report is an addition bound to its text by digest, for ADMIN alone",
         ("test_the_addendum_is_bound_and_the_report_is_for_admin_only",
          "test_nobody_else_reads_it")),
    Rule("S10-3 / plan §5.3 / Privacy, R6.3c",
         "The report names nobody and no record, is recorded once with no result, and writes "
         "nothing",
         ("test_the_answer_is_the_contracts_and_names_nobody",
          "test_it_is_recorded_once_and_writes_nothing")),
    # --- C02: an interest converted to a request (docs/gate/C02_A03_PLAN.md §3) --------------
    Rule("C02 / QC-1 / R4.1",
         "An interest is converted by the customer it belongs to, or by staff holding that "
         "party's current ASSISTED_ENTRY grant; another party's interest answers as none, and "
         "is recorded",
         ("test_a_customer_converts_their_interest_to_a_new_request",
          "test_staff_convert_for_a_person_with_no_account",
          "test_without_the_partys_current_consent_staff_convert_nothing",
          "test_another_partys_interest_answers_as_none",
          "test_without_a_token_or_with_another_role_it_is_refused")),
    Rule("C02 / plan §3 / the linked request",
         "Only a request of the same party, not closed, is linked: another party's answers as "
         "none",
         ("test_a_customer_links_their_interest_to_a_request_they_have",
          "test_a_request_of_another_party_answers_as_none",
          "test_a_closed_request_is_not_linked")),
    Rule("C02 / Master Architecture: never auto-created",
         "An interest becomes a request by the explicit operation alone, once",
         ("test_expressing_an_interest_still_makes_no_request",
          "test_only_the_explicit_operation_writes_a_conversion",
          "test_a_conversion_waits_for_one_under_way_and_then_finds_it_done")),
    # --- A03: a PROPERTY lead converted (docs/gate/C02_A03_PLAN.md §4) --------------------------
    Rule("A03 / G3-10 Q-2 / QA-2",
         "Staff enter an assisted property after the party's current consent, and no account is "
         "made; the relation is the one the operator stated",
         ("test_a_property_is_entered_after_consent_and_no_account_is_made",
          "test_the_relation_is_the_one_the_operator_stated",
          "test_the_grant_is_bound_to_the_property_for_assisted_entry_only")),
    Rule("A03 / plan §4 / the gates",
         "No property before consent, without the party's current grant, from a lead of another "
         "kind, or by a customer or reviewer; a revocation under way is waited for and seen",
         ("test_no_property_before_consent_nor_after_the_end",
          "test_without_the_partys_current_grant_no_property_is_entered",
          "test_a_lead_is_converted_to_its_own_kind_only",
          "test_a_customer_or_a_reviewer_enters_no_property",
          "test_a_revocation_under_way_is_waited_for_and_seen")),
    Rule("A03 / plan §4 / Privacy, R4.5",
         "A converted property is neither listed nor matched, whatever its supply mode: entry "
         "consent is not listing consent",
         ("test_a_converted_property_is_neither_listed_nor_matched",)),
    # --- D05: a POTENTIAL property on its owner's word (docs/gate/D05_PLAN.md) ------------------
    Rule("D05 / QD-1, plan §3",
         "The owner's word is recorded by staff as an immutable statement, by a party with a "
         "relation in force, about a POTENTIAL property that never had an offer; the latest "
         "said is in force",
         ("test_a_statement_cannot_be_rewritten", "test_a_statement_cannot_be_deleted",
          "test_only_staff_record_and_only_staff_read",
          "test_a_party_with_no_relation_in_force_is_refused",
          "test_a_property_that_is_not_potential_is_refused",
          "test_a_property_with_an_offer_is_refused_whatever_its_state",
          "test_the_latest_said_is_in_force_not_the_latest_entered")),
    Rule("D05 / the scenario / only if",
         "A POTENTIAL property is evaluated with no offer id only on such a statement; a refusal "
         "in force stops it, even beside a willing party",
         ("test_without_a_statement_it_is_not_evaluated",
          "test_a_willing_owner_is_evaluated_with_no_offer_against_the_exact_statement",
          "test_a_refusal_in_force_stops_it_even_beside_a_willing_party",
          "test_a_statement_whose_relation_ended_does_not_count",
          "test_a_rent_request_never_uses_a_statement")),
    Rule("D05 / QD-6 (a) / re-confirmation, permission",
         "A statement older than an offer's terms may be asks for the owner to be contacted; "
         "without the same party's current consent the match is not eligible",
         ("test_willingness_is_fresh_for_the_window_of_an_offers_terms",
          "test_an_old_statement_asks_for_the_owner_to_be_contacted",
          "test_without_a_current_consent_it_is_not_eligible",
          "test_another_partys_consent_does_not_count")),
    Rule("D05 / plan §4 / the price",
         "The expected price is judged by the table approved for sale; the figure stands in the "
         "staff's snapshot alone, not in the customer's view",
         ("test_the_expected_price_is_judged_by_the_table_approved_for_sale",
          "test_the_figure_stands_in_the_snapshot_alone",
          "test_the_customers_view_holds_no_price_party_or_statement")),
    Rule("D05 / G03 / replay",
         "The match names the statement it stood on, and matches written before the change "
         "still replay",
         ("test_a_willing_owner_is_evaluated_with_no_offer_against_the_exact_statement",
          "test_a_match_written_before_this_change_still_replays",
          "test_an_offers_snapshots_are_as_they_were")),
    Rule("D05 / plan §4 / approval and sharing",
         "Approval and sharing read the owner's word again: a refusal, a changed term, a new "
         "offer, an old statement or a narrower scope refuses, also while in flight",
         ("test_a_fact_changed_since_the_run_refuses_the_approval",
          "test_a_fact_changed_after_approval_refuses_the_share_and_is_recorded",
          "test_a_narrower_scope_said_since_refuses_the_share",
          "test_an_approval_waits_for_a_refusal_in_flight_and_reads_it",
          "test_an_approval_waits_for_a_relation_being_ended")),
    # --- Q10-5: the comparison's two answers (docs/gate/PILOT_RULE.md §5) --------------------
    Rule("Q10-5 / QP-1, QP-2, QP-3",
         "What a customer said of the market is recorded by staff alone, about a purchase "
         "request, without free text, and kept as said; it changes nothing else, and no request "
         "waits for it",
         ("test_only_staff_record_a_market_statement", "test_a_rent_request_is_not_asked",
          "test_no_free_text_is_taken", "test_a_market_statement_cannot_be_rewritten",
          "test_a_market_statement_cannot_be_deleted",
          "test_a_market_statement_is_recorded_whole_and_changes_nothing_else",
          "test_a_request_becomes_active_without_one",
          "test_the_market_moves_no_other_number")),
    # --- J03: how long archived content is kept ----------------------------------------
    Rule("J03 / QJ-1, QJ-2 / reading",
         "Archived content is read only while the very consent it was stored under stands, and "
         "for one year from its storage; the timeline and the summary obey one rule, at once",
         ("test_the_rule_is_the_one_approved",
          "test_a_revocation_hides_the_content_from_both_readers_at_once",
          "test_a_revoked_binding_hides_it_as_a_revoked_grant_does",
          "test_a_new_consent_does_not_bring_back_what_a_revoked_one_covered",
          "test_the_period_ends_the_reading_in_both",
          "test_the_period_does_not_count_from_the_senders_time",
          "test_a_consent_bound_to_another_thread_does_not_cover_it")),
    Rule("J03 / QJ-3 / what an erasure is",
         "A message's content goes once, whole, with its reason and time, and nothing else of "
         "the message changes with it; it never comes back",
         ("test_the_content_is_erased_with_its_reason_and_time",
          "test_anything_but_that_erasure_is_refused",
          "test_the_erasure_of_a_providers_message_changes_nothing_that_names_it",
          "test_what_was_erased_is_not_erased_again_and_never_comes_back",
          "test_an_erased_message_is_still_not_deleted")),
    Rule("J03 / QJ-4 / who erases",
         "The application's role is refused the erasure by privilege (42501), and cannot run "
         "the operator's command; a refusal names no address",
         ("test_the_applications_role_is_refused_the_erasure_by_privilege",
          "test_the_applications_role_cannot_run_it", "test_a_refusal_names_no_address")),
    Rule("J03 / plan §6 / the command",
         "It erases exactly what nobody may read any more, once, with one audit row without "
         "content; no dump of the database shows the content or its digest afterwards",
         ("test_what_is_due_is_what_nobody_may_read",
          "test_it_erases_what_is_past_its_period_and_nothing_a_second_younger",
          "test_it_erases_what_a_revoked_consent_covered_and_not_what_another_covers",
          "test_each_erasure_is_audited_without_the_content",
          "test_the_content_and_its_digest_are_nowhere_afterwards",
          "test_expired_replay_records_go_and_live_ones_still_replay",
          "test_two_runs_at_once_erase_and_audit_once",
          "test_a_revocation_not_yet_committed_is_left_for_the_next_run")),
    Rule("J03 / plan §6 / late",
         "The check changes nothing and fails when an erasure is late: ten days after a "
         "revocation, one day after what ends by itself",
         ("test_the_check_fails_ten_days_after_a_revocation_and_passes_after_a_run",
          "test_the_check_fails_a_day_after_a_period_ended",
          "test_the_check_fails_a_day_after_a_replay_record_expired")),
    # --- K06: the application's own database role -------------------------------------
    Rule("K06 / G5-13 (b)",
         "Under the application's role, five ways to empty each of the six tables are refused "
         "for want of the privilege (42501), not by a trigger. K06's status is "
         "`docs/gate/K06_EVIDENCE.md`'s alone",
         ("test_k06_a_protected_table_cannot_be_emptied",
          "test_k06_the_refusal_is_the_privilege_not_the_trigger",
          "test_one_case_removed_loses_the_status")),
    Rule("K06 / plan §4 / least privilege",
         "The role holds the decided privileges and no other; it cannot change the audit log, "
         "become the owner, or give anybody a role",
         ("test_the_catalog_equals_the_matrix", "test_the_audit_log_cannot_be_rewritten",
          "test_the_role_cannot_become_the_owner",
          "test_the_application_gives_nobody_a_role")),
    Rule("K06 / QK-1 / the guard",
         "The application refuses a database role that could undo this, at every new "
         "connection; nothing turns the refusal off",
         ("test_the_application_refuses", "test_every_new_connection_is_judged",
          "test_the_application_built_from_the_environment_is_guarded",
          "test_no_engine_is_built_outside_the_guard")),
)


def run_tests() -> None:
    JUNIT.parent.mkdir(parents=True, exist_ok=True)
    python = ROOT / ".venv" / "bin" / "python"
    exe = [str(python), "-m", "pytest"] if python.exists() else [sys.executable, "-m", "pytest"]
    subprocess.run([*exe, "-q", f"--junitxml={JUNIT}"], cwd=ROOT, check=False)


def parse_junit() -> tuple[dict[str, str], tuple[int, int]]:
    """(name -> status, (cases_passed, cases_total)).

    Names are deduplicated because a parametrised test appears once per case,
    but the totals count CASES, so the headline figure matches what pytest
    reports rather than a smaller, flattering number.
    """
    if not JUNIT.exists():
        raise SystemExit(f"{JUNIT} not found; run the suite first")
    results: dict[str, str] = {}
    cases_total = cases_passed = 0
    for case in ET.parse(JUNIT).getroot().iter("testcase"):
        cases_total += 1
        name = (case.get("name") or "").split("[")[0]
        status = "PASS"
        for child in case:
            if child.tag == "failure":
                status = "FAIL"
            elif child.tag == "error":
                status = "ERROR"
            elif child.tag == "skipped":
                status = "SKIP"
        # A parametrised test is PASS only if every case passed.
        if name in results and results[name] == "PASS":
            results[name] = status if status != "PASS" else "PASS"
        elif name not in results:
            results[name] = status
        elif status != "PASS":
            results[name] = status
        if status == "PASS":
            cases_passed += 1
    return results, (cases_passed, cases_total)


def render(results: dict[str, str], totals: tuple[int, int]) -> tuple[str, list[str]]:
    problems: list[str] = []
    rows: list[str] = []
    total_tests = 0

    for rule in RULES:
        statuses, matched = [], []
        for name in rule.tests:
            if name in results:
                matched.append(name)
                statuses.append(results[name])
            else:
                problems.append(f"{rule.ref}: no test named {name!r} — rule unproven")
        if not matched:
            verdict = "**UNPROVEN**"
        elif all(s == "PASS" for s in statuses):
            verdict = "PASS"
        else:
            verdict = "**FAIL**"
            problems.append(f"{rule.ref}: {[n for n, s in zip(matched, statuses) if s != 'PASS']}")
        total_tests += len(matched)
        evidence = "<br>".join(f"`{n}`" for n in rule.tests)
        rows.append(f"| `{rule.ref}` | {rule.statement} | {evidence} | {verdict} |")

    cases_passed, cases_total = totals
    body = f"""# TURAB — Authorization Evidence Matrix

**Generated** by `db/gate/authorization_evidence.py` from `reports/junit.xml`.
**Do not edit.** The status column is a real test result, not an assertion.

- Rules and invariants covered: **{len(RULES)}**
- Distinct tests cited: **{len({n for r in RULES for n in r.tests})}**
- Suite total: **{cases_passed}/{cases_total}** test cases passing ({len(results)} distinct test functions)

A rule whose mapping matches no test is reported **UNPROVEN** and fails the
check: an evidence matrix that can silently lose its evidence is worse than no
matrix, because it reads as assurance.

| Ref | Guarantee | Evidence | Status |
|---|---|---|---|
""" + "\n".join(rows) + """

## Reading this table

`Ref` cites RFC-001 revision 3 unless it names an implementation invariant
(`INV-1`, `INV-2`), which are the two fail-closed rules added at approval.

Coverage is by guarantee, not by line. Several rules are proved by more than
one test because the negative case and the positive case are both needed: that
a relation does **not** grant access is only meaningful alongside proof that a
claim **does**.
"""
    return body, problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="regenerate and fail if the committed matrix is stale")
    ap.add_argument("--no-run", action="store_true", help="use an existing junit.xml")
    args = ap.parse_args()

    if not args.no_run:
        run_tests()
    results, totals = parse_junit()
    body, problems = render(results, totals)

    if problems:
        print("EVIDENCE MATRIX PROBLEMS:", file=sys.stderr)
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        return 1

    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != body:
            print(f"FAIL: {OUT} is stale; regenerate it", file=sys.stderr)
            return 1
        print(f"PASS: {OUT} is current")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(body, encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
