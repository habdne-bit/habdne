#!/usr/bin/env python3
"""Generate the Slice 8 closure evidence from a real test run.

Plan: `docs/gate/SLICE_8_PLAN.md` §6.4 ("as Slice 7: a bound suite run, the
matrix, the gate, mutation pairs for each step, a closure record listing the
limits carried (§0.3)"), §6.1 to §6.3, §7 and §0.4. Slice 8 has no STOP GATE;
this document is **not** called one.

As Slice 7's generator (`slice7_evidence.py`), whose readers it imports, it
maps each mandatory test, red-team case, race and authorization rule to its
bound test, and takes every status from a JUnit report: by default the one
committed with the clean-tree run, `docs/gate/evidence/junit-run.xml`.
Before any provenance is claimed, `run_binding.check` must find the
report's digest and counts to be the recorded ones, no failed case, and the
current tree's source fingerprint to be the run's and the gate run's. **No
skipped case is accepted.**

**What it computes from the tree:**
- the writes to the tables Slice 8 adds or moves (`external_lead_contact_attempts`,
  `interests`, `external_leads`), by `INSERT`, `UPDATE` and `DELETE`, and
  the columns each UPDATE of a lead sets; any writer or column not decided
  is a problem;
- who calls the two functions that make a record, `create_request` and
  `create_property`: a new caller is a new path to a record (§3.1, §3.2);
- CORRECTION-009's approval date, and that each Slice 8 operation is routed.

This is an inventory of the statements read here, **not a guarantee against
a superuser's writes** (K06).

**Never PASS here:** R-1; K06; SALE only (G4-5R); every row §0.4 declares
deferred; every limit §0.3 carries. They are listed as limits.

Usage:
  db/gate/slice8_evidence.py [--junit PATH]           # write the document
  db/gate/slice8_evidence.py [--junit PATH] --check   # fail if stale or unproven
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

import run_binding
import yaml
from slice7_evidence import _routed, _status, _updated_columns, _writers, parse

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_JUNIT = ROOT / "docs" / "gate" / "evidence" / "junit-run.xml"
GATE_RUN = ROOT / "docs" / "gate" / "evidence" / "gate-run.txt"
CORRECTIONS = ROOT / "docs" / "contract" / "CONTRACT_CORRECTIONS.yaml"
OUT = ROOT / "docs" / "gate" / "SLICE_8_EVIDENCE.md"

M9 = "test_migration_0009_external_lead_workflow"
S1, S2, S3, S4, S5 = (f"test_slice8_step{n}" for n in (1, 2, 3, 4, 5))
PUB, SRC, ARCH = "test_slice3_public", "test_slice3_sources", "test_architecture"
CLAIM = "test_slice2_http"
A03 = "test_a03_property_conversion"

#: §6.1: (number, the slices document's wording, tests). The end-to-end tests first.
MANDATORY = (
    ("1", "external Facebook/Ouedkniss discovery cannot become active property without "
          "consent/workflow",
     (f"{S5}::test_mandatory_1_a_discovery_walked_short_of_consent_becomes_no_record",
      f"{S5}::test_mandatory_1_consent_is_reached_only_with_a_current_grant_of_the_party",
      f"{S5}::test_mandatory_1_a_property_is_made_only_by_consent_and_the_conversion",
      f"{S5}::test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account",
      f"{S5}::test_mandatory_1_consented_is_history_a_grant_revoked_since_refuses_the_conversion",
      f"{SRC}::test_capture_writes_a_discovery_record_and_nothing_else",
      f"{S3}::test_a_request_lead_is_not_converted_to_a_property",
      f"{S3}::test_a_property_lead_is_not_converted_to_a_request",
      f"{S3}::test_nothing_is_converted_before_consented",
      f"{A03}::test_no_property_before_consent_nor_after_the_end",
      f"{A03}::test_a_converted_property_is_neither_listed_nor_matched",
      f"{S3}::test_a_conversion_activates_nothing_and_matches_nothing")),
    ("2", "Direct Interest remains INTEREST until explicit REQUEST conversion",
     (f"{S5}::test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest",
      f"{S5}::test_mandatory_2_only_the_explicit_operation_converts_an_interest",
      f"{S4}::test_one_interest_row_its_audit_row_and_the_key_nothing_else",
      f"{S4}::test_two_concurrent_inserts_make_one_row_and_one_already_active")),
    ("3", "assisted record claim reuses existing domain id",
     (f"{S5}::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id",
      f"{S5}::test_mandatory_3_a_property_claim_stays_refused_and_writes_nothing",
      f"{S3}::test_a_converted_request_is_claimed_in_place",
      f"{CLAIM}::test_the_rightful_claimant_converts_the_record_in_place",
      f"{CLAIM}::test_two_concurrent_claims_produce_one_claim_and_no_ambiguity",
      f"{CLAIM}::test_property_claiming_fails_closed")),
    ("4", "public browsing requires publication eligibility, not supply_mode=PUBLIC alone",
     (f"{S5}::test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough",
      f"{S4}::test_an_ineligible_property_answers_exactly_as_an_absent_one",
      f"{S4}::test_is_listed_agrees_with_the_public_list",
      f"{PUB}::test_d04_a_public_property_whose_offers_are_all_withdrawn_is_absent",
      f"{PUB}::test_a_public_property_with_an_active_consented_offer_is_listed")),
)

#: §6.2: (case, statement, tests).
RED_TEAM = (
    ("A03", "an assisted party is given no login: the conversion makes no account, role or "
            "contact point",
     (f"{S5}::test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account",)),
    ("C02", "an interest is not a request",
     (f"{S5}::test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest",
      f"{S5}::test_mandatory_2_only_the_explicit_operation_converts_an_interest")),
    ("C05", "an assisted request, converted from a lead, is claimed in place",
     (f"{S5}::test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id",
      f"{S3}::test_a_converted_request_is_claimed_in_place")),
    ("D04", "a PUBLIC property without an ACTIVE public offer is not listed and takes no "
            "interest",
     (f"{PUB}::test_d04_a_public_property_whose_offers_are_all_withdrawn_is_absent",
      f"{S5}::test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough")),
    ("K02", "a customer reaches their own party only; another party's is concealed",
     (f"{S4}::test_a_customer_naming_another_party_is_concealed_as_absent",
      f"{S2}::test_a_customer_is_refused_at_the_role_stage",
      f"{S3}::test_a_customer_or_reviewer_is_refused_before_any_lead_is_read")),
    ("K03", "no new projection carries a floor field",
     (f"{S2}::test_the_brief_never_carries_the_floor",
      f"{S2}::test_the_brief_has_exactly_the_schemas_fields",
      f"{PUB}::test_no_field_below_the_r9_2_floor_is_rendered")),
    ("K04", "every new command's body is closed and typed (Slice 8 adds no PATCH)",
     (f"{S2}::test_the_attempt_body_is_judged_as_the_addendum_judges_it",
      f"{S2}::test_the_status_body_is_judged_as_the_addendum_judges_it",
      f"{S3}::test_a_request_payload_with_a_field_it_does_not_declare_is_422",
      f"{S4}::test_the_body_is_closed_and_both_ids_are_required")),
    ("K05", "each new command replays with its key; another body on the key is 409",
     (f"{S2}::test_an_attempt_replays_with_its_key_and_conflicts_with_another_body",
      f"{S2}::test_a_move_replays_with_its_key",
      f"{S3}::test_a_replay_answers_the_first_conversion_and_writes_nothing_more",
      f"{S3}::test_a_key_reused_with_a_number_and_then_its_string_is_a_conflict",
      f"{S4}::test_the_same_key_replays_the_first_result",
      f"{S4}::test_the_same_key_with_another_body_is_a_conflict")),
)

#: §6.2a and the other races: (race, tests).
RACES = (
    ("a revocation committed while a conversion holds the grant FOR SHARE: the conversion "
     "first, the revocation after",
     (f"{S3}::test_a_revocation_waits_for_the_conversion_that_read_the_grant",)),
    ("a revocation in progress when the conversion starts: it waits, then refuses 409 "
     "CONSENT_NOT_CURRENT, writing nothing",
     (f"{S3}::test_a_conversion_waits_for_a_revocation_in_progress_then_refuses",)),
    ("a lead CONSENTED whose grant is revoked afterwards: the conversion refuses",
     (f"{S5}::test_mandatory_1_consented_is_history_a_grant_revoked_since_refuses_the_conversion",
      f"{S3}::test_without_a_current_grant_of_the_leads_party_nothing_is_converted")),
    ("a revocation and the CONSENTED command that read the grant",
     (f"{S1}::test_a_revocation_waits_for_the_consented_command_that_read_the_grant",)),
    ("two attempts on one lead at once",
     (f"{S1}::test_two_attempts_at_once_derive_from_the_committed_status",)),
    ("two conversions of one lead at once",
     (f"{S3}::test_two_conversions_of_one_lead_at_once_make_one_request",)),
    ("two interests on one pair at once; an HTTP insert racing an uncommitted one",
     (f"{S4}::test_two_concurrent_inserts_make_one_row_and_one_already_active",
      f"{S4}::test_over_http_an_insert_racing_an_uncommitted_one_is_409")),
    ("a lead committed behind the paging cursor (M6)",
     (f"{S2}::test_m6_a_lead_committed_behind_the_cursor_is_not_in_this_walk",)),
)

#: §6.3: (rule, tests).
AUTHORIZATION = (
    ("each new operation's roles, as the addendum and the contract give them",
     (f"{S2}::test_the_policy_table_enforces_the_four_operations_with_their_roles",
      f"{S2}::test_without_a_token_every_operation_is_401",
      f"{S4}::test_without_a_token_it_is_401_and_nothing_is_written",
      f"{S4}::test_a_role_outside_x_roles_is_403_and_nothing_is_written")),
    ("a CUSTOMER refused on every staff operation; a REVIEWER on the commands before any "
     "lead is read",
     (f"{S2}::test_a_customer_is_refused_at_the_role_stage",
      f"{S2}::test_a_reviewer_on_a_command_is_refused_before_any_lead_is_read",
      f"{S3}::test_a_customer_or_reviewer_is_refused_before_any_lead_is_read")),
    ("an unknown lead: 403 OBJECT_NOT_AUTHORIZED, one recorded denial, nothing written, the "
     "key free; no brief",
     (f"{S2}::test_an_unknown_lead_is_403_recorded_and_writes_nothing",
      f"{S2}::test_an_unknown_lead_has_no_brief_and_the_denial_is_recorded",
      f"{S3}::test_an_unknown_lead_is_403_recorded_before_any_write_or_key")),
    ("a CUSTOMER's interest for another party refused without disclosing it",
     (f"{S4}::test_a_customer_naming_another_party_is_concealed_as_absent",)),
    ("the architecture test of DEFECT-001: every command route performs an object check",
     (f"{ARCH}::test_every_command_route_performs_an_object_check",
      f"{ARCH}::test_the_guard_check_is_not_vacuous")),
)

#: K06: listed, never PASS. Trigger- and constraint-level refusals of 0009.
K06_TRIGGER_LEVEL = (
    f"{M9}::test_c_the_trigger_allows_exactly_the_decided_transitions",
    f"{M9}::test_c_the_table_has_twenty_seven_pairs_and_no_way_out_of_a_terminal",
    f"{M9}::test_c_consented_requires_a_party",
    f"{M9}::test_c_a_terminal_leads_workflow_columns_are_frozen",
    f"{M9}::test_c_a_terminal_property_leads_target_cannot_be_set",
    f"{M9}::test_b_an_attempt_cannot_be_changed_or_deleted",
    f"{M9}::test_b_a_future_occurrence_is_refused_whatever_recorded_at_says",
)

#: §7: (number, condition, held by (tests), not claimed).
ACCEPTANCE = (
    ("1", "the four mandatory tests pass, with mutation pairs killing each guard",
     tuple(tests[0] for *_, tests in MANDATORY),
     "the mutation pairs are the steps' records (`evidence/SLICE8-STEP*-MUTATIONS*.txt`), "
     "not this generator's reading"),
    ("2", "no path creates an active PROPERTY or REQUEST from a lead without contact and "
          "consent",
     MANDATORY[0][2][:4],
     "the callers of `create_request` and `create_property` (§5) are read from `src/`, not "
     "a guarantee against a superuser (K06)"),
    ("3", "no path creates a REQUEST from an interest implicitly",
     (MANDATORY[1][2][0], MANDATORY[1][2][1]), "the explicit conversion is red-team C02's "
     "(`tests/test_c02_interest_conversion.py`)"),
    ("4", "no new path creates a duplicate on claim",
     (MANDATORY[2][2][0], MANDATORY[2][2][2]), "PROPERTY claim deferred (G3-2)"),
    ("5", "no new projection exposes a floor field (K03)",
     RED_TEAM[5][2], "—"),
    ("6", "every new operation is in an approved addendum bound by digest",
     (f"{S2}::test_the_delta_is_the_approved_text_and_the_addendum_is_bound_to_it",
      f"{S2}::test_the_addendum_carries_the_drafts_operations_and_components_unchanged",
      f"{S3}::test_correction_009_is_the_drafts_entry_with_its_decision_and_approval_set"),
     "approved under the delegation of 2026-12-18 where the plan says so; not independently "
     "reviewed"),
    ("6a", "every conversion re-checks the grant's current validity under FOR SHARE, in its "
           "transaction; CONSENTED is never evidence",
     tuple(t for _, tests in RACES[:3] for t in tests), "—"),
    ("6b", "an interest's refusal for a property not eligible is indistinguishable from one "
           "for a property that does not exist",
     (MANDATORY[3][2][0], MANDATORY[3][2][1]), "—"),
    ("6c", "the deferred rows of §0.4 are listed as limits; none is reported delivered",
     (), "§6 of this document; the closure record"),
    ("7", "the limits of §0.3 are carried", (), "§6 of this document; the closure record"),
    ("8", "not a release authorization", (), "stated here and in the closure record"),
)

#: The decided writes, by kind, and the columns an UPDATE of a lead sets.
WORKFLOW = "src/turab/services/lead_workflow.py"
WRITES = {
    "external_lead_contact_attempts": {"INSERT": [WORKFLOW], "UPDATE": [], "DELETE": []},
    "interests": {"INSERT": ["src/turab/services/interests.py"],
                  "UPDATE": ["src/turab/services/interests.py"], "DELETE": []},
    "external_leads": {"INSERT": ["src/turab/services/external_leads.py"],
                       "UPDATE": [WORKFLOW], "DELETE": []},
    "requests": {"INSERT": ["src/turab/services/requests.py"]},
    "properties": {"INSERT": ["src/turab/services/properties.py"]},
}
UPDATE_COLUMNS = {
    "external_leads": ["close_reason_code", "converted_property_id", "converted_request_id",
                       "last_contact_at", "party_id", "status"],
}
#: Who calls the function that holds a record's INSERT.
RECORD_CALLERS = {
    "create_request": ("src/turab/services/requests.py",
                       ["src/turab/api/routes/requests.py"]),
    "create_by_conversion": ("src/turab/services/requests.py",
                             ["src/turab/services/interests.py", WORKFLOW]),
    "create_property": ("src/turab/services/properties.py",
                        ["src/turab/api/routes/properties.py", WORKFLOW]),
}
OPERATIONS = ("postExternalLeadsLeadIdContactAttempts", "postExternalLeadsLeadIdStatus",
              "getExternalLeadsLeadIdCallBrief", "getBackofficeQueuesExternalLeadsPage",
              "postExternalLeadsLeadIdConvert", "postInterests")
APPROVED = ("CORRECTION-009",)

#: §0.4: the rows declared deferred, never delivered.
DEFERRED = (
    "**self-service create:** works only for accounts nothing in TURAB can create (DL-07); "
    "fixture accounts prove nothing about it",
    "**self-service PROPERTY claim** (G3-2); the REQUEST claim is CORRECTION-003's, as it "
    "existed",
    "**mandatory test 3 for a PROPERTY** (G3-2)",
)
#: §0.3: carried, unchanged.
CARRIED = (
    "**R-1 is UNMET** (`R1_CLOSURE_RECORD.md`): no real WhatsApp event may be received; a "
    "contact attempt by WhatsApp is recorded by staff, never received",
    "**K06 is UNPROVEN** (EN-02): `0009`'s refusals are trigger- and constraint-level, never "
    "counted as K06",
    "**G4-5R is open:** the scope is SALE only (a RENT request may be recorded; its matching "
    "run stays refused)",
    "**G3-10's decisions:** Q-1 (b), Q-2 (b), Q-3 (b) (CORRECTION-009), Q-4 (c), and Q-5 to "
    "Q-8 for Slice 3 only, with Q-8's condition",
    "**G3-2 is open:** PROPERTY claim eligibility; `POST /records/claim` with a PROPERTY "
    "fails closed",
    "**D7 / CORRECTION-001:** `POST /parties` is ADMIN and OPERATOR only",
    "**DL-07:** nothing in TURAB creates a `user_accounts` row, binds an account to a party, "
    "or sets its login contact point",
    "**Slice 3's publication rule** and the precautionary R6-P1, accepted \"for now\"",
    "**the frozen unpaged queue is not for operational volume** (G3-10 Q-8; Q-B2 (b)): the "
    "paged operation is the operating path",
    "**OQ8-1:** `raw_text` capture is not widened",
)


def mapped_names() -> set[str]:
    names = set(K06_TRIGGER_LEVEL)
    for group in (MANDATORY, RED_TEAM):
        for *_, tests in group:
            names.update(tests)
    for group in (RACES, AUTHORIZATION):
        for _, tests in group:
            names.update(tests)
    for _, _, tests, _ in ACCEPTANCE:
        names.update(tests)
    return names


def _sources(*dirs: str):
    for d in dirs:
        yield from sorted((ROOT / d).rglob("*.py"))


def _record_callers(function: str, holder: str) -> list[str]:
    pattern = re.compile(rf"\b{function}\(")
    return sorted(str(p.relative_to(ROOT)) for p in _sources("src", "db/ops")
                  if str(p.relative_to(ROOT)) != holder
                  and pattern.search(p.read_text(encoding="utf-8")))


def _header(junit: pathlib.Path, problems: list[str]) -> list[str]:
    bound = junit == DEFAULT_JUNIT.resolve()
    shown = junit.relative_to(ROOT) if junit.is_relative_to(ROOT) else junit
    out = ["# Slice 8 — closure evidence", "",
           "**Generated** by `db/gate/slice8_evidence.py` from "
           f"`{shown}`. **Do not edit.**", "",
           "> Slice 8, External Acquisition / Assisted Operations / Self-service (plan §6.4). "
           "**Not a STOP GATE.** **R-1 is UNMET: no real event may be received.** **K06 "
           "UNPROVEN.** **SALE only.** The deferred rows and the carried limits of §6 are "
           "never PASS. **Not a release authorization.**", ""]
    if not bound:
        problems.append("the report is not the committed run; the document is not evidence")
        return out + ["- **UNBOUND RUN**: this report is not the committed clean-tree run, "
                      "and no commit or fingerprint is claimed for it."]
    recorded, binding = run_binding.check(ROOT)
    binding += run_binding.recorded_fingerprint_problems(GATE_RUN, ROOT)
    problems += binding
    cases = run_binding.counted(junit)
    if cases.skipped:
        problems.append(f"the run skipped {cases.skipped} cases; Slice 8's evidence requires none")
    return out + [
        f"- The JUnit run is recorded at commit `{recorded.get('commit')}`, source fingerprint "
        f"`{recorded.get('fingerprint')}`, report sha256 `{recorded.get('report_sha256')}`, "
        "test database "
        + ("`{}` on host `{}`".format(*recorded["database"]) if "database" in recorded
           else "**NOT RECORDED**")
        + (f", destination `{run_binding.destination_line(recorded['destination'])}`"
           if "destination" in recorded else ", destination **NOT RECORDED**")
        + (f", server reached `{run_binding.server_line(recorded['server'])}`"
           if "server" in recorded else ", server **NOT RECORDED**")
        + " (`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`).",
        f"- Counted in the report: {cases.tests} test cases, {cases.failures} failures, "
        f"{cases.errors} errors, {cases.skipped} skipped (none is accepted).",
        "- Binding (`db/gate/run_binding.py`): "
        + ("the report's digest and counts are the recorded ones, and the current tree's "
           "source fingerprint is the run's and the gate run's." if not binding
           else "**FAILED**: " + "; ".join(binding) + ".")]


def render(results: dict[str, str], junit: pathlib.Path) -> tuple[str, list[str]]:
    problems: list[str] = []
    out = _header(junit, problems)
    out += ["- Tests are named `module::name`.",
            "- These are our runs, accepted under the delegation of 2026-12-18; nobody else "
            "has re-run them, and no step of Slice 8 has been independently reviewed.", "",
            "## 1. The four mandatory tests (plan §6.1)", "",
            "The end-to-end tests (`test_slice8_step5`) are listed first; the earlier "
            "steps' tests follow. **What goes over HTTP:** the operations each test proves: "
            "the capture, the contact attempts, the status changes, the conversion, the "
            "claim, the interest and the public list. **What does not:** the rows they start "
            "from are set up directly in SQL: the fixture accounts and parties "
            "`tests/conftest.py` loads; `_party` (a party) and `_grant` (a consent grant, "
            "which no TURAB operation records), from `tests/test_slice8_step2.py`; "
            "`_listed_world` (a PUBLIC property, its ACTIVE offer and its listing binding), "
            "from `tests/test_slice3_public.py`; and step 4's ineligibility cases, each one "
            "UPDATE of one fact. SQL also reads the results, comparing every table of the "
            "schema before and after.", "",
            "| # | Slices document's wording | Test | Status |", "|---|---|---|---|"]
    for num, wording, tests in MANDATORY:
        for name in tests:
            out.append(f"| {num} | {wording} | `{name}` | "
                       f"{_status(results, name, problems, 'mandatory ' + num)} |")
    out += ["", "## 2. Red-team cases (plan §6.2)", "",
            "| Case | Statement | Test | Status |", "|---|---|---|---|"]
    for case, what, tests in RED_TEAM:
        for name in tests:
            out.append(f"| {case} | {what} | `{name}` | {_status(results, name, problems, case)} |")
    out += ["", "**K06 — UNPROVEN.** The application role is a superuser and owns every table "
            "(EN-02). The refusals below are trigger- and constraint-level (`0009`), and are "
            "never counted as K06:", ""]
    out += [f"- `{n}` {_status(results, n, problems, 'trigger-level', 'passes')} "
            "(trigger-level)" for n in K06_TRIGGER_LEVEL]
    out += ["", "**The races** (plan §6.2a, and those the steps added):", "",
            "| Race | Test | Status |", "|---|---|---|"]
    for race, tests in RACES:
        for name in tests:
            out.append(f"| {race} | `{name}` | {_status(results, name, problems, 'race')} |")
    out += ["", "The fourth item of §6.2a, a mutation removing the `FOR SHARE` lock killed, "
            "is a mutation record, not a test: step 3's (`evidence/SLICE8-STEP3-MUTATIONS.txt` "
            "and `-REPEAT.txt`).", "",
            "## 3. Authorization (plan §6.3)", "",
            "| Rule | Test | Status |", "|---|---|---|"]
    for rule, tests in AUTHORIZATION:
        for name in tests:
            out.append(f"| {rule} | `{name}` | {_status(results, name, problems, rule)} |")

    out += ["", "## 4. The acceptance conditions (plan §7), and where each is held", "",
            "| # | Condition | Held by | Status | Not claimed |", "|---|---|---|---|---|"]
    for num, condition, tests, not_claimed in ACCEPTANCE:
        held = "<br>".join(f"`{n}`" for n in tests) or "this document"
        statuses = [_status(results, n, problems, "acceptance " + num) for n in tests]
        verdict = ("PASS" if statuses and all(s == "PASS" for s in statuses)
                   else "stated" if not statuses else "**NOT HELD**")
        out.append(f"| {num} | {condition} | {held} | {verdict} | {not_claimed} |")

    out += ["", "## 5. The writes, computed from the tree", "",
            "An inventory of the application's statements under `src/`, read by this "
            "generator. **It is not a guarantee against a superuser's writes** (K06).", "",
            "| Table | Kind | Decided | Found | |", "|---|---|---|---|---|"]
    for table, kinds in WRITES.items():
        for kind, approved in kinds.items():
            found = _writers(kind, table)
            if found != sorted(approved):
                problems.append(f"{table} {kind} by {found}, not {sorted(approved)}")
            out.append(f"| `{table}` | {kind} | "
                       f"{', '.join(f'`{f}`' for f in sorted(approved)) or 'none'} | "
                       f"{', '.join(f'`{f}`' for f in found) or 'none'} | "
                       f"{'as decided' if found == sorted(approved) else '**NOT DECIDED**'} |")
    out += ["", "**The columns each UPDATE of a lead sets** (a PROPERTY "
            "lead's conversion is red-team A03's, `tests/test_a03_property_conversion.py`):", "", "| Table | Decided | Found |", "|---|---|---|"]
    for table, approved in UPDATE_COLUMNS.items():
        found = _updated_columns(table)
        if found != approved:
            problems.append(f"{table} UPDATE sets {found}, not {approved}")
        out.append(f"| `{table}` | {', '.join(f'`{c}`' for c in approved)} | "
                   f"{', '.join(f'`{c}`' for c in found) or 'none'} |")
    out += ["", "**Who calls the function that holds a record's INSERT** (a new caller is a "
            "new path to a record, §3.1 and §3.2):", ""]
    for function, (holder, approved) in RECORD_CALLERS.items():
        found = _record_callers(function, holder)
        if found != sorted(approved):
            problems.append(f"{function} is called by {found}, not {sorted(approved)}")
        out.append(f"- `{function}` (in `{holder}`) is called by: "
                   + (", ".join(f"`{f}`" for f in found) or "nobody") + ".")

    out += ["", "## 6. Limits (never PASS)", "",
            "**The rows §0.4 declares deferred: declared not delivered, never reported "
            "complete** (acceptance 6c):", ""]
    out += [f"- {row}." for row in DEFERRED]
    out += ["", "**Carried unchanged from §0.3, and the plan's own** (acceptance 7):", ""]
    out += [f"- {row}." for row in CARRIED]
    out += ["- **The results are ours,** accepted under the delegation; no step and no run "
            "has been independently reviewed or re-run.",
            "- **The earlier slices' records stay their trees' records:** "
            "`SLICE_3_STOP_GATE_C.md`, `SLICE_5_STOP_GATE_E.md`, `SLICE_6_EVIDENCE.md` and "
            "`SLICE_7_EVIDENCE.md` are not regenerated; this generator reads none of them."]

    corrections = yaml.safe_load(CORRECTIONS.read_text(encoding="utf-8"))
    entries = {e["id"]: e for section in corrections.values() if isinstance(section, list)
               for e in section if isinstance(e, dict) and "id" in e}
    out += ["", "## 7. The contract's correction and the operations", ""]
    for cid in APPROVED:
        approved = (entries.get(cid) or {}).get("approved")
        if not approved:
            problems.append(f"{cid} carries no approval date")
        out.append(f"- **{cid}:** " + (f"approved {approved}, under the delegation of "
                                       "2026-12-18; not independently reviewed."
                                       if approved else "**NOT APPROVED**."))
    ops = _routed()
    missing = [o for o in OPERATIONS if o not in ops]
    if missing:
        problems.append(f"Slice 8 operations without a route: {missing}")
    out += ["- **The operations:** " + ", ".join(
        f"`{o}`" + (" routed" if o in ops else " **NOT ROUTED**") for o in OPERATIONS) + ".",
            "- The remaining conditions are argued in the steps' delivery notes, which this "
            "document does not replace.", "",
            "**This document is not a release authorization.**"]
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
