"""J03, `docs/gate/J03_PLAN.md` §6: archived content is read only while the consent it was
stored under stands and its period has not passed.

Both readers are asked over HTTP: a party's timeline and a thread's summary. The period is
reached by writing a message with an earlier `created_at`, by SQL: no command can. This tests
the reading alone: nothing here is erased.
"""
from __future__ import annotations

import json
import uuid

import pytest
from sqlalchemy import text

from tests.test_slice4_step7 import _exec, _one
from tests.test_slice7_step2 import (
    _archive_consent, _headers, _message, _new_thread, _ok, _party, _stored, client, sink)  # noqa: F401
from tests.test_slice7_step3 import KEY, _messages, _msg, _post, _whatsapp
from turab.services import retention

AT = "2026-10-25T10:00:00Z"
#: Words the summary's rules read a fact from, so that a body it reads is seen.
BODY = "السعر 9000000 دج"
MEDIA = "media://j03"


def _binding(engine, thread):
    return str(_one(engine, "SELECT consent_binding_id FROM turab.resource_consent_bindings "
                            "WHERE thread_id = :t ORDER BY bound_at DESC LIMIT 1", t=thread))


def _revoke(client, ids, consent):  # noqa: F811
    _ok(client.post(f"/consents/{consent}/revoke", json={"reason": "j03"},
                    headers=_headers(ids.ACC_OPERATOR)), 200)


def _send(client, ids, thread):  # noqa: F811
    return _ok(_message(client, thread, {"direction": "OUTBOUND", "occurred_at": AT,
                                         "body_text": BODY, "media_ref": MEDIA},
                        ids.ACC_OPERATOR))["message_id"]


def _shown(client, ids, party, thread):  # noqa: F811
    """{message: its item}, and the summary, as the staff read them now."""
    head = {"Authorization": f"Bearer {ids.ACC_OPERATOR}"}
    timeline = client.get(f"/parties/{party}/timeline", headers=head)
    summary = client.get(f"/communication/threads/{thread}/summary", headers=head)
    assert timeline.status_code == summary.status_code == 200
    return ({i["message"]["message_id"]: i["message"] for i in timeline.json()["items"]
             if "message" in i}, summary.json())


def _aged(engine, thread, age, body=BODY):
    """A message stored `age` ago, with its interaction, under the thread's consent."""
    message = str(_one(engine, f"""
        INSERT INTO turab.communication_messages
               (thread_id, direction, body_text, occurred_at, created_at, metadata)
        VALUES (:t, 'OUTBOUND', :b, now(), now() - {age}, CAST(:m AS jsonb))
        RETURNING message_id""", t=thread, b=body, m=json.dumps(
            {"content_archived": True, "consent_binding_id": _binding(engine, thread)})))
    _exec(engine, """INSERT INTO turab.interactions (interaction_type, thread_id, party_id,
                                                     summary, occurred_at, metadata)
                     SELECT 'NOTE', t.thread_id, t.party_id, 'j03', now(),
                            jsonb_build_object('message_id', CAST(:m AS text))
                       FROM turab.communication_threads t WHERE t.thread_id = :t""",
          m=message, t=thread)
    return message


@pytest.fixture(autouse=True)
def _summary_on(monkeypatch):
    monkeypatch.setenv("TURAB_AI_ASSISTANCE", "on")


@pytest.fixture
def talk(client, engine, ids):  # noqa: F811
    party = _party(engine)
    thread = _new_thread(client, ids, engine, party=party)
    return party, thread, _archive_consent(engine, party, thread)


def test_the_rule_is_the_one_approved():
    """QJ-1 (a), QJ-2 (a). Another period is another version, and another approval."""
    assert (retention.VERSION, retention.CONTENT_PERIOD.days,
            retention.ERASE_WITHIN.days) == ("retention-0.1.0", 365, 10)


def test_a_staff_message_records_the_consent_it_was_stored_under(client, engine, ids, talk):  # noqa: F811
    _, thread, _ = talk
    row = _stored(engine, _send(client, ids, thread))
    assert row["metadata"] == {"content_archived": True,
                               "consent_binding_id": _binding(engine, thread)}


def test_a_webhook_message_records_it_too(client, engine, ids, monkeypatch):  # noqa: F811
    monkeypatch.setenv("TURAB_RELAY_SIGNING_SECRET", KEY)
    party = _party(engine)
    thread, ref = _whatsapp(client, ids, engine, party=party)
    _archive_consent(engine, party, thread)
    envelope = _msg(ref, body=BODY)
    assert _post(client, envelope).status_code == 200
    [m] = _messages(engine, envelope["payload"]["external_message_ref"])
    assert m["metadata"]["consent_binding_id"] == _binding(engine, thread)


def test_a_message_without_content_names_no_consent(client, engine, ids, talk):  # noqa: F811
    _, thread, _ = talk
    sent = _ok(_message(client, thread, {"direction": "OUTBOUND", "occurred_at": AT},
                        ids.ACC_OPERATOR))
    assert _stored(engine, sent["message_id"])["metadata"] == {"content_archived": False}


def test_a_revocation_hides_the_content_from_both_readers_at_once(client, engine, ids, talk):  # noqa: F811
    party, thread, consent = talk
    message = _send(client, ids, thread)
    items, summary = _shown(client, ids, party, thread)
    before = items[message]
    assert (before["body_text"], before["media_ref"], before["content_archived"]) == (
        BODY, MEDIA, True)
    assert summary["content"] == "READ" and summary["facts"]

    _revoke(client, ids, consent)

    items, summary = _shown(client, ids, party, thread)
    assert items[message] == {k: v for k, v in before.items()
                              if k not in ("body_text", "media_ref")} | {
                                  "content_archived": False}, "every other field still shows"
    assert (summary["content"], summary["facts"], summary["messages"]["outbound"]) == (
        "NO_CONSENT", [], 1)
    assert _stored(engine, message)["body_text"] == BODY, "hidden, not yet erased"


def test_a_revoked_binding_hides_it_as_a_revoked_grant_does(client, engine, ids, talk):  # noqa: F811
    party, thread, _ = talk
    message = _send(client, ids, thread)
    _exec(engine, "UPDATE turab.resource_consent_bindings SET revoked_at = now() "
                  "WHERE thread_id = :t", t=thread)
    items, summary = _shown(client, ids, party, thread)
    assert "body_text" not in items[message] and summary["facts"] == []


def test_a_new_consent_does_not_bring_back_what_a_revoked_one_covered(client, engine, ids,  # noqa: F811
                                                                     talk):
    party, thread, consent = talk
    old = _send(client, ids, thread)
    _revoke(client, ids, consent)
    _archive_consent(engine, party, thread)
    items, summary = _shown(client, ids, party, thread)
    assert "body_text" not in items[old]
    assert (summary["content"], summary["facts"]) == ("NONE", [])

    new = _send(client, ids, thread)
    items, summary = _shown(client, ids, party, thread)
    assert items[new]["body_text"] == BODY and "body_text" not in items[old]
    assert summary["content"] == "READ"


def test_a_message_is_stored_under_the_newest_of_two_consents(client, engine, ids, talk):  # noqa: F811
    """So that a renewal followed by revoking the older consent hides nothing new."""
    party, thread, older = talk
    _archive_consent(engine, party, thread)
    _exec(engine, "UPDATE turab.resource_consent_bindings SET bound_at = now() - interval "
                  "'2 hours' WHERE consent_id = :c", c=older)
    message = _send(client, ids, thread)
    _revoke(client, ids, older)
    assert _shown(client, ids, party, thread)[0][message]["body_text"] == BODY


@pytest.mark.parametrize("age, readable", [
    ("interval '8760 hours' - interval '1 minute'", True),
    ("interval '8760 hours' + interval '1 second'", False)])
def test_the_period_ends_the_reading_in_both(client, engine, ids, talk, age, readable):  # noqa: F811
    """365 days, counted from the storing."""
    party, thread, _ = talk
    message = _aged(engine, thread, f"({age})")
    items, summary = _shown(client, ids, party, thread)
    assert ("body_text" in items[message]) is readable
    assert items[message]["content_archived"] is readable
    assert summary["content"] == ("READ" if readable else "NONE")


def test_the_period_does_not_count_from_the_senders_time(client, engine, ids, talk):  # noqa: F811
    """`occurred_at` comes from outside; a future one would extend the period."""
    party, thread, _ = talk
    message = _aged(engine, thread, "interval '8761 hours'")
    assert "body_text" not in _shown(client, ids, party, thread)[0][message]


@pytest.mark.parametrize("named", [None, "not-a-uuid", str(uuid.uuid4())])
def test_content_that_names_no_standing_consent_is_not_read(client, engine, ids, talk, named):  # noqa: F811
    party, thread, _ = talk
    message = _aged(engine, thread, "interval '0'")
    meta = {"content_archived": True} | ({"consent_binding_id": named} if named else {})
    with engine.begin() as c:
        c.execute(text("ALTER TABLE turab.communication_messages DISABLE TRIGGER USER"))
        c.execute(text("UPDATE turab.communication_messages SET metadata = CAST(:m AS jsonb) "
                       "WHERE message_id = :i"),
                  {"m": json.dumps(meta), "i": message})
        c.execute(text("ALTER TABLE turab.communication_messages ENABLE TRIGGER USER"))
    items, summary = _shown(client, ids, party, thread)
    assert "body_text" not in items[message] and summary["content"] == "NONE"


def test_a_consent_bound_to_another_thread_does_not_cover_it(client, engine, ids, talk):  # noqa: F811
    party, thread, _ = talk
    other = _new_thread(client, ids, engine, party=party)
    _archive_consent(engine, party, other)
    message = str(_one(engine, """
        INSERT INTO turab.communication_messages (thread_id, direction, body_text, occurred_at,
                                                  metadata)
        VALUES (:t, 'OUTBOUND', :b, now(), CAST(:m AS jsonb)) RETURNING message_id""",
        t=thread, b=BODY, m=json.dumps({"content_archived": True,
                                        "consent_binding_id": _binding(engine, other)})))
    assert message
    assert _shown(client, ids, party, thread)[1]["content"] == "NONE"
