"""The options of CONSTRUCTION_STATE, and the images of a property.

Revision ID: 0011_deferred_rows
Revises: 0010_ai_proposals

Slice 9 plan (`docs/gate/SLICE_9_PLAN.md`) §11.3, on the user's decisions of
2026-12-26. Reviewed by us, not independently.

## What it adds

**A. Four options of `CONSTRUCTION_STATE`,** chosen by the user (Q9-2). The
frozen registry holds the attribute and no option of it. The attribute itself
is the master seed's row; on a database migrated before it is seeded, the same
row is written here, so that the options never go missing in silence. The
seed then finds it (`ON CONFLICT (code) DO NOTHING`).

**B. `property_images`,** append-only: that one image was seen for one
property. It holds the SHA-256 of the image's bytes, its type and its size,
and names its `evidence_artifacts` row. **The image is not stored.** One row
for a property and a digest. Audited on INSERT by the frozen
`audit_row_change`.

**Not K06.** Under the superuser application role (EN-02) these are guards
against careless writes, not a privilege boundary.

## Downgrade

Refused while an image is recorded, or while a claim, a resolved value, an
attribute or a proposal names CONSTRUCTION_STATE: its value would have no
option left. (No request can: it is no criterion.) Otherwise drops the table and its function,
then deletes the four options. The attribute stays: it is the seed's.
"""
from __future__ import annotations

from alembic import op

revision = "0011_deferred_rows"
down_revision = "0010_ai_proposals"
branch_labels = None
depends_on = None

OPTIONS = (
    ("FINISHED", "مكتمل", "Fini"),
    ("SEMI_FINISHED", "نصف مكتمل", "Semi-fini"),
    ("SHELL", "كركاسة / هيكل خرساني", "Carcasse / Gros œuvre"),
    ("UNDER_CONSTRUCTION", "قيد الإنجاز", "En cours de construction"),
)
_DEFINITION = ("(SELECT attribute_definition_id FROM turab.attribute_definitions "
               "WHERE code = 'CONSTRUCTION_STATE')")

UPGRADE: tuple[str, ...] = (
    # A. the attribute as the master seed writes it, where it is not there yet
    """INSERT INTO turab.attribute_definitions
  (code, label_ar, label_fr, value_type, unit, applies_to)
  VALUES ('CONSTRUCTION_STATE','حالة الإنجاز','État de construction','ENUM',NULL,NULL)
  ON CONFLICT (code) DO NOTHING""",
    # and its options
    "INSERT INTO turab.attribute_options\n"
    "  (attribute_definition_id, option_code, label_ar, label_fr, sort_order) VALUES\n  "
    + ",\n  ".join(f"({_DEFINITION}, '{code}', '{ar}', '{fr}', {10 * n})"
                   for n, (code, ar, fr) in enumerate(OPTIONS, 1)),
    # B. the images
    """CREATE TABLE turab.property_images (
  property_image_id     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  property_id           uuid NOT NULL REFERENCES turab.properties(property_id)
                          ON DELETE RESTRICT,
  evidence_id           uuid NOT NULL REFERENCES turab.evidence_artifacts(evidence_id)
                          ON DELETE RESTRICT,
  content_hash          text NOT NULL,
  media_type            text NOT NULL,
  byte_size             integer NOT NULL,
  created_by_account_id uuid NOT NULL REFERENCES turab.user_accounts(account_id)
                          ON DELETE RESTRICT,
  created_at            timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT ck_property_image_hash CHECK (content_hash ~ '^[0-9a-f]{64}$'),
  CONSTRAINT ck_property_image_type CHECK (
    media_type IN ('image/jpeg', 'image/png', 'image/webp')),
  CONSTRAINT ck_property_image_size CHECK (byte_size > 0)
)""",
    """CREATE UNIQUE INDEX ux_property_image ON turab.property_images
  (property_id, content_hash)""",
    """CREATE FUNCTION turab.prevent_property_image_change() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'property_images is append-only';
END $$""",
    """CREATE TRIGGER trg_property_image_immutable BEFORE UPDATE OR DELETE
  ON turab.property_images
  FOR EACH ROW EXECUTE FUNCTION turab.prevent_property_image_change()""",
    """CREATE TRIGGER audit_property_images AFTER INSERT ON turab.property_images
  FOR EACH ROW EXECUTE FUNCTION turab.audit_row_change('property_image_id')""",
)

DOWNGRADE: tuple[str, ...] = (
    f"""DO $$
DECLARE n bigint; held text;
BEGIN
  SELECT count(*) INTO n FROM turab.property_images;
  IF n > 0 THEN
    RAISE EXCEPTION '0011 downgrade refused: % image(s)', n;
  END IF;
  SELECT name INTO held FROM (
    SELECT 'claims' AS name FROM turab.claims WHERE attribute_code = 'CONSTRUCTION_STATE'
    UNION ALL SELECT 'resolved_values' FROM turab.resolved_values
               WHERE attribute_code = 'CONSTRUCTION_STATE'
    UNION ALL SELECT 'property_attributes' FROM turab.property_attributes
               WHERE attribute_definition_id = {_DEFINITION}
    UNION ALL SELECT 'ai_proposals' FROM turab.ai_proposals
               WHERE attribute_code = 'CONSTRUCTION_STATE') holders LIMIT 1;
  IF held IS NOT NULL THEN
    RAISE EXCEPTION '0011 downgrade refused: % holds a CONSTRUCTION_STATE', held;
  END IF;
END $$""",
    "DROP TABLE turab.property_images",
    "DROP FUNCTION turab.prevent_property_image_change()",
    f"DELETE FROM turab.attribute_options WHERE attribute_definition_id = {_DEFINITION}",
)


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in DOWNGRADE:
        op.execute(statement)
