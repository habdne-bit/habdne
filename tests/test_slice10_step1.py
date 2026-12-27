"""Slice 10 step 1: the customer's answer to an opportunity.

Ref: `docs/gate/SLICE_10_PLAN.md` §5.1, Q10-1 and Q10-2 (decided by the user on
2026-12-26); the contract's `postOpportunitiesOpportunityIdResponses`;
API_CONTRACTS v0.2 §4.11; Developer Reference Spec v0.1 §5.4, §20, §28;
CORRECTION-011 (`docs/contract/CORRECTION-011-response-reason.md`).

No new module is imported at module level, so the file collects at the step's
base and the before record measures each test.
"""
from __future__ import annotations

import json
import logging
import uuid

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_slice4_step7 import _all, _exec, _one
from tests.test_slice5_step4 import _opportunity
from tests.test_slice5_step5 import _close, _in_thread, _interactions, _row, _share, _watch
from turab.auth import contract as C
from turab.auth.audit import AccessAuditor, RecordingAuditSink

OPERATION = "postOpportunitiesOpportunityIdResponses"
KINDS = ("INTERESTED", "NEED_MORE_INFORMATION", "NOT_SUITABLE")
#: Spec §28, "Request feedback", written out here.
REASONS = ("PRICE", "LOCATION", "AREA", "CONDITION", "DOCUMENT", "OTHER")
#: A body the plan accepts for each answer.
BODY = {"INTERESTED": {"response": "INTERESTED"},
        "NEED_MORE_INFORMATION": {"response": "NEED_MORE_INFORMATION"},
        "NOT_SUITABLE": {"response": "NOT_SUITABLE", "reason_code": "PRICE"}}


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture
def client(app_engine, sink):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(sink))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def _answer(client, opportunity, body, account, key=None):
    return client.post(f"/opportunities/{opportunity}/responses", json=body,
                       headers={"Authorization": f"Bearer {account}",
                                "Idempotency-Key": key or str(uuid.uuid4())})


def _created(response):
    assert response.status_code == 201, response.text
    return response.json()


def _answers(engine, opportunity):
    return _all(engine, """
        SELECT opportunity_response_id, party_id, response::text AS response, reason_code,
               comment, responded_at
          FROM turab.opportunity_responses WHERE opportunity_id = :o
         ORDER BY responded_at, opportunity_response_id""", o=opportunity)


def _footprint(engine, opportunity, key):
    return {"row": _row(engine, opportunity), "answers": _answers(engine, opportunity),
            "interactions": _interactions(engine, opportunity),
            "audit": _one(engine, "SELECT coalesce(max(audit_id), 0) FROM turab.audit_log"),
            "key": _one(engine, "SELECT count(*) FROM turab.idempotency_records "
                                "WHERE idempotency_key = :k", k=key)}


def _refused(client, engine, opportunity, body, account, status, code):
    """The refusal, and nothing written: no answer, no change of the
    opportunity, no interaction, no audit row, no key consumed."""
    key = str(uuid.uuid4())
    before = _footprint(engine, opportunity, key)
    r = _answer(client, opportunity, body, account, key)
    assert (r.status_code, r.json().get("code")) == (status, code), r.text
    assert _footprint(engine, opportunity, key) == before, "a refusal writes nothing"
    return r.json()


@pytest.fixture
def shared(client, engine, ids):
    """One real opportunity of BRAHIM's request, shared (a fixture UPDATE)."""
    return _opportunity(client, engine, ids)


# ======================================================================================
# The answer
# ======================================================================================

@pytest.mark.parametrize("who, recorded_by", [
    ("ACC_BRAHIM", "CUSTOMER"), ("ACC_OPERATOR", "STAFF"), ("ACC_ADMIN", "STAFF")])
@pytest.mark.parametrize("kind", KINDS)
def test_each_answer_of_each_role_is_recorded(client, engine, ids, shared, kind, who,
                                              recorded_by):
    o, account = shared["opportunity"], getattr(ids, who)
    out = _created(_answer(client, o, BODY[kind], account))
    [stored] = _answers(engine, o)
    assert out == {"opportunity_response_id": str(stored["opportunity_response_id"]),
                   "response": kind}
    party = _one(engine, "SELECT party_id FROM turab.requests WHERE request_id = :r",
                 r=shared["request"])
    assert (stored["party_id"], stored["response"], stored["reason_code"]) == (
        party, kind, BODY[kind].get("reason_code"))

    [i] = _interactions(engine, o)
    assert i["interaction_type"] == ("INFO_REQUEST" if kind == "NEED_MORE_INFORMATION"
                                     else "OTHER")
    assert (i["party_id"], i["outcome_code"], i["summary"], i["channel"], i["occurred_at"]) == (
        party, BODY[kind].get("reason_code"), None, None, stored["responded_at"])
    assert i["operator_account_id"] == (account if recorded_by == "STAFF" else None)
    moved = kind != "NOT_SUITABLE"
    assert json.loads(i["metadata"]) == {
        "source_operation": OPERATION, "response": kind, "recorded_by": recorded_by,
        "status_before": "SHARED", "status_after": "ENGAGED" if moved else "SHARED"}


@pytest.mark.parametrize("kind", KINDS)
def test_q10_1_only_interest_and_a_question_engage(client, engine, ids, shared, kind):
    o = shared["opportunity"]
    before = _row(engine, o)
    _created(_answer(client, o, BODY[kind], ids.ACC_BRAHIM))
    after = _row(engine, o)
    [answer] = _answers(engine, o)
    at = _one(engine, "SELECT to_jsonb(responded_at)::text FROM turab.opportunity_responses "
                      "WHERE opportunity_response_id = :i", i=answer["opportunity_response_id"])
    engaged = kind != "NOT_SUITABLE"
    changed = {"last_activity_at": json.loads(at)}
    if engaged:
        changed |= {"status": "ENGAGED", "engaged_at": json.loads(at)}
    assert after == {**before, **changed}, "nothing else of the opportunity changes"


def test_an_engaged_opportunity_stays_engaged_whatever_comes_next(client, engine, ids, shared):
    o = shared["opportunity"]
    _created(_answer(client, o, BODY["INTERESTED"], ids.ACC_BRAHIM))
    first = _row(engine, o)
    for kind in ("NOT_SUITABLE", "NEED_MORE_INFORMATION", "INTERESTED"):
        _created(_answer(client, o, BODY[kind], ids.ACC_BRAHIM))
        now = _row(engine, o)
        assert (now["status"], now["engaged_at"]) == ("ENGAGED", first["engaged_at"])
    assert [a["response"] for a in _answers(engine, o)] == [
        "INTERESTED", "NOT_SUITABLE", "NEED_MORE_INFORMATION", "INTERESTED"]


def test_a_refusal_then_an_interest_engages(client, engine, ids, shared):
    _created(_answer(client, shared["opportunity"], BODY["NOT_SUITABLE"], ids.ACC_BRAHIM))
    _created(_answer(client, shared["opportunity"], BODY["INTERESTED"], ids.ACC_BRAHIM))
    assert _row(engine, shared["opportunity"])["status"] == "ENGAGED"


@pytest.mark.parametrize("validity", ["NEEDS_CONFIRMATION", "INVALID"])
def test_an_opportunity_that_is_not_valid_can_be_answered(client, engine, ids, shared, validity):
    _exec(engine, "UPDATE turab.opportunities SET validity_status = "
                  "CAST(:v AS turab.opportunity_validity) WHERE opportunity_id = :o",
          v=validity, o=shared["opportunity"])
    _created(_answer(client, shared["opportunity"], BODY["INTERESTED"], ids.ACC_BRAHIM))
    assert _row(engine, shared["opportunity"])["validity_status"] == validity


def _facts(engine, world):
    """The request, its criteria, the property, the offer, the match and its
    reviews, whole, as PostgreSQL renders them."""
    out = {}
    for table, key, value in (("requests", "request_id", world["request"]),
                              ("request_criteria", "request_id", world["request"]),
                              ("properties", "property_id", world["property"]),
                              ("property_offers", "offer_id", world["offer"]),
                              ("match_candidates", "match_id", world["match"]["match_id"]),
                              ("match_reviews", "match_id", world["match"]["match_id"])):
        out[table] = [r["j"] for r in _all(
            engine, f"SELECT to_jsonb(t)::text AS j FROM turab.{table} t WHERE {key} = :v "
                    "ORDER BY 1", v=value)]
    return out


def test_no_answer_rewrites_the_request_or_what_was_matched(client, engine, ids):
    """API_CONTRACTS §4.11: "never silently rewrites the REQUEST"."""
    world = _opportunity(client, engine, ids, criteria=[("LAND_AREA_MIN", "GTE", 100, "PREFERRED")])
    before = _facts(engine, world)
    assert all(before.values())
    tasks = _one(engine, "SELECT count(*) FROM turab.tasks")
    for reason in REASONS:
        _created(_answer(client, world["opportunity"],
                         {"response": "NOT_SUITABLE", "reason_code": reason}, ids.ACC_BRAHIM))
    for kind in KINDS:
        _created(_answer(client, world["opportunity"], BODY[kind], ids.ACC_OPERATOR))
    assert _facts(engine, world) == before
    assert _one(engine, "SELECT count(*) FROM turab.tasks") == tasks


# ======================================================================================
# The reason (Q10-2)
# ======================================================================================

@pytest.mark.parametrize("reason", REASONS)
@pytest.mark.parametrize("kind", KINDS)
def test_each_reason_is_kept_with_any_answer(client, engine, ids, shared, kind, reason):
    _created(_answer(client, shared["opportunity"],
                     {"response": kind, "reason_code": reason}, ids.ACC_BRAHIM))
    assert _answers(engine, shared["opportunity"])[0]["reason_code"] == reason


def test_a_refusal_without_a_reason_is_refused(client, engine, ids, shared):
    for account in (ids.ACC_BRAHIM, ids.ACC_OPERATOR):
        _refused(client, engine, shared["opportunity"], {"response": "NOT_SUITABLE"}, account,
                 422, "VALIDATION_FAILED")


@pytest.mark.parametrize("reason", ["BUYER_REJECTED", "TASK_INFORMATION_OBTAINED", "price",
                                    "NO_SUCH_CODE", ""])
def test_a_code_that_is_not_request_feedback_is_refused(client, engine, ids, shared, reason):
    body = _refused(client, engine, shared["opportunity"],
                    {"response": "NOT_SUITABLE", "reason_code": reason}, ids.ACC_BRAHIM,
                    422, "RESPONSE_REASON_NOT_ALLOWED")
    assert [e["field"] for e in body["field_errors"]] == ["reason_code"]


def test_the_six_are_the_seeded_category_and_other(engine):
    from turab.services import opportunity_responses

    seeded = {r["code"] for r in _all(engine, "SELECT code FROM turab.reason_codes "
                                              "WHERE category = 'REQUEST_FEEDBACK' AND active")}
    assert set(opportunity_responses.REASONS) == seeded | {"OTHER"} == set(REASONS)


# ======================================================================================
# Who may answer, and when
# ======================================================================================

def _concealed(client, opportunity, account):
    r = _answer(client, opportunity, BODY["INTERESTED"], account)
    body = r.json()
    body.pop("trace_id")
    return r.status_code, body


def test_the_customers_three_refusals_are_one_answer(client, engine, ids, sink, shared):
    """Unknown, another person's, and not yet shared: `404`, the same body."""
    unshared = _opportunity(client, engine, ids, share=False)["opportunity"]
    unknown = uuid.uuid4()
    first = _concealed(client, unknown, ids.ACC_BRAHIM)
    assert (first[0], first[1]["code"]) == (404, "NOT_FOUND")
    assert _concealed(client, unshared, ids.ACC_BRAHIM) == first
    assert _concealed(client, shared["opportunity"], ids.ACC_AMINA) == first
    assert not _answers(engine, unshared) and not _answers(engine, shared["opportunity"])
    refused = {r.resource_id for r in sink.records
               if r.event.value == "DENIED" and r.resource_kind == "OPPORTUNITY"}
    assert refused == {unknown, unshared, shared["opportunity"]}


def test_staff_are_told_an_unknown_opportunity_is_not_theirs(client, ids, sink):
    unknown = uuid.uuid4()
    r = _answer(client, unknown, BODY["INTERESTED"], ids.ACC_OPERATOR)
    assert (r.status_code, r.json()["code"]) == (403, "OBJECT_NOT_AUTHORIZED")
    [record] = [x for x in sink.records if x.resource_id == unknown]
    assert (record.event.value, record.resource_kind) == ("DENIED", "OPPORTUNITY")


def test_a_reviewer_does_not_record_answers(client, engine, ids, shared):
    _refused(client, engine, shared["opportunity"], BODY["INTERESTED"], ids.ACC_REVIEWER,
             403, "ROLE_NOT_PERMITTED")


def test_staff_cannot_record_an_answer_to_what_was_not_shared(client, engine, ids):
    world = _opportunity(client, engine, ids, share=False)
    _refused(client, engine, world["opportunity"], BODY["INTERESTED"], ids.ACC_OPERATOR,
             409, "OPPORTUNITY_NOT_SHARED")


def test_a_closed_opportunity_is_not_answered(client, engine, ids, shared):
    assert _close(client, ids, shared["opportunity"]).status_code == 200
    for account in (ids.ACC_BRAHIM, ids.ACC_OPERATOR):
        _refused(client, engine, shared["opportunity"], BODY["INTERESTED"], account,
                 409, "OPPORTUNITY_CLOSED")


def test_closed_before_it_was_shared_is_closed_for_staff_and_unknown_to_the_customer(
        client, engine, ids):
    world = _opportunity(client, engine, ids, share=False)
    assert _close(client, ids, world["opportunity"]).status_code == 200
    _refused(client, engine, world["opportunity"], BODY["INTERESTED"], ids.ACC_OPERATOR,
             409, "OPPORTUNITY_CLOSED")
    _refused(client, engine, world["opportunity"], BODY["INTERESTED"], ids.ACC_BRAHIM,
             404, "NOT_FOUND")


# ======================================================================================
# The key, and two calls at once
# ======================================================================================

def test_a_retry_writes_once_and_another_body_conflicts(client, engine, ids, shared):
    o, key = shared["opportunity"], str(uuid.uuid4())
    first = _created(_answer(client, o, BODY["NOT_SUITABLE"], ids.ACC_BRAHIM, key))
    before = _footprint(engine, o, key)
    assert _created(_answer(client, o, BODY["NOT_SUITABLE"], ids.ACC_BRAHIM, key)) == first
    r = _answer(client, o, BODY["INTERESTED"], ids.ACC_BRAHIM, key)
    assert (r.status_code, r.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _footprint(engine, o, key) == before


def test_a_retry_after_the_close_returns_the_first_answer(client, engine, ids, shared):
    o, key = shared["opportunity"], str(uuid.uuid4())
    first = _created(_answer(client, o, BODY["INTERESTED"], ids.ACC_BRAHIM, key))
    assert _close(client, ids, o).status_code == 200
    assert _created(_answer(client, o, BODY["INTERESTED"], ids.ACC_BRAHIM, key)) == first
    assert len(_answers(engine, o)) == 1


def test_an_answer_needs_a_key(client, engine, ids, shared):
    r = client.post(f"/opportunities/{shared['opportunity']}/responses",
                    json=BODY["INTERESTED"],
                    headers={"Authorization": f"Bearer {ids.ACC_BRAHIM}"})
    assert (r.status_code, r.json()["code"]) == (400, "IDEMPOTENCY_KEY_REQUIRED")
    assert not _answers(engine, shared["opportunity"])


def _holding(engine, opportunity):
    """A transaction holding the opportunity's row; its connection and pid."""
    c = engine.connect()
    tx = c.begin()
    c.execute(text("SELECT 1 FROM turab.opportunities WHERE opportunity_id = :o FOR UPDATE"),
              {"o": opportunity})
    return c, tx, c.execute(text("SELECT pg_backend_pid()")).scalar_one()


def test_two_answers_at_once_are_both_kept_in_the_order_they_took_effect(client, app_engine, engine,
                                                                          ids, shared):
    """The first call waits for a lock; the second is recorded before it. The
    first call's transaction is the older one, so `now()` would date its answer
    before the other and the wrong answer would be the latest."""
    o, out = shared["opportunity"], {}
    c, tx, pid = _holding(engine, o)
    try:
        t = _in_thread(app_engine, out, "waiting",
                       lambda k: _answer(k, o, BODY["NOT_SUITABLE"], ids.ACC_BRAHIM))
        assert _watch(engine, pid, t), "the answer never waited for the row"
        c.execute(text("SELECT pg_sleep(0.05)"))
        written = c.execute(text("""
            INSERT INTO turab.opportunity_responses (opportunity_id, response, responded_at)
            VALUES (:o, 'INTERESTED', clock_timestamp()) RETURNING opportunity_response_id"""),
            {"o": o}).scalar_one()
        tx.commit()
    finally:
        c.close()
    t.join(30)
    _created(out["waiting"])
    stored = _answers(engine, o)
    assert [a["response"] for a in stored] == ["INTERESTED", "NOT_SUITABLE"]
    assert stored[0]["opportunity_response_id"] == written


def test_an_answer_that_waited_for_a_close_is_refused(client, app_engine, engine, ids, shared):
    o, out = shared["opportunity"], {}
    c, tx, pid = _holding(engine, o)
    try:
        t = _in_thread(app_engine, out, "r",
                       lambda k: _answer(k, o, BODY["INTERESTED"], ids.ACC_BRAHIM))
        assert _watch(engine, pid, t), "the answer never waited for the row"
        c.execute(text("UPDATE turab.opportunities SET status = 'CLOSED', "
                       "closed_at = clock_timestamp(), close_reason_code = 'OTHER' "
                       "WHERE opportunity_id = :o"), {"o": o})
        tx.commit()
    finally:
        c.close()
    t.join(30)
    assert (out["r"].status_code, out["r"].json()["code"]) == (409, "OPPORTUNITY_CLOSED")
    assert not _answers(engine, o) and not _interactions(engine, o)


# ======================================================================================
# The comment
# ======================================================================================

def test_the_comment_is_kept_in_its_row_and_nowhere_else(client, engine, ids, shared, caplog):
    caplog.set_level(logging.DEBUG)
    comment = f"comment-{uuid.uuid4().hex} 0550 00 00 00"
    r = _answer(client, shared["opportunity"],
                {**BODY["NOT_SUITABLE"], "comment": comment}, ids.ACC_BRAHIM)
    _created(r)
    [stored] = _answers(engine, shared["opportunity"])
    assert stored["comment"] == comment
    assert comment not in r.text and comment not in caplog.text
    assert not _one(engine, """
        SELECT count(*) FROM turab.audit_log
         WHERE strpos(concat(old_row::text, new_row::text, context::text), :c) > 0""", c=comment)
    assert comment not in repr(_interactions(engine, shared["opportunity"]))
    assert not _one(engine, "SELECT count(*) FROM turab.idempotency_records r "
                            "WHERE strpos(to_jsonb(r)::text, :c) > 0", c=comment)


@pytest.mark.parametrize("who", ["ACC_BRAHIM", "ACC_OPERATOR"])
def test_an_answer_is_audited_once_with_who_recorded_it(client, engine, ids, shared, who):
    account = getattr(ids, who)
    out = _created(_answer(client, shared["opportunity"],
                           {**BODY["NOT_SUITABLE"], "comment": "c"}, account))
    rows = _all(engine, """SELECT action, actor_account_id, old_row, new_row::text AS new_row
                             FROM turab.audit_log WHERE entity_table = 'opportunity_responses'
                              AND entity_id = :i""", i=out["opportunity_response_id"])
    [row] = rows
    assert (row["action"], row["actor_account_id"], row["old_row"]) == ("INSERT", account, None)
    new = json.loads(row["new_row"])
    assert "comment" not in new and (new["response"], new["reason_code"]) == ("NOT_SUITABLE",
                                                                              "PRICE")


# ======================================================================================
# CORRECTION-011: the body
# ======================================================================================

def _entry():
    doc = yaml.safe_load(C.CORRECTIONS_PATH.read_text(encoding="utf-8"))
    return next((e for e in doc["request_body_narrowings"] if e["id"] == "CORRECTION-011"), None)


def test_correction_011_adds_one_condition_and_nothing_else():
    entry = _entry()
    assert entry, "CORRECTION-011 is not in the corrections file"
    assert (entry["operation_id"], entry.get("require", []), entry["approved"]) == (
        OPERATION, [], "2026-12-26")
    frozen = C.load_contract()["components"]["schemas"]["OpportunityResponseInput"]
    assert C.effective_request_body(OPERATION) == {**frozen, "allOf": [{
        "if": {"properties": {"response": {"const": "NOT_SUITABLE"}}, "required": ["response"]},
        "then": {"required": ["reason_code"]}}]}


BODIES = [
    *BODY.values(), {}, {"response": None}, {"response": "MAYBE"}, {"response": 1},
    {"response": ["INTERESTED"]}, {"response": "NOT_SUITABLE"},
    {"response": "NOT_SUITABLE", "comment": "no reason"},
    {"response": "NOT_SUITABLE", "reason_code": None},
    {"response": "INTERESTED", "reason_code": None}, {"response": "INTERESTED", "reason_code": 1},
    {"response": "INTERESTED", "comment": None}, {"response": "INTERESTED", "comment": 1},
    {"response": "INTERESTED", "comment": ""}, {"response": "INTERESTED", "comment": "نص"},
    {"response": "INTERESTED", "party_id": str(uuid.UUID(int=1))},
    {"reason_code": "PRICE"},
]


@pytest.mark.parametrize("body", BODIES, ids=lambda b: json.dumps(b)[:60])
def test_the_route_and_the_effective_contract_give_one_verdict(client, engine, ids, shared,
                                                               body):
    refused = bool(C.body_violations(C.effective_request_body(OPERATION), body,
                                     C.load_contract()))
    r = _answer(client, shared["opportunity"], body, ids.ACC_BRAHIM)
    assert r.status_code == (422 if refused else 201), r.text


def test_text_the_database_cannot_hold_is_refused(client, engine, ids, shared):
    for field in ("comment", "reason_code"):
        for value in ("a\x00b", "a\ud800b"):
            r = client.post(f"/opportunities/{shared['opportunity']}/responses",
                            content=json.dumps({"response": "INTERESTED", field: value}),
                            headers={"Authorization": f"Bearer {ids.ACC_BRAHIM}",
                                     "Idempotency-Key": str(uuid.uuid4()),
                                     "Content-Type": "application/json"})
            assert r.status_code == 422, r.text
            assert value not in r.text
    assert not _answers(engine, shared["opportunity"])


# ======================================================================================
# From the real share, by the customer, to the real close
# ======================================================================================

def test_the_whole_path_through_the_real_commands(client, engine, ids):
    world = _opportunity(client, engine, ids, share=False)
    o = world["opportunity"]
    assert _share(client, ids, o).status_code == 200
    _created(_answer(client, o, BODY["NEED_MORE_INFORMATION"], ids.ACC_BRAHIM))
    assert _share(client, ids, o).status_code == 200, "an ENGAGED one can be shared again"
    assert _close(client, ids, o, "DEAL_CONFIRMED").status_code == 200
    row = _row(engine, o)
    assert row["status"] == "CLOSED" and row["engaged_at"] and row["shared_at"]
    kinds = [i["interaction_type"] for i in _interactions(engine, o)]
    assert kinds == ["STATUS_CHANGE", "INFO_REQUEST", "STATUS_CHANGE", "STATUS_CHANGE"]
