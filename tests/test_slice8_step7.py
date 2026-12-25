"""Slice 8, step 7 (Q-C4): exact parsing on `POST /requests/{id}/criteria`.

Ref: the Slice 8 plan (`docs/gate/SLICE_8_PLAN.md`) Q-C4, decided yes by the
user on 2026-12-25, after the slice's closure; `SLICE_8_STEP6_DELIVERY.md` §4,
which measured it: a `sort_order` of `1e-400` stored as 0, a `value` of
`0.10000000000000000001` as `0.1`. The change is step 6's, on a fifth route.

- **Pinned** (`test_pinned_*`): what the route answers before the change and
  must still answer. They pass on the tree before it.
- **Q-C4** (`test_q_c4_*`): what the change makes right on this route: the
  `sort_order`, the `value` stored, answered, fingerprinted and, when a
  criterion is changed, recorded in the provenance as it was.
- **Range** (`test_range_*`): a defect of steps 3 and 6 found while preparing
  this one. `POST /requests` and the conversion stored a number beyond a
  double's range, which FastAPI's floats had refused; one written with a
  fraction made every later `GET /requests/{id}` answer `500`. Refused again.

The last two groups fail on the tree before the change, by an assertion.

**Isolation:** as `test_slice8_step6`: each test builds its own request and
reads only what it built.
"""
from __future__ import annotations

import json
import uuid
from decimal import Decimal

import pytest

from tests.test_slice4_step7 import _all, _one
from tests.test_slice8_step4 import _key_count, _snapshot
from tests.test_slice8_step6 import (EXACT, HUGE_EXPONENT, ROUTES, Route, _answer, _body,
                                     _criterion_request, _refused, _request_row, _send,
                                     _shape, _stored, answering, client)  # noqa: F401

CODE = "BUILT_AREA_MIN"

#: The criteria route, its `sort_order` the field: step 6's helpers drive it.
ROUTE = Route(
    "POST /requests/{id}/criteria", "POST", "sort_order", _request_row,
    lambda rid: f"/requests/{rid}/criteria",
    '{"criterion_code": "BUILT_AREA_MIN", "importance": "PREFERRED", "operator": "GTE", '
    '"value": 80, "sort_order": %s}', "request_criteria", "request_criterion_id", True)

#: 10**400 and a half: `numeric` holds it, Python reads it back as infinity.
BEYOND_A_DOUBLE = "1" + "0" * 400 + ".5"


def _criterion(value: str, sort_order: int = 100, criterion_id=None) -> bytes:
    change = f'"request_criterion_id": "{criterion_id}", ' if criterion_id else ""
    return (f'{{{change}"criterion_code": "{CODE}", "importance": "PREFERRED", '
            f'"operator": "GTE", "value": {value}, "sort_order": {sort_order}}}').encode()


def _stored_value(engine, criterion_id):
    [row] = _all(engine, """SELECT value::text AS v, jsonb_typeof(value) AS t
                              FROM turab.request_criteria WHERE request_criterion_id = :c""",
                 c=criterion_id)
    return row["v"], row["t"]


def _exactly(response):
    return json.loads(response.text, parse_float=Decimal)


# --- pinned ------------------------------------------------------------------------------------

@pytest.mark.parametrize("literal, held", [
    ("0", 0), ("7", 7), ("-32768", -32768), ("32767", 32767), ("1.0", 1), ("5e0", 5),
    ("-0.0", 0), ("32767.0", 32767)])
def test_pinned_a_sort_order_is_stored_as_its_value(client, engine, ids, literal, held):
    assert _stored(client, engine, ids, ROUTE, literal) == held


@pytest.mark.parametrize("literal", ["-32769", "32768", "true", '"5"', "12.5", "1e400", "null",
                                     HUGE_EXPONENT])
def test_pinned_a_sort_order_that_is_no_smallint_is_refused(client, engine, ids, literal):
    """Nothing written in any table, the key free. (The field: below.)"""
    assert _refused(client, engine, ROUTE, ROUTE.target(engine, ids), _body(ROUTE, literal),
                    ids.ACC_OPERATOR)[:2] == (422, "VALIDATION_FAILED")


@pytest.mark.parametrize("literal", ["32768", "true", "12.5", "null"])
def test_pinned_the_refusal_names_the_field(client, engine, ids, literal):
    assert _refused(client, engine, ROUTE, ROUTE.target(engine, ids), _body(ROUTE, literal),
                    ids.ACC_OPERATOR)[2] == [("sort_order", "VALIDATION_FAILED")]


@pytest.mark.parametrize("raw, fields", [
    ((ROUTE.template % "5").replace("{", '{"zz": 1, ', 1), [("zz", "UNKNOWN_FIELD")]),
    ("[]", [("", "VALIDATION_FAILED")]), ('"x"', [("", "VALIDATION_FAILED")]),
    ("{}", [(f, "VALIDATION_FAILED") for f in ("criterion_code", "importance", "operator",
                                               "value")])],
    ids=["unknown key", "an array", "a string", "an empty object"])
def test_pinned_a_body_that_is_not_the_model_is_refused_whole(client, engine, ids, raw, fields):
    assert _refused(client, engine, ROUTE, ROUTE.target(engine, ids), raw.encode(),
                    ids.ACC_OPERATOR) == (422, "VALIDATION_FAILED", fields)


@pytest.mark.parametrize("raw, content_type", [
    (b"", "application/json"), (_body(ROUTE, "5"), "text/plain"), (_body(ROUTE, "5"), None)],
    ids=["an empty body", "text/plain", "no Content-Type"])
def test_pinned_an_empty_body_or_one_not_declared_json_is_refused(client, engine, ids, raw,
                                                                  content_type):
    assert _refused(client, engine, ROUTE, ROUTE.target(engine, ids), raw, ids.ACC_OPERATOR,
                    content_type=content_type) == (422, "VALIDATION_FAILED",
                                                   [("", "VALIDATION_FAILED")])


@pytest.mark.parametrize("raw, status", [
    (b"{", 422), (b'{"zz": "\xff"}', 400), (b"[" * 100000, 400)],
    ids=["not JSON", "a string not UTF-8", "nested too deeply"])
def test_pinned_a_body_that_does_not_parse_is_refused_before_the_key(client, engine, ids, raw,
                                                                     status):
    assert _refused(client, engine, ROUTE, ROUTE.target(engine, ids), raw,
                    ids.ACC_OPERATOR)[:2] == (status, "VALIDATION_FAILED")


def test_pinned_the_order_parsing_authentication_the_model_the_role_the_scope(client, engine, ids):
    target = ROUTE.target(engine, ids)
    good, fraction = _body(ROUTE, "5"), _body(ROUTE, "12.5")
    refused = (422, "VALIDATION_FAILED")
    assert _answer(client, engine, ROUTE, target, b"{", None) == refused
    assert _answer(client, engine, ROUTE, target, fraction, None) == (401, "UNAUTHENTICATED")
    assert _answer(client, engine, ROUTE, target, fraction, ids.ACC_REVIEWER) == refused
    assert _answer(client, engine, ROUTE, target, good, ids.ACC_REVIEWER) == (
        403, "ROLE_NOT_PERMITTED")
    absent = uuid.uuid4()
    assert _answer(client, engine, ROUTE, absent, fraction, ids.ACC_OPERATOR) == refused
    scope = _answer(client, engine, ROUTE, absent, good, ids.ACC_OPERATOR)
    assert scope[0] in (403, 404) and scope != refused


@pytest.mark.parametrize("value, text_, kind", [
    ("80", "80", "number"), ("1.5", "1.5", "number"), ('"x"', '"x"', "string"),
    ("true", "true", "boolean"), ('["A", 2.5]', '["A", 2.5]', "array"),
    ('{"max": 9, "min": 0.5}', '{"max": 9, "min": 0.5}', "object")])
def test_pinned_a_value_of_each_kind_is_stored_and_answered(client, engine, ids, value, text_,
                                                            kind):
    response = _send(client, engine, ROUTE, ROUTE.target(engine, ids), _criterion(value),
                     ids.ACC_OPERATOR)
    assert response.status_code == 201, response.text
    assert response.json()["value"] == json.loads(value)
    assert _stored_value(engine, response.json()["request_criterion_id"]) == (text_, kind)


def test_pinned_a_key_replays_its_body_and_refuses_another(client, engine, ids):
    target, key = ROUTE.target(engine, ids), str(uuid.uuid4())

    def send(value):
        return _send(client, engine, ROUTE, target, _criterion(value), ids.ACC_OPERATOR, key=key)

    first = send("1.5")
    assert first.status_code == 201, first.text
    replay = send("1.5")
    assert (replay.status_code, _exactly(replay)) == (201, _exactly(first))
    for other in ("1.25", '"1.5"'):
        assert _shape(send(other))[:2] == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _one(engine, "SELECT count(*) FROM turab.request_criteria WHERE request_id = :r",
                r=target) == 1


@pytest.mark.parametrize("value", ["1e4300", "1e131072", HUGE_EXPONENT, "1e400",
                                   BEYOND_A_DOUBLE, "-" + BEYOND_A_DOUBLE],
                         ids=["1e4300", "1e131072", "huge", "1e400", "beyond", "-beyond"])
def test_pinned_a_value_beyond_every_reader_is_refused(answering, engine, ids, value):
    assert _refused(answering, engine, ROUTE, ROUTE.target(engine, ids), _criterion(value),
                    ids.ACC_OPERATOR)[:2] == (422, "VALIDATION_FAILED")


# --- Q-C4 --------------------------------------------------------------------------------------

@pytest.mark.parametrize("literal", ["1e-400", "1.0000000000000001", "0.99999999999999999"])
def test_q_c4_a_sort_order_that_is_not_an_integer_is_refused_before_the_key(client, engine, ids,
                                                                            literal):
    assert _refused(client, engine, ROUTE, ROUTE.target(engine, ids), _body(ROUTE, literal),
                    ids.ACC_OPERATOR) == (422, "VALIDATION_FAILED",
                                          [("sort_order", "VALIDATION_FAILED")])


@pytest.mark.parametrize("value", [EXACT, "9007199254740993.5", "0.10000000000000000001"])
def test_q_c4_a_value_is_stored_answered_and_replayed_exactly(client, engine, ids, value):
    target, key = ROUTE.target(engine, ids), str(uuid.uuid4())
    first = _send(client, engine, ROUTE, target, _criterion(value), ids.ACC_OPERATOR, key=key)
    assert first.status_code == 201, first.text
    assert _stored_value(engine, first.json()["request_criterion_id"]) == (value, "number")
    assert _exactly(first)["value"] == Decimal(value)
    replay = _send(client, engine, ROUTE, target, _criterion(value), ids.ACC_OPERATOR, key=key)
    assert (replay.status_code, _exactly(replay)) == (201, _exactly(first))


def test_q_c4_a_key_reused_with_another_value_is_a_conflict(client, engine, ids):
    """Two numbers one double represents are two bodies."""
    target, key = ROUTE.target(engine, ids), str(uuid.uuid4())
    first = _send(client, engine, ROUTE, target, _criterion("0.1"), ids.ACC_OPERATOR, key=key)
    assert first.status_code == 201, first.text
    again = _send(client, engine, ROUTE, target, _criterion(EXACT), ids.ACC_OPERATOR, key=key)
    assert _shape(again)[:2] == (409, "IDEMPOTENCY_KEY_CONFLICT")


def test_q_c4_a_change_records_both_values_exactly(client, engine, ids):
    """The CHANGE branch: the new value is stored and answered as sent, and the
    provenance holds the value replaced as it was stored, not the nearest
    double."""
    target = ROUTE.target(engine, ids)
    first = _send(client, engine, ROUTE, target, _criterion(EXACT), ids.ACC_OPERATOR)
    assert first.status_code == 201, first.text
    criterion = first.json()["request_criterion_id"]
    new = "0.10000000000000000001"
    changed = _send(client, engine, ROUTE, target, _criterion(new, criterion_id=criterion),
                    ids.ACC_OPERATOR)
    assert changed.status_code == 201, changed.text
    assert _stored_value(engine, criterion) == (new, "number")
    assert _exactly(changed)["value"] == Decimal(new)
    [row] = _all(engine, """
        SELECT o.payload #>> ARRAY['before', c.attribute_code, 'value'] AS was,
               o.payload #>> ARRAY['after', c.attribute_code, 'value'] AS became,
               c.claimed_value ->> 'value' AS claimed
          FROM turab.claims c JOIN turab.observations o USING (observation_id)
         WHERE c.request_id = :r AND o.payload ? 'before'""", r=target)
    assert row == {"was": EXACT, "became": new, "claimed": new}


def test_q_c4_a_body_not_utf8_is_400(client, engine, ids):
    assert _refused(client, engine, ROUTE, ROUTE.target(engine, ids), b"\xff\xfe{}",
                    ids.ACC_OPERATOR) == (400, "VALIDATION_FAILED", [])


@pytest.mark.parametrize("raw, content_type", [
    (b"", "application/json"), (_body(ROUTE, "5"), "text/plain")],
    ids=["an empty body", "text/plain"])
def test_q_c4_a_body_that_is_no_json_is_refused_before_the_authentication(client, engine, ids,
                                                                          raw, content_type):
    assert _answer(client, engine, ROUTE, ROUTE.target(engine, ids), raw, None,
                   content_type=content_type) == (422, "VALIDATION_FAILED")


@pytest.mark.parametrize("value", ["1e-16384", '{"min": [1e-16384]}'])
def test_q_c4_a_value_finer_than_numeric_is_refused_on_its_field(answering, engine, ids, value):
    assert _refused(answering, engine, ROUTE, ROUTE.target(engine, ids), _criterion(value),
                    ids.ACC_OPERATOR) == (422, "VALIDATION_FAILED",
                                          [("value", "VALIDATION_FAILED")])


@pytest.mark.parametrize("value, held", [
    ("1" + "0" * 4299, "1" + "0" * 4299), ("1e-16383", "0." + "0" * 16382 + "1")],
    ids=["4300 digits", "1e-16383"])
def test_q_c4_a_value_at_the_limits_is_stored_changed_and_read(answering, engine, ids, value,
                                                               held):
    target = ROUTE.target(engine, ids)
    first = _send(answering, engine, ROUTE, target, _criterion(value), ids.ACC_OPERATOR)
    assert first.status_code == 201, first.text[:300]
    criterion = first.json()["request_criterion_id"]
    assert _stored_value(engine, criterion) == (held, "number")
    changed = _send(answering, engine, ROUTE, target, _criterion("5", criterion_id=criterion),
                    ids.ACC_OPERATOR)
    assert changed.status_code == 201, changed.text[:300]
    read = answering.get(f"/requests/{target}",
                         headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})
    assert read.status_code == 200, read.text[:300]


# --- a double's range: steps 3 and 6 ------------------------------------------------------------

@pytest.mark.parametrize("value", [BEYOND_A_DOUBLE, "-" + BEYOND_A_DOUBLE,
                                   '{"min": [%s]}' % BEYOND_A_DOUBLE, "1e400", "1e309"],
                         ids=["beyond", "-beyond", "nested", "1e400", "1e309"])
def test_range_post_requests_refuses_a_criterion_beyond_a_double(answering, engine, ids, value):
    assert _refused(answering, engine, ROUTES["POST /requests"], None,
                    _criterion_request(ids, value), ids.ACC_OPERATOR) == (
        422, "VALIDATION_FAILED", [("criteria.0.value", "VALIDATION_FAILED")])


@pytest.mark.parametrize("value", [BEYOND_A_DOUBLE, "1e400"], ids=["beyond", "1e400"])
def test_range_the_conversion_refuses_a_criterion_beyond_a_double(answering, engine, ids, value):
    from tests.test_slice8_step3 import _criterion_body, _ready

    lead, party, consent, _ = _ready(engine)
    key, before = str(uuid.uuid4()), _snapshot(engine)
    response = answering.post(
        f"/external-leads/{lead}/convert", content=_criterion_body(party, consent, value),
        headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}",
                 "Content-Type": "application/json", "Idempotency-Key": key})
    assert _shape(response)[:2] == (422, "VALIDATION_FAILED")
    assert _snapshot(engine) == before
    assert _key_count(engine, key) == 0


@pytest.mark.parametrize("value", ["1" + "0" * 308 + ".5", "1.7e308", "1" + "0" * 400],
                         ids=["1e308 and a half", "1.7e308", "1e400 in digits"])
def test_pinned_a_large_number_a_read_can_return_is_still_stored(answering, engine, ids, value):
    """Within a double's range a fraction stays; an integer written in digits
    is read back as an integer, up to 4300 digits, as FastAPI read it."""
    response = _send(answering, engine, ROUTES["POST /requests"], None,
                     _criterion_request(ids, value), ids.ACC_OPERATOR)
    assert response.status_code == 201, response.text[:300]
    read = answering.get(f"/requests/{response.json()['request_id']}",
                         headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})
    assert read.status_code == 200, read.text[:300]
