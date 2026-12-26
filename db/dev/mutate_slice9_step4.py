"""Slice 9 step 4, the closure evidence: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice9_step4.py [E1 E5 ...] > /outside/the/tree.txt

**No before record:** step 4 adds no product code, so there is no "before the
fix" state to measure, as in Slice 8's step 5.

E1-E16, against `tests/test_slice9_evidence.py`: each removes one refusal of
`db/gate/slice9_evidence.py`, or makes its document say more than was proven.

**Not mutated, with the reason:** steps 1 to 3's rules, whose own mutation
records stand (`evidence/SLICE9-STEP{1..3}-MUTATIONS*.txt`): nothing under
`src/` changed in step 4. The readers imported from `slice7_evidence.py`
(`parse`, `_status`, `_writers`, `_routed`) are mutated in Slice 7 step 5.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

GEN = "db/gate/slice9_evidence.py"
TESTS = "tests/test_slice9_evidence.py"

MUTATIONS = [
 ("E1 a skipped case accepted", GEN, "    if cases.skipped:\n", "    if False:\n"),
 ("E2 the binding's problems ignored", GEN, "    problems += binding\n", ""),
 ("E3 an unbound report accepted", GEN,
  '        problems.append("the report is not the committed run; the document is not evidence")\n',
  ""),
 ("E4 a writer not decided accepted", GEN,
  "            if found != decided:\n", "            if False:\n"),
 ("E5 a write kind not looked for", GEN,
  '    "ai_proposals": {"INSERT": [PROPOSALS], "UPDATE": [], "DELETE": []},\n',
  '    "ai_proposals": {"INSERT": [PROPOSALS], "DELETE": []},\n'),
 ("E6 another caller making claims accepted", GEN,
  "    if callers != CLAIM_CALLERS:\n", "    if False:\n"),
 ("E7 a way out of the process accepted", GEN,
  '    problems += [f"a way out of the process: {c}" for c in connectors]\n', ""),
 ("E8 an import inside a function not read", GEN,
  'for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):',
  'for node in ast.parse(path.read_text(encoding="utf-8")).body:'),
 ("E9 a from-import not read", GEN,
  "if isinstance(node, ast.ImportFrom) and not node.level\n",
  "if False\n"),
 ("E10 a submodule not read", GEN,
  'if n.split(".")[0] in CONNECTORS)', "if n in CONNECTORS)"),
 ("E11 an addendum no longer bound accepted", GEN,
  '    if digest != bound["delta_sha256"]:\n', "    if False:\n"),
 ("E12 an unrouted operation accepted", GEN, "    if missing:\n", "    if False:\n"),
 ("E13 a deferred row left out of the limits", GEN,
  '    out += [f"- {row}." for row in DEFERRED]\n',
  '    out += [f"- {row}." for row in DEFERRED[1:]]\n'),
 ("E14 a carried limit left out", GEN,
  '    out += [f"- {row}." for row in CARRIED]\n',
  '    out += [f"- {row}." for row in CARRIED[1:]]\n'),
 ("E15 a row without a test accepted", GEN,
  '            problems.append(f"{where}: no test is mapped to: {what}")\n', "            pass\n"),
 ("E16 a stale document accepted", GEN, "        if current != body:\n", "        if False:\n"),
 ("E17 a connected provider accepted", GEN, "    if not none:\n", "    if False:\n"),
 ("E18 a second list of providers not seen", GEN,
  're.findall(r"^CONNECTED\\b.*$", source, re.M) == [NONE_CONNECTED]',
  "NONE_CONNECTED in source"),
]


def _check_anchors() -> None:
    """Each anchor must name ONE site in its file: the runner replaces every
    occurrence. Run before a run, never on import."""
    for name, rel, old, new in MUTATIONS:
        source = (ROOT / rel).read_text()
        assert source.count(old) == 1, (name, source.count(old))
        assert old != new, name


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — Slice 9 step 4: the closure evidence's refusals",
                    TESTS, MUTATIONS, sys.argv[1:])
    sys.exit(1 if survivors else 0)
