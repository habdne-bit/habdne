"""Red-team D05, step 2: a POTENTIAL property evaluated on its owner's recorded willingness.

"Potential property may be evaluated without offer id only if structured willingness/commercial
context exists and re-confirmation/permission gates behave according to policy."

Ref: `docs/gate/D05_PLAN.md` §4, QD-3 (a), QD-5 (a), QD-6 (a). Red-team G03: a criterion is
explainable against the exact offer "or potential commercial snapshot".

HTTP tests commit to the shared test database: each builds its own request, property and
parties, and every run is narrowed to that property.
"""
from __future__ import annotations

import inspect
import itertools
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.test_d05_willingness import _related, _say
from tests.test_slice4_step3 import _alias
from tests.test_slice4_step7 import (_all, _criterion, _exec, _offer, _ok, _one, _request,
                                     _run)
from tests.test_slice4_step7 import _property as _public_property
from tests.test_slice4_step8 import _registry_of, _rows
from tests.test_slice8_step2 import _party
from turab.auth.audit import AccessAuditor, RecordingAuditSink
from turab.matching import (candidates, canonical, criteria, diagnostic, diagnostic_rules,
                            eligibility, explain, gates, reconstruct, registry_history, rules,
                            snapshots)
from turab.matching.candidates import Exclusion
from turab.services import diagnostic_replay, discovery, matching_run

#: A figure that stands nowhere by chance.
FIGURE = 27_777_777
ABOVE = 35_777_777
#: What this change registers, beside what each replaces.
NEW = {"criterion.transaction_intent", "criterion.budget_max_sale", "freshness.gate",
       "permission.gate", "action.next", "diagnostic.actions", "diagnostic.relaxation"}


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(RecordingAuditSink()))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


# --- helpers ----------------------------------------------------------------------------------

def _ago(**delta):
    return (datetime.now(UTC) - timedelta(**delta)).isoformat()


def _consent(engine, party, prop, *, state="CURRENT", purpose="PRIVATE_MATCHING_ONLY"):
    """The party's grant, bound to the property."""
    grant = _one(engine, """
        INSERT INTO turab.consent_grants (party_id, scope, channel, consent_version, granted_at)
        VALUES (:party, CAST(:s AS turab.consent_scope), 'PHONE_CONFIRMED', 'v1',
                now() - interval '2 days')
        RETURNING consent_id""", party=party, s=purpose)
    binding = _one(engine, """
        INSERT INTO turab.resource_consent_bindings (consent_id, purpose, property_id, bound_at)
        VALUES (:c, CAST(:s AS turab.consent_scope), :p,
                CASE WHEN :st = 'NOT_STARTED' THEN now() + interval '1 day'
                     ELSE now() - interval '1 day' END)
        RETURNING consent_binding_id""", c=grant, p=prop, s=purpose, st=state)
    if state == "REVOKED":
        _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                      "WHERE consent_id = :c", c=grant)
    return binding


def _potential(client, engine, ids, *, availability="AVAILABLE"):
    """(property, party): a fresh POTENTIAL property with a land book, and a related party."""
    prop = _public_property(engine, availability=availability)
    _exec(engine, "UPDATE turab.properties SET supply_mode = 'POTENTIAL' WHERE property_id = :p",
          p=prop)
    party = _party(engine)
    _related(client, ids, prop, party)
    return prop, party


def _willing(client, ids, prop, party, *, price=20_000_000, negotiable="NO", stated=None, **over):
    body = {"price_negotiable": negotiable, "stated_at": stated or _ago(days=1), **over}
    if price is not None:
        body["expected_price_dzd"] = price
    r = _say(client, ids, prop, party, **body)
    assert r.status_code == 201, r.text
    return r.json()


def _refuses(client, ids, prop, party, stated=None):
    r = _say(client, ids, prop, party, stance="NOT_WILLING", stated_at=stated or _ago(hours=1))
    assert r.status_code == 201, r.text
    return r.json()


def _world(client, engine, ids, *, consent="CURRENT", request=None, **said):
    """(request, property, party, statement): ELIGIBLE by default."""
    req = request or _request(engine, ids)
    prop, party = _potential(client, engine, ids)
    statement = _willing(client, ids, prop, party, **said)
    if consent:
        _consent(engine, party, prop, state=consent)
    return req, prop, party, statement


def _match(client, ids, req, prop):
    [match] = _ok(_run(client, ids, req, [prop]))["matches"]
    return match


def _excluded(client, ids, req, prop):
    body = _ok(_run(client, ids, req, [prop]))
    assert body["matches"] == []
    [entry] = body["diagnostic"]["blocker_summary"]["excluded"]
    assert entry["property_id"] == str(prop)
    return entry


def _criterion_of(match, code="BUDGET_MAX"):
    [found] = [c for c in match["criteria"] if c["criterion_code"] == code]
    return found


# ======================================================================================
# "Only if structured willingness/commercial context exists"
# ======================================================================================

def test_without_a_statement_it_is_not_evaluated(client, engine, ids):
    prop, _ = _potential(client, engine, ids)
    entry = _excluded(client, ids, _request(engine, ids), prop)
    assert entry["reason"] == "POTENTIAL_WITHOUT_OFFER"


def test_a_refusal_in_force_stops_it_even_beside_a_willing_party(client, engine, ids):
    """QD-5 (a): any refusal, whoever spoke last; the statement that refused is named."""
    req, prop, party, _ = _world(client, engine, ids)
    other = _party(engine)
    _related(client, ids, prop, other)
    refused = _refuses(client, ids, prop, other, stated=_ago(days=5))
    entry = _excluded(client, ids, req, prop)
    assert entry["reason"] == "OWNER_NOT_WILLING"
    assert entry["detail"] == {
        "willingness_statement_ids": [refused["willingness_statement_id"]]}


def test_a_withdrawal_stops_it_and_a_new_word_restores_it(client, engine, ids):
    req, prop, party, _ = _world(client, engine, ids)
    _refuses(client, ids, prop, party, stated=_ago(hours=2))
    assert _excluded(client, ids, req, prop)["reason"] == "OWNER_NOT_WILLING"
    again = _willing(client, ids, prop, party, stated=_ago(hours=1))
    match = _match(client, ids, req, prop)
    assert (match["commercial_context_snapshot"]["willingness_statement_id"]
            == again["willingness_statement_id"])


def test_a_statement_whose_relation_ended_does_not_count(client, engine, ids):
    req, prop, party, _ = _world(client, engine, ids)
    _exec(engine, "UPDATE turab.party_property_relations SET valid_to = now() "
                  "WHERE property_id = :p AND party_id = :party", p=prop, party=party)
    assert _excluded(client, ids, req, prop)["reason"] == "POTENTIAL_WITHOUT_OFFER"


def test_a_rent_request_never_uses_a_statement(client, engine, ids):
    """It is about SALE; RENT stays undecided (G4-5R)."""
    _, prop, _, _ = _world(client, engine, ids)
    rent = _request(engine, ids, intent="RENT")
    with Session(engine) as s:
        found = candidates.candidate_set(s, rent, [prop])
    assert found.candidates == ()
    assert [e.reason for e in found.excluded] == [Exclusion.POTENTIAL_WITHOUT_OFFER]


def test_a_property_with_an_offer_follows_its_offers_and_not_the_statement(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids)
    offer = _offer(engine, ids, prop)
    assert _match(client, ids, req, prop)["evaluated_offer_id"] == str(offer)
    _exec(engine, "UPDATE turab.property_offers SET status = 'WITHDRAWN' WHERE offer_id = :o",
          o=offer)
    assert _excluded(client, ids, req, prop)["reason"] == "NO_QUALIFYING_OFFER"


def test_unavailable_comes_before_any_statement(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids)
    _exec(engine, "UPDATE turab.properties SET current_availability = 'UNAVAILABLE' "
                  "WHERE property_id = :p", p=prop)
    assert _excluded(client, ids, req, prop)["reason"] == "PROPERTY_UNAVAILABLE"


def test_an_alias_comes_before_any_statement(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids)
    canonical_property = _public_property(engine)
    with engine.begin() as conn:
        _alias(Session(conn), ids, prop, canonical_property)
        Session(conn).flush()
    assert _excluded(client, ids, req, prop)["reason"] == "IDENTITY_ALIAS"


def test_a_full_scan_finds_it_too(client, engine, ids):
    req, prop, _, statement = _world(client, engine, ids)
    silent, _ = _potential(client, engine, ids)
    with Session(engine) as s:
        found = candidates.candidate_set(s, req)
    [mine] = [c for c in found.candidates if c.property_id == prop]
    assert (mine.offer_id, mine.offer_version, str(mine.willingness_statement_id)) == (
        None, None, statement["willingness_statement_id"])
    assert {e.property_id: e.reason for e in found.excluded}[silent] == (
        Exclusion.POTENTIAL_WITHOUT_OFFER)


# ======================================================================================
# "May be evaluated without offer id"; G03, "or potential commercial snapshot"
# ======================================================================================

def test_a_willing_owner_is_evaluated_with_no_offer_against_the_exact_statement(client, engine,
                                                                               ids):
    req, prop, party, statement = _world(client, engine, ids, permission_scope="SUMMARY_ONLY")
    _related(client, ids, prop, party, "CONTACT_PERSON")
    match = _match(client, ids, req, prop)
    assert (match["eligibility"], match["evaluated_offer_id"], match["offer_version"]) == (
        "ELIGIBLE", None, None)
    snapshot = match["commercial_context_snapshot"]
    assert snapshot["kind"] == "POTENTIAL"
    told = {k: snapshot[k] for k in ("willingness_statement_id", "property_id", "party_id",
                                     "transaction_type", "stance", "expected_price_dzd",
                                     "price_negotiable", "permission_scope")}
    assert told == {k: statement[k] for k in told}
    assert datetime.fromisoformat(snapshot["stated_at"]) == datetime.fromisoformat(
        statement["stated_at"])
    assert snapshot["relation_codes"] == ["CONTACT_PERSON", "OWNER_DECLARED"]
    assert snapshot["willing_parties"] == 1
    assert (match["request_freshness"], match["property_freshness"], match["offer_freshness"],
            match["freshness_gate_status"], match["permission_gate_status"]) == (
        "FRESH", "FRESH", "NOT_APPLICABLE", "PASS", "PASS")
    assert match["next_action"] is None
    assert _criterion_of(match, "TRANSACTION_INTENT")["compatibility"] == "PASS"
    said = match["explanation"]["criteria"]["TRANSACTION_INTENT#1"]["rule_explanation"]
    assert said["basis"] == "WILLINGNESS_TRANSACTION_TYPE"


def test_of_several_willing_parties_the_last_to_speak_is_evaluated(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids, stated=_ago(days=3))
    later = _party(engine)
    _related(client, ids, prop, later, "BROKER")
    last = _willing(client, ids, prop, later, price=21_000_000, stated=_ago(days=1))
    snapshot = _match(client, ids, req, prop)["commercial_context_snapshot"]
    assert snapshot["willingness_statement_id"] == last["willingness_statement_id"]
    assert (snapshot["party_id"], snapshot["willing_parties"]) == (str(later), 2)


def test_the_same_facts_give_one_match_and_a_new_statement_a_new_one(client, engine, ids):
    req, prop, party, _ = _world(client, engine, ids)
    first = _match(client, ids, req, prop)["match_id"]
    assert _match(client, ids, req, prop)["match_id"] == first
    _willing(client, ids, prop, party, stated=_ago(hours=1))
    assert _match(client, ids, req, prop)["match_id"] != first


def test_offers_and_a_statement_are_evaluated_in_one_run(client, engine, ids):
    """Each permission reason is worded for what was evaluated."""
    req, prop, _, _ = _world(client, engine, ids, consent=None)
    offered = _public_property(engine)
    _offer(engine, ids, offered, consent=False)
    body = _ok(_run(client, ids, req, [prop, offered]))
    assert len(body["matches"]) == 2
    entry = body["diagnostic"]["blocker_summary"]["by_reason"]["PERMISSION_MISSING"]
    assert (entry["candidates"], entry["bases"]) == (2, {"NO_CURRENT_BINDING": 2})
    assert entry["wording"] == {
        "NO_CURRENT_BINDING": explain.PERMISSION_WORDING["NO_CURRENT_BINDING"],
        "NO_CURRENT_BINDING:PROPERTY": explain.PROPERTY_PERMISSION_WORDING[
            "NO_CURRENT_BINDING"]}


# ======================================================================================
# "Re-confirmation … gates behave according to policy"
# ======================================================================================

def _freshness(stated, as_of):
    commercial = {"kind": "POTENTIAL", "stated_at": stated}
    recent = as_of - timedelta(days=1)
    return snapshots.freshness_snapshot(
        {"last_confirmed_at": recent}, {"availability_last_confirmed_at": recent}, commercial,
        policy_version="0.2.0",
        threshold_days={"request": 30, "property": 30, "offer_terms": 14}, as_of=as_of)


@pytest.mark.parametrize("age, state, status", [
    (timedelta(days=14) - timedelta(seconds=1), "FRESH", "PASS"),
    (timedelta(days=14), "FRESH", "PASS"),
    (timedelta(days=14, seconds=1), "STALE", "FAIL")])
def test_willingness_is_fresh_for_the_window_of_an_offers_terms(age, state, status):
    """QD-6 (a), to the second. The offer's own freshness stays NOT_APPLICABLE (G4-11)."""
    as_of = datetime(2026, 12, 29, tzinfo=UTC)
    snapshot = _freshness(as_of - age, as_of)
    assert (snapshot["willingness"]["state"], snapshot["offer"]["state"]) == (
        state, "NOT_APPLICABLE")
    assert eligibility.freshness_gate(snapshot)[0] == status


def test_an_old_statement_asks_for_the_owner_to_be_contacted(client, engine, ids):
    """P07: "reconfirm willingness before Opportunity"."""
    req, prop, _, _ = _world(client, engine, ids, stated=_ago(days=15))
    match = _match(client, ids, req, prop)
    assert (match["eligibility"], match["freshness_gate_status"], match["offer_freshness"]) == (
        "NEEDS_CONFIRMATION", "FAIL", "NOT_APPLICABLE")
    [reason] = match["explanation"]["reasons"]
    assert reason == {"gate": "FRESHNESS", "subject": "WILLINGNESS",
                      "reason_code": "OWNER_WILLINGNESS_UNKNOWN", "basis": "STALE"}
    assert match["next_action"] == {
        "type": "CONTACT_PARTY", "priority": "NORMAL",
        "subject": {"entity": "PROPERTY", "id": str(prop), "gate": "FRESHNESS",
                    "reason_code": "OWNER_WILLINGNESS_UNKNOWN", "basis": "STALE"}}


def test_the_diagnostic_suggests_the_same_contact(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids, stated=_ago(days=15))
    [entry] = _ok(_run(client, ids, req, [prop]))["diagnostic"]["suggested_actions"]
    assert (entry["type"], entry["class"], entry["subject"]["entity"], entry["subject"]["id"],
            entry["candidates"]) == (
        "CONTACT_PARTY", "RECONFIRMATION", "PROPERTY", str(prop),
        [{"property_id": str(prop), "offer_id": None}])


# ======================================================================================
# "Permission gates behave according to policy"
# ======================================================================================

@pytest.mark.parametrize("consent, status, code, basis", [
    (None, "UNKNOWN", "PERMISSION_MISSING", "NO_CURRENT_BINDING"),
    ("NOT_STARTED", "UNKNOWN", "PERMISSION_MISSING", "NOT_STARTED"),
    ("REVOKED", "FAIL", "CONSENT_REVOKED", "ONLY_REVOKED_BINDINGS")])
def test_without_a_current_consent_it_is_not_eligible(client, engine, ids, consent, status, code,
                                                      basis):
    req, prop, _, _ = _world(client, engine, ids, consent=consent)
    match = _match(client, ids, req, prop)
    assert (match["eligibility"], match["permission_gate_status"]) == (
        "NEEDS_CONFIRMATION", status)
    [reason] = match["explanation"]["reasons"]
    assert (reason["subject"], reason["reason_code"], reason["basis"], reason["wording"]) == (
        "PROPERTY", code, basis, explain.PROPERTY_PERMISSION_WORDING[basis])
    assert "offer" not in reason["wording"]
    assert (match["next_action"]["type"], match["next_action"]["subject"]["entity"],
            match["next_action"]["subject"]["id"]) == ("CONFIRM_PERMISSION", "PROPERTY",
                                                       str(prop))


def test_another_partys_consent_does_not_count(client, engine, ids):
    req, prop, party, _ = _world(client, engine, ids, consent=None)
    other = _party(engine)
    _related(client, ids, prop, other)
    _consent(engine, other, prop)
    match = _match(client, ids, req, prop)
    assert match["permission_gate_status"] == "UNKNOWN"
    [binding] = match["permission_snapshot"]["bindings"]
    assert binding["state"] == "OTHER_PARTY"
    assert match["permission_snapshot"]["stating_party_id"] == str(party)


def test_a_consent_for_another_use_does_not_count(client, engine, ids):
    req, prop, party, _ = _world(client, engine, ids, consent=None)
    _consent(engine, party, prop, purpose="ASSISTED_ENTRY")
    assert _match(client, ids, req, prop)["permission_gate_status"] == "UNKNOWN"


# ======================================================================================
# The price: used, never shown (Developer Reference Spec §15.2)
# ======================================================================================

@pytest.mark.parametrize("price, negotiable, result, code", [
    (None, "NO", "UNKNOWN", "PRICE_NOT_KNOWN"),
    (0, "NO", "PASS", None),
    (30_000_000, "NO", "PASS", None),
    (30_000_001, "NO", "FAIL", "BUDGET_EXCEEDED"),
    (30_000_001, "YES", "UNKNOWN", "PRICE_NEGOTIATION_UNCONFIRMED"),
    (30_000_001, "UNKNOWN", "UNKNOWN", "PRICE_NEGOTIATION_UNCONFIRMED")])
def test_the_expected_price_is_judged_by_the_table_approved_for_sale(
        client, engine, ids, price, negotiable, result, code):
    """G4-5's table, with the expected price where the asking price would stand."""
    req, prop, _, _ = _world(client, engine, ids, price=price, negotiable=negotiable)
    row = _criterion_of(_match(client, ids, req, prop))
    assert (row["compatibility"], row["reason_code"], row["delta"]) == (result, code, None)
    assert row["property_value"] == {"expected_price_stated": price is not None,
                                     "price_negotiable": negotiable}
    assert (row["rule_id"], row["rule_version"]) == ("criterion.budget_max_sale", "2")


def test_a_maximum_not_stated_is_the_requests_own_unknown(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids, request=_request(engine, ids, budget_max=None))
    match = _match(client, ids, req, prop)
    assert _criterion_of(match)["compatibility"] == "UNKNOWN"
    assert match["next_action"]["subject"]["entity"] == "REQUEST"


def test_a_price_not_stated_is_work_on_the_property(client, engine, ids):
    """There is no offer to name: the task is about the property, and says so."""
    req, prop, _, _ = _world(client, engine, ids, price=None)
    body = _ok(_run(client, ids, req, [prop]))
    [match] = body["matches"]
    assert (match["eligibility"], match["next_action"]["type"],
            match["next_action"]["subject"]["entity"], match["next_action"]["subject"]["id"]) == (
        "NEED_MORE_INFORMATION", "CONFIRM_PRICE", "PROPERTY", str(prop))
    [task] = _all(engine, """SELECT task_type::text AS task_type, title, property_id, match_id,
                                    payload FROM turab.tasks WHERE request_id = :r""", r=req)
    assert (task["task_type"], task["title"], str(task["property_id"]), str(task["match_id"])) == (
        "CONFIRM_PRICE", "Confirm the price the owner expects", str(prop), match["match_id"])
    assert (task["payload"]["subject"]["entity"], task["payload"]["subject"]["id"]) == (
        "PROPERTY", str(prop))


@pytest.mark.parametrize("price, negotiable, eligible", [
    (FIGURE, "NO", "ELIGIBLE"), (ABOVE, "NO", "REJECTED"),
    (ABOVE, "UNKNOWN", "NEED_MORE_INFORMATION")])
def test_the_figure_stands_in_the_snapshot_alone(client, engine, ids, price, negotiable,
                                                 eligible):
    """Not in a criterion's row or delta, the explanation, the next action, the diagnostic, a
    task or a provenance row; and no difference from the maximum gives it away."""
    req, prop, party, _ = _world(client, engine, ids, price=price, negotiable=negotiable)
    body = _ok(_run(client, ids, req, [prop]))
    [match] = body["matches"]
    assert match["eligibility"] == eligible
    assert match["commercial_context_snapshot"]["expected_price_dzd"] == price
    rest = {k: v for k, v in match.items() if k != "commercial_context_snapshot"}
    rows = _all(engine, "SELECT to_jsonb(t)::text AS row FROM turab.tasks t "
                        "WHERE request_id = :r", r=req)
    rows += _all(engine, "SELECT to_jsonb(d)::text AS row FROM turab.match_diagnostic_runs d "
                         "WHERE request_id = :r", r=req)
    rows += _all(engine, "SELECT to_jsonb(o)::text AS row FROM turab.observations o "
                         "WHERE party_id = :p", p=party)
    written = str(rest) + str(body["diagnostic"]) + str(rows)
    for figure in (price, abs(price - 30_000_000)):
        assert str(figure) not in written, figure


def test_a_price_too_high_is_reported_with_no_figure_proposed(client, engine, ids):
    """"Raise the maximum by" would state the owner's price."""
    req, prop, _, _ = _world(client, engine, ids, price=ABOVE)
    diagnostic_row = _ok(_run(client, ids, req, [prop]))["diagnostic"]
    assert diagnostic_row["near_match_count"] == 1
    [scenario] = diagnostic_row["relaxation_scenarios"]
    assert (scenario["criterion"], scenario["scenario"], scenario["basis"]) == (
        "BUDGET_MAX", "NOT_PROPOSED", "PRICE_ABOVE_MAX_NOT_NEGOTIABLE")
    assert "magnitude" not in scenario


def test_the_semantic_suggestions_keep_to_offers(client, engine, ids):
    """Plan §7. The two properties are alike but for the offer."""
    req, prop, _, _ = _world(client, engine, ids)
    offered = _public_property(engine)
    _offer(engine, ids, offered)
    _exec(engine, "UPDATE turab.requests SET local_location_detail = 'حي النخيل' "
                  "WHERE request_id = :r", r=req)
    _exec(engine, "UPDATE turab.properties SET local_location_detail = 'حي النخيل' "
                  "WHERE property_id = ANY(:ps)", ps=[prop, offered])
    with Session(engine) as s:
        found = {p["property_id"] for p in discovery.discover(s, req)["properties"]}
    assert str(offered) in found and str(prop) not in found


# ======================================================================================
# The pinned versions: new ones beside the old, which stay as they were
# ======================================================================================

def test_seven_functions_have_a_new_version_beside_the_old():
    first, second, third = registry_history.HISTORY
    assert {p[0] for p in set(third["pairs"]) - set(second["pairs"])} == NEW
    assert set(second["pairs"]) < set(third["pairs"])
    in_use = ({r[:2] for r in criteria.RULES.values()} | set(eligibility.ENGINE.values())
              | {explain.NEXT_ACTION, diagnostic.ACTIONS, diagnostic.RELAXATION})
    assert {r for r, v in in_use if v == "2"} >= NEW


OFFERS = [{"kind": "OFFER", "transaction_type": "SALE", "asking_price_dzd": ask,
           "price_negotiable": negotiable, "seller_expectation_dzd": expected}
          for ask, negotiable, expected in itertools.product(
              (None, 0, 30, 31, 40), ("YES", "NO", "UNKNOWN"), (None, 29, 30, 31))]


@pytest.mark.parametrize("maximum", [None, 30])
def test_the_new_price_rule_is_the_old_one_for_every_offer(maximum):
    criterion = {"code": "BUDGET_MAX", "operator": "LTE",
                 "value": None if maximum is None else Decimal(maximum)}
    for offer in OFFERS:
        assert (rules.budget_max_sale_v2(criterion, {}, {}, offer)
                == rules.budget_max_sale_v1(criterion, {}, {}, offer))


@pytest.mark.parametrize("offer", [None, {"transaction_type": "RENT"},
                                   {"kind": "POTENTIAL", "transaction_type": "RENT"}])
def test_the_new_price_rule_refuses_what_has_no_approved_rule(offer):
    with pytest.raises(RuntimeError, match="G4-5R"):
        rules.budget_max_sale_v2({"value": Decimal(30)}, {}, {}, offer)


def test_the_new_transaction_rule_is_the_old_one_for_every_offer():
    for kind, operator, value in itertools.product(
            ("SALE", "RENT", None), ("EQ", "NEQ"), ("BUY", "RENT")):
        offer = None if kind is None else {"kind": "OFFER", "transaction_type": kind}
        criterion = {"operator": operator, "value": value}
        assert (rules.transaction_intent_v2(criterion, {}, {}, offer)
                == rules.transaction_intent_v1(criterion, {}, {}, offer))


STATES = ("FRESH", "STALE", "UNKNOWN", "NOT_APPLICABLE")


def test_the_new_gates_are_the_old_ones_for_every_offer():
    for states in itertools.product(STATES, repeat=3):
        snapshot = {subject: {"state": state, "basis": state, "confirmed_at": None}
                    for subject, state in zip(("request", "property", "offer"), states)}
        assert gates.freshness_gate_v2(snapshot) == gates.freshness_gate_v1(snapshot)
    for count in range(3):
        for states in itertools.product(("CURRENT", "REVOKED", "NOT_STARTED", "OTHER_PARTY",
                                         "SCOPE_MISMATCH"), repeat=count):
            snapshot = {"offer_id": "o", "bindings": [{"state": s} for s in states]}
            assert gates.permission_gate_v2(snapshot) == gates.permission_gate_v1(snapshot)


INFORMATION = [{"criterion": code, "ordinal": 1, "request_criterion_id": None,
                "importance": importance, "reason_code": None, "basis": basis}
               for code, importance, basis in itertools.product(
                   ("BUDGET_MAX", "DOCUMENT_TYPE", "ROOMS_MIN"), ("REQUIRED", "PREFERRED"),
                   ("BUDGET_MAX_NOT_STATED", "PRICE_NOT_KNOWN", "ATTRIBUTE_NOT_RECORDED"))]


def test_the_new_next_action_is_the_old_one_for_every_offer():
    subjects = {"REQUEST": "r", "PROPERTY": "p", "PROPERTY_OFFER": "o"}
    stale = [{"gate": "FRESHNESS", "subject": s, "reason_code": f"{s}_STALE", "basis": "STALE"}
             for s in ("REQUEST", "PROPERTY", "OFFER")]
    missing = [{"gate": "PERMISSION", "subject": "OFFER", "reason_code": "PERMISSION_MISSING",
                "basis": "NO_CURRENT_BINDING"}]
    for eligible in ("ELIGIBLE", "REJECTED", "NEED_MORE_INFORMATION", "NEEDS_CONFIRMATION"):
        for information in [[], *([i] for i in INFORMATION), INFORMATION]:
            for fresh, permission in itertools.product([[], *([s] for s in stale), stale],
                                                       ([], missing)):
                call = (eligible, information, fresh, permission, subjects)
                assert gates.next_action_v2(*call) == gates.next_action_v1(*call)


def test_a_match_written_before_this_change_still_replays(client, engine, ids, monkeypatch):
    """M-8. Written by the versions and under the registry in use until now, then read by the
    code of today; so do one of each kind written today."""
    before = registry_history.HISTORY[1]
    offered = _public_property(engine)
    _offer(engine, ids, offered, consent=False)
    req, prop, _, _ = _world(client, engine, ids, stated=_ago(days=15))
    with monkeypatch.context() as then:
        then.setattr(matching_run, "REGISTRY", _registry_of(before))
        then.setattr(criteria, "RULES", {
            code: (rule, "1" if rule in NEW else version, operators)
            for code, (rule, version, operators) in criteria.RULES.items()})
        then.setattr(eligibility, "ENGINE", {name: (rule, "1") for name, (rule, _)
                                             in eligibility.ENGINE.items()})
        then.setattr(explain, "NEXT_ACTION", ("action.next", "1"))
        then.setattr(diagnostic, "ACTIONS", ("diagnostic.actions", "1"))
        then.setattr(diagnostic, "RELAXATION", ("diagnostic.relaxation", "1"))
        old_run = _ok(_run(client, ids, req, [offered]))
    [old] = old_run["matches"]
    assert old["explanation"]["engine"]["next_action"] == "action.next@1"
    assert old["explanation"]["engine"]["registry_digest"] == before["digest"]
    new_run = _ok(_run(client, ids, req, [offered, prop]))
    assert len(new_run["matches"]) == 2
    for match in (old, *new_run["matches"]):
        stored, rows = _rows(engine, match["match_id"])
        assert reconstruct.reconstruct(stored, rows) == []
        assert reconstruct.replay(stored, rows) == []
        # Each by the next action it recorded, not by the one in use: for an offer the two
        # versions agree, so only the absence of one in use shows which was run.
        with monkeypatch.context() as none_in_use:
            none_in_use.setattr(explain, "NEXT_ACTION", ("action.next", "0"))
            assert reconstruct.reconstruct(stored, rows) == []
    for run in (old_run, new_run):
        with engine.connect() as conn:
            row = conn.execute(text("SELECT * FROM turab.match_diagnostic_runs "
                                    "WHERE diagnostic_run_id = :d"),
                               {"d": run["diagnostic"]["diagnostic_run_id"]}).mappings().one()
            assert diagnostic_replay.replay(conn, row) == {"R": [], "D": []}


def test_a_willingness_state_written_wrongly_is_found(client, engine, ids):
    """R-S4-8-01, for the new subject: a stale statement recorded as fresh."""
    req, prop, _, _ = _world(client, engine, ids, stated=_ago(days=15))
    stored, rows = _rows(engine, _match(client, ids, req, prop)["match_id"])
    stored["freshness_snapshot"]["willingness"]["state"] = "FRESH"
    assert any(p.startswith("freshness.willingness.state")
               for p in reconstruct.reconstruct(stored, rows))


def test_a_match_on_a_statement_that_records_no_state_for_it_is_found(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids)
    stored, rows = _rows(engine, _match(client, ids, req, prop)["match_id"])
    del stored["freshness_snapshot"]["willingness"]
    assert any(p.startswith("freshness.willingness") for p in
               reconstruct.reconstruct(stored, rows))


def test_an_offers_snapshots_are_as_they_were(client, engine, ids):
    """Nothing about willingness enters what is recorded, or hashed, for an offer."""
    req, prop = _request(engine, ids), _public_property(engine)
    _offer(engine, ids, prop)
    match = _match(client, ids, req, prop)
    assert match["freshness_snapshot"]["format"] == "turab.freshness-snapshot/2"
    assert match["permission_snapshot"]["format"] == "turab.permission-snapshot/2"
    written = canonical.canonical_bytes(
        [match[k] for k in ("commercial_context_snapshot", "freshness_snapshot",
                            "permission_snapshot")]).decode()
    assert "willing" not in written and "stating" not in written


def test_the_new_permission_words_cover_every_basis():
    source = inspect.getsource(gates.permission_gate_v2)
    assert set(explain.PROPERTY_PERMISSION_WORDING) == set(explain.PERMISSION_WORDING)
    for basis in explain.PROPERTY_PERMISSION_WORDING:
        assert f'"{basis}"' in source


def test_a_near_match_on_another_criterion_is_relaxed_as_ever(client, engine, ids):
    """Only the price is withheld: the land is 400 m², a public fact of the property."""
    req, prop, _, _ = _world(client, engine, ids)
    _criterion(engine, req, "LAND_AREA_MIN", "GTE", 500, "REQUIRED")
    [scenario] = _ok(_run(client, ids, req, [prop]))["diagnostic"]["relaxation_scenarios"]
    assert (scenario["criterion"], scenario["magnitude"]) == (
        "LAND_AREA_MIN", {"area_delta_m2": -100})
    assert "diagnostic_relaxation_v2" in dir(diagnostic_rules)
