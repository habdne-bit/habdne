"""The Slice 8 closure-evidence generator refuses what is not proven, and what
is no longer bound to the tree (Slice 8 step 5, plan §6.4, §7).

Slice 7's experiments (`tests/test_slice7_evidence.py`), on a COPY of the
tree, so the real evidence is never touched. The generator runs as a
subprocess, as a reviewer runs it, with its ROOT in the copy. The copy first
holds a bound run in which every mapped test passes, and `--check` must pass
on that baseline, so each refusal below comes from the experiment.

Ref: `db/gate/slice8_evidence.py`; `db/gate/slice7_evidence.py` (its readers);
`db/gate/run_binding.py`.
"""
from __future__ import annotations

import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "db" / "gate"))
import run_binding  # noqa: E402
import slice8_evidence  # noqa: E402

REPORT = run_binding.REPORT
DOC = "docs/gate/SLICE_8_EVIDENCE.md"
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
    gate.write_text(re.sub(r"(Source fingerprint \(db/dev/source_fingerprint\.py\):\n\s+)[0-9a-f]{64}",
                           lambda m: m.group(1) + source, gate.read_text()))


def _gen(tree: pathlib.Path, check: bool = True, *extra: str) -> subprocess.CompletedProcess:
    args = [sys.executable, str(tree / "db/gate/slice8_evidence.py"), *extra]
    return subprocess.run(args + (["--check"] if check else []), cwd=tree,
                          capture_output=True, text=True)


def _all_passing():
    return [_case(n) for n in sorted(slice8_evidence.mapped_names())]


@pytest.fixture
def tree(tmp_path) -> pathlib.Path:
    copy = tmp_path / "tree"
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


def _regenerated_with(tree, cases, failures=0, skipped=0):
    _bind(tree, _report(cases, failures, skipped))
    _gen(tree, check=False)
    return _gen(tree)


def test_s8_the_baseline_states_the_limits_and_never_passes_them(tree):
    text = (tree / DOC).read_text()
    for claim in ("**Not a STOP GATE.**", "**R-1 is UNMET", "**K06 UNPROVEN.**",
                  "**SALE only.**", "**Not a release authorization.**",
                  "**This document is not a release authorization.**"):
        assert claim in text, claim
    assert "(trigger-level)" in text and "K06 | PASS" not in text
    limits = text.split("## 6. Limits")[1].split("## 7.")[0]
    assert "PASS" not in limits.replace("never PASS", "")
    for row in slice8_evidence.DEFERRED + slice8_evidence.CARRIED:
        assert f"- {row}." in limits, row
    assert "no step and no run has been independently reviewed" in limits
    for num, _, tests in slice8_evidence.MANDATORY:
        assert tests[0].startswith("test_slice8_step5::")
        assert f"| {num} |" in text and f"`{tests[0]}` | PASS |" in text
    assert "**CORRECTION-009:** approved 2026-12-18, under the delegation" in text


def test_s8_the_deferred_and_stated_conditions_are_never_pass(tree):
    """Acceptance 6c, 7 and 8 are held by this document, not by a test: they
    read `stated`, never PASS."""
    text = (tree / DOC).read_text()
    section = text.split("## 4.")[1].split("## 5.")[0]
    for num in ("6c", "7", "8"):
        [row] = [line for line in section.splitlines() if line.startswith(f"| {num} |")]
        assert "| stated |" in row and "PASS" not in row, row


def test_s8_the_writes_section_names_the_decided_writers(tree):
    text = (tree / DOC).read_text()
    section = text.split("## 5.")[1].split("## 6.")[0]
    assert "**It is not a guarantee against a superuser's writes** (K06)" in section
    assert "NOT DECIDED" not in section
    assert ("| `external_leads` | `close_reason_code`, `converted_property_id`, "
            "`converted_request_id`, `last_contact_at`, `party_id`, `status` |") in section
    assert ("- `create_request` (in `src/turab/services/requests.py`) is called by: "
            "`src/turab/api/routes/requests.py`.") in section
    assert ("- `create_by_conversion` (in `src/turab/services/requests.py`) is called by: "
            "`src/turab/services/interests.py`, `src/turab/services/lead_workflow.py`.") in section
    assert ("- `create_property` (in `src/turab/services/properties.py`) is called by: "
            "`src/turab/api/routes/properties.py`, `src/turab/services/lead_workflow.py`.") in section


@pytest.mark.parametrize("victim", [
    slice8_evidence.MANDATORY[0][2][0],
    slice8_evidence.MANDATORY[1][2][1],
    slice8_evidence.MANDATORY[3][2][0],
    slice8_evidence.RED_TEAM[0][2][0],
    slice8_evidence.RACES[1][1][0],
    slice8_evidence.AUTHORIZATION[-1][1][0],
    slice8_evidence.K06_TRIGGER_LEVEL[0],
    slice8_evidence.ACCEPTANCE[5][2][0],
])
def test_s8_a_mapped_test_that_is_absent_is_a_problem(tree, victim):
    cases = [_case(n) for n in sorted(slice8_evidence.mapped_names()) if n != victim]
    r = _regenerated_with(tree, cases)
    assert r.returncode == 1 and f"{victim} is MISSING" in r.stderr


@pytest.mark.parametrize("victim", [
    slice8_evidence.MANDATORY[2][2][0],
    slice8_evidence.RED_TEAM[1][2][1],
])
def test_s8_a_mapped_test_that_failed_is_a_problem(tree, victim):
    cases = [_case(n, "fail" if n == victim else "pass")
             for n in sorted(slice8_evidence.mapped_names())]
    r = _regenerated_with(tree, cases, failures=1)
    assert r.returncode == 1 and f"{victim} is FAIL" in r.stderr


def test_s8_a_skipped_case_is_refused(tree):
    cases = _all_passing() + [_case("test_slice8_step5::test_extra", "skip")]
    r = _regenerated_with(tree, cases, skipped=1)
    assert r.returncode == 1 and "the run skipped 1 cases" in r.stderr


def test_s8_the_same_name_in_another_module_does_not_count(tree):
    victim = slice8_evidence.MANDATORY[0][2][0]
    cases = [_case(n) for n in sorted(slice8_evidence.mapped_names() - {victim})] + [
        _case(victim.replace("test_slice8_step5", "test_slice8_step3"))]
    r = _regenerated_with(tree, cases)
    assert r.returncode == 1 and f"{victim} is MISSING" in r.stderr


def test_s8_a_source_change_after_the_run_is_refused(tree):
    path = tree / "src/turab/services/interests.py"
    path.write_text(path.read_text() + "\n# changed after the run\n")
    r = _gen(tree)
    assert r.returncode == 1 and "fingerprint" in r.stderr


def test_s8_a_stale_document_is_a_problem(tree):
    doc = tree / DOC
    doc.write_text(doc.read_text() + "edited by hand\n")
    r = _gen(tree)
    assert r.returncode == 1 and "is stale" in r.stderr


@pytest.mark.parametrize("sql, problem", [
    ("UPDATE turab.interests SET status = 'CONVERTED' WHERE true", "interests UPDATE by"),
    ("INSERT INTO turab.interests (x) VALUES (NULL)", "interests INSERT by"),
    ("DELETE FROM turab.interests WHERE true", "interests DELETE by"),
    ("INSERT INTO turab.external_lead_contact_attempts (x) VALUES (NULL)",
     "external_lead_contact_attempts INSERT by"),
    ("UPDATE turab.external_leads SET status = 'CONVERTED' WHERE true", "external_leads UPDATE by"),
    ("DELETE FROM turab.external_leads WHERE true", "external_leads DELETE by"),
    ("INSERT INTO turab.requests (x) VALUES (NULL)", "requests INSERT by"),
    ("INSERT INTO turab.properties (x) VALUES (NULL)", "properties INSERT by"),
])
def test_s8_a_write_not_decided_is_a_problem(tree, sql, problem):
    """A file writing one of the tables, other than its decided writer, is a
    problem (the run is re-bound, so the writer is the only change)."""
    (tree / "src/turab/services/writer_probe.py").write_text(f'SQL = "{sql}"\n')
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and problem in r.stderr


def test_s8_a_lead_update_setting_another_column_is_a_problem(tree):
    path = tree / "src/turab/services/lead_workflow.py"
    source = path.read_text()
    old = "SET status = 'CONVERTED', converted_request_id = :request_id"
    assert source.count(old) == 1
    path.write_text(source.replace(old, old + ", discovered_at = now()"))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "external_leads UPDATE sets" in r.stderr


@pytest.mark.parametrize("path, call, problem", [
    ("src/turab/services/interests.py", "request_service.create_request(s)",
     "create_request is called by"),
    ("src/turab/services/external_leads.py", "request_service.create_by_conversion(s)",
     "create_by_conversion is called by"),
    ("src/turab/services/external_leads.py", "property_service.create_property(s)",
     "create_property is called by"),
])
def test_s8_a_new_path_to_a_record_is_a_problem(tree, path, call, problem):
    """§3.1, §3.2: an interest or a capture that called the record's function."""
    target = tree / path
    target.write_text(target.read_text() + f"\n\ndef _probe(s):\n    {call}\n")
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and problem in r.stderr


def test_s8_a_correction_without_its_approval_is_a_problem(tree):
    path = tree / "docs/contract/CONTRACT_CORRECTIONS.yaml"
    source = path.read_text()
    assert source.count('    approved: "2026-12-18"\n') == 1
    path.write_text(source.replace('    approved: "2026-12-18"\n', ""))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "CORRECTION-009 carries no approval date" in r.stderr


def test_s8_an_operation_without_a_route_is_a_problem(tree):
    path = tree / "src/turab/api/routes/interests.py"
    source = path.read_text()
    assert source.count('operation_id="postInterests"') == 1
    path.write_text(source.replace('operation_id="postInterests"', 'operation_id="postProbe"'))
    r = _regenerated_with(tree, _all_passing())
    assert r.returncode == 1 and "Slice 8 operations without a route: ['postInterests']" in r.stderr


def test_s8_an_unbound_report_is_not_evidence(tree, tmp_path):
    other = tmp_path / "other.xml"
    other.write_text(_report(_all_passing()))
    r = _gen(tree, True, "--junit", str(other))
    assert r.returncode == 1 and "not the committed run" in r.stderr
