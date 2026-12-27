"""K06 step 3: which test refuses which weakening of the evidence.

    .venv/bin/python db/dev/mutate_k06_step3.py [E1 E2 ...] > /outside/the/tree.txt

E1-E16, against `tests/test_k06_evidence.py`. Each would let K06 be reported PASS
where it must not be, or hide why it was not.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

GEN = "db/gate/k06_evidence.py"
TESTS = "tests/test_k06_evidence.py"

MUTATIONS = [
 ("E1 the status typed, not computed", GEN, "if not problems\n              else", "if True\n              else"),
 ("E2 an absent case counts as passed", GEN, 'found.get(name, "MISSING")', 'found.get(name, "PASS")'),
 ("E3 a skipped case counts as passed", GEN, '"skipped": "SKIP"', '"skipped": "PASS"'),
 ("E4 a failed case counts as passed", GEN, '{"failure": "FAIL"', '{"failure": "PASS"'),
 ("E5 one way not asked for", GEN, 'way}]" for _, t in TABLES for way, _ in WAYS}',
  'way}]" for _, t in TABLES for way, _ in WAYS[:4]}'),
 ("E6 the owner's power not asked for", GEN,
  'cells.append(_case(found, f"{OWNER_TEST}[{table}]", problems, "yes"))', 'cells.append("yes")'),
 ("E7 another report accepted", GEN,
  'problems.append("the report is not the committed run; the document is not evidence")', "pass"),
 ("E8 an unbound run accepted", GEN, "    problems += binding\n", ""),
 ("E9 a run with a failure accepted", GEN,
  "if counted.skipped or counted.failures or counted.errors:", "if counted.skipped:"),
 ("E10 a run with a skipped case accepted", GEN,
  "if counted.skipped or counted.failures or counted.errors:",
  "if counted.failures or counted.errors:"),
 ("E11 a DELETE granted on one of the six accepted", GEN,
  'problems += [f"the matrix gives the application DELETE on {t}" for t in open_]', "pass"),
 ("E12 a matrix that protects other tables accepted", GEN,
  "if tuple(t for _, t in TABLES) != tuple(app_role.PROTECTED):", "if False:"),
 ("E13 a test that runs the application as the owner accepted", GEN,
  "elif path.name not in OTHER_ENGINES:", "elif False:"),
 ("E14 a suite with no test under the role accepted", GEN, "    if not places:\n",
  "    if False:\n"),
 ("E15 a document edited by hand accepted", GEN, "if current != body:", "if False:"),
 ("E16 a problem does not fail the command", GEN, "return 1 if problems else 0", "return 0"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — K06 step 3: the status is computed, and easily lost",
                    TESTS, MUTATIONS, sys.argv[1:])
    sys.exit(1 if survivors else 0)
