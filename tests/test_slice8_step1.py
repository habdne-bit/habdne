"""Slice 8, step 1: the attempts record and the lead's status machine (service).

Ref: `docs/gate/SLICE_8_PLAN.md` §5A.1 (the status machine), §5A.2 (the codes),
§6.2a (the races); the approved Delta §3.1 and §3.2; migration `0009`.
Authorized under the delegation of 2026-12-18 (plan revision 12).

`services/lead_workflow.py` is called inside a rolled-back session, except
the lock test, which needs two connections and committed rows. No route
exists yet (step 2).
"""
from __future__ import annotations

import re
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

from turab.services import external_leads as lead_service


class _Workflow:
    """`services/lead_workflow.py`, imported when a test first uses it: at a
    base without the module (the "before" record), each test fails on its own
    instead of the whole file failing to collect (Slice 7 step 2's practice)."""

    def __getattr__(self, name):
        from turab.services import lead_workflow
        return getattr(lead_workflow, name)


W = _Workflow()

NOW = datetime.now(timezone.utc)
OUTCOMES = ("LEAD_NO_ANSWER", "LEAD_REACHED", "LEAD_WRONG_NUMBER", "LEAD_NUMBER_NOT_IN_SERVICE")
ALL = ("DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED", "CONSENT_PENDING",
       "CONSENTED", "PENDING_INFO", "CONVERTED", "DECLINED", "CLOSED")


def _source(session, ids) -> uuid.UUID:
    row = lead_service.capture(
        session, lead_kind="REQUEST",
        source={"kind": "FACEBOOK_POST", "title": "post", "captured_at": "2026-12-01T10:00:00Z"},
        raw_payload={}, created_by_account_id=ids.ACC_OPERATOR)
    return row["source_id"]


def _request(session, ids) -> uuid.UUID:
    from turab.services import requests as request_service
    return request_service.create_request(
        session, party_id=ids.AMINA, transaction_intent="BUY", intent="EXPLORING",
        management_mode="ASSISTED", claim_status="UNCLAIMED",
        created_by_account_id=ids.ACC_OPERATOR)["request_id"]


def _lead(session, ids, status="DISCOVERED") -> uuid.UUID:
    """A lead at `status`, written by INSERT (the trigger guards UPDATE only),
    with what that status needs: a party from CONSENTED on, a LEAD_CLOSURE
    reason when closed, a request when converted."""
    party = ids.AMINA if status in ("CONSENTED", "PENDING_INFO", "CONVERTED") else None
    reason = "LEAD_DUPLICATE" if status in ("DECLINED", "CLOSED") else None
    request = _request(session, ids) if status == "CONVERTED" else None
    return session.execute(
        text("""INSERT INTO turab.external_leads (lead_kind, source_id, status, party_id,
                       close_reason_code, converted_request_id)
                VALUES ('REQUEST', :s, CAST(:st AS turab.external_lead_status), :p, :r, :q)
                RETURNING external_lead_id"""),
        {"s": _source(session, ids), "st": status, "p": party, "r": reason, "q": request}
    ).scalar_one()


def _grant(session, party, *, scope="ASSISTED_ENTRY", status="GRANTED", revoked=False):
    return session.execute(
        text("""INSERT INTO turab.consent_grants (party_id, scope, status, channel,
                       consent_version, granted_at, revoked_at)
                VALUES (:p, CAST(:sc AS turab.consent_scope), CAST(:st AS turab.consent_status),
                        'PHONE_CONFIRMED', 'v1', now() - interval '1 day',
                        CASE WHEN :rv THEN now() END)
                RETURNING consent_id"""),
        {"p": party, "sc": scope, "st": status, "rv": revoked}).scalar_one()


def _row(session, lead):
    return session.execute(
        text("""SELECT status::text AS status, party_id, close_reason_code, last_contact_at
                  FROM turab.external_leads WHERE external_lead_id = :l"""),
        {"l": lead}).mappings().one()


def _attempts(session, lead) -> int:
    return session.execute(text("SELECT count(*) FROM turab.external_lead_contact_attempts "
                                "WHERE external_lead_id = :l"), {"l": lead}).scalar_one()


def _attempt(session, ids, lead, outcome="LEAD_NO_ANSWER", **over):
    args = {"lead_id": lead, "channel": "PHONE", "outcome_code": outcome,
            "occurred_at": NOW - timedelta(minutes=5), "operator_account_id": ids.ACC_OPERATOR}
    args.update(over)
    return W.record_contact_attempt(session, **args)


# --- the attempt: derived status (§5A.1, first table) ----------------------------------------

DERIVED = {"LEAD_NO_ANSWER": "CONTACT_ATTEMPTED", "LEAD_REACHED": "CONTACTED",
           "LEAD_WRONG_NUMBER": "UNREACHABLE", "LEAD_NUMBER_NOT_IN_SERVICE": "UNREACHABLE"}


@pytest.mark.parametrize("before", ["DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE"])
@pytest.mark.parametrize("outcome", OUTCOMES)
def test_an_attempt_derives_the_status_from_its_outcome(session, ids, before, outcome):
    lead = _lead(session, ids, before)
    result = _attempt(session, ids, lead, outcome)
    assert result["lead_status"] == DERIVED[outcome] == _row(session, lead)["status"]
    assert _attempts(session, lead) == 1


@pytest.mark.parametrize("before", ["CONTACTED", "CONSENT_PENDING", "CONSENTED", "PENDING_INFO"])
@pytest.mark.parametrize("outcome", OUTCOMES)
def test_from_contacted_onward_an_attempt_leaves_the_status(session, ids, before, outcome):
    lead = _lead(session, ids, before)
    assert _attempt(session, ids, lead, outcome)["lead_status"] == before
    assert _row(session, lead)["status"] == before and _attempts(session, lead) == 1


@pytest.mark.parametrize("terminal", ["CONVERTED", "DECLINED", "CLOSED"])
def test_an_attempt_on_a_terminal_lead_is_refused_and_writes_nothing(session, ids, terminal):
    lead = _lead(session, ids, terminal)
    with pytest.raises(W.LeadTerminal) as refused:
        _attempt(session, ids, lead)
    assert refused.value.code == "EXTERNAL_LEAD_TERMINAL"
    assert _attempts(session, lead) == 0 and _row(session, lead)["status"] == terminal


def test_last_contact_at_keeps_the_latest_occurrence(session, ids):
    lead = _lead(session, ids)
    later, earlier = NOW - timedelta(minutes=1), NOW - timedelta(hours=2)
    _attempt(session, ids, lead, occurred_at=later)
    _attempt(session, ids, lead, occurred_at=earlier)
    assert _row(session, lead)["last_contact_at"] == later


@pytest.mark.parametrize("over, why", [
    # A day ahead of the module's import, not ten minutes: the full suite runs
    # longer than ten minutes, after which NOW + 10 min is no longer future.
    ({"occurred_at": NOW + timedelta(days=1)}, "future"),
    ({"outcome_code": "LEAD_DUPLICATE"}, "LEAD_CONTACT"),
    ({"outcome_code": "NOT_A_CODE"}, "LEAD_CONTACT"),
    ({"channel": "EMAIL"}, "channel"),
    ({"channel": "WEB"}, "channel"),
], ids=["future", "a closure code", "unknown code", "EMAIL", "WEB"])
def test_an_invalid_attempt_is_refused_and_writes_nothing(session, ids, over, why):
    lead = _lead(session, ids)
    with pytest.raises(W.LeadInputInvalid, match=why):
        _attempt(session, ids, lead, **over)
    assert _attempts(session, lead) == 0 and _row(session, lead)["status"] == "DISCOVERED"


def test_an_unknown_lead_is_refused(session, ids):
    with pytest.raises(lead_service.LeadNotFound):
        _attempt(session, ids, uuid.uuid4())
    with pytest.raises(lead_service.LeadNotFound):
        W.change_lead_status(session, lead_id=uuid.uuid4(), to="CONSENT_PENDING")


# --- the status command (§5A.1, second table) ------------------------------------------------

#: The oracle, written out from plan §5A.1's second table, independent of the
#: module under test: a mutant that adds or drops a move in `COMMAND_MOVES`
#: changes the command, not this list.
NON_TERMINAL = ("DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE", "CONTACTED",
                "CONSENT_PENDING", "CONSENTED", "PENDING_INFO")
TARGETS = ("CLOSED", "CONSENTED", "CONSENT_PENDING", "DECLINED", "PENDING_INFO")
ALLOWED = {("CONTACTED", "CONSENT_PENDING"), ("CONTACTED", "CONSENTED"),
           ("CONSENT_PENDING", "CONSENTED"), ("CONSENTED", "PENDING_INFO")} | {
    (s, t) for s in NON_TERMINAL for t in ("DECLINED", "CLOSED")}


def _args(session, ids, to):
    if to == "CONSENTED":
        return {"party_id": ids.AMINA, "consent_id": _grant(session, ids.AMINA)}
    if to in ("DECLINED", "CLOSED"):
        return {"reason_code": "LEAD_STALE"}
    return {}


@pytest.mark.parametrize("to", TARGETS)
@pytest.mark.parametrize("source", ALL)
def test_the_command_moves_exactly_as_the_table_says(session, ids, source, to):
    lead = _lead(session, ids, source)
    args = _args(session, ids, to)
    if (source, to) in ALLOWED:
        assert W.change_lead_status(session, lead_id=lead, to=to, **args) == {
            "lead_id": lead, "status": to}
        assert _row(session, lead)["status"] == to
    else:
        with pytest.raises(W.TransitionNotAllowed) as refused:
            W.change_lead_status(session, lead_id=lead, to=to, **args)
        assert refused.value.code == "EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED"
        assert _row(session, lead)["status"] == source


def test_the_table_has_eighteen_command_moves():
    """CONTACTED -> CONSENT_PENDING; CONTACTED, CONSENT_PENDING -> CONSENTED;
    CONSENTED -> PENDING_INFO; each of the 7 non-terminal statuses to
    DECLINED and to CLOSED: 1 + 2 + 1 + 7 + 7."""
    assert len(ALLOWED) == 18
    assert {(s, t) for t, sources in W.COMMAND_MOVES.items() for s in sources} == ALLOWED
    assert ("DISCOVERED", "CONVERTED") not in ALLOWED and "CONVERTED" not in W.COMMAND_MOVES


@pytest.mark.parametrize("to", ["CONVERTED", "DISCOVERED", "CONTACTED", "UNREACHABLE"])
def test_a_status_the_command_does_not_set_is_refused(session, ids, to):
    lead = _lead(session, ids, "CONTACTED")
    with pytest.raises(W.LeadInputInvalid, match="does not set|command sets"):
        W.change_lead_status(session, lead_id=lead, to=to)
    assert _row(session, lead)["status"] == "CONTACTED"


def test_consented_records_the_party(session, ids):
    lead = _lead(session, ids, "CONTACTED")
    W.change_lead_status(session, lead_id=lead, to="CONSENTED", party_id=ids.AMINA,
                         consent_id=_grant(session, ids.AMINA))
    assert _row(session, lead)["party_id"] == ids.AMINA


@pytest.mark.parametrize("grant", [
    {"scope": "PUBLIC_LISTING_ALLOWED"}, {"status": "REVOKED", "revoked": True},
    {"status": "REVOKED"}, {"revoked": True}, {"party": "other"}, {"unknown": True},
], ids=["another scope", "revoked", "REVOKED without revoked_at", "revoked_at set",
        "another party", "no such grant"])
def test_consented_needs_a_current_assisted_entry_grant_of_that_party(session, ids, grant):
    lead = _lead(session, ids, "CONSENT_PENDING")
    if grant.get("unknown"):
        consent = uuid.uuid4()
    else:
        party = ids.BRAHIM if grant.get("party") else ids.AMINA
        consent = _grant(session, party, scope=grant.get("scope", "ASSISTED_ENTRY"),
                         status=grant.get("status", "GRANTED"), revoked=grant.get("revoked", False))
    with pytest.raises(W.ConsentNotCurrent) as refused:
        W.change_lead_status(session, lead_id=lead, to="CONSENTED", party_id=ids.AMINA,
                             consent_id=consent)
    assert refused.value.code == "CONSENT_NOT_CURRENT"
    assert _row(session, lead)["status"] == "CONSENT_PENDING"
    assert _row(session, lead)["party_id"] is None


@pytest.mark.parametrize("to, args, why", [
    ("CONSENTED", {}, "requires party_id"),
    ("CONSENTED", {"party_id": "AMINA"}, "requires party_id"),
    ("CONSENT_PENDING", {"party_id": "AMINA"}, "CONSENTED only"),
    ("DECLINED", {}, "requires a reason_code"),
    ("CLOSED", {"reason_code": "LEAD_REACHED"}, "LEAD_CLOSURE"),
    ("CLOSED", {"reason_code": "NOT_A_CODE"}, "LEAD_CLOSURE"),
    ("CONSENT_PENDING", {"reason_code": "LEAD_STALE"}, "DECLINED or CLOSED only"),
], ids=["consented, nothing", "consented, no grant", "a party elsewhere", "declined, no reason",
        "a contact code", "an unknown code", "a reason elsewhere"])
def test_the_commands_inputs_are_refused_before_any_write(session, ids, to, args, why):
    lead = _lead(session, ids, "CONTACTED")
    args = {k: (ids.AMINA if v == "AMINA" else v) for k, v in args.items()}
    with pytest.raises(W.LeadInputInvalid, match=why):
        W.change_lead_status(session, lead_id=lead, to=to, **args)
    row = _row(session, lead)
    assert row["status"] == "CONTACTED" and row["close_reason_code"] is None


def test_a_closure_records_its_reason(session, ids):
    lead = _lead(session, ids, "UNREACHABLE")
    W.change_lead_status(session, lead_id=lead, to="DECLINED", reason_code="LEAD_DECLINED_BY_PERSON")
    assert _row(session, lead)["close_reason_code"] == "LEAD_DECLINED_BY_PERSON"


# --- the inventory (§6.6, Q-B1 (a)): no service statement writes a NULL party ---------------

def test_no_service_statement_writes_a_null_party_to_a_lead():
    """§6.6: "No service path writes a NULL to a terminal lead: an inventory
    of the statements, as G7-19 (ii)". Every statement of `src/` that writes
    `external_leads`, by file; the capture's INSERT starts a lead at
    DISCOVERED; the attempt's UPDATE does not name party_id; the command's
    keeps the lead's party unless a party is given (COALESCE). Since Slice 8
    step 3, a third UPDATE: the conversion's, which does not name party_id
    either (it sets the status and converted_request_id only)."""
    root = Path(__file__).resolve().parents[1] / "src" / "turab"
    found = {}
    for path in sorted(root.rglob("*.py")):
        for m in re.finditer(r"\b(INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+(?:turab\.)?external_leads\b",
                             path.read_text(encoding="utf-8")):
            found.setdefault(path.relative_to(root).as_posix(), []).append(m.group(1).split()[0])
    assert found == {"services/external_leads.py": ["INSERT"],
                     "services/lead_workflow.py": ["UPDATE", "UPDATE", "UPDATE"]}
    source = (root / "services" / "lead_workflow.py").read_text(encoding="utf-8")
    attempt, command, conversion = re.findall(r"UPDATE turab\.external_leads(.*?)WHERE",
                                              source, re.S)
    assert "party_id" not in attempt
    assert "party_id" not in conversion
    assert "party_id = COALESCE(CAST(:p AS uuid), party_id)" in command


# --- the locks (§6.2a) ---------------------------------------------------------------------

def _wait_for_a_lock_wait(engine, timeout=30.0):
    """Until some other backend waits on a lock (pg_stat_activity), or fail."""
    deadline = time.monotonic() + timeout
    with engine.connect() as probe:
        while time.monotonic() < deadline:
            if probe.execute(text("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = "
                                  "'Lock' AND pid <> pg_backend_pid()")).scalar_one():
                return
            probe.rollback()
            time.sleep(0.05)
    raise AssertionError("no backend waited on a lock")


def test_two_attempts_at_once_derive_from_the_committed_status(engine, ids):
    """The lead is read FOR UPDATE: a second attempt waits for the first and
    derives its status from what the first committed (REACHED, then
    NO_ANSWER: the lead stays CONTACTED). Read without the lock, the second
    would derive CONTACT_ATTEMPTED from DISCOVERED and the trigger would
    refuse its write."""
    from sqlalchemy.orm import Session

    with Session(engine) as setup, setup.begin():
        lead = _lead(setup, ids, "DISCOVERED")
    outcome: dict = {}

    def second():
        with Session(engine) as other:
            try:
                with other.begin():
                    other.execute(text("SET LOCAL lock_timeout = '10s'"))
                    outcome["result"] = _attempt(other, ids, lead, "LEAD_NO_ANSWER")
            except Exception as exc:  # reported by the assertion below
                outcome["error"] = exc

    first = Session(engine)
    try:
        with first.begin():
            _attempt(first, ids, lead, "LEAD_REACHED")
            worker = threading.Thread(target=second)
            worker.start()
            _wait_for_a_lock_wait(engine)
        worker.join(15)
        assert "error" not in outcome, outcome.get("error")
        assert outcome["result"]["lead_status"] == "CONTACTED"
        with Session(engine) as check:
            assert _row(check, lead)["status"] == "CONTACTED" and _attempts(check, lead) == 2
    finally:
        first.close()
        with Session(engine) as cleanup, cleanup.begin():
            W.change_lead_status(cleanup, lead_id=lead, to="DECLINED", reason_code="LEAD_STALE")


# A revocation waits for the CONSENTED command (M4).

def test_a_revocation_waits_for_the_consented_command_that_read_the_grant(engine, ids):
    """F8-13, M4: the command reads the grant FOR SHARE. A revoking UPDATE
    from another transaction cannot pass until the command's transaction
    ends: here it times out while the command is open, then passes."""
    from sqlalchemy.orm import Session

    with Session(engine) as setup, setup.begin():
        lead = _lead(setup, ids, "CONTACTED")
        consent = _grant(setup, ids.AMINA)
    command = Session(engine)
    try:
        with command.begin():
            W.change_lead_status(command, lead_id=lead, to="CONSENTED", party_id=ids.AMINA,
                                 consent_id=consent)
            with engine.connect() as other:
                other.execute(text("SET lock_timeout = '300ms'"))
                with pytest.raises((OperationalError, DBAPIError), match="lock timeout"):
                    other.execute(text("""UPDATE turab.consent_grants SET status = 'REVOKED',
                                                 revoked_at = now() WHERE consent_id = :c"""),
                                  {"c": consent})
                other.rollback()
        with engine.begin() as other:
            other.execute(text("SET LOCAL lock_timeout = '2s'"))
            assert other.execute(text("""UPDATE turab.consent_grants SET status = 'REVOKED',
                                               revoked_at = now() WHERE consent_id = :c"""),
                                 {"c": consent}).rowcount == 1
    finally:
        command.close()
        with Session(engine) as cleanup, cleanup.begin():
            W.change_lead_status(cleanup, lead_id=lead, to="DECLINED", reason_code="LEAD_STALE")
