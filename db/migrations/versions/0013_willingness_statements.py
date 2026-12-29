"""What an owner said about selling a POTENTIAL property.

Revision ID: 0013_willingness_statements
Revises: 0012_opportunity_responses

`docs/gate/D05_PLAN.md` §3 and QD-1 (a), approved by the user on 2026-12-29.
Reviewed by us, not independently.

**A. `property_willingness_statements`,** append-only: one party's statement, at
one moment, that they would or would not sell. UPDATE and DELETE are refused by
the FROZEN `prevent_immutable_history_change()`; a withdrawal is a new row.
Audited on INSERT by the frozen `audit_row_change()`. SALE only, by a CHECK.
`expected_price_dzd` is private, as `property_offers.seller_expectation_dzd` is.

**B. One reason code,** `OWNER_WILLINGNESS_UNKNOWN`: the word of Developer
Reference Spec v0.1 §28, in the frozen category FRESHNESS.

**Not K06.** A trigger is a guard against careless writes, not a privilege.

**Downgrade:** refused while a statement is held. Otherwise it drops the table
and deletes the code; a row that names the code refuses that by its foreign key.
"""
from __future__ import annotations

from alembic import op

revision = "0013_willingness_statements"
down_revision = "0012_opportunity_responses"
branch_labels = None
depends_on = None

UPGRADE: tuple[str, ...] = (
    """CREATE TABLE turab.property_willingness_statements (
  willingness_statement_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id              uuid NOT NULL REFERENCES turab.properties(property_id)
                             ON DELETE RESTRICT,
  party_id                 uuid NOT NULL REFERENCES turab.parties(party_id)
                             ON DELETE RESTRICT,
  transaction_type         turab.transaction_type NOT NULL,
  stance                   text NOT NULL,
  expected_price_dzd       bigint,
  price_negotiable         turab.price_negotiability NOT NULL DEFAULT 'UNKNOWN',
  permission_scope         turab.sharing_scope NOT NULL DEFAULT 'SUMMARY_ONLY',
  stated_at                timestamptz NOT NULL,
  recorded_by_account_id   uuid NOT NULL REFERENCES turab.user_accounts(account_id)
                             ON DELETE RESTRICT,
  recorded_at              timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT ck_willingness_sale CHECK (transaction_type = 'SALE'),
  CONSTRAINT ck_willingness_stance CHECK (stance IN ('WILLING', 'NOT_WILLING')),
  CONSTRAINT ck_willingness_price CHECK (expected_price_dzd >= 0),
  CONSTRAINT ck_willingness_refusal_without_terms CHECK (
    stance = 'WILLING' OR expected_price_dzd IS NULL)
)""",
    """CREATE INDEX idx_willingness_latest ON turab.property_willingness_statements
  (property_id, party_id, stated_at DESC, recorded_at DESC)""",
    """CREATE TRIGGER prevent_willingness_statement_change BEFORE UPDATE OR DELETE
  ON turab.property_willingness_statements
  FOR EACH ROW EXECUTE FUNCTION turab.prevent_immutable_history_change()""",
    """CREATE TRIGGER audit_property_willingness_statements AFTER INSERT
  ON turab.property_willingness_statements
  FOR EACH ROW EXECUTE FUNCTION turab.audit_row_change('willingness_statement_id')""",
    """INSERT INTO turab.reason_codes (code, category, label_ar, label_en, active)
  SELECT 'OWNER_WILLINGNESS_UNKNOWN', 'FRESHNESS', 'استعداد المالك للبيع غير مؤكَّد',
         'Owner''s willingness needs reconfirmation', true
   WHERE NOT EXISTS (SELECT 1 FROM turab.reason_codes
                      WHERE code = 'OWNER_WILLINGNESS_UNKNOWN')""",
)

DOWNGRADE: tuple[str, ...] = (
    """DO $$
DECLARE n bigint;
BEGIN
  SELECT count(*) INTO n FROM turab.property_willingness_statements;
  IF n > 0 THEN
    RAISE EXCEPTION '0013 downgrade refused: % statement(s)', n;
  END IF;
END $$""",
    "DROP TABLE turab.property_willingness_statements",
    "DELETE FROM turab.reason_codes WHERE code = 'OWNER_WILLINGNESS_UNKNOWN'",
)


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in DOWNGRADE:
        op.execute(statement)
