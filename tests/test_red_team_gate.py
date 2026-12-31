"""The clauses of six red-team scenarios that no test asserted: D01, D03, E01,
E03, K04, K05.

Ref: `docs/handoff/07_QA_ACCEPTANCE/RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`;
`docs/gate/RELEASE_GATE_INVENTORY.md`, which found them missing. Everything
goes over HTTP. "Unchanged" compares whole rows, not chosen columns.
"""
from __future__ import annotations

import base64
import itertools
import re
import uuid
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "docs/api/openapi_effective_v0.2.3.yaml"
PATHS = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["paths"]


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    with TestClient(create_app(engine=app_engine), raise_server_exceptions=False) as c:
        yield c


# --- helpers ------------------------------------------------------------------------

def _headers(account, key=None, version=None):
    h = {"Authorization": f"Bearer {account}", "Idempotency-Key": key or str(uuid.uuid4())}
    return h if version is None else {**h, "If-Match-Version": str(version)}


def _post(client, account, path, body, status=(200, 201)):
    r = client.post(path, headers=_headers(account), json=body)
    assert r.status_code in status, (path, r.status_code, r.text)
    return r.json() if r.content else None


def _all(engine, sql, **p):
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), p).mappings()]


def _one(engine, sql, **p):
    with engine.begin() as conn:
        return conn.execute(text(sql), p).scalar_one()


def _row(engine, table, column, value):
    [row] = _all(engine, f"SELECT * FROM turab.{table} WHERE {column} = :v", v=value)
    return row


def _tables(engine):
    """Every table of the schema: its number of rows and a digest of them."""
    names = [r["t"] for r in _all(engine, "SELECT tablename AS t FROM pg_tables "
                                          "WHERE schemaname = 'turab' ORDER BY 1")]
    assert len(names) > 40, names
    return {t: tuple(_all(engine, f"""
        SELECT count(*) AS n, md5(coalesce(string_agg(x::text, '|' ORDER BY x::text), '')) AS d
          FROM turab."{t}" x""")[0].values()) for t in names}


def _location(engine):
    return str(_one(engine, """INSERT INTO turab.locations (code, canonical_ar, location_type)
                               VALUES (:c, 'موقع اختبار', 'AREA') RETURNING location_id""",
                    c=f"TEST-RTG-{uuid.uuid4().hex[:16]}"))


def _source(engine):
    return str(_one(engine, "INSERT INTO turab.sources (kind) VALUES ('OTHER') "
                            "RETURNING source_id"))


def _property(client, ids, location=None):
    body = {"property_type": "APARTMENT", "supply_mode": "PUBLIC",
            "management_mode": "ASSISTED", "claim_status": "UNCLAIMED"}
    if location is not None:
        body |= {"property_type": "LAND", "land_area_m2": 270, "canonical_location_id": location,
                 "local_location_detail": "قرب البئر القديمة"}
    return _post(client, ids.ACC_OPERATOR, "/properties", body)["property_id"]


def _offer(client, ids, prop, party=None, **over):
    return _post(client, ids.ACC_OPERATOR, f"/properties/{prop}/offers", {
        "party_id": str(party or ids.BRAHIM), "transaction_type": "SALE", **over})["offer_id"]


def _request(client, ids):
    return _post(client, ids.ACC_OPERATOR, "/requests", {
        "party_id": str(ids.AMINA), "transaction_intent": "BUY", "intent": "ACTIVE_SEARCH",
        "management_mode": "ASSISTED", "claim_status": "UNCLAIMED"})["request_id"]


def _candidate(client, ids, prop, **more):
    [candidate] = _post(client, ids.ACC_OPERATOR, "/identity/candidates/generate",
                        {"property_id": prop, **more})
    return candidate


# --- D01: each offer remains independent --------------------------------------------

def test_d01_a_change_to_one_offer_leaves_the_others_untouched(client, engine, ids):
    """The scenario's three offers. Each in turn is repriced, activated and
    reconfirmed; the other two rows, and the property's, stay as they were."""
    prop = _property(client, ids)
    offers = [_offer(client, ids, prop, ids.BRAHIM, asking_price_dzd=24_000_000),
              _offer(client, ids, prop, ids.AGENCY, asking_price_dzd=27_000_000),
              _offer(client, ids, prop, ids.BRAHIM, transaction_type="RENT",
                     asking_price_dzd=70_000)]

    def rows():
        return {o: _row(engine, "property_offers", "offer_id", o) for o in offers}

    assert [(r["transaction_type"], r["asking_price_dzd"]) for r in rows().values()] == [
        ("SALE", 24_000_000), ("SALE", 27_000_000), ("RENT", 70_000)]
    physical = _row(engine, "properties", "property_id", prop)
    for mine in offers:
        before = rows()
        r = client.patch(f"/offers/{mine}", json={"asking_price_dzd": 65_000},
                         headers=_headers(ids.ACC_OPERATOR, version=before[mine]["version"]))
        assert r.status_code == 200, r.text
        _post(client, ids.ACC_OPERATOR, f"/offers/{mine}/state", {"status": "ACTIVE"})
        _post(client, ids.ACC_OPERATOR, f"/offers/{mine}/reconfirm", {})
        after = rows()
        assert (after[mine]["asking_price_dzd"], after[mine]["status"]) == (65_000, "ACTIVE")
        assert after[mine]["commercial_terms_last_confirmed_at"] is not None
        assert {o: r for o, r in after.items() if o != mine} == {
            o: r for o, r in before.items() if o != mine}
    assert _row(engine, "properties", "property_id", prop) == physical


# --- D03: physical freshness and commercial freshness are two clocks -----------------

def test_d03_each_reconfirmation_moves_its_own_clock_only(client, engine, ids):
    """Both are confirmed in January. Then the property alone, then the offer
    alone, are confirmed later: the other's whole row does not move."""
    prop = _property(client, ids)
    offer = _offer(client, ids, prop, asking_price_dzd=24_000_000)

    def confirm_property(when):
        _post(client, ids.ACC_OPERATOR, f"/properties/{prop}/reconfirm",
              {"availability": "AVAILABLE", "confirmed_at": when})

    def confirm_offer(when):
        _post(client, ids.ACC_OPERATOR, f"/offers/{offer}/reconfirm", {"confirmed_at": when})

    def physical():
        return _row(engine, "properties", "property_id", prop)

    def commercial():
        return _row(engine, "property_offers", "offer_id", offer)

    def day(value):
        return value.date().isoformat()

    confirm_property("2026-01-10T12:00:00Z")
    confirm_offer("2026-01-11T12:00:00Z")

    before = commercial()
    assert day(before["commercial_terms_last_confirmed_at"]) == "2026-01-11"
    confirm_property("2026-02-10T12:00:00Z")
    assert day(physical()["availability_last_confirmed_at"]) == "2026-02-10"
    assert commercial() == before, "the property's reconfirmation refreshed the offer"

    before = physical()
    confirm_offer("2026-03-10T12:00:00Z")
    assert day(commercial()["commercial_terms_last_confirmed_at"]) == "2026-03-10"
    assert physical() == before, "the offer's reconfirmation refreshed the property"


# --- E01: confirmed same is non-destructive, sources included ------------------------

def test_e01_confirming_same_keeps_every_source_offer_and_claim_as_it_was(client, engine, ids):
    """Two records, each with an offer linked to its own source and a claim that
    cites it. The confirmation writes the alias and changes no row of these."""
    location = _location(engine)
    canonical, alias = _property(client, ids, location), _property(client, ids, location)
    for prop in (canonical, alias):
        source = _source(engine)
        offer = _offer(client, ids, prop)
        _post(client, ids.ACC_OPERATOR, f"/offers/{offer}/sources",
              {"source_id": source, "is_primary": True}, status=(204,))
        _post(client, ids.ACC_OPERATOR, "/claims", {
            "subject": {"type": "PROPERTY", "id": prop}, "attribute_code": "DOCUMENT_TYPE",
            "claimed_value": "LAND_BOOK", "asserted_by_party_id": str(ids.BRAHIM),
            "source_id": source})
    kept = ("sources", "property_offer_sources", "property_offers", "claims", "observations",
            "resolved_values", "properties")
    candidate = _candidate(client, ids, canonical)["identity_candidate_id"]
    before = _tables(engine)
    _post(client, ids.ACC_REVIEWER, f"/identity/candidates/{candidate}/review",
          {"decision": "CONFIRMED_SAME", "canonical_property_id": canonical})
    after = _tables(engine)
    assert {t: after[t] for t in kept} == {t: before[t] for t in kept}
    links = _all(engine, """SELECT count(DISTINCT s.source_id) AS n
                              FROM turab.property_offer_sources s
                              JOIN turab.property_offers o USING (offer_id)
                             WHERE o.property_id IN (:a, :b)""", a=canonical, b=alias)
    assert links == [{"n": 2}]
    mapping = _row(engine, "property_identity_aliases", "source_identity_candidate_id", candidate)
    assert (str(mapping["alias_property_id"]), str(mapping["canonical_property_id"])) == (
        alias, canonical)


# --- E03: similar units that share images are still two properties -------------------

def test_e03_units_that_share_images_confirmed_distinct_get_no_alias(client, engine, ids):
    """The scenario's own pair: the same specs AND the same picture. The shared
    picture is reported to the reviewer, whose DISTINCT decision stands."""
    location = _location(engine)
    first, second = _property(client, ids, location), _property(client, ids, location)
    picture = base64.b64encode(b"\x89PNG\r\n\x1a\n" + uuid.uuid4().bytes).decode()
    for prop in (first, second):
        _post(client, ids.ACC_OPERATOR, f"/properties/{prop}/images",
              {"content_base64": picture})
    candidate = _candidate(client, ids, first)
    assert candidate["signals"]["identical_images"] == "ONE"
    reason = "SIMILAR_UNITS_SAME_DEVELOPMENT_NOT_SAME_PROPERTY"
    reviewed = _post(client, ids.ACC_REVIEWER,
                     f"/identity/candidates/{candidate['identity_candidate_id']}/review",
                     {"decision": "CONFIRMED_DISTINCT", "reason_code": reason})
    assert reviewed["review_reason_code"] == reason
    assert _all(engine, """SELECT 1 FROM turab.property_identity_aliases
                            WHERE alias_property_id IN (:a, :b)
                               OR canonical_property_id IN (:a, :b)""", a=first, b=second) == []


# --- K04: typed PATCH ----------------------------------------------------------------

PATCHES = {"/parties/{party_id}": ("parties", "party_id"),
           "/requests/{request_id}": ("requests", "request_id"),
           "/properties/{property_id}": ("properties", "property_id"),
           "/offers/{offer_id}": ("property_offers", "offer_id")}
#: The scenario's four fields, each with a value its own column would accept,
#: and one that exists nowhere.
FORBIDDEN = {"status": "ACTIVE", "consent_id": str(uuid.uuid4()), "claim_status": "CLAIMED",
             "permission_scope": "SUMMARY_ONLY", "field_that_does_not_exist": 1}
ACCEPTED = {"/parties/{party_id}": {"notes": "k04"},
            "/requests/{request_id}": {"budget_max_dzd": 30_000_000},
            "/properties/{property_id}": {"land_area_m2": 301},
            "/offers/{offer_id}": {"asking_price_dzd": 24_000_001}}


def test_k04_the_contract_has_no_other_patch():
    assert {p for p, item in PATHS.items() if "patch" in item} == set(PATCHES)


@pytest.mark.parametrize("path", PATCHES)
@pytest.mark.parametrize("field", FORBIDDEN)
def test_k04_a_generic_patch_refuses_the_field_and_changes_nothing(client, engine, ids, path,
                                                                    field):
    """Alone, and beside a field the PATCH accepts: a refusal of the whole body,
    not a silent drop of the forbidden part. Then the accepted field alone goes
    through, so the refusal was the forbidden field's."""
    table, column = PATCHES[path]
    make = {"parties": lambda: _post(client, ids.ACC_OPERATOR, "/parties",
                                     {"kind": "PERSON", "display_name": "k04"})["party_id"],
            "requests": lambda: _request(client, ids),
            "properties": lambda: _property(client, ids),
            "property_offers": lambda: _offer(client, ids, _property(client, ids))}
    target = make[table]()
    url = path.replace("{" + column + "}", target)
    before = _row(engine, table, column, target)

    def patch(body):
        return client.patch(url, json=body, headers=_headers(ids.ACC_OPERATOR,
                                                             version=before["version"]))

    for body in ({field: FORBIDDEN[field]}, {**ACCEPTED[path], field: FORBIDDEN[field]}):
        r = patch(body)
        assert (r.status_code, r.json().get("code")) == (422, "VALIDATION_FAILED"), r.text
        assert _row(engine, table, column, target) == before
    assert patch(ACCEPTED[path]).status_code == 200


# --- K05: every keyed operation -------------------------------------------------------

#: The keyed operations whose replay and conflict other tests already show over
#: HTTP, with the test (or the two) that shows them.
SHOWN_ELSEWHERE = {
    "/parties": "test_slice1_http::test_same_key_same_payload_replays "
                "test_slice1_http::test_same_key_different_payload_is_409",
    "/external-leads/{lead_id}/convert":
        "test_slice8_step3::test_a_replay_answers_the_first_conversion_and_writes_nothing_more "
        "test_slice8_step3::test_a_key_reused_with_a_number_and_then_its_string_is_a_conflict",
    "/requests": "test_slice8_step6::test_pinned_a_key_replays_its_body_and_refuses_another",
    "/requests/{request_id}/criteria":
        "test_slice8_step7::test_pinned_a_key_replays_its_body_and_refuses_another",
    "/properties/{property_id}/offers":
        "test_slice8_step6::test_pinned_a_key_replays_its_body_and_refuses_another",
    "/interests": "test_slice8_step4::test_the_same_key_replays_the_first_result "
                  "test_slice8_step4::test_the_same_key_with_another_body_is_a_conflict",
    "/interests/{interest_id}/convert-to-request":
        "test_c02_interest_conversion::test_the_key_replays_and_refuses_another_body",
    "/requests/{request_id}/matching/run":
        "test_slice4_step7::test_an_identical_call_replays_and_writes_nothing_more "
        "test_slice4_step7::test_an_undeclared_field_is_part_of_the_body_for_idempotency",
    "/matches/{match_id}/review":
        "test_slice5_step6::test_k05_each_slice_5_post_replays_and_a_changed_body_is_409",
    "/opportunities/{opportunity_id}/share":
        "test_slice5_step6::test_k05_each_slice_5_post_replays_and_a_changed_body_is_409",
    "/opportunities/{opportunity_id}/revalidate":
        "test_slice5_step6::test_k05_each_slice_5_post_replays_and_a_changed_body_is_409",
    "/opportunities/{opportunity_id}/close":
        "test_slice5_step6::test_k05_each_slice_5_post_replays_and_a_changed_body_is_409",
    "/tasks/{task_id}/complete":
        "test_slice6_step2::test_k05_a_replay_returns_the_first_response_and_writes_nothing",
    "/opportunities/{opportunity_id}/responses":
        "test_slice10_step1::test_a_retry_writes_once_and_another_body_conflicts",
    "/communication/threads":
        "test_slice7_step5::"
        "test_k05_the_thread_command_replays_and_refuses_another_body_on_its_key",
    "/communication/threads/{thread_id}/messages":
        "test_slice7_step5::"
        "test_k05_the_message_command_replays_and_refuses_another_body_on_its_key",
    "/external-leads/{lead_id}/contact-attempts":
        "test_slice8_step2::test_an_attempt_replays_with_its_key_and_conflicts_with_another_body",
    "/external-leads/{lead_id}/status": "test_slice8_step2::test_a_move_replays_with_its_key",
    "/properties/{property_id}/images":
        "test_slice9_step5::test_a_key_replays_and_another_image_under_it_is_409",
    "/observations/{observation_id}/ai-proposals":
        "test_slice9_step2::test_propose_again_writes_no_second_row_and_a_key_replays",
}

_phone = itertools.count(770_410_001)


def _consent(client, ids, party, scope="ASSISTED_ENTRY"):
    return _post(client, ids.ACC_OPERATOR, f"/parties/{party}/consents", {
        "scope": scope, "channel": "PHONE_CONFIRMED", "consent_version": "v1",
        "granted_at": "2026-01-01T00:00:00Z"})["consent_id"]


def _claim_body(ids, prop, value=4):
    return {"subject": {"type": "PROPERTY", "id": prop}, "attribute_code": "ROOMS",
            "claimed_value": value, "asserted_by_party_id": str(ids.BRAHIM)}


def _new_party(client, ids):
    return _post(client, ids.ACC_OPERATOR, "/parties",
                 {"kind": "PERSON", "display_name": "k05"})["party_id"]


def _grant_case(c, e, ids):
    body = {"scope": "ASSISTED_ENTRY", "channel": "WEB", "consent_version": "v1",
            "granted_at": "2026-01-01T00:00:00Z"}
    return {"party_id": _new_party(c, ids)}, body, {**body, "consent_version": "v2"}


def _phone_case(c, e, ids):
    return ({"party_id": _new_party(c, ids)}, {"phone_e164": f"+213{next(_phone)}"},
            {"phone_e164": f"+213{next(_phone)}"})


def _binding_case(c, e, ids):
    body = {"consent_id": _consent(c, ids, ids.AMINA), "purpose": "ASSISTED_ENTRY",
            "resource_type": "REQUEST", "resource_id": _request(c, ids)}
    return {}, body, {**body, "resource_id": _request(c, ids)}


def _relation(c, ids):
    prop = _property(c, ids)
    made = _post(c, ids.ACC_OPERATOR, f"/properties/{prop}/relations",
                 {"party_id": str(ids.BRAHIM), "relation_code": "OWNER_DECLARED"})
    return {"property_id": prop, "relation_id": made["party_property_relation_id"]}


def _relation_case(c, e, ids):
    body = {"party_id": str(ids.BRAHIM), "relation_code": "OWNER_DECLARED"}
    return {"property_id": _property(c, ids)}, body, {**body, "party_id": str(ids.AGENCY)}


def _decision_case(c, e, ids):
    from tests.test_slice9_step2 import _propose

    made, found = _propose(c, e, ids)
    return ({"proposal_id": str(found["PRICE"]["proposal_id"])},
            {"decision": "REJECTED", "reason_code": "AI_NOT_IN_SOURCE"}, {"decision": "APPROVED"})


def _identity_case(c, e, ids):
    location = _location(e)
    first, _ = _property(c, ids, location), _property(c, ids, location)
    reason = "SIMILAR_UNITS_SAME_DEVELOPMENT_NOT_SAME_PROPERTY"
    return ({"candidate_id": _candidate(c, ids, first)["identity_candidate_id"]},
            {"decision": "CONFIRMED_DISTINCT", "reason_code": reason},
            {"decision": "CONFIRMED_SAME", "canonical_property_id": first})


def _generate_case(c, e, ids):
    location = _location(e)
    first, second = _property(c, ids, location), _property(c, ids, location)
    return {}, {"property_id": first}, {"property_id": second}


def _new_property_body(kind):
    return {"property_type": kind, "supply_mode": "PUBLIC", "management_mode": "ASSISTED",
            "claim_status": "UNCLAIMED"}


def _willingness_case(c, e, ids):
    prop = _post(c, ids.ACC_OPERATOR, "/properties", {
        **_new_property_body("LAND"), "supply_mode": "POTENTIAL"})["property_id"]
    _post(c, ids.ACC_OPERATOR, f"/properties/{prop}/relations",
          {"party_id": str(ids.BRAHIM), "relation_code": "OWNER_DECLARED"})
    said = {"party_id": str(ids.BRAHIM), "transaction_type": "SALE"}
    return ({"property_id": prop}, {**said, "stance": "WILLING"},
            {**said, "stance": "NOT_WILLING"})


#: Operation -> a function giving (its path's ids, a body it accepts, another
#: body it would accept for the same object).
CASES = {
    "/parties/{party_id}/consents": _grant_case,
    "/parties/{party_id}/contact-points/phone": _phone_case,
    "/consents/bindings": _binding_case,
    "/consents/{consent_id}/revoke": lambda c, e, ids: (
        {"consent_id": _consent(c, ids, ids.BRAHIM)}, {"reason": "k05"}, {"reason": "other"}),
    "/external-leads": lambda c, e, ids: (
        {}, {"lead_kind": "REQUEST", "source": {"kind": "OTHER"}},
        {"lead_kind": "PROPERTY", "source": {"kind": "OTHER"}}),
    "/requests/{request_id}/state": lambda c, e, ids: (
        {"request_id": _request(c, ids)}, {"target_status": "CONTACTED"},
        {"target_status": "CONTACTED", "note": "other"}),
    "/requests/{request_id}/market-statement": lambda c, e, ids: (
        {"request_id": _request(c, ids)}, {"searching_since": "NOT_SAID"},
        {"searching_since": "1_TO_3_MONTHS"}),
    "/requests/{request_id}/reconfirm": lambda c, e, ids: (
        {"request_id": _request(c, ids)}, {"notes": "k05"}, {"notes": "other"}),
    "/properties": lambda c, e, ids: (
        {}, _new_property_body("APARTMENT"), _new_property_body("LAND")),
    "/properties/{property_id}/reconfirm": lambda c, e, ids: (
        {"property_id": _property(c, ids)}, {"availability": "AVAILABLE"},
        {"availability": "UNAVAILABLE"}),
    "/properties/{property_id}/relations": _relation_case,
    "/properties/{property_id}/relations/{relation_id}/end": lambda c, e, ids: (
        _relation(c, ids), {}, {"reason_code": "OTHER"}),
    "/properties/{property_id}/willingness-statements": _willingness_case,
    "/offers/{offer_id}/state": lambda c, e, ids: (
        {"offer_id": _offer(c, ids, _property(c, ids))}, {"status": "ACTIVE"},
        {"status": "WITHDRAWN"}),
    "/offers/{offer_id}/sources": lambda c, e, ids: (
        {"offer_id": _offer(c, ids, _property(c, ids))}, {"source_id": _source(e)},
        {"source_id": _source(e)}),
    "/offers/{offer_id}/reconfirm": lambda c, e, ids: (
        {"offer_id": _offer(c, ids, _property(c, ids))}, {"notes": "k05"}, {"notes": "other"}),
    "/observations": lambda c, e, ids: (
        {}, {"kind": "CALL_NOTE", "party_id": str(ids.BRAHIM), "raw_text": "k05"},
        {"kind": "CALL_NOTE", "party_id": str(ids.BRAHIM), "raw_text": "other"}),
    "/claims": lambda c, e, ids: (lambda prop: (
        {}, _claim_body(ids, prop), _claim_body(ids, prop, 5)))(_property(c, ids)),
    "/claims/{claim_id}/verification-events": lambda c, e, ids: (
        {"claim_id": _post(c, ids.ACC_OPERATOR, "/claims",
                           _claim_body(ids, _property(c, ids)))["claim_id"]},
        {"level": "DOCUMENT_SEEN", "outcome": "CONFIRMED"},
        {"level": "DOCUMENT_SEEN", "outcome": "INCONCLUSIVE"}),
    "/resolutions": lambda c, e, ids: (lambda subject: (
        {}, {"subject": subject, "attribute_code": "ROOMS", "resolved_value": 4},
        {"subject": subject, "attribute_code": "ROOMS", "resolved_value": 5}))(
            {"type": "PROPERTY", "id": _property(c, ids)}),
    "/identity/candidates/generate": _generate_case,
    "/identity/candidates/{candidate_id}/review": _identity_case,
    "/records/claim": lambda c, e, ids: (lambda body: (
        {}, {**body, "resource_id": _request(c, ids)},
        {**body, "resource_id": _request(c, ids)}))(
            {"resource_type": "REQUEST", "verification_contact_point_id": str(ids.CP_AMINA)}),
    "/ai-proposals/{proposal_id}/decision": _decision_case,
}
REVIEWERS = {"/identity/candidates/{candidate_id}/review",
             "/claims/{claim_id}/verification-events"}


def _keyed():
    def is_key(parameter):
        return (parameter.get("$ref", "").endswith("/IdempotencyKey")
                or parameter.get("name") == "Idempotency-Key")

    return {path for path, item in PATHS.items() for method, operation in item.items()
            if method in ("post", "put", "patch", "delete")
            and any(is_key(p) for p in operation.get("parameters", []))}


def test_k05_no_keyed_operation_is_left_out():
    """A keyed operation added to the contract fails here until it is shown."""
    assert len(_keyed()) == 44
    assert set(CASES) | set(SHOWN_ELSEWHERE) == _keyed()
    assert not set(CASES) & set(SHOWN_ELSEWHERE)
    for cited in SHOWN_ELSEWHERE.values():
        for one in cited.split():
            file, name = one.split("::")
            source = (ROOT / "tests" / f"{file}.py").read_text(encoding="utf-8")
            assert re.search(rf"^def {name}\(", source, re.M), one


@pytest.mark.parametrize("path", CASES)
def test_k05_the_key_replays_its_body_and_refuses_another(client, engine, ids, monkeypatch,
                                                          path):
    """The first call changes the database. The same key and body give the same
    answer and change no row of any table; the same key and another body give
    409 IDEMPOTENCY_KEY_CONFLICT and change no row either."""
    monkeypatch.setenv("TURAB_AI_ASSISTANCE", "on")
    parts, body, other = CASES[path](client, engine, ids)
    url = path.format(**parts)
    account = (ids.ACC_AMINA if path == "/records/claim"
               else ids.ACC_REVIEWER if path in REVIEWERS else ids.ACC_OPERATOR)
    headers = _headers(account)
    untouched = _tables(engine)
    first = client.post(url, headers=headers, json=body)
    assert first.status_code in (200, 201, 204), first.text
    before = _tables(engine)
    assert before != untouched
    again = client.post(url, headers=headers, json=body)
    assert (again.status_code, again.content and again.json()) == (
        first.status_code, first.content and first.json())
    assert _tables(engine) == before, "a replay writes nothing"
    changed = client.post(url, headers=headers, json=other)
    assert (changed.status_code, changed.json().get("code")) == (
        409, "IDEMPOTENCY_KEY_CONFLICT"), changed.text
    assert _tables(engine) == before, "a conflict writes nothing"
