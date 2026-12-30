"""Red-team J03, how long archived content is kept: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_j03.py [R1 G1 P1 E1 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of `docs/gate/J03_PLAN.md` in the file that carries it:
R the reading, G the guard of migration 0014, P the application's privilege, E the command.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

RULE = "src/turab/services/retention.py"
SAID = "src/turab/services/communication.py"
HOOK = "src/turab/services/webhooks.py"
LINE = "src/turab/services/timeline.py"
SUMMARY = "src/turab/services/thread_summary.py"
MIG = "db/migrations/versions/0014_content_erasure.py"
ROLE = "src/turab/db/app_role.py"
CMD = "db/ops/erase_archived_content.py"

R_TESTS = "tests/test_j03_reading.py"
G_TESTS = "tests/test_migration_0014_content_erasure.py"
E_TESTS = "tests/test_j03_erasure.py"

GAINS = "     AND NEW.metadata = OLD.metadata || jsonb_build_object('content_archived', false,\n"

MUTATIONS = [
 # --- the reading ------------------------------------------------------------------------------
 ("R1 a period twice as long", RULE, "CONTENT_PERIOD = timedelta(days=365)",
  "CONTENT_PERIOD = timedelta(days=730)", R_TESTS),
 ("R2 the period never ends the reading", RULE, "        AND NOT {PERIOD_ENDED} AND {COVERED}",
  "        AND {COVERED}", R_TESTS),
 ("R3 the period counted from the sender's time", RULE,
  'PERIOD_ENDED = f"m.created_at <=', 'PERIOD_ENDED = f"m.occurred_at <=', R_TESTS),
 ("R4 the consent not asked", RULE, "{PERIOD_ENDED} AND {COVERED})", "{PERIOD_ENDED})", R_TESTS),
 ("R5 any consent of the thread will do", RULE,
  "WHERE b.consent_binding_id::text = m.metadata->>'consent_binding_id'\n"
  "           AND b.thread_id = m.thread_id AND",
  "WHERE b.thread_id = m.thread_id AND", R_TESTS),
 ("R6 a consent of another thread will do", RULE, "           AND b.thread_id = m.thread_id AND",
  "           AND", R_TESTS),
 ("R7 a revoked binding still reads", RULE,
  "           AND b.revoked_at IS NULL AND g.status", "           AND g.status", R_TESTS),
 ("R8 a revoked grant still reads", RULE,
  "AND b.revoked_at IS NULL AND g.status = 'GRANTED')", "AND b.revoked_at IS NULL)", R_TESTS),
 ("R9 the timeline by the old flag alone", LINE, "{READABLE} AS m_content_archived",
  "COALESCE((m.metadata->>'content_archived')::boolean, false) AS m_content_archived", R_TESTS),
 ("R10 the summary by the old flag alone", SUMMARY, "CASE WHEN {READABLE} THEN",
  "CASE WHEN (m.metadata->>'content_archived')::boolean THEN", R_TESTS),
 ("R11 stored under the oldest of two consents", SAID, "ORDER BY b.bound_at DESC",
  "ORDER BY b.bound_at", R_TESTS),
 ("R12 the staff's message names no consent", SAID,
  'return {"content_archived": True, "consent_binding_id": str(binding)}',
  'return {"content_archived": True}', R_TESTS),
 ("R13 the webhook's message names no consent", HOOK, "metadata |= archive_metadata(binding)",
  'metadata["content_archived"] = True', R_TESTS),

 # --- the guard --------------------------------------------------------------------------------
 ("G1 a second erasure", MIG,
  "  IF (OLD.body_text IS NOT NULL OR OLD.media_ref IS NOT NULL)\n     AND NEW", "  IF NEW",
  G_TESTS),
 ("G2 a message with media alone not erased", MIG,
  "(OLD.body_text IS NOT NULL OR OLD.media_ref IS NOT NULL)", "(OLD.body_text IS NOT NULL)",
  G_TESTS),
 ("G3 the media may stay", MIG, "NEW.body_text IS NULL AND NEW.media_ref IS NULL",
  "NEW.body_text IS NULL", G_TESTS),
 ("G4 the text may be another", MIG, "NEW.body_text IS NULL AND NEW.media_ref IS NULL",
  "NEW.media_ref IS NULL", G_TESTS),
 ("G5 any reason", MIG, "NEW.metadata->>'content_erased_reason' IN "
  "('PERIOD_ENDED', 'CONSENT_REVOKED')", "true", G_TESTS),
 ("G6 any metadata with it", MIG, GAINS,
  "     AND NEW.metadata IS DISTINCT FROM jsonb_build_object('content_archived', false,\n",
  G_TESTS),
 ("G7 any time", MIG, "           'content_erased_at', now())",
  "           'content_erased_at', NEW.metadata->'content_erased_at')", G_TESTS),
 ("G8 still marked archived", MIG, "jsonb_build_object('content_archived', false,",
  "jsonb_build_object('content_archived', NEW.metadata->'content_archived',", G_TESTS),
 ("G9 the content comes back", MIG, "      NEW.direction, NEW.message_type, NEW.body_text, "
  "NEW.media_ref,", "      NEW.direction, NEW.message_type, OLD.body_text, OLD.media_ref,",
  G_TESTS),
 ("G10 the downgrade forgets what was erased", MIG, "  IF n > 0 THEN", "  IF false THEN", G_TESTS),
 ("G11 an erasure changes the direction too", MIG,
  "NEW.external_message_ref, NEW.direction,\n          NEW.message_type",
  "NEW.external_message_ref, OLD.direction,\n          NEW.message_type", G_TESTS),
 ("G12 an erasure changes the type too", MIG, "          NEW.message_type, NEW.delivery_status",
  "          OLD.message_type, NEW.delivery_status", G_TESTS),
 ("G13 an erasure changes the delivery status too", MIG,
  "          NEW.message_type, NEW.delivery_status", "          NEW.message_type, "
  "OLD.delivery_status", G_TESTS),
 ("G14 an erasure changes when it occurred too", MIG,
  "NEW.delivery_status, NEW.occurred_at, NEW.sent_by_account_id",
  "NEW.delivery_status, OLD.occurred_at, NEW.sent_by_account_id", G_TESTS),
 ("G15 an erasure changes when it was stored too", MIG,
  "          NEW.created_at)\n         IS NOT", "          OLD.created_at)\n         IS NOT",
  G_TESTS),
 ("G16 an erasure moves the message to another thread", MIG,
  "     AND (NEW.message_id, NEW.thread_id,", "     AND (NEW.message_id, OLD.thread_id,", G_TESTS),
 ("G17 an erasure changes the sender too", MIG,
  "NEW.occurred_at, NEW.sent_by_account_id,\n          NEW.created_at",
  "NEW.occurred_at, OLD.sent_by_account_id,\n          NEW.created_at", G_TESTS),
 ("G18 an erasure changes the id too", MIG,
  "     AND (NEW.message_id, NEW.thread_id,", "     AND (OLD.message_id, NEW.thread_id,", G_TESTS),
 ("G19 an erasure changes the provider's reference too", MIG,
  "NEW.provider, NEW.external_message_ref, NEW.direction,\n          NEW.message_type",
  "NEW.provider, OLD.external_message_ref, NEW.direction,\n          NEW.message_type", G_TESTS),
 ("G20 an erasure changes the provider too", MIG,
  "NEW.thread_id, NEW.provider, NEW.external_message_ref, NEW.direction,\n",
  "NEW.thread_id, OLD.provider, NEW.external_message_ref, NEW.direction,\n", G_TESTS),

 # --- the privilege ----------------------------------------------------------------------------
 ("P1 the application may change a whole message", ROLE, '    "claims", "communication_threads", '
  '"consent_grants", "contact_points",\n    "external_leads"',
  '    "claims", "communication_messages", "communication_threads", "consent_grants", '
  '"contact_points",\n    "external_leads"', G_TESTS),
 ("P2 the application may change the text", ROLE, '"communication_messages": "delivery_status"',
  '"communication_messages": "body_text"', G_TESTS),

 # --- the command ------------------------------------------------------------------------------
 ("E1 the period not erased", RULE, "(c.ended_at IS NOT NULL OR {PERIOD_ENDED})",
  "(c.ended_at IS NOT NULL)", E_TESTS),
 ("E2 the revoked not erased", RULE, "(c.ended_at IS NOT NULL OR {PERIOD_ENDED})",
  "({PERIOD_ENDED})", E_TESTS),
 ("E3 everything erased", RULE, "(c.ended_at IS NOT NULL OR {PERIOD_ENDED})", "(true)", E_TESTS),
 ("E4 a revoked binding not enough", RULE, "(b.revoked_at IS NOT NULL OR g.status <> 'GRANTED')",
  "(g.status <> 'GRANTED')", E_TESTS),
 ("E5 a revoked grant not enough", RULE, "(b.revoked_at IS NOT NULL OR g.status <> 'GRANTED')",
  "(b.revoked_at IS NOT NULL)", E_TESTS),
 ("E6 the wrong reason", RULE, "WHEN c.ended_at IS NULL THEN", "WHEN c.ended_at IS NOT NULL THEN",
  E_TESTS),
 ("E7 the messages not locked", CMD, " FOR UPDATE OF m", "", E_TESTS),
 ("E8 not audited", CMD, '            audit_rows.write(session, MESSAGES, message, "UPDATE", before,\n'
  "                             audit_rows.row_json(session, MESSAGES, message))\n", "", E_TESTS),
 ("E9 the audit does not name the rule", CMD, '               "retention_rule": retention.VERSION}',
  "               }", E_TESTS),
 ("E10 the content in the audit", "src/turab/services/audit_rows.py",
  '    "communication_messages": ("body_text", "media_ref"),\n', "", E_TESTS),
 ("E11 the replay records kept", CMD, 'text(f"DELETE {retention.EXPIRED_REPLAYS}")',
  'text(f"DELETE {retention.EXPIRED_REPLAYS} AND false")', E_TESTS),
 ("E12 the live replay records deleted too", RULE, "WHERE expires_at <= now()\"",
  "WHERE expires_at <= now() + interval '30 hours'\"", E_TESTS),
 ("E13 no VACUUM", CMD, 'conn.execute(text(f"VACUUM turab.{MESSAGES}, '
  'turab.idempotency_records"))', "pass", E_TESTS),
 ("E14 the check never fails", CMD, "return 1 if any(counts.values()) else 0", "return 0", E_TESTS),
 ("E15 a revocation late at once", RULE, "ERASE_WITHIN = timedelta(days=10)",
  "ERASE_WITHIN = timedelta(days=9)", E_TESTS),
 ("E16 a revocation late after eleven days", RULE, "ERASE_WITHIN = timedelta(days=10)",
  "ERASE_WITHIN = timedelta(days=11)", E_TESTS),
 ("E17 what ends by itself late after two days", RULE, "RUN_EVERY = timedelta(days=1)",
  "RUN_EVERY = timedelta(days=2)", E_TESTS),
 ("E18 a revocation gives an ended period more time", RULE,
  "           LEAST(c.ended_at + ", "           COALESCE(c.ended_at + ", E_TESTS),
 ("E19 the check erases", CMD, "counts = late(session) if check else erase(session)",
  "counts = (erase(session), late(session))[1] if check else erase(session)", E_TESTS),
 ("E20 a refusal shows the driver's words", CMD,
  'return getattr(getattr(error, "orig", None), "sqlstate", None) or "no connection"',
  "return str(error)", E_TESTS),
 ("E21 the late revoked not counted", CMD, "d WHERE latest < now() ",
  "d WHERE latest < now() AND reason = 'PERIOD_ENDED' ", E_TESTS),
]
TESTS = (R_TESTS, G_TESTS, E_TESTS)


def _check_anchors() -> None:
    for name, rel, old, new, test in MUTATIONS:
        source = (ROOT / rel).read_text(encoding="utf-8")
        # G9 is in the text of `0008`, which stands twice in `0014`: the second for the downgrade.
        assert source.count(old) == (2 if name.startswith("G9 ") else 1), (name, source.count(old))
        assert source.replace(old, new) != source, (name, "changes nothing")
        assert (ROOT / test).is_file(), (name, test)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("J03: mutation evidence", TESTS, MUTATIONS, set(sys.argv[1:]))
