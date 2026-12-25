"""Slice 8 step 7 (Q-C4), exact parsing on `POST /requests/{id}/criteria`:
which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step7.py [Y1 Y2 ...] > /outside/the/tree.txt

Against `tests/test_slice8_step7.py`. Each mutation weakens ONE rule:
- Y1: the body through floats, as FastAPI parsed it;
- Y2: the body model applied later than FastAPI applied it, after the role;
- Y3: the fingerprint dumped in JSON mode, a number made a string;
- Y4: the answered value read as a double;
- Y5: the value replaced recorded in the provenance as a double;
- Y6: the bound of a double's range, on the routes that parse exactly.

**Not mutated, with the reason:** `parse_exact`, `validated`, the declared
type and the other bounds (P2's and step 6's scripts); the exact jsonb writers
(step 3's).

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTES = "src/turab/api/routes/requests.py"
SERVICE = "src/turab/services/requests.py"
TYPES = "src/turab/api/json_types.py"
TESTS = "tests/test_slice8_step7.py"

FLOATS = '__import__("json").loads(__import__("json").dumps(raw, default=float))'
BODY = "    body = validated(RequestCriterionInput, raw)\n"
ROLE = ('    decision = command.authorize("postRequestsRequestIdCriteria")\n'
        "    if not decision.allowed:\n"
        "        return for_denial(decision.reason, trace_id_of(request),\n"
        "                          customer_scoped=False, detail=decision.detail)\n")
DUMP = ('                f"POST /requests/{request_id}/criteria",\n'
        "                body.model_dump(%s), handler, 201,\n")

MUTATIONS = [
 ("Y1 the body through floats", ROUTES, BODY,
  f"    body = validated(RequestCriterionInput, {FLOATS})\n"),
 ("Y2 the model after the role", ROUTES, BODY + ROLE, ROLE + BODY),
 ("Y3 the fingerprint in JSON mode", ROUTES, DUMP % "", DUMP % 'mode="json"'),
 ("Y4 the answered value read as a double", SERVICE,
  'return {**row, "value": exact_json.loads(row["value"])}',
  'return {**row, "value": __import__("json").loads(row["value"])}'),
 ("Y5 the value replaced recorded as a double", SERVICE,
  '"value": exact_json.loads(previous["value"]),',
  '"value": __import__("json").loads(previous["value"]),'),
 ("Y6 a number beyond a double's range stored", TYPES,
  "if (math.isinf(float(item))\n", "if (False\n"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site in its file; each mutation has its label."""
    for name, rel, old, new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
        assert old != new, name
    labels = [m[0].split()[0] for m in MUTATIONS]
    assert len(set(labels)) == len(labels)


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — Slice 8 step 7 (Q-C4): exact parsing on the criteria route",
                    TESTS, MUTATIONS, tuple(sys.argv[1:]))
    sys.exit(1 if survivors else 0)
