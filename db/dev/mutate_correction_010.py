"""Slice 9 step 5: which check of CORRECTION-010's loader refuses which entry.

    .venv/bin/python db/dev/mutate_correction_010.py [D1 D2 ...] > /outside/the/tree.txt

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

AUTH = "src/turab/auth/contract.py"
TESTS = "tests/test_correction_010.py"

MUTATIONS = [
 ("D1 an id of another section", AUTH,
  '            raise ContractError(f"default change {cid!r}: missing or duplicated id")',
  '            pass'),
 ("D2 a stale entry", AUTH,
  'if entry.get("frozen_default") != was:', "if False:"),
 ("D3 a change that changes nothing", AUTH, "        if now == was:", "        if False:"),
 ("D4 another type", AUTH, "if type(now) is not type(was):", "if False:"),
 ("D5 an operation already marked", AUTH, "        if operation_id in marked:", "        if False:"),
 ("D6 not read at startup", AUTH, "    load_request_default_changes(contract=doc)\n", ""),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        assert (ROOT / rel).read_text().count(old) == 1, (name, (ROOT / rel).read_text().count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 5: which check of CORRECTION-010's loader refuses which entry",
        TESTS, MUTATIONS, sys.argv[1:])
