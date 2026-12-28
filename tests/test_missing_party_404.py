"""A staff command naming a party that does not exist is refused, never a 500.

In the path the answer is the contract's 404. In the body of `POST /requests` it
is 422 VALIDATION_FAILED, as an offer's and a relation's `party_id` already is.

`POST /parties/{party_id}/consents` and `POST /parties/{party_id}/contact-points/phone`
and `POST /requests` answered 500 INTERNAL_ERROR: the foreign key was the only check
(`docs/gate/RELEASE_GATE_INVENTORY.md` §4).
"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

GRANT = {"scope": "ASSISTED_ENTRY", "channel": "WEB", "consent_version": "v1",
         "granted_at": "2026-01-01T00:00:00Z"}
PHONE = {"phone_e164": "+213770419999"}
CALLS = pytest.mark.parametrize("path,body", [("consents", GRANT),
                                              ("contact-points/phone", PHONE)])


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    with TestClient(create_app(engine=app_engine), raise_server_exceptions=False) as c:
        yield c


def _headers(account, key=None):
    return {"Authorization": f"Bearer {account}", "Idempotency-Key": key or str(uuid.uuid4())}


def _counts(engine):
    with engine.connect() as conn:
        return {t: conn.execute(text(f"SELECT count(*) FROM turab.{t}")).scalar_one()
                for t in ("requests", "consent_grants", "contact_points", "party_contact_points",
                          "idempotency_records", "audit_log")}


@CALLS
@pytest.mark.parametrize("role", ["ACC_OPERATOR", "ACC_ADMIN"])
def test_staff_get_404_and_nothing_is_written(client, engine, ids, path, body, role):
    before = _counts(engine)
    r = client.post(f"/parties/{uuid.uuid4()}/{path}", json=body,
                    headers=_headers(getattr(ids, role)))
    assert (r.status_code, r.json()["code"]) == (404, "NOT_FOUND"), r.text
    assert "detail" not in r.json(), "as every other party route"
    assert _counts(engine) == before, "the key included: it stays free"


@CALLS
def test_a_customer_still_learns_nothing_about_which_parties_exist(client, ids, path, body):
    """One answer for a party that exists and one that does not."""
    answers = set()
    for party in (uuid.uuid4(), ids.BRAHIM):
        r = client.post(f"/parties/{party}/{path}", json=body, headers=_headers(ids.ACC_AMINA))
        answers.add((r.status_code, r.json()["code"], r.json().get("detail")))
    assert len(answers) == 1 and answers.pop()[:2] == (403, "OBJECT_NOT_AUTHORIZED")


@CALLS
def test_a_body_that_is_refused_is_refused_first(client, ids, path, body):
    r = client.post(f"/parties/{uuid.uuid4()}/{path}", headers=_headers(ids.ACC_OPERATOR),
                    json={k: "" for k in body})
    assert (r.status_code, r.json()["code"]) == (422, "VALIDATION_FAILED")


REQUEST = {"transaction_intent": "BUY", "intent": "ACTIVE_SEARCH", "management_mode": "ASSISTED",
           "claim_status": "UNCLAIMED"}


@pytest.mark.parametrize("role", ["ACC_OPERATOR", "ACC_ADMIN"])
def test_a_request_for_a_party_that_does_not_exist_is_422_and_writes_nothing(
        client, engine, ids, role):
    before, missing = _counts(engine), str(uuid.uuid4())
    r = client.post("/requests", json={**REQUEST, "party_id": missing},
                    headers=_headers(getattr(ids, role)))
    assert (r.status_code, r.json()["code"]) == (422, "VALIDATION_FAILED"), r.text
    assert "party_id" in r.json()["detail"]
    assert _counts(engine) == before, "the key included: it stays free"
    r = client.post("/requests", json={**REQUEST, "party_id": str(ids.BRAHIM)},
                    headers=_headers(getattr(ids, role)))
    assert r.status_code == 201, "the same body for a party that exists"
