"""What a customer said of the market when their request was registered.

Revision ID: 0015_market_statements
Revises: 0014_content_erasure

`docs/gate/PILOT_RULE.md` §5 (Q10-5), approved by the user on 2026-12-31.
Reviewed by us, not independently.

**`request_market_statements`,** append-only: how long the customer has been
searching, and how many suitable properties they found in the last 30 days. NULL
is "not said", never 0. UPDATE and DELETE are refused by the FROZEN
`prevent_immutable_history_change()`; a correction is a new row. Audited on
INSERT by the frozen `audit_row_change()`. No free text.

**Not K06.** A trigger is a guard against careless writes, not a privilege.

**Downgrade:** refused while a statement is held. Otherwise it drops the table.
"""
from __future__ import annotations

from alembic import op

revision = "0015_market_statements"
down_revision = "0014_content_erasure"
branch_labels = None
depends_on = None

UPGRADE: tuple[str, ...] = (
    """CREATE TABLE turab.request_market_statements (
  market_statement_id    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id             uuid NOT NULL REFERENCES turab.requests(request_id)
                           ON DELETE RESTRICT,
  searching_since        text NOT NULL,
  suitable_found_30_days integer,
  stated_at              timestamptz NOT NULL,
  recorded_by_account_id uuid NOT NULL REFERENCES turab.user_accounts(account_id)
                           ON DELETE RESTRICT,
  recorded_at            timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT ck_market_searching_since CHECK (searching_since IN (
    'LESS_THAN_1_MONTH', '1_TO_3_MONTHS', '3_TO_12_MONTHS', 'MORE_THAN_12_MONTHS',
    'NOT_SAID')),
  CONSTRAINT ck_market_suitable_found CHECK (suitable_found_30_days >= 0)
)""",
    """CREATE INDEX idx_market_statement_latest ON turab.request_market_statements
  (request_id, stated_at DESC, recorded_at DESC)""",
    """CREATE TRIGGER prevent_market_statement_change BEFORE UPDATE OR DELETE
  ON turab.request_market_statements
  FOR EACH ROW EXECUTE FUNCTION turab.prevent_immutable_history_change()""",
    """CREATE TRIGGER audit_request_market_statements AFTER INSERT
  ON turab.request_market_statements
  FOR EACH ROW EXECUTE FUNCTION turab.audit_row_change('market_statement_id')""",
)

DOWNGRADE: tuple[str, ...] = (
    """DO $$
DECLARE n bigint;
BEGIN
  SELECT count(*) INTO n FROM turab.request_market_statements;
  IF n > 0 THEN
    RAISE EXCEPTION '0015 downgrade refused: % statement(s)', n;
  END IF;
END $$""",
    "DROP TABLE turab.request_market_statements",
)


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in DOWNGRADE:
        op.execute(statement)
