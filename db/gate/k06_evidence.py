"""Generate or check docs/gate/K06_EVIDENCE.md, the one place where K06's status
is written (K06 step 3; plan §5 and §6; Slice 5 plan, G5-13 (b)).

    .venv/bin/python db/gate/k06_evidence.py
    .venv/bin/python db/gate/k06_evidence.py --check

K06, frozen: "Application role cannot hard-delete protected
REQUEST/PROPERTY/OFFER/CLAIM/RESOLUTION/OPPORTUNITY history."

**The status is computed, never typed.** It is PASS, "in the test environment"
only, when nothing below is a problem, and UNPROVEN otherwise. Everything is read
from the JUnit report of the bound clean-tree run and from the tree. A problem is:
- **an absent case.** Each table and each way is a case of its own and is looked
  for by name; elsewhere a parametrised test counts as one;
- a mapped test that is absent, failed or skipped; any skipped or failed case;
- a report that is not the committed run, or is not bound to this tree;
- a matrix that gives the application a DELETE on one of the six;
- a test that gives the application an engine other than the limited role's,
  unless it is named in OTHER_ENGINES with its reason.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "db" / "gate"))
sys.path.insert(0, str(ROOT / "src"))
import run_binding  # noqa: E402
from slice7_evidence import parse  # noqa: E402
from slice9_evidence import _table  # noqa: E402
from turab.db import app_role  # noqa: E402

DEFAULT_JUNIT = (ROOT / run_binding.REPORT).resolve()
OUT = ROOT / "docs/gate/K06_EVIDENCE.md"
GATE_RUN = ROOT / "docs/gate/evidence/gate-run.txt"
FROZEN = ("Application role cannot hard-delete protected "
          "REQUEST/PROPERTY/OFFER/CLAIM/RESOLUTION/OPPORTUNITY history.")
R = "test_k06_application_role"
G = "test_k06_guard"

#: K06's word for each table, in its order.
TABLES = (("REQUEST", "requests"), ("PROPERTY", "properties"), ("OFFER", "property_offers"),
          ("CLAIM", "claims"), ("RESOLUTION", "resolved_values"),
          ("OPPORTUNITY", "opportunities"))
#: The case's name, and what it tries. G5-13 (b) names the first four.
WAYS = (("delete", "`DELETE`"), ("truncate", "`TRUNCATE … CASCADE`"),
        ("disable-trigger", "`DISABLE TRIGGER`, then `DELETE`"),
        ("replica", "`session_replication_role = replica`, then `DELETE`"),
        ("drop", "`DROP TABLE … CASCADE`"))
K06_TEST = f"{R}::test_k06_a_protected_table_cannot_be_emptied"
OWNER_TEST = f"{R}::test_the_owner_still_can"

#: (what it shows, the tests)
AROUND = (
    ("The refusal is the privilege's (42501), not a trigger's: the same with all six delete "
     "triggers disabled", (f"{R}::test_k06_the_refusal_is_the_privilege_not_the_trigger",)),
    ("No guard can be replaced or dropped, and no table, trigger or schema created",
     (f"{R}::test_the_guards_cannot_be_replaced",)),
    ("The role cannot become the owner", (f"{R}::test_the_role_cannot_become_the_owner",)),
    ("No foreign key reaches one of the six from a table where DELETE is granted",
     (f"{R}::test_no_cascade_reaches_a_protected_table",)),
    ("The audit log cannot be deleted, changed or emptied, nor diverted to a temporary table",
     (f"{R}::test_the_audit_log_cannot_be_rewritten",
      f"{R}::test_the_audit_log_cannot_be_diverted")),
    ("The role holds the decided privileges and no other, and every table is decided",
     (f"{R}::test_the_catalog_equals_the_matrix", f"{R}::test_every_table_is_decided")),
    ("A role with a power too many is not provisioned",
     (f"{R}::test_provisioning_refuses_a_powerful_role",
      f"{R}::test_provisioning_refuses_an_owner",
      f"{R}::test_provisioning_refuses_a_member_of_another_role",
      f"{R}::test_provisioning_refuses_what_it_could_not_take_back")),
)
GUARD = (
    ("A stronger role is refused, one case for each power",
     (f"{G}::test_the_application_refuses", f"{G}::test_a_member_of_the_owner_is_refused")),
    ("Every role the connection is or can become is judged",
     (f"{G}::test_a_role_is_judged_by_who_connected",
      f"{G}::test_a_role_is_judged_by_who_it_has_become",
      f"{G}::test_a_role_is_judged_by_what_it_can_become")),
    ("Every new connection is judged, and a refused one is closed",
     (f"{G}::test_every_new_connection_is_judged",
      f"{G}::test_a_refused_connection_is_closed",
      f"{G}::test_an_engine_already_in_use_is_judged_again")),
    ("The application built from its environment is judged, and nothing under `src/` opens "
     "a database outside the guard",
     (f"{G}::test_the_application_built_from_the_environment_is_guarded",
      f"{G}::test_no_engine_is_built_outside_the_guard")),
    ("The operators' commands refuse the owner and work under the limited role",
     (f"{G}::test_an_operator_command_refuses_the_owner",
      f"{G}::test_an_operator_command_works_under_the_limited_role")),
    ("A refusal names no connection detail",
     (f"{G}::test_a_refusal_names_no_connection_detail",)),
    ("A database made by the reset script accepts the application and refuses the owner",
     (f"{G}::test_a_reset_database_accepts_the_application_and_refuses_the_owner",)),
)

#: The tests that build TURAB on another engine than the limited role's, and why.
OTHER_ENGINES = {
    "test_observability.py": "a database that cannot be reached, on purpose",
    "test_k06_guard.py": "the guard's own tests: the owner's engine must be refused",
}
_BUILT = re.compile(r"\bcreate_app\([^)]*?\bengine=(\w+)")

LIMITS = (
    "**The test environment only.** No deployment exists. Running "
    "`db/ops/provision_app_role.py` and K06's test against the deployed server is a "
    "condition of any deployment, beside R-1's (QK-3)",
    "**One of several conditions.** The release gate asks for all A–H scenarios and all "
    "critical K scenarios. **R-1 is UNMET: no real event may be received**",
    "**SALE only** (G4-5R open)",
    "**An UPDATE is not a delete.** The role may overwrite what its commands may change, in "
    "a protected row too. The audit log keeps the values before and after, and the role "
    "cannot change it",
    "**The role can still add a false audit row,** and can name another person as the actor, "
    "because the actor is a setting of the session",
    "**The key of an unreferenced `observations` or `resource_consent_bindings` row can be "
    "changed** through the privilege its row lock needs "
    f"(`{R}::test_what_a_lock_grant_still_allows`). Neither is one of the six",
    "**The owner and a superuser can still delete:** an administrative procedure, outside "
    "the application (Handoff Master §9)",
    "**A test that calls a service without HTTP runs as the owner.** The same services are "
    "called over HTTP under the limited role",
    "**The results are ours;** no step and no run has been independently reviewed or re-run",
)


def required_cases() -> set[str]:
    """Every case K06 rests on, by its full name."""
    return ({f"{K06_TEST}[{t}-{way}]" for _, t in TABLES for way, _ in WAYS}
            | {f"{OWNER_TEST}[{t}]" for _, t in TABLES})


def mapped_names() -> set[str]:
    return {t for _, tests in AROUND + GUARD for t in tests}


def cases(junit: pathlib.Path) -> dict[str, str]:
    """module::name[case] -> PASS / FAIL / ERROR / SKIP."""
    found = {}
    for case in ET.parse(junit).getroot().iter("testcase"):
        name = f"{(case.get('classname') or '').rsplit('.', 1)[-1]}::{case.get('name')}"
        tags = [c.tag for c in case if c.tag in ("failure", "error", "skipped")]
        found[name] = ({"failure": "FAIL", "error": "ERROR", "skipped": "SKIP"}[tags[0]]
                       if tags else "PASS")
    return found


def _case(found, name, problems, shown) -> str:
    status = found.get(name, "MISSING")
    if status != "PASS":
        problems.append(f"K06: {name} is {status}")
        return f"**{status}**"
    return shown


def _binding(junit: pathlib.Path, problems: list[str]) -> list[str]:
    if junit != DEFAULT_JUNIT:
        problems.append("the report is not the committed run; the document is not evidence")
        return ["- **UNBOUND RUN**: this report is not the committed clean-tree run, "
                "and no commit or fingerprint is claimed for it."]
    recorded, binding = run_binding.check(ROOT)
    binding += run_binding.recorded_fingerprint_problems(GATE_RUN, ROOT)
    problems += binding
    counted = run_binding.counted(junit)
    if counted.skipped or counted.failures or counted.errors:
        problems.append(f"the run has {counted.failures} failures, {counted.errors} errors and "
                        f"{counted.skipped} skipped cases; K06's evidence requires none")
    return [
        f"- The JUnit run is recorded at commit `{recorded.get('commit')}`, source fingerprint "
        f"`{recorded.get('fingerprint')}`, report sha256 `{recorded.get('report_sha256')}` "
        "(`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`, which names the server too).",
        f"- Counted in the report: {counted.tests} test cases, {counted.failures} failures, "
        f"{counted.errors} errors, {counted.skipped} skipped.",
        "- Binding (`db/gate/run_binding.py`): "
        + ("the report's digest and counts are the recorded ones, and the current tree's "
           "source fingerprint is the run's and the gate run's." if not binding
           else "**FAILED**: " + "; ".join(binding) + ".")]


def _engines(problems: list[str]) -> tuple[int, int]:
    """(places, files) where a test builds TURAB on the limited role's engine."""
    places, files = 0, set()
    for path in sorted((ROOT / "tests").glob("*.py")):
        for name in _BUILT.findall(path.read_text(encoding="utf-8")):
            if name == "app_engine":
                places += 1
                files.add(path.name)
            elif path.name not in OTHER_ENGINES:
                problems.append(f"{path.name} gives the application the engine `{name}`")
    if not places:
        problems.append("no test runs the application under the limited role")
    return places, len(files)


def render(junit: pathlib.Path) -> tuple[str, list[str]]:
    problems: list[str] = []
    found, results = cases(junit), parse(junit)
    head = _binding(junit, problems)

    refused = ["| K06's word | Table | " + " | ".join(w for _, w in WAYS)
               + " | The owner still can |", "|---" * (len(WAYS) + 3) + "|"]
    for word, table in TABLES:
        cells = [_case(found, f"{K06_TEST}[{table}-{way}]", problems, "refused")
                 for way, _ in WAYS]
        cells.append(_case(found, f"{OWNER_TEST}[{table}]", problems, "yes"))
        refused.append(f"| {word} | `{table}` | " + " | ".join(cells) + " |")

    if tuple(t for _, t in TABLES) != tuple(app_role.PROTECTED):
        problems.append("the matrix protects other tables than K06's six")
    open_ = sorted(set(app_role.PROTECTED) & set(app_role.DELETE))
    problems += [f"the matrix gives the application DELETE on {t}" for t in open_]
    around = _table(results, problems, "Shown", AROUND, "around K06")
    guard = _table(results, problems, "Shown", GUARD, "guard")
    places, files = _engines(problems)

    status = ("**K06: PASS in the test environment.**" if not problems
              else "**K06: UNPROVEN.**")
    out = ["# K06 — hard-delete defense: evidence and status", "",
           f"**Generated** by `db/gate/k06_evidence.py` from "
           f"`{junit.relative_to(ROOT) if junit.is_relative_to(ROOT) else junit}`. "
           "**Do not edit.** K06's status is written here and nowhere by hand.", "",
           f"> K06: \"{FROZEN}\" (`RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`)", "",
           f"> {status} **No deployment is covered. Not a release authorization. R-1 is "
           "UNMET. SALE only.** Its limits are §5.", "", *head,
           "- Tests are named `module::name`.", "",
           "## 1. K06's test (G5-13 (b))", "",
           f"Run as `turab_app`: `{K06_TEST}`. Each table holds a row. *Refused* is SQLSTATE "
           "42501, `insufficient_privilege`, and the row still there. A trigger's refusal is "
           "P0001 and is not counted.", "", *refused, "",
           "## 2. Around it", "", *around, "",
           "## 3. The application runs under no stronger role", "", *guard, "",
           "## 4. The application needs nothing more", "",
           "G5-13 (b) asks that the full suite pass under the role. The suite's counts are "
           "above. Read in the tree:", "",
           f"- **The application is built on the limited role's engine** in {places} places of "
           f"{files} test files. The other places:"]
    out += [f"  - `tests/{name}`: {why}." for name, why in OTHER_ENGINES.items()]
    out += ["- **DELETE is granted on:** "
            + ", ".join(f"`{t}`" for t in sorted(app_role.DELETE)) + ". TRUNCATE, TRIGGER and "
            "REFERENCES: on nothing. The matrix is `src/turab/db/app_role.py`.",
            "- **Each privilege but SELECT and the sequence's USAGE is needed:** "
            "`db/dev/mutate_k06_grants.py` takes them away one by one, and a test fails each "
            "time (`evidence/K06-STEP2-GRANT-REMOVALS.txt`).", "",
            "## 5. Limits (never PASS)", ""]
    out += [f"- {row}." for row in LIMITS]
    out += ["", "**This document is not a release authorization.**"]
    return "\n".join(out) + "\n", problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit", type=pathlib.Path, default=DEFAULT_JUNIT)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    body, problems = render(args.junit.resolve())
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
