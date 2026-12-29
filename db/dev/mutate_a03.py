"""Red-team A03, a PROPERTY lead converted: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_a03.py [P1 P2 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of `docs/gate/C02_A03_PLAN.md` §4 in the file that carries it.
The gates are shared with the REQUEST conversion, whose own mutations are
`mutate_slice8_step3.py`'s; the ones that matter most to a property are repeated here, so that
A03's tests are shown to refuse them too.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTE = "src/turab/api/routes/external_leads.py"
FLOW = "src/turab/services/lead_workflow.py"
PROPS = "src/turab/services/properties.py"
RELS = "src/turab/services/relations.py"
GRANT = "src/turab/services/consent.py"
TYPES = "src/turab/api/json_types.py"
JUDGE = "src/turab/auth/contract.py"
CORR = "docs/contract/CONTRACT_CORRECTIONS.yaml"
TESTS = "tests/test_a03_property_conversion.py"

MUTATIONS = [
 # --- the gates ------------------------------------------------------------------------------
 ("P1 a REQUEST lead made a property", FLOW,
  '    if target != lead["lead_kind"]:\n',
  '    if target == "REQUEST" and lead["lead_kind"] != "REQUEST":\n'),
 ("P2 a PROPERTY lead made a request", FLOW,
  '    if target != lead["lead_kind"]:\n',
  '    if target == "PROPERTY" and lead["lead_kind"] != "PROPERTY":\n'),
 ("P3 a lead that ended not told apart", FLOW,
  "        raise ConversionNotAvailable()\n    if lead[\"status\"] in TERMINAL:\n",
  "        raise ConversionNotAvailable()\n    if False:\n"),
 ("P4 a property before consent", FLOW,
  '    if lead["status"] not in CONVERTIBLE:\n', "    if False:\n"),
 ("P5 PENDING_INFO refused", FLOW,
  'CONVERTIBLE = frozenset({"CONSENTED", "PENDING_INFO"})',
  'CONVERTIBLE = frozenset({"CONSENTED"})'),
 ("P6 the body's party not compared with the lead's", FLOW,
  '    if lead["party_id"] is None or lead["party_id"] != party_id:\n'
  '        raise ConsentNotCurrent()\n', ""),
 ("P7 the grant not checked", FLOW,
  '    require_current_grant(session, consent_id=consent_id, party_id=party_id,\n'
  '                          scope="ASSISTED_ENTRY")\n\n    make = ', "    make = "),
 ("P8 a grant of another scope accepted", GRANT, 'or grant["scope"] != scope or', "or"),
 ("P9 a grant of another party accepted", GRANT,
  ' or grant["party_id"] != party_id):\n        raise ConsentNotCurrent',
  "):\n        raise ConsentNotCurrent"),
 ("P10 the lead read without its lock", FLOW,
  "                  FROM turab.external_leads WHERE external_lead_id = :l FOR UPDATE\"\"\"),\n"
  "        {\"l\": lead_id}).mappings().first()\n    if lead is None:",
  "                  FROM turab.external_leads WHERE external_lead_id = :l\"\"\"),\n"
  "        {\"l\": lead_id}).mappings().first()\n    if lead is None:"),
 ("P11 the role not checked", ROUTE,
  "        lambda: command.authorize(CONVERT),\n"
  "        lambda: command.authorize_staff_only(CONVERT, \"converting a lead is a staff action\"),\n",
  ""),
 # --- the property -----------------------------------------------------------------------------
 ("P12 the property self-managed", FLOW,
  'management_mode="ASSISTED", claim_status="UNCLAIMED"',
  'management_mode="SELF_MANAGED", claim_status="CLAIMED"'),
 ("P13 the property entered by nobody", FLOW,
  "        created_by_account_id=account_id, source_reference=source_id, **given)",
  "        created_by_account_id=None, recorded_by_account_id=account_id,\n"
  "        source_reference=source_id, **given)"),
 ("P14 what the operator gave beyond the two required dropped", FLOW,
  'source_reference=source_id, **given)["property_id"]',
  'source_reference=source_id,\n        property_type=given["property_type"],\n'
  '        supply_mode=given["supply_mode"])["property_id"]'),
 ("P15 the relation inferred", FLOW,
  'relation_code = given.pop("relation_code")',
  'relation_code = given.pop("relation_code") and "OWNER_DECLARED"'),
 ("P16 the grant not bound", FLOW,
  "    consent_service.bind_consent(\n"
  "        session, consent_id=consent_id, purpose=\"ASSISTED_ENTRY\", resource_type=target,\n"
  "        resource_id=made, bound_by_account_id=account_id)\n", ""),
 ("P17 the binding made by nobody", FLOW,
  "resource_id=made, bound_by_account_id=account_id)", "resource_id=made)"),
 # --- the lineage --------------------------------------------------------------------------------
 ("P18 the property's provenance without the lead's source", PROPS,
  "        channel=channel,\n        source_reference=source_reference,\n    )\n"
  "    return _row(session, property_id)",
  "        channel=channel,\n    )\n    return _row(session, property_id)"),
 ("P19 the relation's provenance without the lead's source", RELS,
  "        source_reference=source_reference,\n        note=note,", "        note=note,"),
 # --- the lead --------------------------------------------------------------------------------------
 ("P20 the lead does not name the property", FLOW,
  "converted_property_id = :property_id", "converted_property_id = NULL"),
 ("P21 the lead left at its status", FLOW,
  "                   SET status = 'CONVERTED', converted_request_id = :request_id",
  "                   SET converted_request_id = :request_id"),
 ("P22 the lead's change not audited", FLOW,
  '    _audit_update(session, lead_id, before)\n    return {**produced, "status": "CONVERTED"}',
  '    return {**produced, "status": "CONVERTED"}'),
 # --- the payload ------------------------------------------------------------------------------------
 ("P23 the relation optional in the contract", CORR,
  "            - property_type\n            - supply_mode\n            - relation_code\n",
  "            - property_type\n            - supply_mode\n"),
 ("P24 the payload open in the contract", CORR,
  "            additionalProperties: false\n            required:\n            - property_type\n",
  "            required:\n            - property_type\n"),
 ("P25 the relation optional in the model", ROUTE,
  "    relation_code: str = Field(pattern=RELATION_CODE_PATTERN)",
  '    relation_code: str = Field(default="OTHER", pattern=RELATION_CODE_PATTERN)'),
 ("P26 an area not checked for its column", TYPES,
  "ExactPositiveArea = Annotated[int | Decimal, PlainValidator(_exact_positive_area)]",
  "ExactPositiveArea = Annotated[Any, PlainValidator(lambda value: value)]"),
 ("P27 an area read as a float", TYPES,
  '        raise ValueError("must be a JSON number")\n    return _positive_area(value)\n',
  '        raise ValueError("must be a JSON number")\n    return _positive_area(float(value))\n'),
 ("P28 exclusiveMinimum read as minimum", JUDGE,
  '            and value <= schema["exclusiveMinimum"]:',
  '            and value < schema["exclusiveMinimum"]:'),
 # --- the Call Brief -----------------------------------------------------------------------------------
 ("P29 the brief silent on what a property needs", FLOW,
  "        missing += PROPERTY_PAYLOAD_REQUIRED\n", "        pass\n"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site in its file; each mutation has its own label."""
    for name, rel, old, new in MUTATIONS:
        source = (ROOT / rel).read_text()
        assert source.count(old) == 1, (name, source.count(old))
        assert old != new, name
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB - red-team A03: which test refuses which weakening of the property's entry",
        TESTS, MUTATIONS, sys.argv[1:])
