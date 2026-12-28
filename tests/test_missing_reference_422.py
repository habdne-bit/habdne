"""A body naming a location or an observation that does not exist is refused,
never a 500.

Four fields answered 500 INTERNAL_ERROR, the foreign key being the only check
(`docs/gate/RELEASE_GATE_INVENTORY.md` §4): `primary_location_id` on creating
and on changing a request; `evidence_observation_id` on granting and on revoking
a consent. The answers follow the ones already given for the same fields: 422
VALIDATION_FAILED for a location, as a property's `canonical_location_id`; 422
EVIDENCE_OBSERVATION_NOT_FOUND for an observation, as a task's completion.
Converting a lead creates its request by the same service, so it is here too.
"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_slice8_step3 import _body, _convert, _ready

REQUEST = {"transaction_intent": "BUY", "intent": "ACTIVE_SEARCH"}
GRANT = {"scope": "ASSISTED_ENTRY", "channel": "WEB", "consent_version": "v1",
         "granted_at": "2026-01-01T00:00:00Z"}
MISSING = "00000000-0000-4000-8000-00000000dead"
LOCATION = (422, "VALIDATION_FAILED")
OBSERVATION = (422, "EVIDENCE_OBSERVATION_NOT_FOUND")


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    with TestClient(create_app(engine=app_engine), raise_server_exceptions=False) as c:
        yield c


def _headers(account, key=None, version=None):
    h = {"Authorization": f"Bearer {account}", "Idempotency-Key": key or str(uuid.uuid4())}
    return h if version is None else {**h, "If-Match-Version": str(version)}


def _state(engine):
    """Every row a refused command could have touched, whole."""
    with engine.connect() as conn:
        return {t: conn.execute(text(
            f"SELECT jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text) FROM turab.{t} t")
        ).scalar_one() for t in ("requests", "request_criteria", "consent_grants",
                                 "resource_consent_bindings", "external_leads", "claims",
                                 "observations", "idempotency_records", "audit_log")}


def _answer(r):
    return r.status_code, r.json().get("code")


@pytest.fixture
def location(engine):
    with engine.connect() as conn:
        return str(conn.execute(text(
            "SELECT location_id FROM turab.locations ORDER BY 1 LIMIT 1")).scalar_one())


@pytest.fixture
def observation(engine):
    with engine.begin() as conn:
        return str(conn.execute(text(
            """INSERT INTO turab.observations (kind, observed_at, raw_text, payload)
               VALUES ('FORM_SUBMISSION', clock_timestamp(), NULL, '{}'::jsonb)
            RETURNING observation_id""")).scalar_one())


def _create(client, ids, who, key=None, **more):
    pair = ({"management_mode": "SELF_MANAGED", "claim_status": "CLAIMED"} if who == "ACC_AMINA"
            else {"management_mode": "ASSISTED", "claim_status": "UNCLAIMED"})
    return client.post("/requests", headers=_headers(getattr(ids, who), key),
                       json={**REQUEST, **pair, "party_id": str(ids.AMINA), **more})


# --- primary_location_id ----------------------------------------------------------------

@pytest.mark.parametrize("who", ["ACC_OPERATOR", "ACC_AMINA"])
def test_a_request_is_not_created_in_a_location_that_does_not_exist(
        client, engine, ids, location, who):
    before, key = _state(engine), str(uuid.uuid4())
    r = _create(client, ids, who, key, primary_location_id=MISSING)
    assert _answer(r) == LOCATION, r.text
    assert "primary_location_id" in r.json()["detail"]
    assert _state(engine) == before
    r = _create(client, ids, who, key, primary_location_id=location)
    assert r.status_code == 201, "the key stayed free, and a known location is accepted"
    assert r.json()["primary_location_id"] == location


def test_a_request_is_not_moved_to_a_location_that_does_not_exist(client, engine, ids, location):
    made = _create(client, ids, "ACC_OPERATOR", primary_location_id=location).json()
    path, version = f"/requests/{made['request_id']}", made["version"]
    before = _state(engine)

    def patch(body, version):
        return client.patch(path, json=body,
                            headers=_headers(ids.ACC_OPERATOR, version=version))

    r = patch({"primary_location_id": MISSING, "intent": "READY_TO_ACT"}, version)
    assert _answer(r) == LOCATION, r.text
    assert "primary_location_id" in r.json()["detail"]
    assert _state(engine) == before, "the other field of the same body included"
    r = patch({"primary_location_id": None}, version)
    assert r.status_code == 200, "null still clears it"
    assert r.json()["primary_location_id"] is None
    r = patch({"primary_location_id": location}, r.json()["version"])
    assert (r.status_code, r.json()["primary_location_id"]) == (200, location)


def test_a_lead_is_not_converted_to_a_request_in_a_location_that_does_not_exist(
        client, engine, ids, location):
    lead, party, consent, _ = _ready(engine)
    before, key = _state(engine), str(uuid.uuid4())

    def convert(place):
        return _convert(client, lead, _body(party, consent, payload={
            **REQUEST, "primary_location_id": place}), ids.ACC_OPERATOR, key)

    r = convert(MISSING)
    assert _answer(r) == LOCATION, r.text
    assert _state(engine) == before
    assert convert(location).status_code == 201


# --- evidence_observation_id ------------------------------------------------------------

def test_a_consent_is_not_granted_on_an_observation_that_does_not_exist(
        client, engine, ids, observation):
    before, key = _state(engine), str(uuid.uuid4())

    def grant(evidence):
        return client.post(f"/parties/{ids.BRAHIM}/consents",
                           headers=_headers(ids.ACC_OPERATOR, key),
                           json={**GRANT, "evidence_observation_id": evidence})

    r = grant(MISSING)
    assert _answer(r) == OBSERVATION, r.text
    assert MISSING not in r.text, "as a task's completion: the id is not echoed"
    assert _state(engine) == before
    r = grant(observation)
    assert r.status_code == 201, "the key stayed free, and a known observation is accepted"
    assert _evidence(engine, r.json()["consent_id"]) == ("GRANTED", observation)


def test_a_party_that_does_not_exist_is_still_the_answer_first(client, ids):
    r = client.post(f"/parties/{uuid.uuid4()}/consents", headers=_headers(ids.ACC_OPERATOR),
                    json={**GRANT, "evidence_observation_id": MISSING})
    assert _answer(r) == (404, "NOT_FOUND")


def _evidence(engine, consent):
    with engine.connect() as conn:
        status, evidence = conn.execute(text(
            """SELECT status::text, evidence_observation_id::text FROM turab.consent_grants
                WHERE consent_id = :c"""), {"c": consent}).one()
    return status, evidence


@pytest.fixture
def consent(client, ids):
    r = client.post(f"/parties/{ids.AMINA}/consents", headers=_headers(ids.ACC_OPERATOR),
                    json=GRANT)
    assert r.status_code == 201, r.text
    return r.json()["consent_id"]


@pytest.mark.parametrize("who", ["ACC_OPERATOR", "ACC_AMINA"])
def test_a_consent_is_not_revoked_on_an_observation_that_does_not_exist(
        client, engine, ids, consent, observation, who):
    before, key = _state(engine), str(uuid.uuid4())

    def revoke(body):
        return client.post(f"/consents/{consent}/revoke", json=body,
                           headers=_headers(getattr(ids, who), key))

    r = revoke({"evidence_observation_id": MISSING})
    assert _answer(r) == OBSERVATION, r.text
    assert MISSING not in r.text
    assert _state(engine) == before, "still granted"
    r = revoke({"evidence_observation_id": observation})
    assert (r.status_code, r.json()["status"]) == (200, "REVOKED")
    assert _evidence(engine, consent) == ("REVOKED", observation)


def test_a_consent_is_revoked_without_evidence_and_twice(client, engine, ids, consent):
    """The right to revoke never waits for evidence; and a second revocation is
    answered as satisfied, whatever it names, as before."""
    for body in ({}, {"evidence_observation_id": MISSING}):
        r = client.post(f"/consents/{consent}/revoke", json=body,
                        headers=_headers(ids.ACC_AMINA))
        assert (r.status_code, r.json()["status"]) == (200, "REVOKED"), r.text
    assert _evidence(engine, consent) == ("REVOKED", None)
