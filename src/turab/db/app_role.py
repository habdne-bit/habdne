"""What the application's database role may do, and nothing else (K06).

Plan: `docs/gate/K06_PLAN.md` §3 and §4. The one matrix: the command that
grants it (`db/ops/provision_app_role.py`) and the tests read it from here.

**A table added later is closed to the application** until this file names it:
no default privilege is granted, and `decided()` must equal the schema's
relations. Each set says who needs it:
- INSERT and UPDATE: a statement of `src/turab` or of `db/ops`, or a trigger
  function that runs as the caller: `audit_row_change` writes `audit_log`,
  `apply_verification_event` updates `claims`, and the two `touch_*` functions
  update the versions of `requests`, `properties` and `property_offers`;
- UPDATE_COLUMN: the one column a command changes of a row otherwise kept. A
  message's content is erased by `db/ops/erase_archived_content.py`, run as the
  owner, and never by the application (J03);
- LOCK_ONLY: a row lock on a row never changed. PostgreSQL asks for "UPDATE
  privilege as well (for at least one column of each table so selected)"
  (*SELECT*), so the primary key alone is granted;
- DELETE: `idempotency_records`, whose expired keys are removed.
`user_account_roles` is read only: nothing in the application grants a role.

**The guard.** `guard(engine)` judges every new connection of the application
and refuses a role that could undo the matrix. It has no switch (QK-1).
"""
from __future__ import annotations

from typing import Any, Mapping

from sqlalchemy import Engine, event

SCHEMA = "turab"

#: K06's six: "REQUEST/PROPERTY/OFFER/CLAIM/RESOLUTION/OPPORTUNITY history".
PROTECTED = ("requests", "properties", "property_offers", "claims", "resolved_values",
             "opportunities")

SELECT_ONLY = frozenset({
    "attribute_definitions", "attribute_options", "claim_evidence", "criterion_definitions",
    "latest_match_reviews", "location_aliases", "locations", "matching_policies",
    "reason_codes", "schema_metadata", "user_account_roles",
})

INSERT = frozenset({
    "ai_proposal_decisions", "ai_proposals", "audit_log", "claims", "communication_messages",
    "communication_threads", "consent_grants", "contact_points", "evidence_artifacts",
    "external_lead_contact_attempts", "external_leads", "idempotency_records", "interactions",
    "interests", "match_candidates", "match_criterion_results", "match_diagnostic_runs",
    "match_reviews", "observations", "opportunities", "opportunity_responses", "parties",
    "party_contact_points", "party_property_relations", "properties", "property_attributes",
    "property_identity_aliases", "property_identity_candidates", "property_images",
    "property_offer_sources", "property_offers", "property_willingness_statements",
    "record_claim_events", "request_criteria", "request_market_statements", "requests", "resolved_values",
    "resource_consent_bindings", "sources", "task_completion_events", "tasks",
    "verification_events", "webhook_events",
})

UPDATE = frozenset({
    "claims", "communication_threads", "consent_grants", "contact_points",
    "external_leads", "idempotency_records", "interests", "opportunities",
    "parties", "party_contact_points", "party_property_relations", "properties",
    "property_attributes", "property_identity_candidates", "property_offer_sources",
    "property_offers", "request_criteria", "requests", "resolved_values", "tasks",
    "user_accounts", "webhook_events",
})

UPDATE_COLUMN: Mapping[str, str] = {"communication_messages": "delivery_status"}

LOCK_ONLY: Mapping[str, str] = {
    "ai_proposals": "proposal_id",
    "match_candidates": "match_id",
    "observations": "observation_id",
    "resource_consent_bindings": "consent_binding_id",
}

DELETE = frozenset({"idempotency_records"})

SEQUENCES = frozenset({"audit_log_audit_id_seq"})


def decided() -> frozenset[str]:
    """Every relation this file takes a position on."""
    return SELECT_ONLY | INSERT | UPDATE | DELETE | frozenset(UPDATE_COLUMN) | frozenset(LOCK_ONLY)


def matrix() -> set[tuple[str, str | None, str]]:
    """(relation, column or None, privilege), as the catalog must read."""
    return ({(t, None, "SELECT") for t in decided()}
            | {(t, None, "INSERT") for t in INSERT}
            | {(t, None, "UPDATE") for t in UPDATE}
            | {(t, None, "DELETE") for t in DELETE}
            | {(t, column, "UPDATE") for t, column in UPDATE_COLUMN.items()}
            | {(t, column, "UPDATE") for t, column in LOCK_ONLY.items()}
            | {(s, None, "USAGE") for s in SEQUENCES})


def grant_statements(role: str) -> list[str]:
    """The matrix as GRANTs. `role` is quoted here; the rest is this file's."""
    to = '"' + role.replace('"', '""') + '"'
    out = [f"GRANT USAGE ON SCHEMA {SCHEMA} TO {to}"]
    for relation, column, privilege in sorted(matrix(), key=lambda m: (m[2], m[0])):
        kind = "SEQUENCE" if relation in SEQUENCES else "TABLE"
        what = f"{privilege} ({column})" if column else privilege
        out.append(f"GRANT {what} ON {kind} {SCHEMA}.{relation} TO {to}")
    return out


class PrivilegedRoleRefused(RuntimeError):
    """The application was given a role that can do more than the matrix. The
    text holds the reasons, never the connection."""

    def __init__(self, reasons: list[str]) -> None:
        self.reasons = reasons
        super().__init__("the database role given to the application " + "; ".join(reasons))


#: `who`: every role the connection is or can become. `SET ROLE` limits a
#: superuser only until `RESET ROLE`, and gives a member the powers it did not
#: inherit. A missing table, or a schema the role may not use, is the server's own
#: error, and refuses the connection as well.
_JUDGE = f"""
WITH who AS (SELECT oid, rolsuper FROM pg_roles
              WHERE pg_has_role(session_user, oid, 'MEMBER')),
owners AS (SELECT nspowner AS owner FROM pg_namespace WHERE nspname = '{SCHEMA}'
           UNION SELECT relowner FROM pg_class WHERE relnamespace = '{SCHEMA}'::regnamespace
           UNION SELECT proowner FROM pg_proc WHERE pronamespace = '{SCHEMA}'::regnamespace
           UNION SELECT typowner FROM pg_type WHERE typnamespace = '{SCHEMA}'::regnamespace)
SELECT bool_or(rolsuper),
       bool_or(oid IN (SELECT owner FROM owners)),
       array(SELECT t FROM unnest(%s::text[]) t WHERE EXISTS (SELECT 1 FROM who w
              WHERE has_table_privilege(w.oid, '{SCHEMA}.' || t, 'DELETE, TRUNCATE, TRIGGER'))),
       bool_or(has_table_privilege(oid, '{SCHEMA}.audit_log', 'DELETE, TRUNCATE, TRIGGER')
               OR has_any_column_privilege(oid, '{SCHEMA}.audit_log', 'UPDATE')),
       bool_or(has_database_privilege(oid, current_database(), 'TEMPORARY')),
       bool_or(has_schema_privilege(oid, '{SCHEMA}', 'CREATE'))
  FROM who"""


def privileged_reasons(cursor: Any) -> list[str]:
    """Why this connection must not serve the application; [] when it may."""
    cursor.execute(_JUDGE, (list(PROTECTED),))
    superuser, owner, tables, audit, temporary, create = cursor.fetchone()
    if superuser:
        return ["is, or can become, a superuser"]       # which implies every other
    reasons = [f"holds DELETE, TRUNCATE or TRIGGER on {t}" for t in tables]
    if owner:
        reasons.insert(0, f"owns, or can become the owner of, an object of {SCHEMA}")
    if audit:
        reasons.append("can rewrite audit_log")
    if temporary:
        reasons.append("can create temporary tables")
    if create:
        reasons.append(f"can create objects in {SCHEMA}")
    return reasons


def _judge(connection: Any, _record: Any) -> None:
    try:
        with connection.cursor() as cursor:
            reasons = privileged_reasons(cursor)
        connection.rollback()
        if reasons:
            raise PrivilegedRoleRefused(reasons)
    except BaseException:
        connection.close()      # not every SQLAlchemy 2 closes one refused here
        raise


def guard(engine: Engine) -> Engine:
    """Judge every new connection of `engine`: once, however often this is
    called, because SQLAlchemy keeps one listener of a function. The idle
    connections it already held are closed: they may never have been judged."""
    event.listen(engine, "connect", _judge)
    engine.dispose()
    return engine
