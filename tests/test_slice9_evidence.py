"""The Slice 9 closure-evidence generator refuses what is not proven, and what
is no longer bound to the tree (Slice 9 step 4, plan §7).

Slice 8's experiments (`tests/test_slice8_evidence.py`), on a COPY of the
tree, so the real evidence is never touched. The copy first holds a bound run
in which every mapped test passes, and `--check` must pass on that baseline,
so each refusal below comes from the experiment.

Ref: `db/gate/slice9_evidence.py`; `db/gate/run_binding.py`.
"""
from __future__ import annotations

import ast
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "db" / "gate"))
import run_binding  # noqa: E402
import slice9_evidence  # noqa: E402

REPORT = run_binding.REPORT
DOC = "docs/gate/SLICE_9_EVIDENCE.md"
RECORDED = "2026-01-01 00:00:00 UTC"
DEST = {"dbname": "turab_authz_test", "host": "127.0.0.1", "hostaddr": "", "port": "5432"}
SERVER = {"system_identifier": "7000000000000000001", "address": "127.0.0.1", "port": "5432",
          "database": "turab_authz_test"}


def _case(qualified: str, status: str = "pass") -> str:
    module, name = qualified.split("::")
    body = {"fail": '<failure message="boom">boom</failure>',
            "skip": '<skipped message="skip">skip</skipped>'}.get(status, "")
    return f'<testcase classname="tests.{module}" name="{name}" time="0.01">{body}</testcase>'


def _report(cases: list[str], failures: int = 0, skipped: int = 0) -> str:
    return ('<?xml version="1.0" encoding="utf-8"?><testsuites>'
            f'<testsuite name="pytest" errors="0" failures="{failures}" skipped="{skipped}" '
            f'tests="{len(cases)}" time="1.000" timestamp="2026-01-01T00:00:00+00:00" '
            f'hostname="test">{"".join(cases)}</testsuite></testsuites>')


def _bind(copy: pathlib.Path, report: str) -> None:
    """Record `report` as the run of the copy's CURRENT tree, and the gate run on it."""
    (copy / REPORT).write_text(report)
    source = run_binding.fingerprint(copy)
    (copy / run_binding.PROVENANCE).write_text(run_binding.provenance_text(
        recorded=RECORDED, commit="0" * 40, source_fingerprint=source,
        report=copy / REPORT, report_name=REPORT.as_posix(), destination=DEST, server=SERVER))
    gate = copy / "docs/gate/evidence/gate-run.txt"
    gate.write_text(re.sub(
        r"(Source fingerprint \(db/dev/source_fingerprint\.py\):\n\s+)[0-9a-f]{64}",
        lambda m: m.group(1) + source, gate.read_text()))


def _gen(tree: pathlib.Path, check: bool = True, *extra: str) -> subprocess.CompletedProcess:
    args = [sys.executable, str(tree / "db/gate/slice9_evidence.py"), *extra]
    return subprocess.run(args + (["--check"] if check else []), cwd=tree,
                          capture_output=True, text=True)


def _all_passing():
    return [_case(n) for n in sorted(slice9_evidence.mapped_names())]


@pytest.fixture(scope="module")
def proven(tmp_path_factory) -> pathlib.Path:
    """The baseline, built and checked once. No test touches it: see `tree`."""
    copy = tmp_path_factory.mktemp("s9") / "tree"
    ignore = shutil.ignore_patterns("__pycache__", ".pytest_cache")
    for d in ("src", "tests", "db", "docs/gate", "docs/contract"):
        shutil.copytree(ROOT / d, copy / d, ignore=ignore)
    shutil.copy(ROOT / "alembic.ini", copy / "alembic.ini")
    _bind(copy, _report(_all_passing()))
    written = _gen(copy, check=False)
    assert written.returncode == 0, written.stderr
    baseline = _gen(copy)
    assert baseline.returncode == 0, f"the baseline must pass: {baseline.stderr}"
    return copy


@pytest.fixture
def tree(proven, tmp_path) -> pathlib.Path:
    """Each test's own copy of the proven baseline."""
    return pathlib.Path(shutil.copytree(proven, tmp_path / "tree"))


def _regenerated_with(tree, cases, failures=0, skipped=0):
    _bind(tree, _report(cases, failures, skipped))
    _gen(tree, check=False)
    return _gen(tree)


E9 = slice9_evidence


def test_s9_every_mapped_test_exists():
    """The full run proves it too; this says it before the run."""
    for name in E9.mapped_names():
        module, test = name.split("::")
        tree_ = ast.parse((ROOT / "tests" / f"{module}.py").read_text(encoding="utf-8"))
        assert test in {n.name for n in tree_.body if isinstance(n, ast.FunctionDef)}, name


def test_s9_every_row_of_the_slices_document_is_there_in_its_words():
    source = (ROOT / "docs/handoff/06_IMPLEMENTATION/IMPLEMENTATION_SLICES_v0.2.md").read_text()
    section = source.split("# Slice 9 ")[1].split("# Slice 10 ")[0]
    rows = [re.sub(r"[;.]$", "", line[2:].strip()) for line in section.splitlines()
            if line.startswith("- ")]
    assert rows == [what for group in (E9.SCOPE, E9.PROHIBITED, E9.RETAINED)
                    for what, _ in group]


def test_s9_the_baseline_states_the_limits_and_never_passes_them(tree):
    text = (tree / DOC).read_text()
    for claim in ("**Not a STOP GATE.**", "**No language model is connected.**",
                  "**R-1 is UNMET", "**K06 UNPROVEN.**", "**SALE only.**",
                  "**Not a release authorization.**",
                  "**This document is not a release authorization.**"):
        assert claim in text, claim
    limits = text.split("## 6. Limits")[1].split("## 7.")[0]
    assert "PASS" not in limits.replace("never PASS", "")
    for row in E9.DEFERRED + E9.CARRIED:
        assert f"- {row}." in limits, row
    assert "no step and no run has been independently reviewed" in limits
    assert "NOT DECIDED" not in text and "another program:** none." in text


def test_s9_every_row_of_the_scope_has_a_test_and_none_is_deferred(tree):
    section = (tree / DOC).read_text().split("## 1.")[1].split("## 2.")[0]
    assert "deferred" not in section and len(E9.SCOPE) == 8
    for what, tests in E9.SCOPE:
        assert tests and all(f"| {what} | `{n}` | PASS |" in section for n in tests), what


def test_s9_a_row_without_a_test_is_a_problem():
    problems = []
    E9._table({}, problems, "x", (("summarize calls/messages", ()),), "scope")
    assert problems == ["scope: no test is mapped to: summarize calls/messages"]


@pytest.mark.parametrize("now", ['CONNECTED: Mapping[str, Model] = {"x": None}',
                                 E9.NONE_CONNECTED + '\nCONNECTED = {"x": None}'])
def test_s9_a_connected_provider_is_a_problem(tree, now):
    path = tree / E9.PROVIDER
    source = path.read_text()
    assert source.count(E9.NONE_CONNECTED) == 1
    path.write_text(source.replace(E9.NONE_CONNECTED, now))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "does not say that no provider is connected" in r.stderr


@pytest.mark.parametrize("victim", [E9.SCOPE[4][1][0], E9.PROHIBITED[3][1][1],
                                    E9.RETAINED_TESTS[2], E9.RULES[0][1][3]])
def test_s9_a_mapped_test_that_is_absent_is_a_problem(tree, victim):
    cases = [_case(n) for n in sorted(E9.mapped_names()) if n != victim]
    r = _regenerated_with(tree, cases)
    assert r.returncode == 1 and f"{victim} is MISSING" in r.stderr


def test_s9_a_mapped_test_that_failed_is_a_problem(tree):
    victim = E9.PROHIBITED[0][1][0]
    cases = [_case(n, "fail" if n == victim else "pass") for n in sorted(E9.mapped_names())]
    r = _regenerated_with(tree, cases, failures=1)
    assert r.returncode == 1 and f"{victim} is FAIL" in r.stderr


def test_s9_a_skipped_case_is_refused(tree):
    cases = _all_passing() + [_case("test_slice9_step2::test_extra", "skip")]
    r = _regenerated_with(tree, cases, skipped=1)
    assert r.returncode == 1 and "the run skipped 1 cases" in r.stderr


def test_s9_a_source_change_after_the_run_is_refused(tree):
    path = tree / "src/turab/services/assistance.py"
    path.write_text(path.read_text() + "\n# changed after the run\n")
    r = _gen(tree)
    assert r.returncode == 1 and "fingerprint" in r.stderr


def test_s9_a_stale_document_is_a_problem(tree):
    doc = tree / DOC
    doc.write_text(doc.read_text() + "edited by hand\n")
    r = _gen(tree)
    assert r.returncode == 1 and "is stale" in r.stderr


@pytest.mark.parametrize("sql, problem", [
    ("UPDATE turab.ai_proposals SET value = NULL WHERE true", "ai_proposals UPDATE by"),
    ("DELETE FROM turab.ai_proposal_decisions WHERE true", "ai_proposal_decisions DELETE by"),
    ("INSERT INTO turab.opportunities (x) VALUES (NULL)", "opportunities INSERT by"),
    ("UPDATE turab.request_criteria SET value = NULL WHERE true", "request_criteria UPDATE by"),
    ("INSERT INTO turab.verification_events (x) VALUES (NULL)", "verification_events INSERT by"),
    ("INSERT INTO turab.property_identity_aliases (x) VALUES (NULL)",
     "property_identity_aliases INSERT by"),
    ("DELETE FROM turab.property_images WHERE true", "property_images DELETE by"),
])
def test_s9_a_write_not_decided_is_a_problem(tree, sql, problem):
    (tree / "src/turab/services/writer_probe.py").write_text(f'SQL = "{sql}"\n')
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and problem in r.stderr


@pytest.mark.parametrize("line", ["import anthropic", "from openai import OpenAI",
                                  "import urllib.request", "    import socket",
                                  "from http.client import HTTPSConnection"])
def test_s9_a_way_out_of_the_process_is_a_problem(tree, line):
    probe = f"def probe():\n{line}\n" if line.startswith(" ") else f"{line}\n"
    (tree / "src/turab/assistance/probe.py").write_text(probe)
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "a way out of the process" in r.stderr


def test_s9_another_caller_making_claims_is_a_problem(tree):
    (tree / "src/turab/services/probe.py").write_text(
        "from . import truth\n\n\ndef probe(s):\n    truth.record_claim(s)\n")
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "record_claim is called by" in r.stderr


@pytest.mark.parametrize("delta, addendum", [("ai_assistance", "ADD-SLICE9"),
                                            ("deferred_rows", "ADD-SLICE9-B")])
def test_s9_an_addendum_no_longer_bound_is_a_problem(tree, delta, addendum):
    path = tree / f"docs/gate/drafts/CONTRACT_DELTA_SLICE9_{delta}.md"
    path.write_text(path.read_text() + "changed\n")
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and f"{addendum} is not bound to its Delta" in r.stderr


def test_s9_an_operation_without_a_route_is_a_problem(tree):
    path = tree / "src/turab/api/routes/ai_assistance.py"
    source = path.read_text()
    assert source.count('NARRATIVE = "getMatchesMatchIdNarrative"') == 1
    path.write_text(source.replace("getMatchesMatchIdNarrative", "getProbe"))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "without a route: ['getMatchesMatchIdNarrative']" in r.stderr


def test_s9_an_unbound_report_is_not_evidence(tree, tmp_path):
    other = tmp_path / "other.xml"
    other.write_text(_report(_all_passing()))
    r = _gen(tree, True, "--junit", str(other))
    assert r.returncode == 1 and "not the committed run" in r.stderr
