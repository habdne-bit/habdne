#!/usr/bin/env python3
"""Generate the Slice 9 closure evidence from a real test run.

Plan: `docs/gate/SLICE_9_PLAN.md` §3 (the scope and the prohibitions, row by
row), §11.5 step 7 ("every row of the allowed scope linked to a passing test"). Slice 9 has no STOP GATE; this document is **not** called one.

As Slice 8's generator, it takes every status from a JUnit report: by default
the committed clean-tree run. Before any provenance is claimed,
`run_binding.check` must find the report's digest and counts to be the
recorded ones, no failed case, and the current tree's source fingerprint to be
the run's and the gate run's. **No skipped case is accepted.**

**What it computes from the tree:**
- the writers of the two tables Slice 9 adds and of those a proposal must not
  reach; who calls the function that makes a claim;
- the modules under `src/` that could open a connection: a language model
  could not be connected without one; and that no provider is in the layer's
  own list of connected ones;
- the addendum's binding, and that each Slice 9 operation is routed.

This is an inventory of the statements read here, **not a guarantee against a
superuser's writes** (K06).

Usage:
  db/gate/slice9_evidence.py [--junit PATH]           # write the document
  db/gate/slice9_evidence.py [--junit PATH] --check   # fail if stale or unproven
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import pathlib
import re
import sys

import run_binding
import yaml
from slice7_evidence import _routed, _status, _writers, parse

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_JUNIT = ROOT / "docs" / "gate" / "evidence" / "junit-run.xml"
GATE_RUN = ROOT / "docs" / "gate" / "evidence" / "gate-run.txt"
ADDENDA = tuple(ROOT / "docs" / "contract" / "addenda" / name for name in (
    "ADD-SLICE9_ai_assistance.yaml", "ADD-SLICE9-B_deferred_rows.yaml"))
OUT = ROOT / "docs" / "gate" / "SLICE_9_EVIDENCE.md"

M10, IDENT = "test_migration_0010_ai_proposals", "test_slice3_identity"
S1, S2, S3, S5, S6 = (f"test_slice9_step{n}" for n in (1, 2, 3, 5, 6))

#: Plan §3, the allowed scope: (the slices document's wording, tests). A row without a test is a problem.
SCOPE = (
    ("extract proposed structured fields from Arabic/French/Algerian text",
     (f"{S1}::test_attribute_is_read", f"{S1}::test_area_is_read_with_its_unit_and_its_basis",
      f"{S1}::test_a_whole_advertisement",
      f"{S5}::test_the_state_of_construction_is_read",
      f"{S5}::test_what_does_not_say_the_buildings_state_proposes_none",
      f"{S2}::test_propose_answers_every_proposal_in_the_addendums_shape")),
    ("normalize local expressions and prices",
     (f"{S1}::test_price_with_its_unit_is_read_in_dinars",
      f"{S1}::test_price_without_its_unit_is_ambiguous",
      f"{S1}::test_f3_is_three_rooms_and_says_nothing_of_bedrooms")),
    ("propose location mapping",
     (f"{S1}::test_location_is_mapped_to_one_existing_place",
      f"{S1}::test_location_the_bare_name_tililane_is_never_settled_by_the_parser",
      f"{S1}::test_propose_leaves_out_an_inactive_location_and_an_unconfirmed_alias")),
    ("propose semantic candidate discovery",
     (f"{S6}::test_a_concept_is_read_in_arabic_dialect_and_french",
      f"{S6}::test_a_property_is_found_by_what_its_words_mean",
      f"{S6}::test_a_property_that_fails_a_required_criterion_never_appears",
      f"{S6}::test_only_the_words_behind_an_active_claim_speak_for_the_property",
      f"{S6}::test_discovery_is_recorded_once_and_writes_nothing")),
    ("propose property-identity candidates",
     (f"{S3}::test_a_verified_phone_shared_by_two_offerers_is_strong",
      f"{S3}::test_the_same_number_of_floors_is_medium_and_another_is_no_contradiction",
      f"{S3}::test_two_confirmed_floors_that_differ_are_a_contradiction",
      f"{S5}::test_several_identical_images_are_strong_evidence_and_one_is_none",
      f"{S5}::test_an_omitted_version_is_the_new_default",
      f"{S3}::test_the_first_version_answers_as_before_whatever_the_new_one_would_see")),
    ("summarize calls/messages",
     (f"{S6}::test_a_thread_is_counted_and_dated",
      f"{S6}::test_the_facts_and_topics_of_archived_messages_and_of_calls",
      f"{S6}::test_what_the_opportunitys_commands_record_is_on_its_buyers_thread_only",
      f"{S6}::test_no_body_is_read_without_a_consent_in_force_now")),
    ("verbalize deterministic explanation",
     (f"{S2}::test_the_narrative_has_one_line_for_the_verdict_and_each_criterion_and_reason",
      f"{S2}::test_a_real_match_is_narrated_without_a_number")),
    ("flag contradictions/missing information",
     (f"{S2}::test_a_bare_property_misses_the_four",
      f"{S2}::test_two_claims_that_differ_are_flagged_once_for_their_attribute",
      f"{S2}::test_m14_three_rejections_in_one_place_are_flagged_and_the_request_unchanged")),
)
#: Plan §3, the prohibitions: (the slices document's wording, tests).
PROHIBITED = (
    ("creating Opportunity autonomously",
     (f"{S1}::test_propose_stores_the_trace_of_the_frozen_list",
      f"{S1}::test_approving_anything_else_changes_nothing_but_the_record",
      f"{S2}::test_propose_changes_no_other_table_but_the_key")),
    ("changing REQUEST criteria silently",
     (f"{S1}::test_approving_anything_else_changes_nothing_but_the_record",
      f"{S2}::test_m14_three_rejections_in_one_place_are_flagged_and_the_request_unchanged")),
    ("declaring legal verification",
     (f"{S1}::test_approving_an_attribute_writes_one_declared_claim_with_its_trace",
      f"{S2}::test_an_approved_attribute_becomes_one_declared_claim")),
    ("merging properties autonomously",
     (f"{S3}::test_v3_proposes_and_a_reviewer_still_decides",
      f"{IDENT}::test_generation_only_ever_writes_pending_review")),
    ("exposing private commercial facts",
     (f"{S2}::test_the_narrative_does_not_tell_a_private_expectation_from_a_public_price",
      f"{S6}::test_no_word_of_either_side_is_answered",
      f"{S6}::test_no_stored_word_is_quoted_and_nothing_is_written",
      f"{S6}::test_who_may_not_read_and_an_unknown_id",
      f"{S2}::test_propose_answers_no_word_of_the_text",
      f"{S2}::test_a_role_outside_the_contract_is_refused_before_any_object_is_read")),
    ("sending sensitive communications without approved workflow",
     (f"{S1}::test_the_module_opens_nothing", f"{S6}::test_the_layer_itself_opens_nothing",
      f"{S6}::test_a_summary_never_goes_to_a_provider")),
)
#: The slices document's "Data to retain": (item, where it is kept).
RETAINED = (
    ("model/provider/version", "`ai_proposals.provider`, `.model`, `.model_version`"),
    ("parser/prompt version", "`ai_proposals.parser_version`: the rules' version, and before it the "
     "prompt's when a provider read the text"),
    ("source observation", "`ai_proposals.observation_id`"),
    ("extraction confidence", "`ai_proposals.extraction_confidence`"),
    ("proposal", "`ai_proposals.value`, `.candidates`"),
    ("human confirmation/correction/rejection", "`ai_proposal_decisions`"),
    ("final outcome where applicable", "`ai_proposal_decisions.claim_id`"),
)
RETAINED_TESTS = (f"{S1}::test_propose_stores_the_trace_of_the_frozen_list",
                  f"{S1}::test_approving_an_attribute_writes_one_declared_claim_with_its_trace",
                  f"{S1}::test_a_rejection_writes_no_claim",
                  f"{S6}::test_a_models_reading_is_stored_with_its_trace_and_its_place_in_the_text")
#: The other rules: (rule, tests).
RULES = (
    ("the switch: off, nothing is generated and a person's work goes on; the core answers "
     "alike on or off",
     (f"{S2}::test_only_the_exact_word_on_switches_on",
      f"{S2}::test_off_the_four_that_generate_answer_503_and_write_nothing",
      f"{S2}::test_off_a_person_still_reads_and_decides",
      f"{S2}::test_the_core_answers_alike_with_the_assistance_off")),
    ("each operation's roles, and the separation of duties (INV-2)",
     (f"{S2}::test_the_policy_table_enforces_the_six_operations_with_their_roles",
      f"{S2}::test_each_role_of_the_contract_is_answered",
      f"{S2}::test_an_account_holding_both_roles_is_refused_on_a_command")),
    ("an id that names nothing: 403, recorded, never 404",
     (f"{S2}::test_an_id_that_names_nothing_is_403_recorded_and_writes_nothing",
      f"{S2}::test_a_property_that_names_nothing_is_403_recorded")),
    ("an ambiguous proposal is never approved; a decision is final",
     (f"{S1}::test_an_ambiguous_proposal_cannot_be_approved_and_can_be_corrected",
      f"{S1}::test_a_decision_is_final",
      f"{S2}::test_a_decision_replays_with_its_key_and_is_final_without")),
    ("two people at once: one decision and one claim; one row for each field",
     (f"{S1}::test_two_people_deciding_at_once_leave_one_decision_and_one_claim",
      f"{S1}::test_two_people_proposing_at_once_leave_one_row_each_field")),
    ("an image's digest is the server's, and the image is kept nowhere",
     (f"{S5}::test_an_images_digest_type_and_size_are_recorded",
      f"{S5}::test_the_image_itself_is_kept_nowhere",
      f"{S5}::test_what_is_no_image_is_422_and_writes_nothing",
      f"{S5}::test_two_people_at_once_leave_one_image_and_one_evidence")),
    ("the provider layer (a stand-in written in the test): what a model may not do",
     (f"{S6}::test_no_provider_is_connected",
      f"{S6}::test_any_other_name_is_503_and_never_the_rules_in_its_place",
      f"{S6}::test_phones_and_addresses_are_masked_before_the_text_leaves",
      f"{S6}::test_what_a_model_invents_is_dropped_and_the_rest_kept",
      f"{S6}::test_where_our_rules_read_the_quote_their_reading_stands",
      f"{S6}::test_a_denial_outside_the_quote_is_still_a_denial",
      f"{S6}::test_an_answer_out_of_shape_is_503_and_writes_nothing",
      f"{S6}::test_a_person_decides_a_models_proposal_as_any_other")),
)

PROPOSALS = "src/turab/services/ai_proposals.py"
#: Every writer of these tables under `src/`, by kind.
WRITES = {
    "ai_proposals": {"INSERT": [PROPOSALS], "UPDATE": [], "DELETE": []},
    "ai_proposal_decisions": {"INSERT": [PROPOSALS], "UPDATE": [], "DELETE": []},
    "property_images": {"INSERT": ["src/turab/services/property_images.py"], "UPDATE": [],
                        "DELETE": []},
    "opportunities": {"INSERT": ["src/turab/services/match_review.py"]},
    "request_criteria": {"INSERT": ["src/turab/services/requests.py"],
                         "UPDATE": ["src/turab/services/requests.py"]},
    "verification_events": {"INSERT": ["src/turab/services/truth.py"]},
    "property_identity_aliases": {"INSERT": ["src/turab/services/identity.py"], "UPDATE": [],
                                  "DELETE": []},
}
CLAIM_CALLERS = ["src/turab/api/routes/truth.py", PROPOSALS]
#: What a module would import to reach another machine, or a program that does.
CONNECTORS = frozenset({
    "aiohttp", "anthropic", "asyncio", "ftplib", "google", "grpc", "http", "httpx", "mistralai",
    "ollama", "openai", "requests", "smtplib", "socket", "ssl", "subprocess", "telnetlib",
    "urllib", "urllib3", "websockets", "xmlrpc"})
OPERATIONS = ("postObservationsObservationIdAiProposals", "getObservationsObservationIdAiProposals",
              "postAiProposalsProposalIdDecision", "getMatchesMatchIdNarrative",
              "getPropertiesPropertyIdAssistanceFlags", "getRequestsRequestIdAssistanceFlags",
              "postPropertiesPropertyIdImages", "getRequestsRequestIdDiscovery",
              "getCommunicationThreadsThreadIdSummary")
#: The provider layer's own list, exactly as it must stand: none connected.
PROVIDER = "src/turab/assistance/provider.py"
NONE_CONNECTED = "CONNECTED: Mapping[str, Model] = MappingProxyType({})"

DEFERRED = (
    "**no language model is connected** (Q9-1, decided by the user on 2026-12-26): the layer "
    "is complete and tested with stand-ins written in the tests; connecting a real one waits "
    "for R-1 and is a decision of its own, and how well one would read is unknown",
    "**pgvector, pg_trgm and a perceptual image hash** (frozen deferral, Spec §28): discovery "
    "is by a closed vocabulary, and only images of the same bytes are found identical",
)
CARRIED = (
    "**R-1 is UNMET** (`R1_CLOSURE_RECORD.md`): no real event may be received, so every text "
    "read here is synthetic and ours; no accuracy figure is claimed",
    "**K06 is UNPROVEN** (EN-02): `0010`'s and `0011`'s refusals are trigger- and constraint-level, never "
    "counted as K06",
    "**G4-5R is open:** the scope is SALE only; a text that speaks of renting proposes no "
    "price",
    "**OQ8-1:** `raw_text` capture is not widened",
)


def mapped_names() -> set[str]:
    return set(RETAINED_TESTS).union(
        *(tests for group in (SCOPE, PROHIBITED, RULES) for _, tests in group))


def _python(*parts: str):
    return sorted((ROOT / "src" / "turab").joinpath(*parts).rglob("*.py"))


def _claim_callers() -> list[str]:
    return sorted(str(p.relative_to(ROOT)) for p in _python()
                  if re.search(r"\btruth\.record_claim\(", p.read_text(encoding="utf-8")))


def _connectors() -> list[str]:
    """Every module under `src/` that imports one of CONNECTORS, anywhere in it."""
    found = set()
    for path in _python():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import) else
                     [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level
                     else [])
            found.update(f"{path.relative_to(ROOT)} imports {n}" for n in names
                         if n.split(".")[0] in CONNECTORS)
    return sorted(found)


def _none_connected() -> bool:
    source = (ROOT / PROVIDER).read_text(encoding="utf-8")
    return re.findall(r"^CONNECTED\b.*$", source, re.M) == [NONE_CONNECTED]


def _header(junit: pathlib.Path, problems: list[str]) -> list[str]:
    shown = junit.relative_to(ROOT) if junit.is_relative_to(ROOT) else junit
    out = ["# Slice 9 — closure evidence", "",
           f"**Generated** by `db/gate/slice9_evidence.py` from `{shown}`. **Do not edit.**", "",
           "> Slice 9, AI Assistance / Advanced Identity Signals. **Not a STOP GATE.** **No "
           "language model is connected.** **R-1 is UNMET: no real event may be received.** "
           "**K06 UNPROVEN.** **SALE only.** The limits of §6 "
           "are never PASS. **Not a release authorization.**", ""]
    if junit != DEFAULT_JUNIT.resolve():
        problems.append("the report is not the committed run; the document is not evidence")
        return out + ["- **UNBOUND RUN**: this report is not the committed clean-tree run, "
                      "and no commit or fingerprint is claimed for it."]
    recorded, binding = run_binding.check(ROOT)
    binding += run_binding.recorded_fingerprint_problems(GATE_RUN, ROOT)
    problems += binding
    cases = run_binding.counted(junit)
    if cases.skipped:
        problems.append(f"the run skipped {cases.skipped} cases; Slice 9's evidence requires none")
    return out + [
        f"- The JUnit run is recorded at commit `{recorded.get('commit')}`, source fingerprint "
        f"`{recorded.get('fingerprint')}`, report sha256 `{recorded.get('report_sha256')}` "
        "(`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`, which names the server too).",
        f"- Counted in the report: {cases.tests} test cases, {cases.failures} failures, "
        f"{cases.errors} errors, {cases.skipped} skipped (none is accepted).",
        "- Binding (`db/gate/run_binding.py`): "
        + ("the report's digest and counts are the recorded ones, and the current tree's "
           "source fingerprint is the run's and the gate run's." if not binding
           else "**FAILED**: " + "; ".join(binding) + ".")]


def _table(results, problems, heading: str, rows, where: str) -> list[str]:
    out = [f"| {heading} | Test | Status |", "|---|---|---|"]
    for what, tests in rows:
        if not tests:
            problems.append(f"{where}: no test is mapped to: {what}")
        out += [f"| {what} | `{n}` | {_status(results, n, problems, where)} |" for n in tests]
    return out


def render(results: dict[str, str], junit: pathlib.Path) -> tuple[str, list[str]]:
    problems: list[str] = []
    out = _header(junit, problems)
    out += ["- Tests are named `module::name`.",
            "- These are our runs. Nobody else has re-run them, and no step of Slice 9 has "
            "been independently reviewed.", "",
            "## 1. The allowed scope (plan §3)", ""]
    out += _table(results, problems, "Slices document's wording", SCOPE, "scope")
    out += ["", "## 2. The prohibitions (plan §3)", ""]
    out += _table(results, problems, "Prohibited", PROHIBITED, "prohibited")
    out += ["", "## 3. The data to retain", "", "| Item | Kept in |", "|---|---|"]
    out += [f"| {item} | {where} |" for item, where in RETAINED]
    out += ["", "Held by: " + "; ".join(
        f"`{n}` {_status(results, n, problems, 'retained')}" for n in RETAINED_TESTS) + "."]
    out += ["", "## 4. The other rules (plan §5)", ""]
    out += _table(results, problems, "Rule", RULES, "rule")

    out += ["", "## 5. Computed from the tree", "",
            "An inventory of the application's statements under `src/`, read by this "
            "generator. **It is not a guarantee against a superuser's writes** (K06).", "",
            "| Table | Kind | Decided | Found | |", "|---|---|---|---|---|"]
    for table, kinds in WRITES.items():
        for kind, decided in kinds.items():
            found = _writers(kind, table)
            if found != decided:
                problems.append(f"{table} {kind} by {found}, not {decided}")
            out.append(f"| `{table}` | {kind} | "
                       f"{', '.join(f'`{f}`' for f in decided) or 'none'} | "
                       f"{', '.join(f'`{f}`' for f in found) or 'none'} | "
                       f"{'as decided' if found == decided else '**NOT DECIDED**'} |")
    callers = _claim_callers()
    if callers != CLAIM_CALLERS:
        problems.append(f"record_claim is called by {callers}, not {CLAIM_CALLERS}")
    out += ["", "- **`truth.record_claim`,** the one way from a proposal to a claim, is called "
            "by: " + ", ".join(f"`{c}`" for c in callers) + "."]
    connectors = _connectors()
    problems += [f"a way out of the process: {c}" for c in connectors]
    out += ["- **Modules under `src/` that import a network client, an AI provider's library, "
            "or a way to start another program:** " + ("; ".join(connectors) or "none")
            + ". The names searched for are listed in the generator; the database driver is "
            "reached through SQLAlchemy and is not one of them."]

    none = _none_connected()
    if not none:
        problems.append(f"{PROVIDER} does not say that no provider is connected")
    out += [f"- **Connected providers** (`CONNECTED` in `{PROVIDER}`): "
            + ("none." if none else "**NOT NONE**.")]

    out += ["", "## 6. Limits (never PASS)", "", "**Declared, not delivered:**", ""]
    out += [f"- {row}." for row in DEFERRED]
    out += ["", "**Carried:**", ""]
    out += [f"- {row}." for row in CARRIED]
    out += ["- **The results are ours;** no step and no run has been independently reviewed "
            "or re-run.",
            "- **The earlier slices' records stay their trees' records.** This generator reads "
            "none of them."]

    ops = _routed()
    missing = [o for o in OPERATIONS if o not in ops]
    if missing:
        problems.append(f"Slice 9 operations without a route: {missing}")
    out += ["", "## 7. The contract", ""]
    for addendum in ADDENDA:
        bound = yaml.safe_load(addendum.read_text(encoding="utf-8"))["addendum"]
        digest = hashlib.sha256((ROOT / bound["delta_document"]).read_bytes()).hexdigest()
        if digest != bound["delta_sha256"]:
            problems.append(f"{bound['id']} is not bound to its Delta")
        out.append(f"- **{bound['id']}** is "
                   + ("" if digest == bound["delta_sha256"] else "**NOT** ")
                   + f"bound to `{bound['delta_document']}` (sha256 `{digest}`), our text, not "
                   "independently reviewed.")
    out += ["- **CORRECTION-010** changes the default of `algorithm_version` to `rules-0.3.0` "
            "(`docs/contract/CORRECTION-010-identity-default-version.md`).",
            "- **The operations:** " + ", ".join(
                f"`{o}`" + (" routed" if o in ops else " **NOT ROUTED**") for o in OPERATIONS)
            + ".", "", "**This document is not a release authorization.**"]
    return "\n".join(out) + "\n", problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit", type=pathlib.Path, default=DEFAULT_JUNIT)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    junit = args.junit.resolve()
    body, problems = render(parse(junit), junit)
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != body:
            problems.append(f"{OUT.relative_to(ROOT)} is stale; regenerate it")
    else:
        OUT.write_text(body, encoding="utf-8")
        print(f"wrote {OUT}")
    for p in problems:
        print("PROBLEM:", p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
