"""Slice 8 step 1, migration 0009: which test refuses which weakened guard.

    .venv/bin/python db/dev/mutate_0009.py [A1 B5 ...] > /outside/the/tree.txt

Each mutation weakens ONE part of `0009_external_lead_workflow.py`, as plan
§5A.1 to §5A.3 write it:
- A1-A4: part A, the pre-check and the eight codes;
- B1-B16: part B, the attempts record: its clock, its CHECK, its keys, its
  insert, append-only and audit triggers, its columns, its index;
- C1-C16: part C, the lead's transition trigger: the table of pairs, the
  party, the closure reasons, the frozen terminal columns;
- G1-G6: the downgrade.

`test_the_migration_executes_the_approved_text` is DESELECTED: it compares the
file with the approved draft, so it fails under every mutation and would hide
which behaviour test refuses the weakened write. It runs in the suite
(`record_test_run.py`). The matrix's oracle is written in the test file, not
read from the migration, so a mutated `TRANSITIONS` is seen (C2-C4).

Not mutated: the transition trigger's timing (BEFORE -> AFTER UPDATE). The
function only raises or returns NEW unchanged, so an AFTER trigger refuses
the same writes (PostgreSQL 16 §39.1: an AFTER row trigger's exception
aborts the statement); no test can kill that mutant, and none is claimed.

The suite's database and the scratch database are both built by
`alembic upgrade head` at session start, so a mutated migration is what the
tests run against. See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

MIG = "db/migrations/versions/0009_external_lead_workflow.py"
TESTS = "tests/test_migration_0009_external_lead_workflow.py"
DESELECT = ("test_the_migration_executes_the_approved_text",)

NOTHING = '"SELECT 1"'


def _statement(start: str) -> str:
    """The whole UPGRADE or DOWNGRADE string literal that starts with `start`."""
    source = (ROOT / MIG).read_text()
    begin = source.index('"""' + start)
    return source[begin:source.index('"""', begin + 3) + 3]


ATTEMPTS = "\n  ON turab.external_lead_contact_attempts"

MUTATIONS = [
 # --- A: the pre-check and the codes -----------------------------------------------
 ("A1 the pre-check not run", MIG, _statement("DO $$\nDECLARE n bigint"), NOTHING),
 ("A2 the pre-check lets one LEAD_* code through", MIG, "  IF n > 0 THEN", "  IF n > 1 THEN"),
 ("A3 a contact code filed as a closure", MIG,
  '("LEAD_REACHED", "LEAD_CONTACT",', '("LEAD_REACHED", "LEAD_CLOSURE",'),
 ("A4 a closure code missing", MIG, '    ("LEAD_STALE", "LEAD_CLOSURE", "قديم", "Stale"),\n', ""),
 # --- B: the attempts record --------------------------------------------------------
 ("B1 recorded_at taken from the INSERT (M13)", MIG,
  "  NEW.recorded_at := clock_timestamp();\n", ""),
 ("B2 the not-future CHECK not created", MIG,
  "DEFAULT clock_timestamp(),\n  CONSTRAINT ck_lead_attempt_not_future CHECK (occurred_at <= recorded_at)",
  "DEFAULT clock_timestamp()"),
 ("B3 the not-future CHECK allows two hours ahead", MIG,
  "ck_lead_attempt_not_future CHECK (occurred_at <= recorded_at)\n)",
  "ck_lead_attempt_not_future CHECK (occurred_at <= recorded_at + interval '2 hours')\n)"),
 ("B4 any reason code accepted as an outcome", MIG,
  "WHERE code = NEW.outcome_code AND category = 'LEAD_CONTACT') THEN",
  "WHERE code = NEW.outcome_code) THEN"),
 ("B5 the insert trigger not created", MIG, _statement("CREATE TRIGGER trg_lead_attempt_insert"),
  NOTHING),
 ("B6 the insert trigger AFTER INSERT: its clock has no effect", MIG,
  "trg_lead_attempt_insert BEFORE INSERT", "trg_lead_attempt_insert AFTER INSERT"),
 ("B7 the append-only trigger not created", MIG,
  _statement("CREATE TRIGGER trg_lead_attempt_immutable"), NOTHING),
 ("B8 append-only on UPDATE only: an attempt may be deleted", MIG,
  "BEFORE UPDATE OR DELETE" + ATTEMPTS, "BEFORE UPDATE" + ATTEMPTS),
 ("B9 append-only on DELETE only: an attempt may be rewritten", MIG,
  "BEFORE UPDATE OR DELETE" + ATTEMPTS, "BEFORE DELETE" + ATTEMPTS),
 ("B10 the audit trigger not created", MIG,
  _statement("CREATE TRIGGER audit_external_lead_contact_attempts"), NOTHING),
 ("B11 the lead's key NO ACTION", MIG,
  "REFERENCES turab.external_leads(external_lead_id)\n                        ON DELETE RESTRICT",
  "REFERENCES turab.external_leads(external_lead_id)"),
 ("B12 the operator's key NO ACTION", MIG,
  "REFERENCES turab.user_accounts(account_id)\n                        ON DELETE RESTRICT",
  "REFERENCES turab.user_accounts(account_id)"),
 ("B13 no key to the lead", MIG,
  "uuid NOT NULL REFERENCES turab.external_leads(external_lead_id)\n"
  "                        ON DELETE RESTRICT", "uuid NOT NULL"),
 ("B14 a free-text column on the attempt", MIG,
  "  recorded_at         timestamptz NOT NULL DEFAULT clock_timestamp(),",
  "  note                text,\n  recorded_at         timestamptz NOT NULL DEFAULT clock_timestamp(),"),
 ("B15 the index not created", MIG, _statement("CREATE INDEX idx_lead_attempts_lead"), NOTHING),
 ("B16 the index without the time", MIG,
  "  (external_lead_id, occurred_at, attempt_id)", "  (external_lead_id, attempt_id)"),
 # --- C: the lead's transitions -----------------------------------------------------
 ("C1 the transition trigger not created", MIG,
  _statement("CREATE TRIGGER trg_external_lead_transition"), NOTHING),
 ("C2 a pair added: CONSENT_PENDING -> CONTACTED", MIG,
  '"CONSENT_PENDING": ("CONSENTED", "DECLINED", "CLOSED"),',
  '"CONSENT_PENDING": ("CONTACTED", "CONSENTED", "DECLINED", "CLOSED"),'),
 ("C3 a pair dropped: CONSENTED -> PENDING_INFO", MIG,
  '"CONSENTED": ("PENDING_INFO", "CONVERTED", "DECLINED", "CLOSED"),',
  '"CONSENTED": ("CONVERTED", "DECLINED", "CLOSED"),'),
 ("C4 a way out of a terminal: DECLINED -> CLOSED", MIG,
  '    "PENDING_INFO": ("CONVERTED", "DECLINED", "CLOSED"),\n}',
  '    "PENDING_INFO": ("CONVERTED", "DECLINED", "CLOSED"),\n    "DECLINED": ("CLOSED",),\n}'),
 ("C5 the pairs checked on every update, the status unchanged too", MIG,
  "  IF NEW.status IS DISTINCT FROM OLD.status THEN", "  IF true THEN"),
 ("C6 a refused pair returns instead of raising", MIG,
  "      RAISE EXCEPTION 'external lead transition % -> % is not allowed', OLD.status, NEW.status;",
  "      RETURN NEW;"),
 ("C7 CONSENTED without a party", MIG,
  """    IF NEW.status = 'CONSENTED' AND NEW.party_id IS NULL THEN
      RAISE EXCEPTION 'CONSENTED requires party_id';
    END IF;
""", ""),
 ("C8 a closure without a reason", MIG,
  "IF NEW.close_reason_code IS NULL OR NOT EXISTS (",
  "IF NEW.close_reason_code IS NOT NULL AND NOT EXISTS ("),
 ("C9 any reason code closes", MIG,
  "WHERE code = NEW.close_reason_code AND category = 'LEAD_CLOSURE') THEN",
  "WHERE code = NEW.close_reason_code) THEN"),
 ("C10 a reason on a lead that is not closed", MIG,
  """  ELSIF NEW.close_reason_code IS NOT NULL THEN
    RAISE EXCEPTION 'a reason code belongs to a DECLINED or CLOSED lead only';
""", ""),
 ("C11 a CONVERTED lead's columns not frozen", MIG,
  "IF OLD.status IN ('CONVERTED', 'DECLINED', 'CLOSED') THEN",
  "IF OLD.status IN ('DECLINED', 'CLOSED') THEN"),
 ("C12 a terminal lead's reason may change", MIG,
  "    IF NEW.close_reason_code IS DISTINCT FROM OLD.close_reason_code\n       OR (",
  "    IF false\n       OR ("),
 ("C13 a terminal lead's party may be re-pointed", MIG,
  """       OR (NEW.party_id IS NOT NULL
           AND NEW.party_id IS DISTINCT FROM OLD.party_id)""", "       OR (false)"),
 ("C14 a terminal lead's party may not become NULL (Q-B1 broken)", MIG,
  """(NEW.party_id IS NOT NULL
           AND NEW.party_id IS DISTINCT FROM OLD.party_id)""",
  "(NEW.party_id IS DISTINCT FROM OLD.party_id)"),
 ("C15 a terminal lead's request may be re-pointed", MIG,
  """       OR (NEW.converted_request_id IS NOT NULL
           AND NEW.converted_request_id IS DISTINCT FROM OLD.converted_request_id)""",
  "       OR (false)"),
 ("C16 a terminal lead's property may be set", MIG,
  """       OR (NEW.converted_property_id IS NOT NULL
           AND NEW.converted_property_id IS DISTINCT FROM OLD.converted_property_id) THEN""",
  "       OR (false) THEN"),
 # --- G: the downgrade --------------------------------------------------------------
 ("G1 the downgrade's pre-check not run", MIG, _statement("DO $$\nDECLARE attempts"), NOTHING),
 ("G2 the downgrade counts attempts only", MIG,
  "IF attempts > 0 OR coded > 0 THEN", "IF attempts > 0 THEN"),
 ("G3 the downgrade counts coded leads only", MIG,
  "IF attempts > 0 OR coded > 0 THEN", "IF coded > 0 THEN"),
 ("G4 the downgrade leaves the codes", MIG,
  """    "DELETE FROM turab.reason_codes WHERE code IN ("
    + ", ".join(f"'{c}'" for c, *_ in LEAD_CODES) + ")",""", f"    {NOTHING},"),
 ("G5 the downgrade leaves the transition trigger", MIG,
  '"DROP TRIGGER trg_external_lead_transition ON turab.external_leads"', NOTHING),
 ("G6 the downgrade leaves the table", MIG,
  '"DROP TABLE turab.external_lead_contact_attempts"', NOTHING),
]


def _check_anchors() -> None:
    """Each anchor must name ONE site: the runner replaces every occurrence,
    and a second site would weaken two guards under one name. Each mutation
    has its own label. Run before a run, never on import."""
    source = (ROOT / MIG).read_text()
    for name, _rel, old, _new in MUTATIONS:
        assert source.count(old) == 1, (name, source.count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 8 step 1: which test refuses which weakened guard of migration 0009",
        TESTS, MUTATIONS, sys.argv[1:], deselect=DESELECT)
