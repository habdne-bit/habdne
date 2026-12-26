"""Slice 9 step 1, migration 0010: which test refuses which weakened guard.

    .venv/bin/python db/dev/mutate_0010.py [P1 D5 ...] > /outside/the/tree.txt

Each mutation weakens ONE part of `0010_ai_proposals.py` (plan §5.1):
- P1-P17: the codes and the proposals' shape, uniqueness, keys and triggers;
- D1-D11: the decisions' shape, guard and triggers;
- G1-G3: the downgrade.

The suite's database and the scratch database are built by `alembic upgrade
head` at session start, so a mutated migration is what the tests run against.
See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

MIG = "db/migrations/versions/0010_ai_proposals.py"
TESTS = "tests/test_migration_0010_ai_proposals.py"

MUTATIONS = [
 # --- P: the codes and the proposals ------------------------------------------------
 ("P1 a reason code missing", MIG,
  '    ("AI_OTHER_PROPERTY", "يخص عقارًا آخر", "It concerns another property"),\n', ""),
 ("P2 any kind accepted", MIG,
  "kind IN ('ATTRIBUTE', 'LAND_AREA', 'BUILT_AREA', 'AREA', 'PRICE', 'LOCATION')", "true"),
 ("P3 an attribute code on any kind, or on none", MIG,
  "CHECK ((kind = 'ATTRIBUTE') = (attribute_code IS NOT NULL))", "CHECK (true)"),
 ("P4 no value and one reading accepted", MIG,
  "jsonb_array_length(candidates) >= 2", "jsonb_array_length(candidates) >= 1"),
 ("P5 a value beside its candidates", MIG, "ELSE candidates = '[]'::jsonb END", "ELSE true END"),
 ("P6 a span that ends where it starts", MIG, "span_end > span_start", "span_end >= span_start"),
 ("P7 a negative span", MIG, "span_start >= 0 AND ", ""),
 ("P8 a confidence above one", MIG, "BETWEEN 0 AND 1)", ">= 0)"),
 ("P9 a second proposal for one field", MIG,
  "CREATE UNIQUE INDEX ux_ai_proposal_field", "CREATE INDEX ux_ai_proposal_field"),
 ("P10 NULL attribute codes never collide", MIG, "COALESCE(attribute_code, '')", "attribute_code"),
 ("P11 the parser version left out of the key", MIG,
  "COALESCE(attribute_code, ''), parser_version)", "COALESCE(attribute_code, ''))"),
 ("P12 a proposal may be changed", MIG,
  "BEFORE UPDATE OR DELETE ON turab.ai_proposals\n", "BEFORE DELETE ON turab.ai_proposals\n"),
 ("P13 a proposal may be deleted", MIG,
  "BEFORE UPDATE OR DELETE ON turab.ai_proposals\n", "BEFORE UPDATE ON turab.ai_proposals\n"),
 ("P14 a proposal not audited", MIG,
  "AFTER INSERT ON turab.ai_proposals\n", "AFTER DELETE ON turab.ai_proposals\n"),
 ("P15 the source deleted with its proposals", MIG,
  "turab.observations(observation_id)\n                          ON DELETE RESTRICT",
  "turab.observations(observation_id)\n                          ON DELETE CASCADE"),
 ("P16 the subject deleted with its proposals", MIG,
  "turab.properties(property_id)\n                          ON DELETE RESTRICT",
  "turab.properties(property_id)\n                          ON DELETE CASCADE"),
 ("P17 room for free text", MIG,
  "  parser_version        text NOT NULL,\n", "  parser_version        text NOT NULL,\n  note text,\n"),
 # --- D: the decisions -----------------------------------------------------------------
 ("D1 an approval with a reason", MIG,
  "(decision = 'APPROVED' AND corrected_value IS NULL AND reason_code IS NULL)",
  "(decision = 'APPROVED' AND corrected_value IS NULL)"),
 ("D2 an approval with a corrected value", MIG,
  "(decision = 'APPROVED' AND corrected_value IS NULL AND reason_code IS NULL)",
  "(decision = 'APPROVED' AND reason_code IS NULL)"),
 ("D3 a correction without its value", MIG,
  "(decision = 'CORRECTED' AND corrected_value IS NOT NULL AND", "(decision = 'CORRECTED' AND"),
 ("D4 a correction without its reason", MIG,
  "AND corrected_value IS NOT NULL AND reason_code IS NOT NULL)",
  "AND corrected_value IS NOT NULL)"),
 ("D5 a rejection without its reason", MIG,
  "(decision = 'REJECTED' AND corrected_value IS NULL AND reason_code IS NOT NULL",
  "(decision = 'REJECTED' AND corrected_value IS NULL"),
 ("D6 a rejection that carries a claim", MIG, "\n        AND claim_id IS NULL)", ")"),
 ("D7 an ambiguous proposal approved", MIG, "IF NEW.decision = 'APPROVED' AND", "IF false AND"),
 ("D8 a reason of another category", MIG, "IF NEW.reason_code IS NOT NULL AND", "IF false AND"),
 ("D9 a decision may be changed", MIG,
  "BEFORE UPDATE OR DELETE\n  ON turab.ai_proposal_decisions",
  "BEFORE DELETE\n  ON turab.ai_proposal_decisions"),
 ("D10 a decision may be deleted", MIG,
  "BEFORE UPDATE OR DELETE\n  ON turab.ai_proposal_decisions",
  "BEFORE UPDATE\n  ON turab.ai_proposal_decisions"),
 ("D11 a decision not audited", MIG,
  "AFTER INSERT ON turab.ai_proposal_decisions", "AFTER DELETE ON turab.ai_proposal_decisions"),
 # --- G: the downgrade ---------------------------------------------------------------------
 ("G1 the downgrade runs with one proposal", MIG, "  IF n > 0 THEN", "  IF n > 1 THEN"),
 ("G2 the downgrade leaves the codes", MIG,
  """"DELETE FROM turab.reason_codes WHERE code IN ("
    + ", ".join(f"'{c}'" for c, *_ in AI_CODES) + ")",""", '"SELECT 1",'),
 ("G3 the downgrade leaves the decision's function", MIG,
  '"DROP FUNCTION turab.enforce_ai_decision_insert()"', '"SELECT 1"'),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    source = (ROOT / MIG).read_text()
    for name, _rel, old, _new in MUTATIONS:
        assert source.count(old) == 1, (name, source.count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 1: which test refuses which weakened guard of migration 0010",
        TESTS, MUTATIONS, sys.argv[1:])
