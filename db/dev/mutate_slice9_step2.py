"""Slice 9 step 2: which test refuses which weakening of the six operations.

    .venv/bin/python db/dev/mutate_slice9_step2.py [R1 F5 ...] > /outside/the/tree.txt

- R*: the route module and the checks it calls (Delta §1 to §4);
- N*: `assistance/narrative.py` and what reads it (Delta §5);
- F*: the switch and the flags of `services/assistance.py` (Delta §1.3, §6, §7).

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTE = "src/turab/api/routes/ai_assistance.py"
ACCESS = "src/turab/services/access.py"
COMMAND = "src/turab/services/command.py"
SVC = "src/turab/services/ai_proposals.py"
HELP = "src/turab/services/assistance.py"
SAY = "src/turab/assistance/narrative.py"
ROLES = "src/turab/auth/roles.py"
CODES = "src/turab/api/problems.py"
TESTS = "tests/test_slice9_step2.py"

MUTATIONS = [
 # --- R: the routes ------------------------------------------------------------------
 ("R1 proposing without the role check", ROUTE,
  "    refused = (_refused(request, command.authorize(PROPOSE))\n               or _refused(",
  "    refused = (_refused("),
 ("R2 deciding without the role check", ROUTE,
  "    refused = (_refused(request, command.authorize(DECIDE))\n               or _refused(",
  "    refused = (_refused("),
 ("R3 the list without the role check", ROUTE,
  "    refused = _refused(request, access.authorize_operation(LIST))\n", "    refused = None\n"),
 ("R4 the narrative without the role check", ROUTE,
  "    refused = (_refused(request, access.authorize_operation(NARRATIVE))\n               or ",
  "    refused = ("),
 ("R5 a property's flags without the role check", ROUTE,
  "    refused = (_refused(request, access.authorize_operation(PROPERTY_FLAGS))\n               or ",
  "    refused = ("),
 ("R6 a request's flags without the role check", ROUTE,
  "    refused = (_refused(request, access.authorize_operation(REQUEST_FLAGS))\n               or ",
  "    refused = ("),
 ("R7 proposing while switched off", ROUTE,
  "               or _switched_off(request)\n               or _refused(", "               or _refused("),
 ("R8 the narrative while switched off", ROUTE,
  "access.authorize_operation(NARRATIVE))\n               or _switched_off(request))",
  "access.authorize_operation(NARRATIVE)))"),
 ("R9 a property's flags while switched off", ROUTE,
  "access.authorize_operation(PROPERTY_FLAGS))\n               or _switched_off(request))",
  "access.authorize_operation(PROPERTY_FLAGS)))"),
 ("R10 a request's flags while switched off", ROUTE,
  "access.authorize_operation(REQUEST_FLAGS))\n               or _switched_off(request))",
  "access.authorize_operation(REQUEST_FLAGS)))"),
 ("R11 an unknown observation not checked before the command", ROUTE,
  "               or _refused(request, command.authorize_observation_exists(\n"
  "                   observation_id, PROPOSE))\n", ""),
 ("R12 an unknown property not checked before the command", ROUTE,
  "\n               or _refused(request, command.authorize_property_exists(\n"
  "                   body.property_id, PROPOSE)))", ")"),
 ("R13 an unknown proposal not checked before the command", ROUTE,
  "\n               or _refused(request, command.authorize_proposal_exists(proposal_id, DECIDE)))",
  ")"),
 ("R14 the denial of an unknown object not recorded", COMMAND,
  "        if self._read_session.execute(text(sql), {\"id\": resource_id}).first() is None:\n"
  "            self._auditor.denied(\n"
  "                subject=self._subject, operation_id=operation_id, trace_id=self._trace_id,\n"
  "                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,\n"
  "                resource_kind=kind, resource_id=resource_id)\n",
  "        if self._read_session.execute(text(sql), {\"id\": resource_id}).first() is None:\n"),
 ("R15 a read not recorded", ACCESS,
  "            return AccessDenied(DenyReason.OBJECT_NOT_AUTHORIZED, detail)\n"
  "        self._auditor.read(subject=self._subject, operation_id=operation_id,\n"
  "                           trace_id=self._trace_id, resource_kind=kind, resource_id=resource_id)\n",
  "            return AccessDenied(DenyReason.OBJECT_NOT_AUTHORIZED, detail)\n"),
 ("R16 an unknown object of a read not recorded", ACCESS,
  "        if not found:\n            self._auditor.denied(\n"
  "                subject=self._subject, operation_id=operation_id, trace_id=self._trace_id,\n"
  "                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,\n"
  "                resource_kind=kind, resource_id=resource_id)\n", "        if not found:\n"),
 ("R17 a vanished row answered 404", SVC,
  '("OBJECT_NOT_AUTHORIZED", f"not an available {what}")', '("NOT_FOUND", f"not an available {what}")'),
 ("R18 proposing not separation-sensitive", ROLES,
  '        "postObservationsObservationIdAiProposals",\n', ""),
 ("R19 deciding not separation-sensitive", ROLES,
  '        "postAiProposalsProposalIdDecision",\n', ""),
 ("R20 an unknown field ignored", ROUTE, 'ConfigDict(extra="forbid")', 'ConfigDict(extra="ignore")'),
 ("R21 a corrected value with any decision", ROUTE,
  '        if ("corrected_value" in carried) != (self.decision == "CORRECTED"):\n',
  '        if self.decision == "CORRECTED" and "corrected_value" not in carried:\n'),
 ("R22 a corrected value of null", ROUTE,
  '        if self.decision == "CORRECTED" and self.corrected_value is None:\n', "        if False:\n"),
 ("R23 a reason with an approval", ROUTE,
  '        if ("reason_code" in carried) != (self.decision != "APPROVED"):\n',
  '        if self.decision != "APPROVED" and "reason_code" not in carried:\n'),
 ("R24 a decision without its reason", ROUTE,
  '        if ("reason_code" in carried) != (self.decision != "APPROVED"):\n',
  '        if self.decision == "APPROVED" and "reason_code" in carried:\n'),
 ("R25 a number JSON does not have", ROUTE, "    corrected_value: FiniteJson = None\n",
  "    corrected_value: object = None\n"),
 ("R26 the words in the command's answer", ROUTE,
  "[ai_proposals.view(r) for r in rows]}",
  "[{**ai_proposals.view(r), 'matched_text': 'x'} for r in rows]}"),
 ("R27 off answers 409", CODES, "ProblemCode.AI_ASSISTANCE_DISABLED: (503,",
  "ProblemCode.AI_ASSISTANCE_DISABLED: (409,"),
 ("R28 the proposer not named", ROUTE, "            created_by_account_id=command.subject.account_id)",
  "            created_by_account_id=None)"),
 # --- N: the narrative ---------------------------------------------------------------
 ("N1 a permission worded from its label", SAY,
  '    if reason["gate"] == "PERMISSION":\n        return PERMISSION[reason["basis"]]\n', ""),
 ("N2 a criterion's importance left out", SAY, " ({IMPORTANCE[result['importance']]})", ""),
 ("N3 a criterion's reason left out", SAY,
  '        if result["reason_code"] is not None:\n', "        if False:\n"),
 ("N4 a criterion left to a person not said", SAY, 'explanation.get("deferred", [])', "[]"),
 ("N5 a criterion's reason said twice", SAY,
  '\n            if r["gate"] in ("FRESHNESS", "PERMISSION")]', "]"),
 ("N6 a freshness reason not said", SAY, 'in ("FRESHNESS", "PERMISSION")', 'in ("PERMISSION",)'),
 ("N7 the criteria in the stored order", SAY, "sorted(held, key=_order)", "held"),
 ("N8 an unknown said as unmet", SAY, '"UNKNOWN": "غير معلوم"', '"UNKNOWN": "غير متحقق"'),
 ("N9 an eligible match without the person", SAY, "، وتلزمها مراجعة بشرية", ""),
 ("N10 the rule's explanation in a line", SAY,
  "f\"{OUTCOME[result['compatibility']]}\")",
  "f\"{OUTCOME[result['compatibility']]} {result.get('rule_explanation')}\")"),
 # --- F: the switch and the flags ----------------------------------------------------
 ("F1 on unless switched off", HELP, 'os.environ.get(SWITCH_VARIABLE) == "on"',
  'os.environ.get(SWITCH_VARIABLE) != "off"'),
 ("F2 the switch read loosely", HELP, 'os.environ.get(SWITCH_VARIABLE) == "on"',
  'os.environ.get(SWITCH_VARIABLE, "").strip().lower() == "on"'),
 ("F3 an area missing when either is", HELP, "land is None and built is None", "land is None or built is None"),
 ("F4 a missing location not said", HELP, "    if location is None:\n", "    if False:\n"),
 ("F5 not known read as known", HELP,
  "\n                   AND resolved_value #>> '{}' <> ALL(:unknown)", ""),
 ("F6 a claim not active contradicts", HELP, " AND c.status = 'ACTIVE'", ""),
 ("F7 a claim no longer valid contradicts", HELP,
  "                     AND (c.valid_to IS NULL OR c.valid_to > now())\n", ""),
 ("F8 a claim not yet valid contradicts", HELP,
  "                     AND (c.valid_from IS NULL OR c.valid_from <= now())\n", ""),
 ("F9 a resolution settles nothing", HELP,
  "\n                     AND (r.created_at IS NULL OR c.recorded_at > r.created_at)", ""),
 ("F10 a claim against the resolved value unseen", HELP,
  "SELECT attribute_code, resolved_value AS value FROM current\n                   UNION\n                  ", ""),
 ("F11 a claim of not known contradicts", HELP, " WHERE value #>> '{}' <> ALL(:unknown)", ""),
 ("F12 two rejections are enough", HELP, "REJECTIONS = 3", "REJECTIONS = 2"),
 ("F13 any closing reason", HELP, " AND o.close_reason_code = 'BUYER_REJECTED'", ""),
 ("F14 one property counted at each rejection", HELP,
  "HAVING count(DISTINCT p.property_id) >= :n", "HAVING count(*) >= :n"),
 ("F15 an alias counted apart", HELP, "coalesce(a.canonical_property_id, o.property_id)", "o.property_id"),
 ("F16 properties without a place grouped as one", HELP,
  "\n                   AND p.canonical_location_id IS NOT NULL", ""),
 ("F17 every request's opportunities", HELP, "o.request_id = :r AND ", ""),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        assert (ROOT / rel).read_text().count(old) == 1, (name, (ROOT / rel).read_text().count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 2: which test refuses which weakening of the six operations",
        TESTS, MUTATIONS, sys.argv[1:])
