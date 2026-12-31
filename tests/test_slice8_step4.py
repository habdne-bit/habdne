"""Slice 8, step 4: the Direct Interest (G8-7), `POST /interests`.

Ref: the Slice 8 plan (`docs/gate/SLICE_8_PLAN.md`) §5A.5 (the rule, items
1 to 7), §5A.7 (audit), §6.1 rows 2 and 4 (mandatory tests), acceptance 6b,
sequence row 4; the contract's `postInterests` and `InterestCreate`; the
schema's `interests` and `ux_active_interest_per_pair`. Authorized under the
delegation of 2026-12-18 (plan revision 12).

**Isolation.** HTTP tests commit to the shared test database: each test
builds its own location, property, offer, grant and binding, and reads only
what it built. The snapshots read whole tables, which no other test writes
while one runs.

**What each ineligibility test proves.** Each starts from a world that IS
listed (checked through `GET /public/properties`), changes exactly one fact,
and then compares the answer with the answer for a property that does not
exist: status, code, title, detail and every other key but `trace_id`, every
table's content before and after, the idempotency key, the access audit.
A twin world, built alike and left listed, is then answered 201 for the same
caller and party: without that control, a route that did not exist would
pass, since its 404 equals the absent property's (the before record showed
it, and the control was added before delivery).

**Collected on a tree without step 4** (the "before" record): the service
is imported where used, so each test fails on its own, by an assertion or
the missing route.
"""
from __future__ import annotations

import threading
import time
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.test_slice3_public import _ids, _listed_world, _offer, _one, _property, _run
from turab.auth.audit import AccessAuditor, RecordingAuditSink

OPERATION = "postInterests"
PATH = "/interests"


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture
def client(app_engine, sink):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(sink))
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


class _Service:
    """`services/interests.py` and `public_listing.is_listed`, imported where
    used (the before record)."""

    def __getattr__(self, name):
        from turab.services import interests, public_listing
        return getattr(interests if hasattr(interests, name) else public_listing, name)


S = _Service()


# --- helpers ----------------------------------------------------------------------------------

def _post(client, account, party, prop, key=None, body=None):
    headers = {"Idempotency-Key": key or str(uuid.uuid4())}
    if account is not None:
        headers["Authorization"] = f"Bearer {account}"
    return client.post(PATH, headers=headers, json=body if body is not None else {
        "party_id": str(party), "property_id": str(prop)})


def _all(engine, sql, **p):
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), p).mappings()]


def _snapshot(engine):
    """Every table of the schema, its whole content: one digest per table."""
    with engine.connect() as conn:
        tables = conn.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'turab' ORDER BY 1")).scalars().all()
        return {t: conn.execute(text(
            f"SELECT count(*)::text || ':' || md5(coalesce(string_agg(r::text, '|' "
            f"ORDER BY r::text), '')) FROM turab.{t} r")).scalar_one() for t in tables}


def _key_count(engine, key):
    return _one(engine, "SELECT count(*) FROM turab.idempotency_records "
                        "WHERE idempotency_key = :k", k=key)


def _access(sink, start):
    """The access-audit records since `start`, without their time and trace."""
    return [(r.event.value, r.operation_id, r.resource_kind, r.reason_code)
            for r in sink.records[start:]]


def _without_trace(problem):
    return {k: v for k, v in problem.items() if k != "trace_id"}


def _interests(engine, party, prop):
    return _all(engine, """
        SELECT interest_id, status::text AS status, converted_request_id
          FROM turab.interests WHERE party_id = :party AND property_id = :prop
         ORDER BY created_at""", party=party, prop=prop)


def _refusal(client, engine, sink, account, party, prop):
    """One refused call: its body, and proof that it wrote nothing, consumed
    no key, and left this access-audit trace."""
    key = str(uuid.uuid4())
    before, start = _snapshot(engine), len(sink.records)
    response = _post(client, account, party, prop, key)
    assert _snapshot(engine) == before, "a refusal writes nothing, in any table"
    assert _key_count(engine, key) == 0, "a refusal consumes no key"
    return response, _access(sink, start)


def _party(engine):
    return _one(engine, "INSERT INTO turab.parties (kind) VALUES ('PERSON') RETURNING party_id")


def _absent(client, engine, sink, account, party):
    return _refusal(client, engine, sink, account, party, uuid.uuid4())


# --- the frozen operation -----------------------------------------------------------------------

def test_the_route_is_the_frozen_operation(client):
    """The app's own OpenAPI document: one POST on `/interests`, the frozen
    operation id, 201 as its success status."""
    operation = client.app.openapi()["paths"][PATH]
    assert set(operation) == {"post"}
    assert operation["post"]["operationId"] == OPERATION
    assert "201" in operation["post"]["responses"]


def test_interest_already_active_is_a_409_in_the_catalogue():
    from turab.api.problems import _CATALOGUE, ProblemCode

    assert _CATALOGUE[ProblemCode["INTEREST_ALREADY_ACTIVE"]] == (409, "Interest already active")


def test_the_interests_table_is_audited_by_the_command_layer():
    from turab.services.audit_rows import AUDITED_BY_COMMAND

    assert AUDITED_BY_COMMAND.get("interests") == "interest_id"


# --- who may call (x-roles; §5A.5 item 2) ------------------------------------------------------

def test_without_a_token_it_is_401_and_nothing_is_written(client, engine, sink, ids):
    _, pid, *_ = _listed_world(engine, ids)
    response, _ = _refusal(client, engine, sink, None, ids.AMINA, pid)
    assert (response.status_code, response.json()["code"]) == (401, "UNAUTHENTICATED")


def test_a_role_outside_x_roles_is_403_and_nothing_is_written(client, engine, sink, ids):
    _, pid, *_ = _listed_world(engine, ids)
    response, _ = _refusal(client, engine, sink, ids.ACC_REVIEWER, ids.AMINA, pid)
    assert (response.status_code, response.json()["code"]) == (403, "ROLE_NOT_PERMITTED")


def test_a_customer_records_an_interest_for_their_own_party(client, engine, ids):
    _, pid, *_ = _listed_world(engine, ids)
    response = _post(client, ids.ACC_AMINA, ids.AMINA, pid)
    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == {"interest_id", "status"} and body["status"] == "ACTIVE"
    [row] = _interests(engine, ids.AMINA, pid)
    assert (str(row["interest_id"]), row["status"], row["converted_request_id"]) == (
        body["interest_id"], "ACTIVE", None)


def test_a_customer_naming_another_party_is_concealed_as_absent(client, engine, sink, ids):
    """§5A.5 item 2: another party is concealed, `for_denial` with
    `customer_scoped=True`. The body is the absent property's, but for
    `trace_id`; the denial is recorded (party-scope); nothing is written."""
    _, pid, *_ = _listed_world(engine, ids)
    other, denials = _refusal(client, engine, sink, ids.ACC_AMINA, ids.KHADIJA, pid)
    absent, _ = _absent(client, engine, sink, ids.ACC_AMINA, ids.AMINA)
    assert other.status_code == absent.status_code == 404
    assert _without_trace(other.json()) == _without_trace(absent.json())
    assert ("DENIED", "party-scope", "PARTY", "OBJECT_NOT_AUTHORIZED") in denials
    assert _interests(engine, ids.KHADIJA, pid) == []


@pytest.mark.parametrize("account", ["ACC_OPERATOR", "ACC_ADMIN"])
def test_staff_record_an_interest_for_any_party(client, engine, ids, account):
    _, pid, *_ = _listed_world(engine, ids)
    party = _party(engine)
    response = _post(client, getattr(ids, account), party, pid)
    assert (response.status_code, response.json()["status"]) == (201, "ACTIVE"), response.text
    assert len(_interests(engine, party, pid)) == 1


def test_a_party_that_does_not_exist_is_404_for_staff(client, engine, sink, ids):
    _, pid, *_ = _listed_world(engine, ids)
    unknown, _ = _refusal(client, engine, sink, ids.ACC_OPERATOR, uuid.uuid4(), pid)
    absent, _ = _absent(client, engine, sink, ids.ACC_OPERATOR, _party(engine))
    assert unknown.status_code == 404
    assert _without_trace(unknown.json()) == _without_trace(absent.json())
    # The positive control: the same call with a party that exists succeeds,
    # so the two 404s above are the rule's, not a missing route's.
    assert _post(client, ids.ACC_OPERATOR, _party(engine), pid).status_code == 201


# --- eligibility: absent and not eligible are one answer (§5A.5 items 1 and 3; §6.1 row 4) -------

def _not_public(engine, ids, world):
    _run(engine, "UPDATE turab.properties SET supply_mode = 'PRIVATE' WHERE property_id = :p",
         p=world["pid"])


def _no_active_offer(engine, ids, world):
    _run(engine, "UPDATE turab.property_offers SET status = 'PAUSED' WHERE offer_id = :o",
         o=world["offer"])


def _offered_only_for_rent(engine, ids, world):
    """Rent is not published: `docs/gate/C01_PLAN.md`, QC-2 (a)."""
    _run(engine, "UPDATE turab.property_offers SET transaction_type = 'RENT' "
                 "WHERE offer_id = :o", o=world["offer"])


def _binding_revoked(engine, ids, world):
    _run(engine, "UPDATE turab.resource_consent_bindings SET revoked_at = now() "
                 "WHERE consent_binding_id = :b", b=world["binding"])


def _grant_revoked(engine, ids, world):
    _run(engine, "UPDATE turab.consent_grants SET status = 'REVOKED', revoked_at = now() "
                 "WHERE consent_id = :c", c=world["consent"])


def _grant_rescoped(engine, ids, world):
    _run(engine, "UPDATE turab.consent_grants SET scope = 'PRIVATE_MATCHING_ONLY' "
                 "WHERE consent_id = :c", c=world["consent"])


def _r6_p1(engine, ids, world):
    _run(engine, "UPDATE turab.properties SET current_availability = 'TEMPORARILY_UNAVAILABLE' "
                 "WHERE property_id = :p", p=world["pid"])


def _alias(engine, ids, world):
    canonical = _property(engine, world["loc"])
    candidate = _one(engine, """INSERT INTO turab.property_identity_candidates
                                       (property_a_id, property_b_id, review_status)
                                VALUES (:a, :b, 'PENDING_REVIEW')
                                RETURNING identity_candidate_id""", a=world["pid"], b=canonical)
    _run(engine, """INSERT INTO turab.property_identity_aliases
                          (alias_property_id, canonical_property_id,
                           source_identity_candidate_id, resolved_by_account_id)
                    VALUES (:alias, :canon, :c, 'f3000000-0000-4000-8000-000000000002')""",
         alias=world["pid"], canon=canonical, c=candidate)


INELIGIBLE = {
    "not PUBLIC": _not_public,
    "no ACTIVE offer": _no_active_offer,
    "offered only for rent": _offered_only_for_rent,
    "binding revoked": _binding_revoked,
    "grant revoked": _grant_revoked,
    "grant re-scoped": _grant_rescoped,
    "R6-P1": _r6_p1,
    "identity alias": _alias,
}


def _world(engine, ids):
    loc, pid, offer, consent, binding = _listed_world(engine, ids)
    return {"loc": loc, "pid": pid, "offer": offer, "consent": consent, "binding": binding}


@pytest.mark.parametrize("account", ["ACC_AMINA", "ACC_OPERATOR"])
@pytest.mark.parametrize("case", list(INELIGIBLE))
def test_an_ineligible_property_answers_exactly_as_an_absent_one(client, engine, sink, ids,
                                                                case, account):
    """For every caller, customer and staff alike (item 1, applied under the
    delegation). The world is listed first; one fact changes; the answer is
    then the absent property's in every respect but `trace_id`."""
    world, twin = _world(engine, ids), _world(engine, ids)
    assert _ids(client, world["loc"]) == [str(world["pid"])], "the world is listed first"
    INELIGIBLE[case](engine, ids, world)
    assert _ids(client, world["loc"]) == [], "and no longer listed"

    caller = getattr(ids, account)
    ineligible, trace_ineligible = _refusal(client, engine, sink, caller, ids.AMINA, world["pid"])
    absent, trace_absent = _absent(client, engine, sink, caller, ids.AMINA)
    assert ineligible.status_code == absent.status_code == 404
    assert _without_trace(ineligible.json()) == _without_trace(absent.json())
    assert set(ineligible.json()) <= {"type", "title", "status", "code", "trace_id"}, \
        "no detail, no field_errors"
    assert ineligible.json()["code"] == "NOT_FOUND"
    assert trace_ineligible == trace_absent
    assert _interests(engine, ids.AMINA, world["pid"]) == []
    # The positive control: the same caller, the same party, a twin world
    # that differs only by the fact changed above, is answered 201. So the
    # 404s above are the eligibility rule's, not a missing route's.
    assert _post(client, caller, ids.AMINA, twin["pid"]).status_code == 201


@pytest.mark.parametrize("case", list(INELIGIBLE))
def test_is_listed_agrees_with_the_public_list(engine, ids, case):
    """`is_listed` restates `_PAGE`'s rule for one property: before and after
    each change it answers what the list answers."""
    from turab.services.public_listing import list_public_properties

    world = _world(engine, ids)

    def both():
        with Session(engine) as s:
            listed = [r.row["property_id"] for r in list_public_properties(
                s, location_id=world["loc"], property_type=None, page=1, page_size=50)]
            return S.is_listed(s, world["pid"]), world["pid"] in listed

    assert both() == (True, True)
    INELIGIBLE[case](engine, ids, world)
    assert both() == (False, False)
    with Session(engine) as s:
        assert S.is_listed(s, uuid.uuid4()) is False


def test_an_offer_listed_by_another_offer_of_the_property_is_eligible(client, engine, ids):
    """Eligibility is the PROPERTY's: one listable offer suffices, as for the
    list. A second, unconsented offer does not delist it."""
    world = _world(engine, ids)
    _offer(engine, world["pid"], ids.BRAHIM, tx="RENT")
    response = _post(client, ids.ACC_AMINA, ids.AMINA, world["pid"])
    assert response.status_code == 201, response.text


def test_an_interest_written_while_eligible_stays_after_delisting(client, engine, sink, ids):
    """§5A.5 item 1: it records a moment. A later attempt, with a new key,
    is the absent answer, and writes nothing."""
    world = _world(engine, ids)
    first = _post(client, ids.ACC_AMINA, ids.AMINA, world["pid"])
    assert first.status_code == 201, first.text
    _binding_revoked(engine, ids, world)
    [row] = _interests(engine, ids.AMINA, world["pid"])
    assert (str(row["interest_id"]), row["status"]) == (first.json()["interest_id"], "ACTIVE")
    later, _ = _refusal(client, engine, sink, ids.ACC_AMINA, ids.AMINA, world["pid"])
    assert (later.status_code, later.json()["code"]) == (404, "NOT_FOUND")


# --- replay, one ACTIVE per pair, concurrency (§5A.5 items 4 and 5; §6.1 row 2) -----------------

def test_the_same_key_replays_the_first_result(client, engine, ids):
    _, pid, *_ = _listed_world(engine, ids)
    key = str(uuid.uuid4())
    first = _post(client, ids.ACC_AMINA, ids.AMINA, pid, key)
    again = _post(client, ids.ACC_AMINA, ids.AMINA, pid, key)
    assert first.status_code == again.status_code == 201
    assert first.json() == again.json()
    assert len(_interests(engine, ids.AMINA, pid)) == 1


def test_the_same_key_with_another_body_is_a_conflict(client, engine, ids):
    _, pid, *_ = _listed_world(engine, ids)
    _, other, *_ = _listed_world(engine, ids)
    key = str(uuid.uuid4())
    assert _post(client, ids.ACC_AMINA, ids.AMINA, pid, key).status_code == 201
    response = _post(client, ids.ACC_AMINA, ids.AMINA, other, key)
    assert (response.status_code, response.json()["code"]) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _interests(engine, ids.AMINA, other) == []


def test_a_new_key_on_an_active_pair_is_409_and_writes_nothing(client, engine, sink, ids):
    _, pid, *_ = _listed_world(engine, ids)
    assert _post(client, ids.ACC_AMINA, ids.AMINA, pid).status_code == 201
    response, _ = _refusal(client, engine, sink, ids.ACC_AMINA, ids.AMINA, pid)
    assert (response.status_code, response.json()["code"]) == (409, "INTEREST_ALREADY_ACTIVE")
    assert len(_interests(engine, ids.AMINA, pid)) == 1


def test_a_closed_interest_does_not_block_a_new_one(client, engine, ids):
    """The index is partial (`WHERE status = 'ACTIVE'`)."""
    _, pid, *_ = _listed_world(engine, ids)
    assert _post(client, ids.ACC_AMINA, ids.AMINA, pid).status_code == 201
    _run(engine, "UPDATE turab.interests SET status = 'CLOSED' "
                 "WHERE party_id = :party AND property_id = :p", party=ids.AMINA, p=pid)
    assert _post(client, ids.ACC_AMINA, ids.AMINA, pid).status_code == 201
    assert [r["status"] for r in _interests(engine, ids.AMINA, pid)] == ["CLOSED", "ACTIVE"]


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


def _as_actor(session, account):
    session.execute(text("SELECT set_config('app.account_id', :a, true)"), {"a": str(account)})


def test_two_concurrent_inserts_make_one_row_and_one_already_active(engine, ids):
    """Both pass `prepare` (neither sees the other's uncommitted row); the
    second INSERT waits on the first's index entry, and once it commits fails
    23505 on `ux_active_interest_per_pair`, mapped to InterestAlreadyActive."""
    _, pid, *_ = _listed_world(engine, ids)
    outcome: dict = {}

    def second():
        with Session(engine) as other:
            try:
                with other.begin():
                    other.execute(text("SET LOCAL lock_timeout = '10s'"))
                    _as_actor(other, ids.ACC_OPERATOR)
                    eligible = S.prepare(other, party_id=ids.AMINA, property_id=pid)
                    outcome["row"] = S.record(other, eligible)
            except Exception as exc:  # reported by the assertions below
                outcome["error"] = exc

    first = Session(engine)
    try:
        with first.begin():
            _as_actor(first, ids.ACC_OPERATOR)
            row = S.record(first, S.prepare(first, party_id=ids.AMINA, property_id=pid))
            worker = threading.Thread(target=second)
            worker.start()
            _wait_for_a_lock_wait(engine)
        worker.join(15)
    finally:
        first.close()
    assert "row" not in outcome, "a second ACTIVE interest for one pair"
    assert type(outcome.get("error")).__name__ == "InterestAlreadyActive", outcome
    assert [str(r["interest_id"]) for r in _interests(engine, ids.AMINA, pid)] == [
        row["interest_id"]]


def test_over_http_an_insert_racing_an_uncommitted_one_is_409(client, engine, ids):
    """The route's path: an interest of the same pair, inserted and not yet
    committed by another transaction, makes the call wait; once it commits,
    the call answers 409 INTEREST_ALREADY_ACTIVE and its key stays free."""
    _, pid, *_ = _listed_world(engine, ids)
    key, outcome = str(uuid.uuid4()), {}

    def call():
        outcome["response"] = _post(client, ids.ACC_AMINA, ids.AMINA, pid, key)

    with engine.connect() as racing:
        racing.execute(text("INSERT INTO turab.interests (party_id, property_id) "
                            "VALUES (:party, :p)"), {"party": ids.AMINA, "p": pid})
        worker = threading.Thread(target=call)
        worker.start()
        _wait_for_a_lock_wait(engine)
        racing.commit()
    worker.join(15)
    response = outcome["response"]
    assert (response.status_code, response.json()["code"]) == (409, "INTEREST_ALREADY_ACTIVE")
    assert len(_interests(engine, ids.AMINA, pid)) == 1
    assert _key_count(engine, key) == 0


# --- the service's two guards, each on its own ----------------------------------------------------

def test_prepare_refuses_a_party_that_does_not_exist(engine, ids):
    """The party is read first. Without this read the INSERT's foreign key
    would refuse it too, but only after the key is claimed; each guard is
    tested on its own."""
    _, pid, *_ = _listed_world(engine, ids)
    with Session(engine) as s, s.begin():
        with pytest.raises(Exception) as refused:
            S.prepare(s, party_id=uuid.uuid4(), property_id=pid)
    assert type(refused.value).__name__ == "PartyNotFound"


@pytest.mark.parametrize("missing", ["party", "property"])
def test_record_maps_a_row_removed_after_prepare_to_the_absent_answer(engine, ids, missing):
    """A party or property deleted between `prepare` and the INSERT: the
    foreign key refuses it, and the refusal is the absent one, not a 500."""
    _, pid, *_ = _listed_world(engine, ids)
    party = ids.AMINA
    if missing == "party":
        party = uuid.uuid4()
    else:
        pid = uuid.uuid4()
    with Session(engine) as s, s.begin():
        _as_actor(s, ids.ACC_OPERATOR)
        with pytest.raises(Exception) as refused:
            S.record(s, S.Eligible(party_id=party, property_id=pid))
    assert type(refused.value).__name__ == {"party": "PartyNotFound",
                                            "property": "PropertyNotListed"}[missing]


# --- one write, audited, and nothing else (§5A.5 item 6; §5A.7; acceptance 6b) -------------------

def test_one_interest_row_its_audit_row_and_the_key_nothing_else(client, engine, ids):
    """Every table compared: only `interests` (+1), `audit_log` (+1) and
    `idempotency_records` (+1) change. Never a request, a match, a task, an
    opportunity or a thread."""
    _, pid, *_ = _listed_world(engine, ids)
    key = str(uuid.uuid4())
    before = _snapshot(engine)
    response = _post(client, ids.ACC_AMINA, ids.AMINA, pid, key)
    assert response.status_code == 201, response.text
    after = _snapshot(engine)
    changed = {t for t in before if before[t] != after[t]}
    assert changed == {"interests", "audit_log", "idempotency_records"}
    for table in ("interests", "audit_log", "idempotency_records"):
        assert int(after[table].split(":")[0]) == int(before[table].split(":")[0]) + 1, table
    for table in ("requests", "match_candidates", "tasks", "opportunities",
                  "communication_threads"):
        assert table in before and before[table] == after[table], table
    [audit] = _all(engine, """
        SELECT action, actor_account_id, old_row, new_row->>'status' AS status,
               new_row->>'party_id' AS party, new_row->>'property_id' AS property,
               context->>'operation' AS operation
          FROM turab.audit_log WHERE entity_table = 'interests' AND entity_id = :i""",
                   i=response.json()["interest_id"])
    assert audit == {"action": "INSERT", "actor_account_id": ids.ACC_AMINA, "old_row": None,
                     "status": "ACTIVE", "party": str(ids.AMINA), "property": str(pid),
                     "operation": OPERATION}
    assert _key_count(engine, key) == 1


# --- the closed body ---------------------------------------------------------------------------

@pytest.mark.parametrize("body", [
    {"party_id": "P", "property_id": "Q", "note": "x"},
    {"party_id": "P"},
    {"property_id": "Q"},
    {"party_id": "not-a-uuid", "property_id": "Q"},
    {"party_id": None, "property_id": "Q"},
], ids=["unknown key", "no property", "no party", "not a uuid", "null party"])
def test_the_body_is_closed_and_both_ids_are_required(client, engine, sink, ids, body):
    _, pid, *_ = _listed_world(engine, ids)
    concrete = {k: (str(ids.AMINA) if v == "P" else str(pid) if v == "Q" else v)
                for k, v in body.items()}
    key = str(uuid.uuid4())
    before = _snapshot(engine)
    response = _post(client, ids.ACC_AMINA, None, None, key, body=concrete)
    assert (response.status_code, response.json()["code"]) == (422, "VALIDATION_FAILED"), \
        response.text
    assert _snapshot(engine) == before
    assert _key_count(engine, key) == 0
