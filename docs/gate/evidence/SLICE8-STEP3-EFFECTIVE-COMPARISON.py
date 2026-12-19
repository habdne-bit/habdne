"""Slice 8 step 3: the regenerated contract against the expected one.

`docs/gate/drafts/SLICE8_EFFECTIVE_CONTRACT_EXPECTED.txt` §1 and §2 carry the
diff the drafts produce, CORRECTION-009 included, against the tree of
1129990. Step 2 activated the addendum; step 3 applies CORRECTION-009. With
both in force, the cumulative diff (base a529611, before step 2 -> the step-3
code commit) is the one the expected file describes. This script puts the two
side by side, changed line by changed line, and prints every line found in one
and not the other, then every line only in the actual diff that is not a
digest or a decision/approval text written at activation. It reads git
objects only; it writes nothing.

Run from the repository root:
    .venv/bin/python docs/gate/evidence/SLICE8-STEP3-EFFECTIVE-COMPARISON.py
"""
from __future__ import annotations

import collections
import hashlib
import subprocess

EXPECTED = "docs/gate/drafts/SLICE8_EFFECTIVE_CONTRACT_EXPECTED.txt"
BASE, STEP = "a529611", "db300ae"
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
    print("TURAB - Slice 8 step 3: the regenerated contract against the expected")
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
        print("lines only in the actual diff that are neither a digest (source,")
        print("CONTRACT_CORRECTIONS, addendum) nor a decision/approval text written")
        print(f"at activation (the addendum's, CORRECTION-009's): {len(unexplained)}")
        for line in unexplained:
            print(f"  ? {line[:150]}")


#: What step 3 is expected to produce differently from the expected file:
#: the digests (its tree is not 1129990's; its addendum and its
#: CONTRACT_CORRECTIONS are not the drafts) and the decision/approval texts
#: written at activation: the addendum's (step 2, carried by its four
#: operations) and CORRECTION-009's (step 3). The draft texts they replace
#: ("DRAFT ...", "approved: None", "... not approved.") are the lines only in
#: the expected diff.
DECISION = (
    # the addendum's, step 2
    "+        decision: Slice 8 plan G8-4. The Contract Delta and migration 0009 approved in the review of 5054bd0",
    "+          (identified by sha256); this addendum activated in step 2 under the delegation of 2026-12-18",
    "+          (plan revision 12), accepted under the delegation, not independently reviewed.",
    # CORRECTION-009's, step 3
    "+        decision: G3-10 Q-3 (b); Slice 8 plan G8-5 (REQUEST conversion only), Q-A5 and Q-B3 (a). Approved",
    "+          as in the row 0b package under the delegation of 2026-12-18 (Slice 8 plan revision 12), applied",
    "+          in step 3; not independently reviewed.",
    "+        approved: '2026-12-18'",
)


def explained(line: str) -> bool:
    if line in DECISION:
        return True
    if line.startswith(("+#   addenda/ADD-SLICE8_external_lead_workflow.yaml",
                        "+#   CONTRACT_CORRECTIONS.yaml")):
        return True
    return line.startswith("+- Source SHA-256: `")


if __name__ == "__main__":
    main()
