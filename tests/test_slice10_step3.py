"""Slice 10 step 3: the pilot report.

Ref: `docs/gate/SLICE_10_PLAN.md` §5.3, §7;
`docs/gate/drafts/CONTRACT_DELTA_SLICE10_pilot_report.md`, which defines every
number (`pilot-0.3.0`, whose `market` is `tests/test_q10_5_market.py`'s); the eleven metrics of IMPLEMENTATION_SLICES v0.2,
Slice 10.

- `lab`: an empty market inside a transaction that is rolled back, filled by
  SQL with the triggers off, so that every count below is worked out by hand,
  the old dates included.
- The last section builds a world through the real commands, over HTTP.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import uuid
from decimal import Decimal

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.test_slice4_step7 import _all, _one
from tests.test_slice5_step4 import _opportunity
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
DELTA = ROOT / "docs" / "gate" / "drafts" / "CONTRACT_DELTA_SLICE10_pilot_report.md"
ADDENDUM = ROOT / "docs" / "contract" / "addenda" / "ADD-SLICE10_pilot_report.yaml"
REPORT, PATH = "getBackofficePilotReport", "/backoffice/pilot-report"
GROUPS = ("FACEBOOK", "WHATSAPP", "BROKER", "SELF_SERVICE", "OTHER", "NOT_RECORDED")
DAY = datetime.timedelta(days=1)


class Lab:
    """Rows by SQL. `ago` is in days before `now`, the instant of the lab."""

    def __init__(self, session):
        self.s = session
        session.execute(text("SET LOCAL session_replication_role = replica"))
        session.execute(text("TRUNCATE turab.requests, turab.properties, turab.tasks, "
                             "turab.sources, turab.observations, turab.audit_log CASCADE"))
        self.now = self.one("SELECT statement_timestamp()")
        self.account = self.one("SELECT account_id FROM turab.user_accounts LIMIT 1")
        self.party = self.one("SELECT party_id FROM turab.parties LIMIT 1")
        self.policy = self.one("SELECT matching_policy_id FROM turab.matching_policies "
                               "WHERE active")

    def one(self, sql, **p):
        return self.s.execute(text(sql), p).scalar_one()

    def row(self, table, key, **values):
        """One row; a tuple value is `(value, cast)`."""
        cols = ", ".join(values)
        marks = ", ".join(f"CAST(:{k} AS {v[1]})" if isinstance(v, tuple) else f":{k}"
                          for k, v in values.items())
        return self.one(f"INSERT INTO turab.{table} ({cols}) VALUES ({marks}) RETURNING {key}",
                        **{k: v[0] if isinstance(v, tuple) else v for k, v in values.items()})

    def at(self, ago):
        return None if ago is None else self.now - ago * DAY

    def request(self, status="ACTIVE", *, active=(1,), confirmed=0, intent="BUY"):
        """`active`: the days ago of each entry into ACTIVE."""
        r = self.row("requests", "request_id", party_id=self.party,
                     status=(status, "turab.request_status"),
                     transaction_intent=(intent, "turab.request_transaction_intent"),
                     last_confirmed_at=self.at(confirmed), management_mode=(
                         "ASSISTED", "turab.management_mode"),
                     claim_status=("UNCLAIMED", "turab.account_claim_status"))
        for ago in active:
            for new in ("ACTIVE", "PAUSED"):
                self.row("audit_log", "audit_id", entity_table="requests", entity_id=r,
                         action="UPDATE", new_row=(json.dumps({"status": new}), "jsonb"),
                         occurred_at=self.at(ago - (0.01 if new == "PAUSED" else 0)))
        return r

    def property(self, *, mode="PUBLIC", availability="AVAILABLE", created=1, confirmed=0,
                 alias_of=None):
        p = self.row("properties", "property_id", property_type=("LAND", "turab.property_type"),
                     supply_mode=(mode, "turab.supply_mode"),
                     current_availability=(availability, "turab.availability_status"),
                     availability_last_confirmed_at=self.at(confirmed),
                     created_at=self.at(created),
                     management_mode=("ASSISTED", "turab.management_mode"),
                     claim_status=("UNCLAIMED", "turab.account_claim_status"))
        if alias_of:
            self.row("property_identity_aliases", "alias_property_id", alias_property_id=p,
                     canonical_property_id=alias_of, source_identity_candidate_id=uuid.uuid4(),
                     resolved_by_account_id=self.account)
        return p

    def offer(self, prop, *, status="ACTIVE", kind="SALE", confirmed=0, sources=()):
        o = self.row("property_offers", "offer_id", property_id=prop, party_id=self.party,
                     transaction_type=(kind, "turab.transaction_type"),
                     status=(status, "turab.offer_status"),
                     commercial_terms_last_confirmed_at=self.at(confirmed))
        for source in sources:
            self.row("property_offer_sources", "offer_id", offer_id=o,
                     source_id=self.source(source))
        return o

    def source(self, kind):
        return self.row("sources", "source_id", kind=(kind, "turab.source_kind"))

    def created_by(self, subject, value, *, channel="STAFF_RECORDED", source=None, ago=1):
        """The observation behind the subject's claims."""
        obs = self.row("observations", "observation_id",
                       kind=("FORM_SUBMISSION", "turab.observation_kind"),
                       payload=(json.dumps({"channel": channel}), "jsonb"),
                       source_id=self.source(source) if source else None,
                       recorded_at=self.at(ago))
        self.row("claims", "claim_id", **{subject: value}, attribute_code="X",
                 claimed_value=("1", "jsonb"), observation_id=obs)

    def lead(self, request, source):
        self.row("external_leads", "external_lead_id",
                 lead_kind=("REQUEST", "turab.external_lead_kind"),
                 source_id=self.source(source), converted_request_id=request)

    def match(self, request, prop, *, ago=1, eligibility="ELIGIBLE", by="RULE_ENGINE",
              offer=None, days=(30, 30, 14)):
        snapshot = {"threshold_days": dict(zip(("request", "property", "offer_terms"), days))}
        return self.row(
            "match_candidates", "match_id", request_id=request, property_id=prop,
            evaluated_offer_id=offer, matching_policy_id=self.policy, generated_by=by,
            matching_policy_version="x", request_version=1, property_version=1,
            evaluated_at=self.at(ago), eligibility=(eligibility, "turab.match_eligibility"),
            hard_gate_status=("PASS", "turab.gate_status"),
            information_gate_status=("PASS", "turab.gate_status"),
            request_freshness=("FRESH", "turab.freshness_state"),
            property_freshness=("FRESH", "turab.freshness_state"),
            freshness_gate_status=("PASS", "turab.gate_status"),
            permission_gate_status=("PASS", "turab.gate_status"),
            request_snapshot=("{}", "jsonb"), property_snapshot=("{}", "jsonb"),
            freshness_snapshot=(json.dumps(snapshot), "jsonb"), input_hash=uuid.uuid4().hex)

    def review(self, match, decision, *, ago=1):
        return self.row("match_reviews", "match_review_id", match_id=match,
                        decision=(decision, "turab.match_review_decision"),
                        reviewer_account_id=self.account, reviewed_at=self.at(ago))

    def opportunity(self, request=None, prop=None, *, status="NEW", created=1, shared=None,
                    closed=None, reason=None, validity="VALID", offer="new", days=(30, 30, 14)):
        request = request or self.request()
        prop = prop or self.property()
        offer = self.offer(prop) if offer == "new" else offer
        return self.row(
            "opportunities", "opportunity_id", request_id=request, property_id=prop,
            approved_match_id=self.match(request, prop, offer=offer, days=days, ago=500),
            current_offer_id=offer, status=(status, "turab.opportunity_status"),
            validity_status=(validity, "turab.opportunity_validity"),
            sharing_scope=("SUMMARY_ONLY", "turab.sharing_scope"), why_real=("{}", "jsonb"),
            created_by_account_id=self.account, created_at=self.at(created),
            shared_at=self.at(shared), closed_at=self.at(closed), close_reason_code=reason)

    def response(self, opportunity, kind, *, reason=None, ago=1):
        self.row("opportunity_responses", "opportunity_response_id", opportunity_id=opportunity,
                 response=(kind, "turab.opportunity_response"), reason_code=reason,
                 responded_at=self.at(ago))

    def task(self, payload, *, request=None, created=1, outcome=None, done=None,
             status="OPEN"):
        t = self.row("tasks", "task_id", task_type=("OTHER", "turab.task_type"),
                     title="t", payload=(json.dumps(payload), "jsonb"), request_id=request,
                     status=("DONE" if done is not None else status, "turab.task_status"),
                     created_at=self.at(created))
        if done is not None:
            self.row("task_completion_events", "task_completion_event_id", task_id=t,
                     outcome_code=outcome, completed_by_account_id=self.account,
                     completed_at=self.at(done))
        return t

    def pair(self, status, *, ago=None, version="rules-0.3.0"):
        self.row("property_identity_candidates", "identity_candidate_id",
                 property_a_id=uuid.uuid4(), property_b_id=uuid.uuid4(),
                 review_status=(status, "turab.identity_review_status"),
                 algorithm_version=version, reviewed_at=self.at(ago))

    def report(self, start=100, end=None):
        from turab.services import pilot_report

        return pilot_report.report(self.s, start=self.at(start),
                                   end=None if end is None else self.at(end))


@pytest.fixture
def lab(engine):
    with engine.connect() as c:
        tx = c.begin()
        try:
            yield Lab(Session(bind=c))
        finally:
            tx.rollback()


def _rate(n, d):
    """Four decimals, a half rounded up, in integers."""
    return {"numerator": n, "denominator": d,
            "rate": None if d == 0 else Decimal((20000 * n + d) // (2 * d)) / 10000}


# ======================================================================================
# The common rules
# ======================================================================================

def test_an_empty_market_has_no_rate_and_no_median(lab):
    """`null` where nothing can be said, never a 0 that reads as a result."""
    out = lab.report()
    nothing = {"started": 0, "reached": 0, "waiting": 0, "ended_without": 0,
               "median_hours": None, "within_horizon": _rate(0, 0)}
    origin = {"total": 0, "groups": dict.fromkeys(GROUPS, 0), "other_kinds": {}}
    assert out["quality"] == {
        "opportunities_created": {"total": 0, "duplicates_consolidated": 0, "by_status": {
            "NEW": 0, "SHARED": 0, "ENGAGED": 0, "CLOSED": 0}},
        "time_to_first_opportunity": nothing,
        "responses": {"shared": 0, "no_response": 0, "latest": {
            "INTERESTED": 0, "NEED_MORE_INFORMATION": 0, "NOT_SUITABLE": 0},
            "acceptance": _rate(0, 0), "reasons": []},
        "closures": [],
        "stale": {"rate": _rate(0, 0), "request": 0, "property": 0, "offer": 0,
                  "stored_validity": {"VALID": 0, "NEEDS_CONFIRMATION": 0, "INVALID": 0}}}
    assert out["work"] == {"candidate_approval": [],
                           "actionable_unknowns": {**nothing, "outcomes": []},
                           "identity_reviews": {"reviewed": [], "pending": 0}}
    assert out["volume"] == {
        "active_qualified_requests": {"total": 0, "stale": 0, "never_confirmed": 0},
        "active_properties": 0, "potential_properties": 0,
        "candidate_matches": {"pairs": 0, "evaluations": 0, "by_eligibility": {
            "ELIGIBLE": 0, "REJECTED": 0, "NEED_MORE_INFORMATION": 0, "NEEDS_CONFIRMATION": 0}}}
    assert out["sources"] == {"requests": origin, "properties": origin,
                              "opportunities": {"by_request": origin, "by_property": origin}}


def test_quality_is_first_and_the_envelope_says_what_was_read(lab):
    out = lab.report(start=100, end=2)
    assert list(out) == ["definitions_version", "as_of", "window", "horizon_days", "scope",
                         "quality", "work", "volume", "sources", "market"]
    assert (out["definitions_version"], out["scope"]) == ("pilot-0.3.0", "SALE")
    assert out["horizon_days"] == lab.one(
        "SELECT (rules #>> '{freshness_threshold_days,request}')::int "
        "FROM turab.matching_policies WHERE active")
    assert out["window"] == {"from": lab.at(100).isoformat(), "to": lab.at(2).isoformat()}
    assert datetime.datetime.fromisoformat(out["as_of"]) >= lab.now
    whole = lab.report()
    assert whole["window"]["to"] == whole["as_of"], "`to` absent: the instant of the read"


def test_a_row_at_from_is_in_and_a_row_at_to_is_out(lab):
    for ago in (10, 5):
        r, p = lab.request(active=(ago,)), lab.property(created=ago)
        o = lab.opportunity(r, p, created=ago, shared=ago, closed=ago, reason="OTHER",
                            status="CLOSED")
        lab.review(lab.match(r, p, ago=ago), "APPROVED", ago=ago)
        lab.task({"source": "DIAGNOSTIC"}, created=ago)
        lab.pair("UNSURE", ago=ago)
        assert o
    out = lab.report(start=10, end=5)
    assert out["quality"]["opportunities_created"]["total"] == 1
    assert out["quality"]["time_to_first_opportunity"]["started"] == 1
    assert out["quality"]["responses"]["shared"] == 1
    assert out["quality"]["closures"] == [{"reason_code": "OTHER", "count": 1}]
    assert out["work"]["candidate_approval"][0]["approval"]["denominator"] == 1
    assert out["work"]["actionable_unknowns"]["started"] == 1
    assert out["work"]["identity_reviews"]["reviewed"][0]["count"] == 1
    assert out["volume"]["candidate_matches"]["evaluations"] == 1
    assert {k: out["sources"][k]["total"] for k in ("requests", "properties")} == {
        "requests": 1, "properties": 1}
    assert out["sources"]["opportunities"]["by_request"]["total"] == 1


@pytest.mark.parametrize("start, end", [(5, 5), (5, 6), (5, -1), (-1, None)])
def test_a_window_that_is_no_window_is_refused(lab, start, end):
    from turab.services import pilot_report

    with pytest.raises(pilot_report.WindowRefused):
        lab.report(start=start, end=end)


def test_without_an_active_policy_there_is_no_report(lab):
    from turab.services.freshness import NoActiveFreshnessPolicy

    lab.s.execute(text("UPDATE turab.matching_policies SET active = false"))
    with pytest.raises(NoActiveFreshnessPolicy):
        lab.report()


def test_rent_is_out_of_every_number(lab):
    r = lab.request(intent="RENT")
    p = lab.property()
    offer = lab.offer(p, kind="RENT", sources=("BROKER",))
    empty = lab.report()
    o = lab.opportunity(r, p, offer=offer, status="CLOSED", shared=1, closed=1, reason="OTHER")
    lab.response(o, "INTERESTED")
    m = lab.match(r, p)
    lab.review(m, "APPROVED")
    lab.task({"source": "DIAGNOSTIC"}, request=r)
    out = lab.report()
    for part in ("quality", "work", "volume", "sources"):
        assert out[part] == empty[part], part
    assert empty["volume"]["active_properties"] == empty["sources"]["properties"]["total"] == 0


# ======================================================================================
# quality
# ======================================================================================

def test_the_opportunities_created_less_the_duplicates(lab):
    lab.opportunity()
    lab.opportunity(status="SHARED", shared=1)
    lab.opportunity(status="CLOSED", closed=1, reason="OTHER")
    lab.opportunity(status="CLOSED", closed=1, reason="DUPLICATE_OPPORTUNITY_CONSOLIDATED")
    quality = lab.report()["quality"]
    assert quality["opportunities_created"] == {
        "total": 3, "duplicates_consolidated": 1,
        "by_status": {"NEW": 1, "SHARED": 1, "ENGAGED": 0, "CLOSED": 1}}
    assert quality["closures"] == [
        {"reason_code": "DUPLICATE_OPPORTUNITY_CONSOLIDATED", "count": 1},
        {"reason_code": "OTHER", "count": 1}]


def test_the_time_to_the_first_opportunity(lab):
    """Six requests, by hand. Horizon 30 days.

    | active | opportunity | status | |
    |---|---|---|---|
    | 90 and 40 days ago | 80, and 45 | ACTIVE | after 10: the FIRST start and opportunity |
    | 80 | 40, and 10 | ACTIVE | reached after 40: past the horizon |
    | 70 | 68 | CLOSED | reached after 2, and closed since |
    | 60 | none | CLOSED | ended without |
    | 50 | none | ACTIVE | waiting, and past the horizon |
    | 5 | none | ACTIVE | waiting, too recent for the horizon's rate |
    """
    early = lab.request(active=(90, 40))
    lab.opportunity(early, created=80)
    lab.opportunity(early, created=45)
    late = lab.request(active=(80,))
    lab.opportunity(late, created=10)
    lab.opportunity(late, created=40)
    lab.opportunity(lab.request("CLOSED", active=(70,)), created=68)
    lab.request("CLOSED", active=(60,))
    lab.request(active=(50,))
    lab.request(active=(5,))
    lab.request("RAW", active=())
    assert lab.report()["quality"]["time_to_first_opportunity"] == {
        "started": 6, "reached": 3, "waiting": 2, "ended_without": 1,
        "median_hours": Decimal("240.00"), "within_horizon": _rate(2, 5)}


def test_a_request_reactivated_in_the_window_did_not_start_in_it(lab):
    lab.request(active=(90, 10))
    assert lab.report(start=20)["quality"]["time_to_first_opportunity"]["started"] == 0
    assert lab.report(start=20)["sources"]["requests"]["total"] == 0


def test_a_request_still_waiting_never_moves_the_median(lab):
    lab.opportunity(lab.request(active=(50,)), created=49)
    before = lab.report()["quality"]["time_to_first_opportunity"]
    for _ in range(3):
        lab.request(active=(50,))
    after = lab.report()["quality"]["time_to_first_opportunity"]
    assert (before["median_hours"], before["waiting"]) == (Decimal("24.00"), 0)
    assert (after["median_hours"], after["waiting"]) == (Decimal("24.00"), 3)
    assert after["within_horizon"] == _rate(1, 4)


def test_the_latest_answer_counts_once_and_no_answer_lowers_acceptance(lab):
    twice = lab.opportunity(status="ENGAGED", shared=3)
    lab.response(twice, "NOT_SUITABLE", reason="PRICE", ago=2)
    lab.response(twice, "INTERESTED", ago=1)
    refused = lab.opportunity(status="SHARED", shared=3)
    lab.response(refused, "INTERESTED", ago=2)
    lab.response(refused, "NOT_SUITABLE", reason="AREA", ago=1)
    asked = lab.opportunity(status="ENGAGED", shared=3)
    lab.response(asked, "NEED_MORE_INFORMATION")
    for _ in range(3):
        lab.opportunity(status="SHARED", shared=3)
    lab.opportunity()  # never shared: not counted
    assert lab.report()["quality"]["responses"] == {
        "shared": 6, "no_response": 3,
        "latest": {"INTERESTED": 1, "NEED_MORE_INFORMATION": 1, "NOT_SUITABLE": 1},
        "acceptance": {"numerator": 1, "denominator": 6, "rate": Decimal("0.1667")},
        "reasons": [{"response": "INTERESTED", "reason_code": None, "count": 1},
                    {"response": "NEED_MORE_INFORMATION", "reason_code": None, "count": 1},
                    {"response": "NOT_SUITABLE", "reason_code": "AREA", "count": 1}]}


def test_an_opportunity_valid_in_its_column_may_be_stale(lab):
    """Thresholds 30, 30 and 14 days, as its approved match recorded them."""
    lab.opportunity()
    prop = lab.property()
    lab.opportunity(prop=prop, offer=lab.offer(prop, confirmed=15))
    lab.opportunity(lab.request(confirmed=31), lab.property(confirmed=31))
    lab.opportunity(lab.request(confirmed=None), validity="NEEDS_CONFIRMATION")
    lab.opportunity(lab.request(confirmed=31), days=(60, 30, 14))  # its own threshold
    lab.opportunity(lab.request(confirmed=400), status="CLOSED", closed=1, reason="OTHER",
                    validity="INVALID")  # closed: not among the open ones
    assert lab.report()["quality"]["stale"] == {
        "rate": _rate(3, 5), "request": 2, "property": 1, "offer": 1,
        "stored_validity": {"VALID": 4, "NEEDS_CONFIRMATION": 1, "INVALID": 0}}


def test_the_stale_count_is_the_engines_rule_at_the_boundary(lab):
    """`freshness.state@1`: exactly the threshold is fresh. The report reads
    its own instant, so one minute is left on each side."""
    from turab.matching import gates  # noqa: F401  (registers the rules)
    from turab.matching.registry import REGISTRY

    rule = REGISTRY.resolve("freshness.state", "1")
    for seconds in (60, -60):
        ago = 30 - seconds / 86400  # just inside, then just outside, 30 days
        before = lab.report()["quality"]["stale"]["request"]
        lab.opportunity(lab.request(confirmed=ago))
        after = lab.report()["quality"]["stale"]["request"]
        assert (after - before == 1) == (
            rule.evaluate(lab.at(ago), 30, lab.now)["state"] != "FRESH"), seconds


# ======================================================================================
# work
# ======================================================================================

def test_approval_is_over_final_reviews_per_generator(lab):
    r, p = lab.request(), lab.property()
    lab.review(lab.match(r, p), "APPROVED")
    again = lab.match(r, p)
    lab.review(again, "NEED_MORE_INFORMATION", ago=2)
    lab.review(again, "REJECTED", ago=1)
    lab.review(lab.match(r, p), "REJECTED")
    lab.review(lab.match(r, p, by="ANOTHER"), "NEED_MORE_INFORMATION")
    assert lab.report()["work"]["candidate_approval"] == [
        {"generated_by": "ANOTHER", "approval": _rate(0, 0), "need_more_information": 1},
        {"generated_by": "RULE_ENGINE", "approval": _rate(1, 3), "need_more_information": 1}]


def test_an_unknown_is_resolved_only_by_information_obtained(lab):
    diagnostic, review = {"source": "DIAGNOSTIC"}, {"match_review_id": str(uuid.uuid4())}
    lab.task(diagnostic, created=50, outcome="TASK_INFORMATION_OBTAINED", done=48)
    lab.task(review, created=50, outcome="TASK_INFORMATION_OBTAINED", done=10)
    lab.task(diagnostic, created=50, outcome="TASK_INFORMATION_UNAVAILABLE", done=49)
    lab.task(review, created=50, outcome=None, done=49)
    lab.task(diagnostic, created=50, status="CANCELLED")
    lab.task(diagnostic, created=50)
    lab.task(review, created=2)
    lab.task({}, created=50)  # raised by neither: not an unknown
    assert lab.report()["work"]["actionable_unknowns"] == {
        "started": 7, "reached": 2, "waiting": 2, "ended_without": 3,
        "median_hours": Decimal("504.00"), "within_horizon": _rate(1, 6),
        "outcomes": [{"outcome_code": None, "count": 1},
                     {"outcome_code": "TASK_INFORMATION_OBTAINED", "count": 2},
                     {"outcome_code": "TASK_INFORMATION_UNAVAILABLE", "count": 1}]}


def test_identity_reviews_per_version_and_the_pending_now(lab):
    lab.pair("CONFIRMED_SAME", ago=1)
    lab.pair("CONFIRMED_SAME", ago=1)
    lab.pair("UNSURE", ago=1)
    lab.pair("CONFIRMED_DISTINCT", ago=1, version="rules-0.2.0")
    lab.pair("CONFIRMED_SAME", ago=200)
    for _ in range(3):
        lab.pair("PENDING_REVIEW")
    assert lab.report()["work"]["identity_reviews"] == {"pending": 3, "reviewed": [
        {"algorithm_version": "rules-0.2.0", "review_status": "CONFIRMED_DISTINCT", "count": 1},
        {"algorithm_version": "rules-0.3.0", "review_status": "CONFIRMED_SAME", "count": 2},
        {"algorithm_version": "rules-0.3.0", "review_status": "UNSURE", "count": 1}]}


# ======================================================================================
# volume
# ======================================================================================

def test_active_requests_are_qualified_only_while_fresh(lab):
    lab.request(confirmed=1)
    lab.request(confirmed=29)
    lab.request(confirmed=31)
    lab.request(confirmed=None)
    for status in ("RAW", "CONTACTED", "QUALIFIED", "NEEDS_CONFIRMATION", "PAUSED", "CLOSED"):
        lab.request(status, confirmed=1)
    assert lab.report()["volume"]["active_qualified_requests"] == {
        "total": 2, "stale": 1, "never_confirmed": 1}


def test_the_properties_are_the_engines_own(lab):
    """Both counts against `candidates.candidate_set` for a BUY request."""
    from turab.matching.candidates import candidate_set

    canonical = lab.property()
    lab.offer(canonical)
    lab.offer(canonical)  # two offers, one property
    lab.offer(lab.property(alias_of=canonical))
    lab.offer(lab.property(availability="UNAVAILABLE"))
    lab.offer(lab.property(availability="UNKNOWN"))
    lab.offer(lab.property(), status="PAUSED")
    lab.offer(lab.property(), kind="RENT")
    lab.property()
    for mode in ({}, {"availability": "UNAVAILABLE"}, {"alias_of": canonical}):
        lab.property(mode="POTENTIAL", **mode)
    lab.offer(lab.property(mode="POTENTIAL"), status="DRAFT")
    lab.offer(lab.property(mode="POTENTIAL"))
    found = candidate_set(lab.s, lab.request())
    evaluable = {c.property_id for c in found.candidates}
    potential = {e.property_id for e in found.excluded
                 if e.reason.value == "POTENTIAL_WITHOUT_OFFER"}
    volume = lab.report()["volume"]
    assert (volume["active_properties"], volume["potential_properties"]) == (
        len(evaluable), len(potential)) == (3, 1)


def test_one_pair_evaluated_three_times_is_one_pair_by_its_latest(lab):
    r, p = lab.request(), lab.property()
    lab.match(r, p, ago=3, eligibility="ELIGIBLE")
    lab.match(r, p, ago=2, eligibility="NEED_MORE_INFORMATION")
    lab.match(r, lab.property(alias_of=p), ago=1, eligibility="REJECTED")
    lab.match(r, lab.property(), ago=1)
    assert lab.report()["volume"]["candidate_matches"] == {
        "pairs": 2, "evaluations": 4, "by_eligibility": {
            "ELIGIBLE": 1, "REJECTED": 1, "NEED_MORE_INFORMATION": 0, "NEEDS_CONFIRMATION": 0}}


# ======================================================================================
# sources
# ======================================================================================

def _groups(**counts):
    return {**dict.fromkeys(GROUPS, 0), **counts}


def test_a_property_and_its_alias_count_once_with_both_their_sources(lab):
    canonical = lab.property()
    lab.offer(canonical, sources=("FACEBOOK_POST", "FACEBOOK_POST"))
    lab.offer(lab.property(alias_of=canonical), status="WITHDRAWN", sources=("BROKER",))
    lab.offer(lab.property(), sources=("PHONE_CALL", "OUEDKNISS_POST"))
    lab.offer(lab.property(), sources=("PHONE_CALL",))
    lab.offer(lab.property())
    mine = lab.property()
    lab.created_by("property_id", mine, channel="SELF_SERVICE", ago=3)
    lab.created_by("property_id", mine, ago=1)
    staff = lab.property()
    lab.created_by("property_id", staff, ago=3)
    lab.created_by("property_id", staff, channel="SELF_SERVICE", ago=1)  # an update only
    assert lab.report()["sources"]["properties"] == {
        "total": 6, "groups": _groups(FACEBOOK=1, BROKER=1, OTHER=2, SELF_SERVICE=1,
                                      NOT_RECORDED=2),
        "other_kinds": {"OUEDKNISS_POST": 1, "PHONE_CALL": 2}}


def test_a_requests_and_an_opportunitys_origins(lab):
    lead, prop = lab.request(), lab.property()
    lab.lead(lead, "WHATSAPP")
    lab.created_by("request_id", lead, source="WHATSAPP")  # the same origin, once
    form = lab.request()
    lab.created_by("request_id", form, source="USER_FORM")
    lab.lead(lab.request(), "FACEBOOK_POST")  # known by its lead alone
    lab.request()
    offer = lab.offer(prop, sources=("BROKER",))
    lab.opportunity(lead, prop, offer=offer)
    lab.opportunity(lead, lab.property(alias_of=prop), offer=offer)
    lab.opportunity(lead, prop, status="CLOSED", closed=1,
                    reason="DUPLICATE_OPPORTUNITY_CONSOLIDATED")  # not a third
    sources = lab.report()["sources"]
    assert sources["requests"] == {
        "total": 4, "groups": _groups(FACEBOOK=1, WHATSAPP=1, SELF_SERVICE=1, NOT_RECORDED=1),
        "other_kinds": {}}
    assert sources["opportunities"] == {
        "by_request": {"total": 2, "groups": _groups(WHATSAPP=2), "other_kinds": {}},
        "by_property": {"total": 2, "groups": _groups(BROKER=2), "other_kinds": {}}}


def test_every_source_kind_has_a_group(lab):
    kinds = lab.one("SELECT enum_range(NULL::turab.source_kind)::text[]")
    for kind in kinds:
        lab.offer(lab.property(), sources=(kind,))
    out = lab.report()["sources"]["properties"]
    assert out["groups"] == _groups(FACEBOOK=1, WHATSAPP=1, BROKER=1, SELF_SERVICE=1,
                                    OTHER=len(kinds) - 4)
    assert set(out["other_kinds"]) == set(kinds) - {"FACEBOOK_POST", "WHATSAPP", "BROKER",
                                                    "USER_FORM"}


# ======================================================================================
# The operation
# ======================================================================================

@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture
def client(app_engine, sink):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(sink))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


def _get(client, account, **params):
    return client.get(PATH, params=params, headers={"Authorization": f"Bearer {account}"})


def _ok(response):
    assert response.status_code == 200, response.text
    return json.loads(response.text, parse_float=Decimal)


def _now(engine):
    return _one(engine, "SELECT clock_timestamp()").isoformat()


def test_the_addendum_is_bound_and_the_report_is_for_admin_only():
    from turab.auth.contract import build_policy_table

    assert ADDENDUM.exists(), "ADD-SLICE10 does not exist"
    meta = yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["addendum"]
    assert (meta["id"], meta["kind"]) == ("ADD-SLICE10", "ADDITION")
    assert ROOT / meta["delta_document"] == DELTA
    assert meta["delta_sha256"] == hashlib.sha256(DELTA.read_bytes()).hexdigest()
    table = build_policy_table()
    assert [r.value for r in table.get(REPORT).roles] == ["ADMIN"]
    assert not table.get(REPORT).requires_idempotency and len(table) == 85


@pytest.mark.parametrize("who", ["ACC_OPERATOR", "ACC_REVIEWER", "ACC_BRAHIM"])
def test_nobody_else_reads_it(client, ids, who):
    r = _get(client, getattr(ids, who), **{"from": "2026-01-01T00:00:00Z"})
    assert (r.status_code, r.json()["code"]) == (403, "ROLE_NOT_PERMITTED")


@pytest.mark.parametrize("params", [
    {}, {"from": "2026-01-01T00:00:00"}, {"from": "2026-01-01"}, {"from": "1767225600"},
    {"from": "yesterday"}, {"from": "2026-01-01T00:00:00Z", "to": "2026-02-01T00:00:00"},
    {"from": "2026-02-01T00:00:00Z", "to": "2026-01-01T00:00:00Z"},
    {"from": "2026-01-01T00:00:00Z", "to": "2026-01-01T01:00:00+01:00"},
    {"from": "2026-01-01T00:00:00Z", "to": "9998-01-01T00:00:00Z"},
    {"from": "9998-01-01T00:00:00Z"}, {"from": "0001-01-01T00:00:00+14:00"},
    {"from": "2026-01-01T00:00:00Z", "to": "9999-12-31T23:59:59-14:00"},
    {"from": "2026-01-01T00:00:00Z", "until": "2026-02-01T00:00:00Z"}],
    ids=lambda p: "&".join(f"{k}={v}" for k, v in p.items()) or "nothing")
def test_a_window_out_of_shape_is_422(client, ids, params):
    r = _get(client, ids.ACC_ADMIN, **params)
    assert (r.status_code, r.json()["code"]) == (422, "VALIDATION_FAILED"), r.text


def test_without_an_active_policy_the_answer_is_typed(client, engine, ids):
    version = _one(engine, "SELECT version FROM turab.matching_policies WHERE active")
    change = "UPDATE turab.matching_policies SET active = :on WHERE version = :v"
    with engine.begin() as c:
        c.execute(text(change), {"on": False, "v": version})
    try:
        r = _get(client, ids.ACC_ADMIN, **{"from": "2026-01-01T00:00:00Z"})
    finally:
        with engine.begin() as c:
            c.execute(text(change), {"on": True, "v": version})
    assert (r.status_code, r.json()["code"]) == (500, "MATCHING_POLICY_NOT_ACTIVE")


def _schemas():
    return yaml.safe_load(ADDENDUM.read_text(encoding="utf-8"))["components"]["schemas"]


def _conforms(schema, value, path="$"):
    """A closed check of the answer against the addendum's schema."""
    schemas = _schemas()
    while "$ref" in schema:
        schema = schemas[schema["$ref"].rsplit("/", 1)[1]]
    kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    actual = ("null" if value is None else "object" if isinstance(value, dict) else
              "array" if isinstance(value, list) else "integer" if isinstance(value, int) else
              "number" if isinstance(value, Decimal) else "string")
    assert actual in kinds or (actual == "integer" and "number" in kinds), (path, kinds, value)
    if "enum" in schema:
        assert value in schema["enum"], path
    if actual == "object":
        properties = schema.get("properties", {})
        assert set(schema.get("required", ())) <= set(value), path
        extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in properties:
                _conforms(properties[key], item, f"{path}.{key}")
            else:
                assert isinstance(extra, dict), f"{path}.{key} is not declared"
                _conforms(extra, item, f"{path}.{key}")
    if actual == "array":
        for i, item in enumerate(value):
            _conforms(schema["items"], item, f"{path}[{i}]")


def test_the_answer_is_the_contracts_and_names_nobody(client, engine, ids):
    world = _opportunity(client, engine, ids)
    out = _ok(_get(client, ids.ACC_ADMIN, **{"from": "0001-01-01T00:00:00Z"}))
    _conforms({"$ref": "#/components/schemas/PilotReport"}, out)
    assert _one(engine, "SELECT count(*) FROM turab.opportunities WHERE opportunity_id = :o",
                o=world["opportunity"]) == 1

    def leaves(value):
        if isinstance(value, dict):
            return [x for v in value.values() for x in leaves(v)]
        return [x for v in value for x in leaves(v)] if isinstance(value, list) else [value]

    instants = [out.pop("as_of"), *out.pop("window").values()]
    assert all(datetime.datetime.fromisoformat(i).utcoffset() is not None for i in instants)
    # The schema closes the keys; every word left is a code of the system, not of a person.
    codes = {r["code"] for r in _all(engine, "SELECT code FROM turab.reason_codes")}
    versions = {r["v"] for r in _all(engine, """SELECT DISTINCT algorithm_version AS v
                                                  FROM turab.property_identity_candidates""")}
    words = {x for x in leaves(out) if isinstance(x, str)}
    assert words <= codes | versions | {
        "pilot-0.3.0", "SALE", "RULE_ENGINE", "INTERESTED", "NOT_SUITABLE",
        "NEED_MORE_INFORMATION", "CONFIRMED_SAME", "CONFIRMED_DISTINCT", "UNSURE"}, words
    prices = {r["p"] for r in _all(engine, """SELECT asking_price_dzd AS p FROM turab.property_offers
                                               WHERE asking_price_dzd IS NOT NULL""")}
    assert prices and not prices & {x for x in leaves(out) if isinstance(x, (int, Decimal))}


def test_it_is_recorded_once_and_writes_nothing(client, engine, ids, sink):
    def rows():
        """The number of rows of every table."""
        return _all(engine, """
            SELECT relname, (xpath('/row/n/text()', query_to_xml(format(
                       'SELECT count(*) AS n FROM turab.%I', relname), false, true, '')))[1]::text
                   AS n
              FROM pg_stat_user_tables WHERE schemaname = 'turab' ORDER BY relname""")

    before = rows()
    sink.clear()
    _ok(_get(client, ids.ACC_ADMIN, **{"from": "2026-01-01T00:00:00Z",
                                       "to": "2026-02-01T00:00:00Z"}))
    [record] = sink.records
    assert (record.event.value, record.operation_id, record.resource_kind) == (
        "LIST", REPORT, "PILOT_REPORT")
    assert record.extra == {"query_shape": ["from", "to"]} and "2026-01-01" not in repr(record)
    assert rows() == before


# ======================================================================================
# A world built by the real commands
# ======================================================================================

def test_a_world_built_by_the_real_commands(client, engine, ids):
    """Everything after `start` is this test's: one request made ACTIVE, one
    property with one offer, one run, one approval, one share, two answers."""
    start = _now(engine)
    world = _opportunity(client, engine, ids, share=False)
    o = world["opportunity"]

    def post(path, body, account):
        r = client.post(path, json=body, headers={"Authorization": f"Bearer {account}",
                                                  "Idempotency-Key": str(uuid.uuid4())})
        assert r.status_code in (200, 201), r.text

    shared = _ok(_get(client, ids.ACC_ADMIN, **{"from": start}))["quality"]
    assert shared["opportunities_created"]["by_status"]["NEW"] == 1
    assert shared["responses"]["shared"] == 0
    post(f"/opportunities/{o}/share", {}, ids.ACC_OPERATOR)
    post(f"/opportunities/{o}/responses", {"response": "NOT_SUITABLE", "reason_code": "PRICE"},
         ids.ACC_BRAHIM)
    post(f"/opportunities/{o}/responses", {"response": "INTERESTED"}, ids.ACC_BRAHIM)
    out = _ok(_get(client, ids.ACC_ADMIN, **{"from": start}))
    quality = out["quality"]
    assert quality["opportunities_created"] == {
        "total": 1, "duplicates_consolidated": 0,
        "by_status": {"NEW": 0, "SHARED": 0, "ENGAGED": 1, "CLOSED": 0}}
    assert quality["responses"] == {
        "shared": 1, "no_response": 0,
        "latest": {"INTERESTED": 1, "NEED_MORE_INFORMATION": 0, "NOT_SUITABLE": 0},
        "acceptance": {"numerator": 1, "denominator": 1, "rate": 1},
        "reasons": [{"response": "INTERESTED", "reason_code": None, "count": 1}]}
    assert out["work"]["candidate_approval"] == [
        {"generated_by": "RULE_ENGINE", "need_more_information": 0,
         "approval": {"numerator": 1, "denominator": 1, "rate": 1}}]
    assert out["volume"]["candidate_matches"]["by_eligibility"]["ELIGIBLE"] == 1
    assert out["sources"]["opportunities"]["by_request"]["total"] == 1

    post(f"/opportunities/{o}/close", {"reason_code": "OTHER"}, ids.ACC_OPERATOR)
    after = _ok(_get(client, ids.ACC_ADMIN, **{"from": start}))["quality"]
    assert after["closures"] == [{"reason_code": "OTHER", "count": 1}]


def test_the_requests_first_active_is_read_from_the_real_state_command(client, engine, ids):
    start = _now(engine)
    party = _one(engine, "SELECT party_id FROM turab.user_accounts WHERE account_id = :a",
                 a=ids.ACC_BRAHIM)

    def post(path, body):
        r = client.post(path, json=body, headers={
            "Authorization": f"Bearer {ids.ACC_OPERATOR}", "Idempotency-Key": str(uuid.uuid4())})
        assert r.status_code in (200, 201), r.text
        return r.json()

    request = post("/requests", {
        "party_id": str(party), "transaction_intent": "BUY", "intent": "ACTIVE_SEARCH",
        "management_mode": "ASSISTED", "claim_status": "UNCLAIMED"})["request_id"]
    read = lambda: _ok(_get(client, ids.ACC_ADMIN, **{"from": start}))  # noqa: E731
    assert read()["quality"]["time_to_first_opportunity"]["started"] == 0
    for state in ("CONTACTED", "QUALIFIED", "ACTIVE", "PAUSED"):
        post(f"/requests/{request}/state", {"target_status": state})
    out = read()
    assert (out["quality"]["time_to_first_opportunity"]["started"],
            out["quality"]["time_to_first_opportunity"]["waiting"]) == (1, 1)
    assert out["sources"]["requests"]["groups"]["NOT_RECORDED"] == 1, "typed by staff, no source"
