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
- LOCK_ONLY: a row lock on a row never changed. PostgreSQL asks for "UPDATE
  privilege as well (for at least one column of each table so selected)"
  (*SELECT*), so the primary key alone is granted;
- DELETE: `idempotency_records`, whose expired keys are removed.
"""
from __future__ import annotations

from typing import Mapping

SCHEMA = "turab"

#: K06's six: "REQUEST/PROPERTY/OFFER/CLAIM/RESOLUTION/OPPORTUNITY history".
PROTECTED = ("requests", "properties", "property_offers", "claims", "resolved_values",
             "opportunities")

SELECT_ONLY = frozenset({
    "attribute_definitions", "attribute_options", "claim_evidence", "criterion_definitions",
    "latest_match_reviews", "location_aliases", "locations", "matching_policies",
    "reason_codes", "schema_metadata",
})

INSERT = frozenset({
    "ai_proposal_decisions", "ai_proposals", "audit_log", "claims", "communication_messages",
    "communication_threads", "consent_grants", "contact_points", "evidence_artifacts",
    "external_lead_contact_attempts", "external_leads", "idempotency_records", "interactions",
    "interests", "match_candidates", "match_criterion_results", "match_diagnostic_runs",
    "match_reviews", "observations", "opportunities", "opportunity_responses", "parties",
    "party_contact_points", "party_property_relations", "properties", "property_attributes",
    "property_identity_aliases", "property_identity_candidates", "property_images",
    "property_offer_sources", "property_offers", "record_claim_events", "request_criteria",
    "requests", "resolved_values", "resource_consent_bindings", "sources",
    "task_completion_events", "tasks", "user_account_roles", "verification_events",
    "webhook_events",
})

UPDATE = frozenset({
    "claims", "communication_messages", "communication_threads", "consent_grants",
    "contact_points", "external_leads", "idempotency_records", "opportunities", "parties",
    "party_contact_points", "party_property_relations", "properties", "property_attributes",
    "property_identity_candidates", "property_offer_sources", "property_offers",
    "request_criteria", "requests", "resolved_values", "tasks", "user_accounts",
    "webhook_events",
})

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
    return SELECT_ONLY | INSERT | UPDATE | DELETE | frozenset(LOCK_ONLY)


def matrix() -> set[tuple[str, str | None, str]]:
    """(relation, column or None, privilege), as the catalog must read."""
    return ({(t, None, "SELECT") for t in decided()}
            | {(t, None, "INSERT") for t in INSERT}
            | {(t, None, "UPDATE") for t in UPDATE}
            | {(t, None, "DELETE") for t in DELETE}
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
