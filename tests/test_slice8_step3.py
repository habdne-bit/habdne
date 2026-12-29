"""Slice 8, step 3: the REQUEST conversion (G8-5 (i)), CORRECTION-009, Q-C2.

Ref: the Slice 8 plan (`docs/gate/SLICE_8_PLAN.md`) §5A.6 (the conversion, in
its order), §5A.7 (audit), §6.1 (mandatory tests 1 and 3), §6.2a (the locks),
§6.7 (RENT), Q-C2 (the unknown lead), sequence row 3; CORRECTION-009
(`docs/contract/CORRECTION-009-lead-conversion-payload.md`) §5, its tests;
P2's delivery (`docs/gate/SLICE_8_PREP_NUMBERS_DELIVERY.md`) §6. Authorized
under the delegation of 2026-12-18 (plan revision 12).

**Isolation.** HTTP tests commit to the shared test database: each test
builds its own leads, parties and grants, and reads only what it built; the
footprints count whole tables, which no other test writes while one runs.

**Collected on a tree without step 3** (the "before" record): the service's
new function, the payload model and the exact writer's new helpers are
reached where used, so each test fails on its own, by an assertion.
"""
from __future__ import annotations

import decimal
import hashlib
import json
import pathlib
import re
import threading
import time
import uuid
from datetime import datetime, timezone

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.orm import Session

from tests.test_slice4_step7 import _all, _exec, _one
from tests.test_slice8_step2 import _denials, _grant, _lead, _party, _source
from turab.auth import contract as C
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
DRAFT = ROOT / "docs" / "gate" / "drafts" / "CORRECTION-009-lead-conversion-payload.DRAFT.md"
REFERENCE = ROOT / "docs" / "contract" / "CORRECTION-009-A-property-payload.md"
CONVERT = "postExternalLeadsLeadIdConvert"
ROUTE = ("/external-leads/{lead_id}/convert", "post")
D = decimal.Decimal
BIGINT_MAX = 2**63 - 1
LONG = "7" * 5000
MINIMAL = {"intent": "EXPLORING", "transaction_intent": "BUY"}
STATUSES = ("DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED", "CONSENT_PENDING",
            "CONSENTED", "PENDING_INFO", "CONVERTED", "DECLINED", "CLOSED")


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


def _convert(client, lead, body, account, key=None):
    return client.post(f"/external-leads/{lead}/convert", json=body,
                       headers=_headers(account, key))


def _convert_raw(client, lead, raw: bytes, account, key=None):
    return client.post(f"/external-leads/{lead}/convert", content=raw,
                       headers={**_headers(account, key), "Content-Type": "application/json"})


def _body(party, consent, target="REQUEST", payload=None, **top):
    return {"party_id": str(party), "consent_id": str(consent), "target": target,
            "payload": dict(MINIMAL) if payload is None else payload, **top}


def _ready(engine, status="CONSENTED", *, kind="REQUEST", party=None):
    """A lead at `status` with its party, a current ASSISTED_ENTRY grant of that
    party, and the lead's source. Returns (lead, party, consent, source)."""
    party = party or _party(engine)
    source = _source(engine)
    lead = _lead(engine, status, kind=kind, party=party if status in (
        "CONSENTED", "PENDING_INFO", "CONVERTED") else None, source=source)
    return lead, party, _grant(engine, party), source


def _ok(response, status=201):
    assert response.status_code == status, response.text
    return response.json()


def _lead_row(engine, lead):
    [row] = _all(engine, """
        SELECT status::text AS status, party_id, converted_request_id, converted_property_id
          FROM turab.external_leads WHERE external_lead_id = :l""", l=lead)
    return row


def _request(engine, request_id):
    [row] = _all(engine, """
        SELECT party_id, status::text AS status, management_mode::text AS management_mode,
               claim_status::text AS claim_status, transaction_intent::text AS ti,
               intent::text AS intent, budget_target_dzd, budget_max_dzd,
               local_location_detail, created_by_account_id
          FROM turab.requests WHERE request_id = :r""", r=request_id)
    return row


def _footprint(engine, lead=None, key=None):
    """Everything a conversion could write, and the key."""
    [counts] = _all(engine, """
        SELECT (SELECT count(*) FROM turab.requests) AS requests,
               (SELECT count(*) FROM turab.resource_consent_bindings) AS bindings,
               (SELECT count(*) FROM turab.observations) AS observations,
               (SELECT count(*) FROM turab.claims) AS claims,
               (SELECT count(*) FROM turab.request_criteria) AS criteria,
               (SELECT count(*) FROM turab.audit_log) AS audit,
               (SELECT count(*) FROM turab.external_leads WHERE status = 'CONVERTED')
                   AS converted""")
    return {**counts,
            "lead": None if lead is None else _lead_row(engine, lead),
            "key": None if key is None else _one(
                engine, "SELECT count(*) FROM turab.idempotency_records "
                        "WHERE idempotency_key = :k", k=key)}


def _refused(engine, call, status, code, lead=None):
    """The refusal, and nothing written: no request, binding, observation,
    claim, criterion or audit row, the lead unchanged, the key free."""
    key = str(uuid.uuid4())
    before = _footprint(engine, lead, key)
    response = call(key)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
    assert _footprint(engine, lead, key) == before, "a refusal writes nothing, consumes no key"
    assert before["key"] == 0
    return response.json()


def _fields(problem):
    return sorted((e["field"], e["code"]) for e in problem.get("field_errors") or ())


def _as_actor(session, account):
    session.execute(text("SELECT set_config('app.account_id', :a, true)"), {"a": str(account)})


# ==============================================================================================
# CORRECTION-009: in the corrections file, as approved (CORRECTION-009 §5, first item)
# ==============================================================================================

def _draft_entry():
    md = DRAFT.read_text(encoding="utf-8")
    [entry] = yaml.safe_load(
        re.search(r"## 3\. The entry, literally.*?```yaml\n(.*?)```", md, re.S).group(1))
    return entry


def _applied_entry():
    doc = yaml.safe_load(C.CORRECTIONS_PATH.read_text(encoding="utf-8"))
    found = [e for e in doc.get("request_body_narrowings") or () if e["id"] == "CORRECTION-009"]
    assert len(found) == 1, "CORRECTION-009 is in request_body_narrowings once"
    return found[0]


def test_correction_009_is_the_drafts_entry_with_its_decision_and_approval_set():
    """The row 0b package: the entry enters the corrections file in step 3,
    `approved` dated. Its REQUEST branch, and every key that says nothing of a
    PROPERTY, is the draft's §3, unchanged. The amendment of 2026-12-29 adds one
    branch and rewrites the three texts that spoke of a PROPERTY."""
    draft, applied = _draft_entry(), _applied_entry()
    assert draft["approved"] is None and draft["decision"].endswith("DRAFT: approval pending.")
    assert applied["approved"] == "2026-12-18"
    assert "delegation of 2026-12-18" in applied["decision"]
    assert "not independently reviewed" in applied["decision"]
    assert "Amended on 2026-12-29" in applied["decision"]
    assert set(applied) == set(draft)
    amended = {"decision", "approved", "add_all_of", "rationale", "runtime_rule", "reference"}
    for key in set(draft) - amended:
        assert applied[key] == draft[key], key
    request, prop = applied["add_all_of"]
    assert [request] == draft["add_all_of"]
    assert prop["if"]["properties"]["target"] == {"const": "PROPERTY"}


def test_the_reference_document_carries_the_applied_entry_literally():
    md = REFERENCE.read_text(encoding="utf-8")
    [entry] = yaml.safe_load(
        re.search(r"## 3\. The entry, literally.*?```yaml\n(.*?)```", md, re.S).group(1))
    assert entry == _applied_entry()
    assert _applied_entry()["reference"] == REFERENCE.relative_to(ROOT).as_posix()


def test_the_effective_contract_carries_the_narrowed_body_the_runtime_reads():
    doc = yaml.safe_load((ROOT / "docs" / "api" / "openapi_effective_v0.2.3.yaml")
                         .read_text(encoding="utf-8"))
    op = doc["paths"][ROUTE[0]][ROUTE[1]]
    body = op["requestBody"]["content"]["application/json"]["schema"]
    assert body == C.effective_request_body(CONVERT)
    assert body["required"] == ["party_id", "consent_id", "target", "payload"]
    assert op["x-turab-correction"]["add-all-of"] == _applied_entry()["add_all_of"]
    assert set(op["responses"]) >= {"201", "403", "404", "409", "422"}, \
        "the frozen 404 stays declared (Q-C2)"


def test_the_payload_model_is_request_create_without_the_three_fields():
    """CORRECTION-009 §2.2: the route's payload model is `RequestCreate`'s,
    field for field, without party_id, management_mode, claim_status."""
    from turab.api.routes.external_leads import RequestConversionPayload
    from turab.api.routes.requests import RequestCreate

    create = {n: f for n, f in RequestCreate.model_fields.items()
              if n not in ("party_id", "management_mode", "claim_status")}
    payload = RequestConversionPayload.model_fields
    assert set(payload) == set(create)
    for name, field in create.items():
        # Metadata objects compare by identity; their reprs state their values.
        assert (payload[name].annotation, repr(payload[name].metadata), payload[name].default,
                payload[name].is_required()) == (field.annotation, repr(field.metadata),
                                                  field.default, field.is_required()), name
    assert RequestConversionPayload.model_config.get("extra") == "forbid"


# ==============================================================================================
# The conversion (§5A.6; §6.1 mandatory test 3)
# ==============================================================================================

@pytest.mark.parametrize("status", ["CONSENTED", "PENDING_INFO"])
def test_a_request_lead_converts_to_one_raw_assisted_request_of_its_party(client, engine, ids,
                                                                          status):
    lead, party, consent, source = _ready(engine, status)
    payload = {**MINIMAL, "budget_target_dzd": 9000000, "budget_max_dzd": 12000000,
               "local_location_detail": "near the market"}
    before = _footprint(engine)
    answer = _ok(_convert(client, lead, _body(party, consent, payload=payload),
                          ids.ACC_OPERATOR))
    assert set(answer) == {"request_id", "property_id", "status"}
    assert (answer["property_id"], answer["status"]) == (None, "CONVERTED")
    request_id = uuid.UUID(answer["request_id"])
    assert _request(engine, request_id) == {
        "party_id": party, "status": "RAW", "management_mode": "ASSISTED",
        "claim_status": "UNCLAIMED", "ti": "BUY", "intent": "EXPLORING",
        "budget_target_dzd": 9000000, "budget_max_dzd": 12000000,
        "local_location_detail": "near the market", "created_by_account_id": ids.ACC_OPERATOR}
    assert _lead_row(engine, lead) == {"status": "CONVERTED", "party_id": party,
                                       "converted_request_id": request_id,
                                       "converted_property_id": None}
    after = _footprint(engine)
    assert after["requests"] == before["requests"] + 1, "one request, no copy"
    assert after["bindings"] == before["bindings"] + 1
    assert after["converted"] == before["converted"] + 1


def test_the_grant_is_bound_to_the_request_for_assisted_entry(client, engine, ids):
    lead, party, consent, _ = _ready(engine)
    request_id = _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))["request_id"]
    rows = _all(engine, """SELECT consent_id, purpose::text AS purpose, request_id, property_id,
                                  bound_by_account_id, revoked_at
                             FROM turab.resource_consent_bindings WHERE request_id = :r""",
                r=request_id)
    assert rows == [{"consent_id": consent, "purpose": "ASSISTED_ENTRY",
                     "request_id": uuid.UUID(request_id), "property_id": None,
                     "bound_by_account_id": ids.ACC_OPERATOR, "revoked_at": None}]


def test_every_provenance_row_carries_the_leads_source(client, engine, ids):
    """§5A.6 (5), G3-10 Q-4 (c): an observation and a claim per field given,
    and the criteria's own, each with the lead's source_id."""
    lead, party, consent, source = _ready(engine)
    payload = {**MINIMAL, "budget_max_dzd": 5000000, "criteria": [
        {"criterion_code": "BEDROOMS_MIN", "importance": "PREFERRED", "operator": "GTE",
         "value": 3}]}
    request_id = _ok(_convert(client, lead, _body(party, consent, payload=payload),
                              ids.ACC_OPERATOR))["request_id"]
    claims = _all(engine, """SELECT attribute_code, source_id, observation_id, extracted_by,
                                    recorded_by_account_id, asserted_by_party_id
                               FROM turab.claims WHERE request_id = :r
                              ORDER BY attribute_code""", r=request_id)
    assert [c["attribute_code"] for c in claims] == [
        "budget_max_dzd", "criterion.BEDROOMS_MIN", "intent", "transaction_intent"]
    assert {c["source_id"] for c in claims} == {source}
    assert {c["extracted_by"] for c in claims} == {"STAFF_RECORDED"}
    assert {c["recorded_by_account_id"] for c in claims} == {ids.ACC_OPERATOR}
    assert {c["asserted_by_party_id"] for c in claims} == {None}, \
        "a staff-recorded value asserts nothing about what the party said"
    observations = _all(engine, """SELECT source_id, party_id, kind::text AS kind
                                     FROM turab.observations
                                    WHERE observation_id = ANY(:o)""",
                        o=list({c["observation_id"] for c in claims}))
    assert len(observations) == 2
    assert {(o["source_id"], o["party_id"]) for o in observations} == {(source, party)}
    criteria = _all(engine, "SELECT criterion_code, value FROM turab.request_criteria "
                            "WHERE request_id = :r", r=request_id)
    assert criteria == [{"criterion_code": "BEDROOMS_MIN", "value": 3}]


def test_the_command_is_audited_with_the_produced_request(client, engine, ids):
    """§5A.7: the produced request id in the audit rows of the command: the
    request's INSERT (its frozen trigger) and the lead's UPDATE, both under
    the operation's context."""
    lead, party, consent, _ = _ready(engine)
    request_id = _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR))["request_id"]
    [inserted] = _all(engine, """SELECT action, actor_account_id, context->>'operation' AS op
                                   FROM turab.audit_log
                                  WHERE entity_table = 'requests' AND entity_id = :r""",
                      r=request_id)
    assert inserted == {"action": "INSERT", "actor_account_id": ids.ACC_OPERATOR, "op": CONVERT}
    [updated] = _all(engine, """SELECT old_row->>'status' AS old, new_row->>'status' AS new,
                                       new_row->>'converted_request_id' AS produced,
                                       actor_account_id, context->>'operation' AS op
                                  FROM turab.audit_log
                                 WHERE entity_table = 'external_leads' AND entity_id = :l
                                   AND action = 'UPDATE'""", l=lead)
    assert updated == {"old": "CONSENTED", "new": "CONVERTED", "produced": request_id,
                       "actor_account_id": ids.ACC_OPERATOR, "op": CONVERT}


def test_a_replay_answers_the_first_conversion_and_writes_nothing_more(client, engine, ids):
    lead, party, consent, _ = _ready(engine)
    key = str(uuid.uuid4())
    first = _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR, key))
    before = _footprint(engine, lead)
    assert _ok(_convert(client, lead, _body(party, consent), ids.ACC_OPERATOR, key)) == first
    assert _footprint(engine, lead) == before
    other = _convert(client, lead, _body(party, consent, payload={
        **MINIMAL, "intent": "READY_TO_ACT"}), ids.ACC_OPERATOR, key)
    assert (other.status_code, other.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")


def test_a_converted_request_is_claimed_in_place(client, engine, ids):
    """§6.1 mandatory test 3: a REQUEST converted from a lead, then claimed by
    its party's account: the same request id, one claim event, no copy."""
    lead, _, consent, _ = _ready(engine, party=ids.KHADIJA)
    request_id = _ok(_convert(client, lead, _body(ids.KHADIJA, consent),
                              ids.ACC_OPERATOR))["request_id"]
    total = _one(engine, "SELECT count(*) FROM turab.requests")
    try:
        claimed = client.post("/records/claim", json={
            "resource_type": "REQUEST", "resource_id": request_id,
            "verification_contact_point_id": str(ids.CP_KHADIJA)},
            headers=_headers(ids.ACC_KHADIJA))
        assert claimed.status_code == 200, claimed.text
        assert claimed.json()["outcome"] == "CLAIMED"
        assert _one(engine, "SELECT count(*) FROM turab.requests") == total, "no copy"
        row = _request(engine, request_id)
        assert (row["party_id"], row["management_mode"], row["claim_status"]) == (
            ids.KHADIJA, "SHARED_MANAGEMENT", "CLAIMED")
        assert _one(engine, "SELECT count(*) FROM turab.record_claim_events "
                            "WHERE request_id = :r", r=request_id) == 1
        assert _lead_row(engine, lead)["converted_request_id"] == uuid.UUID(request_id)
    finally:
        # The seeded party's records as they were for the tests that follow:
        # the claim undone as tests/test_slice2_http.py undoes its own, and the
        # request closed out of the party's open records.
        _exec(engine, "DELETE FROM turab.record_claim_events WHERE request_id = :r",
              r=request_id)
        _exec(engine, """UPDATE turab.requests SET management_mode = 'ASSISTED',
                                claim_status = 'UNCLAIMED' WHERE request_id = :r""",
              r=request_id)
        _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                      "WHERE consent_id = :c", c=consent)


# ==============================================================================================
# What is refused, each before any write and any key (§5A.6; §6.1 mandatory test 1)
# ==============================================================================================

def test_a_request_lead_is_not_converted_to_a_property(client, engine, ids):
    lead, party, consent, _ = _ready(engine)
    problem = _refused(engine, lambda k: _convert(
        client, lead, _body(party, consent, target="PROPERTY", payload={
            "property_type": "LAND", "supply_mode": "PRIVATE", "relation_code": "BROKER"}),
        ids.ACC_OPERATOR, k), 409, "EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE", lead)
    assert "G3-10" in problem["detail"]


def test_a_property_lead_is_not_converted_to_a_request(client, engine, ids):
    lead, party, consent, _ = _ready(engine, kind="PROPERTY")
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent), ids.ACC_OPERATOR, k),
             409, "EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE", lead)


@pytest.mark.parametrize("status", ["DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE",
                                    "CONTACTED", "CONSENT_PENDING"])
def test_nothing_is_converted_before_consented(client, engine, ids, status):
    """§6.1 mandatory test 1: no REQUEST before CONSENTED (nor a PROPERTY:
    `tests/test_a03_property_conversion.py`)."""
    lead, party, consent, _ = _ready(engine, status)
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent), ids.ACC_OPERATOR, k),
             409, "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED", lead)


@pytest.mark.parametrize("status", ["CONVERTED", "DECLINED", "CLOSED"])
def test_a_terminal_lead_is_not_converted(client, engine, ids, status):
    lead, party, consent, _ = _ready(engine, status)
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent), ids.ACC_OPERATOR, k),
             409, "EXTERNAL_LEAD_TERMINAL", lead)


def _revoked(engine, party):
    consent = _grant(engine, party)
    _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                  "WHERE consent_id = :c", c=consent)
    return consent


@pytest.mark.parametrize("case", ["no such grant", "revoked after CONSENTED",
                                  "another scope", "another party's grant",
                                  "the body names another party"])
def test_without_a_current_grant_of_the_leads_party_nothing_is_converted(client, engine, ids,
                                                                         case):
    """§5A.6 (2), §6.2a: the lead's CONSENTED is not evidence; the grant is
    read again, under its lock."""
    lead, party, consent, _ = _ready(engine)
    other = _party(engine)
    body = {
        "no such grant": lambda: _body(party, uuid.uuid4()),
        "revoked after CONSENTED": lambda: _body(party, _revoked(engine, party)),
        "another scope": lambda: _body(party, _grant(engine, party,
                                                     scope="PRIVATE_MATCHING_ONLY")),
        "another party's grant": lambda: _body(party, _grant(engine, other)),
        "the body names another party": lambda: _body(other, _grant(engine, other)),
    }[case]()
    _refused(engine, lambda k: _convert(client, lead, body, ids.ACC_OPERATOR, k),
             409, "CONSENT_NOT_CURRENT", lead)
    assert consent  # the lead's own grant stays as it was: current, unused


def test_a_failure_after_the_first_write_leaves_nothing(client, engine, ids):
    """A criterion the registry does not know is refused by `add_criterion`,
    after the request and the binding were written: the transaction is
    rolled back whole, the key free (one transaction, §5A.6)."""
    lead, party, consent, _ = _ready(engine)
    payload = {**MINIMAL, "criteria": [{"criterion_code": "NOT_A_CRITERION",
                                        "importance": "PREFERRED", "operator": "EQ",
                                        "value": 1}]}
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent, payload=payload),
                                        ids.ACC_OPERATOR, k),
             422, "VALIDATION_FAILED", lead)


# ==============================================================================================
# Authorization and Q-C2
# ==============================================================================================

@pytest.mark.parametrize("account", ["ACC_AMINA", "ACC_REVIEWER"])
def test_a_customer_or_reviewer_is_refused_before_any_lead_is_read(client, engine, ids, sink,
                                                                   account):
    """The role first: an unknown lead answers the same, and no object
    denial is recorded."""
    lead, party, consent, _ = _ready(engine)
    for target in (lead, uuid.uuid4()):
        sink.clear()
        _refused(engine, lambda k: _convert(client, target, _body(party, consent),
                                            getattr(ids, account), k),
                 403, "ROLE_NOT_PERMITTED", lead)
        assert [r.reason_code for r in _denials(sink, CONVERT)] == ["ROLE_NOT_PERMITTED"]
        assert all(r.resource_id is None for r in _denials(sink, CONVERT))


@pytest.mark.parametrize("account", ["ACC_OPERATOR", "ACC_ADMIN"])
def test_an_unknown_lead_is_403_recorded_before_any_write_or_key(client, engine, ids, sink,
                                                                account):
    """Q-C2: never 404 (the frozen 404 stays declared, unused here)."""
    unknown, party = uuid.uuid4(), _party(engine)
    body = _body(party, _grant(engine, party))
    problem = _refused(engine, lambda k: _convert(client, unknown, body, getattr(ids, account), k),
                       403, "OBJECT_NOT_AUTHORIZED")
    assert problem["detail"] == "not an available lead"
    [denied] = _denials(sink, CONVERT)
    assert (denied.reason_code, denied.resource_kind, denied.resource_id) == (
        "OBJECT_NOT_AUTHORIZED", "EXTERNAL_LEAD", unknown)


def test_a_lead_gone_at_the_lock_is_answered_as_an_unknown_lead(client, engine, ids,
                                                                monkeypatch):
    """No application path deletes a lead; one deleted by hand between the
    check and the command's lock is answered as the check answers (403, not
    404), nothing written. The check is made to pass to reach that lock."""
    from turab.services.command import ALLOW_DECISION, CommandService

    monkeypatch.setattr(CommandService, "authorize_lead_exists",
                        lambda self, lead_id, operation_id: ALLOW_DECISION)
    party = _party(engine)
    body = _body(party, _grant(engine, party))
    problem = _refused(engine, lambda k: _convert(client, uuid.uuid4(), body,
                                                  ids.ACC_OPERATOR, k),
                       403, "OBJECT_NOT_AUTHORIZED")
    assert problem["detail"] == "not an available lead"


def test_the_unknown_lead_answers_as_on_the_other_lead_operations(client, engine, ids):
    unknown, party = uuid.uuid4(), _party(engine)
    convert = _convert(client, unknown, _body(party, _grant(engine, party)), ids.ACC_OPERATOR)
    status = client.post(f"/external-leads/{unknown}/status", json={"to": "CONSENT_PENDING"},
                         headers=_headers(ids.ACC_OPERATOR))
    strip = lambda r: {k: v for k, v in r.json().items() if k != "trace_id"}  # noqa: E731
    assert (convert.status_code, strip(convert)) == (status.status_code, strip(status))


# ==============================================================================================
# The body: CORRECTION-009 §5 and P2's delivery §6, through the conversion route
# ==============================================================================================

@pytest.mark.parametrize("drop", ["target", "payload"])
def test_a_body_without_target_or_payload_is_422(client, engine, ids, drop):
    lead, party, consent, _ = _ready(engine)
    body = _body(party, consent)
    del body[drop]
    problem = _refused(engine, lambda k: _convert(client, lead, body, ids.ACC_OPERATOR, k),
                       422, "VALIDATION_FAILED", lead)
    assert _fields(problem) == [(drop, "VALIDATION_FAILED")]


@pytest.mark.parametrize("extra", ["party_id", "management_mode", "claim_status", "anything"])
def test_a_request_payload_with_a_field_it_does_not_declare_is_422(client, engine, ids, extra):
    lead, party, consent, _ = _ready(engine)
    payload = {**MINIMAL, extra: {"party_id": str(party), "management_mode": "ASSISTED",
                                  "claim_status": "UNCLAIMED", "anything": 1}[extra]}
    problem = _refused(engine, lambda k: _convert(client, lead, _body(party, consent,
                                                                      payload=payload),
                                                  ids.ACC_OPERATOR, k),
                       422, "VALIDATION_FAILED", lead)
    assert _fields(problem) == [(f"payload.{extra}", "UNKNOWN_FIELD")]


@pytest.mark.parametrize("missing", ["intent", "transaction_intent"])
def test_a_request_payload_without_a_required_field_is_422(client, engine, ids, missing):
    lead, party, consent, _ = _ready(engine)
    payload = {k: v for k, v in MINIMAL.items() if k != missing}
    problem = _refused(engine, lambda k: _convert(client, lead, _body(party, consent,
                                                                      payload=payload),
                                                  ids.ACC_OPERATOR, k),
                       422, "VALIDATION_FAILED", lead)
    assert _fields(problem) == [(f"payload.{missing}", "VALIDATION_FAILED")]


def test_incoherent_budgets_are_422(client, engine, ids):
    lead, party, consent, _ = _ready(engine)
    payload = {**MINIMAL, "budget_target_dzd": 10, "budget_max_dzd": 9}
    _refused(engine, lambda k: _convert(client, lead, _body(party, consent, payload=payload),
                                        ids.ACC_OPERATOR, k), 422, "VALIDATION_FAILED", lead)


#: Bodies and the route's verdict on an unknown lead: 422 where the body is
#: refused, 403 OBJECT_NOT_AUTHORIZED where it passes every body check.
_P, _K = str(uuid.UUID(int=1)), str(uuid.UUID(int=2))
AGREEMENT = [
    ("minimal REQUEST", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
                         "payload": MINIMAL}),
    ("RENT", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
              "payload": {**MINIMAL, "transaction_intent": "RENT"}}),
    ("PROPERTY", {"party_id": _P, "consent_id": _K, "target": "PROPERTY", "payload": {
        "property_type": "LAND", "supply_mode": "PRIVATE", "relation_code": "BROKER",
        "land_area_m2": 250, "canonical_location_id": None}}),
    ("PROPERTY, a payload it does not declare", {
        "party_id": _P, "consent_id": _K, "target": "PROPERTY", "payload": {"anything": 1}}),
    ("PROPERTY, an area of 0", {"party_id": _P, "consent_id": _K, "target": "PROPERTY",
                                "payload": {"property_type": "LAND", "supply_mode": "PRIVATE",
                                            "relation_code": "BROKER", "land_area_m2": 0}}),
    ("every field", {"party_id": _P, "consent_id": _K, "target": "REQUEST", "payload": {
        **MINIMAL, "payment": "CASH", "desired_property_type": None,
        "property_type_importance": "FLEXIBLE", "primary_location_id": None,
        "location_importance": "PREFERRED", "local_location_detail": "x",
        "budget_target_dzd": 1, "budget_max_dzd": 2, "budget_importance": "REQUIRED",
        "budget_flexibility": "LOW", "criteria": [
            {"criterion_code": "ROOMS_MIN", "importance": "PREFERRED", "operator": "GTE",
             "value": 2, "sort_order": 5}]}}),
    ("a body that is not an object", []),
    ("target absent", {"party_id": _P, "consent_id": _K, "payload": MINIMAL}),
    ("payload absent", {"party_id": _P, "consent_id": _K, "target": "REQUEST"}),
    ("target unknown", {"party_id": _P, "consent_id": _K, "target": "OFFER",
                        "payload": MINIMAL}),
    ("party_id not a uuid", {"party_id": "nope", "consent_id": _K, "target": "REQUEST",
                             "payload": MINIMAL}),
    ("payload not an object", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
                               "payload": 3}),
    ("intent unknown", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
                        "payload": {**MINIMAL, "intent": "SOON"}}),
    ("negative budget", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
                         "payload": {**MINIMAL, "budget_max_dzd": -1}}),
    ("a budget that is a string", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
                                   "payload": {**MINIMAL, "budget_max_dzd": "10"}}),
    ("a criterion without its value", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
                                       "payload": {**MINIMAL, "criteria": [
                                           {"criterion_code": "ROOMS_MIN",
                                            "importance": "PREFERRED", "operator": "GTE"}]}}),
    ("payload carries claim_status", {"party_id": _P, "consent_id": _K, "target": "REQUEST",
                                      "payload": {**MINIMAL, "claim_status": "UNCLAIMED"}}),
]

#: Bodies the contract accepts and the route refuses, each for a stated
#: reason (CORRECTION-009 §6; F-3; `RequestCreate`'s own rules).
KNOWN_DIFFERENCES = [
    ("an unknown top-level key: every body here is closed",
     {"party_id": _P, "consent_id": _K, "target": "REQUEST", "payload": MINIMAL, "x": 1}),
    ("an unknown criterion key: RequestCriterionInput is closed",
     {"party_id": _P, "consent_id": _K, "target": "REQUEST", "payload": {**MINIMAL, "criteria": [
         {"criterion_code": "ROOMS_MIN", "importance": "PREFERRED", "operator": "GTE",
          "value": 2, "x": 1}]}}),
    ("a budget the bigint column cannot hold (F-3)",
     {"party_id": _P, "consent_id": _K, "target": "REQUEST",
      "payload": {**MINIMAL, "budget_max_dzd": BIGINT_MAX + 1}}),
    ("a sort_order the smallint column cannot hold",
     {"party_id": _P, "consent_id": _K, "target": "REQUEST", "payload": {**MINIMAL, "criteria": [
         {"criterion_code": "ROOMS_MIN", "importance": "PREFERRED", "operator": "GTE",
          "value": 2, "sort_order": 40000}]}}),
    ("an area the numeric(12,2) column rounds to 0 (F-3)",
     {"party_id": _P, "consent_id": _K, "target": "PROPERTY", "payload": {
         "property_type": "LAND", "supply_mode": "PRIVATE", "relation_code": "BROKER",
         "land_area_m2": 0.004}}),
    ("a target budget above the maximum (CHECK budget_target_dzd <= budget_max_dzd)",
     {"party_id": _P, "consent_id": _K, "target": "REQUEST",
      "payload": {**MINIMAL, "budget_target_dzd": 2, "budget_max_dzd": 1}}),
]


@pytest.mark.parametrize("label, body", AGREEMENT, ids=[a[0] for a in AGREEMENT])
def test_the_route_refuses_what_the_contract_refuses(client, engine, ids, label, body):
    """CORRECTION-009 §5: the route's verdicts equal `body_violations`' on the
    same bodies (the runtime's judge on the effective body)."""
    judged = C.body_violations(C.effective_request_body(CONVERT), body, C.load_contract())
    response = _convert(client, uuid.uuid4(), body, ids.ACC_OPERATOR)
    if judged:
        assert response.status_code == 422, (label, response.text)
        assert len(response.json()["field_errors"]) == len(judged), (label, judged)
    else:
        assert (response.status_code, response.json()["code"]) == (
            403, "OBJECT_NOT_AUTHORIZED"), (label, response.text)


@pytest.mark.parametrize("label, body", KNOWN_DIFFERENCES, ids=[k[0] for k in KNOWN_DIFFERENCES])
def test_where_the_route_is_stricter_than_the_contract_it_says_why(client, ids, label, body):
    assert C.body_violations(C.effective_request_body(CONVERT), body, C.load_contract()) == []
    response = _convert(client, uuid.uuid4(), body, ids.ACC_OPERATOR)
    assert (response.status_code, response.json()["code"]) == (422, "VALIDATION_FAILED"), label


def _budget_body(party, consent, literal):
    return ('{"party_id": "%s", "consent_id": "%s", "target": "REQUEST", "payload": '
            '{"intent": "EXPLORING", "transaction_intent": "BUY", "budget_max_dzd": %s}}'
            % (party, consent, literal)).encode()


@pytest.mark.parametrize("literal, stored", [
    ("1.0", 1), ("1E+3", 1000), ("9007199254740993.0", 9007199254740993),
    ("9223372036854775807.0", BIGINT_MAX)])
def test_an_integral_budget_is_converted_and_stored_exactly(client, engine, ids, literal,
                                                            stored):
    """CORRECTION-009 §6, P2's delivery §6: the text parsed exactly, judged as
    the schema judges it, the column holding the exact value
    (9007199254740993, not ...992)."""
    lead, party, consent, _ = _ready(engine)
    answer = _ok(_convert_raw(client, lead, _budget_body(party, consent, literal),
                              ids.ACC_OPERATOR))
    assert _request(engine, answer["request_id"])["budget_max_dzd"] == stored


@pytest.mark.parametrize("literal", ["1e-400", "1.0000000000000001", "0.99999999999999999",
                                     "1.5"])
def test_a_budget_that_is_not_an_integer_is_refused_as_the_schema_refuses_it(client, engine,
                                                                             ids, literal):
    lead, party, consent, _ = _ready(engine)
    problem = _refused(engine, lambda k: _convert_raw(
        client, lead, _budget_body(party, consent, literal), ids.ACC_OPERATOR, k),
        422, "VALIDATION_FAILED", lead)
    assert problem["field_errors"] == [{"field": "payload.budget_max_dzd",
                                        "code": "VALIDATION_FAILED",
                                        "message": "not of type integer"}]


@pytest.mark.parametrize("literal", ["1e400", LONG, str(BIGINT_MAX + 1)],
                         ids=["1e400", "5000 digits", "BIGINT_MAX + 1"])
def test_a_budget_the_column_cannot_hold_is_refused_as_not_storable(client, engine, ids,
                                                                    literal):
    """The schema accepts it (no maximum); the column cannot hold it (F-3):
    422 from the route's model, before the key, no row."""
    raw = _budget_body(_P, _K, literal)
    assert C.body_violations(C.effective_request_body(CONVERT), json.loads(
        raw, parse_float=D, parse_int=lambda s: D(s) if len(s) > 4300 else int(s)),
        C.load_contract()) == []
    lead, party, consent, _ = _ready(engine)
    problem = _refused(engine, lambda k: _convert_raw(
        client, lead, _budget_body(party, consent, literal), ids.ACC_OPERATOR, k),
        422, "VALIDATION_FAILED", lead)
    assert [e["field"] for e in problem["field_errors"]] == ["payload.budget_max_dzd"]


@pytest.mark.parametrize("raw, status", [
    (b"\xff\xfe{}", 400), (b"{not json", 422), (b'{"party_id": NaN}', 422),
    (b"[" * 100000, 400)], ids=["not UTF-8", "not JSON", "NaN", "nested too deeply"])
def test_a_body_that_does_not_parse_is_a_classified_refusal_before_the_key(client, engine, ids,
                                                                          raw, status):
    lead, _, _, _ = _ready(engine)
    _refused(engine, lambda k: _convert_raw(client, lead, raw, ids.ACC_OPERATOR, k),
             status, "VALIDATION_FAILED", lead)


def test_the_fingerprint_of_a_body_with_a_decimal_is_exact():
    """P2's delivery §6: `json.dumps(default=str)` wrote a Decimal as a
    string, so 1.5 and "1.5" had one fingerprint. Equal numbers still agree."""
    from turab.services.idempotency import canonical_request_hash as h

    assert h({"v": D("1.5")}) != h({"v": "1.5"})
    assert h({"v": D("1.5")}) == h({"v": 1.5})
    assert h({"v": [D("0.1000000000000000000001")]}) != h({"v": [0.1]})


@pytest.mark.parametrize("body", [
    {"b": 1, "a": [1.5, None, True], "c": {"z": "é", "y": 2}},
    {"id": uuid.UUID(int=7), "at": datetime(2026, 1, 1, tzinfo=timezone.utc)},
    {}, [], {"n": 10**30, "f": 1e-7, "s": "\u0000\u2028"},
    {"f": float("inf")}, {1: "an integer key"}],
    ids=["nested", "uuid and datetime", "empty object", "empty list", "numbers and text",
         "a non-finite float", "an integer key"])
def test_the_fingerprint_of_a_body_without_a_decimal_is_unchanged(body):
    """Byte for byte the formula before step 3, so no stored fingerprint
    changes: over everything `json.dumps(default=str)` accepted, including
    what the exact writer refuses (a non-finite float, a non-string key)."""
    from turab.services.idempotency import canonical_request_hash

    before = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                                       ensure_ascii=False, default=str).encode()).hexdigest()
    assert canonical_request_hash(body) == before


def _criterion_body(party, consent, value_literal):
    return ('{"party_id": "%s", "consent_id": "%s", "target": "REQUEST", "payload": '
            '{"intent": "EXPLORING", "transaction_intent": "BUY", "criteria": [{'
            '"criterion_code": "BUILT_AREA_MIN", "importance": "PREFERRED", "operator": "GTE", '
            '"value": %s}]}}' % (party, consent, value_literal)).encode()


def test_a_key_reused_with_a_number_and_then_its_string_is_a_conflict(client, engine, ids):
    """The fingerprint through the route: the body's Decimal is kept."""
    lead, party, consent, _ = _ready(engine)
    key = str(uuid.uuid4())
    _ok(_convert_raw(client, lead, _criterion_body(party, consent, "1.5"), ids.ACC_OPERATOR,
                     key))
    again = _convert_raw(client, lead, _criterion_body(party, consent, '"1.5"'),
                         ids.ACC_OPERATOR, key)
    assert (again.status_code, again.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")


def test_a_criterions_value_is_stored_exactly_in_jsonb(client, engine, ids):
    """P2's delivery §6: the criterion's jsonb value and its provenance claim
    hold the number as sent, a JSON number, not a string or a float."""
    exact = "0.1000000000000000055511151231257827021181583404541015625"
    lead, party, consent, _ = _ready(engine)
    request_id = _ok(_convert_raw(client, lead, _criterion_body(party, consent, exact),
                                  ids.ACC_OPERATOR))["request_id"]
    [row] = _all(engine, """SELECT value::text AS v, jsonb_typeof(value) AS t
                              FROM turab.request_criteria WHERE request_id = :r""",
                 r=request_id)
    assert row == {"v": exact, "t": "number"}
    [claim] = _all(engine, """SELECT (claimed_value->'value')::text AS v,
                                     jsonb_typeof(claimed_value->'value') AS t
                                FROM turab.claims
                               WHERE request_id = :r
                                 AND attribute_code = 'criterion.BUILT_AREA_MIN'""",
                   r=request_id)
    assert claim == {"v": exact, "t": "number"}
    [observed] = _all(engine, """
        SELECT (o.payload->'after'->'criterion.BUILT_AREA_MIN'->'value')::text AS v,
               jsonb_typeof(o.payload->'after'->'criterion.BUILT_AREA_MIN'->'value') AS t
          FROM turab.observations o JOIN turab.claims c ON c.observation_id = o.observation_id
         WHERE c.request_id = :r AND c.attribute_code = 'criterion.BUILT_AREA_MIN'""",
                      r=request_id)
    assert observed == {"v": exact, "t": "number"}


def test_the_exact_writer_keeps_its_output_without_the_options():
    from turab import exact_json

    value = {"b": [1, D("2.50"), None], "a": "é"}
    assert exact_json.dumps(value) == '{"b":[1,2.50,null],"a":"é"}'
    assert exact_json.dumps(value, sort_keys=True) == '{"a":"é","b":[1,2.50,null]}'
    assert exact_json.dumps({"u": uuid.UUID(int=1)}, default=str) == (
        '{"u":"00000000-0000-0000-0000-000000000001"}')
    with pytest.raises(TypeError):
        exact_json.dumps({"u": uuid.UUID(int=1)})
    assert exact_json.holds_decimal([{"a": D("1")}]) and not exact_json.holds_decimal([1.0])


# ==============================================================================================
# The locks (§6.2a): the grant read FOR SHARE in the conversion's transaction
# ==============================================================================================

def _wait_for_a_lock_wait(engine, timeout=30.0):
    deadline = time.monotonic() + timeout
    with engine.connect() as probe:
        while time.monotonic() < deadline:
            if probe.execute(text("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = "
                                  "'Lock' AND pid <> pg_backend_pid()")).scalar_one():
                return
            probe.rollback()
            time.sleep(0.05)
    raise AssertionError("no backend waited on a lock")


REVOKE = "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() " \
         "WHERE consent_id = :c"


def test_a_revocation_waits_for_the_conversion_that_read_the_grant(engine, ids):
    """While the conversion's transaction is open, a revoking UPDATE cannot
    pass (it times out); the conversion commits first, then the revocation
    passes. Without FOR SHARE the UPDATE would not wait."""
    lead, party, consent, _ = _ready(engine)
    command = Session(engine)
    try:
        with command.begin():
            _as_actor(command, ids.ACC_OPERATOR)
            row = W.convert(command, lead_id=lead, target="REQUEST", party_id=party,
                            consent_id=consent, payload=dict(MINIMAL),
                            account_id=ids.ACC_OPERATOR)
            with engine.connect() as other:
                other.execute(text("SET lock_timeout = '300ms'"))
                with pytest.raises((OperationalError, DBAPIError), match="lock timeout"):
                    other.execute(text(REVOKE), {"c": consent})
                other.rollback()
        with engine.begin() as other:
            other.execute(text("SET LOCAL lock_timeout = '2s'"))
            assert other.execute(text(REVOKE), {"c": consent}).rowcount == 1
    finally:
        command.close()
    assert _lead_row(engine, lead)["converted_request_id"] == row["request_id"]
    assert _one(engine, "SELECT count(*) FROM turab.resource_consent_bindings "
                        "WHERE request_id = :r", r=row["request_id"]) == 1


def test_two_conversions_of_one_lead_at_once_make_one_request(engine, ids):
    """The lead is read FOR UPDATE: a second conversion waits for the first,
    then reads the lead CONVERTED and is refused as terminal, writing
    nothing. Read without the lock, it would write a second request."""
    lead, party, consent, _ = _ready(engine)
    outcome: dict = {}

    def second():
        with Session(engine) as other:
            try:
                with other.begin():
                    other.execute(text("SET LOCAL lock_timeout = '10s'"))
                    _as_actor(other, ids.ACC_OPERATOR)
                    outcome["row"] = W.convert(
                        other, lead_id=lead, target="REQUEST", party_id=party,
                        consent_id=consent, payload=dict(MINIMAL), account_id=ids.ACC_OPERATOR)
            except Exception as exc:  # reported by the assertions below
                outcome["error"] = exc

    first = Session(engine)
    try:
        with first.begin():
            _as_actor(first, ids.ACC_OPERATOR)
            row = W.convert(first, lead_id=lead, target="REQUEST", party_id=party,
                            consent_id=consent, payload=dict(MINIMAL),
                            account_id=ids.ACC_OPERATOR)
            worker = threading.Thread(target=second)
            worker.start()
            _wait_for_a_lock_wait(engine)
        worker.join(15)
    finally:
        first.close()
    assert "row" not in outcome, "a second request from one lead"
    assert type(outcome.get("error")).__name__ == "LeadTerminal", outcome
    assert _lead_row(engine, lead)["converted_request_id"] == row["request_id"]
    assert _one(engine, "SELECT count(*) FROM turab.resource_consent_bindings "
                        "WHERE consent_id = :c", c=consent) == 1


def test_a_conversion_waits_for_a_revocation_in_progress_then_refuses(engine, ids):
    """A revocation not yet committed holds the grant's row: the conversion
    waits on its FOR SHARE, then reads the committed row, REVOKED, and
    refuses CONSENT_NOT_CURRENT, writing nothing."""
    lead, party, consent, _ = _ready(engine)
    outcome: dict = {}

    def convert():
        with Session(engine) as other:
            try:
                with other.begin():
                    other.execute(text("SET LOCAL lock_timeout = '10s'"))
                    _as_actor(other, ids.ACC_OPERATOR)
                    outcome["row"] = W.convert(
                        other, lead_id=lead, target="REQUEST", party_id=party,
                        consent_id=consent, payload=dict(MINIMAL), account_id=ids.ACC_OPERATOR)
            except Exception as exc:  # reported by the assertions below
                outcome["error"] = exc

    before = _footprint(engine, lead)
    with engine.connect() as revoking:
        revoking.execute(text(REVOKE), {"c": consent})
        worker = threading.Thread(target=convert)
        worker.start()
        _wait_for_a_lock_wait(engine)
        revoking.commit()
    worker.join(15)
    assert "row" not in outcome, "converted under a grant being revoked"
    assert type(outcome.get("error")).__name__ == "ConsentNotCurrent", outcome
    # The one audit row added is the revocation's own (the grant's trigger).
    assert _footprint(engine, lead) == {**before, "audit": before["audit"] + 1}
    assert _one(engine, "SELECT entity_table FROM turab.audit_log "
                        "ORDER BY audit_id DESC LIMIT 1") == "consent_grants"


# ==============================================================================================
# RENT and BUY (§6.7; Q-A6): RAW, never activated, nothing matched
# ==============================================================================================

def _downstream(engine):
    [row] = _all(engine, """
        SELECT (SELECT count(*) FROM turab.match_candidates) AS candidates,
               (SELECT count(*) FROM turab.match_diagnostic_runs) AS runs,
               (SELECT count(*) FROM turab.opportunities) AS opportunities,
               (SELECT count(*) FROM turab.tasks) AS tasks,
               (SELECT count(*) FROM turab.communication_threads) AS threads""")
    return row


@pytest.mark.parametrize("intent", ["RENT", "BUY"])
def test_a_conversion_activates_nothing_and_matches_nothing(client, engine, ids, intent):
    lead, party, consent, _ = _ready(engine)
    before = _downstream(engine)
    payload = {**MINIMAL, "transaction_intent": intent, "budget_max_dzd": 30000}
    request_id = _ok(_convert(client, lead, _body(party, consent, payload=payload),
                              ids.ACC_OPERATOR))["request_id"]
    row = _request(engine, request_id)
    assert (row["status"], row["management_mode"], row["claim_status"], row["ti"]) == (
        "RAW", "ASSISTED", "UNCLAIMED", intent)
    assert _downstream(engine) == before, "no candidate, run, opportunity, task or thread"
    run = client.post(f"/requests/{request_id}/matching/run", headers=_headers(ids.ACC_OPERATOR),
                      json={"matching_policy_version": "0.2.0", "property_ids": []})
    assert (run.status_code, run.json()["code"]) == (409, "REQUEST_NOT_MATCHABLE"), run.text
    assert _downstream(engine) == before


def test_a_converted_rent_request_activated_later_is_still_refused_by_g4_5r(client, engine,
                                                                            ids):
    """Q-A6: a RENT request may be recorded; a matching run on it stays
    refused with G4-5R's 422, even once a later staff command activates it
    (RAW, CONTACTED, QUALIFIED, ACTIVE: the request state command)."""
    lead, party, consent, _ = _ready(engine)
    payload = {**MINIMAL, "transaction_intent": "RENT", "budget_max_dzd": 30000}
    request_id = _ok(_convert(client, lead, _body(party, consent, payload=payload),
                              ids.ACC_OPERATOR))["request_id"]
    for target in ("CONTACTED", "QUALIFIED", "ACTIVE"):
        _ok(client.post(f"/requests/{request_id}/state", json={"target_status": target},
                        headers=_headers(ids.ACC_OPERATOR)), 200)
    before = _downstream(engine)
    run = client.post(f"/requests/{request_id}/matching/run", headers=_headers(ids.ACC_OPERATOR),
                      json={"matching_policy_version": "0.2.0", "property_ids": []})
    assert (run.status_code, run.json()["code"]) == (422, "MATCHING_INPUT_REFUSED"), run.text
    assert "G4-5R" in run.json()["detail"] or "rent period" in run.json()["detail"]
    assert _downstream(engine) == before
