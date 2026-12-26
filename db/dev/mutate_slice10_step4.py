"""Slice 10 step 4, the closure evidence: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice10_step4.py [E1 E5 ...] > /outside/the/tree.txt

**No before record:** step 4 adds no product code, as Slice 9's step 4.

E1-E14, against `tests/test_slice10_evidence.py`: each removes one refusal of
`db/gate/slice10_evidence.py`, or makes its document say more than was proven.

**Not mutated, with the reason:** the readers imported from
`slice7_evidence.py` (Slice 7 step 5) and `_table` of `slice9_evidence.py`
(Slice 9 step 4, E15).

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

GEN = "db/gate/slice10_evidence.py"
TESTS = "tests/test_slice10_evidence.py"

MUTATIONS = [
 ("E1 a skipped case accepted", GEN, "    if cases.skipped:\n", "    if False:\n"),
 ("E2 the binding's problems ignored", GEN, "    problems += binding\n", ""),
 ("E3 an unbound report accepted", GEN,
  '        problems.append("the report is not the committed run; the document is not evidence")\n',
  ""),
 ("E4 a writer not decided accepted", GEN,
  "            if found != decided:\n", "            if False:\n"),
 ("E5 a write kind not looked for", GEN, '"UPDATE": [], "DELETE": []},\n', '"DELETE": []},\n'),
 ("E6 a report that writes accepted", GEN,
  '    problems += [f"the report holds a statement that writes or locks: {w}" for w in writing]\n',
  ""),
 ("E7 the route's own module not read", GEN,
  '"src/turab/api/routes/pilot.py")\n_WRITING', '"src/turab/api/routes/me.py")\n_WRITING'),
 ("E8 a lock is not a write", GEN, "FOR\\s+(UPDATE|SHARE)|", ""),
 ("E9 an addendum no longer bound accepted", GEN,
  '    if digest != bound["delta_sha256"]:\n', "    if False:\n"),
 ("E10 another version of the definitions accepted", GEN, "    if version:\n", "    if False:\n"),
 ("E11 an unrouted operation accepted", GEN, "    if missing:\n", "    if False:\n"),
 ("E12 a limit left out", GEN, '    out += [f"- {row}." for row in LIMITS]\n',
  '    out += [f"- {row}." for row in LIMITS[1:]]\n'),
 ("E13 a metric without its test shown", GEN,
  "[(m, tests) for m, _, tests in METRICS]", "[(m, tests) for m, _, tests in METRICS[1:]]"),
 ("E14 a stale document accepted", GEN, "        if current != body:\n", "        if False:\n"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — Slice 10 step 4: the closure evidence's refusals",
                    TESTS, MUTATIONS, sys.argv[1:])
    sys.exit(1 if survivors else 0)
