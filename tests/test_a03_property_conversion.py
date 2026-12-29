"""Red-team A03: "Operator can create assisted request/property after consent without creating
fake accounts". Here, the property.

Ref: `docs/gate/C02_A03_PLAN.md` §4 and step 2; CORRECTION-009 as amended
(`docs/contract/CORRECTION-009-A-property-payload.md`); decision G3-10 Q-2 and Q-4 (c); the
Slice 8 plan §5A.6, whose gates the REQUEST conversion already has.

HTTP tests commit to the shared test database: each builds its own lead, party and grant. The
snapshots compare every table of the schema.
"""
from __future__ import annotations

import decimal
import pathlib
import threading
import uuid

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_slice3_public import PUB, _location
from tests.test_slice4_step7 import _all, _exec, _one
from tests.test_slice4_step7 import _request as _search_request
from tests.test_slice4_step7 import _run as _match
from tests.test_slice8_step2 import _grant, _party
from tests.test_slice8_step3 import _convert, _convert_raw, _lead_row, _ready
from tests.test_slice8_step4 import _key_count, _snapshot, _wait_for_a_lock_wait
from tests.test_slice8_step5 import _attempt, _capture, _move
from turab.auth import contract as C
from turab.auth.audit import AccessAuditor, RecordingAuditSink

CONVERT = "postExternalLeadsLeadIdConvert"
D = decimal.Decimal
MINIMAL = {"property_type": "LAND", "supply_mode": "PRIVATE", "relation_code": "OWNER_DECLARED"}
CODES = ("OWNER_DECLARED", "BROKER", "AGENCY", "DEVELOPER", "OCCUPANT", "CONTACT_PERSON", "OTHER")
#: What the conversion changes, and nothing else: no offer, no account.
CONVERSION_TABLES = {"properties", "party_property_relations", "resource_consent_bindings",
                     "observations", "claims", "external_leads", "audit_log",
                     "idempotency_records"}


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture
def client(app_engine, sink):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(sink))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


# --- helpers ----------------------------------------------------------------------------------

def _body(party, consent, payload=None, target="PROPERTY"):
    return {"party_id": str(party), "consent_id": str(consent), "target": target,
            "payload": dict(MINIMAL) if payload is None else payload}


def _lead(engine, status="CONSENTED", kind="PROPERTY"):
    return _ready(engine, status, kind=kind)


def _ok(response):
    assert response.status_code == 201, response.text
    return response.json()


def _refused(engine, call, status, code):
    """The refusal; every table as it was; the key free."""
    key, before = str(uuid.uuid4()), _snapshot(engine)
    response = call(key)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
    assert _snapshot(engine) == before, "a refusal writes nothing"
    assert _key_count(engine, key) == 0, "a refusal consumes no key"
    return response.json()


def _property(engine, prop):
    [row] = _all(engine, """
        SELECT property_type::text AS type, supply_mode::text AS supply,
               management_mode::text AS mode, claim_status::text AS claim,
               current_availability::text AS availability, land_area_m2, built_area_m2,
               local_location_detail AS detail, canonical_location_id AS location,
               created_by_account_id AS by
          FROM turab.properties WHERE property_id = :p""", p=prop)
    return row


def _changed(before, after):
    return {t for t in before if before[t] != after[t]}


def _judge(payload):
    return C.body_violations(C.effective_request_body(CONVERT),
                             _body(uuid.UUID(int=1), uuid.UUID(int=2), payload),
                             C.load_contract())


# --- A03: after consent, and with no account ---------------------------------------------------

@pytest.mark.parametrize("status", ["CONSENTED", "PENDING_INFO"])
def test_a_property_is_entered_after_consent_and_no_account_is_made(client, engine, ids, status):
    """The whole path over HTTP: a post seen, its author reached, their consent, the property."""
    party = _party(engine)
    consent = _grant(engine, party)
    lead = _capture(client, ids, source_kind="FACEBOOK_POST",
                    lead_kind="PROPERTY")["external_lead_id"]
    assert _attempt(client, ids, lead, "LEAD_REACHED") == "CONTACTED"
    _move(client, ids, lead, {"to": "CONSENTED", "party_id": str(party),
                              "consent_id": str(consent)})
    if status == "PENDING_INFO":
        _move(client, ids, lead, {"to": "PENDING_INFO"})
    location = _location(engine)
    before = _snapshot(engine)
    answer = _ok(_convert(client, lead, _body(party, consent, {
        **MINIMAL, "canonical_location_id": str(location), "land_area_m2": 250,
        "local_location_detail": "behind the school", "current_availability": "AVAILABLE"}),
        ids.ACC_OPERATOR))
    assert (answer["request_id"], answer["status"]) == (None, "CONVERTED")
    prop = uuid.UUID(answer["property_id"])
    assert _property(engine, prop) == {
        "type": "LAND", "supply": "PRIVATE", "mode": "ASSISTED", "claim": "UNCLAIMED",
        "availability": "AVAILABLE", "land_area_m2": D("250.00"), "built_area_m2": None,
        "detail": "behind the school", "location": location, "by": ids.ACC_OPERATOR}
    after = _snapshot(engine)
    assert _changed(before, after) == CONVERSION_TABLES
    for table in ("user_accounts", "user_account_roles", "contact_points", "parties",
                  "property_offers", "requests"):
        assert before[table] == after[table], table
    assert _lead_row(engine, lead) == {"status": "CONVERTED", "party_id": party,
                                       "converted_request_id": None,
                                       "converted_property_id": prop}
    assert _one(engine, "SELECT count(*) FROM turab.user_accounts WHERE party_id = :p",
                p=party) == 0


def test_the_grant_is_bound_to_the_property_for_assisted_entry_only(client, engine, ids):
    lead, party, consent, _ = _lead(engine)
    prop = _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))["property_id"]
    assert _all(engine, """
        SELECT consent_id, purpose::text AS purpose, property_id::text AS property, request_id,
               offer_id, bound_by_account_id AS by, revoked_at
          FROM turab.resource_consent_bindings WHERE consent_id = :c""", c=consent) == [
        {"consent_id": consent, "purpose": "ASSISTED_ENTRY", "property": prop,
         "request_id": None, "offer_id": None, "by": ids.ACC_OPERATOR, "revoked_at": None}]


# --- the relation is stated, never inferred (G3-10 Q-2 (b); QA-2 (a)) ------------------------------

@pytest.mark.parametrize("code", CODES)
def test_the_relation_is_the_one_the_operator_stated(client, engine, ids, code):
    lead, party, consent, _ = _lead(engine)
    prop = _ok(_convert(client, lead, _body(party, consent, {**MINIMAL, "relation_code": code}),
                        ids.ACC_OPERATOR))["property_id"]
    assert _all(engine, """
        SELECT party_id, relation_code, verification_level::text AS verification,
               valid_to
          FROM turab.party_property_relations WHERE property_id = :p""", p=prop) == [
        {"party_id": party, "relation_code": code, "verification": "DECLARED",
         "valid_to": None}]


# --- lineage (G3-10 Q-4 (c)) ------------------------------------------------------------------------

def test_every_provenance_row_carries_the_leads_source(client, engine, ids):
    lead, party, consent, source = _lead(engine)
    prop = _ok(_convert(client, lead, _body(party, consent, {
        **MINIMAL, "local_location_detail": "", "built_area_m2": 80}),
        ids.ACC_OPERATOR))["property_id"]
    claims = _all(engine, """
        SELECT c.attribute_code AS code, c.source_id, c.extracted_by, o.source_id AS observed,
               o.party_id
          FROM turab.claims c JOIN turab.observations o USING (observation_id)
         WHERE c.property_id = :p ORDER BY 1""", p=prop)
    assert [c["code"] for c in claims] == [
        "built_area_m2", "claim_status", "local_location_detail", "management_mode",
        "party_property_relation", "property_type", "supply_mode"]
    assert {(c["source_id"], c["observed"]) for c in claims} == {(source, source)}
    assert {c["extracted_by"] for c in claims} == {"STAFF_RECORDED"}
    assert {c["party_id"] for c in claims if c["code"] == "party_property_relation"} == {party}


def test_a_property_and_a_relation_made_by_hand_still_name_no_source(client, engine, ids):
    """`source_reference` is optional: the two other callers pass none."""
    made = client.post("/properties", headers={
        "Authorization": f"Bearer {ids.ACC_OPERATOR}", "Idempotency-Key": str(uuid.uuid4())},
        json={"property_type": "LAND", "supply_mode": "PRIVATE", "management_mode": "ASSISTED",
              "claim_status": "UNCLAIMED"})
    prop = _ok(made)["property_id"]
    related = client.post(f"/properties/{prop}/relations", headers={
        "Authorization": f"Bearer {ids.ACC_OPERATOR}", "Idempotency-Key": str(uuid.uuid4())},
        json={"party_id": str(_party(engine)), "relation_code": "BROKER"})
    assert related.status_code == 201, related.text
    assert {r["source_id"] for r in _all(
        engine, "SELECT source_id FROM turab.claims WHERE property_id = :p", p=prop)} == {None}


def test_the_command_is_audited_with_the_produced_property(client, engine, ids):
    lead, party, consent, _ = _lead(engine)
    prop = _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))["property_id"]
    assert _all(engine, """
        SELECT old_row->>'status' AS old, new_row->>'status' AS new,
               new_row->>'converted_property_id' AS produced, actor_account_id AS by,
               context->>'operation' AS op
          FROM turab.audit_log WHERE entity_table = 'external_leads' AND entity_id = :l
           AND action = 'UPDATE'""", l=lead) == [
        {"old": "CONSENTED", "new": "CONVERTED", "produced": prop, "by": ids.ACC_OPERATOR,
         "op": CONVERT}]
    assert _all(engine, """
        SELECT actor_account_id AS by, context->>'operation' AS op FROM turab.audit_log
         WHERE entity_table = 'properties' AND entity_id = :p AND action = 'INSERT'""",
        p=prop) == [{"by": ids.ACC_OPERATOR, "op": CONVERT}]


# --- entered, not published and not matched ----------------------------------------------------------

def test_a_converted_property_is_neither_listed_nor_matched(client, engine, ids):
    """`PUBLIC` and `AVAILABLE` as stated: listing and matching need an ACTIVE offer, and
    listing its own consent. An ASSISTED_ENTRY grant is neither."""
    lead, party, consent, _ = _lead(engine)
    location = _location(engine)
    prop = _ok(_convert(client, lead, _body(party, consent, {
        **MINIMAL, "supply_mode": "PUBLIC", "current_availability": "AVAILABLE",
        "canonical_location_id": str(location)}), ids.ACC_OPERATOR))["property_id"]
    assert _property(engine, prop)["supply"] == "PUBLIC"
    listed = client.get(PUB, params={"location_id": str(location)})
    assert (listed.status_code, listed.json()) == (200, [])
    ran = _match(client, ids, _search_request(engine, ids), [prop])
    assert ran.status_code == 201, ran.text
    assert ran.json()["matches"] == []
    assert _one(engine, "SELECT count(*) FROM turab.match_candidates WHERE property_id = :p",
                p=prop) == 0


# --- the gates, as the REQUEST conversion's -------------------------------------------------------------

@pytest.mark.parametrize("status, code", [
    ("DISCOVERED", "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED"),
    ("CONTACT_ATTEMPTED", "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED"),
    ("UNREACHABLE", "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED"),
    ("CONTACTED", "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED"),
    ("CONSENT_PENDING", "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED"),
    ("DECLINED", "EXTERNAL_LEAD_TERMINAL"), ("CLOSED", "EXTERNAL_LEAD_TERMINAL")])
def test_no_property_before_consent_nor_after_the_end(client, engine, ids, status, code):
    lead, party, consent, _ = _lead(engine, status)
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent),
                                        ids.ACC_OPERATOR, k), 409, code)


def test_a_converted_lead_is_not_converted_again(client, engine, ids):
    lead, party, consent, _ = _lead(engine)
    _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent),
                                        ids.ACC_OPERATOR, k), 409, "EXTERNAL_LEAD_TERMINAL")


@pytest.mark.parametrize("case", ["no such grant", "revoked", "another scope",
                                  "another party's grant", "the body names another party"])
def test_without_the_partys_current_grant_no_property_is_entered(client, engine, ids, case):
    lead, party, _, _ = _lead(engine)
    other = _party(engine)
    body = {
        "no such grant": lambda: _body(party, uuid.uuid4()),
        "revoked": lambda: _body(party, _grant(engine, party, status="REVOKED", revoked=True)),
        "another scope": lambda: _body(party, _grant(engine, party,
                                                     scope="PUBLIC_LISTING_ALLOWED")),
        "another party's grant": lambda: _body(party, _grant(engine, other)),
        "the body names another party": lambda: _body(other, _grant(engine, other)),
    }[case]()
    _refused(engine, lambda k: _convert(client, lead, body, ids.ACC_OPERATOR, k),
             409, "CONSENT_NOT_CURRENT")


@pytest.mark.parametrize("kind, target, payload", [
    ("PROPERTY", "REQUEST", {"intent": "EXPLORING", "transaction_intent": "BUY"}),
    ("REQUEST", "PROPERTY", MINIMAL)])
def test_a_lead_is_converted_to_its_own_kind_only(client, engine, ids, kind, target, payload):
    lead, party, consent, _ = _lead(engine, kind=kind)
    problem = _refused(engine, lambda k: _convert(
        client, lead, _body(party, consent, payload, target), ids.ACC_OPERATOR, k),
        409, "EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE")
    assert "own kind" in problem["detail"]


@pytest.mark.parametrize("account", ["ACC_AMINA", "ACC_REVIEWER"])
def test_a_customer_or_a_reviewer_enters_no_property(client, engine, ids, account):
    lead, party, consent, _ = _lead(engine)
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent),
                                        getattr(ids, account), k), 403, "ROLE_NOT_PERMITTED")


# --- one transaction -------------------------------------------------------------------------------------

def test_an_unknown_location_leaves_nothing_behind(client, engine, ids):
    lead, party, consent, _ = _lead(engine)
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent, {
        **MINIMAL, "canonical_location_id": str(uuid.uuid4())}), ids.ACC_OPERATOR, k),
        422, "VALIDATION_FAILED")


def test_the_key_replays_and_refuses_another_body(client, engine, ids):
    lead, party, consent, _ = _lead(engine)
    key = str(uuid.uuid4())
    first = _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR, key))
    before = _snapshot(engine)
    assert _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR, key)) == first
    other = _convert(client, lead, _body(party, consent, {**MINIMAL, "relation_code": "BROKER"}),
                     ids.ACC_OPERATOR, key)
    assert (other.status_code, other.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _snapshot(engine) == before


def _while(engine, locked, params, call):
    """`call`'s response, made while another transaction holds what `locked` took."""
    got = {}
    with engine.connect() as holder:
        holder.execute(text(locked), params)
        worker = threading.Thread(target=lambda: got.update(response=call()))
        worker.start()
        _wait_for_a_lock_wait(engine)
        holder.commit()
    worker.join(15)
    return got["response"]


def test_a_conversion_under_way_is_waited_for_and_only_one_property_is_made(client, engine, ids):
    lead, party, consent, _ = _lead(engine)
    before = _one(engine, "SELECT count(*) FROM turab.properties")
    response = _while(engine, "UPDATE turab.external_leads SET status = 'PENDING_INFO' "
                              "WHERE external_lead_id = :l", {"l": lead},
                      lambda: _convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))
    _ok(response)
    second = _convert(client, lead, _body(party, consent), ids.ACC_OPERATOR)
    assert (second.status_code, second.json()["code"]) == (409, "EXTERNAL_LEAD_TERMINAL")
    assert _one(engine, "SELECT count(*) FROM turab.properties") == before + 1


def test_two_conversions_at_once_make_one_property(client, engine, ids):
    """Two threads, two keys: the lead's lock orders them, and the second finds it converted."""
    lead, party, consent, _ = _lead(engine)
    before = _one(engine, "SELECT count(*) FROM turab.properties")
    start, got = threading.Barrier(2), []

    def one():
        start.wait(10)
        got.append(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))

    workers = [threading.Thread(target=one) for _ in range(2)]
    [w.start() for w in workers]
    [w.join(30) for w in workers]
    assert sorted(r.status_code for r in got) == [201, 409]
    assert _one(engine, "SELECT count(*) FROM turab.properties") == before + 1


def test_a_revocation_under_way_is_waited_for_and_seen(client, engine, ids):
    lead, party, consent, _ = _lead(engine)
    response = _while(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', "
                              "revoked_at = now() WHERE consent_id = :c", {"c": consent},
                      lambda: _convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))
    assert (response.status_code, response.json()["code"]) == (409, "CONSENT_NOT_CURRENT")
    assert _lead_row(engine, lead)["converted_property_id"] is None


# --- the payload (CORRECTION-009 as amended) -----------------------------------------------------------------

def test_the_payload_is_the_frozen_property_without_what_the_server_sets():
    """Each field equal to the frozen `PropertyCreate`'s; the relation's codes are the
    schema's seven."""
    frozen = C.load_contract()["components"]["schemas"]["PropertyCreate"]
    [entry] = [e for e in yaml.safe_load(C.CORRECTIONS_PATH.read_text(encoding="utf-8"))
               ["request_body_narrowings"] if e["id"] == "CORRECTION-009"]
    [branch] = [b for b in entry["add_all_of"]
                if b["if"]["properties"]["target"]["const"] == "PROPERTY"]
    payload = branch["then"]["properties"]["payload"]
    declared = dict(payload["properties"])
    assert declared.pop("relation_code") == {"type": "string", "enum": list(CODES)}
    assert declared == {k: v for k, v in frozen["properties"].items()
                        if k not in ("management_mode", "claim_status")}
    assert payload["additionalProperties"] is False
    assert sorted(payload["required"]) == ["property_type", "relation_code", "supply_mode"]


def test_the_payload_model_is_property_create_without_the_two_fields():
    """The areas apart: this body's numbers are exact, and their type says so."""
    from turab.api.routes.external_leads import PropertyConversionPayload
    from turab.api.routes.properties import PropertyCreate

    create = {n: f for n, f in PropertyCreate.model_fields.items()
              if n not in ("management_mode", "claim_status")}
    payload = PropertyConversionPayload.model_fields
    assert set(payload) == set(create) | {"relation_code"}
    assert payload["relation_code"].is_required()
    for name in set(create) - {"land_area_m2", "built_area_m2"}:
        assert (payload[name].annotation, repr(payload[name].metadata), payload[name].default,
                payload[name].is_required()) == (
            create[name].annotation, repr(create[name].metadata), create[name].default,
            create[name].is_required()), name
    assert PropertyConversionPayload.model_config.get("extra") == "forbid"


@pytest.mark.parametrize("change, field", [
    ({"relation_code": ...}, "relation_code"), ({"property_type": ...}, "property_type"),
    ({"supply_mode": ...}, "supply_mode"), ({"relation_code": "OWNER"}, "relation_code"),
    ({"property_type": "CASTLE"}, "property_type"), ({"supply_mode": None}, "supply_mode"),
    ({"management_mode": "ASSISTED"}, "management_mode"),
    ({"claim_status": "UNCLAIMED"}, "claim_status"), ({"party_id": "x"}, "party_id"),
    ({"land_area_m2": 0}, "land_area_m2"), ({"built_area_m2": -1}, "built_area_m2"),
    ({"land_area_m2": "250"}, "land_area_m2"), ({"land_area_m2": True}, "land_area_m2"),
    ({"land_area_m2": None}, "land_area_m2"),
    ({"canonical_location_id": "here"}, "canonical_location_id"),
    ({"current_availability": "SOLD"}, "current_availability"),
    ({"local_location_detail": None}, "local_location_detail")])
def test_a_payload_outside_the_contract_is_422(client, engine, ids, change, field):
    lead, party, consent, _ = _lead(engine)
    payload = {k: v for k, v in {**MINIMAL, **change}.items() if v is not ...}
    assert len(_judge(payload)) == 1, "the contract itself refuses it, for one reason"
    problem = _refused(engine, lambda k: _convert(client, lead, _body(party, consent, payload),
                                                  ids.ACC_OPERATOR, k), 422, "VALIDATION_FAILED")
    assert [e["field"] for e in problem["field_errors"]] == [f"payload.{field}"]


# --- an area, exact ----------------------------------------------------------------------------------------

def _raw(party, consent, area):
    return (f'{{"party_id": "{party}", "consent_id": "{consent}", "target": "PROPERTY", '
            f'"payload": {{"property_type": "LAND", "supply_mode": "PRIVATE", '
            f'"relation_code": "OWNER_DECLARED", "land_area_m2": {area}}}}}').encode()


@pytest.mark.parametrize("sent, stored", [
    ("250", "250.00"), ("250.0", "250.00"), ("120.55", "120.55"), ("0.005", "0.01"),
    ("9999999999.994", "9999999999.99"), ("1.00499999999999999999", "1.00"), ("1.2E+2", "120.00")])
def test_an_area_is_stored_as_the_column_rounds_what_was_sent(client, engine, ids, sent, stored):
    """`1.00499999999999999999` is where a float would differ: it is read as 1.005, so 1.01."""
    lead, party, consent, _ = _lead(engine)
    prop = _ok(_convert_raw(client, lead, _raw(party, consent, sent),
                            ids.ACC_OPERATOR))["property_id"]
    assert str(_property(engine, prop)["land_area_m2"]) == stored
    claimed = _one(engine, "SELECT claimed_value::text FROM turab.claims WHERE property_id = :p "
                           "AND attribute_code = 'land_area_m2'", p=prop)
    assert D(claimed) == D(sent), "the claim holds what was sent"


@pytest.mark.parametrize("sent", ["0.004", "9999999999.995", "1e400", "1e-400", "1" + "0" * 30])
def test_an_area_the_column_cannot_hold_is_422(client, engine, ids, sent):
    """The contract admits each (it states no maximum, and 0.004 is above 0); the column does
    not: it rounds to two places before it checks (`json_types`, F-3)."""
    assert _judge({**MINIMAL, "land_area_m2": D(sent)}) == []
    lead, party, consent, _ = _lead(engine)
    _refused(engine, lambda k: _convert_raw(client, lead, _raw(party, consent, sent),
                                            ids.ACC_OPERATOR, k), 422, "VALIDATION_FAILED")


# --- the Call Brief (Delta §3.3 as re-bound) ------------------------------------------------------------------

def test_the_brief_names_what_a_property_conversion_needs(client, engine, ids):
    lead, *_ = _lead(engine)
    brief = client.get(f"/external-leads/{lead}/call-brief",
                       headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"}).json()
    assert [m for m in brief["missing"] if m.startswith("payload.")] == [
        "payload.property_type", "payload.supply_mode", "payload.relation_code"]
    assert brief["permission_needed"] == []


# --- Slice 8's mandatory test 1 is not weakened ---------------------------------------------------------------

def test_only_the_conversion_enters_a_property_from_a_lead():
    """One service writes `converted_property_id`; capture and the status command do not."""
    root = pathlib.Path(__file__).resolve().parents[1] / "src" / "turab"
    writers = {p.relative_to(root).as_posix() for p in root.rglob("*.py")
               if "converted_property_id = " in p.read_text(encoding="utf-8")}
    assert writers == {"services/lead_workflow.py"}
