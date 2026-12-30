"""The content of an archived message may be erased, and nothing else about it changes.

Revision ID: 0014_content_erasure
Revises: 0013_willingness_statements

Ref: `docs/gate/J03_PLAN.md` §6, step 2; QJ-3 (a): the content only, approved by the user on
2026-12-30. The scenario is J03 of
`docs/handoff/07_QA_ACCEPTANCE/RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`.

`0008`'s guard refused every change of a message but its `delivery_status`, to the owner of the
tables as well: archived content could not be erased by anyone. One statement is now accepted
beside those: `body_text` and `media_ref`, of which at least one was there, both become NULL, and
`metadata` gains exactly `content_archived` false, the reason (`PERIOD_ENDED` or
`CONSENT_REVOKED`) and the time, which is the transaction's. A second erasure and a return of the
content are refused, and a DELETE still is.

**Who may do it is not the guard's business:** the application's role holds UPDATE on
`delivery_status` alone (`src/turab/db/app_role.py`), and the command
`db/ops/erase_archived_content.py` runs as the owner. Whether the content is due is that
command's rule (`src/turab/services/retention.py`), not this trigger's.

No table, no column. The function is replaced whole, a declared delta on `0008`'s.

## Downgrade

It restores `0008`'s text, and is refused once anything was erased: `0008`'s guard has no name for
such a row, and what was erased does not come back.
"""
from __future__ import annotations

from alembic import op

revision = "0014_content_erasure"
down_revision = "0013_willingness_statements"
branch_labels = None
depends_on = None

UPGRADE: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION turab.guard_communication_message() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
  rank_old integer;
  rank_new integer;
BEGIN
  IF TG_OP = 'DELETE' THEN
    RAISE EXCEPTION 'communication_messages: DELETE refused (append-only)';
  END IF;
  IF (OLD.body_text IS NOT NULL OR OLD.media_ref IS NOT NULL)
     AND NEW.body_text IS NULL AND NEW.media_ref IS NULL
     AND NEW.metadata->>'content_erased_reason' IN ('PERIOD_ENDED', 'CONSENT_REVOKED')
     AND NEW.metadata = OLD.metadata || jsonb_build_object('content_archived', false,
           'content_erased_reason', NEW.metadata->>'content_erased_reason',
           'content_erased_at', now())
     AND (NEW.message_id, NEW.thread_id, NEW.provider, NEW.external_message_ref, NEW.direction,
          NEW.message_type, NEW.delivery_status, NEW.occurred_at, NEW.sent_by_account_id,
          NEW.created_at)
         IS NOT DISTINCT FROM
         (OLD.message_id, OLD.thread_id, OLD.provider, OLD.external_message_ref, OLD.direction,
          OLD.message_type, OLD.delivery_status, OLD.occurred_at, OLD.sent_by_account_id,
          OLD.created_at) THEN
    RETURN NEW;                                   -- the erasure of its content (J03)
  END IF;
  IF (NEW.message_id, NEW.thread_id, NEW.provider, NEW.external_message_ref,
      NEW.direction, NEW.message_type, NEW.body_text, NEW.media_ref,
      NEW.occurred_at, NEW.sent_by_account_id, NEW.metadata, NEW.created_at)
     IS DISTINCT FROM
     (OLD.message_id, OLD.thread_id, OLD.provider, OLD.external_message_ref,
      OLD.direction, OLD.message_type, OLD.body_text, OLD.media_ref,
      OLD.occurred_at, OLD.sent_by_account_id, OLD.metadata, OLD.created_at) THEN
    RAISE EXCEPTION 'communication_messages: only delivery_status may change';
  END IF;
  IF NEW.delivery_status IS NOT DISTINCT FROM OLD.delivery_status THEN
    RETURN NEW;
  END IF;
  rank_old := array_position(ARRAY['QUEUED','SENT','DELIVERED','READ']::text[],
                             OLD.delivery_status::text);
  rank_new := array_position(ARRAY['QUEUED','SENT','DELIVERED','READ']::text[],
                             NEW.delivery_status::text);
  IF (OLD.delivery_status = 'UNKNOWN' AND rank_new IS NOT NULL)
     OR (rank_old IS NOT NULL AND rank_new IS NOT NULL AND rank_new > rank_old)
     OR (NEW.delivery_status = 'FAILED' AND OLD.delivery_status IN ('QUEUED', 'SENT')) THEN
    RETURN NEW;
  END IF;
  RAISE EXCEPTION 'communication_messages: delivery_status % -> % refused',
    OLD.delivery_status, NEW.delivery_status;
END $$""",
)

#: The last statement is `0008`'s own, but for OR REPLACE.
DOWNGRADE: tuple[str, ...] = (
    """DO $$
DECLARE n bigint;
BEGIN
  SELECT count(*) INTO n FROM turab.communication_messages
   WHERE metadata->>'content_erased_reason' IS NOT NULL;
  IF n > 0 THEN
    RAISE EXCEPTION '0014 downgrade refused: % message(s) erased', n;
  END IF;
END $$""",
    """CREATE OR REPLACE FUNCTION turab.guard_communication_message() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
  rank_old integer;
  rank_new integer;
BEGIN
  IF TG_OP = 'DELETE' THEN
    RAISE EXCEPTION 'communication_messages: DELETE refused (append-only)';
  END IF;
  IF (NEW.message_id, NEW.thread_id, NEW.provider, NEW.external_message_ref,
      NEW.direction, NEW.message_type, NEW.body_text, NEW.media_ref,
      NEW.occurred_at, NEW.sent_by_account_id, NEW.metadata, NEW.created_at)
     IS DISTINCT FROM
     (OLD.message_id, OLD.thread_id, OLD.provider, OLD.external_message_ref,
      OLD.direction, OLD.message_type, OLD.body_text, OLD.media_ref,
      OLD.occurred_at, OLD.sent_by_account_id, OLD.metadata, OLD.created_at) THEN
    RAISE EXCEPTION 'communication_messages: only delivery_status may change';
  END IF;
  IF NEW.delivery_status IS NOT DISTINCT FROM OLD.delivery_status THEN
    RETURN NEW;
  END IF;
  rank_old := array_position(ARRAY['QUEUED','SENT','DELIVERED','READ']::text[],
                             OLD.delivery_status::text);
  rank_new := array_position(ARRAY['QUEUED','SENT','DELIVERED','READ']::text[],
                             NEW.delivery_status::text);
  IF (OLD.delivery_status = 'UNKNOWN' AND rank_new IS NOT NULL)
     OR (rank_old IS NOT NULL AND rank_new IS NOT NULL AND rank_new > rank_old)
     OR (NEW.delivery_status = 'FAILED' AND OLD.delivery_status IN ('QUEUED', 'SENT')) THEN
    RETURN NEW;
  END IF;
  RAISE EXCEPTION 'communication_messages: delivery_status % -> % refused',
    OLD.delivery_status, NEW.delivery_status;
END $$""",
)


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    op.execute("SET LOCAL search_path TO turab, public")
    for statement in DOWNGRADE:
        op.execute(statement)
