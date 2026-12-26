"""Slice 9 step 5, migration 0011: which test refuses which weakened guard.

    .venv/bin/python db/dev/mutate_0011.py [O1 I3 ...] > /outside/the/tree.txt

- O*: the options of CONSTRUCTION_STATE; I*: `property_images`; G*: the downgrade.

The suite's database and the scratch database are built by `alembic upgrade
head` at session start, so a mutated migration is what the tests run against.
See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

MIG = "db/migrations/versions/0011_deferred_rows.py"
TESTS = "tests/test_migration_0011_deferred_rows.py"

MUTATIONS = [
 ("O1 an option missing", MIG, '    ("SEMI_FINISHED", "نصف مكتمل", "Semi-fini"),\n', ""),
 ("O2 the options in no order", MIG, "'{fr}', {10 * n})", "'{fr}', {-10 * n})"),
 ("I1 a digest of any shape", MIG, "content_hash ~ '^[0-9a-f]{64}$'", "content_hash <> ''"),
 ("I2 another type of file", MIG,
  "    media_type IN ('image/jpeg', 'image/png', 'image/webp')", "    media_type <> ''"),
 ("I3 an image of no byte", MIG, "byte_size > 0", "byte_size >= 0"),
 ("I4 the same image twice for a property", MIG,
  "CREATE UNIQUE INDEX ux_property_image ", "CREATE INDEX ux_property_image "),
 ("I5 one property for an image", MIG,
  "ON turab.property_images\n  (property_id, content_hash)",
  "ON turab.property_images\n  (content_hash)"),
 ("I6 an image may be changed", MIG,
  "BEFORE UPDATE OR DELETE\n", "BEFORE DELETE\n"),
 ("I7 an image may be deleted", MIG,
  "BEFORE UPDATE OR DELETE\n", "BEFORE UPDATE\n"),
 ("I8 an image not audited", MIG,
  "AFTER INSERT ON turab.property_images", "AFTER DELETE ON turab.property_images"),
 ("I9 the property deleted with its images", MIG,
  "turab.properties(property_id)\n                          ON DELETE RESTRICT",
  "turab.properties(property_id)\n                          ON DELETE CASCADE"),
 ("I10 the evidence deleted with its image", MIG,
  "turab.evidence_artifacts(evidence_id)\n                          ON DELETE RESTRICT",
  "turab.evidence_artifacts(evidence_id)\n                          ON DELETE CASCADE"),
 ("I11 room for the image", MIG,
  "  byte_size             integer NOT NULL,\n",
  "  byte_size             integer NOT NULL,\n  content bytea,\n"),
 ("G1 the downgrade runs with one image", MIG, "  IF n > 0 THEN", "  IF n > 1 THEN"),
 ("G2 a claim is not looked for", MIG,
  "FROM turab.claims WHERE attribute_code = 'CONSTRUCTION_STATE'", "FROM turab.claims WHERE false"),
 ("G3 a resolved value is not looked for", MIG,
  "FROM turab.resolved_values\n               WHERE attribute_code = 'CONSTRUCTION_STATE'",
  "FROM turab.resolved_values\n               WHERE false"),
 ("G4 an attribute is not looked for", MIG,
  "FROM turab.property_attributes\n               WHERE attribute_definition_id = {_DEFINITION}",
  "FROM turab.property_attributes\n               WHERE false"),
 ("G5 a proposal is not looked for", MIG,
  "FROM turab.ai_proposals\n               WHERE attribute_code = 'CONSTRUCTION_STATE'",
  "FROM turab.ai_proposals\n               WHERE false"),
 ("G6 the downgrade leaves the options", MIG,
  'f"DELETE FROM turab.attribute_options WHERE attribute_definition_id = {_DEFINITION}"',
  '"SELECT 1"'),
 ("G7 the downgrade leaves the function", MIG,
  '"DROP FUNCTION turab.prevent_property_image_change()"', '"SELECT 1"'),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    source = (ROOT / MIG).read_text()
    for name, _rel, old, _new in MUTATIONS:
        assert source.count(old) == 1, (name, source.count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 5: which test refuses which weakened guard of migration 0011",
        TESTS, MUTATIONS, sys.argv[1:])
