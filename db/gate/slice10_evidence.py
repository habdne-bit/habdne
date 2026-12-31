#!/usr/bin/env python3
"""Generate the Slice 10 closure evidence from a real test run.

Plan: `docs/gate/SLICE_10_PLAN.md` §3 (the eleven frozen metrics, row by row),
§7 step 4 ("every frozen metric linked to a passing test; the generator fails
otherwise"). Slice 10 has no STOP GATE; this document is **not** called one.

As Slice 9's generator, it takes every status from a JUnit report: by default
the committed clean-tree run. Before any provenance is claimed,
`run_binding.check` must find the report's digest and counts to be the
recorded ones, no failed case, and the current tree's source fingerprint to be
the run's and the gate run's. **No skipped case is accepted.**

**What it computes from the tree:**
- the writers of the customer's answers;
- that the report's modules hold no statement that writes;
- that the definitions' version in the code is the one the Contract Delta, or
  the last that replaced it (D05's), defines, the addendum's binding, and
  that each operation is routed.

This is an inventory of the statements read here, **not a guarantee against a
superuser's writes** (K06). **It proves the instrument, not the hypothesis:**
no real data exist.

Usage:
  db/gate/slice10_evidence.py [--junit PATH]           # write the document
  db/gate/slice10_evidence.py [--junit PATH] --check   # fail if stale or unproven
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import sys

import run_binding
import yaml
from slice7_evidence import _routed, _writers, parse
from slice9_evidence import _table

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_JUNIT = ROOT / "docs" / "gate" / "evidence" / "junit-run.xml"
GATE_RUN = ROOT / "docs" / "gate" / "evidence" / "gate-run.txt"
ADDENDUM = ROOT / "docs" / "contract" / "addenda" / "ADD-SLICE10_pilot_report.yaml"
OUT = ROOT / "docs" / "gate" / "SLICE_10_EVIDENCE.md"

M12 = "test_migration_0012_opportunity_responses"
S1, S2, S3 = (f"test_slice10_step{n}" for n in (1, 2, 3))

#: The slices document's eleven metrics, in its words and order: (metric,
#: where the answer holds it, tests). A row without a test is a problem.
METRICS = (
    ("Active Qualified Requests", "volume.active_qualified_requests",
     (f"{S3}::test_active_requests_are_qualified_only_while_fresh",)),
    ("Active / Potential Properties", "volume.active_properties, volume.potential_properties",
     (f"{S3}::test_the_properties_are_the_engines_own",)),
    ("Candidate Matches generated", "volume.candidate_matches",
     (f"{S3}::test_one_pair_evaluated_three_times_is_one_pair_by_its_latest",
      f"{S3}::test_a_world_built_by_the_real_commands")),
    ("AI/rule Candidate Approval Rate", "work.candidate_approval",
     (f"{S3}::test_approval_is_over_final_reviews_per_generator",
      f"{S3}::test_a_world_built_by_the_real_commands")),
    ("Opportunities created", "quality.opportunities_created",
     (f"{S3}::test_the_opportunities_created_less_the_duplicates",
      f"{S3}::test_a_world_built_by_the_real_commands")),
    ("Time to First Opportunity", "quality.time_to_first_opportunity",
     (f"{S3}::test_the_time_to_the_first_opportunity",
      f"{S3}::test_a_request_reactivated_in_the_window_did_not_start_in_it",
      f"{S3}::test_a_request_still_waiting_never_moves_the_median",
      f"{S3}::test_the_requests_first_active_is_read_from_the_real_state_command")),
    ("Actionable Unknown resolution time", "work.actionable_unknowns",
     (f"{S3}::test_an_unknown_is_resolved_only_by_information_obtained",)),
    ("Opportunity acceptance / rejection reasons", "quality.responses, quality.closures",
     (f"{S3}::test_the_latest_answer_counts_once_and_no_answer_lowers_acceptance",
      f"{S3}::test_the_opportunities_created_less_the_duplicates",
      f"{S3}::test_a_world_built_by_the_real_commands",
      f"{S1}::test_each_answer_of_each_role_is_recorded",
      f"{S1}::test_each_reason_is_kept_with_any_answer",
      f"{S1}::test_a_refusal_without_a_reason_is_refused")),
    ("Stale Opportunity rate", "quality.stale",
     (f"{S3}::test_an_opportunity_valid_in_its_column_may_be_stale",
      f"{S3}::test_the_stale_count_is_the_engines_rule_at_the_boundary")),
    ("identity-resolution review outcomes", "work.identity_reviews",
     (f"{S3}::test_identity_reviews_per_version_and_the_pending_now",)),
    ("source contribution by Facebook / WhatsApp / broker / self-service / other", "sources",
     (f"{S3}::test_a_property_and_its_alias_count_once_with_both_their_sources",
      f"{S3}::test_a_requests_and_an_opportunitys_origins",
      f"{S3}::test_every_source_kind_has_a_group")),
)
#: The other rules: (rule, tests).
RULES = (
    ("no vanity metric replaces Opportunity quality: quality is first, and no score is given",
     (f"{S3}::test_quality_is_first_and_the_envelope_says_what_was_read",
      f"{S3}::test_the_answer_is_the_contracts_and_names_nobody")),
    ("nothing to count is `null`, never a 0 that reads as a result",
     (f"{S3}::test_an_empty_market_has_no_rate_and_no_median",)),
    ("the window's ends; SALE only; no freshness policy, no report",
     (f"{S3}::test_a_row_at_from_is_in_and_a_row_at_to_is_out",
      f"{S3}::test_a_window_out_of_shape_is_422",
      f"{S3}::test_rent_is_out_of_every_number",
      f"{S3}::test_without_an_active_policy_the_answer_is_typed")),
    ("the report is ADMIN's, names nobody, is recorded once and writes nothing",
     (f"{S3}::test_the_addendum_is_bound_and_the_report_is_for_admin_only",
      f"{S3}::test_nobody_else_reads_it",
      f"{S3}::test_the_answer_is_the_contracts_and_names_nobody",
      f"{S3}::test_it_is_recorded_once_and_writes_nothing")),
    ("the customer's answer: who, on what, and which answers engage (Q10-1)",
     (f"{S1}::test_q10_1_only_interest_and_a_question_engage",
      f"{S1}::test_the_customers_three_refusals_are_one_answer",
      f"{S1}::test_a_reviewer_does_not_record_answers",
      f"{S1}::test_a_closed_opportunity_is_not_answered",
      f"{S1}::test_a_retry_writes_once_and_another_body_conflicts",
      f"{S1}::test_an_answer_that_waited_for_a_close_is_refused")),
    ("an answer rewrites nothing and is never rewritten; its comment is in its own row only",
     (f"{S1}::test_no_answer_rewrites_the_request_or_what_was_matched",
      f"{S1}::test_the_comment_is_kept_in_its_row_and_nowhere_else",
      f"{M12}::test_an_answer_cannot_be_rewritten",
      f"{M12}::test_an_answer_cannot_be_deleted")),
    ("the two answers that were empty (Q10-3): the reason codes, and the requests queue",
     (f"{S2}::test_every_active_code_in_the_contracts_shape",
      f"{S2}::test_each_row_of_the_plans_table",
      f"{S2}::test_both_sides_of_the_threshold_agree_with_the_freshness_rule",
      f"{S2}::test_the_queue_is_recorded_once_with_its_count_and_writes_nothing")),
)

#: Every writer of these tables under `src/`, by kind.
WRITES = {
    "opportunity_responses": {"INSERT": ["src/turab/services/opportunity_responses.py"],
                              "UPDATE": [], "DELETE": []},
}
#: The report's own modules: a statement that writes in one of them is a problem.
REPORT = ("src/turab/services/pilot_report.py", "src/turab/api/routes/pilot.py")
_WRITING = re.compile(r"\b(INSERT\s+INTO|UPDATE\s+turab|DELETE\s+FROM|MERGE\s+INTO|TRUNCATE|"
                      r"CREATE\s+(TEMP\w*\s+)?TABLE|FOR\s+(UPDATE|SHARE)|nextval)\b", re.I)
OPERATIONS = ("postOpportunitiesOpportunityIdResponses", "getReasonCodes",
              "getBackofficeQueuesRequests", "getBackofficePilotReport")

LIMITS = (
    "**the hypothesis is not proven and not refuted:** every row counted here is synthetic "
    "and ours; no figure of this document is a pilot result",
    "**no comparison with the market outside TURAB** (F10-9): no frozen metric measures it; "
    "targets, the pilot's start and the baseline are the user's (Q10-5)",
    "**`NOT_RECORDED` will be large at first** (F10-8): a request typed by staff carries no "
    "source, and the contract has no field for one",
    "**the *state* numbers have no history:** whoever needs a trend keeps the answers",
    "**no dashboard and no export**, and no notice to staff that a customer answered",
    "**R-1 is UNMET** (`R1_CLOSURE_RECORD.md`): no real event may be received",
    "**K06 is UNPROVEN** (EN-02): `0012`'s refusals are a trigger's, never counted as K06",
    "**G4-5R is open:** the scope is SALE only; **OQ8-1:** `raw_text` capture is not widened",
)


def mapped_names() -> set[str]:
    return {t for *_, tests in METRICS + RULES for t in tests}


#: The later Deltas that replaced a definition, in order.
LATER_DEFINITIONS = ("docs/gate/drafts/CONTRACT_DELTA_D05_willingness.md",
                     "docs/gate/drafts/CONTRACT_DELTA_Q10-5_market_statement.md")


def _version_problem() -> str | None:
    """The code's version of the definitions must be the one the Delta defines,
    or the last of the later Deltas that replaced it."""
    code = re.findall(r'^DEFINITIONS_VERSION = "([^"]+)"$',
                      (ROOT / REPORT[0]).read_text(encoding="utf-8"), re.M)
    bound = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["addendum"]
    said = []
    for name in (bound["delta_document"], *LATER_DEFINITIONS):
        said = re.findall(r"`definitions_version`, `([^`]+)`",
                          (ROOT / name).read_text(encoding="utf-8")) or said
    return None if code == said and len(code) == 1 else (
        f"the definitions' version is {code} in the code and {said} in the Delta")


def _header(junit: pathlib.Path, problems: list[str]) -> list[str]:
    shown = junit.relative_to(ROOT) if junit.is_relative_to(ROOT) else junit
    out = ["# Slice 10 — closure evidence", "",
           f"**Generated** by `db/gate/slice10_evidence.py` from `{shown}`. **Do not edit.**", "",
           "> Slice 10, Pilot Instrumentation. **Not a STOP GATE.** **It proves the instrument, "
           "not the hypothesis: there are no real data.** **R-1 is UNMET: no real event may be "
           "received.** **K06 UNPROVEN.** **SALE only.** The limits of §4 are never PASS. "
           "**Not a release authorization.**", ""]
    if junit != DEFAULT_JUNIT.resolve():
        problems.append("the report is not the committed run; the document is not evidence")
        return out + ["- **UNBOUND RUN**: this report is not the committed clean-tree run, "
                      "and no commit or fingerprint is claimed for it."]
    recorded, binding = run_binding.check(ROOT)
    binding += run_binding.recorded_fingerprint_problems(GATE_RUN, ROOT)
    problems += binding
    cases = run_binding.counted(junit)
    if cases.skipped:
        problems.append(f"the run skipped {cases.skipped} cases; Slice 10's evidence requires "
                        "none")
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


def render(results: dict[str, str], junit: pathlib.Path) -> tuple[str, list[str]]:
    problems: list[str] = []
    out = _header(junit, problems)
    out += ["- Tests are named `module::name`.",
            "- These are our runs. Nobody else has re-run them, and no step of Slice 10 has "
            "been independently reviewed.", "",
            "## 1. The eleven frozen metrics (plan §3)", "",
            "In the slices document's words and order. What each one counts is defined in the "
            "Contract Delta (§5).", "", "| Metric | In the answer |", "|---|---|"]
    out += [f"| {metric} | `{where}` |" for metric, where, _ in METRICS]
    out += [""]
    out += _table(results, problems, "Metric", [(m, tests) for m, _, tests in METRICS], "metric")
    out += ["", "## 2. The other rules (plan §5)", ""]
    out += _table(results, problems, "Rule", RULES, "rule")

    out += ["", "## 3. Computed from the tree", "",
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
    writing = [f"{rel}: {m.group(0)}" for rel in REPORT
               for m in _WRITING.finditer((ROOT / rel).read_text(encoding="utf-8"))]
    problems += [f"the report holds a statement that writes or locks: {w}" for w in writing]
    out += ["", "- **Statements that write or lock, in the report's modules** ("
            + ", ".join(f"`{r}`" for r in REPORT) + "): " + ("; ".join(writing) or "none") + "."]

    out += ["", "## 4. Limits (never PASS)", ""]
    out += [f"- {row}." for row in LIMITS]
    out += ["- **The results are ours;** no step and no run has been independently reviewed "
            "or re-run."]

    ops = _routed()
    missing = [o for o in OPERATIONS if o not in ops]
    if missing:
        problems.append(f"Slice 10 operations without a route: {missing}")
    bound = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["addendum"]
    digest = hashlib.sha256((ROOT / bound["delta_document"]).read_bytes()).hexdigest()
    if digest != bound["delta_sha256"]:
        problems.append(f"{bound['id']} is not bound to its Delta")
    version = _version_problem()
    if version:
        problems.append(version)
    out += ["", "## 5. The contract", "",
            f"- **{bound['id']}** is " + ("" if digest == bound["delta_sha256"] else "**NOT** ")
            + f"bound to `{bound['delta_document']}` (sha256 `{digest}`), our text, not "
            "independently reviewed.",
            "- **The definitions' version** in the code is "
            + ("" if not version else "**NOT** ") + "the one the last Delta to state it defines.",
            "- **CORRECTION-011** requires a reason with `NOT_SUITABLE` "
            "(`docs/contract/CORRECTION-011-response-reason.md`).",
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
