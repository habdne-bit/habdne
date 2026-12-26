"""Slice 9 step 5: which test refuses which weakening of the state of
construction, of the images, of their signal and of the default.

    .venv/bin/python db/dev/mutate_slice9_step5.py [C1 M3 ...] > /outside/the/tree.txt

- C*: `assistance/extract.py`, the state of construction;
- M*: `services/property_images.py`, its route and its audit row;
- S*: `services/identity.py`, the identical images and the default.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

EXT = "src/turab/assistance/extract.py"
IMG = "src/turab/services/property_images.py"
ROUTE = "src/turab/api/routes/identity.py"
SVC = "src/turab/services/identity.py"
TESTS = "tests/test_slice9_step5.py"

MUTATIONS = [
 # --- C: the state of construction ------------------------------------------------------
 ("C1 a denied state read", EXT,
  "            if not _negated(folded, m):\n                yield _Mention(\"ATTRIBUTE\", \"CONSTRUCTION_STATE\"",
  "            if True:\n                yield _Mention(\"ATTRIBUTE\", \"CONSTRUCTION_STATE\""),
 ("C2 any noun between the building and its state", EXT,
  "  r\"|individuelle?|familiale?)|\\s[ft]\\d|\\sr\\s?\\+\\s?\\d{1,2}){0,3}\")".lstrip(),
  "r\"|individuelle?|familiale?)|\\s[ft]\\d|\\sr\\s?\\+\\s?\\d{1,2}|\\s\\w+){0,3}\")"),
 ("C3 a part finished is finished", EXT,
  "\\s(?:{_ENDED}|{_ENDED_FR}){_PARTLY}\"", "\\s(?:{_ENDED}|{_ENDED_FR})\""),
 ("C4 a metal frame is a shell", EXT, "(?! metalli)", ""),
 ("C5 «غير مكتمل البناء» read as finished", EXT, "(?<!غير )(?<!\\w){_ENDED}", "(?<!\\w){_ENDED}"),
 ("C6 under construction beside no building is certain", EXT,
  "en cours de construction(?!\\w)\"), WEAKER)", "en cours de construction(?!\\w)\"), EXPLICIT)"),
 ("C7 «قيد الإنجاز» beside no building", EXT,
  "_p(r\"(?<!\\w)(?:قيد|في طور) (?:ال)?بناء(?!\\w)", "_p(r\"(?<!\\w)(?:قيد|في طور) (?:ال)?(?:بناء|إنجاز)(?!\\w)"),
 ("C8 «œ» not read", EXT, "gros (?:œ|oe)uvres?", "gros oeuvres?"),
 ("C9 half finished not read", EXT, "(?:ال)?نصف {_ENDED}|", ""),
 ("C10 the version kept", EXT, '"extract-0.2.0"', '"extract-0.1.0"'),
 # --- M: the images -----------------------------------------------------------------------
 ("M1 what is not base64 passed over", IMG, "validate=True", "validate=False"),
 ("M2 one byte over the limit", IMG,
  "if len(content) > MAX_BYTES:", "if len(content) > MAX_BYTES + 1:"),
 ("M3 the limit itself refused", IMG,
  "if len(content) > MAX_BYTES:", "if len(content) >= MAX_BYTES:"),
 ("M4 any file is an image", IMG, "    if media_type is None:", "    if not content:"),
 ("M5 any RIFF file is a WebP", IMG,
  'content[:4] == b"RIFF" and content[8:12] == b"WEBP"', 'content[:4] == b"RIFF"'),
 ("M6 the digest of the text sent", IMG,
  "hashlib.sha256(content).hexdigest()", "hashlib.sha256(content_base64.encode()).hexdigest()"),
 ("M7 the property not locked", IMG, "property_id, lock=True)", "property_id)"),
 ("M8 an unknown property answered 404", IMG,
  'ImageError("OBJECT_NOT_AUTHORIZED"', 'ImageError("NOT_FOUND"'),
 ("M9 the evidence row not audited", IMG,
  '        audit_rows.write(session, "evidence_artifacts", evidence, "INSERT", None,\n'
  '                         audit_rows.row_json(session, "evidence_artifacts", evidence))\n', ""),
 ("M10 the time it was seen dropped", IMG, '{"h": digest, "at": observed_at}',
  '{"h": digest, "at": None}'),
 ("M11 an unknown property not recorded", ROUTE,
  "               or _refused(request, command.authorize_property_exists(\n"
  "                   property_id, operation)))\n    if refused is not None:\n        return refused\n\n"
  "    def handler(session):\n        return 201, property_images",
  "               )\n    if refused is not None:\n        return refused\n\n"
  "    def handler(session):\n        return 201, property_images"),
 ("M12 a role outside the contract", ROUTE,
  "    refused = (_refused(request, command.authorize(operation))\n"
  "               or _refused(request, command.authorize_staff_only(\n"
  "                   operation, \"recording an image",
  "    refused = (None\n"
  "               or _refused(request, command.authorize_staff_only(\n"
  "                   operation, \"recording an image"),
 # --- S: the signal and the default --------------------------------------------------------
 ("S1 one identical image is strong", SVC, "common_images > 1", "common_images > 0"),
 ("S2 no image read as no common image", SVC,
  'not (a["has_images"] and b["has_images"])', "False"),
 ("S3 the strong evidence not said", SVC,
  '(["identical_images"] if images == "SEVERAL" else [])', "[]"),
 ("S4 images of any other property counted", SVC,
  "WHERE a.property_id = :a AND b.property_id = :b\n\"\"\"\n\n_COLUMNS",
  "WHERE a.property_id = :a AND CAST(:b AS uuid) IS NOT NULL\n\"\"\"\n\n_COLUMNS"),
 ("S5 the old default", SVC,
  "DEFAULT_VERSION = ADVANCED_VERSION", "DEFAULT_VERSION = CONTRACT_DEFAULT_VERSION"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        assert (ROOT / rel).read_text().count(old) == 1, (name, (ROOT / rel).read_text().count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 5: which test refuses which weakening of the state of "
        "construction, the images, their signal and the default",
        TESTS, MUTATIONS, sys.argv[1:])
