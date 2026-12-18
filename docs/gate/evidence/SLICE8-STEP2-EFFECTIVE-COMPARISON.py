"""Slice 8 step 2: the regenerated contract against the expected one.

`docs/gate/drafts/SLICE8_EFFECTIVE_CONTRACT_EXPECTED.txt` §1 and §2 carry the
diff the drafts produce, CORRECTION-009 included, against the tree of
1129990. Step 2 activates the addendum alone; CORRECTION-009 is step 3. This
script puts the diff step 2 produced (base a529611 -> 422035a) beside the
expected one, changed line by changed line, and prints every line found in
one and not the other. It reads git objects only; it writes nothing.

Run from the repository root:
    .venv/bin/python docs/gate/evidence/SLICE8-STEP2-EFFECTIVE-COMPARISON.py
"""
from __future__ import annotations

import collections
import hashlib
import subprocess

EXPECTED = "docs/gate/drafts/SLICE8_EFFECTIVE_CONTRACT_EXPECTED.txt"
BASE, STEP = "a529611", "422035a"
FILES = {
    1: "docs/api/API_INVENTORY_GENERATED.md",
    2: "docs/api/openapi_effective_v0.2.3.yaml",
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def changed(diff: str) -> collections.Counter:
    """The diff's changed lines, as a multiset; headers and hunks left out."""
    out: collections.Counter = collections.Counter()
    for line in diff.splitlines():
        if line.startswith(("+++", "---")):
            continue
        if line.startswith(("+", "-")):
            out[line] += 1
    return out


def expected_sections(text: str) -> dict[int, str]:
    lines = text.splitlines()
    starts = {}
    for i, line in enumerate(lines):
        for n in FILES:
            if line.startswith(f"{n}. git diff "):
                starts[n] = i
    ordered = sorted(starts.items(), key=lambda kv: kv[1])
    out = {}
    for k, (n, start) in enumerate(ordered):
        end = ordered[k + 1][1] if k + 1 < len(ordered) else len(lines)
        out[n] = "\n".join(lines[start + 2 : end])
    return out


def main() -> None:
    text = git("show", f"{STEP}:{EXPECTED}")
    print("TURAB - Slice 8 step 2: the regenerated contract against the expected")
    print("=" * 72)
    print(f"expected file  {EXPECTED}")
    print(f"  sha256 at {STEP}: {hashlib.sha256(text.encode()).hexdigest()}")
    print(f"actual diff    git diff {BASE} {STEP} -- <file>")
    sections = expected_sections(text)
    for n, path in FILES.items():
        exp = changed(sections[n])
        act = changed(git("diff", BASE, STEP, "--", path))
        only_exp = exp - act
        only_act = act - exp
        print()
        print(f"{n}. {path}")
        print("-" * (len(path) + 3))
        print(f"changed lines: expected {sum(exp.values())}, actual {sum(act.values())}, "
              f"common {sum((exp & act).values())}")
        print(f"only in the expected diff: {sum(only_exp.values())}")
        for line in sorted(only_exp.elements()):
            print(f"  E {line[:150]}")
        print(f"only in the actual diff: {sum(only_act.values())}")
        for line in sorted(only_act.elements()):
            print(f"  A {line[:150]}")
        unexplained = [line for line in only_act.elements() if not explained(line)]
        print(f"lines only in the actual diff that are neither the addendum's digest,")
        print(f"a source digest, nor its decision text: {len(unexplained)}")
        for line in unexplained:
            print(f"  ? {line[:150]}")


#: What step 2 is expected to produce differently from the expected file:
#: the digests (its tree is not 1129990's, its addendum not the draft) and
#: the addendum's decision text (written at activation).
DECISION = (
    "+        decision: Slice 8 plan G8-4. The Contract Delta and migration 0009 approved in the review of 5054bd0",
    "+          (identified by sha256); this addendum activated in step 2 under the delegation of 2026-12-18",
    "+          (plan revision 12), accepted under the delegation, not independently reviewed.",
)


def explained(line: str) -> bool:
    if line in DECISION:
        return True
    if line.startswith("+#   addenda/ADD-SLICE8_external_lead_workflow.yaml"):
        return True
    return line.startswith("+- Source SHA-256: `")


if __name__ == "__main__":
    main()
