"""Red-team D05, step 3: a match on an owner's statement approved, revalidated and shared.

Ref: `docs/gate/D05_PLAN.md` §4 ("Approval, revalidation and sharing") and §6, step 3;
QD-3 (a), QD-4 (a). Developer Reference Spec §15.3 (an Opportunity on a Potential property),
P07 ("reconfirm willingness before Opportunity"); red-team H04.

HTTP tests commit to the shared test database: each builds its own request, property and
parties.
"""
from __future__ import annotations

import itertools
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.test_d05_evaluation import (_ago, _consent, _match, _refuses, _willing, _world)
from tests.test_d05_willingness import _related
from tests.test_slice4_step7 import _all, _exec, _offer, _one
from tests.test_slice5_step3 import _approve
from tests.test_slice5_step3 import _opportunity as _stored
from tests.test_slice5_step4 import _customer
from tests.test_slice5_step5 import (_cmd, _hold_share_after_its_check, _in_thread, _ok, _refused,
                                     _revalidate, _share, _watch)
from tests.test_slice7_step2 import _thread
from tests.test_slice7_step2 import _refused as _thread_refused
from tests.test_slice8_step2 import _party
from tests.test_slice10_step3 import Lab, lab  # noqa: F401  (the fixture)
from turab.auth.audit import AccessAuditor, RecordingAuditSink
from turab.matching import explain
from turab.services import currency, match_review

FIGURE = 27_777_777


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(RecordingAuditSink()))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def _approved(client, engine, ids, **said):
    """A NEW, VALID opportunity on a statement, through the real run and review."""
    req, prop, party, statement = _world(client, engine, ids, **said)
    match = _match(client, ids, req, prop)
    body = _ok(_approve(client, match["match_id"], ids.ACC_REVIEWER))
    return {"request": req, "property": prop, "party": party, "statement": statement,
            "match": match, "opportunity": uuid.UUID(body["opportunity"]["opportunity_id"]),
            "view": body["opportunity"]}


def _fields(body):
    return [(e["field"], e["code"]) for e in body["field_errors"]]


# ======================================================================================
# Approval
# ======================================================================================

def test_approval_opens_one_opportunity_with_no_offer(client, engine, ids):
    """§15.3. Its scope is the statement's; its commercial context the match's, unchanged."""
    w = _approved(client, engine, ids, permission_scope="PROPERTY_DETAILS_ALLOWED",
                  price=FIGURE)
    row = _stored(engine, w["match"]["match_id"])
    assert (str(row["opportunity_id"]), row["current_offer_id"], row["status"],
            row["validity_status"], row["sharing_scope"]) == (
        str(w["opportunity"]), None, "NEW", "VALID", "PROPERTY_DETAILS_ALLOWED")
    view = w["view"]
    assert view["commercial_context_snapshot"] == w["match"]["commercial_context_snapshot"]
    assert view["permission_snapshot"]["stating_party_id"] == str(w["party"])
    assert view["permission_snapshot"]["willingness_statement_id"] == (
        w["statement"]["willingness_statement_id"])
    assert view["current_permission_binding_id"] == (
        view["permission_snapshot"]["bindings"][0]["consent_binding_id"])


def test_a_second_approval_for_the_request_and_property_is_refused(client, engine, ids):
    """H04. A new statement gives a new match; the open opportunity stops it."""
    w = _approved(client, engine, ids)
    _willing(client, ids, w["property"], w["party"], stated=_ago(minutes=5))
    again = _match(client, ids, w["request"], w["property"])
    assert again["match_id"] != w["match"]["match_id"]
    r = _approve(client, again["match_id"], ids.ACC_REVIEWER)
    assert (r.status_code, r.json()["code"]) == (409, "OPPORTUNITY_ALREADY_OPEN")


def test_an_older_match_is_superseded_by_the_one_on_the_newer_statement(client, engine, ids):
    req, prop, party, _ = _world(client, engine, ids)
    old = _match(client, ids, req, prop)
    _willing(client, ids, prop, party, stated=_ago(minutes=5))
    new = _match(client, ids, req, prop)
    r = _approve(client, old["match_id"], ids.ACC_REVIEWER)
    assert (r.status_code, r.json()["code"]) == (409, "MATCH_SUPERSEDED")
    assert "offer" not in r.json()["detail"]
    _ok(_approve(client, new["match_id"], ids.ACC_REVIEWER))


def test_a_match_whose_statement_was_stale_cannot_be_approved(client, engine, ids):
    req, prop, _, _ = _world(client, engine, ids, stated=_ago(days=15))
    r = _approve(client, _match(client, ids, req, prop)["match_id"], ids.ACC_REVIEWER)
    assert (r.status_code, r.json()["code"]) == (409, "MATCH_GATES_NOT_PASS")


# ======================================================================================
# The table of facts: pure, then through the three commands
# ======================================================================================

V, N, I = "VALID", "NEEDS_CONFIRMATION", "INVALID"
#: Plan §4's table, written out here and not read from the module under test.
INSTEAD = {
    "WILLINGNESS": {"WILLING": V, "TERMS_CHANGED": N, "OFFER_EXISTS": N, "NOT_WILLING": I,
                    "NOT_STATED": I},
    "WILLINGNESS_FRESHNESS": {"FRESH": V, "STALE": N, "UNKNOWN": N}}


def test_the_table_has_these_two_facts_in_place_of_the_offers_two():
    offers = {"OFFER_STATUS", "OFFER_FRESHNESS"}
    table = currency.POTENTIAL_TABLE
    assert {f: dict(table[f]) for f in set(table) - set(currency.TABLE)} == INSTEAD
    assert set(currency.TABLE) - set(table) == offers
    assert {f: table[f] for f in set(table) - set(INSTEAD)} == {
        f: c for f, c in currency.TABLE.items() if f not in offers}


def test_the_worst_of_the_two_decides_and_each_failing_fact_is_named():
    good = {"REQUEST_STATUS": "ACTIVE", "AVAILABILITY": "AVAILABLE", "IDENTITY": "CANONICAL",
            "REQUEST_FRESHNESS": "FRESH", "PROPERTY_FRESHNESS": "FRESH", "PERMISSION": "PASS"}
    rank = {V: 0, N: 1, I: 2}
    for values in itertools.product(*(INSTEAD[f] for f in INSTEAD)):
        facts = {**good, **dict(zip(INSTEAD, values))}
        classes = {f: INSTEAD[f][facts[f]] for f in INSTEAD}
        got = currency.classify(facts)
        assert got.validity == max(classes.values(), key=rank.__getitem__)
        assert {r["fact"]: r["class"] for r in got.reasons} == {
            f: c for f, c in classes.items() if c != V}
    assert currency.classify({**good, "WILLINGNESS": "NEW", "WILLINGNESS_FRESHNESS": "FRESH"}
                             ).validity == I, "an unknown value fails closed"
    with pytest.raises(ValueError):
        currency.classify(good)


def _restated(client, engine, ids, w):
    _willing(client, ids, w["property"], w["party"], stated=_ago(minutes=5))


def _another_scope(client, engine, ids, w):
    _willing(client, ids, w["property"], w["party"], stated=_ago(minutes=5),
             permission_scope="CONTACT_AFTER_CONFIRMATION")


def _another_price(client, engine, ids, w):
    _willing(client, ids, w["property"], w["party"], price=20_000_001, stated=_ago(minutes=5))


def _now_negotiable(client, engine, ids, w):
    _willing(client, ids, w["property"], w["party"], negotiable="YES", stated=_ago(minutes=5))


def _another_party(client, engine, ids, w):
    """The same words, from another: the one whose consent counts is not the one evaluated."""
    other = _party(engine)
    _related(client, ids, w["property"], other)
    _consent(engine, other, w["property"])
    _willing(client, ids, w["property"], other, stated=_ago(minutes=5))


def _an_offer(client, engine, ids, w):
    """In any state: a paused one stops it too."""
    offer = _offer(engine, ids, w["property"])
    _exec(engine, "UPDATE turab.property_offers SET status = 'PAUSED' WHERE offer_id = :o",
          o=offer)


def _a_refusal(client, engine, ids, w):
    _refuses(client, ids, w["property"], w["party"])


def _anothers_refusal(client, engine, ids, w):
    other = _party(engine)
    _related(client, ids, w["property"], other)
    _refuses(client, ids, w["property"], other, stated=_ago(days=3))


def _relation_ended(client, engine, ids, w):
    _exec(engine, "UPDATE turab.party_property_relations SET valid_to = now() "
                  "WHERE property_id = :p", p=w["property"])


def _revoked(client, engine, ids, w):
    _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                  "WHERE party_id = :p", p=w["party"])


def _not_available(client, engine, ids, w):
    _exec(engine, "UPDATE turab.properties SET current_availability = 'UNAVAILABLE' "
                  "WHERE property_id = :p", p=w["property"])


SAME = [_restated, _another_scope]
CHANGES = [
    (_another_price, N, [("WILLINGNESS", "TERMS_CHANGED")]),
    (_now_negotiable, N, [("WILLINGNESS", "TERMS_CHANGED")]),
    (_another_party, N, [("WILLINGNESS", "TERMS_CHANGED")]),
    (_an_offer, N, [("WILLINGNESS", "OFFER_EXISTS")]),
    (_a_refusal, I, [("WILLINGNESS", "NOT_WILLING")]),
    (_anothers_refusal, I, [("WILLINGNESS", "NOT_WILLING")]),
    (_relation_ended, I, [("WILLINGNESS", "NOT_STATED"),
                          ("WILLINGNESS_FRESHNESS", "UNKNOWN")]),
    (_revoked, I, [("PERMISSION", "CONSENT_REVOKED")]),
    (_not_available, I, [("AVAILABILITY", "PROPERTY_UNAVAILABLE")]),
]


@pytest.mark.parametrize("change", SAME)
def test_a_newer_statement_with_the_same_terms_counts(client, engine, ids, change):
    req, prop, party, statement = _world(client, engine, ids)
    match = _match(client, ids, req, prop)
    w = {"property": prop, "party": party}
    change(client, engine, ids, w)
    opened = _ok(_approve(client, match["match_id"], ids.ACC_REVIEWER))["opportunity"]
    assert opened["permission_snapshot"]["willingness_statement_id"] != (
        statement["willingness_statement_id"])
    change(client, engine, ids, w)
    assert _ok(_revalidate(client, ids, opened["opportunity_id"]))["validity_status"] == V
    _ok(_share(client, ids, opened["opportunity_id"]))


@pytest.mark.parametrize("change, validity, reasons", CHANGES)
def test_a_fact_changed_since_the_run_refuses_the_approval(client, engine, ids, change,
                                                           validity, reasons):
    req, prop, party, _ = _world(client, engine, ids)
    match = _match(client, ids, req, prop)
    change(client, engine, ids, {"property": prop, "party": party})
    r = _approve(client, match["match_id"], ids.ACC_REVIEWER)
    assert (r.status_code, r.json()["code"]) == (409, "MATCH_CONTEXT_NOT_VALID"), r.text
    assert _fields(r.json()) == reasons
    assert _stored(engine, match["match_id"]) is None


@pytest.mark.parametrize("change, validity, reasons", CHANGES)
def test_a_fact_changed_after_approval_refuses_the_share_and_is_recorded(
        client, engine, ids, change, validity, reasons):
    w = _approved(client, engine, ids)
    change(client, engine, ids, w)
    body = _refused(client, engine, ids, w["opportunity"], "share", 409,
                    "CONSENT_REVOKED" if change is _revoked else "OPPORTUNITY_NOT_VALID")
    assert _fields(body) == reasons
    after = _ok(_revalidate(client, ids, w["opportunity"]))
    assert after["validity_status"] == validity
    assert [(r["fact"], r["reason_code"] or r["value"]) for r in after["validity_reasons"]] == (
        reasons)
    assert after["current_offer_id"] is None


@pytest.mark.parametrize("past, validity", [(timedelta(seconds=-1), V), (timedelta(0), V),
                                            (timedelta(seconds=1), N)])
def test_the_window_closes_to_the_second_after_approval(client, engine, ids, past, validity):
    """P07, QD-3 (a): a fresh statement is enough, and is checked again."""
    w = _approved(client, engine, ids, stated=_ago(days=1))
    clock = datetime.fromisoformat(w["statement"]["stated_at"]) + timedelta(days=14) + past
    _exec(engine, "UPDATE turab.requests SET last_confirmed_at = now() WHERE request_id = :r",
          r=w["request"])
    from turab.services import opportunity_commands
    with engine.connect() as conn:
        from sqlalchemy.orm import Session
        checked = opportunity_commands.prepare_revalidate(
            Session(conn), opportunity_id=w["opportunity"], clock=clock).checked
        conn.rollback()
    assert checked.currency.validity == validity
    assert [(r["fact"], r["reason_code"]) for r in checked.currency.reasons] == (
        [] if validity == V else [("WILLINGNESS_FRESHNESS", "OWNER_WILLINGNESS_UNKNOWN")])


def test_a_narrower_scope_said_since_refuses_the_share(client, engine, ids):
    w = _approved(client, engine, ids, permission_scope="PROPERTY_DETAILS_ALLOWED")
    _willing(client, ids, w["property"], w["party"], stated=_ago(minutes=5),
             permission_scope="SUMMARY_ONLY")
    body = _refused(client, engine, ids, w["opportunity"], "share", 409,
                    "SHARING_SCOPE_NARROWED")
    assert _fields(body) == [("SHARING_SCOPE", "SUMMARY_ONLY")]
    assert "offer" not in body["detail"]


def test_a_consent_asking_for_contact_first_refuses_the_share(client, engine, ids):
    w = _approved(client, engine, ids)
    _consent(engine, w["party"], w["property"], purpose="CONTACT_BEFORE_SHARING")
    _refused(client, engine, ids, w["opportunity"], "share", 409,
             "CONTACT_BEFORE_SHARING_REQUIRED")


def test_shared_then_closed_as_any_other(client, engine, ids):
    w = _approved(client, engine, ids)
    assert _ok(_share(client, ids, w["opportunity"]))["status"] == "SHARED"
    closed = _ok(_cmd(client, w["opportunity"], "close", {"reason_code": "OWNER_REJECTED"},
                      ids.ACC_OPERATOR))
    assert (closed["status"], closed["close_reason_code"]) == ("CLOSED", "OWNER_REJECTED")


# ======================================================================================
# The locks: a refusal in flight is waited for, and seen
# ======================================================================================

def test_an_approval_waits_for_a_refusal_in_flight_and_reads_it(client, app_engine, engine, ids,
                                                                monkeypatch):
    from turab.services import willingness

    req, prop, party, _ = _world(client, engine, ids)
    match = _match(client, ids, req, prop)
    out, written, release = {}, threading.Event(), threading.Event()
    real = willingness.record

    def held(session, **kwargs):
        view = real(session, **kwargs)
        out["pid"] = session.execute(text("SELECT pg_backend_pid()")).scalar_one()
        written.set()
        assert release.wait(30), "the refusal was never released"
        return view
    monkeypatch.setattr(willingness, "record", held)
    said = _in_thread(app_engine, out, "said",
                      lambda c: _refuses(c, ids, prop, party))
    approval = None
    try:
        assert written.wait(30), "the refusal was never written"
        approval = _in_thread(app_engine, out, "approval",
                              lambda c: _approve(c, match["match_id"], ids.ACC_REVIEWER))
        waited = _watch(engine, out["pid"], approval)
    finally:
        release.set()
        said.join(30)
        if approval is not None:
            approval.join(30)
    assert waited, "the approval must wait for the refusal"
    r = out["approval"]
    assert (r.status_code, _fields(r.json())) == (409, [("WILLINGNESS", "NOT_WILLING")])


def test_an_approval_waits_for_a_relation_being_ended(client, app_engine, engine, ids):
    """Whose word counts is a fact too."""
    req, prop, _, _ = _world(client, engine, ids)
    match = _match(client, ids, req, prop)
    out = {}
    with engine.connect() as writer:
        tx = writer.begin()
        writer.execute(text("UPDATE turab.party_property_relations SET valid_to = now() "
                            "WHERE property_id = :p"), {"p": prop})
        pid = writer.execute(text("SELECT pg_backend_pid()")).scalar_one()
        approval = _in_thread(app_engine, out, "approval",
                              lambda c: _approve(c, match["match_id"], ids.ACC_REVIEWER))
        waited = _watch(engine, pid, approval)
        tx.commit()
    approval.join(30)
    assert waited
    r = out["approval"]
    assert r.status_code == 409 and ("WILLINGNESS", "NOT_STATED") in _fields(r.json())


def test_a_share_waits_for_a_relation_being_ended_and_neither_deadlocks(
        client, app_engine, engine, ids, monkeypatch):
    """The end of a relation holds the relation, then needs the property, by its provenance
    row's foreign key. A share that held the property first would deadlock with it."""
    from turab.services import provenance

    w = _approved(client, engine, ids)
    relation = _one(engine, "SELECT party_property_relation_id "
                            "FROM turab.party_property_relations WHERE property_id = :p",
                    p=w["property"])
    out, ended, release = {}, threading.Event(), threading.Event()
    real = provenance.record

    def held(session, **kwargs):
        if "party_property_relation" in (kwargs.get("changes") or {}):
            out["pid"] = session.execute(text("SELECT pg_backend_pid()")).scalar_one()
            ended.set()
            assert release.wait(30), "the end was never released"
        return real(session, **kwargs)
    monkeypatch.setattr(provenance, "record", held)
    ending = _in_thread(app_engine, out, "ending", lambda c: c.post(
        f"/properties/{w['property']}/relations/{relation}/end", json={},
        headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}",
                 "Idempotency-Key": str(uuid.uuid4())}))
    share = None
    try:
        assert ended.wait(30), "the relation was never ended"
        share = _in_thread(app_engine, out, "share", lambda c: _share(c, ids, w["opportunity"]))
        waited = _watch(engine, out["pid"], share)
    finally:
        release.set()
        ending.join(30)
        if share is not None:
            share.join(30)
    assert waited, "the share must wait for the end of the relation"
    assert out["ending"].status_code == 200, out["ending"].text
    assert out["share"].status_code == 409, out["share"].text
    assert ("WILLINGNESS", "NOT_STATED") in _fields(out["share"].json())


@pytest.mark.parametrize("what", ["refusal", "offer", "relation"])
def test_what_would_stop_a_share_waits_for_the_share(client, app_engine, engine, ids,
                                                     monkeypatch, what):
    """The share holds the property and the relations: a refusal, an offer or the end of a
    relation waits, neither deadlocks, and the next check sees it."""
    w = _approved(client, engine, ids)
    relation = _one(engine, "SELECT party_property_relation_id "
                            "FROM turab.party_property_relations WHERE property_id = :p",
                    p=w["property"])

    def stop(c):
        headers = {"Authorization": f"Bearer {ids.ACC_OPERATOR}",
                   "Idempotency-Key": str(uuid.uuid4())}
        if what == "refusal":
            return _refuses(c, ids, w["property"], w["party"])
        if what == "relation":
            r = c.post(f"/properties/{w['property']}/relations/{relation}/end", json={},
                       headers=headers)
            assert r.status_code < 300, r.text
            return r
        return _offer(engine, ids, w["property"])
    out = {}
    checked, release = _hold_share_after_its_check(monkeypatch, out)
    share = _in_thread(app_engine, out, "share", lambda c: _share(c, ids, w["opportunity"]))
    other = None
    try:
        assert checked.wait(30), "the share never reached its contact check"
        other = _in_thread(app_engine, out, "other", stop)
        waited = _watch(engine, out["share_pid"], other)
    finally:
        release.set()
        share.join(30)
        if other is not None:
            other.join(30)
    assert waited, f"the {what} must wait for the share"
    assert (out["share"].status_code, out["share"].json()["status"]) == (200, "SHARED")
    assert "other" in out, "and is then written"
    assert _ok(_revalidate(client, ids, w["opportunity"]))["validity_status"] == (
        N if what == "offer" else I)


# ======================================================================================
# What the customer sees, and what staff may do on it
# ======================================================================================

def test_the_customers_view_holds_no_price_party_or_statement(client, engine, ids):
    w = _approved(client, engine, ids, price=FIGURE,
                  permission_scope="CONTACT_AFTER_CONFIRMATION")
    _ok(_share(client, ids, w["opportunity"]))
    r = _customer(client, ids, w)
    assert r.status_code == 200, r.text
    for private in (str(FIGURE), str(30_000_000 - FIGURE), str(w["party"]),
                    w["statement"]["willingness_statement_id"], "willing", "WILLING",
                    "expected", "POTENTIAL_WITHOUT"):
        assert private not in r.text, private
    assert {c["code"] for c in r.json()["why_real"]["criteria"]} <= set(
        match_review.SHOWN_BY_SCOPE["CONTACT_AFTER_CONFIRMATION"])


def test_a_call_with_the_owner_or_the_buyer_is_recorded_on_it(client, engine, ids):
    """Its seller is who spoke for the property; it is a SALE by the statement's own type."""
    w = _approved(client, engine, ids)
    buyer = _one(engine, "SELECT party_id FROM turab.requests WHERE request_id = :r",
                 r=w["request"])
    body = {"channel": "PHONE", "opportunity_id": str(w["opportunity"])}
    for party in (w["party"], buyer):
        r = _thread(client, {**body, "party_id": str(party)}, ids.ACC_OPERATOR)
        assert r.status_code < 300, r.text
    problem = _thread_refused(
        engine, lambda k: _thread(client, {**body, "party_id": str(_party(engine))},
                                  ids.ACC_OPERATOR, k), 422, "THREAD_LINKS_INCONSISTENT")
    assert _fields(problem) == [("party_id", "NOT_A_PARTY_OF_THE_OPPORTUNITY")]


# ======================================================================================
# A reviewer who needs the owner asked again
# ======================================================================================

@pytest.mark.parametrize("reason, task_type, title", [
    ("OWNER_WILLINGNESS_UNKNOWN", "CONTACT_PARTY", "Ask the party whether they would still sell"),
    ("PRICE_NOT_KNOWN", "CONFIRM_PRICE", "Confirm the price the owner expects")])
def test_more_information_raises_work_that_names_no_offer(client, engine, ids, reason,
                                                          task_type, title):
    req, prop, _, _ = _world(client, engine, ids, stated=_ago(days=15))
    match = _match(client, ids, req, prop)
    r = client.post(f"/matches/{match['match_id']}/review",
                    json={"decision": "NEED_MORE_INFORMATION", "reason_code": reason},
                    headers={"Authorization": f"Bearer {ids.ACC_REVIEWER}",
                             "Idempotency-Key": str(uuid.uuid4())})
    assert r.status_code == 200, r.text
    [task] = _all(engine, "SELECT task_type::text AS task_type, title, property_id "
                          "FROM turab.tasks WHERE match_id = :m", m=match["match_id"])
    assert (task["task_type"], task["title"], task["property_id"]) == (task_type, title, prop)


# ======================================================================================
# The pilot report
# ======================================================================================

def test_a_stale_statement_counts_where_an_offers_terms_would(lab):  # noqa: F811
    """The last word of the party the opportunity stands on, by the match's threshold."""
    from turab.services import pilot_report

    def on_a_statement(*ages, stance="WILLING", other=None):
        prop = lab.property(mode="POTENTIAL")
        opportunity = lab.opportunity(prop=prop, offer=None)
        speakers = [(lab.party, ago) for ago in ages] + [
            (uuid.uuid4(), ago) for ago in ([other] if other is not None else [])]
        for party, ago in speakers:
            lab.row("property_willingness_statements", "willingness_statement_id",
                    property_id=prop, party_id=party, stance=stance, stated_at=lab.at(ago),
                    transaction_type=("SALE", "turab.transaction_type"),
                    recorded_by_account_id=lab.account)
        lab.s.execute(text("""
            UPDATE turab.match_candidates SET commercial_context_snapshot =
                   jsonb_build_object('kind', 'POTENTIAL', 'party_id', CAST(:p AS text))
             WHERE match_id = (SELECT approved_match_id FROM turab.opportunities
                                WHERE opportunity_id = :o)"""),
            {"p": str(lab.party), "o": opportunity})

    on_a_statement(1)
    on_a_statement(20, 1)   # said again since
    on_a_statement(15)      # stale
    on_a_statement(15, other=1)  # another's word does not refresh it
    stale = lab.report()["quality"]["stale"]
    assert (stale["offer"], stale["rate"]["numerator"], stale["rate"]["denominator"]) == (2, 2, 4)
    assert pilot_report.DEFINITIONS_VERSION == "pilot-0.3.0"  # since Q10-5; `stale` as 0.2.0


def test_every_word_of_the_next_action_is_known_to_the_review():
    assert match_review.TASK_TITLES["CONTACT_PARTY"]
    assert explain.NEXT_ACTION == ("action.next", "2")
