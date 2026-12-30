"""How long the content of archived messages is kept (J03).

Ref: `docs/gate/J03_PLAN.md` §6; QJ-1 (a), QJ-2 (a), approved by the user on 2026-12-30.
**A rule for the pilot, not a reading of the law:** the plan's §5 lists what a lawyer has to
answer before any real message is stored.

**Content is readable** only while the consent it was stored under stands, and until
`CONTENT_PERIOD` after TURAB stored it. Every reader uses `READABLE`, so that what must be
hidden is hidden at once, whether or not the erasure has run
(`db/ops/erase_archived_content.py`).

The consent is the one the message names, `metadata.consent_binding_id`, written with it: a
consent given later does not bring back what was stored under a revoked one. The period runs
from `created_at`, TURAB's own clock, never from `occurred_at`, which comes from outside.

**Changing a value here is a new version** and a new approval.
"""
from __future__ import annotations

from datetime import timedelta

VERSION = "retention-0.1.0"
CONTENT_PERIOD = timedelta(days=365)
#: After a revocation, the longest the hidden content may still be held.
ERASE_WITHIN = timedelta(days=10)


def _interval(period: timedelta) -> str:
    """In seconds, so that no session's time zone lengthens a day."""
    return f"interval '{int(period.total_seconds())} seconds'"


#: SQL over a message `m`: the binding it names, on its own thread, still stands.
COVERED = """EXISTS (
        SELECT 1 FROM turab.resource_consent_bindings b
          JOIN turab.consent_grants g ON g.consent_id = b.consent_id
         WHERE b.consent_binding_id::text = m.metadata->>'consent_binding_id'
           AND b.thread_id = m.thread_id AND b.purpose = 'COMMUNICATION_ARCHIVE'
           AND b.revoked_at IS NULL AND g.status = 'GRANTED')"""

#: SQL over a message `m`: its period has passed.
PERIOD_ENDED = f"m.created_at <= clock_timestamp() - {_interval(CONTENT_PERIOD)}"

#: SQL over a message `m`: its content may be shown. Never NULL.
READABLE = f"""(COALESCE((m.metadata->>'content_archived')::boolean, false)
        AND NOT {PERIOD_ENDED} AND {COVERED})"""
