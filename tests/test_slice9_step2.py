"""Slice 9, step 2: the addendum's six operations, and the switch.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.3, §7; the Contract Delta
`docs/gate/drafts/CONTRACT_DELTA_SLICE9_ai_assistance.md`; its addendum
`docs/contract/addenda/ADD-SLICE9_ai_assistance.yaml`; Developer Reference
Spec v0.1 §16, §17, §24 (M-14), §26 (H).

**Isolation.** HTTP tests commit to the shared test database: each builds its
own rows and reads only those. The whole-schema digests compare the database
before and after one call, while nothing else writes.

**Collected on a tree without step 2** (the before record): what step 2 adds
is reached where it is used, so each test fails on its own.
"""
from __future__ import annotations

import copy
import functools
import hashlib
import json
import pathlib
import re
import uuid
from datetime import datetime

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_slice4_step7 import (_all, _criterion, _exec, _headers, _offer, _one, _property,
                                     _request, _run)
from tests.test_slice5_step3 import _make_alias
from tests.test_slice8_step2 import _holds
from tests.test_slice9_step1 import AD, _changed, _Module, _others
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADDENDUM = ROOT / "docs" / "contract" / "addenda" / "ADD-SLICE9_ai_assistance.yaml"
DELTA = ROOT / "docs" / "gate" / "drafts" / "CONTRACT_DELTA_SLICE9_ai_assistance.md"
VARIABLE = "TURAB_AI_ASSISTANCE"

PROPOSE = "postObservationsObservationIdAiProposals"
LIST = "getObservationsObservationIdAiProposals"
DECIDE = "postAiProposalsProposalIdDecision"
NARRATIVE = "getMatchesMatchIdNarrative"
PROPERTY_FLAGS = "getPropertiesPropertyIdAssistanceFlags"
REQUEST_FLAGS = "getRequestsRequestIdAssistanceFlags"
SIX = (PROPOSE, LIST, DECIDE, NARRATIVE, PROPERTY_FLAGS, REQUEST_FLAGS)
GENERATING = (PROPOSE, NARRATIVE, PROPERTY_FLAGS, REQUEST_FLAGS)
#: operation -> (the audit kind of its object, the detail of an unknown one).
OBJECT = {PROPOSE: ("OBSERVATION", "not an available observation"),
          LIST: ("OBSERVATION", "not an available observation"),
          DECIDE: ("AI_PROPOSAL", "not an available proposal"),
          NARRATIVE: ("MATCH_CANDIDATE", "not an available match"),
          PROPERTY_FLAGS: ("PROPERTY", "not an available property"),
          REQUEST_FLAGS: ("REQUEST", "not an available request")}

N = _Module("turab.assistance.narrative")


@pytest.fixture(autouse=True)
def switched_on(monkeypatch):
    monkeypatch.setenv(VARIABLE, "on")


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture(scope="module")
def app(app_engine):
    """One app for the module: it is stateless but for the auditor, and building
    it is most of a short test's time."""
    from turab.app import create_app

    return create_app(engine=app_engine)


@pytest.fixture
def client(app, sink):
    """Each test has its own audit sink; `deps.get_auditor` reads it per request."""
    app.state.auditor = AccessAuditor(sink)
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


# --- helpers ------------------------------------------------------------------------

def _observation(engine, words=AD):
    return _one(engine, """INSERT INTO turab.observations (kind, raw_text) VALUES ('TEXT', :t)
                           RETURNING observation_id""", t=words)


def _flat(engine, kind="APARTMENT", *, location=None, land=None, built=None):
    return _one(engine, """
        INSERT INTO turab.properties (property_type, management_mode, claim_status,
                                      canonical_location_id, land_area_m2, built_area_m2)
        VALUES (CAST(:k AS turab.property_type), 'ASSISTED', 'UNCLAIMED', :l, :land, :built)
        RETURNING property_id""", k=kind, l=location, land=land, built=built)


def _place(engine):
    return _one(engine, "SELECT location_id FROM turab.locations WHERE active_for_selection "
                        "ORDER BY code LIMIT 1")


def _call(client, operation, ids_, account, key=None, body=None):
    """The operation on its object, with a body it accepts unless one is given."""
    o, p = ids_.get("observation"), ids_.get("property")
    paths = {
        PROPOSE: ("post", f"/observations/{o}/ai-proposals", {"property_id": str(p)}),
        LIST: ("get", f"/observations/{o}/ai-proposals", None),
        DECIDE: ("post", f"/ai-proposals/{ids_.get('proposal')}/decision",
                 {"decision": "REJECTED", "reason_code": "AI_NOT_IN_SOURCE"}),
        NARRATIVE: ("get", f"/matches/{ids_.get('match')}/narrative", None),
        PROPERTY_FLAGS: ("get", f"/properties/{p}/assistance-flags", None),
        REQUEST_FLAGS: ("get", f"/requests/{ids_.get('request')}/assistance-flags", None)}
    method, path, default = paths[operation]
    headers = _headers(account, key) if account else {}
    if method == "get":
        return client.get(path, headers=headers)
    return client.post(path, headers=headers, json=default if body is None else body)


def _ok(response, status=200):
    assert response.status_code == status, response.text
    return response.json()


def _problem(response):
    return response.status_code, response.json().get("code")


def _propose(client, engine, ids, words=AD, kind="APARTMENT"):
    """(observation, property, the answer's proposals by field)."""
    made = {"observation": _observation(engine, words), "property": _flat(engine, kind)}
    body = _ok(_call(client, PROPOSE, made, ids.ACC_OPERATOR), 201)
    return made, {p["attribute_code"] or p["kind"]: p for p in body["proposals"]}


@pytest.fixture
def make_world(client, engine, ids):
    """One object of each kind, all known. Built by the call, in the test's
    own body, so a tree without step 2 fails there and not in a fixture."""
    def make():
        made, found = _propose(client, engine, ids)
        req, prop = _request(engine, ids), _property(engine)
        _offer(engine, ids, prop)
        [match] = _run(client, ids, req, [prop]).json()["matches"]
        return {**made, "proposal": found["PRICE"]["proposal_id"], "request": req,
                "match": match["match_id"]}
    return make


def _unknown():
    return {k: uuid.uuid4() for k in ("observation", "property", "proposal", "request", "match")}


def _key_free(engine, key):
    return _one(engine, "SELECT count(*) FROM turab.idempotency_records "
                        "WHERE idempotency_key = :k", k=key) == 0


def _state(engine):
    """Every table of the schema, the audit log and this slice's included."""
    with engine.connect() as conn:
        own = {t: conn.execute(text(f"SELECT count(*) FROM turab.{t}")).scalar_one()
               for t in ("ai_proposals", "ai_proposal_decisions", "audit_log")}
        return {**_others(conn), **own}


def _events(sink, operation, *kinds):
    return [r for r in sink.records if r.operation_id == operation and r.event.value in kinds]


@functools.cache
def _schemas():
    assert ADDENDUM.exists(), "ADD-SLICE9 does not exist"
    return yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["components"]["schemas"]


def _fits(value, schema, where="$"):
    """The JSON Schema keywords the addendum's answers use; an unknown keyword
    fails the test rather than being skipped."""
    known = {"$ref", "type", "enum", "const", "format", "required", "properties", "description",
             "additionalProperties", "items", "uniqueItems", "minimum", "maximum", "oneOf", "maxItems"}
    assert set(schema) <= known, set(schema) - known
    if "$ref" in schema:
        return _fits(value, _schemas()[schema["$ref"].rsplit("/", 1)[1]], where)
    if "oneOf" in schema:
        good = 0
        for option in schema["oneOf"]:
            try:
                _fits(value, option, where)
                good += 1
            except AssertionError:
                pass
        assert good == 1, f"{where}: {value!r} fits {good} of oneOf"
        return
    kinds = schema.get("type", [])
    kinds = kinds if isinstance(kinds, list) else [kinds]
    python = {"object": dict, "array": list, "string": str, "integer": int,
              "number": (int, float), "null": type(None), "boolean": bool}
    assert not kinds or any(isinstance(value, python[k])
                            and isinstance(value, bool) == (k == "boolean")
                            for k in kinds), f"{where}: {value!r} is not {kinds}"
    if value is None:
        return
    assert value in schema.get("enum", [value]), f"{where}: {value!r}"
    assert value == schema.get("const", value), f"{where}: {value!r}"
    if schema.get("format") == "uuid":
        assert str(uuid.UUID(value)) == value, where
    if schema.get("format") == "date-time":
        assert datetime.fromisoformat(value).tzinfo is not None, where
    if isinstance(value, (int, float)):
        assert schema.get("minimum", value) <= value <= schema.get("maximum", value), where
    if isinstance(value, dict):
        assert set(schema.get("required", ())) <= set(value), f"{where}: {sorted(value)}"
        properties = schema.get("properties", {})
        assert schema.get("additionalProperties") is not False or set(value) <= set(properties), (
            f"{where}: {set(value) - set(properties)}")
        for k, v in value.items():
            if k in properties:
                _fits(v, properties[k], f"{where}.{k}")
    if isinstance(value, list):
        assert len(value) <= schema.get("maxItems", len(value)), where
        for i, v in enumerate(value):
            _fits(v, schema.get("items", {}), f"{where}[{i}]")


# ======================================================================================
# The addendum
# ======================================================================================

def test_the_addendum_is_bound_to_the_delta():
    assert ADDENDUM.exists(), "ADD-SLICE9 does not exist"
    meta = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["addendum"]
    assert (meta["id"], meta["kind"]) == ("ADD-SLICE9", "ADDITION")
    assert ROOT / meta["delta_document"] == DELTA
    assert meta["delta_sha256"] == hashlib.sha256(DELTA.read_bytes()).hexdigest()


def test_the_policy_table_enforces_the_six_operations_with_their_roles():
    from turab.auth.contract import build_policy_table

    table = build_policy_table()
    assert all(table.get(op) is not None for op in SIX), "the six are not in the contract"
    writers, readers = ["ADMIN", "OPERATOR"], ["ADMIN", "OPERATOR", "REVIEWER"]
    assert {op: sorted(r.value for r in table.get(op).roles) for op in SIX} == {
        PROPOSE: writers, LIST: writers, DECIDE: writers,
        NARRATIVE: readers, PROPERTY_FLAGS: readers, REQUEST_FLAGS: readers}
    assert {op for op in SIX if table.get(op).requires_idempotency} == {PROPOSE, DECIDE}


def test_the_two_commands_are_separation_sensitive_and_the_reads_are_not():
    from turab.auth.roles import SEPARATION_SENSITIVE_OPERATIONS

    assert SEPARATION_SENSITIVE_OPERATIONS & set(SIX) == {PROPOSE, DECIDE}


def test_the_four_codes_have_their_statuses():
    from turab.api.problems import _CATALOGUE, ProblemCode

    expected = {"AI_ASSISTANCE_DISABLED": 503, "OBSERVATION_HAS_NO_TEXT": 409,
                "AI_PROPOSAL_DECIDED": 409, "AI_PROPOSAL_AMBIGUOUS": 409}
    assert {c.value: _CATALOGUE[c][0] for c in ProblemCode if c.value in expected} == expected


# ======================================================================================
# Authorization (Delta §1)
# ======================================================================================

@pytest.mark.parametrize("operation", SIX)
def test_without_a_token_it_is_401(client, operation):
    assert _problem(_call(client, operation, _unknown(), None)) == (401, "UNAUTHENTICATED")


@pytest.mark.parametrize("operation, account", [
    *((op, "ACC_AMINA") for op in SIX), *((op, "ACC_REVIEWER") for op in (PROPOSE, LIST, DECIDE))])
def test_a_role_outside_the_contract_is_refused_before_any_object_is_read(
        client, engine, ids, sink, operation, account):
    """An unknown object gives the same answer, and no object denial."""
    key = str(uuid.uuid4())
    before = _state(engine)
    assert _problem(_call(client, operation, _unknown(), getattr(ids, account), key)) == (
        403, "ROLE_NOT_PERMITTED")
    assert _state(engine) == before and _key_free(engine, key)
    assert [(r.reason_code, r.resource_id) for r in _events(sink, operation, "DENIED")] == [
        ("ROLE_NOT_PERMITTED", None)]


@pytest.mark.parametrize("operation, account", [
    *((op, a) for op in (PROPOSE, LIST, DECIDE) for a in ("ACC_OPERATOR", "ACC_ADMIN")),
    *((op, a) for op in (NARRATIVE, PROPERTY_FLAGS, REQUEST_FLAGS)
      for a in ("ACC_OPERATOR", "ACC_ADMIN", "ACC_REVIEWER"))])
def test_each_role_of_the_contract_is_answered(client, ids, make_world, operation, account):
    world = make_world()
    answer = _call(client, operation, world, getattr(ids, account))
    assert answer.status_code == (201 if operation in (PROPOSE, DECIDE) else 200), answer.text


@pytest.mark.parametrize("operation", [PROPOSE, DECIDE])
def test_an_account_holding_both_roles_is_refused_on_a_command(client, engine, make_world,
                                                                operation):
    """INV-2, over HTTP: the way to a claim is no easier than `postClaims`."""
    world = make_world()
    both = _one(engine, "INSERT INTO turab.user_accounts (status) VALUES ('ACTIVATED') "
                        "RETURNING account_id")
    _exec(engine, "INSERT INTO turab.user_account_roles (account_id, role) "
                  "VALUES (:a, 'OPERATOR'), (:a, 'REVIEWER')", a=both)
    try:
        before = _state(engine)
        assert _problem(_call(client, operation, world, both)) == (
            403, "ROLE_CONFIGURATION_ANOMALY")
        assert _state(engine) == before
        assert _call(client, LIST, world, both).status_code == 200
    finally:  # other tests assert that the data holds no anomaly
        _exec(engine, "DELETE FROM turab.user_accounts WHERE account_id = :a", a=both)


@pytest.mark.parametrize("operation", SIX)
def test_an_id_that_names_nothing_is_403_recorded_and_writes_nothing(client, engine, ids, sink,
                                                                      operation):
    key, unknown = str(uuid.uuid4()), _unknown()
    before = _state(engine)
    response = _call(client, operation, unknown, ids.ACC_OPERATOR, key)
    kind, detail = OBJECT[operation]
    assert _problem(response) == (403, "OBJECT_NOT_AUTHORIZED")
    assert response.json()["detail"] == detail
    assert _state(engine) == before and _key_free(engine, key)
    [denied] = _events(sink, operation, "DENIED")
    assert (denied.reason_code, denied.resource_kind) == ("OBJECT_NOT_AUTHORIZED", kind)
    assert denied.resource_id in unknown.values()
    assert not _events(sink, operation, "READ")


def test_a_property_that_names_nothing_is_403_recorded(client, engine, ids, sink):
    key, prop, observation = str(uuid.uuid4()), uuid.uuid4(), _observation(engine)
    before = _state(engine)
    response = _call(client, PROPOSE, {"observation": observation, "property": prop},
                     ids.ACC_OPERATOR, key)
    assert _problem(response) == (403, "OBJECT_NOT_AUTHORIZED")
    assert response.json()["detail"] == "not an available property"
    [denied] = _events(sink, PROPOSE, "DENIED")
    assert (denied.resource_kind, denied.resource_id) == ("PROPERTY", prop)
    assert _state(engine) == before and _key_free(engine, key)


@pytest.mark.parametrize("operation, check", [
    (PROPOSE, "authorize_observation_exists"), (PROPOSE, "authorize_property_exists"),
    (DECIDE, "authorize_proposal_exists")])
def test_a_row_gone_after_the_check_is_answered_as_the_check_answers(
        client, engine, ids, monkeypatch, operation, check):
    """No application path deletes one; a deletion by hand is still not a 404."""
    from turab.auth.policy import ALLOW
    from turab.services.command import CommandService

    assert hasattr(CommandService, check), f"{check} does not exist"
    monkeypatch.setattr(CommandService, check, lambda self, *_: ALLOW)
    target = {**_unknown(), "property": _flat(engine), "observation": _observation(engine)}
    if check == "authorize_observation_exists":
        target["observation"] = uuid.uuid4()
    elif check == "authorize_property_exists":
        target["property"] = uuid.uuid4()
    response = _call(client, operation, target, ids.ACC_OPERATOR)
    kinds = {"authorize_observation_exists": "observation", "authorize_property_exists":
             "property", "authorize_proposal_exists": "proposal"}
    assert _problem(response) == (403, "OBJECT_NOT_AUTHORIZED")
    assert response.json()["detail"] == f"not an available {kinds[check]}"


# ======================================================================================
# The switch (Delta §1.3; spec §26 (H))
# ======================================================================================

@pytest.mark.parametrize("value", [None, "", "ON", "On", " on", "on ", "true", "1", "off"])
def test_only_the_exact_word_on_switches_on(client, engine, ids, monkeypatch, value):
    if value is None:
        monkeypatch.delenv(VARIABLE)
    else:
        monkeypatch.setenv(VARIABLE, value)
    assert _problem(_call(client, PROPERTY_FLAGS, {"property": _flat(engine)},
                          ids.ACC_OPERATOR)) == (503, "AI_ASSISTANCE_DISABLED")


@pytest.mark.parametrize("operation", GENERATING)
def test_off_the_four_that_generate_answer_503_and_write_nothing(
        client, engine, ids, sink, make_world, monkeypatch, operation):
    world = make_world()
    monkeypatch.delenv(VARIABLE)
    sink.clear()
    key, before = str(uuid.uuid4()), _state(engine)
    for target in (world, _unknown()):  # before the object: nothing is told of an id
        assert _problem(_call(client, operation, target, ids.ACC_OPERATOR, key)) == (
            503, "AI_ASSISTANCE_DISABLED")
    assert _state(engine) == before
    assert not _events(sink, operation, "READ", "DENIED")
    monkeypatch.setenv(VARIABLE, "on")  # and the key is still free
    assert _call(client, operation, world, ids.ACC_OPERATOR, key).status_code in (200, 201)


@pytest.mark.parametrize("operation", GENERATING)
def test_off_the_role_is_still_checked_first(client, ids, monkeypatch, operation):
    monkeypatch.delenv(VARIABLE)
    assert _problem(_call(client, operation, _unknown(), ids.ACC_AMINA)) == (
        403, "ROLE_NOT_PERMITTED")


def test_off_a_person_still_reads_and_decides(client, engine, ids, monkeypatch):
    made, found = _propose(client, engine, ids)
    monkeypatch.delenv(VARIABLE)
    assert len(_ok(_call(client, LIST, made, ids.ACC_OPERATOR))["proposals"]) == len(found)
    made["proposal"] = found["ROOMS"]["proposal_id"]
    assert _ok(_call(client, DECIDE, made, ids.ACC_OPERATOR, body={"decision": "APPROVED"}),
               201)["claim_id"]


def test_the_core_answers_alike_with_the_assistance_off(client, engine, ids, monkeypatch):
    """§26 (H): observation, claim, resolution, matching, review, opportunity,
    identity generation. Their statuses on and off are the same successes."""
    def core():
        req, prop = _request(engine, ids), _property(engine)
        _offer(engine, ids, prop)
        op, rev = ids.ACC_OPERATOR, ids.ACC_REVIEWER
        subject = {"type": "PROPERTY", "id": str(prop)}
        def post(path, body, who):
            return client.post(path, json=body, headers=_headers(who))

        run = _run(client, ids, req, [prop])
        return [r.status_code for r in (
            post("/observations", {"kind": "TEXT", "raw_text": "نص"}, op),
            post("/claims", {"subject": subject, "attribute_code": "DOCUMENT_TYPE",
                             "claimed_value": "LAND_BOOK",
                             "asserted_by_party_id": str(ids.BRAHIM)}, op),
            post("/resolutions", {"subject": subject, "attribute_code": "DOCUMENT_TYPE",
                                  "resolved_value": "LAND_BOOK"}, op),
            run,
            post(f"/matches/{run.json()['matches'][0]['match_id']}/review",
                 {"decision": "APPROVED"}, rev),
            post("/identity/candidates/generate", {"property_id": str(prop)}, op))]

    on = core()
    monkeypatch.delenv(VARIABLE)
    assert core() == on == [201, 201, 201, 201, 200, 201]


# ======================================================================================
# Proposing (Delta §2)
# ======================================================================================

def test_propose_answers_every_proposal_in_the_addendums_shape(client, engine, ids):
    made, found = _propose(client, engine, ids)
    answer = _ok(_call(client, PROPOSE, made, ids.ACC_OPERATOR), 201)
    _fits(answer, _schemas()["AiProposals"])
    stored = _all(engine, "SELECT proposal_id::text AS id FROM turab.ai_proposals "
                          "WHERE observation_id = :o", o=made["observation"])
    assert {p["proposal_id"] for p in answer["proposals"]} == {r["id"] for r in stored}
    assert found["PRICE"]["value"] == {"amount_dzd": 12_000_000}
    assert (found["ROOMS"]["kind"], found["ROOMS"]["value"]) == ("ATTRIBUTE", 4)
    assert all(p["decision"] is None and p["parser_version"] == "extract-0.2.0"
               and p["provider"] == "turab-rules" for p in answer["proposals"])


def test_propose_answers_no_word_of_the_text(client, engine, ids):
    """§1.5: `matched_text` is the list's alone. Nor does the idempotency
    record, which keeps the answer, hold a word of it."""
    key = str(uuid.uuid4())
    made = {"observation": _observation(engine), "property": _flat(engine)}
    answer = _call(client, PROPOSE, made, ids.ACC_OPERATOR, key)
    _ok(answer, 201)
    kept = _one(engine, "SELECT to_jsonb(r)::text FROM turab.idempotency_records r "
                        "WHERE idempotency_key = :k", k=key)
    words = [w for w in re.findall(r"[^\W\d_]{3,}", AD)]
    assert words and not [w for w in words if w in json.dumps(answer.json(), ensure_ascii=False)
                          or w in kept]


def test_propose_changes_no_other_table_but_the_key(client, engine, ids):
    made = {"observation": _observation(engine), "property": _flat(engine)}
    before = _state(engine)
    _ok(_call(client, PROPOSE, made, ids.ACC_OPERATOR), 201)
    assert _changed(before, _state(engine)) == {"ai_proposals", "audit_log",
                                                "idempotency_records"}


def test_propose_again_writes_no_second_row_and_a_key_replays(client, engine, ids):
    made = {"observation": _observation(engine), "property": _flat(engine)}
    key = str(uuid.uuid4())
    first = _ok(_call(client, PROPOSE, made, ids.ACC_OPERATOR, key), 201)
    before = _state(engine)
    assert _ok(_call(client, PROPOSE, made, ids.ACC_OPERATOR, key), 201) == first
    assert _state(engine) == before
    assert _ok(_call(client, PROPOSE, made, ids.ACC_OPERATOR), 201) == first
    other = {**made, "property": _flat(engine)}
    assert _problem(_call(client, PROPOSE, other, ids.ACC_OPERATOR, key)) == (
        409, "IDEMPOTENCY_KEY_CONFLICT")


def test_a_command_without_a_key_is_400(client, ids, make_world):
    world = make_world()
    bearer = {"Authorization": f"Bearer {ids.ACC_OPERATOR}"}
    for path, body in ((f"/observations/{world['observation']}/ai-proposals",
                        {"property_id": str(world["property"])}),
                       (f"/ai-proposals/{world['proposal']}/decision", {"decision": "APPROVED"})):
        assert _problem(client.post(path, json=body, headers=bearer)) == (
            400, "IDEMPOTENCY_KEY_REQUIRED")


@pytest.mark.parametrize("words", [None, "  \n "])
def test_propose_without_text_is_409(client, engine, ids, words):
    made = {"observation": _observation(engine, words), "property": _flat(engine)}
    key = str(uuid.uuid4())
    assert _problem(_call(client, PROPOSE, made, ids.ACC_OPERATOR, key)) == (
        409, "OBSERVATION_HAS_NO_TEXT")
    assert _key_free(engine, key)


def test_propose_over_20000_characters_is_422(client, engine, ids):
    made = {"observation": _observation(engine, "ا" * 20_001), "property": _flat(engine)}
    assert _problem(_call(client, PROPOSE, made, ids.ACC_OPERATOR)) == (422, "VALIDATION_FAILED")


def test_an_alias_is_409_on_both_commands(client, engine, ids):
    made, found = _propose(client, engine, ids)
    _make_alias(engine, ids, made["property"], _flat(engine))
    assert _problem(_call(client, PROPOSE, made, ids.ACC_OPERATOR)) == (
        409, "IDENTITY_ALIAS_NOT_CANONICAL")
    made["proposal"] = found["ROOMS"]["proposal_id"]
    assert _problem(_call(client, DECIDE, made, ids.ACC_OPERATOR, body={"decision": "APPROVED"})
                    ) == (409, "IDENTITY_ALIAS_NOT_CANONICAL")


@pytest.mark.parametrize("body", [{}, {"property_id": None}, {"property_id": "x"}, [],
                                  {"property_id": str(uuid.uuid4()), "level": "DOCUMENT_SEEN"}])
def test_a_propose_body_out_of_shape_is_422(client, ids, make_world, body):
    world = make_world()
    assert _call(client, PROPOSE, world, ids.ACC_OPERATOR, body=body).status_code == 422


# ======================================================================================
# The list (Delta §3)
# ======================================================================================

def test_the_list_adds_the_words_and_the_comparison(client, engine, ids, sink):
    made, _ = _propose(client, engine, ids)
    _exec(engine, "UPDATE turab.properties SET built_area_m2 = 1 WHERE property_id = :p",
          p=made["property"])
    before = _state(engine)
    body = _ok(_call(client, LIST, made, ids.ACC_OPERATOR))
    _fits(body, _schemas()["AiProposalList"])
    rows = {p["attribute_code"] or p["kind"]: p for p in body["proposals"]}
    assert all(p["matched_text"] and p["matched_text"] in AD for p in body["proposals"])
    assert rows["ROOMS"]["comparison"] == "NO_CURRENT_VALUE"
    assert rows["PRICE"]["comparison"] is None
    assert "DIFFERENT" in {p["comparison"] for p in body["proposals"]}
    assert _state(engine) == before
    [read] = _events(sink, LIST, "READ")
    assert (read.resource_kind, read.resource_id) == ("OBSERVATION", made["observation"])
    assert not read.extra or not any(w in str(read.extra) for w in AD.split())


def test_the_list_of_an_observation_never_read_is_empty(client, engine, ids):
    assert _ok(_call(client, LIST, {"observation": _observation(engine)}, ids.ACC_OPERATOR)
               )["proposals"] == []


def test_the_list_shows_the_decision(client, engine, ids):
    made, found = _propose(client, engine, ids)
    made["proposal"] = found["PRICE"]["proposal_id"]
    _ok(_call(client, DECIDE, made, ids.ACC_OPERATOR, body={
        "decision": "CORRECTED", "corrected_value": {"amount_dzd": 29_000_000},
        "reason_code": "AI_VALUE_WRONG"}), 201)
    body = _ok(_call(client, LIST, made, ids.ACC_OPERATOR))
    _fits(body, _schemas()["AiProposalList"])
    [price] = [p for p in body["proposals"] if p["kind"] == "PRICE"]
    assert {k: v for k, v in price["decision"].items() if k != "decided_at"} == {
        "decision": "CORRECTED", "corrected_value": {"amount_dzd": 29_000_000},
        "reason_code": "AI_VALUE_WRONG", "claim_id": None}


# ======================================================================================
# Deciding (Delta §4)
# ======================================================================================

def test_an_approved_attribute_becomes_one_declared_claim(client, engine, ids):
    made, found = _propose(client, engine, ids)
    made["proposal"] = found["ROOMS"]["proposal_id"]
    before = _state(engine)
    body = _ok(_call(client, DECIDE, made, ids.ACC_OPERATOR, body={"decision": "APPROVED"}), 201)
    _fits(body, _schemas()["AiProposalDecided"])
    assert (body["proposal_id"], body["decision"]) == (made["proposal"], "APPROVED")
    [claim] = _all(engine, """SELECT claim_id::text AS id, claimed_value, extracted_by,
                                     effective_verification_level::text AS level,
                                     recorded_by_account_id
                                FROM turab.claims WHERE property_id = :p""", p=made["property"])
    assert claim == {"id": body["claim_id"], "claimed_value": 4, "level": "DECLARED",
                     "extracted_by": "turab-rules/deterministic-extractor",
                     "recorded_by_account_id": ids.ACC_OPERATOR}
    assert _changed(before, _state(engine)) == {"claims", "ai_proposal_decisions", "audit_log",
                                                "idempotency_records"}


def test_a_decision_replays_with_its_key_and_is_final_without(client, engine, ids, make_world):
    world = make_world()
    key = str(uuid.uuid4())
    first = _ok(_call(client, DECIDE, world, ids.ACC_OPERATOR, key), 201)
    before = _state(engine)
    assert _ok(_call(client, DECIDE, world, ids.ACC_OPERATOR, key), 201) == first
    assert _problem(_call(client, DECIDE, world, ids.ACC_OPERATOR)) == (409, "AI_PROPOSAL_DECIDED")
    assert _state(engine) == before


def test_an_ambiguous_proposal_is_not_approved(client, engine, ids):
    made, found = _propose(client, engine, ids, "شقة للبيع السعر 3 مليار")
    assert found["PRICE"]["value"] is None and len(found["PRICE"]["candidates"]) == 2
    made["proposal"] = found["PRICE"]["proposal_id"]
    assert _problem(_call(client, DECIDE, made, ids.ACC_OPERATOR, body={"decision": "APPROVED"})
                    ) == (409, "AI_PROPOSAL_AMBIGUOUS")


GOOD = {"decision": "CORRECTED", "corrected_value": {"amount_dzd": 1},
        "reason_code": "AI_VALUE_WRONG"}


@pytest.mark.parametrize("change", [
    {"decision": None}, {"decision": "MERGE"}, {"level": "DOCUMENT_SEEN"},
    {"reason_code": "OTHER"}, {"reason_code": None}, {"reason_code": ...},
    {"corrected_value": ...}, {"corrected_value": None}, {"corrected_value": 5},
    {"corrected_value": {"amount_dzd": "1"}}, {"corrected_value": {"amount_dzd": True}},
    {"decision": "APPROVED"}, {"decision": "REJECTED"},
    {"decision": "APPROVED", "corrected_value": None, "reason_code": ...},
    {"decision": "APPROVED", "corrected_value": ...},
    {"decision": "REJECTED", "corrected_value": None},
    {"decision": "REJECTED", "corrected_value": ..., "reason_code": ...}], ids=str)
def test_a_decision_out_of_shape_is_422_and_writes_nothing(client, engine, ids, make_world,
                                                           change):
    world = make_world()
    body = {k: v for k, v in {**GOOD, **change}.items() if v is not ...}
    key, before = str(uuid.uuid4()), _state(engine)
    assert _call(client, DECIDE, world, ids.ACC_OPERATOR, key, body).status_code == 422
    assert _state(engine) == before and _key_free(engine, key)


def test_the_decision_body_is_judged_as_the_addendum_judges_it(client, ids):
    """Every combination, on a proposal that does not exist: 422 where the
    schema refuses, and the object check (403) where it accepts."""
    schema = copy.deepcopy(_schemas()["AiProposalDecisionInput"])
    schema["properties"]["corrected_value"] = {"not": {"const": None}}  # `not: {type: 'null'}`
    wrong = []
    for decision in ("APPROVED", "CORRECTED", "REJECTED", "MERGE", ...):
        for value in (..., None, 3, {"amount_dzd": 5}):
            for reason in (..., "AI_VALUE_WRONG", "AI_NOT_IN_SOURCE", "AI_AMBIGUOUS_SOURCE",
                           "AI_OTHER_PROPERTY", "OTHER"):
                body = {k: v for k, v in (("decision", decision), ("corrected_value", value),
                                          ("reason_code", reason)) if v is not ...}
                got = _call(client, DECIDE, _unknown(), ids.ACC_OPERATOR, body=body).status_code
                if got != (403 if _holds(schema, body, {}) else 422):
                    wrong.append((body, got))
    assert not wrong, wrong[:5]


@pytest.mark.parametrize("number", ["1e400", "NaN", "Infinity", "-Infinity"])
def test_a_number_json_does_not_have_is_422(client, ids, number):
    """Refused with the body, before the object is looked at: the proposal does
    not exist, and a body that JSON can carry is answered 403."""
    def answer(value):
        return client.post(
            f"/ai-proposals/{uuid.uuid4()}/decision",
            headers={**_headers(ids.ACC_OPERATOR), "Content-Type": "application/json"},
            content='{"decision":"CORRECTED","corrected_value":{"amount_dzd":[%s]},'
                    '"reason_code":"AI_VALUE_WRONG"}' % value).status_code
    assert (answer("1"), answer(number)) == (403, 422)


def test_the_routes_write_their_checks_in_the_deltas_order():
    import ast

    path = ROOT / "src" / "turab" / "api" / "routes" / "ai_assistance.py"
    assert path.exists(), "the route module does not exist"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    order = {n.name: [c.func.attr if isinstance(c.func, ast.Attribute) else c.func.id
                      for c in sorted((c for c in ast.walk(n) if isinstance(c, ast.Call)),
                                      key=lambda c: (c.lineno, c.col_offset))
                      if (getattr(c.func, "attr", "") + getattr(c.func, "id", "")).startswith(
                          ("authorize", "_switched_off", "read_"))]
             for n in tree.body if isinstance(n, ast.FunctionDef) and n.decorator_list}
    assert order == {
        "propose": ["authorize", "authorize_staff_only", "_switched_off",
                    "authorize_observation_exists", "authorize_property_exists"],
        "list_proposals": ["authorize_operation", "read_ai_proposals"],
        "decide": ["authorize", "authorize_staff_only", "authorize_proposal_exists"],
        "narrative": ["authorize_operation", "_switched_off", "read_match_narrative"],
        "property_flags": ["authorize_operation", "_switched_off", "read_property_flags"],
        "request_flags": ["authorize_operation", "_switched_off", "read_request_flags"],
        "discovery": ["authorize_operation", "_switched_off", "read_discovery"],
        "thread_summary": ["authorize_operation", "_switched_off", "read_thread_summary"]}


# ======================================================================================
# The narrative (Delta §5; spec §16)
# ======================================================================================

CRITERIA = {"DOCUMENT_TYPE": "نوع الوثيقة", "BUDGET_MAX": "الحد الأقصى للميزانية",
            "BUDGET_TARGET": "الميزانية المستهدفة"}
REASONS = {"DOCUMENT_NOT_KNOWN": "نوع الوثيقة غير معلوم",
           "REQUEST_STALE": "الطلب يحتاج إعادة تأكيد",
           "PERMISSION_MISSING": "نطاق الإذن لا يسمح بالمشاركة المطلوبة"}


def _criterion_entry(importance="REQUIRED", compatibility="PASS", reason=None):
    return {"importance": importance, "compatibility": compatibility, "reason_code": reason,
            "rule_explanation": {"basis": "X", "price": 123456}}


def _lines(eligibility="ELIGIBLE", **explanation):
    return N.lines(eligibility, explanation, CRITERIA, REASONS)


def test_the_narrative_has_one_line_for_the_verdict_and_each_criterion_and_reason():
    lines = _lines(
        "NEED_MORE_INFORMATION",
        criteria={"BUDGET_MAX#1": _criterion_entry(),
                  "DOCUMENT_TYPE#1": _criterion_entry(compatibility="UNKNOWN",
                                                      reason="DOCUMENT_NOT_KNOWN"),
                  "DOCUMENT_TYPE#2": _criterion_entry("PREFERRED", "FAIL")},
        deferred=[{"criterion": "BUDGET_TARGET", "deferred_to": "step 6 (G4-12)"}],
        soft_score={"basis": "X", "terms": [{"score": 0.87}]},
        reasons=[{"gate": "INFORMATION", "criterion": "DOCUMENT_TYPE", "ordinal": 1,
                  "reason_code": "DOCUMENT_NOT_KNOWN", "basis": "BLOCKING_UNKNOWN"},
                 {"gate": "FRESHNESS", "subject": "REQUEST", "reason_code": "REQUEST_STALE",
                  "basis": "STALE"},
                 {"gate": "FRESHNESS", "subject": "PROPERTY", "reason_code": None,
                  "basis": "NEVER_CONFIRMED"},
                 {"gate": "PERMISSION", "subject": "OFFER", "reason_code": "PERMISSION_MISSING",
                  "basis": "NOT_STARTED"}])
    assert lines == [
        "النتيجة: تلزم معلومة ناقصة قبل الحكم على المطابقة.",
        "الحد الأقصى للميزانية (إلزامي): متحقق.",
        "نوع الوثيقة (إلزامي): غير معلوم — نوع الوثيقة غير معلوم.",
        "نوع الوثيقة (مفضل): غير متحقق.",
        "الميزانية المستهدفة: لا يدخل في الحكم على الأهلية.",
        "الطلب يحتاج إعادة تأكيد.",
        "العقار: لم يؤكد من قبل.",
        "موافقة صاحب العرض على المطابقة لم يبدأ سريانها بعد."]


def test_the_criteria_are_said_by_code_then_ordinal_whatever_the_stored_order():
    """`jsonb` keeps no order of its own: it returns shorter keys first."""
    held = {key: _criterion_entry(importance, "PASS") for key, importance in (
        ("DOCUMENT_TYPE#10", "FLEXIBLE"), ("DOCUMENT_TYPE#2", "PREFERRED"),
        ("BUDGET_MAX#1", "REQUIRED"))}
    assert _lines(criteria=held)[1:] == [
        "الحد الأقصى للميزانية (إلزامي): متحقق.", "نوع الوثيقة (مفضل): متحقق.",
        "نوع الوثيقة (مرن): متحقق."]


@pytest.mark.parametrize("eligibility", ["ELIGIBLE", "REJECTED", "NEED_MORE_INFORMATION",
                                         "NEEDS_CONFIRMATION"])
def test_each_verdict_of_the_schema_has_its_line(session, eligibility):
    [line] = _lines(eligibility)
    assert line.startswith("النتيجة: ")
    others = {_lines(e)[0] for e in session.execute(text(
        "SELECT unnest(enum_range(NULL::turab.match_eligibility))::text")).scalars()}
    assert line in others and len(others) == 4


def test_an_eligible_match_is_said_to_need_a_person():
    """`human_review_required_for_opportunity`: eligible is not an opportunity."""
    assert "مراجعة بشرية" in _lines("ELIGIBLE")[0]


@pytest.mark.parametrize("importance, word", [("REQUIRED", "إلزامي"), ("PREFERRED", "مفضل"),
                                              ("FLEXIBLE", "مرن")])
@pytest.mark.parametrize("compatibility, outcome", [("PASS", "متحقق"), ("FAIL", "غير متحقق"),
                                                    ("UNKNOWN", "غير معلوم")])
def test_each_importance_and_outcome_has_its_word(importance, word, compatibility, outcome):
    [_, line] = _lines(criteria={"DOCUMENT_TYPE#1": _criterion_entry(importance, compatibility)})
    assert line == f"نوع الوثيقة ({word}): {outcome}."


def test_every_permission_basis_of_the_gate_is_worded_and_never_by_its_label():
    from turab.matching.explain import PERMISSION_WORDING

    said = {b: _lines(reasons=[{"gate": "PERMISSION", "subject": "OFFER", "basis": b,
                                "reason_code": "PERMISSION_MISSING"}])[1]
            for b in PERMISSION_WORDING}
    assert len(set(said.values())) == 3
    assert not any(REASONS["PERMISSION_MISSING"] in line for line in said.values())


@pytest.mark.parametrize("subject, word", [("REQUEST", "الطلب"), ("PROPERTY", "العقار"),
                                           ("OFFER", "العرض")])
def test_a_subject_never_confirmed_is_named(subject, word):
    [_, line] = _lines(reasons=[{"gate": "FRESHNESS", "subject": subject, "reason_code": None,
                                 "basis": "NEVER_CONFIRMED"}])
    assert line == f"{word}: لم يؤكد من قبل."


def _match(client, engine, ids, *, expectation=None, price=20_000_000, document="LAND_BOOK",
           consent=True, target=None, confirmed=True):
    req = _request(engine, ids, confirmed=confirmed)
    _criterion(engine, req, "DOCUMENT_TYPE", "EQ", "LAND_BOOK", "REQUIRED")
    if target is not None:
        _exec(engine, "UPDATE turab.requests SET budget_target_dzd = :t WHERE request_id = :r",
              t=target, r=req)
    prop = _property(engine, document=document)
    _offer(engine, ids, prop, price=price, expectation=expectation, consent=consent,
           negotiable="YES" if expectation else "NO")
    run = _run(client, ids, req, [prop])
    assert run.status_code == 201, run.text
    return run.json()["matches"][0]


@pytest.mark.parametrize("over, verdict", [
    ({}, "ELIGIBLE"), ({"price": 40_000_000}, "REJECTED"),
    ({"document": None}, "NEED_MORE_INFORMATION"), ({"consent": False}, "NEEDS_CONFIRMATION"),
    ({"target": 25_000_000}, "ELIGIBLE"), ({"confirmed": False}, "NEEDS_CONFIRMATION"),
    ({"price": 40_000_000, "expectation": 28_765_432}, "ELIGIBLE")], ids=str)
def test_a_real_match_is_narrated_without_a_number(client, engine, ids, sink, over, verdict):
    match = _match(client, engine, ids, **over)
    assert match["eligibility"] == verdict
    sink.clear()
    before = _state(engine)
    body = _ok(_call(client, NARRATIVE, {"match": match["match_id"]}, ids.ACC_REVIEWER))
    _fits(body, _schemas()["MatchNarrative"])
    assert (body["match_id"], body["eligibility"], body["language"]) == (
        match["match_id"], verdict, "ar")
    said = "\n".join(body["lines"])
    assert not re.search(r"[0-9٠-٩%٪]", said), said
    assert not re.search(r"[A-Za-z_]", said), "a code or a word that is not Arabic"
    explanation = match["explanation"]
    beside = [r for r in explanation["reasons"] if r["gate"] in ("FRESHNESS", "PERMISSION")]
    assert len(body["lines"]) == 1 + len(explanation["criteria"]) + len(
        explanation["deferred"]) + len(beside)
    assert _state(engine) == before, "stored nowhere"
    [read] = _events(sink, NARRATIVE, "READ")
    assert (read.resource_kind, str(read.resource_id)) == ("MATCH_CANDIDATE", match["match_id"])


def test_the_narrative_does_not_tell_a_private_expectation_from_a_public_price(client, engine,
                                                                               ids):
    """The seller's expectation decided the first, the asking price the second."""
    private = _match(client, engine, ids, price=40_000_000, expectation=28_765_432)
    public = _match(client, engine, ids, price=20_000_000)
    said = [_ok(_call(client, NARRATIVE, {"match": m["match_id"]}, ids.ACC_REVIEWER))["lines"]
            for m in (private, public)]
    assert said[0] == said[1]


def test_the_words_come_from_the_registry(client, engine, ids):
    match = _match(client, engine, ids, document=None)
    label = _one(engine, "SELECT label_ar FROM turab.reason_codes "
                         "WHERE code = 'DOCUMENT_NOT_KNOWN'")
    lines = _ok(_call(client, NARRATIVE, {"match": match["match_id"]}, ids.ACC_REVIEWER))["lines"]
    assert any(line.startswith("نوع الوثيقة (إلزامي)") and line.endswith(f"{label}.")
               for line in lines)


# ======================================================================================
# The flags on a property (Delta §6)
# ======================================================================================

def _resolve(client, ids, prop, code, value):
    r = client.post("/resolutions", headers=_headers(ids.ACC_OPERATOR), json={
        "subject": {"type": "PROPERTY", "id": str(prop)}, "attribute_code": code,
        "resolved_value": value})
    assert r.status_code == 201, r.text


def _claim(client, ids, prop, code, value, **over):
    r = client.post("/claims", headers=_headers(ids.ACC_OPERATOR), json={
        "subject": {"type": "PROPERTY", "id": str(prop)}, "attribute_code": code,
        "claimed_value": value, "asserted_by_party_id": str(ids.BRAHIM), **over})
    assert r.status_code == 201, r.text
    return r.json()["claim_id"]


def _flags(client, ids, prop):
    body = _ok(_call(client, PROPERTY_FLAGS, {"property": prop}, ids.ACC_REVIEWER))
    _fits(body, _schemas()["PropertyAssistanceFlags"])
    return {(f["code"], f["attribute_code"]) for f in body["flags"]}


BARE = {("MISSING_LOCATION", None), ("MISSING_AREA", None),
        ("MISSING_ATTRIBUTE", "DOCUMENT_TYPE"), ("MISSING_ATTRIBUTE", "RIGHT_TYPE")}


def test_a_bare_property_misses_the_four(client, engine, ids, sink):
    prop = _flat(engine)
    before = _state(engine)
    assert _flags(client, ids, prop) == BARE
    assert _state(engine) == before
    [read] = _events(sink, PROPERTY_FLAGS, "READ")
    assert (read.resource_kind, read.resource_id) == ("PROPERTY", prop)


def test_a_filled_property_has_no_flag(client, engine, ids):
    prop = _flat(engine, location=_place(engine), built=90)
    _resolve(client, ids, prop, "DOCUMENT_TYPE", "LAND_BOOK")
    _resolve(client, ids, prop, "RIGHT_TYPE", "PRIVATE_OWNERSHIP")
    assert _flags(client, ids, prop) == set()


@pytest.mark.parametrize("over, gone", [({"land": 300}, "MISSING_AREA"),
                                        ({"built": 90}, "MISSING_AREA")])
def test_either_area_is_enough(client, engine, ids, over, gone):
    assert _flags(client, ids, _flat(engine, **over)) == BARE - {(gone, None)}


@pytest.mark.parametrize("code, value", [
    ("DOCUMENT_TYPE", "UNKNOWN"), ("DOCUMENT_TYPE", "UNSPECIFIED_DOCUMENT"),
    ("RIGHT_TYPE", "UNKNOWN")])
def test_a_value_that_says_not_known_is_missing(client, engine, ids, code, value):
    prop = _flat(engine)
    _resolve(client, ids, prop, code, value)
    assert _flags(client, ids, prop) == BARE


def test_the_values_read_as_not_known_are_those_of_matching():
    """Delta §6: "the two values the matching rules read as not known"."""
    from turab.matching.criteria import NOT_KNOWN_OPTIONS
    assert set(NOT_KNOWN_OPTIONS) == {"UNKNOWN", "UNSPECIFIED_DOCUMENT"}


def test_two_claims_that_differ_are_flagged_once_for_their_attribute(client, engine, ids):
    prop = _flat(engine)
    for value in (3, 4, 4, 5):
        _claim(client, ids, prop, "ROOMS", value)
    body = _ok(_call(client, PROPERTY_FLAGS, {"property": prop}, ids.ACC_REVIEWER))
    assert [f for f in body["flags"] if f["code"] == "CONTRADICTORY_CLAIMS"] == [
        {"code": "CONTRADICTORY_CLAIMS", "attribute_code": "ROOMS"}]


@pytest.mark.parametrize("case", ["the same value", "another attribute", "another property",
                                  "no longer valid", "not active", "not yet valid",
                                  "says not known", "resolved since",
                                  "agrees with the resolution"])
def test_claims_that_do_not_contradict_now(client, engine, ids, case):
    prop = _flat(engine)
    first = _claim(client, ids, prop, "ROOMS", 3)
    if case == "the same value":
        _claim(client, ids, prop, "ROOMS", 3)
    elif case == "another attribute":
        _claim(client, ids, prop, "BEDROOMS", 2)
    elif case == "another property":
        _claim(client, ids, _flat(engine), "ROOMS", 4)
    elif case == "no longer valid":
        _claim(client, ids, prop, "ROOMS", 4, valid_from="2026-01-01T00:00:00Z",
               valid_to="2026-02-01T00:00:00Z")
    elif case == "not yet valid":
        _claim(client, ids, prop, "ROOMS", 4, valid_from="2099-01-01T00:00:00Z")
    elif case == "says not known":
        for value in ("LAND_BOOK", "UNKNOWN", "UNSPECIFIED_DOCUMENT"):
            _claim(client, ids, prop, "DOCUMENT_TYPE", value)
    elif case == "not active":
        _claim(client, ids, prop, "ROOMS", 4)
        _exec(engine, "UPDATE turab.claims SET status = 'REJECTED' WHERE claim_id = :c", c=first)
    else:
        _claim(client, ids, prop, "ROOMS", 4)
        assert ("CONTRADICTORY_CLAIMS", "ROOMS") in _flags(client, ids, prop)
        _resolve(client, ids, prop, "ROOMS", 4)
        if case == "agrees with the resolution":
            _claim(client, ids, prop, "ROOMS", 4)
    assert _flags(client, ids, prop) == BARE


def test_a_claim_after_the_resolution_opens_the_contradiction_again(client, engine, ids):
    prop = _flat(engine)
    _claim(client, ids, prop, "ROOMS", 3)
    _claim(client, ids, prop, "ROOMS", 4)
    _resolve(client, ids, prop, "ROOMS", 4)
    _claim(client, ids, prop, "ROOMS", 5)
    assert ("CONTRADICTORY_CLAIMS", "ROOMS") in _flags(client, ids, prop)


def test_one_claim_against_the_resolved_value_is_a_contradiction(client, engine, ids):
    prop = _flat(engine)
    _resolve(client, ids, prop, "ROOMS", 4)
    _claim(client, ids, prop, "ROOMS", 5)
    assert ("CONTRADICTORY_CLAIMS", "ROOMS") in _flags(client, ids, prop)


def test_an_alias_answers_as_its_canonical_property(client, engine, ids):
    alias, canonical = _flat(engine), _flat(engine, built=90)
    _make_alias(engine, ids, alias, canonical)
    body = _ok(_call(client, PROPERTY_FLAGS, {"property": alias}, ids.ACC_REVIEWER))
    assert body["property_id"] == str(canonical)
    assert {(f["code"], f["attribute_code"]) for f in body["flags"]} == BARE - {
        ("MISSING_AREA", None)}


# ======================================================================================
# The flag on a request (Delta §7; M-14)
# ======================================================================================

def _area(engine):
    return _one(engine, "INSERT INTO turab.locations (code, canonical_ar, location_type) "
                        "VALUES (:c, 'موقع اختبار', 'AREA') RETURNING location_id",
                c=f"TEST-S9S2-{uuid.uuid4().hex[:16]}")


def _rejected(client, engine, ids, req, place, *, reason="BUYER_REJECTED", prop=None):
    """One opportunity through the real run and review, closed unless `reason`
    is None. Returns its property."""
    if prop is None:
        prop = _property(engine)
        _offer(engine, ids, prop)
        _exec(engine, "UPDATE turab.properties SET canonical_location_id = :l "
                      "WHERE property_id = :p", l=place, p=prop)
    run = _run(client, ids, req, [prop])
    assert run.status_code == 201, run.text
    [match] = run.json()["matches"]
    made = client.post(f"/matches/{match['match_id']}/review", json={"decision": "APPROVED"},
                       headers=_headers(ids.ACC_REVIEWER))
    assert made.status_code == 200, made.text
    if reason is not None:
        opportunity = made.json()["opportunity"]["opportunity_id"]
        closed = client.post(f"/opportunities/{opportunity}/close", json={"reason_code": reason},
                             headers=_headers(ids.ACC_OPERATOR))
        assert closed.status_code == 200, closed.text
    return prop


def _request_flags(client, ids, req):
    body = _ok(_call(client, REQUEST_FLAGS, {"request": req}, ids.ACC_REVIEWER))
    _fits(body, _schemas()["RequestAssistanceFlags"])
    assert body["request_id"] == str(req)
    return body["flags"]


def test_m14_three_rejections_in_one_place_are_flagged_and_the_request_unchanged(
        client, engine, ids, sink):
    req, place = _request(engine, ids), _area(engine)
    for expected in ([], [], [{"code": "POSSIBLE_LOCATION_PREFERENCE_MISMATCH",
                               "location_id": str(place), "count": 3}]):
        _rejected(client, engine, ids, req, place)
        before = _state(engine)
        assert _request_flags(client, ids, req) == expected
        assert _state(engine) == before
    read = _events(sink, REQUEST_FLAGS, "READ")
    assert {(r.resource_kind, r.resource_id) for r in read} == {("REQUEST", req)}
    assert len(read) == 3


@pytest.mark.parametrize("case", ["another reason", "still open", "another place", "no place",
                                  "another request"])
def test_what_is_not_a_third_rejection_in_the_place(client, engine, ids, case):
    req, place = _request(engine, ids), _area(engine)
    for _ in range(2):
        _rejected(client, engine, ids, req, place)
    if case == "another reason":
        _rejected(client, engine, ids, req, place, reason="OWNER_REJECTED")
    elif case == "still open":
        _rejected(client, engine, ids, req, place, reason=None)
    elif case == "another place":
        _rejected(client, engine, ids, req, _area(engine))
    elif case == "no place":
        for _ in range(3):
            _rejected(client, engine, ids, req, None)
    else:
        _rejected(client, engine, ids, _request(engine, ids), place)
    assert _request_flags(client, ids, req) == []


def test_a_property_and_its_alias_count_once(client, engine, ids):
    req, place = _request(engine, ids), _area(engine)
    a, b, _ = [_rejected(client, engine, ids, req, place) for _ in range(3)]
    assert len(_request_flags(client, ids, req)) == 1
    _make_alias(engine, ids, a, b)
    assert _request_flags(client, ids, req) == []


def test_one_property_rejected_three_times_counts_once(client, engine, ids):
    req, place = _request(engine, ids), _area(engine)
    prop = _rejected(client, engine, ids, req, place)
    for day in (2, 3):
        # a new input makes a new match of the same pair
        _exec(engine, "UPDATE turab.property_offers SET asking_price_dzd = asking_price_dzd - :d "
                      "WHERE property_id = :p", d=day, p=prop)
        _rejected(client, engine, ids, req, place, prop=prop)
    assert _one(engine, "SELECT count(*) FROM turab.opportunities WHERE request_id = :r "
                        "AND close_reason_code = 'BUYER_REJECTED'", r=req) == 3
    assert _request_flags(client, ids, req) == []
