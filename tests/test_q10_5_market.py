"""Q10-5: the comparison's two questions, kept beside the request and counted by the report.

"How long have you been searching, and how many suitable properties did you find in the last 30
days?" The answers are indicative: the pilot's judgement does not use them.

Ref: `docs/gate/PILOT_RULE.md` §5; the Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_Q10-5_market_statement.md`), whose rule each test names.

HTTP tests commit to the shared test database: each uses a request of its own.
"""
from __future__ import annotations

import hashlib
import pathlib
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import yaml
from fastapi.testclient import TestClient

from tests.test_slice4_step7 import _all, _one, _request
from tests.test_slice8_step4 import _key_count, _snapshot
from tests.test_slice10_step3 import _rate, lab  # noqa: F401 (a fixture)
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADDENDUM = ROOT / "docs" / "contract" / "addenda" / "ADD-Q10-5_market_statement.yaml"
PATH = "/requests/{request_id}/market-statement"
RECORD = "postRequestsRequestIdMarketStatement"
SINCE = ("LESS_THAN_1_MONTH", "1_TO_3_MONTHS", "3_TO_12_MONTHS", "MORE_THAN_12_MONTHS",
         "NOT_SAID")


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(RecordingAuditSink()))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def _post(client, account, request, body, key=None):
    headers = {"Idempotency-Key": key or str(uuid.uuid4())}
    if account is not None:
        headers["Authorization"] = f"Bearer {account}"
    return client.post(PATH.format(request_id=request), json=body, headers=headers)


def _made(response):
    assert response.status_code == 201, response.text
    return response.json()


def _refused(client, engine, account, request, body, status, code):
    key, before = str(uuid.uuid4()), _snapshot(engine)
    response = _post(client, account, request, body, key)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
    assert _snapshot(engine) == before, "a refusal writes nothing"
    assert _key_count(engine, key) == 0, "a refusal consumes no key"


# --- the operation, as approved -----------------------------------------------------------------

def test_the_addendum_is_bound_and_the_operation_is_for_staff():
    from turab.api.routes.market import MarketStatementInput
    from turab.auth.contract import build_policy_table

    doc = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))
    delta = ROOT / doc["addendum"]["delta_document"]
    assert hashlib.sha256(delta.read_bytes()).hexdigest() == doc["addendum"]["delta_sha256"]
    policy = build_policy_table().get(RECORD)
    assert {r.value for r in policy.roles} == {"ADMIN", "OPERATOR"} and policy.requires_idempotency
    given = doc["components"]["schemas"]["MarketStatementInput"]
    fields = MarketStatementInput.model_fields
    assert set(fields) == set(given["properties"])
    assert {n for n, f in fields.items() if f.is_required()} == set(given["required"])
    assert tuple(given["properties"]["searching_since"]["enum"]) == SINCE


# --- what is recorded (rules 1 to 4) -------------------------------------------------------------

def test_a_market_statement_is_recorded_whole_and_changes_nothing_else(client, engine, ids):
    """Rule 4: not the request, its version, its freshness, a claim or a task."""
    request = _request(engine, ids)
    before = _snapshot(engine)
    said = datetime(2026, 12, 1, 9, 30, tzinfo=UTC)
    body = _made(_post(client, ids.ACC_OPERATOR, request, {
        "searching_since": "3_TO_12_MONTHS", "suitable_found_30_days": 2,
        "stated_at": said.isoformat()}))
    after = _snapshot(engine)
    assert {t for t in before if before[t] != after[t]} == {
        "request_market_statements", "audit_log", "idempotency_records"}
    [row] = _all(engine, """
        SELECT market_statement_id::text AS id, searching_since AS since,
               suitable_found_30_days AS found, stated_at, recorded_by_account_id AS by
          FROM turab.request_market_statements WHERE request_id = :r""", r=request)
    assert row == {"id": body["market_statement_id"], "since": "3_TO_12_MONTHS", "found": 2,
                   "stated_at": said, "by": ids.ACC_OPERATOR}
    assert datetime.fromisoformat(body.pop("recorded_at")).tzinfo is not None
    assert datetime.fromisoformat(body.pop("stated_at")) == said
    assert body == {"market_statement_id": row["id"], "request_id": str(request),
                    "searching_since": "3_TO_12_MONTHS", "suitable_found_30_days": 2}


@pytest.mark.parametrize("since", SINCE)
def test_every_answer_and_a_silence_are_kept(client, engine, ids, since):
    """What was not said is null, and never 0; said now, if no time is given."""
    body = _made(_post(client, ids.ACC_ADMIN, _request(engine, ids), {"searching_since": since}))
    assert (body["searching_since"], body["suitable_found_30_days"]) == (since, None)
    assert _all(engine, """
        SELECT searching_since AS since, suitable_found_30_days AS found
          FROM turab.request_market_statements WHERE market_statement_id = :i""",
                i=body["market_statement_id"]) == [{"since": since, "found": None}]
    age = datetime.now(UTC) - datetime.fromisoformat(body["stated_at"])
    assert timedelta(0) <= age < timedelta(minutes=1)


def test_none_found_is_an_answer(client, engine, ids):
    body = _made(_post(client, ids.ACC_OPERATOR, _request(engine, ids),
                       {"searching_since": "NOT_SAID", "suitable_found_30_days": 0}))
    assert body["suitable_found_30_days"] == 0


@pytest.mark.parametrize("status", ["RAW", "ACTIVE", "CLOSED"])
def test_a_request_in_any_state_takes_a_market_statement(client, engine, ids, status):
    _made(_post(client, ids.ACC_OPERATOR, _request(engine, ids, status=status),
                {"searching_since": "NOT_SAID"}))


def test_a_correction_is_one_more_statement(client, engine, ids):
    request = _request(engine, ids)
    for found in (5, 0):
        _made(_post(client, ids.ACC_OPERATOR, request,
                    {"searching_since": "NOT_SAID", "suitable_found_30_days": found}))
    assert _one(engine, "SELECT count(*) FROM turab.request_market_statements "
                        "WHERE request_id = :r", r=request) == 2


def test_the_key_replays_and_refuses_another_market_statement(client, engine, ids):
    request, key = _request(engine, ids), str(uuid.uuid4())
    first = _made(_post(client, ids.ACC_OPERATOR, request, {"searching_since": "NOT_SAID"}, key))
    before = _snapshot(engine)
    assert _made(_post(client, ids.ACC_OPERATOR, request,
                       {"searching_since": "NOT_SAID"}, key)) == first
    other = _post(client, ids.ACC_OPERATOR, request, {"searching_since": "1_TO_3_MONTHS"}, key)
    assert (other.status_code, other.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _snapshot(engine) == before


# --- what is refused (rules 2 and 5) -------------------------------------------------------------

@pytest.mark.parametrize("body", [
    {}, {"suitable_found_30_days": 1}, {"searching_since": "SOMETIME"},
    {"searching_since": None}, {"searching_since": "NOT_SAID", "suitable_found_30_days": None},
    {"searching_since": "NOT_SAID", "suitable_found_30_days": -1},
    {"searching_since": "NOT_SAID", "suitable_found_30_days": 1.5},
    {"searching_since": "NOT_SAID", "suitable_found_30_days": True},
    {"searching_since": "NOT_SAID", "suitable_found_30_days": "3"},
    {"searching_since": "NOT_SAID", "suitable_found_30_days": 2147483648},
    {"searching_since": "NOT_SAID", "stated_at": None},
    {"searching_since": "NOT_SAID", "stated_at": "2026-12-01T09:30:00"},
    {"searching_since": "NOT_SAID", "stated_at": "9998-01-01T00:00:00Z"}])
def test_a_market_statement_out_of_shape_is_422(client, engine, ids, body):
    _refused(client, engine, ids.ACC_OPERATOR, _request(engine, ids), body, 422,
             "VALIDATION_FAILED")


def test_no_free_text_is_taken(client, engine, ids):
    body = {"searching_since": "NOT_SAID", "note": "x"}
    request = _request(engine, ids)
    _refused(client, engine, ids.ACC_OPERATOR, request, body, 422, "VALIDATION_FAILED")
    [error] = _post(client, ids.ACC_OPERATOR, request, body).json()["field_errors"]
    assert (error["field"], error["code"]) == ("note", "UNKNOWN_FIELD")


def test_a_request_that_does_not_exist_is_404(client, engine, ids):
    _refused(client, engine, ids.ACC_OPERATOR, uuid.uuid4(), {"searching_since": "NOT_SAID"},
             404, "NOT_FOUND")


def test_a_rent_request_is_not_asked(client, engine, ids):
    """Rent is outside the pilot: the answer would be kept and never read."""
    _refused(client, engine, ids.ACC_OPERATOR, _request(engine, ids, intent="RENT"),
             {"searching_since": "NOT_SAID"}, 409, "REQUEST_NOT_A_PURCHASE")


@pytest.mark.parametrize("who, status, code", [
    ("ACC_BRAHIM", 403, "ROLE_NOT_PERMITTED"), ("ACC_REVIEWER", 403, "ROLE_NOT_PERMITTED"),
    (None, 401, "UNAUTHENTICATED")])
def test_only_staff_record_a_market_statement(client, engine, ids, who, status, code):
    """The customer of the request included (QP-2 (a))."""
    _refused(client, engine, getattr(ids, who) if who else None, _request(engine, ids),
             {"searching_since": "NOT_SAID"}, status, code)


def test_a_request_becomes_active_without_one(client, engine, ids):
    """QP-3 (a): a research question blocks no customer."""
    request = _request(engine, ids, status="QUALIFIED")
    r = client.post(f"/requests/{request}/state", json={"target_status": "ACTIVE"}, headers={
        "Authorization": f"Bearer {ids.ACC_OPERATOR}", "Idempotency-Key": str(uuid.uuid4())})
    assert r.status_code == 200, r.text


# --- the pilot report (rule 6) -------------------------------------------------------------------

def _said(lab, request, since="NOT_SAID", found=None, ago=1):  # noqa: F811
    lab.row("request_market_statements", "market_statement_id", request_id=request,
            searching_since=since, suitable_found_30_days=found, stated_at=lab.at(ago),
            recorded_by_account_id=lab.account)


def _market(asked=0, found=(0, 0), **since):
    return {"asked": asked, "searching_since": dict.fromkeys(SINCE, 0) | since,
            "found_suitable": _rate(*found)}


def test_nobody_asked_is_no_rate(lab):  # noqa: F811
    lab.request()
    assert lab.report()["market"] == _market()


def test_the_market_is_counted_over_the_requests_that_started_in_the_window(lab):  # noqa: F811
    _said(lab, lab.request(), "1_TO_3_MONTHS", 0)
    _said(lab, lab.request(), "1_TO_3_MONTHS", 1)
    _said(lab, lab.request(), "LESS_THAN_1_MONTH", 7)
    _said(lab, lab.request(), "MORE_THAN_12_MONTHS")           # one answer, not the other
    _said(lab, lab.request(), "3_TO_12_MONTHS", 0)
    _said(lab, lab.request())                                  # asked, and said nothing
    lab.request()                                              # not asked
    _said(lab, lab.request(active=(200,)), found=9)            # started before the window
    _said(lab, lab.request(status="QUALIFIED", active=()), found=9)  # never active
    _said(lab, lab.request(intent="RENT"), found=9)
    assert lab.report()["market"] == _market(6, (2, 4), **{
        "1_TO_3_MONTHS": 2, "LESS_THAN_1_MONTH": 1, "MORE_THAN_12_MONTHS": 1,
        "3_TO_12_MONTHS": 1, "NOT_SAID": 1})


def test_the_latest_said_counts_and_the_request_counts_once(lab):  # noqa: F811
    request = lab.request()
    _said(lab, request, "1_TO_3_MONTHS", 0, ago=2)
    _said(lab, request, "LESS_THAN_1_MONTH", 4, ago=5)         # entered later, said earlier
    assert lab.report()["market"] == _market(1, (0, 1), **{"1_TO_3_MONTHS": 1})
    _said(lab, request, "NOT_SAID", 3, ago=2)                  # corrected, the same moment
    assert lab.report()["market"] == _market(1, (1, 1), NOT_SAID=1)


def test_the_market_moves_no_other_number(lab):  # noqa: F811
    """Rule 6: it is read beside the measure, and decides nothing."""
    request = lab.request()
    before = lab.report()
    _said(lab, request, "LESS_THAN_1_MONTH", 4)
    after = lab.report()
    assert before.pop("market") != after.pop("market")
    for out in (before, after):
        del out["as_of"], out["window"]
    assert before == after


def test_the_market_comes_last(lab):  # noqa: F811
    out = lab.report()
    assert list(out)[-1] == "market" and out["definitions_version"] == "pilot-0.3.0"
