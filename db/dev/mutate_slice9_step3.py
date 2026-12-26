"""Slice 9 step 3: which test refuses which weakening of rules-0.3.0.

    .venv/bin/python db/dev/mutate_slice9_step3.py [V1 V9 ...] > /outside/the/tree.txt

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

SVC = "src/turab/services/identity.py"
TESTS = "tests/test_slice9_step3.py"

MUTATIONS = [
 ("V1 the version asked for by name is not the one run", SVC,
  "    version = DEFAULT_VERSION if algorithm_version is None",
  "    version = DEFAULT_VERSION if algorithm_version != 'x'"),
 ("V2 the new signals under the old name", SVC,
  "            if version == ADVANCED_VERSION:\n",
  "            advanced = advanced or {r['property_id']: r for r in session.execute(\n"
  "                text(_ADVANCED_FACTS), {'ids': list(facts)}).mappings()}\n"
  "            if True:\n"),
 ("V3 the old signals under the new name", SVC,
  "            if version == ADVANCED_VERSION:\n", "            if False:\n"),
 ("V4 the column's default version accepted", SVC,
  "frozenset({CONTRACT_DEFAULT_VERSION, ADVANCED_VERSION})",
  "frozenset({CONTRACT_DEFAULT_VERSION, ADVANCED_VERSION, 'rules-0.2.0'})"),
 ("V5 an unverified phone", SVC, " AND cp.control_status = 'VERIFIED_CONTROL'", ""),
 ("V6 an e-mail address", SVC, "cp.kind = 'PHONE' AND ", ""),
 ("V7 one party counted as two", SVC,
  "\n                      AND pb.party_id <> pa.party_id", ""),
 ("V8 a phone of a party that offers nothing", SVC,
  "                     JOIN turab.property_offers ob ON ob.party_id = pb.party_id\n"
  "                    WHERE oa.property_id = :a AND ob.property_id = :b)",
  "                    WHERE oa.property_id = :a AND CAST(:b AS uuid) IS NOT NULL)"),
 ("V9 a floor of any level", SVC,
  "\n               AND c.effective_verification_level\n"
  "                   IN ('DETAILS_MATCHED', 'PROFESSIONAL_CHECK')", ""),
 ("V10 a document seen confirms a floor", SVC,
  "IN ('DETAILS_MATCHED', 'PROFESSIONAL_CHECK')", "<> 'DECLARED'"),
 ("V11 a professional's check does not confirm", SVC,
  "IN ('DETAILS_MATCHED', 'PROFESSIONAL_CHECK')", "= 'DETAILS_MATCHED'"),
 ("V12 a floor in conflict is confirmed", SVC, "c.status = 'ACTIVE' AND ", ""),
 ("V13 a floor other than the confirmed one", SVC,
  " AND c.claimed_value = r.resolved_value", ""),
 ("V14 a number of floors since replaced", SVC,
  "r.attribute_code = 'FLOORS'\n"
  "               AND r.valid_to IS NULL AND r.resolution_status = 'CURRENT') AS floors",
  "r.attribute_code = 'FLOORS'\n"
  "             ORDER BY r.valid_from LIMIT 1) AS floors"),
 ("V15 another number of floors contradicts", SVC,
  'if floor == "DIFFERENT" else []', 'if "DIFFERENT" in (floor, floors) else []'),
 ("V16 the same floor is evidence", SVC,
  'if floors == "EQUAL" else []', 'if "EQUAL" in (floors, floor) else []'),
 ("V17 a contradiction not said", SVC,
  '["floor_number_contradiction"] if floor == "DIFFERENT" else []', "[]"),
 ("V18 a shared phone not said", SVC,
  '(["shared_verified_phone"] if shared_phone else [])', "[]"),
 ("V19 one unknown read as different", SVC,
  "    if a is None or b is None:\n        return \"ONE_UNKNOWN\"\n    return \"EQUAL\"",
  "    return \"EQUAL\""),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        assert (ROOT / rel).read_text().count(old) == 1, (name, (ROOT / rel).read_text().count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 3: which test refuses which weakening of rules-0.3.0",
        TESTS, MUTATIONS, sys.argv[1:])
