#!/usr/bin/env python3
"""The declared structural deltas between the frozen baseline and `head`.

Ref: RFC-001 R14.4-R14.7; `docs/gate/MIGRATION_POLICY.md` §1a.

## Why this file exists

Until revision `0003`, every migration added DATA, so a database at `head` was
structurally IDENTICAL to one built from `schema_v0.2.3.sql`, and the migration
suite asserted exactly that. `0003` changes a function body, which is
structure, so that sentence stops being true — and the wrong response would be
to weaken the fingerprint until it passes.

The guarantee is SPLIT instead, and each half is stronger for being stated
separately:

  * **Baseline guarantee — unchanged, absolute, no exceptions.**
    `upgrade 0001` is structurally identical to the frozen file. Function
    bodies included; nothing excluded; no delta may apply to it.

  * **Head guarantee — the frozen baseline PLUS these deltas, and nothing
    else.** Every difference is named here with the revision that causes it,
    the object, its kind, its digest BEFORE and AFTER, why it changed, and the
    behavioural test that proves the change does what it claims.

There is deliberately no general "ignore these objects" list. A delta names one
object and pins BOTH of its digests, so it cannot silently widen: if the object
changes again, the recorded `after` digest stops matching and the test fails
until a new delta is declared. An entry here is therefore a statement that can
become false, which is what makes it evidence.

So the strongest sentence in the migration policy is not lost; it becomes more
precise:

    revision 0001 matches the frozen baseline exactly, and `head` matches that
    baseline plus named, digested, approved deltas — with no undeclared
    difference.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class Delta:
    """One approved structural difference between the baseline and `head`."""

    #: The Alembic revision that introduces it. One delta, one revision.
    revision: str
    #: The catalog section it appears in, as `baseline_fingerprint.describe`
    #: names it: columns, constraints, indexes, triggers, functions, enums.
    section: str
    #: The object's identity WITHIN that section — its row minus the definition
    #: text. For a function that is its name; for an index, table and name.
    object_name: str
    #: What kind of object, in words, for a reader rather than for code.
    kind: str
    #: sha256 of the object's definition as the catalog reports it, BEFORE.
    #: `None` means the object does not exist in the baseline at all.
    digest_before: str | None
    #: sha256 of the same definition AFTER the migration. `None` means the
    #: migration removes it.
    digest_after: str | None
    #: Why it changed. A sentence, not a ticket number.
    reason: str
    #: The BEHAVIOURAL test that proves the new definition does what the reason
    #: claims. A fingerprint proves the text changed; only this proves the
    #: change was the right one.
    proven_by: tuple[str, ...]


def digest(definition: str) -> str:
    """The digest recorded in a delta: sha256 of the definition text."""
    return hashlib.sha256(definition.encode()).hexdigest()


#: How many leading columns of a `describe()` row IDENTIFY the object, the rest
#: being its definition. Getting this wrong is not a cosmetic bug: a first
#: version of the head check treated every section as `(name, definition)`, so
#: for constraints it keyed by TABLE and hashed the constraint NAME. Several
#: constraints on one table collapsed into one entry, and an added constraint
#: was invisible. It was found by adding one in `0004` and noticing the check
#: stayed silent — so the table below is written out per section rather than
#: guessed from the row length.
_IDENTITY_COLUMNS = {
    "columns": 2,      # (table, column) + type, nullability, default, ordinal
    "constraints": 2,  # (table, name)   + pg_get_constraintdef
    "indexes": 2,      # (table, name)   + indexdef
    "triggers": 2,     # (table, name)   + pg_get_triggerdef
    "functions": 1,    # (name,)         + pg_get_functiondef
    "enums": 2,        # (type, label)   + sort order
    "extensions": 1,   # (name,)         + schema, version
}


def split_row(section: str, row) -> tuple[str, str]:
    """Return `(object_name, definition)` for one `describe()` row.

    An unknown section is a hard error rather than a guess: a section added to
    the fingerprint without being classified here would otherwise be compared
    the wrong way round and quietly stop detecting anything.
    """
    if section not in _IDENTITY_COLUMNS:
        raise KeyError(
            f"section {section!r} has no identity/definition split declared in "
            "migration_deltas._IDENTITY_COLUMNS; add one rather than letting "
            "the head-delta check compare it blindly"
        )
    n = _IDENTITY_COLUMNS[section]
    parts = [str(x) for x in row]
    return ".".join(parts[:n]), "\x1f".join(parts[n:])


#: Every approved delta, in revision order. Adding an entry here is a decision;
#: it is not a way to make a failing test pass.
DELTAS: tuple[Delta, ...] = (
    Delta(
        revision="0003_consent_relation_currency",
        section="functions",
        object_name="enforce_consent_binding()",
        kind="trigger function body",
        # Filled from the live catalog by `record_digests()` and pinned below.
        digest_before="c1c1a38278e644e59c32a3bd862a7f46ee500f9694ca70ca94c19088d1c8a614",
        digest_after="8b339c86fe950a17310b364b0086f7b1fcfb432626251a1456bcf7a04371dea6",
        reason=(
            "The frozen function tests `valid_to` only, so a party-property "
            "relation that has not started — or has no start at all — passes "
            "the property-scoped consent gate. RFC-001 R4.6 defines relation "
            "currency as `valid_from <= now() < valid_to` and names "
            "`enforce_consent_binding()` as use 2, which that currency governs. "
            "The migration makes the function implement the predicate the RFC "
            "declares (G3-7)."
        ),
        proven_by=(
            "test_a_current_relation_permits_a_property_consent_binding",
            "test_a_future_relation_is_refused",
            "test_a_relation_with_no_start_is_refused",
            "test_an_expired_relation_is_refused",
            "test_no_relation_at_all_is_refused",
            "test_another_partys_relation_is_refused",
        ),
    ),
    Delta(
        revision="0004_relation_overlap_guard",
        section="constraints",
        object_name="party_property_relations.party_property_relations_no_overlap",
        kind="EXCLUDE USING gist constraint",
        digest_before=None,          # it does not exist in the baseline
        digest_after="d47372e163c0f26319889edea06fb477002651b96f16dcc68f17d96fb882e9f7",
        reason=(
            "At most one relation may be current at a time for the same "
            "(party_id, property_id, relation_code). The frozen schema has no "
            "uniqueness or exclusion constraint on the triple, so the rule "
            "would otherwise be the one uniqueness rule in Slice 3 with no "
            "database backstop, depending on a service pre-check being "
            "remembered. `tstzrange` with `&&` states it as what it is — no "
            "two validity periods for one triple may intersect — where a "
            "partial unique index would miss an open-ended row overlapping a "
            "closed one that has not ended yet."
        ),
        proven_by=(
            "test_two_overlapping_relations_for_one_triple_are_refused",
            "test_a_relation_resumed_after_the_previous_one_ended_is_allowed",
            "test_a_different_relation_code_never_conflicts",
            "test_a_different_party_never_conflicts",
            "test_a_relation_with_no_start_still_participates_in_the_guard",
        ),
    ),
    Delta(
        revision="0004_relation_overlap_guard",
        section="indexes",
        object_name="party_property_relations.party_property_relations_no_overlap",
        kind="gist index backing the EXCLUDE constraint",
        digest_before=None,
        digest_after="700eef3d7a3ad8b60dc487706b6ad578aa77ea23cbe7d37215cf1da1f645eae6",
        reason=(
            "PostgreSQL implements an EXCLUDE constraint with an index of the "
            "same name, so the constraint above necessarily brings a second "
            "catalog object. It is declared separately rather than folded into "
            "the constraint's entry, because the check compares objects and a "
            "delta that covered two would have to guess which digest belonged "
            "to which. Finding this was the point: the first version of the "
            "head check keyed constraints by TABLE and hashed the constraint "
            "NAME, so it saw neither object."
        ),
        proven_by=(
            "test_two_overlapping_relations_for_one_triple_are_refused",
        ),
    ),
    Delta(
        revision="0004_relation_overlap_guard",
        section="extensions",
        object_name="btree_gist",
        kind="PostgreSQL extension, installed in `public`",
        digest_before=None,          # not installed in the baseline
        digest_after="f992ad1dfc4bc45e858b9bab5b868074265dc443f6fe4a9866b0b83c40f2695e",
        reason=(
            "An EXCLUDE constraint mixing equality on uuid/text with `&&` on a "
            "range requires `btree_gist`. It is declared here because the "
            "fingerprint now covers extensions: it previously saw only the "
            "`turab` schema, so an extension installed by a migration was "
            "outside the machine that the phrase 'no undeclared difference' "
            "rested on. Its schema is part of the digest, so moving it would "
            "be a change this check reports rather than tolerates."
        ),
        proven_by=(
            "test_btree_gist_is_installed_in_public",
            # NOTE: the digest covers name, schema AND version, as required.
            # That makes it server-dependent: a PostgreSQL shipping
            # btree_gist 1.8 would report a different digest and fail this
            # check until the delta is updated. That is the intended
            # behaviour — an extension version IS part of what the database
            # is — but it is stated here rather than discovered on an
            # upgrade.
            "test_0004_refuses_a_btree_gist_installed_outside_public",
        ),
    ),
    Delta(
        revision="0005_match_history_immutability",
        section="triggers",
        object_name="match_criterion_results.prevent_match_criterion_result_update",
        kind="BEFORE UPDATE OR DELETE trigger, reusing prevent_immutable_history_change()",
        digest_before=None,
        digest_after="8b64a3152f3f224ffe524d499f50122d3110ccc4ffbe4070cf62f4a033df55e1",
        reason=(
            "The frozen schema guards match_candidates and match_reviews but not "
            "match_criterion_results. A criterion result was measured turning from "
            "FAIL to PASS, and being deleted, under a match row that refused every "
            "change. A match IS its criterion results, so without this guard "
            "mandatory test 8 and G04 cannot hold (G4-14)."
        ),
        proven_by=(
            "test_a_criterion_result_cannot_be_turned_from_fail_to_pass",
            "test_a_criterion_result_cannot_be_deleted",
            "test_a_criterion_result_can_still_be_appended",
            "test_deleting_a_request_criterion_a_result_cites_is_refused",
        ),
    ),
    Delta(
        revision="0005_match_history_immutability",
        section="triggers",
        object_name="match_diagnostic_runs.prevent_match_diagnostic_run_update",
        kind="BEFORE UPDATE OR DELETE trigger, reusing prevent_immutable_history_change()",
        digest_before=None,
        digest_after="5e7d82fabe089a2539206951662a8c89aa90c2831a0efe0d06d76f5a56e8a4a5",
        reason=(
            "A diagnostic run records what a run found for one request version and "
            "policy. It was measured being updated and deleted; a diagnostic that "
            "can be rewritten after the fact is not a record of the run (G4-14)."
        ),
        proven_by=(
            "test_a_diagnostic_run_cannot_be_updated",
            "test_a_diagnostic_run_cannot_be_deleted",
        ),
    ),
    Delta(
        revision="0005_match_history_immutability",
        section="functions",
        object_name="enforce_matching_policy_immutability()",
        kind="trigger function",
        digest_before=None,
        digest_after="7a91ef3bf133d9fdc15bfef1f5f942267bda12a8401db00f16873d30d5e8e54f",
        reason=(
            "matching_policies.immutable is read by nothing in the frozen schema: "
            "an immutable policy was measured accepting a change to its rules and "
            "to its version. This function refuses a change to version, name, "
            "rules or immutable of an immutable policy, and leaves active and "
            "activated_at writable (G4-14)."
        ),
        proven_by=(
            "test_an_immutable_policy_cannot_change",
            "test_an_immutable_policy_can_still_be_activated_and_deactivated",
            "test_a_mutable_policy_is_editable_until_it_is_made_immutable",
        ),
    ),
    Delta(
        revision="0005_match_history_immutability",
        section="triggers",
        object_name="matching_policies.trg_matching_policy_immutable",
        kind="BEFORE UPDATE trigger calling enforce_matching_policy_immutability()",
        digest_before=None,
        digest_after="e543a3551748ea3f225f855d7f8291df86a75875a7a1c4d4f4d057ee1c2aeb14",
        reason=(
            "Attaches the policy guard above to matching_policies. Declared "
            "separately because the check compares catalog objects one by one, "
            "and a function without its trigger would guard nothing."
        ),
        proven_by=(
            "test_an_immutable_policy_cannot_change",
        ),
    ),
    Delta(
        revision="0006_opportunity_history",
        section="functions",
        object_name="enforce_opportunity_history()",
        kind="trigger function",
        digest_before=None,
        digest_after="e5e9c38bfda941027f78680286557c89539d1d4ea999a5427eaf8ae2b5e1b631",
        reason=(
            "The frozen schema refuses a change to an opportunity's request, "
            "property or approved match only through trg_opportunity_gate's "
            "re-check, and nothing else: its snapshots, why_real, sharing_scope, "
            "creator and creation time were measured being rewritten, and every "
            "status move was accepted, CLOSED -> NEW included (step 0, B4-B17). "
            "This function enforces G5-12 (plan revision 4) rules 1-6: a CLOSED "
            "row is final; the creation fields are written once; only the five "
            "edges; the closing fields go with CLOSED; shared_at and engaged_at "
            "are set only on the edge of their own event."
        ),
        proven_by=(
            "test_a_field_written_at_creation_cannot_be_rewritten",
            "test_a_status_change_off_the_graph_is_refused",
            "test_the_closing_fields_go_with_the_closed_status",
            "test_a_closed_opportunity_is_final",
            "test_event_stamps",
            "test_the_writable_columns_stay_writable",
        ),
    ),
    Delta(
        revision="0006_opportunity_history",
        section="triggers",
        object_name="opportunities.trg_opportunity_history",
        kind="BEFORE UPDATE trigger calling enforce_opportunity_history()",
        digest_before=None,
        digest_after="403236d56fdbee127e0c6be43e38d3016ed25edd1e166c2c49b6d53467cc7430",
        reason=(
            "Attaches the history guard above to opportunities. Declared "
            "separately because the check compares catalog objects one by one, "
            "and a function without its trigger would guard nothing."
        ),
        proven_by=(
            "test_a_field_written_at_creation_cannot_be_rewritten",
        ),
    ),
    Delta(
        revision="0006_opportunity_history",
        section="functions",
        object_name="enforce_opportunity_birth()",
        kind="trigger function",
        digest_before=None,
        digest_after="b951d86c956096ae22b6bbab88a4ba6fa724900b5f8b00b98cba103b860718cf",
        reason=(
            "An opportunity could be inserted already SHARED, ENGAGED or CLOSED, "
            "or not VALID, or carrying event times: a history it never lived. "
            "G5-12's birth rule: a new opportunity is NEW and VALID, with no "
            "shared, engaged or closing time and no close reason."
        ),
        proven_by=(
            "test_an_opportunity_is_born_new_and_valid_with_no_event_time",
            "test_any_other_birth_is_refused",
        ),
    ),
    Delta(
        revision="0006_opportunity_history",
        section="triggers",
        object_name="opportunities.trg_opportunity_birth",
        kind="BEFORE INSERT trigger calling enforce_opportunity_birth()",
        digest_before=None,
        digest_after="02cebe3364c3fd3cc82f2d0cd658e6c3e5fbe5c8d435baeb6c325ac818b8420f",
        reason=(
            "Attaches the birth guard above to opportunities. Declared "
            "separately for the same reason as the history trigger."
        ),
        proven_by=(
            "test_any_other_birth_is_refused",
        ),
    ),
    Delta(
        revision="0007_task_work_and_evidence",
        section="triggers",
        object_name="task_completion_events.prevent_task_completion_event_change",
        kind="BEFORE UPDATE OR DELETE trigger calling the frozen "
             "prevent_immutable_history_change()",
        digest_before=None,
        digest_after="fd7e4d5f148f347d6face087fefd28933cec14b6567c18e3e757dd971e5bc087",
        reason=(
            "A completion event could be updated and deleted, although the "
            "contract says the completion appends it and that its outcome and "
            "evidence must not be discarded (measured, step 0 E1). Slice 6 plan "
            "§5.1 part A (G6-8 (iv) (a)). It reuses the frozen function, so no "
            "function is added for it."
        ),
        proven_by=(
            "test_a_completion_event_cannot_be_updated",
            "test_a_completion_event_cannot_be_deleted",
            "test_a_completion_event_can_still_be_appended",
            "test_part_a_alone_refuses_the_set_null_of_a_deleted_observation",
        ),
    ),
    Delta(
        revision="0007_task_work_and_evidence",
        section="indexes",
        object_name="tasks.ux_one_open_task_per_subject",
        kind="partial unique expression index",
        digest_before=None,
        digest_after="9458c0de1029b93a0b23fc428fb0fe2acb643bfceab92f1c09ad1e022f4c0dfc",
        reason=(
            "Nothing prevented two open tasks for the same work, and under "
            "REPEATABLE READ a lock-then-check does not prevent the duplicate "
            "(measured, step 0 T4-T5). Slice 6 plan §5.1 part C (G6-4 (iii)): "
            "one OPEN or IN_PROGRESS diagnostic task per subject of work."
        ),
        proven_by=(
            "test_the_same_open_work_is_refused",
            "test_each_component_of_the_key_separates_two_subjects",
            "test_tasks_of_the_other_writers_are_outside_the_index",
            "test_two_concurrent_runs_raise_one_task",
        ),
    ),
    Delta(
        revision="0007_task_work_and_evidence",
        section="functions",
        object_name="prevent_cited_observation_change()",
        kind="trigger function",
        digest_before=None,
        digest_after="680baf51be46c3cac5a6412406c21a791ad4ef6facd141fbe79928bb39499bd6",
        reason=(
            "The observation a completion cites could be updated or deleted, the "
            "event's reference then becoming NULL silently (measured, step 0 E1). "
            "Slice 6 plan §5.1 part D (G6-8 (iv) (a)): a cited observation cannot "
            "change. Not sufficient alone (F6-18): the completion command's FOR "
            "SHARE lock completes it (step 2)."
        ),
        proven_by=(
            "test_a_cited_observation_cannot_be_updated",
            "test_a_cited_observation_cannot_be_deleted",
            "test_an_uncited_observation_stays_writable",
            "test_deleting_what_a_cited_observation_references_is_refused",
        ),
    ),
    Delta(
        revision="0007_task_work_and_evidence",
        section="triggers",
        object_name="observations.trg_cited_observation_unchanged",
        kind="BEFORE UPDATE OR DELETE trigger calling prevent_cited_observation_change()",
        digest_before=None,
        digest_after="7a7401aefd2d76d2eaf29a5a9a6424270472a484bff7e65ace63d1d256664de7",
        reason=(
            "Attaches the guard above to observations. Declared separately because "
            "the check compares catalog objects one by one, and a function without "
            "its trigger would guard nothing."
        ),
        proven_by=(
            "test_a_cited_observation_cannot_be_updated",
        ),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_threads.ck_whatsapp_thread_ref_scoped',
        kind='CHECK constraint',
        digest_before=None,
        digest_after='a4958970980400de6cdb9a1b63f9e23573b1d771d4cd0b0bb758e2876e16c6a0',
        reason=("Slice 7 plan §5.1 part E (G7-3, review of 4aed49b): a WHATSAPP thread's reference is scoped, <scope>:<id>, so one relay serving several business numbers never gives two of them one reference."),
        proven_by=('test_e_an_unscoped_whatsapp_reference_is_refused',),
    ),
    Delta(
        revision='0008_communication_records',
        section='indexes',
        object_name='communication_threads.ux_whatsapp_thread_ref',
        kind='partial unique index',
        digest_before=None,
        digest_after='657a5e321ee88b4583ccac5f6eb2e2f82f3c72f0c5d417d05d7a2ed859f6de89',
        reason=("Slice 7 plan §5.1 part E (G7-3, review of 4aed49b): nothing made a WHATSAPP thread's reference unique, so an inbound message could resolve to two threads and its party be undetermined. At most one WHATSAPP thread holds a reference."),
        proven_by=('test_e_a_second_whatsapp_thread_with_one_reference_is_refused', 'test_e_two_concurrent_threads_with_one_reference_make_one'),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_messages.ck_message_ref_needs_provider',
        kind='CHECK constraint',
        digest_before=None,
        digest_after='81dabdcfe95706b18915e56dfb77c35637feeafaf2435cd2600f100ef994ee41',
        reason=('With provider NULL, one external_message_ref was stored twice, in two threads, because UNIQUE(provider, external_message_ref) treats NULLs as distinct (measured, step 0 M1). Slice 7 plan §5.1 part A (G7-4).'),
        proven_by=('test_a_a_reference_needs_a_provider',),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_messages.ck_message_provider_known',
        kind='CHECK constraint',
        digest_before=None,
        digest_after='d636314609926800e9879c3d8c4e7f07192f3bf76659dfe7a34e0690fd725b0a',
        reason=("Slice 7 plan §5.1 part A (G7-4, decided in the review of 4aed49b): a provider is defined by the sources for one channel only, WHATSAPP, so 'whatsapp' is the one provider a message may name."),
        proven_by=('test_a_the_provider_is_whatsapp',),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_messages.ck_internal_message_has_no_ref',
        kind='CHECK constraint',
        digest_before=None,
        digest_after='823b181745c2a050faca9be625ed3a6b1f9e02aace096aea2531ffc8e63abd6f',
        reason=('Slice 7 plan §5.1 part A (G7-4): an INTERNAL message is a staff note that no provider carried, so it never holds a provider message reference.'),
        proven_by=('test_a_an_internal_message_has_no_reference',),
    ),
    Delta(
        revision='0008_communication_records',
        section='functions',
        object_name='enforce_message_provider_channel()',
        kind='trigger function',
        digest_before=None,
        digest_after='b6ea3bbf63af8fa67f8c80f31149c0e4fd108be4e3179b76b751ea8af002050b',
        reason=('Slice 7 plan §5.1 part A (G7-4, review of 4aed49b): a message naming a provider belongs to a WHATSAPP thread; the reference is refused in every channel with no defined provider.'),
        proven_by=('test_a_a_provider_needs_a_whatsapp_thread',),
    ),
    Delta(
        revision='0008_communication_records',
        section='triggers',
        object_name='communication_messages.trg_message_provider_channel',
        kind='BEFORE INSERT trigger calling enforce_message_provider_channel()',
        digest_before=None,
        digest_after='f6089bb8d2cc0c50ab5b9677fe2747d63d7159cb14ba5f543b1a91026de98ba1',
        reason=('Attaches the channel rule above to message inserts. Declared separately because the check compares catalog objects one by one, and a function without its trigger guards nothing.'),
        proven_by=('test_a_a_provider_needs_a_whatsapp_thread',),
    ),
    Delta(
        revision='0008_communication_records',
        section='functions',
        object_name='guard_communication_message()',
        kind='trigger function',
        digest_before=None,
        digest_after='bf3708b86c6ece265ddd4e606512307db8564dae9a4ca1464005c7b1d5671b6e',
        reason=('Every UPDATE and DELETE of a message was accepted, its delivery status backwards included (measured, step 0 M3). Slice 7 plan §5.1 part B (G7-5, corrected in revision 4): a message never changes but for its delivery status, by the decided transitions; UNKNOWN never becomes FAILED.'),
        proven_by=('test_b_delivery_status_transitions_are_exactly_the_decided_ones', 'test_b_no_other_column_of_a_message_changes'),
    ),
    Delta(
        revision='0008_communication_records',
        section='triggers',
        object_name='communication_messages.trg_guard_communication_message',
        kind='BEFORE UPDATE OR DELETE trigger calling guard_communication_message()',
        digest_before=None,
        digest_after='dc89ab5e1e6dce6663c4e4294c887c8d2ebb71666f80e0515b09339d5260b551',
        reason=('Attaches the message guard above. Declared separately because the check compares catalog objects one by one, and a function without its trigger guards nothing.'),
        proven_by=('test_b_a_message_cannot_be_deleted',),
    ),
    Delta(
        revision='0008_communication_records',
        section='functions',
        object_name='guard_webhook_event()',
        kind='trigger function',
        digest_before=None,
        digest_after='ef60ec6653fd53b00f464a2813f54afaa1f4471d4dcea7d438604fa64cf51048',
        reason=("A webhook event's payload and status could be rewritten, back to RECEIVED included, and the row deleted (measured, step 0 M3). Slice 7 plan §5.1 part C (G7-2 (v)): an event never changes but for its processing, from RECEIVED or FAILED only."),
        proven_by=('test_c_the_immutable_fields_of_an_event_never_change', 'test_c_processing_moves_only_from_received_or_failed'),
    ),
    Delta(
        revision='0008_communication_records',
        section='triggers',
        object_name='webhook_events.trg_guard_webhook_event',
        kind='BEFORE UPDATE OR DELETE trigger calling guard_webhook_event()',
        digest_before=None,
        digest_after='33774c4a9e86b1d7a15860cc119a2b39d4665af956449db86c3abe1682d0d3fc',
        reason=('Attaches the event guard above. Declared separately because the check compares catalog objects one by one, and a function without its trigger guards nothing.'),
        proven_by=('test_c_an_event_cannot_be_deleted',),
    ),
    Delta(
        revision='0008_communication_records',
        section='functions',
        object_name='guard_communication_thread()',
        kind='trigger function',
        digest_before=None,
        digest_after='f8e4f96fdda2b40cc9a72ef76613051cf84e2e78f1482fdc1c3cef098204b5dd',
        reason=("A thread's links could be re-pointed (measured, step 0 M3). Slice 7 plan §5.1 part D, D2 (review of 4aed49b): a thread never changes after INSERT, at any trigger depth, but for last_message_at moving forward; DELETE is refused."),
        proven_by=('test_d_a_thread_never_changes_after_insert', 'test_d_a_nested_update_is_refused_too'),
    ),
    Delta(
        revision='0008_communication_records',
        section='triggers',
        object_name='communication_threads.trg_guard_communication_thread',
        kind='BEFORE UPDATE OR DELETE trigger calling guard_communication_thread()',
        digest_before=None,
        digest_after='ae92314f62e1082ce3d9a409232dd0e7d4e0204fe21e2defb75069129fff444b',
        reason=('Attaches the thread guard above. Declared separately because the check compares catalog objects one by one, and a function without its trigger guards nothing.'),
        proven_by=('test_d_a_thread_cannot_be_deleted',),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_threads.communication_threads_party_id_fkey',
        kind='FOREIGN KEY, ON DELETE SET NULL made ON DELETE RESTRICT',
        digest_before='d4d851c042dc4fb33fc258e2c8c5f36bd84b0aeb545a7eb9f0bf2e6980c8d28c',
        digest_after='b186c8f6a3302fdf8252823810b4ab28ea0d9c3de78ad67db552908731250255',
        reason=("Slice 7 plan §5.1 part D, D2 (decided in the review of 4aed49b): the frozen ON DELETE SET NULL would let a deletion erase a thread's party, and a guard freezing it would refuse that SET NULL (measured, step 0 M8). The key becomes ON DELETE RESTRICT: the named row cannot be deleted while a communication record names it."),
        proven_by=('test_d_a_named_parent_cannot_be_deleted', 'test_d_the_six_keys_are_restrict'),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_threads.communication_threads_request_id_fkey',
        kind='FOREIGN KEY, ON DELETE SET NULL made ON DELETE RESTRICT',
        digest_before='f0e9177ef5071b796a7b078f32a242fd68c090ccc96afc9a7a504bceaeda1faf',
        digest_after='a25db5a4953083bca0774e35f0bff5936810240ae89dc4ae1f3ac3623c4a8c46',
        reason=("Slice 7 plan §5.1 part D, D2 (decided in the review of 4aed49b): the frozen ON DELETE SET NULL would let a deletion erase a thread's request, and a guard freezing it would refuse that SET NULL (measured, step 0 M8). The key becomes ON DELETE RESTRICT: the named row cannot be deleted while a communication record names it."),
        proven_by=('test_d_a_named_parent_cannot_be_deleted', 'test_d_the_six_keys_are_restrict'),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_threads.communication_threads_property_id_fkey',
        kind='FOREIGN KEY, ON DELETE SET NULL made ON DELETE RESTRICT',
        digest_before='2f7941d1254eec75b887081fb42d9695f7c976e29ecc9d10c734598e23f3b01c',
        digest_after='2dfb56236acc3f057adf2634a05fcc5b177e219fc593e28c9c157f26dbb9f38e',
        reason=("Slice 7 plan §5.1 part D, D2 (decided in the review of 4aed49b): the frozen ON DELETE SET NULL would let a deletion erase a thread's property, and a guard freezing it would refuse that SET NULL (measured, step 0 M8). The key becomes ON DELETE RESTRICT: the named row cannot be deleted while a communication record names it."),
        proven_by=('test_d_a_named_parent_cannot_be_deleted', 'test_d_the_six_keys_are_restrict'),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_threads.communication_threads_opportunity_id_fkey',
        kind='FOREIGN KEY, ON DELETE SET NULL made ON DELETE RESTRICT',
        digest_before='6ab508bf86dde7b6d3cbc0bdd05a8e5c8f6152af514aedfe483128d4b5850db7',
        digest_after='f5e93ec5c613f77726a60ec2449c91c7cfba3b4456c1a19309dadc9961faa0dc',
        reason=("Slice 7 plan §5.1 part D, D2 (decided in the review of 4aed49b): the frozen ON DELETE SET NULL would let a deletion erase a thread's opportunity, and a guard freezing it would refuse that SET NULL (measured, step 0 M8). The key becomes ON DELETE RESTRICT: the named row cannot be deleted while a communication record names it."),
        proven_by=('test_d_a_named_parent_cannot_be_deleted', 'test_d_the_six_keys_are_restrict'),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_threads.communication_threads_created_by_account_id_fkey',
        kind='FOREIGN KEY, ON DELETE SET NULL made ON DELETE RESTRICT',
        digest_before='a68c541212cd89cfc47852276f5dacf868aca392a6d7d1a4887ba0cedec0c3b6',
        digest_after='0cf0a9af519d76d55f1c8c16ab56d7b33df7b8af69de38c338ead99071033971',
        reason=("Slice 7 plan §5.1 part D, D2 (decided in the review of 4aed49b): the frozen ON DELETE SET NULL would let a deletion erase a thread's creating account, and a guard freezing it would refuse that SET NULL (measured, step 0 M8). The key becomes ON DELETE RESTRICT: the named row cannot be deleted while a communication record names it."),
        proven_by=('test_d_a_named_parent_cannot_be_deleted', 'test_d_the_six_keys_are_restrict'),
    ),
    Delta(
        revision='0008_communication_records',
        section='constraints',
        object_name='communication_messages.communication_messages_sent_by_account_id_fkey',
        kind='FOREIGN KEY, ON DELETE SET NULL made ON DELETE RESTRICT',
        digest_before='8a8371cb45e179e5fa072bc5a992fa6d000c3b7614e885a437494d8d7b842e75',
        digest_after='850b7933552e2a12523d15ee7143eb1730badd68b736daf17da94c33a1a44ad8',
        reason=("Slice 7 plan §5.1 part D, D2 (decided in the review of 4aed49b): the frozen ON DELETE SET NULL would let a deletion erase a thread's sending account (on a message), and a guard freezing it would refuse that SET NULL (measured, step 0 M8). The key becomes ON DELETE RESTRICT: the named row cannot be deleted while a communication record names it."),
        proven_by=('test_d_a_named_parent_cannot_be_deleted', 'test_d_the_six_keys_are_restrict'),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='columns',
        object_name='external_lead_contact_attempts.attempt_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='04190af84553cc80a14b64cac3db2b1d48092dbf622a32f40d378d4d83bd642e',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='columns',
        object_name='external_lead_contact_attempts.channel',
        kind='column of a new table',
        digest_before=None,
        digest_after='4f2639902cf7b0c6e8ee8a666dabcce803d2dca291b38e25932a78308fe27895',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='columns',
        object_name='external_lead_contact_attempts.external_lead_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='f95683fa77397a22fe84d7a887f780a28ce0b0fd157b3d77177d729c97131f3c',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='columns',
        object_name='external_lead_contact_attempts.occurred_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='31dfced6be57b1d81962a177c8d1645d902b87667f04ecc913bc8b78c1dabc7f',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='columns',
        object_name='external_lead_contact_attempts.operator_account_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='a1b95a119730b09a2ceacfd59819d73f7672cfaceac9eb41e9ec286787dc6355',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='columns',
        object_name='external_lead_contact_attempts.outcome_code',
        kind='column of a new table',
        digest_before=None,
        digest_after='77d071651c14233987ef6d17105e17b46c02e9c89a1130ffa12c1495e70f6229',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='columns',
        object_name='external_lead_contact_attempts.recorded_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='599bdc9a0c7c717272a429a524239d1810de282b397ce77ae72507b1f28e57ce',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='constraints',
        object_name='external_lead_contact_attempts.ck_lead_attempt_not_future',
        kind='CHECK constraint',
        digest_before=None,
        digest_after='4baf6234591eefdc04668cc123c5d61612137008b766b1594b032b40fd6a4e51',
        reason=('Slice 8 plan §5A.3 part B, the clock rule (M13): occurred_at is not after recorded_at, which the server assigns.'),
        proven_by=('test_b_a_future_occurrence_is_refused_whatever_recorded_at_says',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='constraints',
        object_name='external_lead_contact_attempts.external_lead_contact_attempts_external_lead_id_fkey',
        kind='FOREIGN KEY, ON DELETE RESTRICT',
        digest_before=None,
        digest_after='5b418f06af179267960a9e25daf2a902c5ae20d817de5e6d1726578bca2d7803',
        reason=('Slice 8 plan §5A.3 part B: an attempt names its lead, which cannot be deleted while it does.'),
        proven_by=('test_b_a_lead_with_attempts_cannot_be_deleted', 'test_b_the_table_holds_no_free_text'),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='constraints',
        object_name='external_lead_contact_attempts.external_lead_contact_attempts_operator_account_id_fkey',
        kind='FOREIGN KEY, ON DELETE RESTRICT',
        digest_before=None,
        digest_after='d727bce80148a3f004db0ccd40de8af988723fbc9d8f7b76b63f0a3feebf77be',
        reason=("Slice 8 plan §5A.3 part B: an attempt names the operator's account, which cannot be deleted while it does."),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='constraints',
        object_name='external_lead_contact_attempts.external_lead_contact_attempts_outcome_code_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='7df477748580c8ee168d364688798a11f21a10797327017c8a5cf819f357af52',
        reason=("Slice 8 plan §5A.3 part B: an attempt's outcome is a reason code."),
        proven_by=('test_b_the_outcome_must_be_a_lead_contact_code',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='constraints',
        object_name='external_lead_contact_attempts.external_lead_contact_attempts_pkey',
        kind='PRIMARY KEY',
        digest_before=None,
        digest_after='2be533aeb4035f98d57d4c210ced67ca6cb8f02884e4b7cc7b26d89af32f25a7',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_an_attempt_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='functions',
        object_name='enforce_external_lead_transition()',
        kind='trigger function',
        digest_before=None,
        digest_after='808b27f94886532dbaaa10cf7ffa69b95be9d3ded739a056b3603f1265255f05',
        reason=("Slice 8 plan §5A.1 and §5A.3 part C (M8): the lead's 27 transitions, CONSENTED's party, the closure reasons, a terminal lead's columns frozen but a link NULLable (Q-B1 (a))."),
        proven_by=('test_c_the_trigger_allows_exactly_the_decided_transitions', 'test_c_consented_requires_a_party', 'test_c_closure_reasons_are_the_closures_and_only_theirs', 'test_c_a_terminal_leads_workflow_columns_are_frozen', 'test_c_a_terminal_leads_party_may_become_null'),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='functions',
        object_name='enforce_lead_attempt_insert()',
        kind='trigger function',
        digest_before=None,
        digest_after='33820dbe037c30aa809776a41605a38cd75df01d619e5d2b7687dde399121773',
        reason=('Slice 8 plan §5A.3 part B: recorded_at assigned by the server at insert (M13); the outcome a LEAD_CONTACT code.'),
        proven_by=('test_b_recorded_at_is_the_servers_clock_whatever_is_supplied', 'test_b_the_outcome_must_be_a_lead_contact_code'),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='functions',
        object_name='prevent_lead_attempt_change()',
        kind='trigger function',
        digest_before=None,
        digest_after='cba3e7f5335679256729bbb9707ba339c84bc701282fbb7982b660973ca0090d',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a)): the function that makes the attempts record append-only, raising on UPDATE and DELETE.'),
        proven_by=('test_b_an_attempt_cannot_be_changed_or_deleted',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='indexes',
        object_name='external_lead_contact_attempts.external_lead_contact_attempts_pkey',
        kind='index of the primary key',
        digest_before=None,
        digest_after='e8e7eae1903549075989e285647eb8f8a8fa01f586a21640a7f85f809f9cea4a',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a), approved in the review of 5054bd0): the append-only record of a contact attempt; no free text (Q-A4).'),
        proven_by=('test_b_an_attempt_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='indexes',
        object_name='external_lead_contact_attempts.idx_lead_attempts_lead',
        kind='index',
        digest_before=None,
        digest_after='3e4b97bc509681ef5d75ea4c8ec61ea334f2b81e5f7be2cb4ac63373759704b3',
        reason=("Slice 8 plan §5A.3 part B: a lead's attempts in time order, for the Call Brief."),
        proven_by=('test_b_the_table_holds_no_free_text',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='triggers',
        object_name='external_lead_contact_attempts.audit_external_lead_contact_attempts',
        kind='trigger (frozen audit_row_change)',
        digest_before=None,
        digest_after='92c86f58a68d582a7ab0ce8438fe9f130e2ec5fbb47f8b2f6fe43dc761d3742c',
        reason=('Slice 8 plan §5A.3 part B (Q-A4): each attempt audited whole on insert.'),
        proven_by=('test_b_an_attempt_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='triggers',
        object_name='external_lead_contact_attempts.trg_lead_attempt_immutable',
        kind='trigger',
        digest_before=None,
        digest_after='eeafde6082428febb65c871ba576584f2be169d97ef746eaa5f42ab422a11571',
        reason=('Slice 8 plan §5A.3 part B (G8-2 (a)): an attempt is never changed or deleted; UPDATE and DELETE on the record are refused.'),
        proven_by=('test_b_an_attempt_cannot_be_changed_or_deleted',),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='triggers',
        object_name='external_lead_contact_attempts.trg_lead_attempt_insert',
        kind='trigger',
        digest_before=None,
        digest_after='964019f2b00bbe0be7c40f5393ade4ae3fd97006a873ac76ac800b740ed49745',
        reason=("Slice 8 plan §5A.3 part B: the server's clock and the outcome's category, at insert."),
        proven_by=('test_b_recorded_at_is_the_servers_clock_whatever_is_supplied', 'test_b_the_outcome_must_be_a_lead_contact_code'),
    ),
    Delta(
        revision='0009_external_lead_workflow',
        section='triggers',
        object_name='external_leads.trg_external_lead_transition',
        kind='trigger',
        digest_before=None,
        digest_after='22752414138fb8bf918ca000b2638409049442ec38e16335f2a69fc242f0c99d',
        reason=('Slice 8 plan §5A.1 and §5A.3 part C: attaches the transition guard to external_leads.'),
        proven_by=('test_c_the_trigger_allows_exactly_the_decided_transitions',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposal_decisions.claim_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='6d17f1999cfe3a136bde22029402022a978d816d5cfb0fdaaef8fc369db903c6',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposal_decisions.corrected_value',
        kind='column of a new table',
        digest_before=None,
        digest_after='bed0c52c3064dfcce4767dd7a5d90492a85cfb0863e51ae7f4902d0c81a89d38',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposal_decisions.decided_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='599bdc9a0c7c717272a429a524239d1810de282b397ce77ae72507b1f28e57ce',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposal_decisions.decided_by_account_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='a1b95a119730b09a2ceacfd59819d73f7672cfaceac9eb41e9ec286787dc6355',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposal_decisions.decision',
        kind='column of a new table',
        digest_before=None,
        digest_after='645780fba0f96eb7b7d908949074534f2464e17b6069479a85778bfc94eb008c',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposal_decisions.proposal_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='2c993fd2ec7c9c2a0114b0c692765b88fe12c6cf9414df6496e39be2779c1f32',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposal_decisions.reason_code',
        kind='column of a new table',
        digest_before=None,
        digest_after='0eb2a2b3e78b7889b72c7b3745c235d4dde0c625e53fa061e766b7fc980d7052',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.attribute_code',
        kind='column of a new table',
        digest_before=None,
        digest_after='3dc6335f921cbbdda90f0b0ed4a1074916ba265517b5b57af2f3644b0ccc5bf3',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.candidates',
        kind='column of a new table',
        digest_before=None,
        digest_after='907d7345b23d557c06923c2e527a105b464315f31b4c3e729984dfabef335c7d',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.created_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='9090f96950480c6eaaf3ba3ebd225f5e4d78aa6282ca76121f50bc22b36e6b8a',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.created_by_account_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='dcb7bdce45d91f57d3bb2f38a0b022114942d638b23a3385419c7a3f1559a735',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.extraction_confidence',
        kind='column of a new table',
        digest_before=None,
        digest_after='1cbe2c701913bd2b4e51a7f97400e4301d054cdd0f05fbc6152879d16a93c705',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.kind',
        kind='column of a new table',
        digest_before=None,
        digest_after='77d071651c14233987ef6d17105e17b46c02e9c89a1130ffa12c1495e70f6229',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.model',
        kind='column of a new table',
        digest_before=None,
        digest_after='bc4406d300cf97769de176a3a33ad619ab19dce854511f35f68ba17570b5f6ea',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.model_version',
        kind='column of a new table',
        digest_before=None,
        digest_after='29877f3c08f28c44f82e3b26b09546753e66e329fc35bd776c762d924c70b46c',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.observation_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='f95683fa77397a22fe84d7a887f780a28ce0b0fd157b3d77177d729c97131f3c',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.parser_version',
        kind='column of a new table',
        digest_before=None,
        digest_after='c90be0e0e23b659f5297b6592ef08eca1b3e8b50affe18d5fab052010fa9d511',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.property_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='3d0a7b4fee2febed3696f7bf02b2693c4bf319a4cb008f768f0419b510524ec2',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.proposal_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='04190af84553cc80a14b64cac3db2b1d48092dbf622a32f40d378d4d83bd642e',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.provider',
        kind='column of a new table',
        digest_before=None,
        digest_after='30d4d8ad9ce4bc8a1dc00c66fc1144b0b5b085769cee7f7f8fdee9c7f72bd7d7',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.span_end',
        kind='column of a new table',
        digest_before=None,
        digest_after='6a426545e10ca764e11968d77d9f04359d7959341bc5c7ec1e0bd014a88cb9b5',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.span_start',
        kind='column of a new table',
        digest_before=None,
        digest_after='60cbc65337c4492876721c5cd72e0dfb713cb75c2163ca4c45ad831b81fa729c',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='columns',
        object_name='ai_proposals.value',
        kind='column of a new table',
        digest_before=None,
        digest_after='8c85011196fd350e3350d50bb934e2a258fc6a75d83476022fbae0f77b5c163b',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_neither_table_has_room_for_free_text',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposal_decisions.ai_proposal_decisions_claim_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='01c6cf30f86fc71e656f2bbb0a6ec6312706bbcb20162e6ceb490ee24fc43afd',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposal_decisions.ai_proposal_decisions_claim_id_key',
        kind='UNIQUE',
        digest_before=None,
        digest_after='e25929901b8bbc7d95bd0f50e5599055214fb636917791f9fe70c3a64feb9e30',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposal_decisions.ai_proposal_decisions_decided_by_account_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='9f3f0f24cf6a64f54015d3de839a9442938275f6ada9d70e73168b3c3eb1854f',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposal_decisions.ai_proposal_decisions_pkey',
        kind='PRIMARY KEY',
        digest_before=None,
        digest_after='7accbfa7554a5ff5564f535e7597d6df123763dd4b12c55e6dc867bed2e84c68',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposal_decisions.ai_proposal_decisions_proposal_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='2ec88a67ffd5e17d3ec6efce6f6131a793c783f687c54f44f22fdc78fcb871c5',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposal_decisions.ai_proposal_decisions_reason_code_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='25e618336b21c3ba4dc201f7eb3bb3ffd1809f7fd6f0989e36286e1b860493b8',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposal_decisions.ck_ai_decision_shape',
        kind='CHECK',
        digest_before=None,
        digest_after='28106dc5a4ab213d5e410629e13c8e69a5ac5ece42099845691260771709e534',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): a correction carries a value and a reason, a rejection a reason and no claim, an approval neither."),
        proven_by=('test_a_decision_and_its_shape', 'test_a_rejection_carries_no_claim'),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ai_proposals_attribute_code_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='0174850ee056fd127ba501fb72d3e611de31e395154805bb6a610f7087e9276b',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ai_proposals_created_by_account_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='0cf0a9af519d76d55f1c8c16ab56d7b33df7b8af69de38c338ead99071033971',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ai_proposals_observation_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='38e5069456edc433a9af75a0a064348493b9680e7b0d02e56500fb364a3021d6',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_the_source_and_the_subject_of_a_proposal_are_kept',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ai_proposals_pkey',
        kind='PRIMARY KEY',
        digest_before=None,
        digest_after='7accbfa7554a5ff5564f535e7597d6df123763dd4b12c55e6dc867bed2e84c68',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ai_proposals_property_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='2dfb56236acc3f057adf2634a05fcc5b177e219fc593e28c9c157f26dbb9f38e',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_the_source_and_the_subject_of_a_proposal_are_kept',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ck_ai_proposal_attribute',
        kind='CHECK',
        digest_before=None,
        digest_after='5d4c92d300cff21b9d74d7399e30521c71e8a040d03e118a0eff145405d6ca2f',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): an attribute code for ATTRIBUTE, and for nothing else."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ck_ai_proposal_confidence',
        kind='CHECK',
        digest_before=None,
        digest_after='ea7aeda6f527da11cdec075f882efba6aeacf6d4a8212bb45e00c3d767e6a472',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): extraction confidence is a number from 0 to 1."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ck_ai_proposal_kind',
        kind='CHECK',
        digest_before=None,
        digest_after='18d001a02bf3d9fb90997891e65805fc2e40449af673608bc451da419cc056fa',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the closed list of what may be proposed."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ck_ai_proposal_span',
        kind='CHECK',
        digest_before=None,
        digest_after='c61c809f69d317f78b20215a27ad265f07ba33d39bf9b5077133fc861cb5061f',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): where in the text it was read, so that no words are copied."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='constraints',
        object_name='ai_proposals.ck_ai_proposal_value',
        kind='CHECK',
        digest_before=None,
        digest_after='75839d2de34165c904d043ebfc006c8b6ffacb26f49743426d96bcbbc26883c0',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): one value, or none and two readings at least: ambiguity is stored as such."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='functions',
        object_name='enforce_ai_decision_insert()',
        kind='trigger function',
        digest_before=None,
        digest_after='bfea0324373ac6bddec6fba3f972bbad86c3035cad2f71a57ea8a1df296608c5',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): an ambiguous proposal is never approved, and a reason belongs to AI_PROPOSAL."),
        proven_by=('test_an_ambiguous_proposal_is_not_approved_by_sql_either', 'test_a_decision_and_its_shape'),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='functions',
        object_name='prevent_ai_proposal_change()',
        kind='trigger function',
        digest_before=None,
        digest_after='14bda04676682bfedceadc6d1d309fae645f5dc93d7445883be8d6b2c6343555',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the function that makes both records append-only, raising on UPDATE and DELETE."),
        proven_by=('test_a_proposal_is_never_changed_or_deleted', 'test_a_decision_and_its_shape'),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='indexes',
        object_name='ai_proposal_decisions.ai_proposal_decisions_claim_id_key',
        kind='unique index',
        digest_before=None,
        digest_after='f412c9deeaa80325e0224ff1b4f083c1c32f7d367e86f91b6d6bfecca0cfd245',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='indexes',
        object_name='ai_proposal_decisions.ai_proposal_decisions_pkey',
        kind='index of the primary key',
        digest_before=None,
        digest_after='62e6dea2b1cd9da3819d31e72c9895801efb008a4df2fb012e97157f2e6b8f18',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of the one final human decision on a proposal; no free text."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='indexes',
        object_name='ai_proposals.ai_proposals_pkey',
        kind='index of the primary key',
        digest_before=None,
        digest_after='d76404aed1f7448f89d0a2b42c209101f9456e040a8fc3bbe06eafb815ee0052',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): the append-only record of what the extractor proposed, with its trace (Spec §17.3) and never the words."),
        proven_by=('test_a_proposal_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='indexes',
        object_name='ai_proposals.ux_ai_proposal_field',
        kind='unique index',
        digest_before=None,
        digest_after='1ab0cc36e11fcb675dbb47d3b109c2537db3c1b7e0fec82330b988ec51ebb998',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): one proposal for each observation, property, field and parser version, so that asking twice writes once."),
        proven_by=('test_one_proposal_for_a_field_and_a_parser_version',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='triggers',
        object_name='ai_proposal_decisions.audit_ai_proposal_decisions',
        kind='trigger (frozen audit_row_change)',
        digest_before=None,
        digest_after='c7ed9f4470a9c984bb93b7d1d8ae68301ab06b169a2110037e66c78bb272e4d3',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): each row audited whole on insert; it holds no words of the source."),
        proven_by=('test_both_records_are_audited_on_insert',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='triggers',
        object_name='ai_proposal_decisions.trg_ai_decision_immutable',
        kind='trigger',
        digest_before=None,
        digest_after='baea020a1ad8417322f33d1b677b15970870debcf2bb43e07d7204ba49c7672e',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): UPDATE and DELETE on the record are refused."),
        proven_by=('test_a_decision_and_its_shape',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='triggers',
        object_name='ai_proposal_decisions.trg_ai_decision_insert',
        kind='trigger',
        digest_before=None,
        digest_after='52a6cc7ccb05022021489b8e446035ead962354d9372d651f712d9c3555ff518',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): attaches the guard on approval and reason to every new decision."),
        proven_by=('test_an_ambiguous_proposal_is_not_approved_by_sql_either', 'test_a_decision_and_its_shape'),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='triggers',
        object_name='ai_proposals.audit_ai_proposals',
        kind='trigger (frozen audit_row_change)',
        digest_before=None,
        digest_after='13d8dbd3328cd4e7b4f26ff50ac9d4ca178ffbf08f401adb78c657215bf537b9',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): each row audited whole on insert; it holds no words of the source."),
        proven_by=('test_both_records_are_audited_on_insert',),
    ),
    Delta(
        revision='0010_ai_proposals',
        section='triggers',
        object_name='ai_proposals.trg_ai_proposal_immutable',
        kind='trigger',
        digest_before=None,
        digest_after='dd684af27019e3faf1a0f9d14b10866da4e6cb350d171fec2e20b76e2b463dd8',
        reason=("Slice 9 plan §5.1 (the user's order of 2026-12-26): UPDATE and DELETE on the record are refused."),
        proven_by=('test_a_proposal_is_never_changed_or_deleted',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.byte_size',
        kind='column of a new table',
        digest_before=None,
        digest_after='68aec10c098bfb3fda165f002db68dd72e3f63762b6261a5c887376c8b7dafd9',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.content_hash',
        kind='column of a new table',
        digest_before=None,
        digest_after='77d071651c14233987ef6d17105e17b46c02e9c89a1130ffa12c1495e70f6229',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.created_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='f39b5a0e5ad0cf512817733dafdbc9a37533f0e1a3c20696056776c20e83df48',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.created_by_account_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='7d9fd5a6164b169a320b3bcb5aa9c65332b74a28640087fa97311cfa383dd701',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.evidence_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='3d0a7b4fee2febed3696f7bf02b2693c4bf319a4cb008f768f0419b510524ec2',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.media_type',
        kind='column of a new table',
        digest_before=None,
        digest_after='43bf200440299d299ea534945083bdcb22c407c1ad920a99e309249fedf9e82d',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.property_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='f95683fa77397a22fe84d7a887f780a28ce0b0fd157b3d77177d729c97131f3c',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='columns',
        object_name='property_images.property_image_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='04190af84553cc80a14b64cac3db2b1d48092dbf622a32f40d378d4d83bd642e',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_table_has_no_room_for_the_image',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='constraints',
        object_name='property_images.ck_property_image_hash',
        kind='CHECK',
        digest_before=None,
        digest_after='47773c495e69b23806992ce850424dc81ab1dc449f720637f2b10e0bd9461053',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): a digest is 64 lower-case hexadecimal digits, so equal images compare equal."),
        proven_by=('test_an_image_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='constraints',
        object_name='property_images.ck_property_image_size',
        kind='CHECK',
        digest_before=None,
        digest_after='c3eda90417fafb9857b6c24e7b0a89553ad39f82a66005c6554e59c2ce719d33',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): an image has at least one byte."),
        proven_by=('test_an_image_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='constraints',
        object_name='property_images.ck_property_image_type',
        kind='CHECK',
        digest_before=None,
        digest_after='ed8f7c5aba3f54f2221da6332992a7a1199e993280b3810a6f2f92a32c6c400c',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the three image types the server recognises by their first bytes."),
        proven_by=('test_an_image_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='constraints',
        object_name='property_images.property_images_created_by_account_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='0cf0a9af519d76d55f1c8c16ab56d7b33df7b8af69de38c338ead99071033971',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_an_image_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='constraints',
        object_name='property_images.property_images_evidence_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='d64615bf5434210a960b3bb63ccdbc36b393860437acf6a0002c6fab47133887',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_property_and_the_evidence_of_an_image_are_kept',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='constraints',
        object_name='property_images.property_images_pkey',
        kind='PRIMARY KEY',
        digest_before=None,
        digest_after='873cf38fe388d55df79df4b1d71609729ea9031cd8c5d8d4ddd38b4fdbb4d6e5',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_an_image_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='constraints',
        object_name='property_images.property_images_property_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='2dfb56236acc3f057adf2634a05fcc5b177e219fc593e28c9c157f26dbb9f38e',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_the_property_and_the_evidence_of_an_image_are_kept',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='functions',
        object_name='prevent_property_image_change()',
        kind='trigger function',
        digest_before=None,
        digest_after='0aa362c92f1aa950d422b6e5de3105dc36ed7d1d19fae3dac2194a929218296f',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the function that makes the record append-only, raising on UPDATE and DELETE."),
        proven_by=('test_an_image_is_never_changed_or_deleted',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='indexes',
        object_name='property_images.property_images_pkey',
        kind='index of the primary key',
        digest_before=None,
        digest_after='ac0e91c913e7388d3e7ebf7ba385c7fa2268217d496030a2f90c2357c7e85344',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): the append-only record that an image was seen for a property; its digest, never its bytes."),
        proven_by=('test_an_image_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='indexes',
        object_name='property_images.ux_property_image',
        kind='unique index',
        digest_before=None,
        digest_after='5009786240b9d59adc9887d825e091c3397102c95db076fac67e0e16c9bde25a',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): one record for a property and a digest, so that recording twice writes once."),
        proven_by=('test_one_row_for_a_property_and_a_digest',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='triggers',
        object_name='property_images.audit_property_images',
        kind='trigger (frozen audit_row_change)',
        digest_before=None,
        digest_after='06325ce49735c2387f09c21b2eb4e2bfaf9f7ca3d2073829a449e306f5e3cf04',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): each row audited whole on insert; it holds no byte of the image."),
        proven_by=('test_an_image_is_audited_on_insert',),
    ),
    Delta(
        revision='0011_deferred_rows',
        section='triggers',
        object_name='property_images.trg_property_image_immutable',
        kind='trigger',
        digest_before=None,
        digest_after='7b1876aad635711cefae70d1cb7ed17ad8d973418c049eadecbe7d4bd2e2af51',
        reason=("Slice 9 plan §11.3 (the user's decision of 2026-12-26): UPDATE and DELETE on the record are refused."),
        proven_by=('test_an_image_is_never_changed_or_deleted',),
    ),
    Delta(
        revision='0012_opportunity_responses',
        section='triggers',
        object_name='opportunity_responses.prevent_opportunity_response_change',
        kind='trigger (frozen prevent_immutable_history_change)',
        digest_before=None,
        digest_after='08a1378deaf1e1010076ce50b146f116aff019ebd305e1dfb795883b12f05597',
        reason=("Slice 10 plan §5.1 (approved by the user on 2026-12-26): a customer's answer is kept as given; UPDATE and DELETE on it are refused."),
        proven_by=('test_an_answer_cannot_be_rewritten', 'test_an_answer_cannot_be_deleted'),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.willingness_statement_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='04190af84553cc80a14b64cac3db2b1d48092dbf622a32f40d378d4d83bd642e',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.property_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='f95683fa77397a22fe84d7a887f780a28ce0b0fd157b3d77177d729c97131f3c',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.party_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='3d0a7b4fee2febed3696f7bf02b2693c4bf319a4cb008f768f0419b510524ec2',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.transaction_type',
        kind='column of a new table',
        digest_before=None,
        digest_after='e877af966cfdac6883fc4489f7b3f2ec57aab3ca684331dd26e184cff0698e21',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.stance',
        kind='column of a new table',
        digest_before=None,
        digest_after='43bf200440299d299ea534945083bdcb22c407c1ad920a99e309249fedf9e82d',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.expected_price_dzd',
        kind='column of a new table',
        digest_before=None,
        digest_after='ecb69734b9154587d0a55664e67c7e470e3cb18d8675e045a79722d4c54c5f23',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.price_negotiable',
        kind='column of a new table',
        digest_before=None,
        digest_after='40c5130a065707122829d54fcadf7747e50b058c256cc66b44441f853e4e3308',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.permission_scope',
        kind='column of a new table',
        digest_before=None,
        digest_after='de8f092bc1055712cb95e2e75b8de98838f7a58b4076e28f095f57d86d59fd5d',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.stated_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='6001869054bef1b1d91cc0fdd43dd16b6e5cf6386c557854e4eb5cc2e8b0a750',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.recorded_by_account_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='e930c81846a2a409821da13d536ea375124a3dee34bda8a1e09dbd52a95fcdae',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='columns',
        object_name='property_willingness_statements.recorded_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='fadc655a716397d823aa8e798f31f2e07e9c16a6290c323f3cc281bd32bee7f5',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): what a party said about selling a POTENTIAL property, one append-only row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.ck_willingness_price',
        kind='CHECK',
        digest_before=None,
        digest_after='1621b961559743eb164ac6e41e8f6de0844333580b45e15ce90682b2ce2e03df',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): SALE only, two stances, no negative price.'),
        proven_by=('test_a_statement_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.ck_willingness_refusal_without_terms',
        kind='CHECK',
        digest_before=None,
        digest_after='1a04cb0ed3c749a3120577d7fecb0f3fcc48294b9c98bf9f547191ecad390adf',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): a refusal names no price.'),
        proven_by=('test_a_statement_out_of_shape_is_refused', 'test_a_refusal_with_no_price_is_kept'),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.ck_willingness_sale',
        kind='CHECK',
        digest_before=None,
        digest_after='d3efd04f67a34a55300e9213e0ddf2bdb4d3c3e124957bab22fd349547f9e975',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): SALE only, two stances, no negative price.'),
        proven_by=('test_a_statement_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.ck_willingness_stance',
        kind='CHECK',
        digest_before=None,
        digest_after='75b9ef8b827e831cbbe28f7519943323fa39f98383102414c2a7ecd6aedb7e35',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): SALE only, two stances, no negative price.'),
        proven_by=('test_a_statement_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.property_willingness_statements_party_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='b186c8f6a3302fdf8252823810b4ab28ea0d9c3de78ad67db552908731250255',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): the property, the party and the recorder of a statement are kept (ON DELETE RESTRICT).'),
        proven_by=('test_the_property_the_party_and_the_recorder_are_kept',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.property_willingness_statements_pkey',
        kind='PRIMARY KEY',
        digest_before=None,
        digest_after='2ffe85509184bac9ce519bb46530dc2d8e799b74d487fdd2e2ee15af73ac9a1b',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): one row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.property_willingness_statements_property_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='2dfb56236acc3f057adf2634a05fcc5b177e219fc593e28c9c157f26dbb9f38e',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): the property, the party and the recorder of a statement are kept (ON DELETE RESTRICT).'),
        proven_by=('test_the_property_the_party_and_the_recorder_are_kept',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='constraints',
        object_name='property_willingness_statements.property_willingness_statements_recorded_by_account_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='8a5cf9dbfac938f55370705c33b6e442cf7983c96cf650d4749ad0278fb77e0d',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): the property, the party and the recorder of a statement are kept (ON DELETE RESTRICT).'),
        proven_by=('test_the_property_the_party_and_the_recorder_are_kept',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='indexes',
        object_name='property_willingness_statements.idx_willingness_latest',
        kind='index',
        digest_before=None,
        digest_after='14146f1fffae18b18201cdd5ca8b263b552baa32c02fa14de9803ed4984c757f',
        reason=("D05 plan §3 (approved by the user on 2026-12-29): serves the reading of each party's latest statement; it refuses nothing."),
        proven_by=('test_the_latest_said_is_in_force_not_the_latest_entered',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='indexes',
        object_name='property_willingness_statements.property_willingness_statements_pkey',
        kind='index of the primary key',
        digest_before=None,
        digest_after='99dca287d07518892d8fa027a8df9b033ee0a7ef216e7bd79252ce92e98ea528',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): one row a statement.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='triggers',
        object_name='property_willingness_statements.audit_property_willingness_statements',
        kind='trigger (frozen audit_row_change)',
        digest_before=None,
        digest_after='5cdce090fbced6c9746569ca574b9af9b5a5ab3467e60ab8ba32216985a92618',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): each statement is audited whole on insert.'),
        proven_by=('test_a_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0013_willingness_statements',
        section='triggers',
        object_name='property_willingness_statements.prevent_willingness_statement_change',
        kind='trigger (frozen prevent_immutable_history_change)',
        digest_before=None,
        digest_after='0c67e549ecc5b7d24ce09e52ff6978fa3a54bb8e22b5131d0edd2a54f2e048e9',
        reason=('D05 plan §3 (approved by the user on 2026-12-29): a statement is kept as said; UPDATE and DELETE on it are refused.'),
        proven_by=('test_a_statement_cannot_be_rewritten', 'test_a_statement_cannot_be_deleted'),
    ),
    Delta(
        revision='0014_content_erasure',
        section='functions',
        object_name='guard_communication_message()',
        kind='trigger function',
        digest_before='bf3708b86c6ece265ddd4e606512307db8564dae9a4ca1464005c7b1d5671b6e',
        digest_after='e353fc45802929fcf4ded3c37dbccca14b8e9a9e49f7accd8703fe91f96aa114',
        reason=("J03 plan §6 (approved by the user on 2026-12-30): archived content could be erased by nobody. A message's content may now become NULL, once, only with its reason and time; every other change is refused as before."),
        proven_by=('test_the_content_is_erased_with_its_reason_and_time', 'test_anything_but_that_erasure_is_refused', 'test_what_was_erased_is_not_erased_again_and_never_comes_back'),
    ),
    Delta(
        revision='0015_market_statements',
        section='columns',
        object_name='request_market_statements.market_statement_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='04190af84553cc80a14b64cac3db2b1d48092dbf622a32f40d378d4d83bd642e',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): what a customer said of the market when their request was registered, one append-only row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='columns',
        object_name='request_market_statements.recorded_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='599bdc9a0c7c717272a429a524239d1810de282b397ce77ae72507b1f28e57ce',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): what a customer said of the market when their request was registered, one append-only row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='columns',
        object_name='request_market_statements.recorded_by_account_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='a1b95a119730b09a2ceacfd59819d73f7672cfaceac9eb41e9ec286787dc6355',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): what a customer said of the market when their request was registered, one append-only row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='columns',
        object_name='request_market_statements.request_id',
        kind='column of a new table',
        digest_before=None,
        digest_after='f95683fa77397a22fe84d7a887f780a28ce0b0fd157b3d77177d729c97131f3c',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): what a customer said of the market when their request was registered, one append-only row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='columns',
        object_name='request_market_statements.searching_since',
        kind='column of a new table',
        digest_before=None,
        digest_after='78b5a8f3ab06a1168c328506c8731c9c3f0357ef88b232fbfa04a9bfb83d757c',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): what a customer said of the market when their request was registered, one append-only row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='columns',
        object_name='request_market_statements.stated_at',
        kind='column of a new table',
        digest_before=None,
        digest_after='31dfced6be57b1d81962a177c8d1645d902b87667f04ecc913bc8b78c1dabc7f',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): what a customer said of the market when their request was registered, one append-only row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='columns',
        object_name='request_market_statements.suitable_found_30_days',
        kind='column of a new table',
        digest_before=None,
        digest_after='7d467efb1ad348dc28261e83a2c9ceb11e625dda9f9305ee3f01587c72cc5b60',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): what a customer said of the market when their request was registered, one append-only row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='constraints',
        object_name='request_market_statements.ck_market_searching_since',
        kind='CHECK',
        digest_before=None,
        digest_after='7c1805f69b341d314007f9517b9b5b568ab6207fca2d38ca7a41da8266aa1b52',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): a statement holds one of the five approved durations and a number that is not negative.'),
        proven_by=('test_a_market_statement_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0015_market_statements',
        section='constraints',
        object_name='request_market_statements.ck_market_suitable_found',
        kind='CHECK',
        digest_before=None,
        digest_after='390eb1a66d9b97985ce5e47e8c1d31a3149a94cb262237c472645d8f10a092dc',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): a statement holds one of the five approved durations and a number that is not negative.'),
        proven_by=('test_a_market_statement_out_of_shape_is_refused',),
    ),
    Delta(
        revision='0015_market_statements',
        section='constraints',
        object_name='request_market_statements.request_market_statements_pkey',
        kind='primary key',
        digest_before=None,
        digest_after='f271ed1b01a15badf321620a593eefd21e62b04999e86b7efc8d3d5b2ec4e304',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): one row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='constraints',
        object_name='request_market_statements.request_market_statements_recorded_by_account_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='8a5cf9dbfac938f55370705c33b6e442cf7983c96cf650d4749ad0278fb77e0d',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): the request and the recorder of a statement are kept (ON DELETE RESTRICT).'),
        proven_by=('test_the_request_and_the_recorder_of_a_market_statement_are_kept',),
    ),
    Delta(
        revision='0015_market_statements',
        section='constraints',
        object_name='request_market_statements.request_market_statements_request_id_fkey',
        kind='FOREIGN KEY',
        digest_before=None,
        digest_after='a25db5a4953083bca0774e35f0bff5936810240ae89dc4ae1f3ac3623c4a8c46',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): the request and the recorder of a statement are kept (ON DELETE RESTRICT).'),
        proven_by=('test_the_request_and_the_recorder_of_a_market_statement_are_kept',),
    ),
    Delta(
        revision='0015_market_statements',
        section='indexes',
        object_name='request_market_statements.idx_market_statement_latest',
        kind='index',
        digest_before=None,
        digest_after='13e64a0559bce18a0ce1826cb76c4b7eba5e0a01121b8d598bebc65e26a33341',
        reason=("Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): serves the reading of a request's latest statement; it refuses nothing."),
        proven_by=('test_the_latest_said_counts_and_the_request_counts_once',),
    ),
    Delta(
        revision='0015_market_statements',
        section='indexes',
        object_name='request_market_statements.request_market_statements_pkey',
        kind='index of the primary key',
        digest_before=None,
        digest_after='e07d86be9926f2786fe5f44b98bc19060c69eb8e557312ec68e3abc520240d39',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): one row a statement.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='triggers',
        object_name='request_market_statements.audit_request_market_statements',
        kind='trigger (frozen audit_row_change)',
        digest_before=None,
        digest_after='12d43d7466935d2409ee63503ba7e0a689d8d6906cb4383370013ccf0e5398c7',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): each statement is audited whole on insert.'),
        proven_by=('test_a_market_statement_is_audited_whole_on_insert',),
    ),
    Delta(
        revision='0015_market_statements',
        section='triggers',
        object_name='request_market_statements.prevent_market_statement_change',
        kind='trigger (frozen prevent_immutable_history_change)',
        digest_before=None,
        digest_after='50a5604a6b2d0be4d72eb4fd26569a32a4cafc1cc8df2b230fd991bbbb6656c5',
        reason=('Q10-5, PILOT_RULE §5 (approved by the user on 2026-12-31): a statement is kept as said; UPDATE and DELETE on it are refused.'),
        proven_by=('test_a_market_statement_cannot_be_rewritten', 'test_a_market_statement_cannot_be_deleted'),
    ),
)


def for_revision(revision: str) -> tuple[Delta, ...]:
    return tuple(d for d in DELTAS if d.revision == revision)


def net() -> dict[tuple[str, str], Delta]:
    """What `head` differs by, one delta an object. `0014` is the first revision to change an
    object an earlier one created: the two are joined, and each must begin where the one before
    it ended."""
    out: dict[tuple[str, str], Delta] = {}
    for d in DELTAS:
        key = (d.section, d.object_name)
        if key in out:
            assert d.digest_before == out[key].digest_after, f"{d.revision}: {key} broken chain"
            d = replace(d, digest_before=out[key].digest_before)
        out[key] = d
    return out


def expected_after(section: str, object_name: str) -> str | None:
    """The digest an object is approved to have at `head`, or `None` if it has
    no delta and must therefore match the baseline exactly."""
    d = net().get((section, object_name))
    return d.digest_after if d else None


def declared_objects() -> frozenset[tuple[str, str]]:
    return frozenset((d.section, d.object_name) for d in DELTAS)
