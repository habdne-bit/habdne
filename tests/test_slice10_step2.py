"""Slice 10 step 2: the two operations that answered an empty list (F10-4).

Ref: `docs/gate/SLICE_10_PLAN.md` §5.2, Q10-3 (decided by the user on
2026-12-26); the contract's `getReasonCodes` ("List active reason codes") and
`getBackofficeQueuesRequests` ("Requests requiring
qualification/reconfirmation"); Developer Reference Spec v0.1 §5.2, §15.1, §19.
"""
from __future__ import annotations

import datetime
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from turab.auth.audit import AccessAuditor, RecordingAuditSink
from turab.auth.contract import load_contract

CODES = "/reason-codes"
QUEUE = "/backoffice/queues/requests"
STAFF = ("ACC_ADMIN", "ACC_OPERATOR", "ACC_REVIEWER")


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture
def client(app_engine, sink):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(sink))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def _get(client, path, account):
    return client.get(path, headers={"Authorization": f"Bearer {account}"})


def _exec(engine, sql, **p):
    with engine.begin() as c:
        c.execute(text(sql), p)


def _all(engine, sql, **p):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(text(sql), p).mappings()]


# ======================================================================================
# The reason codes
# ======================================================================================

def _schema(path):
    return load_contract()["paths"][path]["get"]["responses"]["200"]["content"][
        "application/json"]["schema"]


@pytest.mark.parametrize("who", STAFF)
def test_every_active_code_in_the_contracts_shape(client, engine, ids, who):
    r = _get(client, CODES, getattr(ids, who))
    assert r.status_code == 200, r.text
    stored = _all(engine, "SELECT code, category, label_ar, label_en "
                          "FROM turab.reason_codes WHERE active")
    assert len(stored) >= 50
    assert _schema(CODES)["type"] == "array"
    fields = set(_schema(CODES)["items"]["properties"])
    assert all(set(item) == fields for item in r.json())
    assert r.json() == sorted(stored, key=lambda c: (c["category"], c["code"])), (
        "by category, then code")


def test_an_inactive_code_is_not_listed(client, engine, ids):
    code = f"TEST_{uuid.uuid4().hex[:8].upper()}"
    listed = lambda: code in {c["code"] for c in _get(client, CODES, ids.ACC_ADMIN).json()}  # noqa: E731
    _exec(engine, "INSERT INTO turab.reason_codes (code, category, label_ar, active) "
                  "VALUES (:c, 'TEST', 'رمز', true)", c=code)
    try:
        assert listed()
        _exec(engine, "UPDATE turab.reason_codes SET active = false WHERE code = :c", c=code)
        assert not listed()
    finally:
        _exec(engine, "DELETE FROM turab.reason_codes WHERE code = :c", c=code)


def test_a_code_without_an_english_label_keeps_the_contracts_types(client, engine, ids):
    """`label_en` is nullable in the table and a string in the contract: a
    missing one is left out, not sent as null."""
    code = f"TEST_{uuid.uuid4().hex[:8].upper()}"
    _exec(engine, "INSERT INTO turab.reason_codes (code, category, label_ar) "
                  "VALUES (:c, 'TEST', 'رمز')", c=code)
    try:
        [item] = [c for c in _get(client, CODES, ids.ACC_ADMIN).json() if c["code"] == code]
        assert item == {"code": code, "category": "TEST", "label_ar": "رمز"}
    finally:
        _exec(engine, "DELETE FROM turab.reason_codes WHERE code = :c", c=code)


def test_a_customer_does_not_read_the_codes(client, ids, sink):
    r = _get(client, CODES, ids.ACC_AMINA)
    assert (r.status_code, r.json()["code"]) == (403, "ROLE_NOT_PERMITTED")


# ======================================================================================
# The queue of requests
# ======================================================================================

def _threshold(engine):
    [row] = _all(engine, "SELECT (rules #>> '{freshness_threshold_days,request}')::int AS days "
                         "FROM turab.matching_policies WHERE active")
    return row["days"]


@pytest.fixture
def request_row(engine, ids):
    """A request in a stated status; `confirmed` is an SQL expression."""
    made = []

    def make(status, confirmed="NULL", created="now()"):
        with engine.begin() as c:
            request = c.execute(text(f"""
                INSERT INTO turab.requests (party_id, status, last_confirmed_at, created_at,
                                            management_mode, claim_status, closed_at)
                SELECT party_id, CAST(:s AS turab.request_status), {confirmed}, {created},
                       'ASSISTED', 'UNCLAIMED', CASE WHEN :s = 'CLOSED' THEN now() END
                  FROM turab.requests WHERE request_id = :r
                RETURNING request_id"""), {"s": status, "r": ids.REQ_AMINA}).scalar_one()
        made.append(request)
        return str(request)

    yield make
    for request in made:  # a request is never deleted (the frozen guard): closed instead
        _exec(engine, "UPDATE turab.requests SET status = 'CLOSED', closed_at = now() "
                      "WHERE request_id = :r", r=request)


def _queue(client, ids, who="ACC_OPERATOR"):
    r = _get(client, QUEUE, getattr(ids, who))
    assert r.status_code == 200, r.text
    assert set(r.json()) == {"items", "next_cursor"} and r.json()["next_cursor"] is None
    return r.json()["items"]


def _item(client, ids, request):
    found = [i for i in _queue(client, ids) if i["id"] == request]
    assert len(found) <= 1, "a request is listed once"
    return (found[0]["priority"], found[0]["reason"]) if found else None


FRESH = "clock_timestamp()"
OLD = "clock_timestamp() - make_interval(days => 400)"


@pytest.mark.parametrize("status, confirmed, expected", [
    ("NEEDS_CONFIRMATION", FRESH, ("HIGH", "NEEDS_CONFIRMATION")),
    ("NEEDS_CONFIRMATION", OLD, ("HIGH", "NEEDS_CONFIRMATION")),
    ("ACTIVE", OLD, ("HIGH", "REQUEST_STALE")),
    ("ACTIVE", "NULL", ("HIGH", "NEVER_CONFIRMED")),
    ("RAW", "NULL", ("NORMAL", "QUALIFICATION")),
    ("CONTACTED", "NULL", ("NORMAL", "QUALIFICATION")),
    ("QUALIFIED", OLD, ("NORMAL", "QUALIFICATION")),
    ("ACTIVE", FRESH, None), ("PAUSED", OLD, None), ("PAUSED", "NULL", None),
    ("CLOSED", OLD, None)])
def test_each_row_of_the_plans_table(client, ids, request_row, status, confirmed, expected):
    assert _item(client, ids, request_row(status, confirmed)) == expected


def test_the_table_covers_every_status_of_a_request(engine):
    """A status added later fails here instead of being silently left out."""
    [row] = _all(engine, "SELECT enum_range(NULL::turab.request_status)::text[] AS s")
    assert set(row["s"]) == {"RAW", "CONTACTED", "QUALIFIED", "ACTIVE", "NEEDS_CONFIRMATION",
                             "PAUSED", "CLOSED"}


def test_both_sides_of_the_threshold_agree_with_the_freshness_rule(engine, request_row):
    """The boundary, by the service with a pinned instant: exactly the
    threshold is still fresh, one microsecond more is stale, as
    `freshness.evaluate` and `stale_active_requests` say."""
    from sqlalchemy.orm import Session

    from turab.services import freshness, requests

    days = _threshold(engine)
    now = datetime.datetime(2026, 6, 1, tzinfo=datetime.timezone.utc)
    at = now - datetime.timedelta(days=days)
    past = at - datetime.timedelta(microseconds=1)
    edge = request_row("ACTIVE", f"timestamptz '{at.isoformat()}'")
    over = request_row("ACTIVE", f"timestamptz '{past.isoformat()}'")
    with Session(engine) as session:
        reasons = {i["id"]: i["reason"] for i in requests.queue(session, now=now)}
        assert (edge in reasons, reasons.get(over)) == (False, "REQUEST_STALE")
        for confirmed, state in ((at, "FRESH"), (past, "STALE")):
            assert freshness.evaluate(session, last_confirmed_at=confirmed,
                                      now=now).state.value == state
        stale = {str(r) for r in requests.stale_active_requests(session, now=now, limit=10**6)}
        assert (edge in stale, over in stale) == (False, True)


def test_the_queue_is_by_priority_then_age_then_id(client, ids, request_row):
    old = "timestamptz '2020-01-01 00:00:00+00'"
    normal = request_row("RAW", created="timestamptz '2019-01-01 00:00:00+00'")
    twins = sorted(request_row("ACTIVE", created=old) for _ in range(4))
    later = request_row("NEEDS_CONFIRMATION", created="timestamptz '2020-01-02 00:00:00+00'")
    items = _queue(client, ids)
    order = [i["id"] for i in items]
    assert [i for i in order if i in {normal, later, *twins}] == [*twins, later, normal]
    keys = [({"HIGH": 0, "NORMAL": 1}[i["priority"]],
             datetime.datetime.fromisoformat(i["created_at"]), i["id"]) for i in items]
    assert keys == sorted(keys)


def test_an_item_is_the_contracts_and_says_nothing_of_the_person(client, ids, request_row):
    request_row("RAW")
    items = _queue(client, ids, "ACC_REVIEWER")
    required = set(load_contract()["components"]["schemas"]["QueueItem"]["required"])
    assert items and all(set(i) == required | {"reason"} for i in items)
    assert {i["kind"] for i in items} == {"REQUEST"}


def test_the_queue_is_recorded_once_with_its_count_and_writes_nothing(client, engine, ids, sink,
                                                                      request_row):
    request_row("RAW")
    sink.clear()
    before = _all(engine, "SELECT to_jsonb(r)::text AS j FROM turab.requests r ORDER BY 1")
    items = _queue(client, ids)
    [record] = sink.records
    assert (record.event.value, record.resource_kind, record.result_count) == (
        "LIST", "REQUEST", len(items))
    assert not any(i["id"] in repr(record) for i in items), "a list access names no row"
    assert _all(engine, "SELECT to_jsonb(r)::text AS j FROM turab.requests r ORDER BY 1"
                ) == before, "a request read as stale is not moved by reading it"


def test_a_customer_does_not_read_the_queue(client, ids):
    r = _get(client, QUEUE, ids.ACC_AMINA)
    assert (r.status_code, r.json()["code"]) == (403, "ROLE_NOT_PERMITTED")
