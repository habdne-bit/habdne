"""Slice 8 step 5, the mandatory tests end to end and the closure evidence:
which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step5.py [W1 E1 ...] > /outside/the/tree.txt

**No before record:** step 5 adds no product code, so there is no "before
the fix" state to measure, as in Slice 6's and Slice 7's step 5.

Two parts, each against its own test file:
1. W1-W12, against `tests/test_slice8_step5.py`: each weakens ONE rule the
   end-to-end tests claim, in the file that carries it:
   - W1-W6: the conversion's order (§5A.6): the PROPERTY target, the PROPERTY
     lead, the terminal lead, the status, the grant re-checked, the
     provenance written;
   - W7: a terminal lead takes no attempt (§5A.1);
   - W8: the status command's CONSENTED guard (§5A.1);
   - W9-W10: publication eligibility (`is_listed`): PUBLIC, and a listable
     offer (§3.4);
   - W11-W12: the claim: in place, and a PROPERTY claim fails closed (§3.3,
     G3-2).
2. E1-E11, against `tests/test_slice8_evidence.py`: each removes one refusal
   of `db/gate/slice8_evidence.py`.

**Not mutated, with the reason:** steps 1 to 4's rules beyond these: their
own mutation records stand (`evidence/SLICE8-STEP{1..4}-MUTATIONS*.txt`), and
nothing under `src/` changed in step 5. The readers `slice8_evidence.py`
imports from `slice7_evidence.py` (`parse`, `_status`, `_writers`,
`_updated_columns`, `_routed`) are Slice 7 step 5's, mutated there
(`evidence/SLICE7-STEP5-MUTATIONS*.txt`).

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

FLOW = "src/turab/services/lead_workflow.py"
REQ = "src/turab/services/requests.py"
LIST = "src/turab/services/public_listing.py"
CLAIMS = "src/turab/services/claims.py"
GEN = "db/gate/slice8_evidence.py"
TESTS = "tests/test_slice8_step5.py"
EVIDENCE_TESTS = "tests/test_slice8_evidence.py"

MUTATIONS = [
 # --- W1-W6: the conversion's order (§5A.6) ---------------------------------------------
 ("W1 a REQUEST lead converted to a PROPERTY", FLOW,
  '    if target != lead["lead_kind"]:\n',
  '    if target == "REQUEST" and lead["lead_kind"] != "REQUEST":\n'),
 ("W2 a PROPERTY lead converted to a REQUEST", FLOW,
  '    if target != lead["lead_kind"]:\n',
  '    if target == "PROPERTY" and lead["lead_kind"] != "PROPERTY":\n'),
 ("W3 a terminal lead not told apart", FLOW,
  "        raise ConversionNotAvailable()\n    if lead[\"status\"] in TERMINAL:\n",
  "        raise ConversionNotAvailable()\n    if False:\n"),
 ("W4 any status converts", FLOW,
  '    if lead["status"] not in CONVERTIBLE:\n', "    if False:\n"),
 ("W5 the conversion's grant not re-checked", FLOW,
  '    require_current_grant(session, consent_id=consent_id, party_id=party_id,\n'
  '                          scope="ASSISTED_ENTRY")\n\n    make = ',
  '    make = '),
 ("W6 no provenance written", REQ,
  "    record_provenance(\n        session, request_id=request_id, party_id=party_id, changes=fields",
  "    (lambda *a, **k: None)(\n        session, request_id=request_id, party_id=party_id, changes=fields"),
 # --- W7-W8: the status machine (§5A.1) -------------------------------------------------
 ("W7 a terminal lead takes an attempt", FLOW,
  "    lead = _locked_lead(session, lead_id)\n    if lead[\"status\"] in TERMINAL:\n",
  "    lead = _locked_lead(session, lead_id)\n    if False:\n"),
 ("W8 CONSENTED without a current grant", FLOW,
  '        require_current_grant(session, consent_id=consent_id, party_id=party_id,\n'
  '                              scope="ASSISTED_ENTRY")\n', "        pass\n"),
 # --- W9-W10: publication eligibility (§3.4) --------------------------------------------
 ("W9 supply_mode = PUBLIC dropped from is_listed", LIST,
  "           AND q.supply_mode = 'PUBLIC'\n", ""),
 ("W10 no listable offer required by is_listed", LIST,
  "           AND EXISTS (SELECT 1 FROM listable l WHERE l.property_id = q.property_id)\n", ""),
 # --- W11-W12: the claim (§3.3, G3-2) ---------------------------------------------------
 ("W11 the claim leaves the record ASSISTED", CLAIMS,
  "               SET management_mode = 'SHARED_MANAGEMENT', claim_status = 'CLAIMED'\n",
  "               SET management_mode = 'ASSISTED', claim_status = 'UNCLAIMED'\n"),
 ("W12 a PROPERTY claim not failed closed", CLAIMS,
  "    if kind is ResourceKind.PROPERTY:\n        # FAIL CLOSED.",
  "    if False:\n        # FAIL CLOSED."),
]

EVIDENCE_MUTATIONS = [
 ("E1 a skipped case accepted", GEN,
  "    if cases.skipped:\n", "    if False:\n"),
 ("E2 the binding's problems ignored", GEN,
  "    problems += binding\n", ""),
 ("E3 an unbound report accepted", GEN,
  '        problems.append("the report is not the committed run; the document is not evidence")\n',
  ""),
 ("E4 a writer not decided accepted", GEN,
  "            if found != sorted(approved):\n                problems.append(f\"{table} {kind}",
  "            if False:\n                problems.append(f\"{table} {kind}"),
 ("E5 a lead UPDATE's other column accepted", GEN,
  "        if found != approved:\n", "        if False:\n"),
 ("E6 a new caller of a record's function accepted", GEN,
  "        if found != sorted(approved):\n            problems.append(f\"{function}",
  "        if False:\n            problems.append(f\"{function}"),
 ("E7 a correction without approval accepted", GEN,
  "        if not approved:\n", "        if False:\n"),
 ("E8 an unrouted operation accepted", GEN,
  "    if missing:\n", "    if False:\n"),
 ("E9 a deferred row left out", GEN,
  '    out += [f"- {row}." for row in DEFERRED]\n',
  '    out += [f"- {row}." for row in DEFERRED[1:]]\n'),
 ("E10 a stated condition shown PASS", GEN,
  'else "stated" if not statuses', 'else "PASS" if not statuses'),
 ("E11 a stale document accepted", GEN,
  "        if current != body:\n", "        if False:\n"),
]


def _check_anchors() -> None:
    """Each anchor must name ONE site in its file: the runner replaces every
    occurrence, and a second site would weaken two rules under one name. Each
    mutation has its own label. Run before a run, never on import."""
    for name, rel, old, new in MUTATIONS + EVIDENCE_MUTATIONS:
        source = (ROOT / rel).read_text()
        assert source.count(old) == 1, (name, source.count(old))
        assert old != new, name
    labels = [m[0].split()[0] for m in MUTATIONS + EVIDENCE_MUTATIONS]
    assert len(set(labels)) == len(labels)


if __name__ == "__main__":
    _check_anchors()
    only = sys.argv[1:]
    survivors = run("TURAB — Slice 8 step 5: the mandatory tests end to end",
                    TESTS, MUTATIONS, only)
    print()
    survivors += run("TURAB — Slice 8 step 5: the closure evidence's refusals",
                     EVIDENCE_TESTS, EVIDENCE_MUTATIONS, only)
    print()
    print("ALL PARTS, SURVIVING MUTATIONS:", ", ".join(survivors) if survivors else "none")
