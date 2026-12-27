"""K06's status is computed, and one missing case is enough to lose it (K06
step 3, plan §5: "fails on a report with one K06 test removed").

On a COPY of the tree, as `tests/test_slice10_evidence.py`: the copy first holds
a bound run in which every case passes and `--check` passes, so each refusal
below comes from the experiment.

Ref: `db/gate/k06_evidence.py`; `docs/gate/K06_PLAN.md` §5, §6.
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
import k06_evidence as K06  # noqa: E402
import run_binding  # noqa: E402

from tests.test_slice10_evidence import _bind, _case, _report  # noqa: E402

DOC = "docs/gate/K06_EVIDENCE.md"
PASS = "**K06: PASS in the test environment.**"
UNPROVEN = "**K06: UNPROVEN.**"


def _gen(tree: pathlib.Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(tree / "db/gate/k06_evidence.py"), *extra],
                          cwd=tree, capture_output=True, text=True)


def _names() -> list[str]:
    return sorted(K06.required_cases() | K06.mapped_names())


@pytest.fixture(scope="module")
def proven(tmp_path_factory) -> pathlib.Path:
    """The baseline, built and checked once. No test touches it: see `tree`."""
    copy = tmp_path_factory.mktemp("k06") / "tree"
    ignore = shutil.ignore_patterns("__pycache__", ".pytest_cache")
    for d in ("src", "tests", "db", "docs/gate", "docs/contract"):
        shutil.copytree(ROOT / d, copy / d, ignore=ignore)
    shutil.copy(ROOT / "alembic.ini", copy / "alembic.ini")
    _bind(copy, _report([_case(n) for n in _names()]))
    written = _gen(copy)
    assert written.returncode == 0, written.stderr
    baseline = _gen(copy, "--check")
    assert baseline.returncode == 0, f"the baseline must pass: {baseline.stderr}"
    return copy


@pytest.fixture
def tree(proven, tmp_path) -> pathlib.Path:
    return pathlib.Path(shutil.copytree(proven, tmp_path / "tree"))


def _lost(tree, reason: str) -> None:
    """The status is lost, in the document and in the exit code, for `reason`."""
    written = _gen(tree)
    text = (tree / DOC).read_text()
    assert UNPROVEN in text and PASS not in text
    checked = _gen(tree, "--check")
    assert written.returncode == checked.returncode == 1
    assert reason in checked.stderr, checked.stderr


def test_the_baseline_is_pass_in_the_test_environment_only(tree):
    text = (tree / DOC).read_text()
    assert PASS in text and UNPROVEN not in text
    for said in ("No deployment is covered.", "Not a release authorization.",
                 "R-1 is UNMET", "SALE only", "not a release authorization.**"):
        assert said in text, said
    limits = text.split("## 5. Limits")[1]
    assert "PASS" not in limits.replace("never PASS", "")
    for row in K06.LIMITS:
        assert f"- {row}." in limits
    assert text.count("| refused | refused | refused | refused | refused | yes |") == 6


def test_the_words_and_the_tables_are_k06s():
    frozen = (ROOT / "docs/handoff/07_QA_ACCEPTANCE/RED_TEAM_ACCEPTANCE_TESTS_v0.2.md").read_text()
    assert K06.FROZEN in frozen.split("### K06 ")[1]
    assert "/".join(word for word, _ in K06.TABLES) in K06.FROZEN


def test_every_case_exists():
    """The cases K06 rests on are the tests' own, and all of them."""
    from tests import test_k06_application_role as tests

    assert set(K06.app_role.PROTECTED) == {t for _, t in K06.TABLES}
    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
         str(pathlib.Path(tests.__file__))], cwd=ROOT, capture_output=True, text=True).stdout
    names = {line.split("tests/")[1].replace(".py::", "::")
             for line in collected.splitlines() if "::" in line}
    assert K06.required_cases() == {n for n in names
                                    if n.startswith((K06.K06_TEST + "[", K06.OWNER_TEST + "["))}
    for name in K06.mapped_names():
        module, test = name.split("::")
        body = ast.parse((ROOT / "tests" / f"{module}.py").read_text()).body
        assert test in {n.name for n in body if isinstance(n, ast.FunctionDef)}, name


@pytest.mark.parametrize("victim", sorted(K06.required_cases()))
def test_one_case_removed_loses_the_status(tree, victim):
    _bind(tree, _report([_case(n) for n in _names() if n != victim]))
    _lost(tree, f"K06: {victim} is MISSING")


@pytest.mark.parametrize("victim", [K06.AROUND[0][1][0], K06.GUARD[0][1][0]])
def test_a_mapped_test_removed_loses_the_status(tree, victim):
    _bind(tree, _report([_case(n) for n in _names() if n != victim]))
    _lost(tree, f"{victim} is MISSING")


@pytest.mark.parametrize("status, said", [("fail", "FAIL"), ("skip", "SKIP")])
def test_a_case_that_did_not_pass_loses_the_status(tree, status, said):
    victim = sorted(K06.required_cases())[0]
    _bind(tree, _report([_case(n, status if n == victim else "pass") for n in _names()],
                        failures=int(status == "fail"), skipped=int(status == "skip")))
    _lost(tree, f"K06: {victim} is {said}")


@pytest.mark.parametrize("status", ["fail", "skip"])
def test_any_other_case_that_did_not_pass_loses_the_status(tree, status):
    """The full suite must pass, not K06's tests alone."""
    cases = [_case(n) for n in _names()] + [_case("test_slice1_http::test_other", status)]
    _bind(tree, _report(cases, failures=int(status == "fail"), skipped=int(status == "skip")))
    _lost(tree, "K06's evidence requires none")


def test_a_source_change_after_the_run_loses_the_status(tree):
    path = tree / "src/turab/db/app_role.py"
    path.write_text(path.read_text() + "\n# changed after the run\n")
    _lost(tree, "fingerprint")


def test_another_report_is_not_evidence(tree):
    other = tree / "other.xml"
    shutil.copy(tree / run_binding.REPORT, other)
    r = _gen(tree, "--junit", str(other))
    assert r.returncode == 1 and "not the committed run" in r.stderr
    assert UNPROVEN in (tree / DOC).read_text()


def test_a_document_edited_by_hand_is_a_problem(tree):
    doc = tree / DOC
    doc.write_text(doc.read_text() + "edited by hand\n")
    r = _gen(tree, "--check")
    assert r.returncode == 1 and "is stale" in r.stderr


@pytest.mark.parametrize("table", [t for _, t in K06.TABLES])
def test_a_matrix_that_lets_one_be_deleted_loses_the_status(tree, table):
    path = tree / "src/turab/db/app_role.py"
    source, n = re.subn(r'^DELETE = frozenset\(\{"idempotency_records"\}\)',
                        f'DELETE = frozenset({{"idempotency_records", "{table}"}})',
                        path.read_text(), flags=re.M)
    assert n == 1
    path.write_text(source)
    _bind(tree, (tree / run_binding.REPORT).read_text())
    _lost(tree, f"the matrix gives the application DELETE on {table}")


def test_a_matrix_that_protects_other_tables_loses_the_status(tree):
    path = tree / "src/turab/db/app_role.py"
    source = path.read_text()
    assert source.count('PROTECTED = ("requests", ') == 1
    path.write_text(source.replace('PROTECTED = ("requests", ', "PROTECTED = ("))
    _bind(tree, (tree / run_binding.REPORT).read_text())
    _lost(tree, "protects other tables than K06's six")


def test_a_test_that_runs_the_application_as_the_owner_loses_the_status(tree):
    (tree / "tests/test_probe.py").write_text(
        "def test_probe(engine):\n    create_app(provider=None, {}=engine)\n".format("engine"))
    _bind(tree, (tree / run_binding.REPORT).read_text())
    _lost(tree, "test_probe.py gives the application the engine `engine`")


def test_no_test_under_the_limited_role_loses_the_status(tree):
    for path in (tree / "tests").glob("*.py"):
        path.write_text(path.read_text().replace("engine=app_engine", "app_engine"))
    _bind(tree, (tree / run_binding.REPORT).read_text())
    _lost(tree, "no test runs the application under the limited role")
