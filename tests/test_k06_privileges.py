"""K06 step 2: privileges that no request of the suite used under the limited
role, found by recording which test uses which. Each is used here over HTTP, so
that its removal is noticed; and one that nothing uses is refused.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import text

from tests.test_k06_application_role import DENIED, _refusal
from tests.test_slice1_http import client, hdrs, provider, sink  # noqa: F401


def _one(engine, sql: str, **params):
    with engine.begin() as c:
        return c.execute(text(sql), params).mappings().first()


def _party(client, ids) -> str:  # noqa: F811
    r = client.post("/parties", json={"kind": "PERSON", "display_name": "k06"},
                    headers=hdrs(ids.ACC_OPERATOR, uuid.uuid4().hex))
    assert r.status_code == 201, r.text
    return r.json()["party_id"]


def _phone() -> str:
    return f"+2137{uuid.uuid4().int % 10**8:08d}"


def test_a_consent_is_revoked(client, engine, ids):  # noqa: F811
    party = _party(client, ids)
    granted = client.post(f"/parties/{party}/consents", json={
        "scope": "ASSISTED_ENTRY", "channel": "PHONE_CONFIRMED", "consent_version": "k06",
        "granted_at": datetime.now(timezone.utc).isoformat()},
                          headers=hdrs(ids.ACC_OPERATOR, uuid.uuid4().hex))
    assert granted.status_code == 201, granted.text
    consent = granted.json()["consent_id"]
    r = client.post(f"/consents/{consent}/revoke", json={"reason": "k06"},
                    headers=hdrs(ids.ACC_OPERATOR, uuid.uuid4().hex))
    assert r.status_code == 200, r.text
    row = _one(engine, "SELECT status::text, revoked_at FROM turab.consent_grants "
                       "WHERE consent_id = :c", c=consent)
    assert row["status"] == "REVOKED" and row["revoked_at"] is not None


def test_a_second_primary_phone_replaces_the_first(client, engine, ids):  # noqa: F811
    party = _party(client, ids)
    points = []
    for _ in range(2):
        r = client.post(f"/parties/{party}/contact-points/phone",
                        json={"phone_e164": _phone(), "is_primary": True},
                        headers=hdrs(ids.ACC_OPERATOR, uuid.uuid4().hex))
        assert r.status_code == 201, r.text
        points.append(r.json()["contact_point_id"])
    with engine.connect() as c:
        rows = dict(c.execute(text("SELECT contact_point_id::text, is_primary FROM "
                                   "turab.party_contact_points WHERE party_id = :p"),
                              {"p": party}).all())
    assert rows == {points[0]: False, points[1]: True}


def test_a_login_activates_an_invited_account(client, provider, engine, ids):  # noqa: F811
    party, phone = _party(client, ids), _phone()
    point = _one(engine, "INSERT INTO turab.contact_points (kind, normalized_value, "
                         "display_value) VALUES ('PHONE', :v, :v) RETURNING contact_point_id",
                 v=phone)["contact_point_id"]
    account = _one(engine, "INSERT INTO turab.user_accounts (party_id, status, "
                           "login_contact_point_id) VALUES (:p, 'INVITED', :c) "
                           "RETURNING account_id", p=party, c=point)["account_id"]
    start = client.post("/auth/otp/start", json={"phone_e164": phone, "purpose": "LOGIN"})
    challenge = start.json()["challenge_id"]
    r = client.post("/auth/otp/verify", json={
        "challenge_id": challenge, "code": provider.code_for(uuid.UUID(challenge))})
    assert r.status_code == 200 and r.json()["account_id"] == str(account), r.text
    row = _one(engine, "SELECT status::text, last_login_at FROM turab.user_accounts "
                       "WHERE account_id = :a", a=account)
    assert row["status"] == "ACTIVATED" and row["last_login_at"] is not None


def test_an_expired_key_is_replaced(client, engine, ids):  # noqa: F811
    key = uuid.uuid4().hex
    body = {"kind": "PERSON", "display_name": "k06"}
    first = client.post("/parties", json=body, headers=hdrs(ids.ACC_OPERATOR, key))
    old = _one(engine, "UPDATE turab.idempotency_records SET created_at = now() - interval "
                       "'9 days', expires_at = now() - interval '1 day' "
                       "WHERE idempotency_key = :k RETURNING idempotency_record_id", k=key)
    second = client.post("/parties", json=body, headers=hdrs(ids.ACC_OPERATOR, key))
    assert first.status_code == second.status_code == 201, second.text
    assert first.json()["party_id"] != second.json()["party_id"]
    now = _one(engine, "SELECT idempotency_record_id FROM turab.idempotency_records "
                       "WHERE idempotency_key = :k", k=key)
    assert now["idempotency_record_id"] != old["idempotency_record_id"]


@pytest.mark.parametrize("statement", [
    "INSERT INTO turab.user_account_roles (account_id, role) "
    "SELECT account_id, 'ADMIN' FROM turab.user_accounts LIMIT 1",
    "UPDATE turab.user_account_roles SET role = 'ADMIN'",
    "INSERT INTO turab.user_accounts (status) VALUES ('ACTIVATED')",
], ids=["grant-role", "change-role", "create-account"])
def test_the_application_gives_nobody_a_role(app_engine, statement):
    """No route and no command of `db/ops` grants a role (`roles.grant_role` has
    no caller), so the application's role may not either."""
    assert _refusal(app_engine, statement) == DENIED
