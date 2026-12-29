"""Slice 8, step 2: the addendum's four operations.

Ref: the approved Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_SLICE8_external_lead_workflow.DRAFT.md`,
two rows of §3.3 amended since): §3.0 (the unknown lead), §3.1 (attempts), §3.2 (status),
§3.3 (the Call Brief), §3.4 (the paged queue), §4 (audit); its addendum
`docs/contract/addenda/ADD-SLICE8_external_lead_workflow.yaml`; the Slice 8
plan §5A.7, §6.3, §6.8. Authorized under the delegation of 2026-12-18 (plan
revision 12).

**Isolation.** HTTP tests commit to the shared test database: each test builds
its own leads and parties, and reads only what it built, except the queue's
walks, which read the whole queue and check only their own leads in it.

**Collected on a tree without step 2** (the "before" record): the service's
new functions are reached through `W`, imported where used, and nothing here
imports the routes; each test then fails on its own.
"""
from __future__ import annotations

import base64
import hashlib
import json
import pathlib
import re
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_slice4_step7 import _all, _exec, _one
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADDENDUM = ROOT / "docs" / "contract" / "addenda" / "ADD-SLICE8_external_lead_workflow.yaml"
DRAFT = ROOT / "docs" / "gate" / "drafts" / "ADD-SLICE8_external_lead_workflow.DRAFT.yaml"
DELTA = ROOT / "docs" / "gate" / "drafts" / "CONTRACT_DELTA_SLICE8_external_lead_workflow.DRAFT.md"
#: The Delta as approved in the review of 5054bd0 (`7cc9eabe…`), with the two rows of §3.3
#: amended on 2026-12-29 (`docs/gate/C02_A03_PLAN.md` M-6).
APPROVED_DELTA_SHA256 = "6042868b7ea0830bcdbb258593f9e6620262286873fe53e9bc30eeee80b40e38"

ATTEMPT = "postExternalLeadsLeadIdContactAttempts"
STATUS = "postExternalLeadsLeadIdStatus"
BRIEF = "getExternalLeadsLeadIdCallBrief"
PAGE = "getBackofficeQueuesExternalLeadsPage"

ALL = ("DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED", "CONSENT_PENDING",
       "CONSENTED", "PENDING_INFO", "CONVERTED", "DECLINED", "CLOSED")
TERMINAL = ("CONVERTED", "DECLINED", "CLOSED")
OPEN = tuple(s for s in ALL if s not in TERMINAL)
OUTCOMES = ("LEAD_NO_ANSWER", "LEAD_REACHED", "LEAD_WRONG_NUMBER", "LEAD_NUMBER_NOT_IN_SERVICE")
DERIVED = {"LEAD_NO_ANSWER": "CONTACT_ATTEMPTED", "LEAD_REACHED": "CONTACTED",
           "LEAD_WRONG_NUMBER": "UNREACHABLE", "LEAD_NUMBER_NOT_IN_SERVICE": "UNREACHABLE"}
#: Delta §3.2 with plan §5A.1's second table, written out here, not read from
#: the module under test: target -> the statuses it is reached from.
MOVES = {
    "CONSENT_PENDING": {"CONTACTED"},
    "CONSENTED": {"CONTACTED", "CONSENT_PENDING"},
    "PENDING_INFO": {"CONSENTED"},
    "DECLINED": set(OPEN),
    "CLOSED": set(OPEN),
}
SECRETS = ("SECRET-RAW-TEXT-81c2", "https://example.invalid/SECRET-URL-81c2",
           "SECRET-REF-81c2", "SECRET-TITLE-81c2", "SECRET-META-81c2", "SECRET-PAYLOAD-81c2",
           "SECRET-PHONE-81c2")


class _Workflow:
    """`services/lead_workflow.py`, imported where used (the before record)."""

    def __getattr__(self, name):
        from turab.services import lead_workflow
        return getattr(lead_workflow, name)


W = _Workflow()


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
    return {"Authorization": f"Bearer {account}",
            "Idempotency-Key": key or str(uuid.uuid4())}


def _attempt(client, lead, body, account, key=None):
    return client.post(f"/external-leads/{lead}/contact-attempts", json=body,
                       headers=_headers(account, key))


def _status(client, lead, body, account, key=None):
    return client.post(f"/external-leads/{lead}/status", json=body,
                       headers=_headers(account, key))


def _brief(client, lead, account):
    return client.get(f"/external-leads/{lead}/call-brief",
                      headers={"Authorization": f"Bearer {account}"})


def _page(client, account, **params):
    return client.get("/backoffice/queues/external-leads/page", params=params,
                      headers={"Authorization": f"Bearer {account}"})


def _ok(response, status):
    assert response.status_code == status, response.text
    return response.json()


def _at(delta_minutes=-5):
    return (datetime.now(timezone.utc) + timedelta(minutes=delta_minutes)).isoformat()


def _body(outcome="LEAD_NO_ANSWER", channel="PHONE", occurred_at=None):
    return {"channel": channel, "outcome_code": outcome, "occurred_at": occurred_at or _at()}


def _party(engine):
    return _one(engine, "INSERT INTO turab.parties (kind) VALUES ('PERSON') RETURNING party_id")


def _source(engine, **fields):
    return _one(engine, """
        INSERT INTO turab.sources (kind, external_url, external_ref, title, raw_text, metadata)
        VALUES ('FACEBOOK_POST', :url, :ref, :title, :raw, CAST(:meta AS jsonb))
        RETURNING source_id""",
                url=fields.get("url"), ref=fields.get("ref"), title=fields.get("title"),
                raw=fields.get("raw"), meta=json.dumps(fields.get("meta") or {}))


def _request_row(engine, party):
    return _one(engine, """
        INSERT INTO turab.requests (party_id, transaction_intent, status, management_mode,
                                    claim_status)
        VALUES (:p, 'BUY', 'RAW', 'ASSISTED', 'UNCLAIMED') RETURNING request_id""", p=party)


def _lead(engine, status="DISCOVERED", *, kind="REQUEST", party=None, source=None,
          payload=None):
    """A committed lead at `status`, written by INSERT (`0009`'s trigger guards
    UPDATE only), with what that status needs."""
    if party is None and status in ("CONSENTED", "PENDING_INFO", "CONVERTED"):
        party = _party(engine)
    reason = "LEAD_DUPLICATE" if status in ("DECLINED", "CLOSED") else None
    request = _request_row(engine, party) if status == "CONVERTED" else None
    if status == "CONVERTED" and kind == "PROPERTY":
        raise AssertionError("a CONVERTED PROPERTY lead is not built here")
    return _one(engine, """
        INSERT INTO turab.external_leads (lead_kind, source_id, status, party_id,
                                          close_reason_code, converted_request_id, raw_payload)
        VALUES (CAST(:k AS turab.external_lead_kind), :s,
                CAST(:st AS turab.external_lead_status), :p, :r, :q, CAST(:pl AS jsonb))
        RETURNING external_lead_id""",
                k=kind, s=source or _source(engine), st=status, p=party, r=reason, q=request,
                pl=json.dumps(payload or {}))


def _grant(engine, party, *, scope="ASSISTED_ENTRY", status="GRANTED", revoked=False):
    return _one(engine, """
        INSERT INTO turab.consent_grants (party_id, scope, status, channel, consent_version,
                                          granted_at, revoked_at)
        VALUES (:p, CAST(:sc AS turab.consent_scope), CAST(:st AS turab.consent_status),
                'PHONE_CONFIRMED', 'v1', now() - interval '1 day',
                CASE WHEN :rv THEN now() END)
        RETURNING consent_id""", p=party, sc=scope, st=status, rv=revoked)


def _contact_point(engine, party, *, verified, value=None):
    point = _one(engine, """
        INSERT INTO turab.contact_points (kind, normalized_value, display_value, control_status)
        VALUES ('PHONE', :v, :v, CAST(:c AS turab.contact_control_status))
        RETURNING contact_point_id""",
                 v=value or f"+2135{uuid.uuid4().int % 10**8:08d}",
                 c="VERIFIED_CONTROL" if verified else "UNVERIFIED")
    _exec(engine, "INSERT INTO turab.party_contact_points (party_id, contact_point_id) "
                  "VALUES (:p, :c)", p=party, c=point)
    return point


def _row(engine, lead):
    [row] = _all(engine, """
        SELECT status::text AS status, party_id, close_reason_code, last_contact_at, updated_at
          FROM turab.external_leads WHERE external_lead_id = :l""", l=lead)
    return row


def _footprint(engine, lead=None, key=None):
    """Everything the two commands could write, and the key."""
    return {
        "leads": _one(engine, "SELECT count(*) FROM turab.external_leads"),
        "attempts": _one(engine, "SELECT count(*) FROM turab.external_lead_contact_attempts"),
        "audit": _one(engine, "SELECT count(*) FROM turab.audit_log WHERE entity_table IN "
                              "('external_leads', 'external_lead_contact_attempts')"),
        "lead": None if lead is None else _row(engine, lead),
        "key": None if key is None else _one(
            engine, "SELECT count(*) FROM turab.idempotency_records "
                    "WHERE idempotency_key = :k", k=key),
    }


def _refused(engine, call, status, code, lead=None):
    """The refusal, and nothing written: no lead changed, no attempt, no audit
    row, no key consumed. Returns the problem body."""
    key = str(uuid.uuid4())
    before = _footprint(engine, lead, key)
    response = call(key)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
    assert _footprint(engine, lead, key) == before, "a refusal writes nothing, consumes no key"
    assert before["key"] == 0
    return response.json()


def _denials(sink, operation_id):
    return [r for r in sink.records if r.event.value == "DENIED"
            and r.operation_id == operation_id]


# ==============================================================================================
# The addendum: activated as approved (plan G8-4; acceptance condition 6)
# ==============================================================================================

def test_the_delta_is_the_approved_text_and_the_addendum_is_bound_to_it():
    assert hashlib.sha256(DELTA.read_bytes()).hexdigest() == APPROVED_DELTA_SHA256
    meta = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["addendum"]
    assert (meta["id"], meta["kind"]) == ("ADD-SLICE8", "ADDITION")
    assert meta["delta_sha256"] == APPROVED_DELTA_SHA256
    assert ROOT / meta["delta_document"] == DELTA


def test_the_addendum_carries_the_drafts_operations_and_components_unchanged():
    """The draft's header: "copied unchanged … with delta_sha256 set". Its
    `paths` and `components` are the same text, but for one value: the Call Brief
    no longer says a PROPERTY conversion does not exist (2026-12-29)."""
    text_of = lambda p: p.read_text(encoding="utf-8").split("\npaths:\n", 1)[1]  # noqa: E731
    draft = text_of(DRAFT)
    assert draft.count(", PROPERTY_CONVERSION_NOT_AVAILABLE") == 1
    assert text_of(ADDENDUM) == draft.replace(", PROPERTY_CONVERSION_NOT_AVAILABLE", "")


def test_the_policy_table_enforces_the_four_operations_with_their_roles():
    from turab.auth.contract import build_policy_table

    table = build_policy_table()
    roles = {op: sorted(r.value for r in table.get(op).roles)
             for op in (ATTEMPT, STATUS, BRIEF, PAGE)}
    assert roles == {ATTEMPT: ["ADMIN", "OPERATOR"], STATUS: ["ADMIN", "OPERATOR"],
                     BRIEF: ["ADMIN", "OPERATOR", "REVIEWER"],
                     PAGE: ["ADMIN", "OPERATOR", "REVIEWER"]}
    assert table.get(ATTEMPT).requires_idempotency and table.get(STATUS).requires_idempotency
    assert not table.get(BRIEF).requires_idempotency
    assert not table.get(PAGE).requires_idempotency


def test_the_frozen_unpaged_queue_keeps_its_roles():
    """Q-B2 (b): its roles unchanged; it does not become safe (Delta §3.5)."""
    from turab.auth.contract import build_policy_table

    op = build_policy_table().get("getBackofficeQueuesExternalLeads")
    assert sorted(r.value for r in op.roles) == ["ADMIN", "OPERATOR", "REVIEWER"]


def test_the_three_codes_are_409():
    from turab.api.problems import _CATALOGUE, ProblemCode

    assert {c: _CATALOGUE[ProblemCode[c]][0] for c in (
        "EXTERNAL_LEAD_TERMINAL", "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED",
        "CONSENT_NOT_CURRENT")} == {"EXTERNAL_LEAD_TERMINAL": 409,
                                    "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED": 409,
                                    "CONSENT_NOT_CURRENT": 409}


# ==============================================================================================
# Authorization (Delta §3.0; plan §6.3)
# ==============================================================================================

def _calls(client, lead, account, key=None):
    return {
        ATTEMPT: lambda: _attempt(client, lead, _body(), account, key),
        STATUS: lambda: _status(client, lead, {"to": "CONSENT_PENDING"}, account, key),
        BRIEF: lambda: _brief(client, lead, account),
        PAGE: lambda: _page(client, account),
    }


@pytest.mark.parametrize("operation", [ATTEMPT, STATUS, BRIEF, PAGE])
def test_without_a_token_every_operation_is_401(client, engine, operation):
    lead = _lead(engine)
    paths = {ATTEMPT: ("post", f"/external-leads/{lead}/contact-attempts", _body()),
             STATUS: ("post", f"/external-leads/{lead}/status", {"to": "CLOSED"}),
             BRIEF: ("get", f"/external-leads/{lead}/call-brief", None),
             PAGE: ("get", "/backoffice/queues/external-leads/page", None)}
    method, path, body = paths[operation]
    response = (client.post(path, json=body) if method == "post" else client.get(path))
    assert (response.status_code, response.json()["code"]) == (401, "UNAUTHENTICATED")


@pytest.mark.parametrize("operation", [ATTEMPT, STATUS, BRIEF, PAGE])
def test_a_customer_is_refused_at_the_role_stage(client, engine, ids, sink, operation):
    lead = _lead(engine)
    key = str(uuid.uuid4())
    before = _footprint(engine, lead, key)
    response = _calls(client, lead, ids.ACC_AMINA, key)[operation]()
    assert (response.status_code, response.json()["code"]) == (403, "ROLE_NOT_PERMITTED")
    assert _footprint(engine, lead, key) == before
    assert not [r for r in sink.records if r.event.value in ("READ", "LIST")]


@pytest.mark.parametrize("operation", [ATTEMPT, STATUS])
def test_a_reviewer_on_a_command_is_refused_before_any_lead_is_read(client, engine, ids, sink,
                                                                     operation):
    """§3.0: ROLE_NOT_PERMITTED "at the role stage, before any lead is read":
    an unknown lead gives the same answer, and no object denial is recorded."""
    for lead in (_lead(engine), uuid.uuid4()):
        sink.clear()
        problem = _refused(engine, lambda k: _calls(client, lead, ids.ACC_REVIEWER, k)
                           [operation](), 403, "ROLE_NOT_PERMITTED")
        assert problem["code"] == "ROLE_NOT_PERMITTED"
        assert [r.reason_code for r in _denials(sink, operation)] == ["ROLE_NOT_PERMITTED"]
        assert all(r.resource_id is None for r in _denials(sink, operation))


@pytest.mark.parametrize("operation", [BRIEF, PAGE])
def test_a_reviewer_reads_the_brief_and_the_page(client, engine, ids, operation):
    lead = _lead(engine)
    assert _calls(client, lead, ids.ACC_REVIEWER)[operation]().status_code == 200


@pytest.mark.parametrize("operation", [ATTEMPT, STATUS])
@pytest.mark.parametrize("account", ["ACC_OPERATOR", "ACC_ADMIN"])
def test_an_unknown_lead_is_403_recorded_and_writes_nothing(client, engine, ids, sink,
                                                            operation, account):
    """§3.0, §6.3: 403 OBJECT_NOT_AUTHORIZED, never 404; one denial recorded
    with the kind and the id; no row written; the key still free."""
    unknown = uuid.uuid4()
    problem = _refused(engine, lambda k: _calls(client, unknown, getattr(ids, account), k)
                       [operation](), 403, "OBJECT_NOT_AUTHORIZED")
    assert problem["detail"] == "not an available lead"
    [denied] = _denials(sink, operation)
    assert (denied.reason_code, denied.resource_kind, denied.resource_id) == (
        "OBJECT_NOT_AUTHORIZED", "EXTERNAL_LEAD", unknown)


def test_an_unknown_lead_has_no_brief_and_the_denial_is_recorded(client, engine, ids, sink):
    unknown = uuid.uuid4()
    response = _brief(client, unknown, ids.ACC_OPERATOR)
    assert (response.status_code, response.json()["code"]) == (403, "OBJECT_NOT_AUTHORIZED")
    assert set(response.json()) <= {"type", "title", "status", "code", "trace_id", "detail"}
    assert response.json()["detail"] == "not an available lead"
    [denied] = _denials(sink, BRIEF)
    assert (denied.reason_code, denied.resource_kind, denied.resource_id) == (
        "OBJECT_NOT_AUTHORIZED", "EXTERNAL_LEAD", unknown)
    assert not [r for r in sink.records if r.event.value == "READ"]


def test_the_unknown_lead_answers_alike_on_the_three_operations(client, engine, ids):
    """One answer for "not there" on every operation by lead_id (trace aside)."""
    unknown = uuid.uuid4()
    answers = [_calls(client, unknown, ids.ACC_OPERATOR)[op]() for op in (ATTEMPT, STATUS, BRIEF)]
    bodies = [{k: v for k, v in r.json().items() if k != "trace_id"} for r in answers]
    assert [r.status_code for r in answers] == [403, 403, 403]
    assert bodies[0] == bodies[1] == bodies[2]


@pytest.mark.parametrize("operation", [ATTEMPT, STATUS])
def test_a_lead_deleted_by_hand_after_the_check_is_not_404(client, engine, ids, monkeypatch,
                                                           operation):
    """No application path deletes a lead. One deleted between the check and
    the command's lock is answered as the check answers, never 404."""
    from turab.services import command as command_module

    lead = _lead(engine)
    real = command_module.CommandService.authorize_lead_exists

    def check_then_delete(self, lead_id, operation_id):
        decision = real(self, lead_id, operation_id)
        _exec(engine, "DELETE FROM turab.external_leads WHERE external_lead_id = :l", l=lead_id)
        return decision

    monkeypatch.setattr(command_module.CommandService, "authorize_lead_exists",
                        check_then_delete)
    response = _calls(client, lead, ids.ACC_OPERATOR)[operation]()
    assert (response.status_code, response.json()["code"]) == (403, "OBJECT_NOT_AUTHORIZED")
    assert response.json()["detail"] == "not an available lead"


def test_the_command_routes_check_role_then_staff_then_the_lead():
    """The architecture guard of DEFECT-001, for each new command: the three
    checks, written in the route, in §3.0's order."""
    import ast

    source = (ROOT / "src" / "turab" / "api" / "routes" / "lead_workflow.py").read_text()
    tree = ast.parse(source)
    for name in ("record_contact_attempt", "change_lead_status"):
        [node] = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name]
        called = [n.func.attr for n in ast.walk(node)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                  and n.func.attr.startswith("authorize")]
        assert called == ["authorize", "authorize_staff_only", "authorize_lead_exists"], name


# ==============================================================================================
# Contact attempts (Delta §3.1)
# ==============================================================================================

@pytest.mark.parametrize("outcome", OUTCOMES)
def test_an_attempt_is_recorded_and_the_status_derived(client, engine, ids, outcome):
    lead = _lead(engine)
    result = _ok(_attempt(client, lead, _body(outcome), ids.ACC_OPERATOR), 201)
    assert set(result) == {"attempt_id", "lead_id", "lead_status"}
    assert (result["lead_id"], result["lead_status"]) == (str(lead), DERIVED[outcome])
    assert _row(engine, lead)["status"] == DERIVED[outcome]
    [stored] = _all(engine, """
        SELECT attempt_id, channel::text AS channel, outcome_code, operator_account_id
          FROM turab.external_lead_contact_attempts WHERE external_lead_id = :l""", l=lead)
    assert (str(stored["attempt_id"]), stored["channel"], stored["outcome_code"],
            stored["operator_account_id"]) == (result["attempt_id"], "PHONE", outcome,
                                               ids.ACC_OPERATOR)


@pytest.mark.parametrize("before", ["CONTACTED", "CONSENT_PENDING", "CONSENTED", "PENDING_INFO"])
def test_from_contacted_onward_an_attempt_leaves_the_status(client, engine, ids, before):
    lead = _lead(engine, before)
    result = _ok(_attempt(client, lead, _body("LEAD_WRONG_NUMBER"), ids.ACC_ADMIN), 201)
    assert result["lead_status"] == before == _row(engine, lead)["status"]


@pytest.mark.parametrize("terminal", TERMINAL)
def test_an_attempt_on_a_terminal_lead_is_409_and_writes_nothing(client, engine, ids, terminal):
    lead = _lead(engine, terminal)
    _refused(engine, lambda k: _attempt(client, lead, _body(), ids.ACC_OPERATOR, k),
             409, "EXTERNAL_LEAD_TERMINAL", lead)


def test_an_attempt_in_the_future_is_422_and_writes_nothing(client, engine, ids):
    lead = _lead(engine)
    _refused(engine, lambda k: _attempt(client, lead, _body(occurred_at=_at(+10)),
                                        ids.ACC_OPERATOR, k), 422, "VALIDATION_FAILED", lead)


@pytest.mark.parametrize("body", [
    {"channel": "EMAIL", "outcome_code": "LEAD_REACHED", "occurred_at": "2026-12-01T10:00:00Z"},
    {"channel": "WEB", "outcome_code": "LEAD_REACHED", "occurred_at": "2026-12-01T10:00:00Z"},
    {"channel": "PHONE", "outcome_code": "LEAD_STALE", "occurred_at": "2026-12-01T10:00:00Z"},
    {"channel": "PHONE", "outcome_code": "LEAD_REACHED", "occurred_at": "2026-12-01T10:00:00"},
    {"channel": "PHONE", "outcome_code": "LEAD_REACHED", "occurred_at": 1764583200},
    {"channel": "PHONE", "outcome_code": "LEAD_REACHED"},
    {"channel": "PHONE", "outcome_code": "LEAD_REACHED", "occurred_at": "2026-12-01T10:00:00Z",
     "note": "what was said"},
], ids=["email", "web", "closure-code", "no-offset", "a-number", "no-time", "free-text"])
def test_an_attempt_outside_the_schema_is_422_and_writes_nothing(client, engine, ids, body):
    lead = _lead(engine)
    _refused(engine, lambda k: _attempt(client, lead, body, ids.ACC_OPERATOR, k),
             422, "VALIDATION_FAILED", lead)


def test_an_attempt_without_a_key_is_400(client, engine, ids):
    lead = _lead(engine)
    before = _footprint(engine, lead)
    response = client.post(f"/external-leads/{lead}/contact-attempts", json=_body(),
                           headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})
    assert (response.status_code, response.json()["code"]) == (400, "IDEMPOTENCY_KEY_REQUIRED")
    assert _footprint(engine, lead) == before


def test_an_attempt_replays_with_its_key_and_conflicts_with_another_body(client, engine, ids):
    lead = _lead(engine)
    key, body = str(uuid.uuid4()), _body("LEAD_REACHED")
    first = _ok(_attempt(client, lead, body, ids.ACC_OPERATOR, key), 201)
    again = _ok(_attempt(client, lead, body, ids.ACC_OPERATOR, key), 201)
    assert again == first
    other = _attempt(client, lead, _body("LEAD_NO_ANSWER"), ids.ACC_OPERATOR, key)
    assert (other.status_code, other.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _one(engine, "SELECT count(*) FROM turab.external_lead_contact_attempts "
                        "WHERE external_lead_id = :l", l=lead) == 1


def test_an_attempt_is_audited_once_by_the_trigger_and_the_lead_update_once(client, engine,
                                                                             ids):
    """Delta §4: the attempt by `audit_row_change` on INSERT; the lead's
    UPDATE by the command layer, its row before and after."""
    lead = _lead(engine)
    result = _ok(_attempt(client, lead, _body("LEAD_REACHED"), ids.ACC_OPERATOR), 201)
    rows = _all(engine, """
        SELECT entity_table, entity_id, action, old_row, new_row, actor_account_id,
               context->>'operation' AS operation
          FROM turab.audit_log
         WHERE (entity_table = 'external_leads' AND entity_id = :l)
            OR (entity_table = 'external_lead_contact_attempts' AND entity_id = :a)
         ORDER BY entity_table""", l=lead, a=uuid.UUID(result["attempt_id"]))
    assert [(r["entity_table"], r["action"]) for r in rows] == [
        ("external_lead_contact_attempts", "INSERT"), ("external_leads", "UPDATE")]
    assert {r["actor_account_id"] for r in rows} == {ids.ACC_OPERATOR}
    assert {r["operation"] for r in rows} == {ATTEMPT}
    update = rows[1]
    assert (update["old_row"]["status"], update["new_row"]["status"]) == (
        "DISCOVERED", "CONTACTED")


def test_an_attempt_sends_nothing(client, engine, ids):
    """§3.1 "Sends nothing to anyone": no thread, message, interaction or task."""
    tables = ("communication_threads", "communication_messages", "interactions", "tasks")
    count = lambda: {t: _one(engine, f"SELECT count(*) FROM turab.{t}") for t in tables}  # noqa
    lead = _lead(engine)
    before = count()
    _ok(_attempt(client, lead, _body("LEAD_REACHED"), ids.ACC_OPERATOR), 201)
    assert count() == before


# ==============================================================================================
# Status (Delta §3.2)
# ==============================================================================================

def _move_body(engine, lead, to):
    """A body the schema accepts for `to`, with a current grant for CONSENTED."""
    if to == "CONSENTED":
        party = _party(engine)
        return {"to": to, "party_id": str(party), "consent_id": str(_grant(engine, party))}
    if to in ("DECLINED", "CLOSED"):
        return {"to": to, "reason_code": "LEAD_NOT_RELEVANT"}
    return {"to": to}


ALLOWED = sorted((source, to) for to, sources in MOVES.items() for source in sources)
REFUSED = sorted((source, to) for to in MOVES for source in ALL if source not in MOVES[to])


def test_the_tables_are_the_deltas():
    assert len(ALLOWED) == 18 and len(REFUSED) == 32


@pytest.mark.parametrize("source,to", ALLOWED)
def test_an_allowed_move_is_200(client, engine, ids, source, to):
    lead = _lead(engine, source)
    body = _move_body(engine, lead, to)
    result = _ok(_status(client, lead, body, ids.ACC_OPERATOR), 200)
    assert result == {"lead_id": str(lead), "status": to}
    row = _row(engine, lead)
    assert row["status"] == to
    if to == "CONSENTED":
        assert str(row["party_id"]) == body["party_id"]
    if to in ("DECLINED", "CLOSED"):
        assert row["close_reason_code"] == "LEAD_NOT_RELEVANT"


@pytest.mark.parametrize("source,to", REFUSED)
def test_a_move_the_table_refuses_is_409_and_writes_nothing(client, engine, ids, source, to):
    lead = _lead(engine, source)
    body = _move_body(engine, lead, to)
    _refused(engine, lambda k: _status(client, lead, body, ids.ACC_OPERATOR, k),
             409, "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED", lead)


def test_converted_is_never_set_here(client, engine, ids):
    lead = _lead(engine, "CONSENTED")
    _refused(engine, lambda k: _status(client, lead, {"to": "CONVERTED"}, ids.ACC_OPERATOR, k),
             422, "VALIDATION_FAILED", lead)


@pytest.mark.parametrize("case", ["revoked", "status-revoked", "other-scope", "other-party",
                                  "no-such-grant"])
def test_consented_without_a_current_grant_is_409_and_writes_nothing(client, engine, ids, case):
    lead = _lead(engine, "CONTACTED")
    party = _party(engine)
    grant = {
        "revoked": lambda: _grant(engine, party, revoked=True),
        "status-revoked": lambda: _grant(engine, party, status="REVOKED"),
        "other-scope": lambda: _grant(engine, party, scope="CONTACT_BEFORE_SHARING"),
        "other-party": lambda: _grant(engine, _party(engine)),
        "no-such-grant": uuid.uuid4,
    }[case]()
    body = {"to": "CONSENTED", "party_id": str(party), "consent_id": str(grant)}
    _refused(engine, lambda k: _status(client, lead, body, ids.ACC_OPERATOR, k),
             409, "CONSENT_NOT_CURRENT", lead)


def test_a_move_is_audited_with_the_row_before_and_after(client, engine, ids):
    lead = _lead(engine, "CONTACTED")
    _ok(_status(client, lead, {"to": "CLOSED", "reason_code": "LEAD_STALE"}, ids.ACC_ADMIN), 200)
    [row] = _all(engine, """
        SELECT action, old_row, new_row, actor_account_id, context->>'operation' AS operation
          FROM turab.audit_log WHERE entity_table = 'external_leads' AND entity_id = :l""",
                 l=lead)
    assert (row["action"], row["actor_account_id"], row["operation"]) == (
        "UPDATE", ids.ACC_ADMIN, STATUS)
    assert (row["old_row"]["status"], row["new_row"]["status"]) == ("CONTACTED", "CLOSED")
    assert (row["old_row"]["close_reason_code"], row["new_row"]["close_reason_code"]) == (
        None, "LEAD_STALE")


def test_a_move_replays_with_its_key(client, engine, ids):
    lead = _lead(engine, "CONTACTED")
    key = str(uuid.uuid4())
    first = _ok(_status(client, lead, {"to": "CONSENT_PENDING"}, ids.ACC_OPERATOR, key), 200)
    # Replayed, not re-run: the lead is no longer CONTACTED, so a re-run would be 409.
    assert _ok(_status(client, lead, {"to": "CONSENT_PENDING"}, ids.ACC_OPERATOR, key),
               200) == first
    other = _status(client, lead, {"to": "CLOSED", "reason_code": "LEAD_STALE"},
                    ids.ACC_OPERATOR, key)
    assert (other.status_code, other.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")


# --- the schema's allOf, judged by an evaluator written here, from the addendum ---------------

_RFC3339 = re.compile(r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})",
                      re.ASCII)


def _holds(schema, value, components):
    """JSON Schema 2020-12 for the keywords the addendum's two inputs use; an
    unknown keyword fails the test rather than being skipped."""
    known = {"$ref", "type", "enum", "const", "format", "required", "properties",
             "additionalProperties", "allOf", "anyOf", "not", "if", "then", "else"}
    assert set(schema) <= known, set(schema) - known
    if "$ref" in schema:
        return _holds(components[schema["$ref"].rsplit("/", 1)[1]], value, components)
    if "type" in schema:
        kinds = {"object": dict, "string": str}
        if not isinstance(value, kinds[schema["type"]]):
            return False
    if "enum" in schema and value not in schema["enum"]:
        return False
    if "const" in schema and value != schema["const"]:
        return False
    if schema.get("format") == "uuid" and isinstance(value, str):
        try:
            uuid.UUID(value)    # the reading of `format: uuid` the runtime judge uses
        except ValueError:
            return False
    if schema.get("format") == "date-time" and isinstance(value, str) \
            and not _RFC3339.fullmatch(value):
        return False
    if isinstance(value, dict):
        if any(f not in value for f in schema.get("required", ())):
            return False
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False and set(value) - set(props):
            return False
        if not all(_holds(props[k], v, components) for k, v in value.items() if k in props):
            return False
    if not all(_holds(s, value, components) for s in schema.get("allOf", ())):
        return False
    if "anyOf" in schema and not any(_holds(s, value, components) for s in schema["anyOf"]):
        return False
    if "not" in schema and _holds(schema["not"], value, components):
        return False
    if "if" in schema:
        branch = "then" if _holds(schema["if"], value, components) else "else"
        if branch in schema and not _holds(schema[branch], value, components):
            return False
    return True


def _components():
    return yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["components"]["schemas"]


def _status_bodies():
    party, consent = str(uuid.uuid4()), str(uuid.uuid4())
    for to in ("CONSENT_PENDING", "CONSENTED", "PENDING_INFO", "DECLINED", "CLOSED",
               "CONVERTED", None):
        for p in (None, party, "null", "not-a-uuid"):
            for c in (None, consent):
                for r in (None, "LEAD_STALE", "LEAD_NO_ANSWER"):
                    body = {} if to is None else {"to": to}
                    if p is not None:
                        body["party_id"] = None if p == "null" else p
                    if c is not None:
                        body["consent_id"] = c
                    if r is not None:
                        body["reason_code"] = r
                    yield body


def test_the_status_body_is_judged_as_the_addendum_judges_it(client, ids):
    """Every combination of `to`, `party_id`, `consent_id` and `reason_code`
    (224 bodies), on a lead that does not exist: the schema's verdict is 422
    or not, and a body the schema accepts reaches the lead check (403)."""
    schema = {"$ref": "#/components/schemas/LeadStatusChangeInput"}
    components = _components()
    unknown = uuid.uuid4()
    disagreements = []
    for body in _status_bodies():
        expected = 403 if _holds(schema, body, components) else 422
        got = _status(client, unknown, body, ids.ACC_OPERATOR).status_code
        if got != expected:
            disagreements.append((body, expected, got))
    assert not disagreements, disagreements[:5]


def test_the_attempt_body_is_judged_as_the_addendum_judges_it(client, ids):
    schema = {"$ref": "#/components/schemas/LeadContactAttemptInput"}
    components = _components()
    unknown = uuid.uuid4()
    times = ("2026-12-01T10:00:00Z", "2026-12-01t10:00:00z", "2026-12-01T10:00:00.5+01:00",
             "2026-12-01T10:00:00", "2026-12-01 10:00:00Z", "2026-12-01", None, 1764583200)
    disagreements = []
    for channel in ("PHONE", "WHATSAPP", "SMS", "IN_PERSON", "OTHER", "EMAIL", "WEB", None):
        for outcome in OUTCOMES + ("LEAD_STALE", None):
            for at in times:
                body = {k: v for k, v in (("channel", channel), ("outcome_code", outcome),
                                          ("occurred_at", at)) if v is not None}
                expected = 403 if _holds(schema, body, components) else 422
                got = _attempt(client, unknown, body, ids.ACC_OPERATOR).status_code
                if got != expected:
                    disagreements.append((body, expected, got))
    assert not disagreements, disagreements[:5]


# ==============================================================================================
# The Call Brief (Delta §3.3)
# ==============================================================================================

BRIEF_KEYS = {"lead_id", "lead_kind", "status", "source_kind", "discovered_at", "attempts",
              "known", "missing", "permission_needed", "as_of"}


def test_the_brief_has_exactly_the_schemas_fields(client, engine, ids):
    lead = _lead(engine)
    brief = _ok(_brief(client, lead, ids.ACC_OPERATOR), 200)
    assert set(brief) == BRIEF_KEYS
    assert set(brief["attempts"]) == {"count", "last_outcome_code", "last_occurred_at"}
    assert (brief["lead_id"], brief["lead_kind"], brief["status"], brief["source_kind"]) == (
        str(lead), "REQUEST", "DISCOVERED", "FACEBOOK_POST")
    assert brief["attempts"] == {"count": 0, "last_outcome_code": None, "last_occurred_at": None}


def test_the_brief_never_carries_the_floor(client, engine, ids):
    """Never in it: raw_text, the source's URL or reference, raw_payload,
    metadata, a contact point's value (Delta §3.3; acceptance condition 5)."""
    party = _party(engine)
    _contact_point(engine, party, verified=True, value=SECRETS[6])
    source = _source(engine, raw=SECRETS[0], url=SECRETS[1], ref=SECRETS[2], title=SECRETS[3],
                     meta={"note": SECRETS[4]})
    lead = _lead(engine, "CONSENTED", party=party, source=source,
                 payload={"text": SECRETS[5]})
    response = _brief(client, lead, ids.ACC_ADMIN)
    assert response.status_code == 200
    for secret in SECRETS:
        assert secret not in response.text
        assert secret.split("/")[-1] not in response.text


def _facts(client, engine, ids, *, kind="REQUEST", party=None):
    lead = _lead(engine, "CONTACTED", kind=kind, party=party)
    brief = _ok(_brief(client, lead, ids.ACC_OPERATOR), 200)
    return brief["known"], brief["missing"], brief["permission_needed"]


PAYLOAD = ["payload.intent", "payload.transaction_intent"]
THREE = ["PARTY_IDENTIFIED", "CONTACT_POINT_VERIFIED", "CONSENT_CURRENT"]


def test_a_lead_without_a_party_knows_nothing(client, engine, ids):
    assert _facts(client, engine, ids) == ([], THREE + PAYLOAD, ["ASSISTED_ENTRY"])


def test_a_party_with_a_verified_point_and_a_current_grant_is_known(client, engine, ids):
    party = _party(engine)
    _contact_point(engine, party, verified=True)
    _grant(engine, party)
    assert _facts(client, engine, ids, party=party) == (THREE, PAYLOAD, [])


@pytest.mark.parametrize("case", ["unverified-point", "revoked", "status-revoked",
                                  "other-scope", "nothing"])
def test_what_is_not_held_is_missing(client, engine, ids, case):
    party = _party(engine)
    if case == "unverified-point":
        _contact_point(engine, party, verified=False)
        _grant(engine, party)
        expected = (["PARTY_IDENTIFIED", "CONSENT_CURRENT"],
                    ["CONTACT_POINT_VERIFIED"] + PAYLOAD, [])
    else:
        _contact_point(engine, party, verified=True)
        if case == "revoked":
            _grant(engine, party, revoked=True)
        elif case == "status-revoked":
            _grant(engine, party, status="REVOKED")
        elif case == "other-scope":
            _grant(engine, party, scope="CONTACT_BEFORE_SHARING")
        expected = (["PARTY_IDENTIFIED", "CONTACT_POINT_VERIFIED"],
                    ["CONSENT_CURRENT"] + PAYLOAD, ["ASSISTED_ENTRY"])
    assert _facts(client, engine, ids, party=party) == expected


def test_a_point_of_another_party_is_not_the_leads(client, engine, ids):
    party = _party(engine)
    _contact_point(engine, _party(engine), verified=True)
    _grant(engine, _party(engine))
    assert _facts(client, engine, ids, party=party) == (
        ["PARTY_IDENTIFIED"], ["CONTACT_POINT_VERIFIED", "CONSENT_CURRENT"] + PAYLOAD,
        ["ASSISTED_ENTRY"])


def test_a_property_lead_says_what_its_conversion_needs(client, engine, ids):
    payload = ["payload.property_type", "payload.supply_mode", "payload.relation_code"]
    party = _party(engine)
    _contact_point(engine, party, verified=True)
    _grant(engine, party)
    assert _facts(client, engine, ids, kind="PROPERTY", party=party) == (
        THREE, payload, [])
    assert _facts(client, engine, ids, kind="PROPERTY") == (
        [], THREE + payload, ["ASSISTED_ENTRY"])


def test_the_brief_is_computed_at_the_read(client, engine, ids):
    """CONSENT_CURRENT at the read: a grant revoked after one brief is absent
    from the next. It authorizes nothing (Delta §3.3)."""
    party = _party(engine)
    grant = _grant(engine, party)
    lead = _lead(engine, "CONTACTED", party=party)
    first = _ok(_brief(client, lead, ids.ACC_OPERATOR), 200)
    _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                  "WHERE consent_id = :c", c=grant)
    second = _ok(_brief(client, lead, ids.ACC_OPERATOR), 200)
    assert "CONSENT_CURRENT" in first["known"] and "CONSENT_CURRENT" not in second["known"]
    assert datetime.fromisoformat(second["as_of"]) > datetime.fromisoformat(first["as_of"])


def test_the_attempts_summary_names_the_latest_occurrence(client, engine, ids):
    """The last outcome is the one that occurred last, not the one recorded last."""
    lead = _lead(engine)
    late, early = _at(-5), _at(-60)
    _ok(_attempt(client, lead, _body("LEAD_REACHED", occurred_at=late), ids.ACC_OPERATOR), 201)
    _ok(_attempt(client, lead, _body("LEAD_NO_ANSWER", occurred_at=early), ids.ACC_OPERATOR),
        201)
    attempts = _ok(_brief(client, lead, ids.ACC_OPERATOR), 200)["attempts"]
    assert (attempts["count"], attempts["last_outcome_code"]) == (2, "LEAD_REACHED")
    assert datetime.fromisoformat(attempts["last_occurred_at"]) == datetime.fromisoformat(late)


def test_the_brief_is_audited_once_and_writes_nothing(client, engine, ids, sink):
    lead = _lead(engine)
    before = _footprint(engine, lead)
    _ok(_brief(client, lead, ids.ACC_REVIEWER), 200)
    reads = [r for r in sink.records if r.event.value == "READ" and r.operation_id == BRIEF]
    assert [(r.resource_kind, r.resource_id) for r in reads] == [("EXTERNAL_LEAD", lead)]
    assert _footprint(engine, lead) == before


# ==============================================================================================
# The paged queue (Delta §3.4; plan §6.8)
# ==============================================================================================

def _walk(client, account, limit, cursor=None):
    """Pages from `cursor` (page 1 when None) to the end: the items, in order,
    and each page's next_cursor."""
    items, cursors = [], []
    for _ in range(5000):   # a walk that does not end is a failure, not a hang
        params = {"limit": limit} | ({} if cursor is None else {"cursor": cursor})
        page = _ok(_page(client, account, **params), 200)
        assert set(page) == {"items", "next_cursor"}
        items += page["items"]
        cursors.append(page["next_cursor"])
        cursor = page["next_cursor"]
        if cursor is None:
            return items, cursors
    raise AssertionError("the walk did not end")


def _key(engine, lead):
    return _one(engine, "SELECT discovered_at FROM turab.external_leads "
                        "WHERE external_lead_id = :l", l=lead), lead


def test_a_walk_returns_each_open_lead_once_in_order(client, engine, ids):
    mine = [_lead(engine, s) for s in ALL]
    items, cursors = _walk(client, ids.ACC_OPERATOR, 7)
    seen = [uuid.UUID(i["id"]) for i in items]
    assert len(seen) == len(set(seen)), "no lead twice in one walk"
    keys = [(datetime.fromisoformat(i["created_at"]), uuid.UUID(i["id"])) for i in items]
    assert keys == sorted(keys) and len(set(keys)) == len(keys)
    assert [m for m in mine if m in seen] == mine[:len(OPEN)], "every open lead, in order"
    assert not set(mine[len(OPEN):]) & set(seen), "no terminal lead"
    assert cursors[-1] is None and all(c is not None for c in cursors[:-1])
    for item in items:
        assert set(item) == {"id", "kind", "priority", "created_at", "reason"}
        assert item["reason"] in OPEN


def test_a_cursor_is_the_last_items_key_and_nothing_more(client, engine, ids):
    _lead(engine), _lead(engine)
    page = _ok(_page(client, ids.ACC_OPERATOR, limit=1), 200)
    cursor = page["next_cursor"]
    decoded = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
    assert set(decoded) == {"v", "at", "id"} and decoded["v"] == 1
    [item] = page["items"]
    assert decoded["id"] == item["id"]
    lead = uuid.UUID(item["id"])
    assert datetime.fromisoformat(decoded["at"]) == _key(engine, lead)[0]
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}\+00:00", decoded["at"])
    assert "=" not in cursor


def _walk_to(client, engine, ids, lead):
    """Read pages from page 1 so that the last page read ends exactly at
    `lead`, its next_cursor not null; returns that cursor."""
    remaining = _one(engine, """
        SELECT count(*) FROM turab.external_leads
         WHERE status NOT IN ('CONVERTED', 'DECLINED', 'CLOSED')
           AND (discovered_at, external_lead_id) <= (
               SELECT discovered_at, external_lead_id FROM turab.external_leads
                WHERE external_lead_id = :l)""", l=lead)
    cursor = None
    for _ in range(5000):
        size = min(remaining, 200)
        params = {"limit": size} | ({} if cursor is None else {"cursor": cursor})
        page = _ok(_page(client, ids.ACC_OPERATOR, **params), 200)
        remaining -= size
        cursor = page["next_cursor"]
        if remaining == 0:
            assert page["items"][-1]["id"] == str(lead) and cursor is not None
            return cursor
    raise AssertionError("the lead was not reached")


def test_m6_a_lead_committed_behind_the_cursor_is_not_in_this_walk(client, engine, ids):
    """Delta §3.4, M6: a lead whose transaction began before the cursor's row
    and committed after the page is not returned by this walk; a new walk
    returns it, since it is still open."""
    source = _source(engine)
    with engine.connect() as held:
        transaction = held.begin()
        behind = held.execute(text("""
            INSERT INTO turab.external_leads (lead_kind, source_id) VALUES ('REQUEST', :s)
            RETURNING external_lead_id"""), {"s": source}).scalar_one()
        time.sleep(0.05)
        cursor_row, after_row = _lead(engine), _lead(engine)
        cursor = _walk_to(client, engine, ids, cursor_row)
        transaction.commit()
    assert _key(engine, behind) < _key(engine, cursor_row)
    rest, _ = _walk(client, ids.ACC_OPERATOR, 200, cursor)
    rest_ids = [i["id"] for i in rest]
    assert str(after_row) in rest_ids and str(behind) not in rest_ids
    fresh, _ = _walk(client, ids.ACC_OPERATOR, 200)
    assert [i["id"] for i in fresh].count(str(behind)) == 1


def test_a_lead_closed_between_pages_is_absent_and_a_moved_one_keeps_its_place(client, engine,
                                                                               ids):
    first, closed, moved, last = (_lead(engine), _lead(engine), _lead(engine, "CONTACTED"),
                                  _lead(engine))
    cursor = _walk_to(client, engine, ids, first)
    _ok(_status(client, closed, {"to": "CLOSED", "reason_code": "LEAD_STALE"},
                ids.ACC_OPERATOR), 200)
    _ok(_status(client, moved, {"to": "CONSENT_PENDING"}, ids.ACC_OPERATOR), 200)
    rest, _ = _walk(client, ids.ACC_OPERATOR, 200, cursor)
    rest = {i["id"]: i for i in rest}
    assert str(closed) not in rest
    assert rest[str(moved)]["reason"] == "CONSENT_PENDING"
    assert str(last) in rest
    order = list(rest)
    assert order.index(str(moved)) < order.index(str(last))


def test_a_lead_created_after_the_cursor_is_on_a_later_page(client, engine, ids):
    first = _lead(engine)
    _lead(engine)
    cursor = _walk_to(client, engine, ids, first)
    later = _lead(engine)
    rest, _ = _walk(client, ids.ACC_OPERATOR, 200, cursor)
    assert [i["id"] for i in rest].count(str(later)) == 1


def _cursor_of(doc) -> str:
    raw = doc if isinstance(doc, bytes) else json.dumps(doc).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


GOOD = {"v": 1, "at": "2026-12-01T10:00:00.000000+00:00",
        "id": "00000000-0000-4000-8000-000000000000"}


@pytest.mark.parametrize("cursor", [
    "", "!!!", "a" * 513, _cursor_of(json.dumps(GOOD).replace(",", "," + " " * 400).encode()),
    _cursor_of(b"not json"), _cursor_of(b"[1]"),
    _cursor_of({k: v for k, v in GOOD.items() if k != "id"}), _cursor_of(GOOD | {"x": 1}),
    _cursor_of(GOOD | {"v": 2}), _cursor_of(GOOD | {"v": True}), _cursor_of(GOOD | {"v": "1"}),
    _cursor_of(GOOD | {"at": "2026-12-01T10:00:00"}), _cursor_of(GOOD | {"at": "yesterday"}),
    _cursor_of(GOOD | {"at": 1764583200}), _cursor_of(GOOD | {"id": "lead-7"}),
    _cursor_of(GOOD | {"id": 7}), _cursor_of(b"\xff\xfe"),
], ids=["empty", "alphabet", "too-long", "too-long-but-valid", "not-json", "not-object", "no-id", "extra-key",
        "version-2", "version-true", "version-string", "naive-at", "words-at", "number-at",
        "id-not-uuid", "id-number", "not-ascii"])
def test_a_malformed_cursor_is_422(client, ids, sink, cursor):
    response = _page(client, ids.ACC_OPERATOR, cursor=cursor)
    assert (response.status_code, response.json()["code"]) == (422, "VALIDATION_FAILED")
    assert [e["field"] for e in response.json()["field_errors"]] == ["cursor"]
    assert not [r for r in sink.records if r.event.value == "LIST"]


def test_a_well_formed_cursor_is_accepted(client, ids):
    """And a padded one, under the length bound, too: the long case above is
    refused for its length alone."""
    assert _page(client, ids.ACC_OPERATOR, cursor=_cursor_of(GOOD)).status_code == 200
    padded = _cursor_of(json.dumps(GOOD).replace(",", "," + " " * 100).encode())
    assert len(padded) <= 512
    assert _page(client, ids.ACC_OPERATOR, cursor=padded).status_code == 200
    assert len(_cursor_of(json.dumps(GOOD).replace(",", "," + " " * 400).encode())) > 512


@pytest.mark.parametrize("limit", ["0", "201", "-1", "abc", "1.5", "", "1e2", "9" * 40])
def test_a_limit_outside_1_to_200_is_422(client, ids, limit):
    response = _page(client, ids.ACC_OPERATOR, limit=limit)
    assert (response.status_code, response.json()["code"]) == (422, "VALIDATION_FAILED")
    assert [e["field"] for e in response.json()["field_errors"]] == ["limit"]


@pytest.mark.parametrize("limit,size", [("1", 1), ("200", 200), (None, 50)])
def test_the_limit_bounds_the_page(client, engine, ids, limit, size):
    """At least 201 open leads, so each bound is reached whatever else the
    shared database holds."""
    source = _source(engine)
    _exec(engine, """
        INSERT INTO turab.external_leads (lead_kind, source_id)
        SELECT 'REQUEST', :s FROM generate_series(1, GREATEST(0, 201 - (
            SELECT count(*) FROM turab.external_leads
             WHERE status NOT IN ('CONVERTED', 'DECLINED', 'CLOSED'))))""", s=source)
    params = {} if limit is None else {"limit": limit}
    page = _ok(_page(client, ids.ACC_OPERATOR, **params), 200)
    open_count = _one(engine, "SELECT count(*) FROM turab.external_leads "
                              "WHERE status NOT IN ('CONVERTED', 'DECLINED', 'CLOSED')")
    assert open_count > 200
    assert len(page["items"]) == size and page["next_cursor"] is not None


def test_each_page_is_audited_once_without_the_cursor(client, engine, ids, sink):
    _lead(engine), _lead(engine)
    first = _ok(_page(client, ids.ACC_OPERATOR, limit=1), 200)
    second = _ok(_page(client, ids.ACC_OPERATOR, limit=1, cursor=first["next_cursor"]), 200)
    lists = [r for r in sink.records if r.event.value == "LIST"]
    assert [(r.operation_id, r.resource_kind, r.result_count) for r in lists] == [
        (PAGE, "EXTERNAL_LEAD", len(first["items"])), (PAGE, "EXTERNAL_LEAD",
                                                       len(second["items"]))]
    assert all(r.extra["query_shape"] == ["after_cursor", "excluded_statuses", "limit"]
               for r in lists)
    assert first["next_cursor"] not in json.dumps([r.as_dict() for r in lists], default=str)


def test_the_page_is_one_statement(engine):
    """Delta §3.4: one statement per page, so one snapshot. Counted on the
    session the service is given."""
    from sqlalchemy import event
    from sqlalchemy.orm import Session

    statements = []
    with Session(engine) as session:
        listen = lambda *a: statements.append(a[2])  # noqa: E731
        event.listen(engine, "before_cursor_execute", listen)
        try:
            W.queue_page(session, limit=5, after=None)
            W.queue_page(session, limit=5, after=(datetime.now(timezone.utc), uuid.uuid4()))
        finally:
            event.remove(engine, "before_cursor_execute", listen)
    assert len([q for q in statements if "external_leads" in q]) == 2
