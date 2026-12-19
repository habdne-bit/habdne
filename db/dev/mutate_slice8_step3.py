"""Slice 8 step 3, the REQUEST conversion: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step3.py [T1 T2 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of step 3 (plan §5A.6, §5A.7, §6.2a, Q-C2;
CORRECTION-009; P2's delivery §6), in the file that carries it:
- T1-T12: the route: the contract's verdict, the models, their bounds, the
  checks and their order, the answer to a lead gone at the lock;
- T13-T32: the conversion service, in §5A.6's order: the lead's kind, status
  and party, the grant under its lock, the request, the binding, the
  provenance and its source, the lead marked and audited, the answer;
- T33-T39: exactness: the fingerprint of a body holding a Decimal, the exact
  writer's options, the criterion's jsonb, the provenance's claims and
  observation payload;
- T40: CORRECTION-009's entry.

Not mutated, each with its reason:
- the staff-only second lock of the route: the role gate refuses every role
  the lock refuses, so no call tells either apart; the architecture guard
  (tests/test_architecture.py) holds it;
- `RequestConversionPayload`'s closure: the contract's verdict (T1's judge)
  refuses a payload's unknown key first (`additionalProperties: false`);
  the field-for-field test holds the model's configuration;
- `exclude_unset` on the payload's dump: unset fields are absent or null,
  and the service writes no null, so no call tells them apart.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTE = "src/turab/api/routes/external_leads.py"
SVC = "src/turab/services/lead_workflow.py"
IDEM = "src/turab/services/idempotency.py"
EXACT = "src/turab/exact_json.py"
REQ = "src/turab/services/requests.py"
PROV = "src/turab/services/provenance.py"
CORR = "docs/contract/CONTRACT_CORRECTIONS.yaml"
TESTS = "tests/test_slice8_step3.py"

MUTATIONS = [
 # --- T1-T12: the route ------------------------------------------------------------------
 ("T1 the body not judged by the contract", ROUTE,
  "    _judged(raw)\n    body = validated(ExternalLeadConvert, raw)\n",
  "    body = validated(ExternalLeadConvert, raw)\n"),
 ("T2 a REQUEST payload not validated by its model", ROUTE,
  '    if body.target == "REQUEST":\n        payload = validated(',
  '    if False:\n        payload = validated('),
 ("T3 the payload's errors not located under payload", ROUTE,
  '                            at=("payload",)).model_dump(exclude_unset=True)',
  '                            at=()).model_dump(exclude_unset=True)'),
 ("T4 an unknown key judged not UNKNOWN_FIELD", ROUTE,
  '"type": "extra_forbidden" if what == "not allowed" else "contract",',
  '"type": "contract",'),
 ("T5 the top level open to unknown keys", ROUTE,
  "class ExternalLeadConvert(_Body):", "class ExternalLeadConvert(BaseModel):"),
 ("T6 the maximum budget without its storage bound", ROUTE,
  "    budget_max_dzd: JsonInteger | None = Field(default=None, ge=0, le=BIGINT_MAX)\n"
  "    budget_importance:",
  "    budget_max_dzd: JsonInteger | None = Field(default=None, ge=0)\n"
  "    budget_importance:"),
 ("T7 incoherent budgets passed to the column", ROUTE,
  "        conflict = _budget_conflict(self.budget_target_dzd, self.budget_max_dzd)\n"
  "        if conflict:\n            raise ValueError(conflict)\n        return self\n\n\n#: One",
  "        return self\n\n\n#: One"),
 ("T8 the conversion without its role check", ROUTE,
  "        lambda: command.authorize(CONVERT),\n", ""),
 ("T9 the conversion without its lead check", ROUTE,
  "        lambda: command.authorize_lead_exists(lead_id, CONVERT)))", "))"),
 ("T10 every check evaluated before any answer", "src/turab/api/routes/lead_workflow.py",
  "    for check in checks:\n        decision = check()\n",
  "    for decision in [check() for check in checks]:\n"),
 ("T11 a lead gone at the lock answered 404", ROUTE,
  "                account_id=command.subject.account_id)\n"
  "        except lead_service.LeadNotFound:\n            raise LeadVanished() from None\n",
  "                account_id=command.subject.account_id)\n"
  "        except lead_service.LeadNotFound:\n            raise\n"),
 ("T12 the answer's status the request's", ROUTE,
  '        return 201, {"request_id": str(row["request_id"]), "property_id": None,\n'
  '                     "status": row["status"]}',
  '        return 201, {"request_id": str(row["request_id"]), "property_id": None,\n'
  '                     "status": "RAW"}'),
 # --- T13-T32: the service (§5A.6) -------------------------------------------------------
 ("T13 the lead read without its lock", SVC,
  "                  FROM turab.external_leads WHERE external_lead_id = :l FOR UPDATE\"\"\"),\n"
  "        {\"l\": lead_id}).mappings().first()\n    if lead is None:",
  "                  FROM turab.external_leads WHERE external_lead_id = :l\"\"\"),\n"
  "        {\"l\": lead_id}).mappings().first()\n    if lead is None:"),
 ("T14 a PROPERTY target converted", SVC,
  '    if target != "REQUEST" or lead["lead_kind"] != "REQUEST":',
  '    if lead["lead_kind"] != "REQUEST":'),
 ("T15 a PROPERTY lead converted", SVC,
  '    if target != "REQUEST" or lead["lead_kind"] != "REQUEST":',
  '    if target != "REQUEST":'),
 ("T16 a terminal lead not answered as terminal", SVC,
  '    if lead["status"] in TERMINAL:\n        raise LeadTerminal()\n    if lead["status"] not in',
  '    if lead["status"] not in'),
 ("T17 a lead converted from CONTACTED", SVC,
  'CONVERTIBLE = frozenset({"CONSENTED", "PENDING_INFO"})',
  'CONVERTIBLE = frozenset({"CONSENTED", "PENDING_INFO", "CONTACTED"})'),
 ("T18 a lead converted from PENDING_INFO refused", SVC,
  'CONVERTIBLE = frozenset({"CONSENTED", "PENDING_INFO"})',
  'CONVERTIBLE = frozenset({"CONSENTED"})'),
 ("T19 the body's party not compared with the lead's", SVC,
  '    if lead["party_id"] is None or lead["party_id"] != party_id:\n'
  '        raise ConsentNotCurrent()\n',
  ""),
 ("T20 the grant read without FOR SHARE", SVC,
  "\n                  FROM turab.consent_grants WHERE consent_id = :c FOR SHARE\"\"\"),",
  "\n                  FROM turab.consent_grants WHERE consent_id = :c\"\"\"),"),
 ("T21 a revoked grant accepted", SVC,
  '\n    if (grant is None or grant["status"] != "GRANTED" or grant["revoked_at"] is not None\n',
  '\n    if (grant is None\n'),
 ("T22 a grant of another scope accepted", SVC,
  '\n            or grant["scope"] != "ASSISTED_ENTRY" or grant["party_id"] != party_id):\n'
  '        raise ConsentNotCurrent()\n\n    given',
  '\n            or grant["party_id"] != party_id):\n'
  '        raise ConsentNotCurrent()\n\n    given'),
 ("T23 a grant of another party accepted", SVC,
  '\n            or grant["scope"] != "ASSISTED_ENTRY" or grant["party_id"] != party_id):\n'
  '        raise ConsentNotCurrent()\n\n    given',
  '\n            or grant["scope"] != "ASSISTED_ENTRY"):\n'
  '        raise ConsentNotCurrent()\n\n    given'),
 ("T24 the request self-managed", SVC,
  'management_mode="ASSISTED", claim_status="UNCLAIMED",',
  'management_mode="SELF_MANAGED", claim_status="CLAIMED",'),
 ("T25 the payload's fields not written", SVC,
  "        created_by_account_id=account_id, **given)",
  "        created_by_account_id=account_id, intent=given['intent'],\n"
  "        transaction_intent=given['transaction_intent'])"),
 ("T26 the grant not bound to the request", SVC,
  "    consent_service.bind_consent(\n"
  "        session, consent_id=consent_id, purpose=\"ASSISTED_ENTRY\", resource_type=\"REQUEST\",\n"
  "        resource_id=request_id, bound_by_account_id=account_id)\n",
  ""),
 ("T27 the request's provenance not recorded", SVC,
  "    request_service.record_provenance(\n"
  "        session, request_id=request_id, party_id=party_id, changes=given, previous=None,\n",
  "    given and None and request_service.record_provenance(\n"
  "        session, request_id=request_id, party_id=party_id, changes=given, previous=None,\n"),
 ("T28 the request's provenance without the lead's source", SVC,
  '        source_reference=lead["source_id"])\n    for criterion',
  '        source_reference=None)\n    for criterion'),
 ("T29 the criteria dropped", SVC,
  '    for criterion in payload.get("criteria") or ():',
  '    for criterion in ():'),
 ("T30 the criteria's provenance without the lead's source", SVC,
  '            source_reference=lead["source_id"])\n\n    before = audit_rows',
  '            source_reference=None)\n\n    before = audit_rows'),
 ("T31 the lead's UPDATE not audited", SVC,
  '    _audit_update(session, lead_id, before)\n    return {"request_id": request_id, '
  '"status": "CONVERTED"}',
  '    return {"request_id": request_id, "status": "CONVERTED"}'),
 ("T32 the lead left at its status", SVC,
  "                   SET status = 'CONVERTED', converted_request_id = :r",
  "                   SET converted_request_id = :r"),
 # --- T33-T39: exactness -------------------------------------------------------------------
 ("T33 a Decimal fingerprinted as a string", IDEM,
  "    if exact_json.holds_decimal(payload):", "    if False:"),
 ("T34 every body fingerprinted by the exact writer", IDEM,
  "    if exact_json.holds_decimal(payload):", "    if True:"),
 ("T35 sort_keys ignored", EXACT,
  "        items = sorted(value.items()) if sort_keys else value.items()",
  "        items = value.items()"),
 ("T36 default ignored", EXACT,
  "    elif default is not None:\n        _write(default(value), out, sort_keys, None)\n", ""),
 ("T37 a criterion's value written by json.dumps", REQ,
  '        "value": exact_json.dumps(value, default=str), "unit": unit,',
  '        "value": __import__("json").dumps(value, default=str), "unit": unit,'),
 ("T38 a claim's value written by json.dumps", PROV,
  '                "value": exact_json.dumps(value, default=str),',
  '                "value": __import__("json").dumps(value, default=str),'),
 ("T39 an observation's payload written by json.dumps", PROV,
  '            "payload": exact_json.dumps(payload, default=str),',
  '            "payload": __import__("json").dumps(payload, default=str),'),
 # --- T40: CORRECTION-009's entry ----------------------------------------------------------
 ("T40 CORRECTION-009 without payload required", CORR,
  "    operation_id: postExternalLeadsLeadIdConvert\n    require:\n    - target\n    - payload\n",
  "    operation_id: postExternalLeadsLeadIdConvert\n    require:\n    - target\n"),
]


def _check_anchors() -> None:
    """Each anchor must name ONE site in its file: the runner replaces every
    occurrence, and a second site would weaken two rules under one name. Each
    mutation has its own label. Run before a run, never on import."""
    for name, rel, old, new in MUTATIONS:
        source = (ROOT / rel).read_text()
        assert source.count(old) == 1, (name, source.count(old))
        assert old != new, name
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 8 step 3: which test refuses which weakening of the REQUEST conversion",
        TESTS, MUTATIONS, sys.argv[1:])
