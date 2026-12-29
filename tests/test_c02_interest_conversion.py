"""Red-team C02: an interest becomes a request by an explicit action only.

"Creating INTEREST does not create REQUEST. Conversion requires explicit user action and
results in a new or linked Request command."

Ref: `docs/gate/C02_A03_PLAN.md` §3; the Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_C02_interest_conversion.md`), whose rule each test names.

HTTP tests commit to the shared test database: each builds its own world and party. The
snapshots compare every table of the schema.
"""
from __future__ import annotations

import hashlib
import pathlib
import threading
import uuid

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_slice3_public import _listed_world
from tests.test_slice4_step7 import _all, _exec, _one
from tests.test_slice8_step2 import _grant, _party, _request_row
from tests.test_slice8_step4 import _key_count, _snapshot, _wait_for_a_lock_wait, _without_trace
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
OPERATION = "postInterestsInterestIdConvertToRequest"
PATH = "/interests/{interest_id}/convert-to-request"
MINIMAL = {"intent": "EXPLORING", "transaction_intent": "BUY"}
#: What making a new request changes, and nothing else (rule 8).
CREATED_TABLES = {"requests", "observations", "claims", "interests", "audit_log",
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

def _express(client, ids, party, prop, account=None):
    r = client.post("/interests", json={"party_id": str(party), "property_id": str(prop)},
                    headers=_headers(account or ids.ACC_OPERATOR))
    assert r.status_code == 201, r.text
    return r.json()["interest_id"]


def _headers(account, key=None):
    headers = {"Idempotency-Key": key or str(uuid.uuid4())}
    if account is not None:
        headers["Authorization"] = f"Bearer {account}"
    return headers


def _convert(client, account, interest, body, key=None):
    return client.post(PATH.format(interest_id=interest), json=body,
                       headers=_headers(account, key))


def _amina(client, engine, ids):
    """Amina's own ACTIVE interest in a property listed for this test."""
    _, prop, *_ = _listed_world(engine, ids)
    return _express(client, ids, ids.AMINA, prop, ids.ACC_AMINA)


def _assisted(client, engine, ids):
    """(party, interest, grant) of a person with no account."""
    _, prop, *_ = _listed_world(engine, ids)
    party = _party(engine)
    return party, _express(client, ids, party, prop), _grant(engine, party)


def _interest(engine, interest):
    [row] = _all(engine, """SELECT status::text AS status, converted_request_id::text AS request
                              FROM turab.interests WHERE interest_id = :i""", i=interest)
    return row


def _request(engine, request):
    [row] = _all(engine, """
        SELECT party_id, status::text AS status, management_mode::text AS mode,
               claim_status::text AS claim, version, created_by_account_id AS by
          FROM turab.requests WHERE request_id = :r""", r=request)
    return row


def _bindings(engine, request):
    return _all(engine, """
        SELECT consent_id, purpose::text AS purpose, revoked_at IS NULL AS in_force
          FROM turab.resource_consent_bindings WHERE request_id = :r""", r=request)


def _ok(response):
    assert response.status_code == 200, response.text
    return response.json()


def _refused(engine, call, status, code):
    """The refusal; every table as it was; the key free."""
    key, before = str(uuid.uuid4()), _snapshot(engine)
    response = call(key)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
    assert _snapshot(engine) == before, "a refusal writes nothing"
    assert _key_count(engine, key) == 0, "a refusal consumes no key"
    return response.json()


def _changed(before, after):
    return {t for t in before if before[t] != after[t]}


# --- the operation, as approved ------------------------------------------------------------------

def test_the_addendum_is_bound_to_the_approved_delta_and_served(client):
    doc = yaml.safe_load((ROOT / "docs/contract/addenda/ADD-C02_interest_conversion.yaml")
                         .read_text(encoding="utf-8"))
    delta = ROOT / doc["addendum"]["delta_document"]
    assert hashlib.sha256(delta.read_bytes()).hexdigest() == doc["addendum"]["delta_sha256"]
    declared = doc["paths"][PATH]["post"]
    served = client.app.openapi()["paths"][PATH]
    assert set(served) == {"post"}
    assert served["post"]["operationId"] == declared["operationId"] == OPERATION
    assert "200" in served["post"]["responses"]
    assert declared["x-roles"] == ["CUSTOMER", "ADMIN", "OPERATOR"]


def test_the_new_request_is_the_frozen_request_without_what_the_server_sets():
    """Delta §1: `RequestCreate` less three fields, in the addendum and in the route."""
    from turab.api.routes.external_leads import RequestConversionPayload
    from turab.auth.contract import load_contract

    doc = yaml.safe_load((ROOT / "docs/contract/addenda/ADD-C02_interest_conversion.yaml")
                         .read_text(encoding="utf-8"))
    given = doc["components"]["schemas"]["InterestRequestInput"]
    frozen = load_contract()["components"]["schemas"]["RequestCreate"]
    server = {"party_id", "management_mode", "claim_status"}
    assert given["properties"] == {k: v for k, v in frozen["properties"].items()
                                   if k not in server}
    assert set(given["required"]) == set(frozen["required"]) - server
    assert given["additionalProperties"] is False
    assert set(RequestConversionPayload.model_fields) == set(given["properties"])


# --- C02, clause by clause -----------------------------------------------------------------------

def test_expressing_an_interest_still_makes_no_request(client, engine, ids):
    """Clause 1. The interest stays ACTIVE with no request until it is converted."""
    before = _one(engine, "SELECT count(*) FROM turab.requests")
    interest = _amina(client, engine, ids)
    assert _one(engine, "SELECT count(*) FROM turab.requests") == before
    assert _interest(engine, interest) == {"status": "ACTIVE", "request": None}


def test_a_customer_converts_their_interest_to_a_new_request(client, engine, ids):
    """Clauses 2 and 3, "new"; rules 1, 4 and 8."""
    interest = _amina(client, engine, ids)
    before = _snapshot(engine)
    body = _ok(_convert(client, ids.ACC_AMINA, interest, {"request": {
        **MINIMAL, "budget_max_dzd": 9007199254740993}}))
    assert _changed(before, _snapshot(engine)) == CREATED_TABLES
    assert body == {"interest_id": interest, "status": "CONVERTED_TO_REQUEST",
                    "request_id": body["request_id"], "outcome": "CREATED"}
    assert _interest(engine, interest) == {"status": "CONVERTED_TO_REQUEST",
                                           "request": body["request_id"]}
    assert _request(engine, body["request_id"]) == {
        "party_id": ids.AMINA, "status": "RAW", "mode": "SELF_MANAGED", "claim": "CLAIMED",
        "version": 1, "by": ids.ACC_AMINA}
    # Exactly what was sent: nothing of the property (rule 1).
    [row] = _all(engine, """
        SELECT desired_property_type, primary_location_id, budget_target_dzd, budget_max_dzd
          FROM turab.requests WHERE request_id = :r""", r=body["request_id"])
    assert row == {"desired_property_type": None, "primary_location_id": None,
                   "budget_target_dzd": None, "budget_max_dzd": 9007199254740993}
    claims = _all(engine, """
        SELECT c.attribute_code AS code, o.payload->>'channel' AS channel, c.asserted_by_party_id AS by
          FROM turab.claims c JOIN turab.observations o USING (observation_id)
         WHERE c.request_id = :r""", r=body["request_id"])
    assert {c["code"] for c in claims} == {"intent", "transaction_intent", "budget_max_dzd"}
    assert {(c["channel"], c["by"]) for c in claims} == {("SELF_SERVICE", ids.AMINA)}


def test_the_new_request_carries_its_criteria(client, engine, ids):
    interest = _amina(client, engine, ids)
    body = _ok(_convert(client, ids.ACC_AMINA, interest, {"request": {
        **MINIMAL, "criteria": [{"criterion_code": "ROOMS_MIN", "importance": "REQUIRED",
                                 "operator": "GTE", "value": 3}]}}))
    assert _all(engine, """SELECT criterion_code AS code, value FROM turab.request_criteria
                            WHERE request_id = :r""", r=body["request_id"]) == [
        {"code": "ROOMS_MIN", "value": 3}]


def test_a_customer_links_their_interest_to_a_request_they_have(client, engine, ids):
    """Clause 3, "linked"; rule 5: no request is made, and the one linked does not change."""
    request = _one(engine, """
        INSERT INTO turab.requests (party_id, transaction_intent, status, management_mode,
                                    claim_status)
        VALUES (:p, 'BUY', 'ACTIVE', 'SELF_MANAGED', 'CLAIMED') RETURNING request_id""",
                   p=ids.AMINA)
    interest = _amina(client, engine, ids)
    before = _snapshot(engine)
    body = _ok(_convert(client, ids.ACC_AMINA, interest, {"request_id": str(request)}))
    assert body == {"interest_id": interest, "status": "CONVERTED_TO_REQUEST",
                    "request_id": str(request), "outcome": "LINKED"}
    assert _changed(before, _snapshot(engine)) == {"interests", "audit_log",
                                                   "idempotency_records"}
    assert _interest(engine, interest) == {"status": "CONVERTED_TO_REQUEST",
                                           "request": str(request)}


@pytest.mark.parametrize("account", ["ACC_OPERATOR", "ACC_ADMIN"])
def test_staff_convert_for_a_person_with_no_account(client, engine, ids, account):
    """QC-1 (a), rules 4 and 6: assisted and unclaimed, the grant bound, no account made."""
    party, interest, consent = _assisted(client, engine, ids)
    accounts = _one(engine, "SELECT count(*) FROM turab.user_accounts")
    before = _snapshot(engine)
    body = _ok(_convert(client, getattr(ids, account), interest,
                        {"request": MINIMAL, "consent_id": str(consent)}))
    assert _changed(before, _snapshot(engine)) == CREATED_TABLES | {"resource_consent_bindings"}
    assert body["outcome"] == "CREATED"
    assert _request(engine, body["request_id"]) == {
        "party_id": party, "status": "RAW", "mode": "ASSISTED", "claim": "UNCLAIMED",
        "version": 1, "by": getattr(ids, account)}
    assert _bindings(engine, body["request_id"]) == [
        {"consent_id": consent, "purpose": "ASSISTED_ENTRY", "in_force": True}]
    assert _all(engine, """
        SELECT DISTINCT o.payload->>'channel' AS channel, c.asserted_by_party_id AS by
          FROM turab.claims c JOIN turab.observations o USING (observation_id)
         WHERE c.request_id = :r""", r=body["request_id"]) == [
        {"channel": "STAFF_RECORDED", "by": None}]
    assert _one(engine, "SELECT count(*) FROM turab.user_accounts") == accounts


def test_staff_link_and_bind_the_grant_once(client, engine, ids):
    """Rule 5, for staff: the first link binds the grant to the request; a second interest
    linked to it under the same grant adds no binding."""
    party, interest, consent = _assisted(client, engine, ids)
    request = _request_row(engine, party)
    before = _request(engine, request)
    for one in (interest, _express(client, ids, party, _listed_world(engine, ids)[1])):
        body = _ok(_convert(client, ids.ACC_OPERATOR, one,
                            {"request_id": str(request), "consent_id": str(consent)}))
        assert (body["request_id"], body["outcome"]) == (str(request), "LINKED")
        assert _bindings(engine, request) == [
            {"consent_id": consent, "purpose": "ASSISTED_ENTRY", "in_force": True}]
    assert _request(engine, request) == before, "the request linked does not change"


def test_a_binding_no_longer_in_force_is_replaced_by_one_that_is(client, engine, ids):
    party, interest, consent = _assisted(client, engine, ids)
    request = _request_row(engine, party)
    _exec(engine, """INSERT INTO turab.resource_consent_bindings
                       (consent_id, purpose, request_id) VALUES (:c, 'ASSISTED_ENTRY', :r)""",
          c=consent, r=request)
    _exec(engine, "UPDATE turab.resource_consent_bindings SET revoked_at = now() "
                  "WHERE request_id = :r", r=request)
    _ok(_convert(client, ids.ACC_OPERATOR, interest,
                 {"request_id": str(request), "consent_id": str(consent)}))
    assert sorted(b["in_force"] for b in _bindings(engine, request)) == [False, True]


def test_the_conversion_is_audited_with_who_did_it(client, engine, ids):
    interest = _amina(client, engine, ids)
    request = _ok(_convert(client, ids.ACC_AMINA, interest, {"request": MINIMAL}))["request_id"]
    [row] = _all(engine, """
        SELECT actor_account_id AS actor, old_row->>'status' AS old, new_row->>'status' AS new,
               new_row->>'converted_request_id' AS request, context->>'operation' AS operation
          FROM turab.audit_log WHERE entity_table = 'interests' AND entity_id = :i
           AND action = 'UPDATE'""", i=interest)
    assert row == {"actor": ids.ACC_AMINA, "old": "ACTIVE", "new": "CONVERTED_TO_REQUEST",
                   "request": request, "operation": OPERATION}


def test_a_property_delisted_since_does_not_prevent_it(client, engine, ids):
    """Rule 3."""
    _, prop, *_ = _listed_world(engine, ids)
    interest = _express(client, ids, ids.AMINA, prop, ids.ACC_AMINA)
    _exec(engine, "UPDATE turab.properties SET supply_mode = 'PRIVATE' WHERE property_id = :p",
          p=prop)
    assert _ok(_convert(client, ids.ACC_AMINA, interest,
                        {"request": MINIMAL}))["outcome"] == "CREATED"


# --- the body (Delta §1) ---------------------------------------------------------------------------

@pytest.mark.parametrize("body", [
    {},
    {"request": MINIMAL, "request_id": "00000000-0000-4000-8000-000000000001"},
    {"request": None},
    {"request_id": None},
    {"request": MINIMAL, "request_id": None},
    {"request": None, "request_id": "00000000-0000-4000-8000-000000000001"},
    {"request_id": "not-an-id"},
    {"request": {"intent": "EXPLORING"}},
    {"request": {**MINIMAL, "party_id": "00000000-0000-4000-8000-000000000001"}},
    {"request": {**MINIMAL, "management_mode": "ASSISTED"}},
    {"request": {**MINIMAL, "budget_target_dzd": 5, "budget_max_dzd": 4}},
    {"request": {**MINIMAL, "budget_max_dzd": 2**63}},
    {"request": MINIMAL, "note": "x"},
    {"request": MINIMAL, "consent_id": None},
    {"request": MINIMAL, "consent_id": "00000000-0000-4000-8000-000000000001"},
], ids=["neither", "both", "null request", "null id",
        "a null id beside a request", "a null request beside an id", "bad id", "no transaction_intent",
        "a party", "a management mode", "budgets reversed", "not storable", "unknown key",
        "null consent", "a customer's consent_id"])
def test_a_body_outside_the_contract_is_422(client, engine, ids, body):
    interest = _amina(client, engine, ids)
    _refused(engine, lambda k: _convert(client, ids.ACC_AMINA, interest, body, k),
             422, "VALIDATION_FAILED")


def test_staff_who_name_no_consent_are_refused(client, engine, ids):
    _, interest, _ = _assisted(client, engine, ids)
    _refused(engine, lambda k: _convert(client, ids.ACC_OPERATOR, interest,
                                        {"request": MINIMAL}, k), 422, "VALIDATION_FAILED")


def test_a_location_that_does_not_exist_leaves_nothing_behind(client, engine, ids):
    interest = _amina(client, engine, ids)
    _refused(engine, lambda k: _convert(client, ids.ACC_AMINA, interest, {"request": {
        **MINIMAL, "primary_location_id": str(uuid.uuid4())}}, k), 422, "VALIDATION_FAILED")
    assert _interest(engine, interest) == {"status": "ACTIVE", "request": None}


# --- who (rule 2) ----------------------------------------------------------------------------------

def test_without_a_token_or_with_another_role_it_is_refused(client, engine, ids):
    interest = _amina(client, engine, ids)
    _refused(engine, lambda k: _convert(client, None, interest, {"request": MINIMAL}, k),
             401, "UNAUTHENTICATED")
    _refused(engine, lambda k: _convert(client, ids.ACC_REVIEWER, interest,
                                        {"request": MINIMAL}, k), 403, "ROLE_NOT_PERMITTED")


def test_another_partys_interest_answers_as_none(client, engine, sink, ids):
    interest = _amina(client, engine, ids)
    start = len(sink.records)
    other = _refused(engine, lambda k: _convert(client, ids.ACC_KHADIJA, interest,
                                                {"request": MINIMAL}, k), 404, "NOT_FOUND")
    none = _refused(engine, lambda k: _convert(client, ids.ACC_KHADIJA, uuid.uuid4(),
                                               {"request": MINIMAL}, k), 404, "NOT_FOUND")
    assert _without_trace(other) == _without_trace(none) and "detail" not in other
    denied = [(r.resource_kind, str(r.resource_id)) for r in sink.records[start:]
              if r.event.value == "DENIED"]
    assert denied[0] == ("INTEREST", interest) and len(denied) == 2


def test_staff_naming_no_interest_get_404(client, engine, ids):
    consent = _grant(engine, _party(engine))
    _refused(engine, lambda k: _convert(client, ids.ACC_OPERATOR, uuid.uuid4(),
                                        {"request": MINIMAL, "consent_id": str(consent)}, k),
             404, "NOT_FOUND")


# --- staff's consent (rule 6) -----------------------------------------------------------------------

@pytest.mark.parametrize("linked", [False, True], ids=["new", "linked"])
@pytest.mark.parametrize("case", ["none", "revoked", "status", "scope", "another party"])
def test_without_the_partys_current_consent_staff_convert_nothing(client, engine, ids, case,
                                                                  linked):
    party, interest, _ = _assisted(client, engine, ids)
    consent = {
        "none": lambda: uuid.uuid4(),
        "revoked": lambda: _grant(engine, party, revoked=True),
        "status": lambda: _grant(engine, party, status="REVOKED"),
        "scope": lambda: _grant(engine, party, scope="PRIVATE_MATCHING_ONLY"),
        "another party": lambda: _grant(engine, _party(engine)),
    }[case]()
    what = {"request_id": str(_request_row(engine, party))} if linked else {"request": MINIMAL}
    _refused(engine, lambda k: _convert(client, ids.ACC_OPERATOR, interest,
                                        {**what, "consent_id": str(consent)}, k),
             409, "CONSENT_NOT_CURRENT")


# --- which interest, which request (rules 3 and 5) ----------------------------------------------------

@pytest.mark.parametrize("status", ["CONVERTED_TO_REQUEST", "CLOSED"])
def test_an_interest_no_longer_active_is_not_converted(client, engine, ids, status):
    interest = _amina(client, engine, ids)
    _exec(engine, "UPDATE turab.interests SET status = CAST(:s AS turab.interest_status) "
                  "WHERE interest_id = :i", s=status, i=interest)
    _refused(engine, lambda k: _convert(client, ids.ACC_AMINA, interest, {"request": MINIMAL}, k),
             409, "INTEREST_NOT_ACTIVE")


def test_a_request_of_another_party_answers_as_none(client, engine, ids):
    interest = _amina(client, engine, ids)
    foreign = _request_row(engine, ids.KHADIJA)
    other, none = (_refused(engine, lambda k, r=r: _convert(
        client, ids.ACC_AMINA, interest, {"request_id": str(r)}, k),
        422, "LINKED_RECORD_NOT_FOUND") for r in (foreign, uuid.uuid4()))
    assert _without_trace(other) == _without_trace(none)
    assert str(foreign) not in str(other)


def test_a_closed_request_is_not_linked(client, engine, ids):
    interest = _amina(client, engine, ids)
    request = _request_row(engine, ids.AMINA)
    _exec(engine, "UPDATE turab.requests SET status = 'CLOSED', closed_at = now() "
                  "WHERE request_id = :r", r=request)
    _refused(engine, lambda k: _convert(client, ids.ACC_AMINA, interest,
                                        {"request_id": str(request)}, k), 409, "REQUEST_CLOSED")


# --- the key, and two at once ---------------------------------------------------------------------------

def test_the_key_replays_and_refuses_another_body(client, engine, ids):
    interest, key = _amina(client, engine, ids), str(uuid.uuid4())
    first = _ok(_convert(client, ids.ACC_AMINA, interest, {"request": MINIMAL}, key))
    before = _snapshot(engine)
    assert _ok(_convert(client, ids.ACC_AMINA, interest, {"request": MINIMAL}, key)) == first
    other = _convert(client, ids.ACC_AMINA, interest, {"request": {
        **MINIMAL, "transaction_intent": "RENT"}}, key)
    assert (other.status_code, other.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _snapshot(engine) == before


def _while(client, engine, locked, params, call):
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


def test_a_conversion_waits_for_one_under_way_and_then_finds_it_done(client, engine, ids):
    interest = _amina(client, engine, ids)
    response = _while(client, engine,
                      "UPDATE turab.interests SET status = 'CONVERTED_TO_REQUEST' "
                      "WHERE interest_id = :i", {"i": interest},
                      lambda: _convert(client, ids.ACC_AMINA, interest, {"request": MINIMAL}))
    assert (response.status_code, response.json()["code"]) == (409, "INTEREST_NOT_ACTIVE")
    assert _interest(engine, interest)["request"] is None


def test_a_revocation_under_way_is_waited_for_and_seen(client, engine, ids):
    _, interest, consent = _assisted(client, engine, ids)
    response = _while(client, engine,
                      "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                      "WHERE consent_id = :c", {"c": consent},
                      lambda: _convert(client, ids.ACC_OPERATOR, interest,
                                       {"request": MINIMAL, "consent_id": str(consent)}))
    assert (response.status_code, response.json()["code"]) == (409, "CONSENT_NOT_CURRENT")


def test_a_revocation_under_way_is_seen_where_the_grant_is_already_bound(client, engine, ids):
    """Nothing is bound again here, so no trigger reads the grant a second time: the lock
    of the first read is what sees the revocation."""
    party, interest, consent = _assisted(client, engine, ids)
    request = _request_row(engine, party)
    _exec(engine, """INSERT INTO turab.resource_consent_bindings (consent_id, purpose, request_id)
                     VALUES (:c, 'ASSISTED_ENTRY', :r)""", c=consent, r=request)
    response = _while(client, engine,
                      "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                      "WHERE consent_id = :c", {"c": consent},
                      lambda: _convert(client, ids.ACC_OPERATOR, interest,
                                       {"request_id": str(request), "consent_id": str(consent)}))
    assert (response.status_code, response.json()["code"]) == (409, "CONSENT_NOT_CURRENT")
    assert _interest(engine, interest) == {"status": "ACTIVE", "request": None}


def test_a_closure_under_way_is_waited_for_and_seen(client, engine, ids):
    interest = _amina(client, engine, ids)
    request = _request_row(engine, ids.AMINA)
    response = _while(client, engine,
                      "UPDATE turab.requests SET status = 'CLOSED', closed_at = now() "
                      "WHERE request_id = :r", {"r": request},
                      lambda: _convert(client, ids.ACC_AMINA, interest,
                                       {"request_id": str(request)}))
    assert (response.status_code, response.json()["code"]) == (409, "REQUEST_CLOSED")


def test_two_links_of_one_request_bind_its_grant_once(client, engine, ids):
    """The other link has bound the grant and not committed: this one waits for it, then
    finds the binding in force. Reading before waiting would try to bind again."""
    party, interest, consent = _assisted(client, engine, ids)
    request = _request_row(engine, party)
    got = {}
    with engine.connect() as holder:
        holder.execute(text("SELECT 1 FROM turab.requests WHERE request_id = :r FOR SHARE"),
                       {"r": request})
        holder.execute(text("""INSERT INTO turab.resource_consent_bindings
                                 (consent_id, purpose, request_id)
                               VALUES (:c, 'ASSISTED_ENTRY', :r)"""),
                       {"c": consent, "r": request})
        worker = threading.Thread(target=lambda: got.update(response=_convert(
            client, ids.ACC_OPERATOR, interest,
            {"request_id": str(request), "consent_id": str(consent)})))
        worker.start()
        _wait_for_a_lock_wait(engine)
        holder.commit()
    worker.join(15)
    assert _ok(got["response"])["outcome"] == "LINKED"
    assert len(_bindings(engine, request)) == 1


# --- explicit only (rule 8; Slice 8's mandatory test 2) ---------------------------------------------------

def test_only_the_explicit_operation_writes_a_conversion(client):
    """One route names the conversion, one service writes it, and nothing schedules it."""
    paths = client.app.openapi()["paths"]
    assert {p for p in paths if "interest" in p} == {"/interests", PATH}
    sources = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8")
               for p in sorted((ROOT / "src").rglob("*.py"))}
    assert [n for n, s in sources.items() if "UPDATE turab.interests" in s] == [
        "src/turab/services/interests.py"]
    assert [n for n, s in sources.items() if "interest_service.convert(" in s] == [
        "src/turab/api/routes/interests.py"]
