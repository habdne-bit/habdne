"""Slice 8, step 6 (Q-C3): exact parsing on the four `JsonInteger` routes.

Ref: the Slice 8 plan (`docs/gate/SLICE_8_PLAN.md`) Q-C3 (decided: yes, under
the delegation of 2026-12-18, plan revision 12), M16.3 and M17
(`evidence/SLICE8-JSONINTEGER-ROUTES-MEASUREMENTS.txt`), sequence row 6;
`src/turab/api/exact_json.py` (`ExactJsonBody`, `validated`), as P2 built it
and step 3 first used it on the conversion.

**The four routes:** `POST /requests` (`budget_max_dzd`), `PATCH
/requests/{id}` (`budget_max_dzd`), `POST /properties/{id}/offers` and
`PATCH /offers/{id}` (`asking_price_dzd`).

**Two kinds of test, as Q-C3 asks ("each route's tests pinned first"):**
- **Pinned** (`test_pinned_*`): what each route answers today and must
  still answer after the change: the refusals of the body, with their
  status, code and fields; the order of the refusals against the caller's
  authorization; the replay and the conflict of a key; exact integers
  stored. They pass on the tree before the change; the before record shows
  it.
- **Q-C3** (`test_q_c3_*`): what M16.3 and M17 measured as wrong, now right:
  a number that is not an integer is refused before the key; an integral
  literal beyond double precision is stored as sent; the largest `bigint`
  written with a fraction is stored. With them, what exact parsing changes
  besides the numbers: a body not UTF-8 is `400`; an empty body or one not
  declared JSON is refused before the authentication; a criterion's value is
  stored exactly, and refused where a `jsonb` cannot hold it or give it
  back; the conversion refuses `text/plain`, and such a number, again. They
  fail on the tree before the change, by an assertion.

**Isolation.** HTTP tests commit to the shared test database: each test
builds its own property, offer and request, and reads only what it built.
The whole-schema snapshots hold because no other test writes while one runs.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Callable

import pytest
from fastapi.testclient import TestClient

from tests.test_slice3_public import _location, _offer, _property
from tests.test_slice4_step7 import _all, _one
from tests.test_slice8_step4 import _key_count, _snapshot
from turab.auth.audit import AccessAuditor, RecordingAuditSink

BIGINT_MAX = 2**63 - 1


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(RecordingAuditSink()))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


# --- the four routes ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Route:
    name: str
    method: str
    field: str
    #: (engine, ids) -> the id of the row the route writes or changes, made in SQL.
    target: Callable
    #: the path, given the target's id.
    path: Callable
    #: the body's JSON text around the field's literal: "%s" stands for it.
    template: str
    #: the table and key the field's column is read from, after a success.
    table: str
    key: str
    created: bool


def _request_row(engine, ids):
    return _one(engine, """
        INSERT INTO turab.requests (party_id, transaction_intent, intent, status,
                                    management_mode, claim_status, created_by_account_id)
        VALUES (:p, 'BUY', 'EXPLORING', 'RAW', 'ASSISTED', 'UNCLAIMED', :a)
        RETURNING request_id""", p=ids.AMINA, a=ids.ACC_OPERATOR)


def _property_row(engine, ids):
    return _property(engine, _location(engine))


def _offer_row(engine, ids):
    return _offer(engine, _property_row(engine, ids), ids.BRAHIM)


ROUTES = {
    "POST /requests": Route(
        "POST /requests", "POST", "budget_max_dzd", lambda engine, ids: None,
        lambda _: "/requests",
        '{"party_id": "f1000000-0000-4000-8000-000000000001", "transaction_intent": "BUY", '
        '"intent": "EXPLORING", "management_mode": "ASSISTED", "claim_status": "UNCLAIMED", '
        '"budget_max_dzd": %s}', "requests", "request_id", True),
    "PATCH /requests/{id}": Route(
        "PATCH /requests/{id}", "PATCH", "budget_max_dzd", _request_row,
        lambda rid: f"/requests/{rid}", '{"budget_max_dzd": %s}', "requests", "request_id",
        False),
    "POST /properties/{id}/offers": Route(
        "POST /properties/{id}/offers", "POST", "asking_price_dzd", _property_row,
        lambda pid: f"/properties/{pid}/offers",
        '{"party_id": "f1000000-0000-4000-8000-000000000002", "transaction_type": "SALE", '
        '"asking_price_dzd": %s}', "property_offers", "offer_id", True),
    "PATCH /offers/{id}": Route(
        "PATCH /offers/{id}", "PATCH", "asking_price_dzd", _offer_row,
        lambda oid: f"/offers/{oid}", '{"asking_price_dzd": %s}', "property_offers",
        "offer_id", False),
}
NAMES = list(ROUTES)


def _version(engine, route, target):
    if route.method != "PATCH":
        return {}
    return {"If-Match-Version": str(_one(
        engine, f"SELECT version FROM turab.{route.table} WHERE {route.key} = :t", t=target))}


def _send(client, engine, route, target, raw: bytes, account, *, key=None,
          content_type="application/json"):
    headers = {"Idempotency-Key": key or str(uuid.uuid4()), **_version(engine, route, target)}
    if content_type is not None:
        headers["Content-Type"] = content_type
    if account is not None:
        headers["Authorization"] = f"Bearer {account}"
    return client.request(route.method, route.path(target), content=raw, headers=headers)


def _body(route, literal: str) -> bytes:
    return (route.template % literal).encode()


def _written_id(route, target, response):
    return response.json()[route.key] if route.created else target


def _held(engine, route, row_id):
    return _one(engine, f"SELECT {route.field} FROM turab.{route.table} "
                        f"WHERE {route.key} = :i", i=row_id)


def _shape(response):
    """What a refusal says, without its trace: status, code, the fields."""
    body = response.json()
    fields = sorted((e.get("field"), e.get("code")) for e in body.get("field_errors") or ())
    return response.status_code, body.get("code"), fields


def _refused(client, engine, route, target, raw, account, **kw):
    """The refusal's shape; every table unchanged; the key free."""
    key = str(uuid.uuid4())
    before = _snapshot(engine)
    response = _send(client, engine, route, target, raw, account, key=key, **kw)
    assert response.status_code >= 400, response.text
    assert _snapshot(engine) == before, "a refusal writes nothing, in any table"
    assert _key_count(engine, key) == 0, "a refusal consumes no key"
    return _shape(response)


def _stored(client, engine, ids, route, literal):
    target = route.target(engine, ids)
    response = _send(client, engine, route, target, _body(route, literal), ids.ACC_OPERATOR)
    assert response.status_code == (201 if route.created else 200), response.text
    return _held(engine, route, _written_id(route, target, response))


def _field_refusal(route):
    return 422, "VALIDATION_FAILED", [(route.field, "VALIDATION_FAILED")]


EXACT = "0.1000000000000000055511151231257827021181583404541015625"


def _criterion_request(ids, value: str) -> bytes:
    return ('{"party_id": "%s", "transaction_intent": "BUY", "intent": "EXPLORING", '
            '"management_mode": "ASSISTED", "claim_status": "UNCLAIMED", "criteria": [{'
            '"criterion_code": "BUILT_AREA_MIN", "importance": "PREFERRED", "operator": "GTE", '
            '"value": %s}]}' % (ids.AMINA, value)).encode()


# --- pinned: what each route answers today, and still after the change -----------------------

@pytest.mark.parametrize("literal, held", [
    ("0", 0), ("9007199254740993", 9007199254740993), ("9223372036854775807", BIGINT_MAX),
    ("1.0", 1), ("5e0", 5), ("-0.0", 0)])
@pytest.mark.parametrize("name", NAMES)
def test_pinned_an_integer_is_stored_as_its_value(client, engine, ids, name, literal, held):
    """An integer, and a literal with a fraction whose value double precision
    holds, are stored as their value (M16.3, M17: the rows that were right)."""
    assert _stored(client, engine, ids, ROUTES[name], literal) == held


@pytest.mark.parametrize("literal", ["-1", "9223372036854775808", "true", '"5"', "12.5", "1e400"])
@pytest.mark.parametrize("name", NAMES)
def test_pinned_a_value_that_is_no_storable_integer_is_refused_on_its_field(
        client, engine, ids, name, literal):
    """Below 0, beyond `bigint`, a boolean, a string, a fraction, a literal
    beyond double precision: `422`, the field named, nothing written in any
    table, the key free."""
    route = ROUTES[name]
    assert _refused(client, engine, route, route.target(engine, ids), _body(route, literal),
                    ids.ACC_OPERATOR) == _field_refusal(route)


@pytest.mark.parametrize("name", NAMES)
def test_pinned_null_clears_where_the_contract_allows_it(client, engine, ids, name):
    """`null` is a value for the nullable budget and price; `OfferCreate`'s
    `asking_price_dzd` is not nullable: refused on its field."""
    route = ROUTES[name]
    if name == "POST /properties/{id}/offers":
        assert _refused(client, engine, route, route.target(engine, ids), _body(route, "null"),
                        ids.ACC_OPERATOR) == _field_refusal(route)
    else:
        assert _stored(client, engine, ids, route, "null") is None


def _not_the_model(route, case):
    if case == "unknown key":
        return route.template.replace("{", '{"zz": 1, ', 1) % "5"
    return {"an array": "[]", "a string": '"x"', "an empty object": "{}"}[case]


@pytest.mark.parametrize("case", ["unknown key", "an array", "a string", "an empty object"])
@pytest.mark.parametrize("name", NAMES)
def test_pinned_a_body_that_is_not_the_model_is_refused_whole(client, engine, ids, name, case):
    route = ROUTES[name]
    expected = {
        "unknown key": (422, "VALIDATION_FAILED", [("zz", "UNKNOWN_FIELD")]),
        "an array": (422, "VALIDATION_FAILED", [("", "VALIDATION_FAILED")]),
        "a string": (422, "VALIDATION_FAILED", [("", "VALIDATION_FAILED")]),
        "an empty object": {
            "POST /requests": (422, "VALIDATION_FAILED", [
                (f, "VALIDATION_FAILED") for f in ("claim_status", "intent", "management_mode",
                                                   "party_id", "transaction_intent")]),
            "POST /properties/{id}/offers": (422, "VALIDATION_FAILED", [
                ("party_id", "VALIDATION_FAILED"), ("transaction_type", "VALIDATION_FAILED")]),
        }.get(name, (422, "VALIDATION_FAILED", [])),
    }[case]
    assert _refused(client, engine, route, route.target(engine, ids),
                    _not_the_model(route, case).encode(), ids.ACC_OPERATOR) == expected


@pytest.mark.parametrize("case", ["an empty body", "text/plain", "no Content-Type",
                                  "application/xml"])
@pytest.mark.parametrize("name", NAMES)
def test_pinned_an_empty_body_or_one_not_declared_json_is_refused_by_the_model(
        client, engine, ids, name, case):
    """FastAPI's rule (`strict_content_type`): a body is JSON only under a JSON
    `Content-Type`; otherwise, or empty, the model refuses it whole."""
    route = ROUTES[name]
    raw, content_type = {
        "an empty body": (b"", "application/json"),
        "text/plain": (_body(route, "5"), "text/plain"),
        "no Content-Type": (_body(route, "5"), None),
        "application/xml": (_body(route, "5"), "application/xml"),
    }[case]
    assert _refused(client, engine, route, route.target(engine, ids), raw, ids.ACC_OPERATOR,
                    content_type=content_type) == (422, "VALIDATION_FAILED",
                                                   [("", "VALIDATION_FAILED")])


@pytest.mark.parametrize("content_type", ["application/merge-patch+json",
                                          "application/json; charset=utf-8"])
@pytest.mark.parametrize("name", NAMES)
def test_pinned_a_json_media_type_is_parsed(client, engine, ids, name, content_type):
    """`application/json` with its parameters, and any `application/*+json`."""
    route = ROUTES[name]
    target = route.target(engine, ids)
    response = _send(client, engine, route, target, _body(route, "7"), ids.ACC_OPERATOR,
                     content_type=content_type)
    assert response.status_code == (201 if route.created else 200), response.text
    assert _held(engine, route, _written_id(route, target, response)) == 7


def test_pinned_a_criterions_number_and_its_string_are_two_bodies(client, engine, ids):
    """`POST /requests`: under one key, a criterion's `1.5` and `"1.5"` are a
    conflict, not a replay (a JSON dump of the parsed body would make the
    number a string)."""
    route = ROUTES["POST /requests"]
    key = str(uuid.uuid4())
    first = _send(client, engine, route, None, _criterion_request(ids, "1.5"), ids.ACC_OPERATOR,
                  key=key)
    assert first.status_code == 201, first.text
    again = _send(client, engine, route, None, _criterion_request(ids, '"1.5"'),
                  ids.ACC_OPERATOR, key=key)
    assert _shape(again)[:2] == (409, "IDEMPOTENCY_KEY_CONFLICT")


@pytest.mark.parametrize("raw, status", [
    (b"{", 422), (b'{"zz": "\xff"}', 400), (b"[" * 100000, 400)],
    ids=["not JSON", "a string not UTF-8", "nested too deeply"])
@pytest.mark.parametrize("name", NAMES)
def test_pinned_a_body_that_does_not_parse_is_refused_before_the_key(
        client, engine, ids, name, raw, status):
    """Status and code: the field FastAPI named for a JSON syntax error was a
    byte position (`"1"`), not a field; exact parsing names none."""
    route = ROUTES[name]
    assert _refused(client, engine, route, route.target(engine, ids), raw,
                    ids.ACC_OPERATOR)[:2] == (status, "VALIDATION_FAILED")


def _answer(client, engine, route, target, raw, account, **kw):
    key = str(uuid.uuid4())
    response = _send(client, engine, route, target, raw, account, key=key, **kw)
    assert _key_count(engine, key) == 0
    return response.status_code, response.json().get("code")


@pytest.mark.parametrize("name", NAMES)
def test_pinned_the_order_parsing_authentication_the_model_the_role(client, engine, ids, name):
    """A body that does not parse is refused before the authentication; the
    model after it and before the role; each refusal before the key."""
    route = ROUTES[name]
    target = route.target(engine, ids)
    good, fraction = _body(route, "5"), _body(route, "12.5")
    assert _answer(client, engine, route, target, b"{", None) == (422, "VALIDATION_FAILED")
    assert _answer(client, engine, route, target, fraction, None) == (401, "UNAUTHENTICATED")
    assert _answer(client, engine, route, target, fraction, ids.ACC_REVIEWER) == (
        422, "VALIDATION_FAILED")
    assert _answer(client, engine, route, target, good, ids.ACC_REVIEWER) == (
        403, "ROLE_NOT_PERMITTED")


@pytest.mark.parametrize("name", [n for n in NAMES if ROUTES[n].method == "PATCH"])
def test_pinned_a_patch_judges_its_body_before_its_version(client, engine, ids, name):
    route = ROUTES[name]
    target = route.target(engine, ids)

    def without_version(raw, path_target=target):
        key = str(uuid.uuid4())
        response = client.request(route.method, route.path(path_target), content=raw, headers={
            "Authorization": f"Bearer {ids.ACC_OPERATOR}", "Content-Type": "application/json",
            "Idempotency-Key": key})
        assert _key_count(engine, key) == 0
        return _shape(response)

    assert without_version(_body(route, "12.5")) == _field_refusal(route)
    assert without_version(_body(route, "5"))[:2] == (428, "IF_MATCH_REQUIRED")
    assert without_version(_body(route, "12.5"), uuid.uuid4()) == _field_refusal(route)


@pytest.mark.parametrize("name", [n for n in NAMES if ROUTES[n].created])
def test_pinned_a_key_replays_its_body_and_refuses_another(client, engine, ids, name):
    """The fingerprint: the same body, or one with the same value written
    otherwise (`5.0` for `5`), replays the first answer; another value under
    the same key is a conflict; one row is written."""
    route = ROUTES[name]
    target = route.target(engine, ids)
    key = str(uuid.uuid4())

    def send(literal):
        return _send(client, engine, route, target, _body(route, literal), ids.ACC_OPERATOR,
                     key=key)

    first = send("5")
    assert first.status_code == 201, first.text
    for again in ("5", "5.0"):
        replay = send(again)
        assert (replay.status_code, replay.json()) == (first.status_code, first.json())
    assert _shape(send("6"))[:2] == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _key_count(engine, key) == 1
    assert _one(engine, f"SELECT count(*) FROM turab.{route.table} "
                        f"WHERE {route.key} = :i", i=first.json()[route.key]) == 1
    assert _held(engine, route, first.json()[route.key]) == 5


@pytest.mark.parametrize("name", [n for n in NAMES if ROUTES[n].method == "PATCH"])
def test_pinned_a_patch_is_idempotent_by_its_version(client, engine, ids, name):
    """`services.command`: a PATCH carries `If-Match-Version`, not a key;
    sent again with the version it was sent with, it is `409 STALE_VERSION`
    and applies nothing more."""
    route = ROUTES[name]
    target = route.target(engine, ids)
    version = _version(engine, route, target)
    headers = {"Authorization": f"Bearer {ids.ACC_OPERATOR}", "Content-Type": "application/json",
               "Idempotency-Key": str(uuid.uuid4()), **version}
    first = client.request(route.method, route.path(target), content=_body(route, "5"),
                           headers=headers)
    assert first.status_code == 200, first.text
    again = client.request(route.method, route.path(target), content=_body(route, "6"),
                           headers=headers)
    assert _shape(again)[:2] == (409, "STALE_VERSION")
    assert _held(engine, route, target) == 5


# --- Q-C3: what M16.3 and M17 measured as wrong ------------------------------------------------

@pytest.mark.parametrize("literal", ["1e-400", "1.0000000000000001", "0.99999999999999999"])
@pytest.mark.parametrize("name", NAMES)
def test_q_c3_a_number_that_is_not_an_integer_is_refused_before_the_key(
        client, engine, ids, name, literal):
    """M16.3, M17: stored as 0, 1 and 1. Not integers (JSON Schema 2020-12
    Validation 6.1.1, the value the text denotes): refused on the field,
    nothing written, the key free."""
    route = ROUTES[name]
    assert _refused(client, engine, route, route.target(engine, ids), _body(route, literal),
                    ids.ACC_OPERATOR) == _field_refusal(route)


@pytest.mark.parametrize("literal, held", [
    ("9007199254740993.0", 9007199254740993), ("9007199254740993e0", 9007199254740993),
    ("9223372036854775807.0", BIGINT_MAX), ("92233720368547758.07e2", BIGINT_MAX)])
@pytest.mark.parametrize("name", NAMES)
def test_q_c3_an_integer_written_with_a_fraction_or_exponent_is_stored_as_written(
        client, engine, ids, name, literal, held):
    """M16.3, M17: `9007199254740993.0` stored as `…992`, `9223372036854775807.0`
    refused. The value is the literal's, exactly."""
    assert _stored(client, engine, ids, ROUTES[name], literal) == held


@pytest.mark.parametrize("name", NAMES)
def test_q_c3_a_body_not_utf8_is_400_as_on_the_conversion(client, engine, ids, name):
    """FastAPI answered `\\xff\\xfe{}` 422 (its decoder guessed UTF-16) and a
    string not UTF-8 400; exact parsing classifies both 400 (RFC 8259 §8.1),
    as the conversion does (step 3)."""
    route = ROUTES[name]
    assert _refused(client, engine, route, route.target(engine, ids), b"\xff\xfe{}",
                    ids.ACC_OPERATOR) == (400, "VALIDATION_FAILED", [])


def test_q_c3_post_requests_stores_a_criterions_value_exactly(client, engine, ids):
    """`POST /requests` carries criteria: their values go through the exact
    jsonb writer of step 3, a JSON number as sent, not the nearest double."""
    route = ROUTES["POST /requests"]
    response = _send(client, engine, route, None, _criterion_request(ids, EXACT),
                     ids.ACC_OPERATOR)
    assert response.status_code == 201, response.text
    [row] = _all(engine, """SELECT value::text AS v, jsonb_typeof(value) AS t
                              FROM turab.request_criteria WHERE request_id = :r""",
                 r=response.json()["request_id"])
    assert row == {"v": EXACT, "t": "number"}


def test_q_c3_a_key_reused_with_another_criterion_value_is_a_conflict(client, engine, ids):
    """`0.1` and the exact value of the double nearest it are two numbers:
    under one key the second is a conflict, not a replay of the first."""
    route = ROUTES["POST /requests"]
    key = str(uuid.uuid4())
    first = _send(client, engine, route, None, _criterion_request(ids, "0.1"), ids.ACC_OPERATOR,
                  key=key)
    assert first.status_code == 201, first.text
    again = _send(client, engine, route, None, _criterion_request(ids, EXACT), ids.ACC_OPERATOR,
                  key=key)
    assert _shape(again)[:2] == (409, "IDEMPOTENCY_KEY_CONFLICT")


@pytest.mark.parametrize("content_type", ["text/plain", None])
def test_q_c3_the_conversion_again_refuses_a_body_not_declared_json(
        client, engine, ids, content_type):
    """Step 3 parsed the conversion's body under any `Content-Type`, so
    `text/plain` converted; FastAPI's rule refused it before. Restored:
    `422`, nothing written, the key free."""
    from tests.test_slice8_step3 import _criterion_body, _ready

    lead, party, consent, _ = _ready(engine)
    key = str(uuid.uuid4())
    headers = {"Authorization": f"Bearer {ids.ACC_OPERATOR}", "Idempotency-Key": key}
    if content_type:
        headers["Content-Type"] = content_type
    before = _snapshot(engine)
    response = client.post(f"/external-leads/{lead}/convert",
                           content=_criterion_body(party, consent, "1.5"), headers=headers)
    assert _shape(response) == (422, "VALIDATION_FAILED", [("", "VALIDATION_FAILED")])
    assert _snapshot(engine) == before
    assert _key_count(engine, key) == 0


@pytest.mark.parametrize("case", ["an empty body", "text/plain"])
@pytest.mark.parametrize("name", NAMES)
def test_q_c3_a_body_that_is_no_json_is_refused_before_the_authentication(
        client, engine, ids, name, case):
    """A change, for an anonymous caller only: `422`, as for malformed JSON,
    where FastAPI's model answered after the `401`. The dependency refuses
    what it cannot parse; it hands no route an unparsed body."""
    route = ROUTES[name]
    raw, content_type = {"an empty body": (b"", "application/json"),
                         "text/plain": (_body(route, "5"), "text/plain")}[case]
    assert _answer(client, engine, route, route.target(engine, ids), raw, None,
                   content_type=content_type) == (422, "VALIDATION_FAILED")


# --- the numbers an exact parser reads and a column cannot hold ----------------------------------
# Found while reviewing the step: FastAPI's floats turned these into infinity (refused) or 0, and
# an exact value reaches the database as written. Each must be a classified 422 before the key.

@pytest.fixture
def answering(app_engine):
    """A client that answers `500` where the application raises, so a test at the base
    fails by its assertion."""
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(RecordingAuditSink()))
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


HUGE_EXPONENT = "1e99999999999999999999"


@pytest.mark.parametrize("name", NAMES)
def test_pinned_a_budget_whose_exponent_no_decimal_holds_is_refused(answering, engine, ids, name):
    route = ROUTES[name]
    assert _refused(answering, engine, route, route.target(engine, ids),
                    _body(route, HUGE_EXPONENT), ids.ACC_OPERATOR)[:2] == (
        422, "VALIDATION_FAILED")


@pytest.mark.parametrize("value", ["1e4300", "1e131071", "1e131072", HUGE_EXPONENT])
def test_pinned_post_requests_refuses_a_criterion_beyond_every_store(answering, engine, ids,
                                                                     value):
    route = ROUTES["POST /requests"]
    assert _refused(answering, engine, route, None, _criterion_request(ids, value),
                    ids.ACC_OPERATOR)[:2] == (422, "VALIDATION_FAILED")


@pytest.mark.parametrize("value", ["1e-16384", "1.0e-16383", '{"min": [1e-16384]}'])
def test_q_c3_post_requests_refuses_a_criterion_finer_than_numeric(answering, engine, ids, value):
    """Stored as 0 by FastAPI's floats; `numeric` holds 16383 decimals."""
    route = ROUTES["POST /requests"]
    assert _refused(answering, engine, route, None, _criterion_request(ids, value),
                    ids.ACC_OPERATOR) == (
        422, "VALIDATION_FAILED", [("criteria.0.value", "VALIDATION_FAILED")])


@pytest.mark.parametrize("value, held", [
    ("1" + "0" * 4299, "1" + "0" * 4299), ("1e-16383", "0." + "0" * 16382 + "1")],
    ids=["4300 digits", "1e-16383"])
def test_q_c3_a_criterion_at_the_limits_is_stored_and_read_back(answering, engine, ids, value,
                                                                held):
    route = ROUTES["POST /requests"]
    response = _send(answering, engine, route, None, _criterion_request(ids, value),
                     ids.ACC_OPERATOR)
    assert response.status_code == 201, response.text[:300]
    request_id = response.json()["request_id"]
    assert _one(engine, "SELECT value::text FROM turab.request_criteria WHERE request_id = :r",
                r=request_id) == held
    read = answering.get(f"/requests/{request_id}",
                         headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})
    assert read.status_code == 200, read.text[:300]


@pytest.mark.parametrize("value", ["1e4300", "1e131071", "1e131072", "1e-16384", HUGE_EXPONENT])
def test_q_c3_the_conversion_refuses_a_criterion_no_jsonb_holds(answering, engine, ids, value):
    """Step 3 parsed the conversion's body exactly and answered `500` here
    (or, for `1e131071`, a `422` carrying Python's own message)."""
    from tests.test_slice8_step3 import _criterion_body, _ready

    lead, party, consent, _ = _ready(engine)
    key = str(uuid.uuid4())
    before = _snapshot(engine)
    response = answering.post(
        f"/external-leads/{lead}/convert", content=_criterion_body(party, consent, value),
        headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}",
                 "Content-Type": "application/json", "Idempotency-Key": key})
    assert (response.status_code, response.json()["code"],
            response.json().get("detail")) == (422, "VALIDATION_FAILED",
                                           "The request body failed validation.")
    assert _snapshot(engine) == before
    assert _key_count(engine, key) == 0
