"""Red-team D05, step 1: an owner's willingness to sell is recorded, structured and dated.

"Potential property may be evaluated without offer id only if structured willingness/commercial
context exists and re-confirmation/permission gates behave according to policy."

Ref: `docs/gate/D05_PLAN.md` §3; the Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_D05_willingness.md`), whose rule each test names. What the
statement then does: `tests/test_d05_evaluation.py`, `tests/test_d05_opportunity.py`.

HTTP tests commit to the shared test database: each builds its own property and parties.
"""
from __future__ import annotations

import hashlib
import pathlib
import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_slice4_step3 import _alias
from tests.test_slice4_step7 import _all, _exec, _one
from tests.test_slice8_step2 import _party
from tests.test_slice8_step4 import _key_count, _snapshot, _wait_for_a_lock_wait
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
PATH = "/properties/{property_id}/willingness-statements"
RECORD = "postPropertiesPropertyIdWillingnessStatements"
LIST = "getPropertiesPropertyIdWillingnessStatements"
#: What recording a statement changes, and nothing else (rule 6).
WRITTEN = {"property_willingness_statements", "observations", "claims", "audit_log",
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

def _headers(account, key=None):
    headers = {"Idempotency-Key": key or str(uuid.uuid4())}
    if account is not None:
        headers["Authorization"] = f"Bearer {account}"
    return headers


def _post(client, account, path, body, key=None):
    return client.post(path, json=body, headers=_headers(account, key))


def _made(response):
    assert response.status_code == 201, response.text
    return response.json()


def _related(client, ids, prop, party, code="OWNER_DECLARED"):
    return _made(_post(client, ids.ACC_OPERATOR, f"/properties/{prop}/relations",
                       {"party_id": str(party), "relation_code": code}
                       ))["party_property_relation_id"]


def _potential(client, engine, ids, supply="POTENTIAL", related=True, **over):
    """(property, party): a property entered by staff, and a party related to it."""
    prop = _made(_post(client, ids.ACC_OPERATOR, "/properties", {
        "property_type": "LAND", "supply_mode": supply, "management_mode": "ASSISTED",
        "claim_status": "UNCLAIMED", "land_area_m2": 320, **over}))["property_id"]
    party = _party(engine)
    if related:
        _related(client, ids, prop, party)
    return prop, party


def _say(client, ids, prop, party, stance="WILLING", key=None, account=None, **over):
    return _post(client, account or ids.ACC_OPERATOR, PATH.format(property_id=prop), {
        "party_id": str(party), "transaction_type": "SALE", "stance": stance, **over}, key)


def _list(client, ids, prop, account=None, **params):
    return client.get(PATH.format(property_id=prop), params=params,
                      headers={"Authorization": f"Bearer {account or ids.ACC_OPERATOR}"})


def _in_force(client, ids, prop):
    items = _list(client, ids, prop).json()["items"]
    return {i["willingness_statement_id"] for i in items if i["in_force"]}


def _refused(engine, call, status, code):
    """The refusal; every table as it was; the key free."""
    key, before = str(uuid.uuid4()), _snapshot(engine)
    response = call(key)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
    assert _snapshot(engine) == before, "a refusal writes nothing"
    assert _key_count(engine, key) == 0, "a refusal consumes no key"
    return response


# --- the operations, as approved ----------------------------------------------------------------

def test_the_addendum_is_bound_to_the_approved_delta_and_served(client):
    doc = yaml.safe_load((ROOT / "docs/contract/addenda/ADD-D05_willingness.yaml")
                         .read_text(encoding="utf-8"))
    delta = ROOT / doc["addendum"]["delta_document"]
    assert hashlib.sha256(delta.read_bytes()).hexdigest() == doc["addendum"]["delta_sha256"]
    declared = doc["paths"][PATH]
    served = client.app.openapi()["paths"][PATH]
    assert set(served) == set(declared) == {"post", "get"}
    assert [served[m]["operationId"] for m in ("post", "get")] == [RECORD, LIST]
    assert declared["post"]["x-roles"] == ["ADMIN", "OPERATOR"]
    assert declared["get"]["x-roles"] == ["ADMIN", "OPERATOR", "REVIEWER"]


def test_the_body_is_the_addendums():
    from turab.api.routes.willingness import WillingnessStatementInput

    doc = yaml.safe_load((ROOT / "docs/contract/addenda/ADD-D05_willingness.yaml")
                         .read_text(encoding="utf-8"))
    given = doc["components"]["schemas"]["WillingnessStatementInput"]
    fields = WillingnessStatementInput.model_fields
    assert set(fields) == set(given["properties"])
    assert {n for n, f in fields.items() if f.is_required()} == set(given["required"])


# --- what is recorded (rules 3 and 6) ------------------------------------------------------------

def test_a_statement_is_recorded_whole(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    before = _snapshot(engine)
    said = datetime(2026, 12, 1, 9, 30, tzinfo=UTC)
    body = _made(_say(client, ids, prop, party, expected_price_dzd=9007199254740993,
                      price_negotiable="NO", permission_scope="PROPERTY_DETAILS_ALLOWED",
                      stated_at=said.isoformat()))
    after = _snapshot(engine)
    assert {t for t in before if before[t] != after[t]} == WRITTEN
    [row] = _all(engine, """
        SELECT willingness_statement_id::text AS id, property_id, party_id,
               transaction_type::text AS type, stance, expected_price_dzd,
               price_negotiable::text AS negotiable, permission_scope::text AS scope, stated_at,
               recorded_by_account_id AS by
          FROM turab.property_willingness_statements WHERE property_id = :p""", p=prop)
    assert row == {"id": body["willingness_statement_id"], "property_id": uuid.UUID(prop),
                   "party_id": party, "type": "SALE", "stance": "WILLING",
                   "expected_price_dzd": 9007199254740993, "negotiable": "NO",
                   "scope": "PROPERTY_DETAILS_ALLOWED", "stated_at": said,
                   "by": ids.ACC_OPERATOR}
    recorded = body.pop("recorded_at")
    assert datetime.fromisoformat(recorded).tzinfo is not None
    assert datetime.fromisoformat(body.pop("stated_at")) == said
    assert body == {
        "willingness_statement_id": row["id"], "property_id": prop, "party_id": str(party),
        "transaction_type": "SALE", "stance": "WILLING", "expected_price_dzd": 9007199254740993,
        "price_negotiable": "NO", "permission_scope": "PROPERTY_DETAILS_ALLOWED",
        "in_force": True}


def test_what_is_not_said_is_not_invented(client, engine, ids):
    """No price, not negotiable or not: UNKNOWN; the least scope; said now."""
    prop, party = _potential(client, engine, ids)
    body = _made(_say(client, ids, prop, party))
    assert (body["expected_price_dzd"], body["price_negotiable"], body["permission_scope"]) == (
        None, "UNKNOWN", "SUMMARY_ONLY")
    age = datetime.now(UTC) - datetime.fromisoformat(body["stated_at"])
    assert timedelta(0) <= age < timedelta(minutes=1)


def test_a_price_of_zero_is_a_price(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    assert _made(_say(client, ids, prop, party, expected_price_dzd=0))["expected_price_dzd"] == 0


def test_its_provenance_says_who_and_not_how_much(client, engine, ids):
    """Rule 5: the price is in the statement and in its audit row, and nowhere else."""
    prop, party = _potential(client, engine, ids)
    body = _made(_say(client, ids, prop, party, expected_price_dzd=7654321987))
    [claim] = _all(engine, """
        SELECT c.claimed_value AS value, o.party_id AS by, c.recorded_by_account_id AS
               typed, c.effective_verification_level::text AS level, o.payload->>'channel' AS channel
          FROM turab.claims c JOIN turab.observations o USING (observation_id)
         WHERE c.property_id = :p AND c.attribute_code = 'willingness_statement'""", p=prop)
    assert claim == {
        "value": {"willingness_statement_id": body["willingness_statement_id"],
                  "transaction_type": "SALE", "stance": "WILLING", "price_stated": True,
                  "stated_at": body["stated_at"]},
        "by": party, "typed": ids.ACC_OPERATOR, "level": "DECLARED", "channel": "STAFF_RECORDED"}
    assert _one(engine, "SELECT count(*) FROM turab.observations "
                        "WHERE payload::text LIKE '%7654321987%'") == 0
    [audited] = _all(engine, """
        SELECT actor_account_id AS by, new_row->>'expected_price_dzd' AS price
          FROM turab.audit_log WHERE entity_id = :i""", i=body["willingness_statement_id"])
    assert audited == {"by": ids.ACC_OPERATOR, "price": "7654321987"}


def test_the_key_replays_and_refuses_another_body(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    key = str(uuid.uuid4())
    first = _made(_say(client, ids, prop, party, key=key))
    before = _snapshot(engine)
    assert _made(_say(client, ids, prop, party, key=key)) == first
    other = _say(client, ids, prop, party, "NOT_WILLING", key=key)
    assert (other.status_code, other.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _snapshot(engine) == before


# --- which statement is in force (rule 1) --------------------------------------------------------

def test_the_latest_said_is_in_force_not_the_latest_entered(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    now = datetime.now(UTC)
    refusal = _made(_say(client, ids, prop, party, "NOT_WILLING",
                         stated_at=(now - timedelta(days=2)).isoformat()))
    late = _made(_say(client, ids, prop, party, stated_at=(now - timedelta(days=5)).isoformat()))
    assert refusal["in_force"] is True and late["in_force"] is False
    assert _in_force(client, ids, prop) == {refusal["willingness_statement_id"]}


def test_of_two_said_at_one_moment_the_later_recorded_is_in_force(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    said = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    for stance in ("WILLING", "NOT_WILLING", "WILLING", "NOT_WILLING"):
        last = _made(_say(client, ids, prop, party, stance, stated_at=said))
        assert last["in_force"] is True
        assert _in_force(client, ids, prop) == {last["willingness_statement_id"]}


def test_each_partys_own_statement_is_in_force(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    other = _party(engine)
    _related(client, ids, prop, other)
    said = [_made(_say(client, ids, prop, p, s))["willingness_statement_id"]
            for p, s in ((party, "WILLING"), (other, "NOT_WILLING"))]
    assert _in_force(client, ids, prop) == set(said)


def test_ending_the_relation_ends_the_effect_and_keeps_the_statement(client, engine, ids):
    prop, party = _potential(client, engine, ids, related=False)
    relation = _related(client, ids, prop, party)
    said = _made(_say(client, ids, prop, party))["willingness_statement_id"]
    r = _post(client, ids.ACC_OPERATOR, f"/properties/{prop}/relations/{relation}/end", {})
    assert r.status_code == 200, r.text
    page = _list(client, ids, prop).json()
    assert [(i["willingness_statement_id"], i["in_force"]) for i in page["items"]] == [
        (said, False)]


# --- the list ----------------------------------------------------------------------------------

def test_the_list_is_every_statement_the_latest_said_first(client, engine, ids, sink):
    prop, party = _potential(client, engine, ids)
    now = datetime.now(UTC)
    said = {n: _made(_say(client, ids, prop, party,
                          stated_at=(now - timedelta(days=n)).isoformat()))
            for n in (3, 1, 2)}
    start = len(sink.records)
    page = _list(client, ids, prop, page=1, page_size=2).json()
    assert [i["willingness_statement_id"] for i in page["items"]] == [
        said[1]["willingness_statement_id"], said[2]["willingness_statement_id"]]
    assert (page["page"], page["page_size"], page["total"]) == (1, 2, 3)
    assert set(page["items"][0]) == set(said[1])
    [seen] = [r for r in sink.records[start:] if r.operation_id == LIST]
    assert seen.resource_kind == "WILLINGNESS_STATEMENT"
    rest = _list(client, ids, prop, page=2, page_size=2).json()["items"]
    assert [i["willingness_statement_id"] for i in rest] == [said[3]["willingness_statement_id"]]


def test_the_list_of_a_property_that_does_not_exist_is_404(client, ids):
    r = _list(client, ids, uuid.uuid4())
    assert (r.status_code, r.json()["code"]) == (404, "NOT_FOUND")


@pytest.mark.parametrize("params", [{"page": 0}, {"page_size": 0}])
def test_a_page_out_of_range_is_refused(client, engine, ids, params):
    prop, _ = _potential(client, engine, ids)
    assert _list(client, ids, prop, **params).status_code == 422


# --- refusals (rule 2) ---------------------------------------------------------------------------

def test_a_property_that_does_not_exist_is_refused(client, engine, ids):
    _refused(engine, lambda key: _say(client, ids, uuid.uuid4(), ids.BRAHIM, key=key),
             404, "NOT_FOUND")


@pytest.mark.parametrize("supply", ["PUBLIC", "PRIVATE"])
def test_a_property_that_is_not_potential_is_refused(client, engine, ids, supply):
    prop, party = _potential(client, engine, ids, supply=supply)
    _refused(engine, lambda key: _say(client, ids, prop, party, key=key),
             409, "PROPERTY_NOT_POTENTIAL")


def test_an_alias_is_refused(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    canonical, _ = _potential(client, engine, ids)
    with engine.begin() as conn:
        _alias(conn, ids, prop, canonical)
    _refused(engine, lambda key: _say(client, ids, prop, party, key=key),
             409, "IDENTITY_ALIAS_NOT_CANONICAL")


@pytest.mark.parametrize("status", ["DRAFT", "WITHDRAWN"])
def test_a_property_with_an_offer_is_refused_whatever_its_state(client, engine, ids, status):
    """The terms belong in the offer."""
    prop, party = _potential(client, engine, ids)
    _made(_post(client, ids.ACC_OPERATOR, f"/properties/{prop}/offers",
                {"party_id": str(party), "transaction_type": "SALE"}))
    _exec(engine, "UPDATE turab.property_offers SET status = CAST(:s AS turab.offer_status) "
                  "WHERE property_id = :p", s=status, p=prop)
    _refused(engine, lambda key: _say(client, ids, prop, party, key=key),
             409, "PROPERTY_HAS_OFFER")


def test_a_party_with_no_relation_in_force_is_refused(client, engine, ids):
    prop, stranger = _potential(client, engine, ids, related=False)
    refused = [_refused(engine, lambda key, p=p: _say(client, ids, prop, p, key=key),
                        409, "PARTY_NOT_RELATED") for p in (stranger, uuid.uuid4())]
    assert refused[0].json()["detail"] == refused[1].json()["detail"], "one answer for both"
    relation = _related(client, ids, prop, stranger)
    _post(client, ids.ACC_OPERATOR, f"/properties/{prop}/relations/{relation}/end", {})
    _refused(engine, lambda key: _say(client, ids, prop, stranger, key=key),
             409, "PARTY_NOT_RELATED")


@pytest.mark.parametrize("over", [
    {"transaction_type": "RENT"}, {"stance": "PERHAPS"}, {"unknown": 1},
    {"stance": "NOT_WILLING", "expected_price_dzd": 987654321},
    {"expected_price_dzd": -1}, {"expected_price_dzd": 2**63}, {"expected_price_dzd": "5"},
    {"expected_price_dzd": True}, {"expected_price_dzd": None}, {"price_negotiable": None},
    {"permission_scope": None}, {"permission_scope": "ALL"}, {"stated_at": None},
    {"stated_at": "2026-12-01T09:30:00"}, {"stated_at": "2099-01-01T00:00:00Z"}])
def test_a_body_out_of_shape_is_refused(client, engine, ids, over):
    prop, party = _potential(client, engine, ids)
    r = _refused(engine, lambda key: _post(client, ids.ACC_OPERATOR, PATH.format(property_id=prop), {
        "party_id": str(party), "transaction_type": "SALE", "stance": "WILLING", **over}, key),
        422, "VALIDATION_FAILED")
    assert "987654321" not in r.text, "a private price is not echoed"


# --- who (QD-2) and what they see (rule 5) -------------------------------------------------------

def test_only_staff_record_and_only_staff_read(client, engine, ids):
    prop, party = _potential(client, engine, ids)
    for account in (ids.ACC_AMINA, ids.ACC_REVIEWER):
        _refused(engine, lambda key, a=account: _say(client, ids, prop, party, key=key, account=a),
                 403, "ROLE_NOT_PERMITTED")
    _made(_say(client, ids, prop, party, account=ids.ACC_ADMIN))
    assert _list(client, ids, prop, ids.ACC_REVIEWER).status_code == 200
    assert _list(client, ids, prop, ids.ACC_AMINA).status_code == 403
    r = client.get(PATH.format(property_id=prop))
    assert r.status_code == 401


def test_the_price_is_on_the_floor_of_every_outward_answer():
    from turab.dto.boundaries import NEVER_SERIALIZED
    from turab.observability import REDACTED, redact

    assert "expected_price_dzd" in NEVER_SERIALIZED
    assert redact({"expected_price_dzd": 5}) == {"expected_price_dzd": REDACTED}


# --- two at once --------------------------------------------------------------------------------

def test_a_statement_waits_for_whoever_holds_the_property(client, engine, ids):
    """An approval locks the property; a refusal said during it is recorded after it."""
    prop, party = _potential(client, engine, ids)
    done = []
    with engine.connect() as holder:
        holder.execute(text("SELECT 1 FROM turab.properties WHERE property_id = :p "
                            "FOR NO KEY UPDATE"), {"p": prop})
        thread = threading.Thread(target=lambda: done.append(
            _say(client, ids, prop, party, "NOT_WILLING")))
        thread.start()
        _wait_for_a_lock_wait(engine)
        assert not done
        holder.rollback()
        thread.join(30)
    _made(done[0])
