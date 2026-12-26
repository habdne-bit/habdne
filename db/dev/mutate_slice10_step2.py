"""Slice 10 step 2, the two answers corrected: which test refuses which weakened rule.

    .venv/bin/python db/dev/mutate_slice10_step2.py [K1 Q3 ...] > /outside/the/tree.txt

- K*: the reason codes; Q*: the queue of requests; A*: its access record.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

REQ = "src/turab/services/requests.py"
ACC = "src/turab/services/access.py"
API = "src/turab/api/routes/internal.py"
TESTS = "tests/test_slice10_step2.py"

MUTATIONS = [
 ("K1 the inactive codes too", ACC, "'WHERE active ORDER BY category", "'ORDER BY category"),
 ("K2 by code alone", ACC, "ORDER BY category COLLATE \"C\", code", "ORDER BY code"),
 ("K3 a missing label sent as null", ACC,
  "return [{k: v for k, v in row.items() if v is not None} for row in rows]",
  "return [dict(row) for row in rows]"),
 ("K4 the empty object back", API, "return access.reason_codes()", "return {\"items\": []}"),
 ("Q1 a request to reconfirm is not listed", REQ,
  "CASE WHEN status = 'NEEDS_CONFIRMATION' THEN 'NEEDS_CONFIRMATION'\n",
  "CASE WHEN status = 'NEEDS_CONFIRMATION' THEN NULL\n"),
 ("Q2 one never confirmed is not listed", REQ,
  "                             THEN 'NEVER_CONFIRMED'\n", "                             THEN NULL\n"),
 ("Q3 a stale one is not listed", REQ,
  "                             THEN 'REQUEST_STALE'\n", "                             THEN NULL\n"),
 ("Q4 stale at the threshold itself", REQ,
  "                             < COALESCE(:now, statement_timestamp())",
  "                             <= COALESCE(:now, statement_timestamp())"),
 ("Q5 a paused request is stale too", REQ,
  "                        WHEN status = 'ACTIVE' AND last_confirmed_at\n",
  "                        WHEN status IN ('ACTIVE', 'PAUSED') AND last_confirmed_at\n"),
 ("Q6 a qualified one is not listed", REQ, "('RAW', 'CONTACTED', 'QUALIFIED')",
  "('RAW', 'CONTACTED')"),
 ("Q7 every row", REQ, "         WHERE reason IS NOT NULL\n", ""),
 ("Q8 by age alone", REQ, "ORDER BY (reason = 'QUALIFICATION'), created_at",
  "ORDER BY created_at"),
 ("Q9 no tie-break", REQ, "created_at, request_id\"\"\"),", "created_at, md5(request_id::text)\"\"\"),"),
 ("Q10 one priority", REQ, '_PRIORITIES[row["reason"] == "QUALIFICATION"]', '"HIGH"'),
 ("Q11 the newest first", REQ, "(reason = 'QUALIFICATION'), created_at,",
  "(reason = 'QUALIFICATION'), created_at DESC,"),
 ("A1 the read is not recorded", ACC,
  "            query_shape={\"needs\": [\"QUALIFICATION\", \"RECONFIRMATION\"]},\n        )\n",
  "            query_shape={\"needs\": [\"QUALIFICATION\", \"RECONFIRMATION\"]},\n        ) if False else None\n"),
 ("A2 the count is not the answer's", ACC,
  "            operation_id=operation_id, resource_kind=ResourceKind.REQUEST.value,\n"
  "            result_count=len(items),",
  "            operation_id=operation_id, resource_kind=ResourceKind.REQUEST.value,\n"
  "            result_count=0,"),
 ("A3 a customer reads the queue", API,
  "decision = access.authorize_operation(\"getBackofficeQueuesRequests\")\n"
  "    if not decision.allowed:",
  "decision = access.authorize_operation(\"getBackofficeQueuesRequests\")\n    if False:"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 10 step 2: which test refuses which weakened rule of the two answers",
        TESTS, MUTATIONS, sys.argv[1:])
