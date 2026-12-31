"""K06 step 2, the privileges: each one taken away, and a test that notices.

    .venv/bin/python db/dev/mutate_k06_grants.py [U1 I7 ...] > /outside/the/tree.txt

Plan §5, step 1: "one by one, each UPDATE and DELETE grant removed, killed by an
existing test of the operation that needs it. A grant whose removal nothing
notices is taken out of the matrix." It waited for step 2, where a request is
served under the role. The row locks and the INSERTs are here as well.

**Each test was found, not guessed:** a listener on the application's engine
recorded, over the whole suite, which test's statements use which privilege;
the quickest is named here. Five privileges had none, and
`tests/test_k06_privileges.py` uses them. INSERT on `user_account_roles` was
used by nothing at all, and is no longer granted.

SELECT and USAGE are not mutated: SELECT is granted on everything, and without
either no request is answered.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROLE = "src/turab/db/app_role.py"
#: What takes one relation out of one set of the matrix.
ANCHORS = {
    "UPDATE": ("U", "for t in UPDATE}\n", "for t in UPDATE - {{{t!r}}}}}\n"),
    "DELETE": ("D", "for t in DELETE}\n", "for t in DELETE - {{{t!r}}}}}\n"),
    "UPDATE_COLUMN": ("C", "for t, column in UPDATE_COLUMN.items()}\n",
                      "for t, column in UPDATE_COLUMN.items() if t != {t!r}}}\n"),
    "LOCK_ONLY": ("L", "for t, column in LOCK_ONLY.items()}\n",
                  "for t, column in LOCK_ONLY.items() if t != {t!r}}}\n"),
    "INSERT": ("I", "for t in INSERT}\n", "for t in INSERT - {{{t!r}}}}}\n"),
}
#: (privilege, relation, the test's file, the test), without the `test_` of both.
NOTICED = [
 ("UPDATE", "claims", "slice3_property_queue",
  "a_claim_verified_with_a_conflict_enters_the_queue"),
 ("UPDATE", "communication_threads", "slice7_step2",
  "g7_9_with_the_archive_consent_content_is_archived"),
 ("UPDATE", "consent_grants", "k06_privileges",
  "a_consent_is_revoked"),
 ("UPDATE", "contact_points", "slice1_http",
  "otp_verify_succeeds_end_to_end"),
 ("UPDATE", "external_leads", "slice8_step2",
  "a_move_replays_with_its_key"),
 ("UPDATE", "idempotency_records", "slice9_step6",
  "phones_and_addresses_are_masked_before_the_text_leaves"),
 ("UPDATE", "interests", "c02_interest_conversion",
  "the_conversion_is_audited_with_who_did_it"),
 ("UPDATE", "opportunities", "slice9_step6",
  "what_the_opportunitys_commands_record_is_on_its_buyers_thread_only"),
 ("UPDATE", "parties", "slice1_bola",
  "customer_may_patch_their_own_party"),
 ("UPDATE", "party_contact_points", "k06_privileges",
  "a_second_primary_phone_replaces_the_first"),
 ("UPDATE", "party_property_relations", "g3_6_relations",
  "create_and_end_are_audited_by_the_command_layer"),
 ("UPDATE", "properties", "slice3_step4",
  "a_historical_confirmation_is_stored_as_stated"),
 ("UPDATE", "property_attributes", "slice9_step2",
  "a_filled_property_has_no_flag"),
 ("UPDATE", "property_identity_candidates", "slice9_step3",
  "v3_proposes_and_a_reviewer_still_decides"),
 ("UPDATE", "property_offer_sources", "slice3_stop_gate_c",
  "a_source_is_created_only_through_an_external_lead"),
 ("UPDATE", "property_offers", "slice3_step4",
  "a_stated_confirmation_time_is_written_to_both_columns"),
 ("UPDATE", "request_criteria", "slice8_step7",
  "q_c4_a_change_records_both_values_exactly"),
 ("UPDATE", "requests", "slice2_http",
  "the_rightful_claimant_converts_the_record_in_place"),
 ("UPDATE", "resolved_values", "slice9_step3",
  "a_number_of_floors_since_replaced_is_not_read"),
 ("UPDATE", "tasks", "slice6_step2",
  "r2b_an_update_before_the_lock_is_the_body_cited"),
 ("UPDATE", "user_accounts", "k06_privileges",
  "a_login_activates_an_invited_account"),
 ("UPDATE", "webhook_events", "slice7_step3",
  "s42_a_replay_of_a_completed_event_is_200_and_writes_nothing"),
 ("DELETE", "idempotency_records", "k06_privileges",
  "an_expired_key_is_replaced"),
 ("UPDATE_COLUMN", "communication_messages", "slice7_step3",
  "g7_5_a_webhook_message_takes_its_statuses"),
 ("LOCK_ONLY", "ai_proposals", "slice9_step6",
  "a_person_decides_a_models_proposal_as_any_other"),
 ("LOCK_ONLY", "match_candidates", "slice5_step2",
  "a_replay_returns_the_original_and_writes_nothing_more"),
 ("LOCK_ONLY", "observations", "slice6_step2",
  "r2b_an_update_before_the_lock_is_the_body_cited"),
 ("LOCK_ONLY", "resource_consent_bindings", "slice9_step6",
  "a_body_not_marked_archived_is_not_read"),
 ("INSERT", "ai_proposal_decisions", "slice9_step6",
  "a_person_decides_a_models_proposal_as_any_other"),
 ("INSERT", "ai_proposals", "slice9_step6",
  "a_place_is_the_one_our_rules_read_in_the_quote"),
 ("INSERT", "audit_log", "slice9_step3",
  "v3_holds_every_signal_of_v1_and_names_itself"),
 ("INSERT", "claims", "slice9_step3",
  "v3_holds_every_signal_of_v1_and_names_itself"),
 ("INSERT", "communication_messages", "slice7_step2",
  "g7_9_with_the_archive_consent_content_is_archived"),
 ("INSERT", "communication_threads", "slice7_step2",
  "a_thread_is_audited_and_a_replay_writes_nothing"),
 ("INSERT", "consent_grants", "slice1_bola",
  "customer_may_grant_consent_on_their_own_party"),
 ("INSERT", "contact_points", "slice1_http",
  "otp_verify_succeeds_end_to_end"),
 ("INSERT", "evidence_artifacts", "slice9_step5",
  "an_image_is_recorded_while_the_assistance_is_off"),
 ("INSERT", "external_lead_contact_attempts", "slice8_step2",
  "an_attempt_replays_with_its_key_and_conflicts_with_another_body"),
 ("INSERT", "external_leads", "slice3_stop_gate_c",
  "a_source_is_created_only_through_an_external_lead"),
 ("INSERT", "idempotency_records", "slice9_step6",
  "phones_and_addresses_are_masked_before_the_text_leaves"),
 ("INSERT", "interactions", "slice7_step2",
  "g7_9_with_the_archive_consent_content_is_archived"),
 ("INSERT", "interests", "slice8_step4",
  "the_same_key_with_another_body_is_a_conflict"),
 ("INSERT", "match_candidates", "slice9_step2",
  "the_words_come_from_the_registry"),
 ("INSERT", "match_criterion_results", "slice9_step2",
  "the_words_come_from_the_registry"),
 ("INSERT", "match_diagnostic_runs", "slice9_step2",
  "the_words_come_from_the_registry"),
 ("INSERT", "match_reviews", "slice5_step2",
  "a_replay_returns_the_original_and_writes_nothing_more"),
 ("INSERT", "observations", "slice9_step3",
  "v3_holds_every_signal_of_v1_and_names_itself"),
 ("INSERT", "opportunities", "slice7_step2",
  "rule_1_the_opportunitys_buyer_and_seller_are_accepted_with_its_own_links"),
 ("INSERT", "opportunity_responses", "slice10_step3",
  "a_world_built_by_the_real_commands"),
 ("INSERT", "parties", "slice1_http",
  "patch_requires_the_version_header"),
 ("INSERT", "party_contact_points", "k06_privileges",
  "a_second_primary_phone_replaces_the_first"),
 ("INSERT", "party_property_relations", "g3_6_relations",
  "a_customer_can_reach_none_of_the_three"),
 ("INSERT", "properties", "slice9_step3",
  "v3_holds_every_signal_of_v1_and_names_itself"),
 ("INSERT", "property_attributes", "slice9_step2",
  "a_filled_property_has_no_flag"),
 ("INSERT", "property_identity_aliases", "slice3_identity",
  "the_canonical_resolver_returns_the_canonical_for_an_alias"),
 ("INSERT", "property_identity_candidates", "slice9_step3",
  "v3_holds_every_signal_of_v1_and_names_itself"),
 ("INSERT", "property_images", "slice9_step5",
  "an_image_is_recorded_while_the_assistance_is_off"),
 ("INSERT", "property_offer_sources", "slice3_stop_gate_c",
  "a_source_is_created_only_through_an_external_lead"),
 ("INSERT", "property_offers", "slice9_step3",
  "one_party_offering_both_is_one_strong_signal_not_two"),
 ("INSERT", "property_willingness_statements", "d05_willingness",
  "a_statement_is_recorded_whole"),
 ("INSERT", "record_claim_events", "slice2_http",
  "the_rightful_claimant_converts_the_record_in_place"),
 ("INSERT", "request_criteria", "slice8_step8",
  "exact_a_number_inside_a_value"),
 ("INSERT", "request_market_statements", "q10_5_market",
  "a_market_statement_is_recorded_whole_and_changes_nothing_else"),
 ("INSERT", "requests", "slice2_http",
  "a_customer_creates_their_own_request"),
 ("INSERT", "resolved_values", "slice9_step2",
  "a_filled_property_has_no_flag"),
 ("INSERT", "resource_consent_bindings", "slice8_step3",
  "the_command_is_audited_with_the_produced_request"),
 ("INSERT", "sources", "slice3_stop_gate_c",
  "a_source_is_created_only_through_an_external_lead"),
 ("INSERT", "task_completion_events", "slice6_step2",
  "r2b_an_update_before_the_lock_is_the_body_cited"),
 ("INSERT", "tasks", "slice9_step2",
  "the_words_come_from_the_registry"),
 ("INSERT", "verification_events", "slice9_step3",
  "a_confirmed_floor_later_found_in_conflict_is_not_confirmed"),
 ("INSERT", "webhook_events", "slice7_step3",
  "s42_a_replay_of_a_completed_event_is_200_and_writes_nothing"),
]


def _mutations() -> list[tuple[str, str, str, str, str]]:
    """The runner's five elements for each row, numbered within its kind."""
    out = []
    for kind, table, file, test in NOTICED:
        letter, old, new = ANCHORS[kind]
        number = 1 + sum(m[0].startswith(letter) for m in out)
        out.append((f"{letter}{number} {kind} on {table} taken away", ROLE, old,
                    new.format(t=table), f"tests/test_{file}.py::test_{test}"))
    return out


MUTATIONS = _mutations()
TESTS = tuple(sorted({m[4] for m in MUTATIONS}))


def _check_anchors() -> None:
    """Each anchor names ONE site, each mutation has its own label, and every
    privilege of the matrix but SELECT and USAGE is here."""
    sys.path.insert(0, str(ROOT / "src"))
    from turab.db import app_role

    for name, rel, old, _new, _own in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)
    assert {(k, t) for k, t, _, _ in NOTICED} == {
        (k, t) for k in ANCHORS for t in getattr(app_role, k)}


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — K06 step 2: each privilege of the application taken away",
                    TESTS, MUTATIONS, sys.argv[1:])
    sys.exit(1 if survivors else 0)
