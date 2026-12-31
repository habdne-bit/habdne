"""Q10-5, the comparison's two answers: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_q10_5.py [M1 S1 P1 ...] > /outside/the/tree.txt

M the migration, S the operation, P the pilot report's `market`. The migration was
written after its tests, which were seen failing for want of the table; the M
mutations show that each of its rules is seen. See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

MIG = "db/migrations/versions/0015_market_statements.py"
SAID = "src/turab/services/market.py"
ROUTE = "src/turab/api/routes/market.py"
ENTRY = "docs/contract/addenda/ADD-Q10-5_market_statement.yaml"
PILOT = "src/turab/services/pilot_report.py"

M_TESTS = "tests/test_migration_0015_market_statements.py"
S_TESTS = "tests/test_q10_5_market.py"
LATEST = "m.stated_at DESC, m.recorded_at DESC, m.market_statement_id DESC"

MUTATIONS = [
 ("M1 any duration", MIG, "CHECK (searching_since IN (", "CHECK (true OR searching_since IN (",
  M_TESTS),
 ("M2 a negative number", MIG, "CHECK (suitable_found_30_days >= 0)", "CHECK (true)", M_TESTS),
 ("M3 a statement rewritten", MIG, "BEFORE UPDATE OR DELETE", "BEFORE DELETE", M_TESTS),
 ("M4 a statement deleted", MIG, "BEFORE UPDATE OR DELETE", "BEFORE UPDATE", M_TESTS),
 ("M5 not audited", MIG, "AFTER INSERT\n", "AFTER UPDATE\n", M_TESTS),
 ("M6 deleted with its request or recorder", MIG, "ON DELETE RESTRICT", "ON DELETE CASCADE",
  M_TESTS),
 ("M7 the downgrade drops statements", MIG, "IF n > 0 THEN", "IF false THEN", M_TESTS),

 ("S1 a reviewer records", ENTRY, "x-roles: [ADMIN, OPERATOR]",
  "x-roles: [ADMIN, OPERATOR, REVIEWER]", S_TESTS),
 ("S2 the customer records", ENTRY, "x-roles: [ADMIN, OPERATOR]",
  "x-roles: [ADMIN, OPERATOR, CUSTOMER]", S_TESTS),
 ("S3 a rent request asked", SAID, 'if intent != "BUY":', "if False:", S_TESTS),
 ("S4 an absent request not named", SAID, "if intent is None:", "if False:", S_TESTS),
 ("S5 said in the future", SAID, "stated_at is not None and stated_at > now", "False", S_TESTS),
 ("S6 what was not said is a 0", SAID, '"found": suitable_found_30_days,',
  '"found": suitable_found_30_days or 0,', S_TESTS),
 ("S7 a silence answered as a 0", SAID, '"suitable_found_30_days": suitable_found_30_days,\n',
  '"suitable_found_30_days": suitable_found_30_days or 0,\n', S_TESTS),
 ("S8 the time given is dropped", SAID, '"stated": stated_at or now', '"stated": now', S_TESTS),
 ("S9 free text taken", ROUTE, 'extra="forbid"', 'extra="ignore"', S_TESTS),
 ("S10 a negative number taken", ROUTE, "ge=0, ", "", S_TESTS),
 ("S11 a number past the column", ROUTE, ", le=_INTEGER_MAX", "", S_TESTS),
 ("S12 a time with no offset", ROUTE, "if value.tzinfo is None:", "if False:", S_TESTS),
 ("S13 the duration optional", ROUTE, '"MORE_THAN_12_MONTHS", "NOT_SAID"]',
  '"MORE_THAN_12_MONTHS", "NOT_SAID"] = "NOT_SAID"', S_TESTS),

 ("P1 every request, not those that started", PILOT,
  "FROM started JOIN turab.request_market_statements m",
  "FROM turab.requests JOIN turab.request_market_statements m", S_TESTS),
 ("P2 the latest entered, not the latest said", PILOT, LATEST,
  "m.recorded_at DESC, m.market_statement_id DESC", S_TESTS),
 ("P3 of two at one moment, the first", PILOT, LATEST,
  "m.stated_at DESC, m.recorded_at ASC", S_TESTS),
 ("P4 every statement counts", PILOT, "SELECT DISTINCT ON (request_id) m.searching_since",
  "SELECT m.searching_since", S_TESTS),
 ("P5 none found counts as found", PILOT, "WHERE found > 0", "WHERE found >= 0", S_TESTS),
 ("P6 a silence counts as none found", PILOT, "'numbers', count(found)", "'numbers', count(*)",
  S_TESTS),
 ("P7 only those who gave a number were asked", PILOT, "'asked', count(*), 'searching",
  "'asked', count(found), 'searching", S_TESTS),
]


def _check_anchors() -> None:
    for name, rel, old, new, test in MUTATIONS:
        source = (ROOT / rel).read_text(encoding="utf-8")
        assert source.count(old) >= 1, (name, source.count(old))
        assert source.replace(old, new) != source, (name, "changes nothing")
        assert (ROOT / test).is_file(), (name, test)


if __name__ == "__main__":
    _check_anchors()
    run("Q10-5: which test sees which weakening of the comparison's two answers",
        (M_TESTS, S_TESTS), MUTATIONS, set(sys.argv[1:]))
