"""The customer's answers are kept as given, and their reasons are named.

Revision ID: 0012_opportunity_responses
Revises: 0011_deferred_rows

Slice 10 plan (`docs/gate/SLICE_10_PLAN.md`) §5.1, approved by the user on
2026-12-26. No table and no column.

**A.** `opportunity_responses` is append-only: UPDATE and DELETE are refused by
the FROZEN `prevent_immutable_history_change()`, as `0007` did for completions.
Measured before it (`SLICE10-PLAN-MEASUREMENTS.txt`, M3): an answer could be
rewritten and deleted by an ordinary statement. A consequence: the party an
answer names is not deleted, because the FK's ON DELETE SET NULL is an UPDATE of
the answer.

**B.** Five reason codes, category `REQUEST_FEEDBACK`: the words of Developer
Reference Spec v0.1 §28. Its sixth, `OTHER`, is in the frozen seed (category
GENERAL) and is not touched.

Proven at trigger level only, under the superuser role (EN-02): K06 stays
UNPROVEN.

**Downgrade: refused.** It would let a customer's answer be rewritten, and
removing the codes would break the answers that name them.
"""
from __future__ import annotations

from alembic import op

revision = "0012_opportunity_responses"
down_revision = "0011_deferred_rows"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    # --- A. The answers are append-only ----------------------------------------------
    op.execute(
        """CREATE TRIGGER prevent_opportunity_response_change
             BEFORE UPDATE OR DELETE ON turab.opportunity_responses
             FOR EACH ROW EXECUTE FUNCTION turab.prevent_immutable_history_change()"""
    )
    # --- B. Why the customer answered so ---------------------------------------------
    op.execute(
        """INSERT INTO turab.reason_codes (code, category, label_ar, label_en, active)
           SELECT v.code, 'REQUEST_FEEDBACK', v.label_ar, v.label_en, true
             FROM (VALUES
               ('PRICE',     'السعر',   'Price'),
               ('LOCATION',  'الموقع',  'Location'),
               ('AREA',      'المساحة', 'Area'),
               ('CONDITION', 'الحالة',  'Condition'),
               ('DOCUMENT',  'الوثيقة', 'Document')
             ) AS v(code, label_ar, label_en)
            WHERE NOT EXISTS (SELECT 1 FROM turab.reason_codes r WHERE r.code = v.code)"""
    )


def downgrade() -> None:
    """Refused. See the module docstring."""
    raise RuntimeError(
        "0012 has no downgrade: reverting it lets a customer's answer be rewritten and "
        "removes the reason codes answers may name. If that is genuinely wanted, write "
        "a forward migration that says why."
    )
