"""Slice 9 step 5: the state of construction, the images, the default algorithm.

Ref: `docs/gate/SLICE_9_PLAN.md` §11.3, §11.4; the Contract Delta
`docs/gate/drafts/CONTRACT_DELTA_SLICE9_deferred_rows.md` §1; Developer
Reference Spec v0.1 §8.2 («عدة صور متطابقة»), §8.3, §9.2, §24 (M-10). Every
text and every image below is synthetic, written by us.
"""
from __future__ import annotations

import base64
import hashlib
import json
import pathlib
import threading
import uuid
from decimal import Decimal

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from test_slice2_concurrency import wait_for_blocked_backend
from tests.test_slice4_step7 import _all, _exec, _headers, _one
from tests.test_slice5_step3 import _make_alias
from tests.test_slice9_step1 import _changed, _found, _Module
from tests.test_slice9_step2 import _events, _flat, _key_free, _ok, _problem, _state
from tests.test_slice9_step3 import V1, V1_EXPLANATION, V1_SIGNALS, V3, _generate, pair  # noqa: F401
from turab.auth.audit import AccessAuditor, RecordingAuditSink

STORE = _Module("turab.services.property_images")

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADDENDUM = ROOT / "docs" / "contract" / "addenda" / "ADD-SLICE9-B_deferred_rows.yaml"
DELTA = ROOT / "docs" / "gate" / "drafts" / "CONTRACT_DELTA_SLICE9_deferred_rows.md"
IMAGES = "postPropertiesPropertyIdImages"
LIMIT = 5 * 1024 * 1024
KINDS = {"image/jpeg": b"\xff\xd8\xff", "image/png": b"\x89PNG\r\n\x1a\n",
         "image/webp": b"RIFF\x00\x00\x00\x00WEBP"}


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


# ======================================================================================
# CONSTRUCTION_STATE (§9.2)
# ======================================================================================

FINISHED, SEMI, SHELL, UNDER = "FINISHED", "SEMI_FINISHED", "SHELL", "UNDER_CONSTRUCTION"


@pytest.mark.parametrize("words, state, confidence", [
    ("كركاسة للبيع", SHELL, "0.9"), ("فيلا على شكل كركاسة", SHELL, "0.9"),
    ("الكاركاسة منتهية", SHELL, "0.9"), ("الهيكل الخرساني جاهز", SHELL, "0.9"),
    ("villa en carcasse", SHELL, "0.9"), ("gros œuvre terminé", SHELL, "0.9"),
    ("gros oeuvre", SHELL, "0.9"),
    ("منزل نصف مكتمل", SEMI, "0.9"), ("فيلا نصف منتهية", SEMI, "0.9"),
    ("maison semi-finie", SEMI, "0.9"), ("villa semi finie", SEMI, "0.9"),
    ("فيلا مكتملة", FINISHED, "0.9"), ("فيلا جديدة R+1 مكتملة", FINISHED, "0.9"),
    ("منزل مكتمل البناء", FINISHED, "0.9"), ("البناء منتهي", FINISHED, "0.9"),
    ("villa finie", FINISHED, "0.9"), ("construction achevée", FINISHED, "0.9"),
    ("فيلا مكتملة 100%", FINISHED, "0.9"),
    ("فيلا قيد الإنجاز", UNDER, "0.9"), ("منزل في طور الإنجاز", UNDER, "0.9"),
    ("maison en cours de réalisation", UNDER, "0.9"),
    ("قيد البناء", UNDER, "0.6"), ("en cours de construction", UNDER, "0.6"),
])
def test_the_state_of_construction_is_read(words, state, confidence):
    p = _found(words)["CONSTRUCTION_STATE"]
    assert (p.kind, p.value, p.candidates, p.confidence) == (
        "ATTRIBUTE", state, [], Decimal(confidence))


@pytest.mark.parametrize("words", [
    "دفتر عقاري قيد الإنجاز", "فيلا بدفتر عقاري قيد الإنجاز", "فيلا والعقد قيد الإنجاز",
    "قيد الإنجاز", "الوثائق مكتملة", "فيلا بوثائق مكتملة", "الملف مكتمل",
    "منزل قرب طريق قيد الإنجاز", "acte en cours", "villa avec papiers en cours",
    "فيلا غير مكتملة", "فيلا ليست مكتملة", "غير مكتمل البناء", "villa non finie",
    "فيلا مكتملة بنسبة 80%", "فيلا مكتملة 70 بالمئة", "villa finie à 90%",
    "ليس كركاسة", "بدون كركاسة", "hangar carcasse métallique",
    "produit fini", "finitions de luxe", "شقة جميلة"])
def test_what_does_not_say_the_buildings_state_proposes_none(words):
    assert "CONSTRUCTION_STATE" not in _found(words)


def test_a_document_in_process_beside_a_finished_house_are_two_facts():
    found = _found("فيلا مكتملة، الدفتر العقاري قيد الإنجاز")
    assert (found["CONSTRUCTION_STATE"].value, found["DOCUMENT_STATUS"].value) == (
        FINISHED, "IN_PROCESS")


def test_two_states_are_one_ambiguous_proposal():
    p = _found("فيلا مكتملة والطابق العلوي كركاسة")["CONSTRUCTION_STATE"]
    assert (p.value, p.candidates, p.confidence) == (None, [FINISHED, SHELL], Decimal("0.3"))


def test_the_span_is_the_states_own_words():
    words = "للبيع فيلا جديدة مكتملة بأدرار"
    p = _found(words)["CONSTRUCTION_STATE"]
    assert words[p.span_start:p.span_end] == "فيلا جديدة مكتملة"


def test_the_rules_changed_so_their_version_did():
    from turab.assistance import extract

    assert extract.PARSER_VERSION == "extract-0.2.0"


def test_the_state_becomes_a_declared_claim_through_a_person(client, engine, ids, monkeypatch):
    """The whole path, on every kind of property: §9.2 keeps the state apart
    from the type."""
    monkeypatch.setenv("TURAB_AI_ASSISTANCE", "on")
    for kind in ("HOUSE_VILLA", "LAND"):
        prop = _flat(engine, kind)
        observation = _one(engine, "INSERT INTO turab.observations (kind, raw_text) VALUES "
                                   "('TEXT', 'كركاسة للبيع') RETURNING observation_id")
        [p] = _ok(client.post(f"/observations/{observation}/ai-proposals",
                              json={"property_id": str(prop)},
                              headers=_headers(ids.ACC_OPERATOR)), 201)["proposals"]
        done = _ok(client.post(f"/ai-proposals/{p['proposal_id']}/decision",
                               json={"decision": "APPROVED"},
                               headers=_headers(ids.ACC_OPERATOR)), 201)
        [claim] = _all(engine, "SELECT attribute_code, claimed_value, "
                               "effective_verification_level::text AS level "
                               "FROM turab.claims WHERE claim_id = :c", c=done["claim_id"])
        assert dict(claim) == {"attribute_code": "CONSTRUCTION_STATE", "claimed_value": SHELL,
                               "level": "DECLARED"}
        assert _one(engine, "SELECT property_type::text FROM turab.properties "
                            "WHERE property_id = :p", p=prop) == kind


# ======================================================================================
# POST /properties/{property_id}/images
# ======================================================================================

def _bytes(kind="image/png", size=None):
    head = KINDS[kind]
    body = head + uuid.uuid4().bytes
    return body if size is None else body + b"\0" * (size - len(body))


def _send(client, prop, account, content, key=None, **more):
    text = content if isinstance(content, str) else base64.b64encode(content).decode()
    return client.post(f"/properties/{prop}/images", json={"content_base64": text, **more},
                       headers=_headers(account, key) if account else {})


def test_the_addendum_is_bound_and_its_operation_enforced_with_its_roles():
    from turab.auth.contract import build_policy_table
    from turab.auth.roles import SEPARATION_SENSITIVE_OPERATIONS

    assert ADDENDUM.exists(), "ADD-SLICE9-B does not exist"
    meta = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["addendum"]
    assert (meta["id"], meta["kind"]) == ("ADD-SLICE9-B", "ADDITION")
    assert ROOT / meta["delta_document"] == DELTA
    assert meta["delta_sha256"] == hashlib.sha256(DELTA.read_bytes()).hexdigest()
    policy = build_policy_table().get(IMAGES)
    assert sorted(r.value for r in policy.roles) == ["ADMIN", "OPERATOR"]
    assert policy.requires_idempotency and IMAGES in SEPARATION_SENSITIVE_OPERATIONS


@pytest.mark.parametrize("kind", KINDS)
def test_an_images_digest_type_and_size_are_recorded(client, engine, ids, kind):
    prop, content = _flat(engine), _bytes(kind)
    answer = _ok(_send(client, prop, ids.ACC_OPERATOR, content,
                       observed_at="2026-12-01T10:00:00+01:00"), 201)
    [row] = _all(engine, """
        SELECT i.property_image_id::text, i.property_id::text, i.content_hash, i.media_type,
               i.byte_size, i.created_by_account_id AS by, e.kind::text AS kind,
               e.content_hash AS evidence_hash, e.captured_at, e.storage_ref, e.external_ref,
               e.observation_id
          FROM turab.property_images i JOIN turab.evidence_artifacts e USING (evidence_id)
         WHERE i.property_id = :p""", p=prop)
    digest = hashlib.sha256(content).hexdigest()
    assert {k: answer[k] for k in answer if k != "created_at"} == {
        "property_image_id": row["property_image_id"], "property_id": str(prop),
        "content_hash": digest, "media_type": kind, "byte_size": len(content)}
    assert (row["content_hash"], row["evidence_hash"], row["media_type"], row["byte_size"]) == (
        digest, digest, kind, len(content))
    assert (row["kind"], row["by"], row["captured_at"].isoformat()[:13]) == (
        "IMAGE_FILE", ids.ACC_OPERATOR, "2026-12-01T09")
    assert (row["storage_ref"], row["external_ref"], row["observation_id"]) == (None, None, None)


def test_the_image_itself_is_kept_nowhere(client, engine, ids):
    prop, content, key = _flat(engine), _bytes(), str(uuid.uuid4())
    before = _state(engine)
    _ok(_send(client, prop, ids.ACC_OPERATOR, content, key), 201)
    changed = _changed(before, _state(engine))
    assert changed == {"property_images", "evidence_artifacts", "audit_log",
                       "idempotency_records"}
    encoded = base64.b64encode(content).decode()
    for table in changed:
        kept = _all(engine, f"SELECT to_jsonb(t)::text AS row FROM turab.{table} t")
        assert not [r for r in kept if encoded[:24] in r["row"] or content[8:].hex() in r["row"]]


def test_both_rows_are_audited_with_the_person(client, engine, ids):
    prop = _flat(engine)
    image = _ok(_send(client, prop, ids.ACC_OPERATOR, _bytes()), 201)["property_image_id"]
    rows = _all(engine, """
        SELECT a.entity_table, a.actor_account_id AS who FROM turab.audit_log a
         WHERE a.action = 'INSERT' AND a.entity_id IN (
               SELECT property_image_id FROM turab.property_images WHERE property_image_id = :i
               UNION SELECT evidence_id FROM turab.property_images WHERE property_image_id = :i)
         ORDER BY 1""", i=image)
    assert [tuple(r.values()) for r in rows] == [
        ("evidence_artifacts", ids.ACC_OPERATOR), ("property_images", ids.ACC_OPERATOR)]


def test_the_same_image_again_answers_the_first_record(client, engine, ids):
    prop, content = _flat(engine), _bytes()
    first = _ok(_send(client, prop, ids.ACC_OPERATOR, content), 201)
    before = _state(engine)
    assert _ok(_send(client, prop, ids.ACC_ADMIN, content), 201) == first
    assert _changed(before, _state(engine)) == {"idempotency_records"}
    other = _ok(_send(client, _flat(engine), ids.ACC_OPERATOR, content), 201)
    assert other["property_image_id"] != first["property_image_id"]
    assert other["content_hash"] == first["content_hash"]


def test_a_key_replays_and_another_image_under_it_is_409(client, engine, ids):
    prop, content, key = _flat(engine), _bytes(), str(uuid.uuid4())
    first = _ok(_send(client, prop, ids.ACC_OPERATOR, content, key), 201)
    assert _ok(_send(client, prop, ids.ACC_OPERATOR, content, key), 201) == first
    assert _send(client, prop, ids.ACC_OPERATOR, _bytes(), key).status_code == 409


def test_two_people_at_once_leave_one_image_and_one_evidence(client, engine, ids):
    """The second is seen waiting before the first commits, so the outcome does
    not depend on how two threads happen to run."""
    prop, content, seen = _flat(engine), _bytes(), []

    def second():
        seen.append(_send(client, prop, ids.ACC_ADMIN, content))

    with Session(engine) as s:
        with s.begin():
            first = STORE.record(s, property_id=prop, observed_at=None,
                                 content_base64=base64.b64encode(content).decode(),
                                 created_by_account_id=ids.ACC_OPERATOR)
            thread = threading.Thread(target=second)
            thread.start()
            assert wait_for_blocked_backend(engine)
        thread.join(30)
    assert [_ok(r, 201) for r in seen] == [first]
    digest = hashlib.sha256(content).hexdigest()
    assert _one(engine, "SELECT count(*) FROM turab.evidence_artifacts "
                        "WHERE content_hash = :h", h=digest) == 1


def test_an_image_of_exactly_the_limit_is_taken_and_one_byte_more_is_not(client, engine, ids):
    prop = _flat(engine)
    assert _ok(_send(client, prop, ids.ACC_OPERATOR, _bytes(size=LIMIT)), 201)[
        "byte_size"] == LIMIT
    for size in (LIMIT + 1, LIMIT + 4):
        assert _problem(_send(client, prop, ids.ACC_OPERATOR, _bytes(size=size))) == (
            422, "VALIDATION_FAILED")


@pytest.mark.parametrize("content", [
    "", "not base64!", "iVBORw0KGgo",
    # a real image's base64 with a character that is none
    base64.b64encode(KINDS["image/png"] + b"\1" * 4).decode() + "\n",
    base64.b64encode(KINDS["image/png"] + b"\1" * 4).decode().replace("Gg", "G*g"),
    b"GIF89a" + b"\0" * 20, b"%PDF-1.7", b"<svg/>",
    b"RIFF\x00\x00\x00\x00WAVE", b"\xff\xd8", b"\x89PNG"])
def test_what_is_no_image_is_422_and_writes_nothing(client, engine, ids, content):
    prop, key = _flat(engine), str(uuid.uuid4())
    before = _state(engine)
    assert _problem(_send(client, prop, ids.ACC_OPERATOR, content, key)) == (
        422, "VALIDATION_FAILED")
    assert _state(engine) == before and _key_free(engine, key)


@pytest.mark.parametrize("more", [{"content_hash": "ab" * 32}, {"media_type": "image/png"},
                                  {"observed_at": "yesterday"},
                                  {"observed_at": "2026-12-01T10:00:00"}])
def test_a_body_out_of_shape_is_422(client, engine, ids, more):
    """The digest and the type are the server's: a client may not give them."""
    assert _problem(_send(client, _flat(engine), ids.ACC_OPERATOR, _bytes(), **more)) == (
        422, "VALIDATION_FAILED")


def test_who_may_not_and_what_is_not_there(client, engine, ids, sink):
    prop, before = _flat(engine), None
    before = _state(engine)
    assert _problem(_send(client, prop, None, _bytes())) == (401, "UNAUTHENTICATED")
    for account in (ids.ACC_AMINA, ids.ACC_REVIEWER):
        assert _problem(_send(client, prop, account, _bytes())) == (403, "ROLE_NOT_PERMITTED")
    sink.clear()
    unknown, key = uuid.uuid4(), str(uuid.uuid4())
    assert _problem(_send(client, unknown, ids.ACC_OPERATOR, _bytes(), key)) == (
        403, "OBJECT_NOT_AUTHORIZED")
    [denied] = _events(sink, IMAGES, "DENIED")
    assert (denied.reason_code, denied.resource_kind, denied.resource_id) == (
        "OBJECT_NOT_AUTHORIZED", "PROPERTY", unknown)
    assert _state(engine) == before and _key_free(engine, key)


def test_a_property_gone_after_the_check_is_answered_as_the_check_answers(client, ids,
                                                                          monkeypatch):
    from turab.auth.policy import ALLOW
    from turab.services.command import CommandService

    monkeypatch.setattr(CommandService, "authorize_property_exists", lambda self, *_: ALLOW)
    response = _send(client, uuid.uuid4(), ids.ACC_OPERATOR, _bytes())
    assert _problem(response) == (403, "OBJECT_NOT_AUTHORIZED")


def test_an_alias_is_409(client, engine, ids):
    alias, canonical = _flat(engine), _flat(engine)
    _make_alias(engine, ids, alias, canonical)
    assert _problem(_send(client, alias, ids.ACC_OPERATOR, _bytes())) == (
        409, "IDENTITY_ALIAS_NOT_CANONICAL")


def test_an_image_is_recorded_while_the_assistance_is_off(client, engine, ids, monkeypatch):
    monkeypatch.delenv("TURAB_AI_ASSISTANCE", raising=False)
    _ok(_send(client, _flat(engine), ids.ACC_OPERATOR, _bytes()), 201)


# ======================================================================================
# The identical-images signal (§8.2), and the default (CORRECTION-010)
# ======================================================================================

def _share(client, ids, props, count):
    for _ in range(count):
        content = _bytes()
        for prop in props:
            _ok(_send(client, prop, ids.ACC_OPERATOR, content), 201)


@pytest.mark.parametrize("common, own, signal", [
    (0, (0, 0), "UNKNOWN"), (0, (1, 0), "UNKNOWN"), (0, (1, 1), "NONE"), (1, (0, 0), "ONE"),
    (1, (3, 3), "ONE"), (2, (0, 0), "SEVERAL"), (3, (1, 0), "SEVERAL")])
def test_several_identical_images_are_strong_evidence_and_one_is_none(client, ids, pair, common,
                                                                      own, signal):
    a, b = pair("APARTMENT")
    _share(client, ids, (a, b), common)
    for prop, count in zip((a, b), own):
        _share(client, ids, (prop,), count)
    (candidate,) = _generate(client, ids, a)
    assert candidate["signals"].get("identical_images") == signal
    assert candidate["explanation"]["strong"] == (
        ["identical_images"] if signal == "SEVERAL" else [])
    assert candidate["explanation"]["contradictions"] == []
    assert candidate["review_status"] == "PENDING_REVIEW"  # §8.3: a person decides


def test_the_signal_names_no_digest_and_no_count(client, ids, pair):
    a, b = pair("APARTMENT")
    _share(client, ids, (a, b), 2)
    (candidate,) = _generate(client, ids, a)
    said = json.dumps([candidate["signals"], candidate["explanation"]])
    assert candidate["signals"].get("identical_images") == "SEVERAL"
    assert not [c for c in _digests(client, ids, a) if c[:8] in said] and ": 2" not in said


def _digests(client, ids, prop):
    engine = client.app.state.engine
    return [r["content_hash"] for r in _all(engine, "SELECT content_hash FROM "
            "turab.property_images WHERE property_id = :p", p=uuid.UUID(prop))]


def test_an_omitted_version_is_the_new_default(client, ids, pair):
    a, _ = pair("HOUSE_VILLA")
    (candidate,) = _generate(client, ids, a)
    assert candidate["algorithm_version"] == candidate["explanation"]["algorithm_version"] == V3
    assert set(candidate["signals"]) == set(V1_SIGNALS) | {
        "shared_verified_phone", "floors", "confirmed_floor_number", "identical_images"}


def test_the_first_version_by_name_answers_as_it_always_did(client, ids, pair):
    a, b = pair("HOUSE_VILLA")
    _share(client, ids, (a, b), 2)
    (candidate,) = _generate(client, ids, a, algorithm_version=V1)
    assert (candidate["algorithm_version"], candidate["signals"], candidate["explanation"]) == (
        V1, V1_SIGNALS, V1_EXPLANATION)
