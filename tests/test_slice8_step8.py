"""Slice 8, step 8: `GET /requests/{id}` shows a number as it is stored.

Ref: `docs/gate/SLICE_8_STEP7_DELIVERY.md` §3, which named the limit: a
criterion's value, and the values in its provenance, were stored exactly and
read through doubles. Recommended as a step of its own; decided by the user on
2026-12-26.

- **Pinned** (`test_pinned_*`): what the read answers before the change and
  must still answer. They pass on the tree before it.
- **Exact** (`test_exact_*`): what the change makes right: the value, the
  recorded value and the replaced one, and a number no double holds, which a
  row stored before step 7 may carry and which made the read answer `500`.

The last group fails on the tree before the change, by an assertion.

**Isolation:** as `test_slice8_step7`: each test builds its own request and
reads only what it built.
"""
from __future__ import annotations

import json
from decimal import Decimal

import pytest

from tests.test_slice4_step7 import _one
from tests.test_slice8_step6 import EXACT, _send, answering, client  # noqa: F401
from tests.test_slice8_step7 import BEYOND_A_DOUBLE, CODE, ROUTE, _criterion

SMALL = "0.10000000000000000001"


def _read(client, ids, request_id):
    return client.get(f"/requests/{request_id}",
                      headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})


def _numbers_as_text(response):
    """The body with each non-integer number as the digits it was written in."""
    return json.loads(response.text, parse_float=lambda digits: f"number {digits}")


def _written(client, engine, ids, *values):
    """A request whose one criterion took each of `values` in turn."""
    target, criterion = ROUTE.target(engine, ids), None
    for value in values:
        response = _send(client, engine, ROUTE, target, _criterion(value, criterion_id=criterion),
                         ids.ACC_OPERATOR)
        assert response.status_code == 201, response.text[:300]
        criterion = response.json()["request_criterion_id"]
    return target


def _stored_in_sql(engine, ids, value: str):
    """A criterion and its provenance as an earlier tree stored them: in SQL,
    since the routes now refuse such a number."""
    target = ROUTE.target(engine, ids)
    _one(engine, """INSERT INTO turab.request_criteria
                        (request_id, criterion_code, importance, operator, value, sort_order)
                    VALUES (:r, :c, 'PREFERRED', 'GTE', CAST(:v AS jsonb), 100)
                    RETURNING request_criterion_id""", r=target, c=CODE, v=value)
    _one(engine, """INSERT INTO turab.claims (request_id, attribute_code, claimed_value,
                                              asserted_by_party_id, recorded_by_account_id)
                    VALUES (:r, :c, jsonb_build_object('value', CAST(:v AS jsonb)), :p, :a)
                    RETURNING claim_id""",
         r=target, c=f"criterion.{CODE}", v=value, p=ids.AMINA, a=ids.ACC_OPERATOR)
    return target


# --- pinned ------------------------------------------------------------------------------------

@pytest.mark.parametrize("value", ["80", "1.5", '"مئة"', "true", '["A", 2.5]',
                                   '{"max": 9, "min": 0.5}'])
def test_pinned_a_value_every_reader_holds_is_answered_as_before(client, engine, ids, value):
    """Its value, and the body's form: compact, Arabic unescaped."""
    response = _read(client, ids, _written(client, engine, ids, value))
    assert (response.status_code, response.headers["content-type"]) == (200, "application/json")
    body = response.json()
    assert [c["value"] for c in body["criteria"]] == [json.loads(value)]
    assert [(p["value"]["value"], p["previous"]) for p in body["provenance"]] == [
        (json.loads(value), None)]
    assert response.text == json.dumps(body, ensure_ascii=False, separators=(",", ":"))


def test_pinned_a_request_without_criteria_or_provenance(client, engine, ids):
    body = _read(client, ids, ROUTE.target(engine, ids)).json()
    assert (body["criteria"], body["provenance"]) == ([], [])


def test_pinned_a_claim_without_an_observation_has_no_previous_value(client, engine, ids):
    body = _read(client, ids, _stored_in_sql(engine, ids, "5")).json()
    assert [(p["value"], p["previous"]) for p in body["provenance"]] == [({"value": 5}, None)]


def test_pinned_an_integer_of_4300_digits_is_answered_in_digits(client, engine, ids):
    value = "1" + "0" * 4299
    response = _read(client, ids, _written(client, engine, ids, value))
    assert response.status_code == 200
    assert response.json()["criteria"][0]["value"] == int(value)


# --- exact -------------------------------------------------------------------------------------

@pytest.mark.parametrize("value", [EXACT, SMALL, "9007199254740993.5", "400.10"])
def test_exact_a_criterion_is_answered_in_its_stored_digits(client, engine, ids, value):
    body = _numbers_as_text(_read(client, ids, _written(client, engine, ids, value)))
    assert [c["value"] for c in body["criteria"]] == [f"number {value}"]


def test_exact_a_number_inside_a_value(client, engine, ids):
    target = _written(client, engine, ids, '{"max": %s, "min": [%s]}' % (EXACT, SMALL))
    body = _numbers_as_text(_read(client, ids, target))
    assert body["criteria"][0]["value"] == {"max": f"number {EXACT}", "min": [f"number {SMALL}"]}


def test_exact_the_provenance_answers_the_recorded_value(client, engine, ids):
    body = _numbers_as_text(_read(client, ids, _written(client, engine, ids, EXACT)))
    assert [p["value"]["value"] for p in body["provenance"]] == [f"number {EXACT}"]


def test_exact_the_provenance_answers_the_value_replaced(client, engine, ids):
    body = _numbers_as_text(_read(client, ids, _written(client, engine, ids, EXACT, SMALL)))
    assert [p["previous"] and p["previous"]["value"] for p in body["provenance"]] == [
        None, f"number {EXACT}"]


def test_exact_the_finest_number_is_answered(client, engine, ids):
    response = _read(client, ids, _written(client, engine, ids, "1e-16383"))
    [criterion] = json.loads(response.text, parse_float=Decimal)["criteria"]
    assert criterion["value"] == Decimal("1e-16383")


def test_exact_a_number_beyond_a_double_stored_earlier_is_read(answering, engine, ids):
    response = _read(answering, ids, _stored_in_sql(engine, ids, BEYOND_A_DOUBLE))
    assert response.status_code == 200, response.text[:300]
    body = _numbers_as_text(response)
    assert body["criteria"][0]["value"] == f"number {BEYOND_A_DOUBLE}"
    assert body["provenance"][0]["value"] == {"value": f"number {BEYOND_A_DOUBLE}"}
