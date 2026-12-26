"""Migration 0012: the customer's answers are kept as given, and their reasons.

Ref: `docs/gate/SLICE_10_PLAN.md` §5.1; Developer Reference Spec v0.1 §20, §28
("Request feedback"). The database is the second layer: these tests write by
SQL, past the service (`tests/test_slice10_step1.py` is the first).

Not K06 (EN-02): the application role is a superuser that owns every table.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "db" / "migrations" / "versions" / "0012_opportunity_responses.py"
IMMUTABLE = "append-only|immutable|history"
#: Spec §28, "Request feedback", less OTHER, which the frozen seed holds.
CODES = {"PRICE": ("السعر", "Price"), "LOCATION": ("الموقع", "Location"),
         "AREA": ("المساحة", "Area"), "CONDITION": ("الحالة", "Condition"),
         "DOCUMENT": ("الوثيقة", "Document")}


def _one(session, sql, **p):
    return session.execute(text(sql), p).scalar_one()


def _refused(session, sql, match, **p):
    savepoint = session.begin_nested()
    with pytest.raises(DBAPIError, match=match):
        session.execute(text(sql), p)
    savepoint.rollback()


@pytest.fixture
def world(session, ids):
    """An opportunity by SQL, its triggers passed over: only the guard on its
    ANSWERS is measured here. The step's service tests build a real one."""
    session.execute(text("SET LOCAL session_replication_role = replica"))
    opportunity = _one(session, """
        INSERT INTO turab.opportunities (request_id, property_id, approved_match_id,
                                         sharing_scope, why_real, created_by_account_id)
        VALUES (:r, :p, gen_random_uuid(), 'SUMMARY_ONLY', '{}', :a)
        RETURNING opportunity_id""", r=ids.REQ_AMINA, p=ids.CLAIMED_HOUSE, a=ids.ACC_REVIEWER)
    session.execute(text("SET LOCAL session_replication_role = origin"))
    party = _one(session, "INSERT INTO turab.parties (kind, display_name) "
                          "VALUES ('PERSON', 'fixture') RETURNING party_id")
    return {"o": opportunity, "party": party}


ANSWER = """INSERT INTO turab.opportunity_responses
                (opportunity_id, party_id, response, reason_code, comment)
            VALUES (:o, :party, 'NOT_SUITABLE', :c, 'as given')
            RETURNING opportunity_response_id"""


@pytest.mark.parametrize("assignment", [
    "response = 'INTERESTED'", "reason_code = NULL", "comment = 'rewritten'",
    "comment = NULL", "party_id = NULL", "responded_at = responded_at - interval '1 day'"])
def test_an_answer_cannot_be_rewritten(session, world, assignment):
    answer = _one(session, ANSWER, **world, c="OTHER")
    _refused(session, f"UPDATE turab.opportunity_responses SET {assignment} "
                      "WHERE opportunity_response_id = :i", IMMUTABLE, i=answer)


def test_an_answer_cannot_be_deleted(session, world):
    answer = _one(session, ANSWER, **world, c="OTHER")
    _refused(session, "DELETE FROM turab.opportunity_responses "
                      "WHERE opportunity_response_id = :i", IMMUTABLE, i=answer)


def test_an_answer_can_be_followed_by_another(session, world):
    _one(session, ANSWER, **world, c="OTHER")
    _one(session, ANSWER, **world, c=None)
    assert _one(session, "SELECT count(*) FROM turab.opportunity_responses "
                         "WHERE opportunity_id = :o", o=world["o"]) == 2


def test_the_party_who_answered_is_kept(session, world):
    """The plan's stated consequence: the FK's ON DELETE SET NULL is an UPDATE
    of the answer, so the party's DELETE is refused."""
    _one(session, ANSWER, **world, c="OTHER")
    _refused(session, "DELETE FROM turab.parties WHERE party_id = :p", IMMUTABLE,
             p=world["party"])


def test_the_five_feedback_codes_are_seeded_exactly(session):
    rows = session.execute(text("SELECT code, label_ar, label_en, active FROM turab.reason_codes "
                                "WHERE category = 'REQUEST_FEEDBACK'")).all()
    assert {r.code: (r.label_ar, r.label_en) for r in rows} == CODES
    assert all(r.active for r in rows)


def test_other_is_the_frozen_seeds_row_unchanged(session):
    row = session.execute(text("SELECT category, label_en, active FROM turab.reason_codes "
                               "WHERE code = 'OTHER'")).one()
    assert (row.category, row.active) == ("GENERAL", True)


@pytest.mark.parametrize("code", sorted(CODES))
def test_an_answer_accepts_each_feedback_code(session, world, code):
    _one(session, ANSWER, **world, c=code)


def test_the_downgrade_is_refused():
    spec = importlib.util.spec_from_file_location("m0012", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert (module.revision, module.down_revision) == ("0012_opportunity_responses",
                                                       "0011_deferred_rows")
    with pytest.raises(RuntimeError, match="0012 has no downgrade"):
        module.downgrade()
