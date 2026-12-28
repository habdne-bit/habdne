"""CORRECTION-012 (F05) and the references that answered 500: which test sees
which weakened check.

    .venv/bin/python db/dev/mutate_correction_012.py [L1 F1 ...] > /outside/the/tree.txt

- L: the loader of `request_field_additions`; its tests are the correction's.
- F: the command and its provenance; the same file.
- R: the location and the observation; `tests/test_missing_reference_422.py`.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

AUTH = "src/turab/auth/contract.py"
SERVICE = "src/turab/services/properties.py"
ROUTE = "src/turab/api/routes/properties.py"
PROVENANCE = "src/turab/services/provenance.py"
REQUESTS = "src/turab/services/requests.py"
CONSENT = "src/turab/services/consent.py"
FIELD = "tests/test_correction_012.py"
REFERENCE = "tests/test_missing_reference_422.py"

MUTATIONS = [
 ("L1 an id of another section", AUTH,
  '            raise ContractError(f"field addition {cid!r}: missing or duplicated id")',
  '            pass', FIELD),
 ("L2 an operation already marked", AUTH,
  "        if operation_id in corrected:", "        if False:", FIELD),
 ("L3 a closed body", AUTH, 'if body.get("additionalProperties", True) is not True:',
  "if False:", FIELD),
 ("L4 a field already declared", AUTH, "        if field in declared:", "        if False:", FIELD),
 ("L5 a stale entry", AUTH, 'if sorted(entry.get("frozen_properties") or ()) != declared:',
  "if False:", FIELD),
 ("L6 any schema", AUTH, 'if not _is_added_field(entry.get("schema")):', "if False:", FIELD),
 ("L7 a default in the schema", AUTH, '<= {"type", "format", "description"}',
  '<= {"type", "format", "description", "default"}', FIELD),
 ("L8 a key that makes it required", AUTH, "unknown = set(entry) - _FIELD_ADDITION_KEYS",
  "unknown = set()", FIELD),
 ("L9 not read at startup", AUTH, "    load_request_field_additions(contract=doc)\n", "", FIELD),
 ("L10 an operation extended twice", AUTH, "        if operation_id in extended:",
  "        if False:", FIELD),

 ("F1 the date is dropped", SERVICE,
  '        valid_from={"current_availability": valid_from},\n', "", FIELD),
 ("F2 the date on every claim of the command", SERVICE,
  'valid_from={"current_availability": valid_from}',
  'valid_from={"current_availability": valid_from,\n'
  '                    "availability_last_confirmed_at": valid_from}', FIELD),
 ("F3 now is supposed when it is omitted", SERVICE,
  'valid_from={"current_availability": valid_from}',
  'valid_from={"current_availability":\n'
  '                    valid_from or after["availability_last_confirmed_at"]}', FIELD),
 ("F4 the freshness clock takes the date of the sale", SERVICE,
  '{"a": availability, "at": confirmed_at, "p": property_id}',
  '{"a": availability, "at": valid_from or confirmed_at, "p": property_id}', FIELD),
 ("F5 a date after the confirmation", SERVICE,
  "valid_from > (confirmed_at or now)", "valid_from > now", FIELD),
 ("F6 a future date", SERVICE,
  "valid_from > (confirmed_at or now)", "confirmed_at and valid_from > confirmed_at", FIELD),
 ("F7 a date equal to the confirmation refused", SERVICE,
  "valid_from > (confirmed_at or now)", "valid_from >= (confirmed_at or now)", FIELD),
 ("F8 a date without an offset", ROUTE,
  '@field_validator("confirmed_at", "valid_from")', '@field_validator("confirmed_at")', FIELD),
 ("F9 null taken as omitted", ROUTE,
  "    valid_from: datetime = None  # type: ignore[assignment]",
  "    valid_from: datetime | None = None", FIELD),
 ("F10 the route forgets the date", ROUTE, "valid_from=body.valid_from, ", "", FIELD),
 ("F11 the claim's record time takes the date", PROVENANCE,
  '''                           extracted_by, observed_at, valid_from,
                           recorded_by_account_id)
                    VALUES (:subject_id, :code, CAST(:value AS jsonb),
                            :asserted_by, :observation_id, :source,
                            :extracted_by, clock_timestamp(), :valid_from,
''',
  '''                           extracted_by, observed_at, valid_from, recorded_at,
                           recorded_by_account_id)
                    VALUES (:subject_id, :code, CAST(:value AS jsonb),
                            :asserted_by, :observation_id, :source,
                            :extracted_by, clock_timestamp(), :valid_from,
                            COALESCE(:valid_from, clock_timestamp()),
''', FIELD),

 ("R1 a request created without the check", REQUESTS,
  '    _require_location(session, optional.get("primary_location_id"))\n', "", REFERENCE),
 ("R2 a request changed without the check", REQUESTS,
  '    _require_location(session, changes.get("primary_location_id"))\n', "", REFERENCE),
 ("R3 clearing the location refused", REQUESTS,
  '''    if location_id is None:
        return
    if session.execute(text("SELECT 1 FROM turab.locations''',
  '''    if session.execute(text("SELECT 1 FROM turab.locations''', REFERENCE),
 ("R4 every location refused", REQUESTS,
  '''                       {"l": location_id}).scalar_one_or_none() is None:''',
  '''                       {"l": location_id}).scalar_one_or_none() is not False:''', REFERENCE),
 ("R5 a consent granted without the check", CONSENT,
  '''    require_party(session, party_id)
    _require_evidence(session, evidence_observation_id)
''', '''    require_party(session, party_id)
''', REFERENCE),
 ("R6 the evidence judged before the party", CONSENT,
  '''    require_party(session, party_id)
    _require_evidence(session, evidence_observation_id)
''', '''    _require_evidence(session, evidence_observation_id)
    require_party(session, party_id)
''', REFERENCE),
 ("R7 a consent revoked without the check", CONSENT,
  '''        return current
    _require_evidence(session, evidence_observation_id)
''', '''        return current
''', REFERENCE),
 ("R8 the second revocation judged by its evidence", CONSENT,
  '''    if current["status"] == "REVOKED":
        return current
    _require_evidence(session, evidence_observation_id)
''', '''    _require_evidence(session, evidence_observation_id)
    if current["status"] == "REVOKED":
        return current
''', REFERENCE),
 ("R9 revoking made to need evidence", CONSENT,
  '''        return current
    _require_evidence(session, evidence_observation_id)
''', '''        return current
    _require_evidence(session, evidence_observation_id or uuid.uuid4())
''', REFERENCE),
 ("R10 the id echoed", CONSENT,
  '''        raise UnknownEvidence()


class''', '''        raise ConsentError("EVIDENCE_OBSERVATION_NOT_FOUND", str(observation_id))


class''', REFERENCE),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new, _test in MUTATIONS:
        assert (ROOT / rel).read_text().count(old) == 1, (name, (ROOT / rel).read_text().count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — CORRECTION-012 (F05) and the references that answered 500: which test sees "
        "which weakened check", (FIELD, REFERENCE), MUTATIONS, sys.argv[1:])
