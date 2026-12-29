"""Slice 8, step 5: the four mandatory tests end to end (plan §6.1, §6.4).

Ref: the Slice 8 plan (`docs/gate/SLICE_8_PLAN.md`) §6.1 (the four mandatory
tests, as the approved slices document words them), §3.1 to §3.4 (the rules
they test), §5A.1 (the status machine), §5A.5 (the interest), §5A.6 (the
conversion), §0.4 (what is deferred), §7 (acceptance), sequence row 5.
Authorized under the delegation of 2026-12-18 (plan revision 12).

**What goes over HTTP:** the operations each test proves: the lead's capture
(`postExternalLeads`), its contact attempts and status changes, the
conversion, the claim (`postRecordsClaim`), the interest (`postInterests`)
and the public list (`getPublicProperties`).

**What does not:** the rows the tests start from are set up directly in SQL:
- the fixture accounts and parties `tests/conftest.py` loads;
- through `tests/test_slice8_step2.py`'s helpers, `_party` (a party) and
  `_grant` (a consent grant): TURAB has no operation that records a consent
  grant, so a grant is always a fixture row;
- through `tests/test_slice3_public.py`'s `_listed_world` (a location, a
  PUBLIC property, its ACTIVE offer and the offer's PUBLIC_LISTING_ALLOWED
  binding), and `tests/test_slice8_step4.py`'s ineligibility cases, each one
  UPDATE of one fact.

SQL also reads the results: every table of the schema is compared before
and after (`_snapshot`), so "nothing else was written" is measured, not
assumed.

**Isolation.** HTTP tests commit to the shared test database: each test
builds its own leads, parties, grants and worlds, and reads only what it
built. The whole-schema snapshots hold because no other test writes while
one runs.

**No source text is sent.** The leads are captured without `raw_text` (plan
OQ8-1: its capture is not widened here, and these tests do not exercise it).
"""
from __future__ import annotations

import pathlib
import re
import uuid

import pytest
from fastapi.testclient import TestClient

from tests.test_slice3_public import _ids, _listed_world
from tests.test_slice4_step7 import _all, _exec, _one
from tests.test_slice8_step2 import _grant, _party
from tests.test_slice8_step4 import INELIGIBLE, _key_count, _snapshot, _without_trace, _world
from turab.auth.audit import AccessAuditor, RecordingAuditSink

ROOT = pathlib.Path(__file__).resolve().parents[1]
MINIMAL = {"intent": "EXPLORING", "transaction_intent": "BUY"}

#: What a lead's own workflow may write: the discovery record, its attempts,
#: their audit and the commands' keys. Nothing that is a record.
WORKFLOW_TABLES = {"sources", "external_leads", "external_lead_contact_attempts", "audit_log",
                   "idempotency_records"}
#: The records a discovery must never become by itself (§3.1).
RECORD_TABLES = ("requests", "properties", "property_offers", "party_property_relations",
                 "resource_consent_bindings", "request_criteria", "observations", "claims",
                 "record_claim_events", "interests", "match_candidates", "opportunities")
#: What the REQUEST conversion writes (§5A.6 items 3 to 6), and nothing else.
CONVERSION_TABLES = {"requests", "resource_consent_bindings", "observations", "claims",
                     "external_leads", "audit_log", "idempotency_records"}


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture
def client(app_engine, sink):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(sink))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


# --- the operations, over HTTP -----------------------------------------------------------------

def _headers(account, key=None):
    return {"Authorization": f"Bearer {account}",
            "Idempotency-Key": key or str(uuid.uuid4())}


def _ok(response, status):
    assert response.status_code == status, response.text
    return response.json()


def _capture(client, ids, *, source_kind, lead_kind):
    """`postExternalLeads`: a discovery, as staff capture it; no `raw_text`."""
    return _ok(client.post("/external-leads", headers=_headers(ids.ACC_OPERATOR), json={
        "lead_kind": lead_kind,
        "source": {"kind": source_kind,
                   "external_url": f"https://example.invalid/post/{uuid.uuid4().hex[:12]}",
                   "title": "step 5"}}), 201)


def _attempt(client, ids, lead, outcome):
    return _ok(client.post(f"/external-leads/{lead}/contact-attempts",
                           headers=_headers(ids.ACC_OPERATOR),
                           json={"channel": "PHONE", "outcome_code": outcome,
                                 "occurred_at": "2026-01-01T10:00:00Z"}), 201)["lead_status"]


def _move(client, ids, lead, body):
    return _ok(client.post(f"/external-leads/{lead}/status",
                           headers=_headers(ids.ACC_OPERATOR), json=body), 200)["status"]


def _convert(client, account, lead, party, consent, *, target="REQUEST", key=None):
    payload = dict(MINIMAL) if target == "REQUEST" else {
        "property_type": "LAND", "supply_mode": "PRIVATE", "relation_code": "OWNER_DECLARED"}
    return client.post(f"/external-leads/{lead}/convert", headers=_headers(account, key),
                       json={"party_id": str(party), "consent_id": str(consent),
                             "target": target, "payload": payload})


def _interest(client, account, party, prop, key=None):
    return client.post("/interests", headers=_headers(account, key),
                       json={"party_id": str(party), "property_id": str(prop)})


# --- what is read back, in SQL -----------------------------------------------------------------

def _lead_row(engine, lead):
    [row] = _all(engine, """
        SELECT status::text AS status, party_id, converted_request_id, converted_property_id
          FROM turab.external_leads WHERE external_lead_id = :l""", l=lead)
    return row


def _changed(before, after):
    return {t for t in before if before[t] != after[t]}


def _refused_whole(engine, call, status, code):
    """One refused call: its code, every table unchanged, the key free."""
    key = str(uuid.uuid4())
    before = _snapshot(engine)
    response = call(key)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
    assert _snapshot(engine) == before, "a refusal writes nothing, in any table"
    assert _key_count(engine, key) == 0, "a refusal consumes no key"
    return response.json()


# ==============================================================================================
# Mandatory test 1: "external Facebook/Ouedkniss discovery cannot become active property
# without consent/workflow" (§3.1)
# ==============================================================================================

#: Every status short of CONSENTED a lead reaches through the workflow, and how.
WALK = (("LEAD_NO_ANSWER", "CONTACT_ATTEMPTED"),
        ("LEAD_WRONG_NUMBER", "UNREACHABLE"),
        ("LEAD_REACHED", "CONTACTED"))
CLOSE = {"FACEBOOK_POST": {"to": "DECLINED", "reason_code": "LEAD_DECLINED_BY_PERSON"},
         "OUEDKNISS_POST": {"to": "CLOSED", "reason_code": "LEAD_NOT_RELEVANT"}}


@pytest.mark.parametrize("lead_kind", ["PROPERTY", "REQUEST"])
@pytest.mark.parametrize("source_kind", ["FACEBOOK_POST", "OUEDKNISS_POST"])
def test_mandatory_1_a_discovery_walked_short_of_consent_becomes_no_record(
        client, engine, ids, source_kind, lead_kind):
    """A Facebook and an Ouedkniss discovery, of each kind, captured and walked
    through DISCOVERED, CONTACT_ATTEMPTED, UNREACHABLE, CONTACTED and
    CONSENT_PENDING, then closed. At each status the conversion is refused,
    writing nothing, though its body names a party with a current
    ASSISTED_ENTRY grant: the refusal is the workflow's, not the consent's.
    At the end, of every table only the workflow's own changed: no request,
    property, offer, relation, binding, interest or listing."""
    party = _party(engine)
    consent = _grant(engine, party)
    before = _snapshot(engine)
    expected = "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED"

    lead = _capture(client, ids, source_kind=source_kind, lead_kind=lead_kind)
    assert lead["status"] == "DISCOVERED"
    lead_id = lead["external_lead_id"]
    seen = ["DISCOVERED"]
    for target in ("REQUEST", "PROPERTY"):
        code = expected if target == lead_kind else "EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE"
        _refused_whole(engine, lambda k, t=target: _convert(
            client, ids.ACC_OPERATOR, lead_id, party, consent, target=t, key=k), 409, code)
    for outcome, status in WALK:
        assert _attempt(client, ids, lead_id, outcome) == status
        seen.append(status)
        _refused_whole(engine, lambda k: _convert(
            client, ids.ACC_OPERATOR, lead_id, party, consent, target=lead_kind, key=k), 409, expected)
    assert _move(client, ids, lead_id, {"to": "CONSENT_PENDING"}) == "CONSENT_PENDING"
    seen.append("CONSENT_PENDING")
    _refused_whole(engine, lambda k: _convert(
        client, ids.ACC_OPERATOR, lead_id, party, consent, target=lead_kind, key=k), 409, expected)
    assert seen == ["DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED",
                    "CONSENT_PENDING"]

    closed = CLOSE[source_kind]
    assert _move(client, ids, lead_id, closed) == closed["to"]
    _refused_whole(engine, lambda k: _convert(
        client, ids.ACC_OPERATOR, lead_id, party, consent, target=lead_kind, key=k), 409,
        "EXTERNAL_LEAD_TERMINAL")
    _refused_whole(engine, lambda k: client.post(
        f"/external-leads/{lead_id}/contact-attempts", headers=_headers(ids.ACC_OPERATOR, k),
        json={"channel": "PHONE", "outcome_code": "LEAD_REACHED",
              "occurred_at": "2026-01-01T11:00:00Z"}), 409, "EXTERNAL_LEAD_TERMINAL")

    after = _snapshot(engine)
    assert _changed(before, after) <= WORKFLOW_TABLES, _changed(before, after) - WORKFLOW_TABLES
    for table in RECORD_TABLES:
        assert before[table] == after[table], table
    row = _lead_row(engine, lead_id)
    assert (row["status"], row["party_id"], row["converted_request_id"],
            row["converted_property_id"]) == (closed["to"], None, None, None)


@pytest.mark.parametrize("grant", ["revoked", "re-scoped", "another party's", "none"])
def test_mandatory_1_consent_is_reached_only_with_a_current_grant_of_the_party(
        client, engine, ids, grant):
    """"Without consent": a discovery reached by phone cannot be moved to
    CONSENTED under a grant that is revoked, of another scope, of another
    party, or absent: `409 CONSENT_NOT_CURRENT`, every table unchanged, the
    key free, the lead CONTACTED. The same lead then takes a current
    ASSISTED_ENTRY grant of the party."""
    party = _party(engine)
    consent = {
        "revoked": lambda: _grant(engine, party, status="REVOKED", revoked=True),
        "re-scoped": lambda: _grant(engine, party, scope="PUBLIC_LISTING_ALLOWED"),
        "another party's": lambda: _grant(engine, _party(engine)),
        "none": uuid.uuid4,
    }[grant]()
    lead_id = _capture(client, ids, source_kind="FACEBOOK_POST",
                       lead_kind="REQUEST")["external_lead_id"]
    assert _attempt(client, ids, lead_id, "LEAD_REACHED") == "CONTACTED"
    _refused_whole(engine, lambda k: client.post(
        f"/external-leads/{lead_id}/status", headers=_headers(ids.ACC_OPERATOR, k),
        json={"to": "CONSENTED", "party_id": str(party), "consent_id": str(consent)}),
        409, "CONSENT_NOT_CURRENT")
    assert _lead_row(engine, lead_id)["status"] == "CONTACTED"
    current = _grant(engine, party)
    assert _move(client, ids, lead_id, {"to": "CONSENTED", "party_id": str(party),
                                        "consent_id": str(current)}) == "CONSENTED"


@pytest.mark.parametrize("source_kind", ["FACEBOOK_POST", "OUEDKNISS_POST"])
def test_mandatory_1_a_property_is_made_only_by_consent_and_the_conversion(
        client, engine, ids, source_kind):
    """The workflow's whole length for a PROPERTY discovery: reached, CONSENTED
    under a current grant, PENDING_INFO. Consent alone makes no property; the
    lead never becomes a REQUEST; the conversion makes one property, ASSISTED
    and UNCLAIMED, with no offer: it is not an active listing. (Until
    2026-12-29 no PROPERTY was converted, G3-10 Q-2 (b);
    `tests/test_a03_property_conversion.py` holds the conversion's own tests.)"""
    party = _party(engine)
    consent = _grant(engine, party)
    lead = _capture(client, ids, source_kind=source_kind, lead_kind="PROPERTY")
    lead_id = lead["external_lead_id"]
    before = _snapshot(engine)
    assert _attempt(client, ids, lead_id, "LEAD_REACHED") == "CONTACTED"
    assert _move(client, ids, lead_id, {"to": "CONSENTED", "party_id": str(party),
                                        "consent_id": str(consent)}) == "CONSENTED"
    _refused_whole(engine, lambda k: _convert(
        client, ids.ACC_OPERATOR, lead_id, party, consent, target="REQUEST", key=k),
        409, "EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE")
    assert _move(client, ids, lead_id, {"to": "PENDING_INFO"}) == "PENDING_INFO"
    after = _snapshot(engine)
    assert _changed(before, after) <= WORKFLOW_TABLES
    for table in RECORD_TABLES:
        assert before[table] == after[table], table
    made = _ok(_convert(client, ids.ACC_OPERATOR, lead_id, party, consent,
                        target="PROPERTY"), 201)["property_id"]
    row = _lead_row(engine, lead_id)
    assert (row["status"], row["party_id"], str(row["converted_property_id"])) == (
        "CONVERTED", party, made)
    assert _all(engine, """
        SELECT management_mode::text AS mode, claim_status::text AS claim,
               (SELECT count(*) FROM turab.property_offers o
                 WHERE o.property_id = p.property_id) AS offers
          FROM turab.properties p WHERE property_id = :p""", p=made) == [
        {"mode": "ASSISTED", "claim": "UNCLAIMED", "offers": 0}]


def test_mandatory_1_only_consent_and_the_conversion_make_a_request_and_no_account(
        client, engine, ids):
    """The positive path, so the refusals above are the workflow's: an
    Ouedkniss REQUEST discovery reached, CONSENTED under a current grant,
    converted. Before the conversion no record exists; after it, exactly one
    request, ASSISTED and UNCLAIMED, at the column's default `RAW`: the
    conversion never activates it (§5A.6 item 3). Its consent is bound. Of
    every table only the conversion's own changed: no account, role or
    contact point is made for the party (red-team A03; §3.5, no fake
    accounts; DL-07)."""
    party = _party(engine)
    consent = _grant(engine, party)
    lead_id = _capture(client, ids, source_kind="OUEDKNISS_POST",
                       lead_kind="REQUEST")["external_lead_id"]
    assert _attempt(client, ids, lead_id, "LEAD_REACHED") == "CONTACTED"
    assert _move(client, ids, lead_id, {"to": "CONSENTED", "party_id": str(party),
                                        "consent_id": str(consent)}) == "CONSENTED"
    assert _one(engine, "SELECT count(*) FROM turab.requests WHERE party_id = :p", p=party) == 0
    before = _snapshot(engine)
    converted = _ok(_convert(client, ids.ACC_OPERATOR, lead_id, party, consent), 201)
    assert converted["status"] == "CONVERTED"
    after = _snapshot(engine)
    # The request, its binding, its provenance (one observation and one claim
    # per field given), the lead, their audit and the key: nothing else. No
    # account, role, contact point or login is made for the party (A03).
    assert _changed(before, after) == CONVERSION_TABLES, _changed(before, after)
    for table in ("user_accounts", "user_account_roles", "contact_points",
                  "party_contact_points", "verification_events", "properties", "interests"):
        assert before[table] == after[table], table
    [request] = _all(engine, """
        SELECT request_id, status::text AS status, management_mode::text AS mode,
               claim_status::text AS claim FROM turab.requests WHERE party_id = :p""", p=party)
    assert str(request["request_id"]) == converted["request_id"]
    assert (request["status"], request["mode"], request["claim"]) == (
        "RAW", "ASSISTED", "UNCLAIMED")
    assert _lead_row(engine, lead_id)["converted_request_id"] == request["request_id"]
    assert _all(engine, """
        SELECT purpose::text AS purpose, request_id, property_id, offer_id, revoked_at
          FROM turab.resource_consent_bindings WHERE consent_id = :c""", c=consent) == [
        {"purpose": "ASSISTED_ENTRY", "request_id": request["request_id"], "property_id": None,
         "offer_id": None, "revoked_at": None}]


def test_mandatory_1_consented_is_history_a_grant_revoked_since_refuses_the_conversion(
        client, engine, ids):
    """§5A.1: CONSENTED records that a current grant was seen; it never
    authorizes by itself. The grant revoked after the status was set, the
    conversion is `409 CONSENT_NOT_CURRENT`, writing nothing, and the lead
    keeps its status."""
    party = _party(engine)
    consent = _grant(engine, party)
    lead_id = _capture(client, ids, source_kind="FACEBOOK_POST",
                       lead_kind="REQUEST")["external_lead_id"]
    assert _attempt(client, ids, lead_id, "LEAD_REACHED") == "CONTACTED"
    assert _move(client, ids, lead_id, {"to": "CONSENTED", "party_id": str(party),
                                        "consent_id": str(consent)}) == "CONSENTED"
    _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                  "WHERE consent_id = :c", c=consent)
    _refused_whole(engine, lambda k: _convert(
        client, ids.ACC_OPERATOR, lead_id, party, consent, key=k), 409, "CONSENT_NOT_CURRENT")
    assert _lead_row(engine, lead_id)["status"] == "CONSENTED"


# ==============================================================================================
# Mandatory test 2: "Direct Interest remains INTEREST until explicit REQUEST conversion"
# (§3.2; the explicit conversion: red-team C02, since 2026-12-29)
# ==============================================================================================

def test_mandatory_2_an_interest_on_a_listed_property_stays_an_interest(client, engine, ids):
    """From the public list to the interest, for the customer's own party:
    the property is listed; the interest is one `interests` row, ACTIVE,
    with no `converted_request_id`; of every table only `interests`,
    `audit_log` and `idempotency_records` changed. Its replay answers the
    same and writes nothing; a new key on the pair is `409
    INTEREST_ALREADY_ACTIVE`, writing nothing. Still no request."""
    loc, pid, *_ = _listed_world(engine, ids)
    assert _ids(client, loc) == [str(pid)]
    key = str(uuid.uuid4())
    before = _snapshot(engine)
    first = _ok(_interest(client, ids.ACC_AMINA, ids.AMINA, pid, key), 201)
    after = _snapshot(engine)
    assert _changed(before, after) == {"interests", "audit_log", "idempotency_records"}
    assert first["status"] == "ACTIVE"
    assert _all(engine, """SELECT status::text AS status, converted_request_id
                             FROM turab.interests WHERE interest_id = :i""",
                i=first["interest_id"]) == [{"status": "ACTIVE", "converted_request_id": None}]

    assert _ok(_interest(client, ids.ACC_AMINA, ids.AMINA, pid, key), 201) == first
    assert _snapshot(engine) == after, "the replay writes nothing"
    _refused_whole(engine, lambda k: _interest(client, ids.ACC_AMINA, ids.AMINA, pid, k),
                   409, "INTEREST_ALREADY_ACTIVE")
    for table in ("requests", "request_criteria", "match_candidates", "tasks", "opportunities",
                  "communication_threads"):
        assert before[table] == _snapshot(engine)[table], table


def test_mandatory_2_only_the_explicit_operation_converts_an_interest(client):
    """Acceptance 3: no path makes a request from an interest implicitly. Since C02
    (`docs/gate/C02_A03_PLAN.md`) one operation converts, asked for by id, and one service
    updates an interest (`tests/test_c02_interest_conversion.py`); `POST /interests` still
    only records it."""
    paths = client.app.openapi()["paths"]
    assert {p: sorted(ops) for p, ops in paths.items() if "interest" in p} == {
        "/interests": ["post"], "/interests/{interest_id}/convert-to-request": ["post"]}
    sources = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8")
               for p in sorted((ROOT / "src").rglob("*.py"))}
    for statement in (r"UPDATE\s+turab\.interests\b", r"INSERT\s+INTO\s+turab\.interests\b"):
        assert [n for n, body in sources.items() if re.search(statement, body)] == [
            "src/turab/services/interests.py"], statement
    assert [n for n, body in sources.items() if "interest_service.convert(" in body] == [
        "src/turab/api/routes/interests.py"]


# ==============================================================================================
# Mandatory test 3: "assisted record claim reuses existing domain id" (§3.3; §0.4: not for a
# PROPERTY, G3-2)
# ==============================================================================================

def test_mandatory_3_from_discovery_to_claim_the_request_keeps_its_id(client, engine, ids):
    """The whole chain over HTTP: an Ouedkniss REQUEST discovery captured,
    reached, CONSENTED for the party, converted by staff into an assisted
    request; then claimed by the party's own account. The claim answers the
    converted request's id; the request is the same row, SHARED_MANAGEMENT
    and CLAIMED, with one claim event; no request is added by the claim."""
    consent = _grant(engine, ids.KHADIJA)
    lead_id = _capture(client, ids, source_kind="OUEDKNISS_POST",
                       lead_kind="REQUEST")["external_lead_id"]
    assert _attempt(client, ids, lead_id, "LEAD_REACHED") == "CONTACTED"
    assert _move(client, ids, lead_id, {"to": "CONSENTED", "party_id": str(ids.KHADIJA),
                                        "consent_id": str(consent)}) == "CONSENTED"
    request_id = _ok(_convert(client, ids.ACC_OPERATOR, lead_id, ids.KHADIJA, consent),
                     201)["request_id"]
    total = _one(engine, "SELECT count(*) FROM turab.requests")
    try:
        claimed = _ok(client.post("/records/claim", headers=_headers(ids.ACC_KHADIJA), json={
            "resource_type": "REQUEST", "resource_id": request_id,
            "verification_contact_point_id": str(ids.CP_KHADIJA)}), 200)
        assert claimed["outcome"] == "CLAIMED"
        assert _one(engine, "SELECT count(*) FROM turab.requests") == total, "no copy"
        [row] = _all(engine, """
            SELECT party_id, management_mode::text AS mode, claim_status::text AS claim
              FROM turab.requests WHERE request_id = :r""", r=request_id)
        assert (row["party_id"], row["mode"], row["claim"]) == (
            ids.KHADIJA, "SHARED_MANAGEMENT", "CLAIMED")
        assert _one(engine, "SELECT count(*) FROM turab.record_claim_events "
                            "WHERE request_id = :r", r=request_id) == 1
        assert _lead_row(engine, lead_id)["converted_request_id"] == uuid.UUID(request_id)
    finally:
        # The seeded party's records as they were for the tests that follow,
        # as tests/test_slice8_step3.py undoes its own claim.
        _exec(engine, "DELETE FROM turab.record_claim_events WHERE request_id = :r",
              r=request_id)
        _exec(engine, """UPDATE turab.requests SET management_mode = 'ASSISTED',
                                claim_status = 'UNCLAIMED' WHERE request_id = :r""",
              r=request_id)
        _exec(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                      "WHERE consent_id = :c", c=consent)


def test_mandatory_3_a_property_claim_stays_refused_and_writes_nothing(client, engine, ids):
    """The deferred row (§0.4; G3-2 open): a PROPERTY claim fails closed, `403
    CLAIM_NOT_ELIGIBLE`, and of every table none changed, the key free."""
    problem = _refused_whole(engine, lambda k: client.post(
        "/records/claim", headers=_headers(ids.ACC_AMINA, k), json={
            "resource_type": "PROPERTY", "resource_id": str(ids.ASSISTED_APARTMENT),
            "verification_contact_point_id": str(ids.CP_AMINA)}), 403, "CLAIM_NOT_ELIGIBLE")
    assert "not been decided" in problem["detail"]


# ==============================================================================================
# Mandatory test 4: "public browsing requires publication eligibility, not supply_mode=PUBLIC
# alone" (§3.4; acceptance 6b)
# ==============================================================================================

@pytest.mark.parametrize("case", list(INELIGIBLE))
def test_mandatory_4_the_list_and_the_interest_agree_and_public_alone_is_not_enough(
        client, engine, ids, case):
    """One world listed, one fact changed. The public list then omits the
    property and the interest answers exactly as for a property that does
    not exist (every key but `trace_id`; every table unchanged; the key
    free). For every case but "not PUBLIC" the property is still
    `supply_mode = 'PUBLIC'`: PUBLIC alone lists nothing. The twin world,
    unchanged, stays listed and takes an interest."""
    world, twin = _world(engine, ids), _world(engine, ids)
    assert _ids(client, world["loc"]) == [str(world["pid"])]
    INELIGIBLE[case](engine, ids, world)
    assert _ids(client, world["loc"]) == []
    supply = _one(engine, "SELECT supply_mode::text FROM turab.properties "
                          "WHERE property_id = :p", p=world["pid"])
    assert supply == ("PRIVATE" if case == "not PUBLIC" else "PUBLIC")

    ineligible = _refused_whole(engine, lambda k: _interest(
        client, ids.ACC_AMINA, ids.AMINA, world["pid"], k), 404, "NOT_FOUND")
    absent = _refused_whole(engine, lambda k: _interest(
        client, ids.ACC_AMINA, ids.AMINA, uuid.uuid4(), k), 404, "NOT_FOUND")
    assert _without_trace(ineligible) == _without_trace(absent)

    assert _ids(client, twin["loc"]) == [str(twin["pid"])]
    assert _interest(client, ids.ACC_AMINA, ids.AMINA, twin["pid"]).status_code == 201
