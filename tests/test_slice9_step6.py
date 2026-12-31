"""Slice 9 step 6: semantic discovery, a thread's summary, the provider layer.

Ref: `docs/gate/SLICE_9_PLAN.md` §11.4, §11.5; the Contract Delta
`docs/gate/drafts/CONTRACT_DELTA_SLICE9_deferred_rows.md` §2, §3; Developer
Reference Spec v0.1 §12.3, §17, §26 (I). Every text below is synthetic, written
by us, and **no provider is connected**: the ones below are functions written
here, given to the layer by the test.
"""
from __future__ import annotations

import json
import pathlib
import re
import time
import uuid
from decimal import Decimal

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests import test_slice9_step2 as step2
from tests.test_slice4_step7 import (_all, _criterion, _exec, _headers, _offer, _one, _property,
                                     _request)
from tests.test_slice5_step3 import _make_alias
from tests.test_slice7_step2 import _archive_consent, _new_thread, _party, _sale_world
from tests.test_slice9_step1 import _changed, _locations, _Module
from tests.test_slice9_step2 import (_events, _flat, _key_free, _observation, _ok, _problem,
                                     _state)
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADDENDUM = ROOT / "docs" / "contract" / "addenda" / "ADD-SLICE9-B_deferred_rows.yaml"
DISCOVERY = "getRequestsRequestIdDiscovery"
SUMMARY = "getCommunicationThreadsThreadIdSummary"
PROPOSE = "postObservationsObservationIdAiProposals"

X = _Module("turab.assistance.extract")
C = _Module("turab.assistance.concepts")
V = _Module("turab.assistance.provider")


@pytest.fixture(autouse=True)
def switched_on(monkeypatch):
    monkeypatch.setenv("TURAB_AI_ASSISTANCE", "on")
    monkeypatch.delenv("TURAB_AI_PROVIDER", raising=False)


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture(scope="module")
def app(app_engine):
    from turab.app import create_app

    return create_app(engine=app_engine)


@pytest.fixture
def client(app, sink):
    app.state.auditor = AccessAuditor(sink)
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def _schema(name):
    schemas = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["components"]["schemas"]
    assert name in schemas, f"the addendum declares no {name}"
    return schemas[name]


# ======================================================================================
# The vocabulary
# ======================================================================================

@pytest.mark.parametrize("words, codes", [
    ("قريب من المسجد", ["NEAR_MOSQUE"]), ("بجانب المدرسة الابتدائية", ["NEAR_SCHOOL"]),
    ("قرب الثانوية", ["NEAR_SCHOOL"]), ("حدا السوق", ["NEAR_MARKET"]),
    ("مقابل المستشفى", ["NEAR_HOSPITAL"]), ("بالقرب من محطة الحافلات", ["NEAR_TRANSPORT"]),
    ("قريب من المسجد والمدرسة", ["NEAR_MOSQUE", "NEAR_SCHOOL"]),
    ("قريب من كل المرافق", ["NEAR_SERVICES"]), ("قريبة للمسجد", ["NEAR_MOSQUE"]),
    ("près de l'école et du marché", ["NEAR_MARKET", "NEAR_SCHOOL"]),
    ("à côté de la mosquée", ["NEAR_MOSQUE"]), ("proche de toutes commodités", ["NEAR_SERVICES"]),
    ("على الطريق الرئيسي", ["MAIN_ROAD"]), ("sur la route principale", ["MAIN_ROAD"]),
    ("حي هادئ", ["QUIET"]), ("quartier calme", ["QUIET"]),
    ("ذات واجهتين", ["TWO_FACADES"]), ("double façade", ["TWO_FACADES"]),
    ("فيها ڨراج", ["GARAGE"]), ("مع كراج", ["GARAGE"]), ("avec garage", ["GARAGE"]),
    ("بحديقة", ["GARDEN"]), ("avec jardin", ["GARDEN"]),
    ("وسط الدار", ["COURTYARD"]), ("السطح", ["TERRACE"]), ("terrasse", ["TERRACE"]),
    ("فيها مصعد", ["ELEVATOR"]), ("ascenseur", ["ELEVATOR"]),
    ("بئر ماء", ["WELL"]), ("avec puits", ["WELL"]),
    ("ماء وكهرباء وغاز", ["ELECTRICITY", "GAS", "WATER"]),
    ("eau, électricité, gaz", ["ELECTRICITY", "GAS", "WATER"]),
    ("مدخل مستقل", ["SEPARATE_ENTRANCE"]), ("entrée indépendante", ["SEPARATE_ENTRANCE"]),
    ("مكيف", ["AIR_CONDITIONING"]), ("climatisé", ["AIR_CONDITIONING"]),
    ("مفروشة", ["FURNISHED"]), ("meublé", ["FURNISHED"]),
    ("إقامة محروسة", ["GATED"]), ("résidence clôturée", ["GATED"]),
    ("موقف سيارات", ["PARKING"]), ("parking", ["PARKING"]),
    ("غير بعيد عن المسجد", ["NEAR_MOSQUE"]), ("pas loin de l'école", ["NEAR_SCHOOL"]),
    ("قريبة من المدرسة الابتدائية والسوق", ["NEAR_MARKET", "NEAR_SCHOOL"]),
    ("الحي الهادئ", ["QUIET"]),
])
def test_a_concept_is_read_in_arabic_dialect_and_french(words, codes):
    assert C.read(words) == codes


@pytest.mark.parametrize("words", [
    "", "حي المسجد العتيق", "بعيد عن المدرسة", "غير قريب من السوق", "بدون قراج", "sans garage",
    "بدون ماء", "بدون ماء وكهرباء", "بلا ماء وكهرباء وغاز", "sans eau ni gaz",
    "pas de jardin", "بئر خادم", "حي الهادي", "قرب حديقة", "الحديقة العمومية",
    "قرب زاوية كنتة", "في زاوية كنتة", "au cours du mois", "السيد غازي",
    "بعيد عن الطريق الرئيسي", "chauffe-eau", "الكهرباء غير موجودة", "قريب من حي المسجد"])
def test_what_is_denied_or_is_a_name_is_no_concept(words):
    assert C.read(words) == []


def test_a_denial_ends_with_its_own_words():
    assert C.read("بدون وسيط، فيها قراج") == ["GARAGE"]
    assert C.read("بدون وسيط فيها قراج") == ["GARAGE"]
    assert C.read("بدون وسيط فيها ماء وغاز") == ["GAS", "WATER"]
    assert C.read("الغاز غير متوفر والماء موجود") == ["WATER"]
    assert C.read("الغاز ماكانش والماء موجود") == ["WATER"]


@pytest.mark.parametrize("words", [
    "بدون " + "و " * 9000 + "ماء", "قريب " * 4000 + "المسجد", "sans et " * 2400 + "eau",
    "بدون ماء و" * 1900, "l'" * 9000 + "eau", "ماء" + " " * 19000 + "غاز", "a" * 20000])
def test_a_long_text_made_to_be_slow_is_read_at_once(words):
    began = time.monotonic()
    C.read(words)
    assert time.monotonic() - began < 5


def test_the_vocabulary_is_closed_and_versioned():
    assert re.fullmatch(r"concepts-\d+\.\d+\.\d+", C.VERSION)
    assert C.CODES == sorted(set(C.CODES)) and "QUIET" in C.CODES


@pytest.mark.parametrize("a, b, same", [
    ("حي 20 أوت", "20 أوت", True), ("Cité 20 Août", "20 août", True),
    ("حي 140 مسكن، طريق المطار", "140 مسكن طريق المطار", True),
    ("140 مسكن", "حي 140 مسكن قرب المسجد", True),
    ("تيليلان", "تِيليلان", True),
    ("المطار", "طريق المطار أدرار", False), ("20 أوت", "20 مسكن", False),
    ("حي", "حي", False), (None, "20 أوت", False), ("", "", False),
    ("قريب من المسجد، حي السلام", "قريب من المسجد، حي النور", False)])
def test_two_place_details_are_alike(a, b, same):
    assert C.alike(a, b) is same and C.alike(b, a) is same


# ======================================================================================
# GET /requests/{request_id}/discovery
# ======================================================================================

def _discover(client, req, account):
    return client.get(f"/requests/{req}/discovery", headers=_headers(account) if account else {})


def _detail(engine, table, key, row, words):
    _exec(engine, f"UPDATE turab.{table} SET local_location_detail = :w WHERE {key} = :i",
          w=words, i=row)


@pytest.fixture
def seek(engine, ids):
    """A request and a maker of candidates, in a place no other test names."""
    place = f"حي {uuid.uuid4().hex[:8]} {uuid.uuid4().hex[:8]}"

    class World:
        def __init__(self):
            self.place = place

        def request(self, words=None, **over):
            req = _request(engine, ids, **over)
            _detail(engine, "requests", "request_id", req, words or place)
            return req

        def candidate(self, words=None, price=20_000_000, **over):
            prop = _property(engine, **over)
            _detail(engine, "properties", "property_id", prop, words or place)
            return str(prop), str(_offer(engine, ids, prop, price=price))
    return World()


def _hits(body, *candidates):
    """The entries of the properties the test made, in the answer's order."""
    mine = {c[0] for c in candidates}
    return [p for p in body["properties"] if p["property_id"] in mine]


def test_the_two_reads_are_enforced_with_their_roles():
    from turab.auth.contract import build_policy_table
    from turab.auth.roles import SEPARATION_SENSITIVE_OPERATIONS

    table = build_policy_table()
    assert len(table) == 85
    assert sorted(r.value for r in table.get(DISCOVERY).roles) == [
        "ADMIN", "OPERATOR", "REVIEWER"]
    assert sorted(r.value for r in table.get(SUMMARY).roles) == ["ADMIN", "OPERATOR"]
    assert not {DISCOVERY, SUMMARY} & SEPARATION_SENSITIVE_OPERATIONS


def test_a_property_is_found_by_what_its_words_mean(client, engine, ids, seek):
    req = seek.request(f"{seek.place}، قريب من المسجد، فيها قراج")
    both = seek.candidate(f"{seek.place}، بجانب المسجد، avec garage, بحديقة")
    one = seek.candidate(f"{seek.place}، garage")
    none = seek.candidate("مكان آخر")
    for account in (ids.ACC_ADMIN, ids.ACC_OPERATOR, ids.ACC_REVIEWER):
        body = _ok(_discover(client, req, account))
        assert (body["request_id"], body["vocabulary_version"], body["wanted"]) == (
            str(req), C.VERSION, ["GARAGE", "NEAR_MOSQUE"])
        assert _hits(body, both, one, none) == [
            {"property_id": both[0], "offer_id": both[1], "similar_place": True,
             "concepts": ["GARAGE", "NEAR_MOSQUE"], "hard_gate_status": "PASS"},
            {"property_id": one[0], "offer_id": one[1], "similar_place": True,
             "concepts": ["GARAGE"], "hard_gate_status": "PASS"}]
        assert set(body) == set(_schema("Discovery")["required"]) == set(
            _schema("Discovery")["properties"])


def test_the_free_criteria_are_read_whatever_their_shape(client, engine, ids, seek):
    req = seek.request()
    _criterion(engine, req, "CUSTOM_ATTRIBUTE", "TEXT_SEMANTIC", "حي هادئ", "PREFERRED")
    _criterion(engine, req, "CUSTOM_ATTRIBUTE", "EQ", {"any": ["مصعد", 3, None]}, "FLEXIBLE", 1)
    _criterion(engine, req, "LAND_AREA_MIN", "GTE", 100, "PREFERRED", 2)
    assert _ok(_discover(client, req, ids.ACC_OPERATOR))["wanted"] == ["ELEVATOR", "QUIET"]


def test_a_structured_criterion_is_not_read_as_words():
    import turab.services.discovery as discovery
    assert discovery._asked("حي السلام", {"criteria": [
        {"criterion_code": "PROPERTY_TYPE", "operator": "EQ", "value": "GARAGE"},
        {"criterion_code": "CUSTOM_ATTRIBUTE", "operator": "EQ", "value": "مصعد"}]}
        ) == "حي السلام\nمصعد"


def test_only_the_words_behind_an_active_claim_speak_for_the_property(client, engine, ids, seek):
    """Plan §11.6 row 20: an observation read about the property may be about
    another one; a claim a person made of it is not."""
    req = seek.request(f"{seek.place}، فيها مصعد")
    prop = seek.candidate()
    words = _observation(engine, "شقة فيها مصعد")

    def concepts():
        [hit] = _hits(_ok(_discover(client, req, ids.ACC_OPERATOR)), prop)
        return hit["concepts"]

    _exec(engine, """INSERT INTO turab.ai_proposals
        (observation_id, property_id, kind, value, candidates, span_start, span_end, provider,
         model, model_version, parser_version, extraction_confidence, created_by_account_id)
        VALUES (:o, :p, 'PRICE', '{"amount_dzd": 1}', '[]', 0, 1, 'x', 'x', 'x', 'x', 0.9, :a)""",
          o=words, p=uuid.UUID(prop[0]), a=ids.ACC_OPERATOR)
    assert concepts() == []
    claim = _one(engine, """INSERT INTO turab.claims (property_id, attribute_code, claimed_value,
                                                      observation_id)
                            VALUES (:p, 'ROOMS', '3', :o) RETURNING claim_id""",
                 p=uuid.UUID(prop[0]), o=words)
    assert concepts() == ["ELEVATOR"]
    for change in ("status = 'SUPERSEDED'",
                   "status = 'ACTIVE', valid_to = now() - interval '1 hour'",
                   "valid_to = NULL, valid_from = now() + interval '1 day'"):
        _exec(engine, f"UPDATE turab.claims SET {change} WHERE claim_id = :c", c=claim)
        assert concepts() == [], change


def test_a_property_that_fails_a_required_criterion_never_appears(client, engine, ids, seek):
    """Spec §12.3: rules constrain, semantics discover."""
    req = seek.request(budget_max=10_000_000)
    dear, fits = seek.candidate(price=10_000_001), seek.candidate(price=10_000_000)
    unknown = seek.candidate(price=None)
    hits = _hits(_ok(_discover(client, req, ids.ACC_OPERATOR)), dear, fits, unknown)
    assert {h["property_id"]: h["hard_gate_status"] for h in hits} == {
        fits[0]: "PASS", unknown[0]: "UNKNOWN"}


def test_only_the_engines_candidates_are_read(client, engine, ids, seek):
    req = seek.request()
    kept = seek.candidate()
    gone = seek.candidate(availability="UNAVAILABLE")
    rent = seek.candidate()
    _exec(engine, "UPDATE turab.property_offers SET status = 'WITHDRAWN' WHERE offer_id = :o",
          o=uuid.UUID(rent[1]))
    alias = seek.candidate()
    _make_alias(engine, ids, uuid.UUID(alias[0]), uuid.UUID(kept[0]))
    hits = _hits(_ok(_discover(client, req, ids.ACC_OPERATOR)), kept, gone, rent, alias)
    assert [h["property_id"] for h in hits] == [kept[0]]


def test_twenty_at_most_and_those_with_more_in_common_first(client, engine, ids, seek):
    req = seek.request(f"{seek.place}، فيها قراج وحديقة")
    some = [seek.candidate(f"{seek.place}، قراج") for _ in range(20)]
    best = seek.candidate(f"{seek.place}، قراج، حديقة")
    body = _ok(_discover(client, req, ids.ACC_OPERATOR))
    assert len(body["properties"]) == 20
    assert _hits(body, best, *some)[0]["property_id"] == best[0]
    shared = [len(p["concepts"]) for p in body["properties"]]
    assert shared == sorted(shared, reverse=True) and len(_hits(body, *some)) > 1


def test_a_failing_property_does_not_take_a_place(client, engine, ids, seek):
    """The failing ones come first by what they have in common."""
    req = seek.request(f"{seek.place}، قراج", budget_max=10_000_000)
    dear = [seek.candidate(f"{seek.place}، قراج", price=90_000_000) for _ in range(20)]
    fits = seek.candidate(price=9_000_000)
    body = _ok(_discover(client, req, ids.ACC_OPERATOR))
    assert len(_hits(body, fits)) == 1 and not _hits(body, *dear)


def test_a_request_that_says_nothing_finds_nothing(client, engine, ids):
    req = _request(engine, ids)
    body = _ok(_discover(client, req, ids.ACC_OPERATOR))
    assert (body["wanted"], body["properties"]) == ([], [])


def test_discovery_is_recorded_once_and_writes_nothing(client, engine, ids, seek, sink):
    req = seek.request()
    seek.candidate()
    before = _state(engine)
    sink.clear()
    _ok(_discover(client, req, ids.ACC_OPERATOR))
    assert _state(engine) == before
    [read] = _events(sink, DISCOVERY, "READ", "DENIED")
    assert (read.event.value, read.resource_kind, read.resource_id) == ("READ", "REQUEST", req)


def test_what_the_matching_run_refuses_discovery_refuses(client, engine, ids, seek):
    closed = seek.request(status="PAUSED")
    assert _problem(_discover(client, closed, ids.ACC_OPERATOR)) == (409, "REQUEST_NOT_MATCHABLE")
    odd = seek.request()
    _criterion(engine, odd, "CUSTOM_ATTRIBUTE", "TEXT_SEMANTIC", "هادئ", "REQUIRED")
    assert _problem(_discover(client, odd, ids.ACC_OPERATOR)) == (422, "MATCHING_INPUT_REFUSED")


def test_no_word_of_either_side_is_answered(client, engine, ids, seek):
    req = seek.request()
    prop = seek.candidate()
    response = _discover(client, req, ids.ACC_OPERATOR)
    assert _hits(_ok(response), prop), "the premise: found by its place"
    assert not [w for w in seek.place.split() if w in response.text]


# ======================================================================================
# GET /communication/threads/{thread_id}/summary
# ======================================================================================

def _summary(client, thread, account):
    return client.get(f"/communication/threads/{thread}/summary",
                      headers=_headers(account) if account else {})


def _message(engine, thread, direction, at, body=None, archived=True):
    """Under the thread's newest consent, as the commands store it (J03)."""
    return str(_one(engine, """
        INSERT INTO turab.communication_messages (thread_id, direction, body_text, occurred_at,
                                                  metadata)
        VALUES (:t, CAST(:d AS turab.message_direction), :b, CAST(:at AS timestamptz),
                jsonb_build_object('content_archived', CAST(:archived AS boolean),
                    'consent_binding_id', (SELECT consent_binding_id
                        FROM turab.resource_consent_bindings WHERE thread_id = :t
                       ORDER BY bound_at DESC LIMIT 1)))
        RETURNING message_id""", t=thread, d=direction, b=body, at=at,
        archived=body is not None and archived))


def _call_note(engine, thread, at, note=None, outcome=None, kind="CALL"):
    return str(_one(engine, """
        INSERT INTO turab.interactions (interaction_type, thread_id, summary, outcome_code,
                                        occurred_at)
        VALUES (CAST(:k AS turab.interaction_type), :t, :s, :o, CAST(:at AS timestamptz))
        RETURNING interaction_id""", k=kind, t=thread, s=note, o=outcome, at=at))


def _outcomes(engine):
    return [r["code"] for r in _all(engine, "SELECT code FROM turab.reason_codes ORDER BY code "
                                            "LIMIT 2")]


@pytest.fixture
def thread(client, engine, ids):
    party = _party(engine)
    made = _new_thread(client, ids, engine, channel="WHATSAPP", party=party)
    return made, party


def test_a_thread_is_counted_and_dated(client, engine, ids, thread):
    t, _ = thread
    first, last = _outcomes(engine)
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z")
    _message(engine, t, "OUTBOUND", "2026-11-03T10:00:00Z")
    _message(engine, t, "INBOUND", "2026-11-04T10:00:00Z")
    _message(engine, t, "INTERNAL", "2026-11-05T10:00:00Z")
    _call_note(engine, t, "2026-11-01T09:00:00Z", outcome=last)
    _call_note(engine, t, "2026-11-01T10:00:00Z", outcome=first)
    _call_note(engine, t, "2026-11-03T12:00:00Z")
    _call_note(engine, t, "2026-11-09T12:00:00Z", kind="NOTE")
    for account in (ids.ACC_ADMIN, ids.ACC_OPERATOR):
        body = _ok(_summary(client, t, account))
        assert {k: body[k] for k in body if k not in ("first_at", "last_at")} == {
            "thread_id": str(t), "messages": {"inbound": 2, "outbound": 1, "internal": 1},
            "calls": 3, "awaiting_reply": True, "last_outcome": first,
            "content": "NO_CONSENT", "topics": [], "facts": []}
        assert (body["first_at"][:10], body["last_at"][:10]) == ("2026-11-01", "2026-11-05")
    assert set(body) == set(_schema("ThreadSummary")["required"]) == set(
        _schema("ThreadSummary")["properties"])


def test_what_the_opportunitys_commands_record_is_on_its_buyers_thread_only(client, engine, ids):
    """The real path: share and close write a note and an outcome on the
    opportunity, and name no thread."""
    world = _sale_world(client, engine, ids)
    opportunity = f"/opportunities/{world['opportunity']}"
    threads = {}
    for who in ("buyer", "seller"):
        threads[who] = _ok(client.post(
            "/communication/threads", headers=_headers(ids.ACC_OPERATOR),
            json={"channel": "PHONE", "party_id": str(world[who]),
                  "opportunity_id": str(world["opportunity"])}), 201)["thread_id"]
    other = _new_thread(client, ids, engine, channel="PHONE", party=world["buyer"])
    _ok(client.post(f"{opportunity}/share", headers=_headers(ids.ACC_OPERATOR),
                    json={"channel": "WHATSAPP", "note": "يريد فيها قراج، السعر 9000000 دج"}))
    _ok(client.post(f"{opportunity}/close", headers=_headers(ids.ACC_OPERATOR),
                    json={"reason_code": "BUYER_REJECTED"}))
    _ok(client.post(f"/communication/threads/{threads['buyer']}/messages",
                    headers=_headers(ids.ACC_OPERATOR),
                    json={"direction": "OUTBOUND", "occurred_at": "2026-11-02T10:00:00Z"}), 201)
    buyer = _ok(_summary(client, threads["buyer"], ids.ACC_OPERATOR))
    assert (buyer["last_outcome"], buyer["topics"], buyer["calls"]) == (
        "BUYER_REJECTED", ["GARAGE"], 1)
    assert [(f["kind"], f["value"], f["origin"]) for f in buyer["facts"]] == [
        ("PRICE", {"amount_dzd": 9_000_000}, "NOTE")]
    for thread_id in (threads["seller"], other):
        body = _ok(_summary(client, thread_id, ids.ACC_OPERATOR))
        assert (body["last_outcome"], body["topics"], body["facts"]) == (None, [], [])


def test_an_answered_thread_awaits_no_reply_and_an_empty_one_is_empty(client, engine, ids, thread):
    t, party = thread
    body = _ok(_summary(client, t, ids.ACC_OPERATOR))
    assert (body["first_at"], body["last_at"], body["awaiting_reply"], body["last_outcome"],
            body["calls"]) == (None, None, False, None, 0)
    _message(engine, t, "INBOUND", "2026-11-04T10:00:00Z")
    _message(engine, t, "OUTBOUND", "2026-11-04T11:00:00Z")
    assert _ok(_summary(client, t, ids.ACC_OPERATOR))["awaiting_reply"] is False
    _archive_consent(engine, party, t)
    assert _ok(_summary(client, t, ids.ACC_OPERATOR))["content"] == "NONE"


SAID = "شقة 110 م2 قريبة من المسجد، السعر 9000000 دج"


def test_the_facts_and_topics_of_archived_messages_and_of_calls(client, engine, ids, thread):
    t, party = thread
    _archive_consent(engine, party, t)
    message = _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", SAID)
    call = _call_note(engine, t, "2026-11-03T10:00:00Z", "دفتر عقاري، فيها قراج، السعر 3 مليار")
    body = _ok(_summary(client, t, ids.ACC_OPERATOR))
    assert (body["content"], body["topics"]) == ("READ", ["GARAGE", "NEAR_MOSQUE"])
    assert body["facts"] == [
        {"kind": "AREA", "attribute_code": None, "value": {"area_m2": 110}, "candidates": [],
         "origin": "MESSAGE", "origin_id": message},
        {"kind": "PRICE", "attribute_code": None, "value": {"amount_dzd": 9_000_000},
         "candidates": [], "origin": "MESSAGE", "origin_id": message},
        {"kind": "ATTRIBUTE", "attribute_code": "DOCUMENT_TYPE", "value": "LAND_BOOK",
         "candidates": [], "origin": "NOTE", "origin_id": call},
        {"kind": "PRICE", "attribute_code": None, "value": None,
         "candidates": [{"amount_dzd": 30_000_000}, {"amount_dzd": 3_000_000_000}],
         "origin": "NOTE", "origin_id": call}]


def test_a_fact_said_twice_is_given_once_from_where_it_was_said_last(client, engine, ids, thread):
    t, party = thread
    _archive_consent(engine, party, t)
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", "دفتر عقاري")
    last = _message(engine, t, "INBOUND", "2026-11-03T10:00:00Z", "نعم، دفتر عقاري")
    [fact] = _ok(_summary(client, t, ids.ACC_OPERATOR))["facts"]
    assert (fact["value"], fact["origin_id"]) == ("LAND_BOOK", last)


def test_no_body_is_read_without_a_consent_in_force_now(client, engine, ids, thread):
    """Plan §11.6 row 22: archived under a consent since withdrawn. Since J03, a later
    consent covers what is stored under it, and not that body."""
    t, party = thread
    grant = _archive_consent(engine, party, t)
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", SAID)
    call = _call_note(engine, t, "2026-11-03T10:00:00Z", "دفتر عقاري")

    def read():
        body = _ok(_summary(client, t, ids.ACC_OPERATOR))
        return body["content"], body["topics"], [f["origin_id"] for f in body["facts"]]

    assert read()[0] == "READ" and len(read()[2]) == 3
    withdrawn = ("NO_CONSENT", [], [call])
    _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                  "WHERE consent_id = :c", c=grant)
    assert read() == withdrawn
    other = _archive_consent(engine, party, t)
    assert read() == ("NONE", [], [call])
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", SAID)
    assert read()[0] == "READ"
    _exec(engine, "UPDATE turab.resource_consent_bindings SET revoked_at = now() "
                  "WHERE consent_id = :c", c=other)
    assert read() == withdrawn


def test_a_body_not_marked_archived_is_not_read(client, engine, ids, thread):
    t, party = thread
    _archive_consent(engine, party, t)
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", SAID, archived=False)
    body = _ok(_summary(client, t, ids.ACC_OPERATOR))
    assert (body["content"], body["facts"]) == ("NONE", [])


def test_no_stored_word_is_quoted_and_nothing_is_written(client, engine, ids, thread, sink):
    t, party = thread
    _archive_consent(engine, party, t)
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", SAID + " الهاتف 0661234567 أحمد")
    _call_note(engine, t, "2026-11-03T10:00:00Z", "قال أحمد: دفتر عقاري")
    before = _state(engine)
    sink.clear()
    response = _summary(client, t, ids.ACC_OPERATOR)
    assert not re.search(r"[\u0600-\u06ff]|0661234567", json.dumps(_ok(response),
                                                                  ensure_ascii=False))
    assert _state(engine) == before
    [read] = _events(sink, SUMMARY, "READ", "DENIED")
    assert (read.event.value, read.resource_kind, read.resource_id) == (
        "READ", "COMMUNICATION_THREAD", t)


def test_a_summary_never_goes_to_a_provider(client, engine, ids, thread, monkeypatch):
    t, party = thread
    asked = []
    _connect(monkeypatch, lambda *a, **k: asked.append(a) or "{}")
    _archive_consent(engine, party, t)
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", SAID)
    assert len(_ok(_summary(client, t, ids.ACC_OPERATOR))["facts"]) == 2 and asked == []


def test_the_answers_are_the_addendums_types(client, engine, ids, thread, seek, monkeypatch):
    schemas = {n: _schema(n) for n in ("Concept", "Discovery", "DiscoveredProperty",
                                       "ThreadSummary", "ThreadFact")}
    monkeypatch.setattr(step2, "_schemas", lambda: schemas)
    assert schemas["Concept"]["enum"] == C.CODES
    req = seek.request(f"{seek.place}، فيها قراج")
    seek.candidate(f"{seek.place}، قراج")
    found = _ok(_discover(client, req, ids.ACC_OPERATOR))
    assert found["properties"]
    step2._fits(found, {"$ref": "#/components/schemas/Discovery"})
    t, party = thread
    step2._fits(_ok(_summary(client, t, ids.ACC_OPERATOR)),
                {"$ref": "#/components/schemas/ThreadSummary"})
    _archive_consent(engine, party, t)
    _message(engine, t, "INBOUND", "2026-11-02T10:00:00Z", SAID + "، F4، قراج")
    _call_note(engine, t, "2026-11-03T10:00:00Z", "السعر 3 مليار")
    said = _ok(_summary(client, t, ids.ACC_OPERATOR))
    assert len(said["facts"]) >= 4 and said["topics"]
    step2._fits(said, {"$ref": "#/components/schemas/ThreadSummary"})


# --- both reads -----------------------------------------------------------------------------

@pytest.fixture
def objects(engine, ids, thread, seek):
    return {DISCOVERY: (_discover, seek.request()), SUMMARY: (_summary, thread[0])}


@pytest.mark.parametrize("operation, kind, detail", [
    (DISCOVERY, "REQUEST", "not an available request"),
    (SUMMARY, "COMMUNICATION_THREAD", "not an available thread")])
def test_who_may_not_read_and_an_unknown_id(client, ids, objects, sink, monkeypatch, operation,
                                            kind, detail):
    read, known = objects[operation]
    assert _problem(read(client, known, None)) == (401, "UNAUTHENTICATED")
    outside = [ids.ACC_AMINA] + ([ids.ACC_REVIEWER] if operation == SUMMARY else [])
    for account in outside:
        assert _problem(read(client, known, account)) == (403, "ROLE_NOT_PERMITTED")
    sink.clear()
    unknown = uuid.uuid4()
    response = read(client, unknown, ids.ACC_OPERATOR)
    assert _problem(response) == (403, "OBJECT_NOT_AUTHORIZED")
    assert response.json()["detail"] == detail
    [denied] = _events(sink, operation, "READ", "DENIED")
    assert (denied.event.value, denied.resource_kind, denied.resource_id) == (
        "DENIED", kind, unknown)
    for value in (None, "off", "ON"):
        monkeypatch.delenv("TURAB_AI_ASSISTANCE") if value is None else monkeypatch.setenv(
            "TURAB_AI_ASSISTANCE", value)
        assert _problem(read(client, known, ids.ACC_OPERATOR)) == (503, "AI_ASSISTANCE_DISABLED")
        assert _problem(read(client, known, ids.ACC_AMINA)) == (403, "ROLE_NOT_PERMITTED")


# ======================================================================================
# The provider layer
# ======================================================================================

def _connect(monkeypatch, ask, name="stand-in", version="7"):
    model = V.Model(provider=name, model="stand-in-model", version=version, ask=ask)
    monkeypatch.setattr("turab.assistance.provider.CONNECTED", {name: model})
    monkeypatch.setenv("TURAB_AI_PROVIDER", name)
    return model


def _answers(*items, **more):
    said = json.dumps({"items": list(items), **more}, ensure_ascii=False)
    return lambda *a, **k: said


def _item(kind, value, quote, code=None, **more):
    return {"kind": kind, "attribute_code": code, "value": value, "quote": quote, **more}


def _ask(client, engine, ids, words, key=None, kind="APARTMENT"):
    observation, prop = _observation(engine, words), _flat(engine, kind)
    return client.post(f"/observations/{observation}/ai-proposals",
                       json={"property_id": str(prop)}, headers=_headers(ids.ACC_OPERATOR, key))


def _read(client, engine, ids, words, **k):
    return {p["attribute_code"] or p["kind"]: p
            for p in _ok(_ask(client, engine, ids, words, **k), 201)["proposals"]}


def test_no_provider_is_connected():
    assert dict(V.CONNECTED) == {}
    with pytest.raises(TypeError):
        V.CONNECTED["x"] = None


@pytest.mark.parametrize("name", [None, "rules"])
def test_unset_or_rules_is_the_extractor(client, engine, ids, monkeypatch, name):
    if name:
        monkeypatch.setenv("TURAB_AI_PROVIDER", name)
    assert _read(client, engine, ids, "دفتر عقاري")["DOCUMENT_TYPE"]["provider"] == "turab-rules"


@pytest.mark.parametrize("name", ["anthropic", "openai", "", "RULES", " rules"])
def test_any_other_name_is_503_and_never_the_rules_in_its_place(client, engine, ids, monkeypatch,
                                                                name):
    monkeypatch.setenv("TURAB_AI_PROVIDER", name)
    key, before = str(uuid.uuid4()), None
    observation, prop = _observation(engine, "دفتر عقاري"), _flat(engine)
    before = _state(engine)
    response = client.post(f"/observations/{observation}/ai-proposals",
                           json={"property_id": str(prop)},
                           headers=_headers(ids.ACC_OPERATOR, key))
    assert _problem(response) == (503, "AI_PROVIDER_NOT_CONNECTED")
    assert not name.strip() or name not in response.text
    assert _state(engine) == before and _key_free(engine, key)


def test_a_models_reading_is_stored_with_its_trace_and_its_place_in_the_text(client, engine, ids,
                                                                              monkeypatch):
    words = "للبيع شقة، ثلاث حجرات، عقد مسجل بالمحافظة"
    _connect(monkeypatch, _answers(
        _item("ATTRIBUTE", 3, "ثلاث حجرات", "ROOMS", confidence=0.99),
        _item("ATTRIBUTE", "PUBLISHED_TITLE_DEED", "عقد مسجل", "DOCUMENT_TYPE")))
    found = _read(client, engine, ids, words)
    assert {k: p["value"] for k, p in found.items()} == {
        "ROOMS": 3, "DOCUMENT_TYPE": "PUBLISHED_TITLE_DEED"}
    rooms = found["ROOMS"]
    assert (rooms["provider"], rooms["model"], rooms["model_version"], rooms["parser_version"],
            rooms["extraction_confidence"]) == (
        "stand-in", "stand-in-model", "7", f"{V.PROMPT_VERSION}/{X.PARSER_VERSION}/stand-in/stand-in-model/7", 0.6)
    [row] = _all(engine, "SELECT span_start, span_end FROM turab.ai_proposals "
                         "WHERE proposal_id = :p", p=uuid.UUID(rooms["proposal_id"]))
    assert words[row["span_start"]:row["span_end"]] == "ثلاث حجرات"


def test_another_model_version_reads_again(client, engine, ids, monkeypatch):
    observation, prop = _observation(engine, "ثلاث حجرات"), _flat(engine)
    seen = []
    for version, value in (("7", 3), ("8", 4)):
        _connect(monkeypatch, _answers(_item("ATTRIBUTE", value, "ثلاث حجرات", "ROOMS")),
                 version=version)
        [p] = _ok(client.post(f"/observations/{observation}/ai-proposals",
                              json={"property_id": str(prop)},
                              headers=_headers(ids.ACC_OPERATOR)), 201)["proposals"]
        seen.append((p["model_version"], p["value"]))
    assert seen == [("7", 3), ("8", 4)]


def test_phones_and_addresses_are_masked_before_the_text_leaves(client, engine, ids, monkeypatch):
    seen = {}

    def ask(instructions, words, *, timeout):
        seen.update(instructions=instructions, words=words, timeout=timeout)
        return '{"items": []}'

    _connect(monkeypatch, ask)
    words = "شقة، الهاتف ٠٦٦١٢٣٤٥٦٧ أو 0550 12 34 56، ahmed.b@example.dz أو +213 661 23 45 67"
    assert _read(client, engine, ids, words) == {}
    assert len(seen["words"]) == len(words)
    assert not re.search(r"[0-9\u0660-\u0669@]|ahmed|example", seen["words"])
    assert seen["words"].startswith("شقة، الهاتف ") and 0 < seen["timeout"] <= 30
    assert "ahmed" not in seen["instructions"] and "CONSTRUCTION_STATE" in seen["instructions"]


def test_a_number_abroad_is_masked_and_a_price_is_not():
    words = "+33 6 12 34 56 78 أو 0033612345678، السعر 120 000 000 دج، 110 م2"
    assert V.masked(words) == "#" * 17 + " أو " + "#" * 13 + "، السعر 120 000 000 دج، 110 م2"


@pytest.mark.parametrize("item", [
    _item("ATTRIBUTE", 3, "أربع حجرات", "ROOMS"), _item("ATTRIBUTE", 3, "", "ROOMS"),
    _item("ATTRIBUTE", 3, "  ", "ROOMS"),
    _item("ATTRIBUTE", "CASTLE", "حجرات", "DOCUMENT_TYPE"),
    _item("ATTRIBUTE", 3, "حجرات", "NO_SUCH_CODE"), _item("ATTRIBUTE", 3, "حجرات"),
    _item("ATTRIBUTE", -3, "حجرات", "ROOMS"), _item("ATTRIBUTE", True, "حجرات", "ROOMS"),
    _item("ATTRIBUTE", 10**300, "حجرات", "ROOMS"), _item("ATTRIBUTE", None, "حجرات", "ROOMS"),
    _item("PRICE", {"amount_dzd": 0}, "حجرات"), _item("PRICE", {"amount_dzd": -5}, "حجرات"),
    _item("PRICE", {"amount_dzd": 10**19}, "حجرات"), _item("PRICE", {"amount_dzd": 5.5}, "حجرات"),
    _item("PRICE", {"amount_dzd": True}, "حجرات"), _item("PRICE", 9, "حجرات"),
    _item("PRICE", {"amount_dzd": 9}, "حجرات", "ROOMS"),
    _item("AREA", {"area_m2": 0}, "حجرات"), _item("AREA", {"area_m2": 1.234}, "حجرات"),
    _item("AREA", {"area_m2": 10**11}, "حجرات"), _item("AREA", {"m2": 5}, "حجرات"),
    _item("LOCATION", {"location_id": str(uuid.uuid4())}, "حجرات"),
    _item("LOCATION", None, "حجرات")])
def test_what_a_model_invents_is_dropped_and_the_rest_kept(client, engine, ids, monkeypatch, item):
    good = _item("ATTRIBUTE", 2, "طابق ثان", "FLOOR_NUMBER")
    _connect(monkeypatch, _answers(item, good))
    found = _read(client, engine, ids, "ثلاث حجرات، طابق ثان")
    assert {k: p["value"] for k, p in found.items()} == {"FLOOR_NUMBER": 2}


def test_an_invented_option_does_not_spoil_a_true_one(client, engine, ids, monkeypatch):
    _connect(monkeypatch, _answers(
        _item("ATTRIBUTE", "LAND_BOOK", "أوراقها تامة", "DOCUMENT_TYPE"),
        _item("ATTRIBUTE", "ROYAL_DEED", "أوراقها تامة", "DOCUMENT_TYPE")))
    assert _read(client, engine, ids, "دار أوراقها تامة")["DOCUMENT_TYPE"]["value"] == "LAND_BOOK"


def test_an_attribute_the_property_cannot_have_is_dropped(client, engine, ids, monkeypatch):
    _connect(monkeypatch, _answers(_item("ATTRIBUTE", 3, "ثلاث حجرات", "ROOMS")))
    assert _read(client, engine, ids, "ثلاث حجرات", kind="LAND") == {}


def test_a_place_is_the_one_our_rules_read_in_the_quote(client, engine, ids, monkeypatch):
    names = _all(engine, "SELECT location_id, canonical_ar FROM turab.locations "
                         "WHERE active_for_selection AND canonical_ar = 'طريق المطار'")
    assert names, "the premise: the seeded place"
    _connect(monkeypatch, _answers(
        _item("LOCATION", {"location_id": str(uuid.uuid4())}, "طريق المطار")))
    found = _read(client, engine, ids, "شقة في طريق المطار")
    assert found["LOCATION"]["value"] == {"location_id": str(names[0]["location_id"])}


def test_where_our_rules_read_the_quote_their_reading_stands(client, engine, ids, monkeypatch):
    """§9.4: «3 مليار» without its unit is ambiguous, whatever a model says."""
    _connect(monkeypatch, _answers(
        _item("PRICE", {"amount_dzd": 30_000_000}, "3 مليار"),
        _item("ATTRIBUTE", "ADMINISTRATIVE_DEED", "دفتر عقاري", "DOCUMENT_TYPE")))
    found = _read(client, engine, ids, "السعر 3 مليار، دفتر عقاري")
    assert (found["PRICE"]["value"], found["PRICE"]["candidates"]) == (
        None, [{"amount_dzd": 30_000_000}, {"amount_dzd": 3_000_000_000}])
    assert found["DOCUMENT_TYPE"]["value"] == "LAND_BOOK"


def test_a_denial_outside_the_quote_is_still_a_denial(client, engine, ids, monkeypatch):
    _connect(monkeypatch, _answers(
        _item("ATTRIBUTE", "LAND_BOOK", "دفتر عقاري", "DOCUMENT_TYPE"),
        _item("PRICE", {"amount_dzd": 30_000_000}, "السعر")))
    assert set(_read(client, engine, ids, "بدون دفتر عقاري")) == set()
    price = _read(client, engine, ids, "السعر 3 مليار، بدون دفتر عقاري")["PRICE"]
    assert price["value"] is None and len(price["candidates"]) == 2


def test_a_model_that_differs_from_the_rules_leaves_it_to_a_person(client, engine, ids,
                                                                   monkeypatch):
    _connect(monkeypatch, _answers(_item("ATTRIBUTE", 3, "ثلاث حجرات", "ROOMS")))
    rooms = _read(client, engine, ids, "شقة F4، ثلاث حجرات")["ROOMS"]
    assert (rooms["value"], sorted(rooms["candidates"])) == (None, [3, 4])


def test_what_our_rules_find_ambiguous_a_model_does_not_settle(client, engine, ids, monkeypatch):
    """The model quotes a word our rules read nothing in."""
    text = "السعر 3 مليار"
    alone = _read(client, engine, ids, text)["PRICE"]
    assert alone["value"] is None and len(alone["candidates"]) == 2, "the premise"
    _connect(monkeypatch, _answers(_item("PRICE", {"amount_dzd": 30_000_000}, "السعر")))
    told = _read(client, engine, ids, text)["PRICE"]
    assert (told["value"], told["candidates"]) == (None, alone["candidates"])


def test_an_attribute_that_could_hold_words_is_not_taken(client, engine, ids, monkeypatch):
    code = "NOTE_" + uuid.uuid4().hex[:8].upper()
    _exec(engine, """INSERT INTO turab.attribute_definitions (code, label_ar, value_type)
                     VALUES (:c, 'ملاحظة', 'TEXT')""", c=code)
    try:
        told = []
        answer = _answers(_item("ATTRIBUTE", "السيد أحمد", "أحمد", code))

        def ask(instructions, words, *, timeout):
            told.append(instructions)
            return answer(instructions, words, timeout=timeout)

        _connect(monkeypatch, ask)
        assert _read(client, engine, ids, "السيد أحمد") == {}
        assert code not in told[0] and "- DOCUMENT_TYPE: " in told[0]
    finally:
        _exec(engine, "DELETE FROM turab.attribute_definitions WHERE code = :c", c=code)


def test_two_readings_of_a_model_are_one_ambiguous_proposal(client, engine, ids, monkeypatch):
    _connect(monkeypatch, _answers(_item("ATTRIBUTE", 3, "حجرات", "ROOMS"),
                                   _item("ATTRIBUTE", 4, "ثلاث حجرات", "ROOMS")))
    rooms = _read(client, engine, ids, "ثلاث حجرات")["ROOMS"]
    assert (rooms["value"], sorted(rooms["candidates"]), rooms["extraction_confidence"]) == (
        None, [3, 4], 0.3)


def test_a_rent_is_no_price_to_a_model_either(client, engine, ids, monkeypatch):
    _connect(monkeypatch, _answers(_item("PRICE", {"amount_dzd": 40_000}, "أربعين ألف")))
    assert _read(client, engine, ids, "شقة للكراء، أربعين ألف") == {}


def _raises(*a, **k):
    raise RuntimeError("the secret of the transport")


@pytest.mark.parametrize("ask", [
    _raises, lambda *a, **k: None, lambda *a, **k: "", lambda *a, **k: "sorry, I cannot",
    lambda *a, **k: "[]", lambda *a, **k: "{}", lambda *a, **k: '{"items": {}}',
    lambda *a, **k: '{"items": [1]}', lambda *a, **k: '{"items": [], "note": "x"}',
    lambda *a, **k: "[" * 100_000,
    lambda *a, **k: '{"items": [{"kind": "PRICE", "value": NaN, "quote": "x"}]}',
    _answers({"kind": "ATTRIBUTE", "value": 3}), _answers(_item("OPINION", 3, "حجرات")),
    _answers(_item("ATTRIBUTE", 3, "ثلاث حجرات", "ROOMS"), {**_item("PRICE", 1, "x"), "sql": "x"}),
    _answers(*[_item("ATTRIBUTE", 3, "ثلاث حجرات", "ROOMS")] * 201),
    lambda *a, **k: json.dumps({"items": []}) + " " * 200_000],
    ids=lambda f: None)
def test_an_answer_out_of_shape_is_503_and_writes_nothing(client, engine, ids, monkeypatch, ask):
    _connect(monkeypatch, ask)
    observation, prop, key = _observation(engine, "ثلاث حجرات"), _flat(engine), str(uuid.uuid4())
    before = _state(engine)
    response = client.post(f"/observations/{observation}/ai-proposals",
                           json={"property_id": str(prop)},
                           headers=_headers(ids.ACC_OPERATOR, key))
    assert _problem(response) == (503, "AI_PROVIDER_FAILED")
    assert "secret" not in response.text
    assert _state(engine) == before and _key_free(engine, key)


def test_the_rules_are_never_put_in_the_place_of_a_model_that_fails(client, engine, ids,
                                                                    monkeypatch):
    _connect(monkeypatch, _raises)
    assert _problem(_ask(client, engine, ids, "دفتر عقاري")) == (503, "AI_PROVIDER_FAILED")
    _connect(monkeypatch, _answers())
    assert _read(client, engine, ids, "دفتر عقاري") == {}


def test_a_person_decides_a_models_proposal_as_any_other(client, engine, ids, monkeypatch):
    _connect(monkeypatch, _answers(_item("ATTRIBUTE", 3, "ثلاث حجرات", "ROOMS")))
    before = _one(engine, "SELECT count(*) FROM turab.claims")
    rooms = _read(client, engine, ids, "ثلاث حجرات")["ROOMS"]
    assert _one(engine, "SELECT count(*) FROM turab.claims") == before
    claim = _ok(client.post(f"/ai-proposals/{rooms['proposal_id']}/decision",
                            json={"decision": "APPROVED"},
                            headers=_headers(ids.ACC_OPERATOR)), 201)["claim_id"]
    [row] = _all(engine, "SELECT effective_verification_level::text AS level, extracted_by, "
                         "extraction_model_version AS version FROM turab.claims "
                         "WHERE claim_id = :c", c=uuid.UUID(claim))
    assert row["level"] == "DECLARED" and "stand-in" in row["extracted_by"] + row["version"]


def test_the_layer_itself_opens_nothing():
    """It is given a function; it imports nothing that could reach a machine."""
    for name in ("provider", "concepts"):
        source = (ROOT / "src" / "turab" / "assistance" / f"{name}.py").read_text("utf-8")
        assert not re.search(r"^\s*(?:import|from)\s+(?:http|urllib|socket|requests|httpx|"
                             r"anthropic|openai|subprocess|sqlalchemy)\b", source, re.M)
        assert set(re.findall(r"\bos\.\w+(?:\.\w+)?|\bopen\(", source)) <= {"os.environ.get"}
