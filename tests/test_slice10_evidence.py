"""The Slice 10 closure-evidence generator refuses what is not proven, and what
is no longer bound to the tree (Slice 10 step 4, plan §7).

Slice 9's experiments (`tests/test_slice9_evidence.py`), on a COPY of the
tree, so the real evidence is never touched. The copy first holds a bound run
in which every mapped test passes, and `--check` must pass on that baseline,
so each refusal below comes from the experiment.

Ref: `db/gate/slice10_evidence.py`; `db/gate/run_binding.py`.
"""
from __future__ import annotations

import ast
import pathlib
import re
import shutil
import subprocess
import sys

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "db" / "gate"))
import run_binding  # noqa: E402
import slice10_evidence  # noqa: E402

REPORT = run_binding.REPORT
DOC = "docs/gate/SLICE_10_EVIDENCE.md"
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
    args = [sys.executable, str(tree / "db/gate/slice10_evidence.py"), *extra]
    return subprocess.run(args + (["--check"] if check else []), cwd=tree,
                          capture_output=True, text=True)


def _all_passing():
    return [_case(n) for n in sorted(slice10_evidence.mapped_names())]


@pytest.fixture(scope="module")
def proven(tmp_path_factory) -> pathlib.Path:
    """The baseline, built and checked once. No test touches it: see `tree`."""
    copy = tmp_path_factory.mktemp("s10") / "tree"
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


E10 = slice10_evidence


def test_s10_every_mapped_test_exists():
    """The full run proves it too; this says it before the run."""
    for name in E10.mapped_names():
        module, test = name.split("::")
        tree_ = ast.parse((ROOT / "tests" / f"{module}.py").read_text(encoding="utf-8"))
        assert test in {n.name for n in tree_.body if isinstance(n, ast.FunctionDef)}, name


def test_s10_the_eleven_metrics_are_the_slices_documents_in_its_words():
    source = (ROOT / "docs/handoff/06_IMPLEMENTATION/IMPLEMENTATION_SLICES_v0.2.md").read_text()
    section = source.split("# Slice 10 ")[1].split("# Cross-slice")[0]
    rows = [re.sub(r"[;.]$", "", line[2:].strip()) for line in section.splitlines()
            if line.startswith("- ")]
    assert rows == [metric for metric, *_ in E10.METRICS] and len(rows) == 11


def test_s10_each_metric_is_where_the_table_says_in_the_contracts_answer():
    schemas = yaml.safe_load(E10.ADDENDUM.read_text())["components"]["schemas"]
    for metric, where, _ in E10.METRICS:
        for path in where.split(", "):
            schema = schemas["PilotReport"]
            for key in path.split("."):
                schema = schema["properties"][key]
                if "$ref" in schema:
                    schema = schemas[schema["$ref"].rsplit("/", 1)[1]]
            assert schema, (metric, path)


def test_s10_the_baseline_states_the_limits_and_never_passes_them(tree):
    text = (tree / DOC).read_text()
    for claim in ("**Not a STOP GATE.**", "not the hypothesis: there are no real data.**",
                  "**R-1 is UNMET", "**K06 UNPROVEN.**", "**SALE only.**",
                  "**Not a release authorization.**",
                  "**This document is not a release authorization.**"):
        assert claim in text, claim
    limits = text.split("## 4. Limits")[1].split("## 5.")[0]
    assert "PASS" not in limits.replace("never PASS", "")
    for row in E10.LIMITS:
        assert f"- {row}." in limits, row
    assert "no step and no run has been independently reviewed" in limits
    assert "NOT DECIDED" not in text and "**NOT**" not in text and "`): none." in text


def test_s10_every_metric_has_a_passing_test(tree):
    section = (tree / DOC).read_text().split("## 1.")[1].split("## 2.")[0]
    for metric, _, tests in E10.METRICS:
        assert tests and all(f"| {metric} | `{n}` | PASS |" in section for n in tests), metric


@pytest.mark.parametrize("victim", [*(tests[0] for *_, tests in E10.METRICS),
                                    E10.RULES[1][1][0], E10.RULES[5][1][3]])
def test_s10_a_mapped_test_that_is_absent_is_a_problem(tree, victim):
    cases = [_case(n) for n in sorted(E10.mapped_names()) if n != victim]
    r = _regenerated_with(tree, cases)
    assert r.returncode == 1 and f"{victim} is MISSING" in r.stderr


def test_s10_a_metric_without_a_test_is_a_problem(tree):
    path = tree / "db/gate/slice10_evidence.py"
    source = path.read_text()
    mapped = '(f"{S3}::test_active_requests_are_qualified_only_while_fresh",)),'
    assert source.count(mapped) == 1
    path.write_text(source.replace(mapped, "()),"))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1
    assert "metric: no test is mapped to: Active Qualified Requests" in r.stderr


def test_s10_a_mapped_test_that_failed_is_a_problem(tree):
    victim = E10.METRICS[8][2][0]
    cases = [_case(n, "fail" if n == victim else "pass") for n in sorted(E10.mapped_names())]
    r = _regenerated_with(tree, cases, failures=1)
    assert r.returncode == 1 and f"{victim} is FAIL" in r.stderr


def test_s10_a_skipped_case_is_refused(tree):
    cases = _all_passing() + [_case("test_slice10_step3::test_extra", "skip")]
    r = _regenerated_with(tree, cases, skipped=1)
    assert r.returncode == 1 and "the run skipped 1 cases" in r.stderr


def test_s10_a_source_change_after_the_run_is_refused(tree):
    path = tree / E10.REPORT[0]
    path.write_text(path.read_text() + "\n# changed after the run\n")
    r = _gen(tree)
    assert r.returncode == 1 and "fingerprint" in r.stderr


def test_s10_a_stale_document_is_a_problem(tree):
    doc = tree / DOC
    doc.write_text(doc.read_text() + "edited by hand\n")
    r = _gen(tree)
    assert r.returncode == 1 and "is stale" in r.stderr


@pytest.mark.parametrize("sql, problem", [
    ("INSERT INTO turab.opportunity_responses (x) VALUES (NULL)", "INSERT by"),
    ("UPDATE turab.opportunity_responses SET comment = NULL WHERE true", "UPDATE by"),
    ("DELETE FROM turab.opportunity_responses WHERE true", "DELETE by"),
])
def test_s10_another_writer_of_the_answers_is_a_problem(tree, sql, problem):
    (tree / "src/turab/services/writer_probe.py").write_text(f'SQL = "{sql}"\n')
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and f"opportunity_responses {problem}" in r.stderr


@pytest.mark.parametrize("rel", E10.REPORT)
@pytest.mark.parametrize("sql", [
    "INSERT INTO turab.x VALUES (1)", "UPDATE turab.x SET y = 1", "DELETE FROM turab.x",
    "TRUNCATE turab.x", "CREATE TEMP TABLE x ()", "SELECT 1 FOR UPDATE", "SELECT nextval('x')"])
def test_s10_a_report_that_writes_is_a_problem(tree, rel, sql):
    path = tree / rel
    path.write_text(path.read_text() + f'\nPROBE = "{sql}"\n')
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "holds a statement that writes or locks" in r.stderr


def test_s10_an_addendum_no_longer_bound_is_a_problem(tree):
    path = tree / "docs/gate/drafts/CONTRACT_DELTA_SLICE10_pilot_report.md"
    path.write_text(path.read_text() + "changed\n")
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "ADD-SLICE10 is not bound to its Delta" in r.stderr


def test_s10_a_version_the_text_does_not_define_is_a_problem(tree):
    path = tree / E10.REPORT[0]
    source = path.read_text()
    assert source.count('"pilot-0.3.0"') == 1
    path.write_text(source.replace('"pilot-0.3.0"', '"pilot-0.4.0"'))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "the definitions' version is ['pilot-0.4.0']" in r.stderr


def test_s10_an_operation_without_a_route_is_a_problem(tree):
    path = tree / E10.REPORT[1]
    source = path.read_text()
    assert source.count("getBackofficePilotReport") == 1
    path.write_text(source.replace("getBackofficePilotReport", "getProbe"))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "without a route: ['getBackofficePilotReport']" in r.stderr


def test_s10_an_unbound_report_is_not_evidence(tree, tmp_path):
    other = tmp_path / "other.xml"
    other.write_text(_report(_all_passing()))
    r = _gen(tree, True, "--junit", str(other))
    assert r.returncode == 1 and "not the committed run" in r.stderr
