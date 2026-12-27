"""Slice 9 step 3: identity signals, version rules-0.3.0.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.4; Developer Reference Spec v0.1 §8.2 (a
trusted phone is strong, the number of floors medium, a different CONFIRMED
floor a contradiction), §8.3 (no automatic merge); `services/identity.py`.

The new version is asked for by name. The default stays rules-0.1.0, and what
it answers does not change: `test_the_default_*` hold it to recorded objects.
"""
from __future__ import annotations

import json
import uuid

import pytest
from fastapi.testclient import TestClient

from tests.test_slice3_identity import (_all, _generate, _h, _location, _one, _property,
                                        _review, _run)
from turab.auth.audit import AccessAuditor, RecordingAuditSink

V1, V3 = "rules-0.1.0", "rules-0.3.0"
#: What rules-0.1.0 has answered since Slice 3 for two alike properties.
V1_SIGNALS = {
    "blocking": {"same_property_type": True, "same_canonical_location": True},
    "land_area": "CLOSE", "built_area": "BOTH_UNKNOWN", "shared_offer_party": False,
    "local_location_detail": "EQUAL"}
V1_EXPLANATION = {
    "algorithm_version": V1, "strong": [], "contradictions": [],
    "medium": ["land_area_close", "local_location_detail_equal", "same_canonical_location"],
    "note": "signals propose; a reviewer decides (Developer Spec §8.3)"}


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


@pytest.fixture
def pair(client, ids, engine):
    """A function making two alike properties of one type in a place of their own."""
    def make(ptype):
        loc = _location(engine)
        return [_property(client, ids, loc, ptype=ptype) for _ in range(2)]
    return make


def _v3(client, ids, pid):
    r = client.post("/identity/candidates/generate", headers=_h(ids.ACC_OPERATOR),
                    json={"property_id": pid, "algorithm_version": V3})
    assert r.status_code == 201, r.text
    (candidate,) = r.json()
    return candidate


def _party(engine):
    return _one(engine, "INSERT INTO turab.parties (kind, display_name) "
                        "VALUES ('PERSON', 'طرف اختبار') RETURNING party_id")


def _phone(engine, *parties, control="VERIFIED_CONTROL", kind="PHONE"):
    value = (f"+2136{uuid.uuid4().int % 10**8:08d}" if kind == "PHONE"
             else f"{uuid.uuid4().hex}@example.test")
    point = _one(engine, """INSERT INTO turab.contact_points (kind, normalized_value,
                                   control_status, control_verified_at)
                            VALUES (CAST(:k AS turab.contact_point_kind), :v,
                                    CAST(:c AS turab.contact_control_status), now())
                            RETURNING contact_point_id""", k=kind, v=value, c=control)
    for party in parties:
        _run(engine, "INSERT INTO turab.party_contact_points (party_id, contact_point_id) "
                     "VALUES (:p, :c)", p=party, c=point)
    return value


def _offer(client, ids, prop, party):
    r = client.post(f"/properties/{prop}/offers", headers=_h(ids.ACC_OPERATOR),
                    json={"party_id": str(party), "transaction_type": "SALE"})
    assert r.status_code == 201, r.text


def _known(client, ids, prop, code, value, *, level="DETAILS_MATCHED",
           outcome="CONFIRMED", claimed=None, cite=True):
    """A claim, a verification of it (unless `level` is None), and the
    resolution citing it (unless not `cite`)."""
    subject = {"type": "PROPERTY", "id": prop}
    r = client.post("/claims", headers=_h(ids.ACC_OPERATOR), json={
        "subject": subject, "attribute_code": code, "asserted_by_party_id": str(ids.BRAHIM),
        "claimed_value": value if claimed is None else claimed})
    assert r.status_code == 201, r.text
    claim = r.json()["claim_id"]
    if level is not None:
        v = client.post(f"/claims/{claim}/verification-events", headers=_h(ids.ACC_REVIEWER),
                        json={"level": level, "outcome": outcome})
        assert v.status_code == 201, v.text
    r = client.post("/resolutions", headers=_h(ids.ACC_OPERATOR), json={
        "subject": subject, "attribute_code": code, "resolved_value": value,
        **({"source_claim_id": claim} if cite else {})})
    assert r.status_code == 201, r.text
    return claim


# ======================================================================================
# The first version does not change
# ======================================================================================

def test_the_first_version_answers_as_before_whatever_the_new_one_would_see(
        client, engine, ids, pair):
    a, b = pair("HOUSE_VILLA")
    one, other = _party(engine), _party(engine)
    _phone(engine, one, other)
    _offer(client, ids, a, one)
    _offer(client, ids, b, other)
    for prop in (a, b):
        _known(client, ids, prop, "FLOORS", 2)
    (candidate,) = _generate(client, ids, a, algorithm_version=V1)
    assert candidate["algorithm_version"] == V1
    # As stored: the same keys, the same bytes once ordered.
    assert json.dumps(candidate["signals"], sort_keys=True) == json.dumps(
        V1_SIGNALS, sort_keys=True)
    assert json.dumps(candidate["explanation"], sort_keys=True) == json.dumps(
        V1_EXPLANATION, sort_keys=True)


@pytest.mark.parametrize("version", ["rules-0.2.0", "rules-0.3", "RULES-0.3.0", ""])
def test_a_version_we_do_not_run_is_refused_and_the_two_we_run_are_named(
        client, ids, pair, version):
    a, _ = pair("LAND")
    r = client.post("/identity/candidates/generate", headers=_h(ids.ACC_OPERATOR),
                    json={"property_id": a, "algorithm_version": version})
    assert r.status_code == 422 and r.json()["code"] == "VALIDATION_FAILED", r.text
    assert V1 in r.json()["detail"] and V3 in r.json()["detail"], r.text


# ======================================================================================
# The new version adds to the old
# ======================================================================================

def test_v3_holds_every_signal_of_v1_and_names_itself(client, ids, pair):
    a, _ = pair("LAND")
    candidate = _v3(client, ids, a)
    assert candidate["algorithm_version"] == V3
    assert candidate["signals"] == {
        **V1_SIGNALS, "shared_verified_phone": False, "floors": "BOTH_UNKNOWN",
        "confirmed_floor_number": "BOTH_UNKNOWN", "identical_images": "UNKNOWN"}
    assert candidate["explanation"] == {**V1_EXPLANATION, "algorithm_version": V3}


def test_a_pair_already_proposed_keeps_its_row(client, engine, ids, pair):
    a, _ = pair("LAND")
    (first,) = _generate(client, ids, a, algorithm_version=V1)
    assert _v3(client, ids, a) == first and first["algorithm_version"] == V1


def test_v3_proposes_and_a_reviewer_still_decides(client, engine, ids, pair):
    a, b = pair("HOUSE_VILLA")
    party = _party(engine)
    for prop in (a, b):
        _offer(client, ids, prop, party)
        _known(client, ids, prop, "FLOORS", 2)
    candidate = _v3(client, ids, a)
    assert candidate["review_status"] == "PENDING_REVIEW"
    assert _all(engine, "SELECT 1 FROM turab.property_identity_aliases "
                        "WHERE alias_property_id = ANY(CAST(:p AS uuid[]))", p=[a, b]) == []
    done = _review(client, ids, candidate["identity_candidate_id"],
                   decision="CONFIRMED_DISTINCT")
    assert done.status_code == 200, done.text


# --- a shared phone -----------------------------------------------------------------

def _two_offerers(client, engine, ids, pair):
    a, b = pair("LAND")
    one, other = _party(engine), _party(engine)
    _offer(client, ids, a, one)
    _offer(client, ids, b, other)
    return a, one, other


def test_a_verified_phone_shared_by_two_offerers_is_strong(client, engine, ids,
                                                           pair):
    a, one, other = _two_offerers(client, engine, ids, pair)
    number = _phone(engine, one, other)
    candidate = _v3(client, ids, a)
    assert candidate["signals"]["shared_verified_phone"] is True
    assert candidate["signals"]["shared_offer_party"] is False
    assert candidate["explanation"]["strong"] == ["shared_verified_phone"]
    assert candidate["explanation"]["contradictions"] == []
    # The signal is named; the number and the parties are not.
    said = json.dumps(candidate, ensure_ascii=False)
    assert number not in said and number[4:] not in said
    assert str(one) not in said and str(other) not in said


@pytest.mark.parametrize("case", ["unverified", "an e-mail", "two phones",
                                  "a party without an offer"])
def test_what_is_not_a_shared_verified_phone(client, engine, ids, pair, case):
    a, one, other = _two_offerers(client, engine, ids, pair)
    if case == "unverified":
        _phone(engine, one, other, control="UNVERIFIED")
    elif case == "an e-mail":
        _phone(engine, one, other, kind="EMAIL")
    elif case == "two phones":
        _phone(engine, one)
        _phone(engine, other)
    else:  # on both sides: the pair is read least id first
        _phone(engine, one, _party(engine))
        _phone(engine, other, _party(engine))
    candidate = _v3(client, ids, a)
    assert candidate["signals"]["shared_verified_phone"] is False
    assert candidate["explanation"]["strong"] == []


def test_one_party_offering_both_is_one_strong_signal_not_two(client, engine, ids,
                                                              pair):
    """Its phone is the same because it is the same party: nothing more is known."""
    a, b = pair("LAND")
    party = _party(engine)
    _phone(engine, party)
    for prop in (a, b):
        _offer(client, ids, prop, party)
    candidate = _v3(client, ids, a)
    assert candidate["signals"]["shared_verified_phone"] is False
    assert candidate["explanation"]["strong"] == ["shared_offer_party"]


# --- the number of floors -----------------------------------------------------------

@pytest.mark.parametrize("one, other, expected", [
    (2, 2, "EQUAL"), (2, 2.0, "EQUAL"), (2, 3, "DIFFERENT"), (2, None, "ONE_UNKNOWN"),
    (None, 2, "ONE_UNKNOWN")])
def test_the_same_number_of_floors_is_medium_and_another_is_no_contradiction(
        client, ids, pair, one, other, expected):
    a, b = pair("BUILDING")
    for prop, value in ((a, one), (b, other)):
        if value is not None:
            _known(client, ids, prop, "FLOORS", value, level=None, cite=False)
    candidate = _v3(client, ids, a)
    assert candidate["signals"]["floors"] == expected
    assert ("floors_equal" in candidate["explanation"]["medium"]) == (expected == "EQUAL")
    assert candidate["explanation"]["medium"] == sorted(candidate["explanation"]["medium"])
    assert candidate["explanation"]["contradictions"] == []


def test_a_number_of_floors_since_replaced_is_not_read(client, ids, pair):
    a, b = pair("BUILDING")
    for prop, value in ((a, 2), (b, 2), (b, 5)):
        _known(client, ids, prop, "FLOORS", value)
    assert _v3(client, ids, a)["signals"]["floors"] == "DIFFERENT"


# --- the floor ----------------------------------------------------------------------

@pytest.mark.parametrize("level", ["DETAILS_MATCHED", "PROFESSIONAL_CHECK"])
def test_two_confirmed_floors_that_differ_are_a_contradiction(client, ids, pair,
                                                              level):
    a, b = pair("APARTMENT")
    _known(client, ids, a, "FLOOR_NUMBER", 1)
    _known(client, ids, b, "FLOOR_NUMBER", 4, level=level)
    candidate = _v3(client, ids, a)
    assert candidate["signals"]["confirmed_floor_number"] == "DIFFERENT"
    assert candidate["explanation"]["contradictions"] == ["floor_number_contradiction"]
    assert candidate["review_status"] == "PENDING_REVIEW", "a contradiction decides nothing"


def test_two_confirmed_floors_alike_are_no_contradiction_and_no_new_reason(
        client, ids, pair):
    """Many flats share a floor number: §8.2 does not count it as evidence."""
    a, b = pair("APARTMENT")
    for prop in (a, b):
        _known(client, ids, prop, "FLOOR_NUMBER", 3)
    candidate = _v3(client, ids, a)
    assert candidate["signals"]["confirmed_floor_number"] == "EQUAL"
    assert candidate["explanation"] == {**V1_EXPLANATION, "algorithm_version": V3}


@pytest.mark.parametrize("how", [
    {"level": None}, {"level": "DOCUMENT_SEEN"}, {"outcome": "NOT_CONFIRMED"},
    {"cite": False}, {"claimed": 1}], ids=str)
def test_a_floor_not_confirmed_gives_no_contradiction(client, ids, pair, how):
    """`claimed`: the confirmed claim says 1 and the value resolved from it says
    4, so nobody confirmed the 4."""
    a, b = pair("APARTMENT")
    _known(client, ids, a, "FLOOR_NUMBER", 1)
    _known(client, ids, b, "FLOOR_NUMBER", 4, **how)
    candidate = _v3(client, ids, a)
    assert candidate["signals"]["confirmed_floor_number"] == "ONE_UNKNOWN"
    assert candidate["explanation"]["contradictions"] == []


def test_a_confirmed_floor_later_found_in_conflict_is_not_confirmed(client, ids,
                                                                    pair):
    a, b = pair("APARTMENT")
    _known(client, ids, a, "FLOOR_NUMBER", 1)
    claim = _known(client, ids, b, "FLOOR_NUMBER", 4)
    r = client.post(f"/claims/{claim}/verification-events", headers=_h(ids.ACC_REVIEWER),
                    json={"level": "DETAILS_MATCHED", "outcome": "CONFLICT_FOUND"})
    assert r.status_code == 201, r.text
    assert _v3(client, ids, a)["signals"]["confirmed_floor_number"] == "ONE_UNKNOWN"
