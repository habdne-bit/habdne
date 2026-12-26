"""AI proposals and the human decisions on them.

Revision ID: 0010_ai_proposals
Revises: 0009_external_lead_workflow

Slice 9 plan (`docs/gate/SLICE_9_PLAN.md`) §5.1, on the user's order of
2026-12-26. Reviewed by us, not independently.

## What it adds

**A. Four reason codes**, category `AI_PROPOSAL`.

**B. `ai_proposals`**, append-only: what an extractor proposed from one
observation about one property, with the trace of the Developer Reference
Spec §17.3 (provider, model, model version, parser version, source,
confidence). It holds a closed code, a number or a location id, and where in
the text it was read; **never the words.**
- a single value and no candidates, or no value and two candidates or more
  (ambiguous);
- one row per observation, property, field and parser version.

**C. `ai_proposal_decisions`**, append-only, one per proposal: APPROVED,
CORRECTED or REJECTED, the reason code, the corrected value, the claim that
resulted. A trigger refuses to approve an ambiguous proposal, and a reason
outside `AI_PROPOSAL`.

Both are audited on INSERT by the frozen `audit_row_change`.

**Not K06.** Under the superuser application role (EN-02) these are guards
against careless writes, not a privilege boundary.

## Downgrade

Refused while a proposal exists, naming the count; otherwise drops the two
tables and their functions, then deletes the four codes.
"""
from __future__ import annotations

from alembic import op

revision = "0010_ai_proposals"
down_revision = "0009_external_lead_workflow"
branch_labels = None
depends_on = None

AI_CODES = (
    ("AI_VALUE_WRONG", "القيمة المقترحة خاطئة", "The proposed value is wrong"),
    ("AI_NOT_IN_SOURCE", "المصدر لا يقول ذلك", "The source does not say it"),
    ("AI_AMBIGUOUS_SOURCE", "المصدر ملتبس", "The source is ambiguous"),
    ("AI_OTHER_PROPERTY", "يخص عقارًا آخر", "It concerns another property"),
)

UPGRADE: tuple[str, ...] = (
    # A. the codes
    "INSERT INTO turab.reason_codes (code, category, label_ar, label_en) VALUES\n  "
    + ",\n  ".join(f"('{c}', 'AI_PROPOSAL', '{ar}', '{en}')" for c, ar, en in AI_CODES),
    # B. the proposals
    """CREATE TABLE turab.ai_proposals (
  proposal_id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  observation_id        uuid NOT NULL REFERENCES turab.observations(observation_id)
                          ON DELETE RESTRICT,
  property_id           uuid NOT NULL REFERENCES turab.properties(property_id)
                          ON DELETE RESTRICT,
  kind                  text NOT NULL,
  attribute_code        text REFERENCES turab.attribute_definitions(code) ON DELETE RESTRICT,
  value                 jsonb,
  candidates            jsonb NOT NULL DEFAULT '[]'::jsonb,
  span_start            integer NOT NULL,
  span_end              integer NOT NULL,
  provider              text NOT NULL,
  model                 text NOT NULL,
  model_version         text NOT NULL,
  parser_version        text NOT NULL,
  extraction_confidence numeric(5,4) NOT NULL,
  created_by_account_id uuid NOT NULL REFERENCES turab.user_accounts(account_id)
                          ON DELETE RESTRICT,
  created_at            timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT ck_ai_proposal_kind CHECK (
    kind IN ('ATTRIBUTE', 'LAND_AREA', 'BUILT_AREA', 'AREA', 'PRICE', 'LOCATION')),
  CONSTRAINT ck_ai_proposal_attribute CHECK ((kind = 'ATTRIBUTE') = (attribute_code IS NOT NULL)),
  CONSTRAINT ck_ai_proposal_value CHECK (
    jsonb_typeof(candidates) = 'array'
    AND CASE WHEN value IS NULL THEN jsonb_array_length(candidates) >= 2
             ELSE candidates = '[]'::jsonb END),
  CONSTRAINT ck_ai_proposal_span CHECK (span_start >= 0 AND span_end > span_start),
  CONSTRAINT ck_ai_proposal_confidence CHECK (extraction_confidence BETWEEN 0 AND 1)
)""",
    """CREATE UNIQUE INDEX ux_ai_proposal_field ON turab.ai_proposals
  (observation_id, property_id, kind, COALESCE(attribute_code, ''), parser_version)""",
    """CREATE FUNCTION turab.prevent_ai_proposal_change() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
END $$""",
    """CREATE TRIGGER trg_ai_proposal_immutable BEFORE UPDATE OR DELETE ON turab.ai_proposals
  FOR EACH ROW EXECUTE FUNCTION turab.prevent_ai_proposal_change()""",
    """CREATE TRIGGER audit_ai_proposals AFTER INSERT ON turab.ai_proposals
  FOR EACH ROW EXECUTE FUNCTION turab.audit_row_change('proposal_id')""",
    # C. the decisions
    """CREATE TABLE turab.ai_proposal_decisions (
  proposal_id           uuid PRIMARY KEY REFERENCES turab.ai_proposals(proposal_id)
                          ON DELETE RESTRICT,
  decision              text NOT NULL,
  corrected_value       jsonb,
  reason_code           text REFERENCES turab.reason_codes(code),
  claim_id              uuid UNIQUE REFERENCES turab.claims(claim_id) ON DELETE RESTRICT,
  decided_by_account_id uuid NOT NULL REFERENCES turab.user_accounts(account_id)
                          ON DELETE RESTRICT,
  decided_at            timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT ck_ai_decision_shape CHECK (
    (decision = 'APPROVED' AND corrected_value IS NULL AND reason_code IS NULL)
    OR (decision = 'CORRECTED' AND corrected_value IS NOT NULL AND reason_code IS NOT NULL)
    OR (decision = 'REJECTED' AND corrected_value IS NULL AND reason_code IS NOT NULL
        AND claim_id IS NULL))
)""",
    """CREATE FUNCTION turab.enforce_ai_decision_insert() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.decision = 'APPROVED' AND EXISTS (
       SELECT 1 FROM turab.ai_proposals
        WHERE proposal_id = NEW.proposal_id AND value IS NULL) THEN
    RAISE EXCEPTION 'an ambiguous proposal cannot be approved, only corrected or rejected';
  END IF;
  IF NEW.reason_code IS NOT NULL AND NOT EXISTS (
       SELECT 1 FROM turab.reason_codes
        WHERE code = NEW.reason_code AND category = 'AI_PROPOSAL') THEN
    RAISE EXCEPTION 'reason_code is not an AI_PROPOSAL code';
  END IF;
  RETURN NEW;
END $$""",
    """CREATE TRIGGER trg_ai_decision_insert BEFORE INSERT ON turab.ai_proposal_decisions
  FOR EACH ROW EXECUTE FUNCTION turab.enforce_ai_decision_insert()""",
    """CREATE TRIGGER trg_ai_decision_immutable BEFORE UPDATE OR DELETE
  ON turab.ai_proposal_decisions
  FOR EACH ROW EXECUTE FUNCTION turab.prevent_ai_proposal_change()""",
    """CREATE TRIGGER audit_ai_proposal_decisions AFTER INSERT ON turab.ai_proposal_decisions
  FOR EACH ROW EXECUTE FUNCTION turab.audit_row_change('proposal_id')""",
)

DOWNGRADE: tuple[str, ...] = (
    """DO $$
DECLARE n bigint;
BEGIN
  SELECT count(*) INTO n FROM turab.ai_proposals;
  IF n > 0 THEN
    RAISE EXCEPTION '0010 downgrade refused: % proposal(s)', n;
  END IF;
END $$""",
    "DROP TABLE turab.ai_proposal_decisions",
    "DROP TABLE turab.ai_proposals",
    "DROP FUNCTION turab.enforce_ai_decision_insert()",
    "DROP FUNCTION turab.prevent_ai_proposal_change()",
    "DELETE FROM turab.reason_codes WHERE code IN ("
    + ", ".join(f"'{c}'" for c, *_ in AI_CODES) + ")",
)


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in DOWNGRADE:
        op.execute(statement)
