"""Slice 8 step 8, `GET /requests/{id}` showing its numbers as stored: which
test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step8.py [Z1 Z2 ...] > /outside/the/tree.txt

Against `tests/test_slice8_step8.py`. Each mutation weakens ONE rule:
- Z1: a criterion's value read as a double;
- Z2: the recorded value in the provenance read as a double;
- Z3: the observation's payload, which holds the value replaced, read as a
  double;
- Z4: the answer written by FastAPI, which makes a `Decimal` a double;
- Z5: a claim without an observation parsed as if it had one.

**Not mutated, with the reason:** `exact_json` and `ExactJSONResponse` (P2's
script and Slice 4 step 7's); the queries' ORDER BY and WHERE, unchanged.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTES = "src/turab/api/routes/requests.py"
SERVICE = "src/turab/services/requests.py"
PROVENANCE = "src/turab/services/provenance.py"
TESTS = "tests/test_slice8_step8.py"

DOUBLES = '__import__("json").loads'

MUTATIONS = [
 ("Z1 a criterion's value as a double", SERVICE,
  'return [{**row, "value": exact_json.loads(row["value"])} for row in rows]',
  f'return [{{**row, "value": {DOUBLES}(row["value"])}} for row in rows]'),
 ("Z2 the recorded value as a double", PROVENANCE,
  'exact_json.loads(row["claimed_value"])', f'{DOUBLES}(row["claimed_value"])'),
 ("Z3 the value replaced as a double", PROVENANCE,
  'exact_json.loads(row["observation_payload"])', f'{DOUBLES}(row["observation_payload"])'),
 ("Z4 the answer written by FastAPI", ROUTES,
  "    return ExactJSONResponse(content=body)\n", "    return body\n"),
 ("Z5 a claim without an observation parsed", PROVENANCE,
  'if row["observation_payload"] is not None else None)', "if True else None)"),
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
    survivors = run("TURAB — Slice 8 step 8: GET /requests/{id} showing its numbers as stored",
                    TESTS, MUTATIONS, tuple(sys.argv[1:]))
    sys.exit(1 if survivors else 0)
