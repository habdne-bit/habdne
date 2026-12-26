"""Slice 10 step 1, migration 0012: which test refuses which weakened guard.

    .venv/bin/python db/dev/mutate_0012.py [A1 B3 ...] > /outside/the/tree.txt

- A*: the answers are append-only; B*: the reasons; G*: the downgrade.

The suite's database is built by `alembic upgrade head` at session start, so a
mutated migration is what the tests run against. See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

MIG = "db/migrations/versions/0012_opportunity_responses.py"
TESTS = "tests/test_migration_0012_opportunity_responses.py"

MUTATIONS = [
 ("A1 an answer may be rewritten", MIG, "BEFORE UPDATE OR DELETE ON", "BEFORE DELETE ON"),
 ("A2 an answer may be deleted", MIG, "BEFORE UPDATE OR DELETE ON", "BEFORE UPDATE ON"),
 ("A3 only the comment is kept", MIG, "BEFORE UPDATE OR DELETE ON",
  "BEFORE UPDATE OF comment OR DELETE ON"),
 ("B1 a reason missing", MIG, "               ('AREA',      'المساحة', 'Area'),\n", ""),
 ("B2 another category", MIG, "SELECT v.code, 'REQUEST_FEEDBACK',", "SELECT v.code, 'GENERAL',"),
 ("B3 the reasons inactive", MIG, "v.label_en, true", "v.label_en, false"),
 ("B4 the labels exchanged", MIG, "SELECT v.code, 'REQUEST_FEEDBACK', v.label_ar, v.label_en",
  "SELECT v.code, 'REQUEST_FEEDBACK', v.label_en, v.label_ar"),
 ("B5 OTHER deactivated on the way", MIG,
  "    # --- B. Why the customer answered so ---------------------------------------------\n",
  "    op.execute(\"UPDATE turab.reason_codes SET active = false WHERE code = 'OTHER'\")\n"),
 ("G1 a downgrade that does nothing", MIG, "    raise RuntimeError(\n", "    str(\n"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    source = (ROOT / MIG).read_text()
    for name, _rel, old, _new in MUTATIONS:
        assert source.count(old) == 1, (name, source.count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 10 step 1: which test refuses which weakened guard of migration 0012",
        TESTS, MUTATIONS, sys.argv[1:])
