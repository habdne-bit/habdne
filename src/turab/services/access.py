"""The application service routes talk to.

Ref: RFC-001 R10.3 (structural enforcement), R14.8, Q4 audit rules, INV-1/INV-2.

This is the only thing a route is given. It owns the session; the route never
sees one. That is the structural half of Q6: a route that cannot reach a
session cannot issue an unscoped query, whatever the query is called.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..auth.audit import AccessAuditor
from ..auth.loaders import (
    LOADERS,
    STAFF_LOADERS,
    ClaimAuthorityConflict,
    LoadResult,
    ResourceKind,
)
from ..auth.policy import Decision, DenyReason, PolicyTable
from ..auth.roles import Role
from ..auth.subject import Subject
from . import freshness, timeline
from . import requests as request_service

#: Audit resource kinds of Slice 4's staff reads (R6.3). A match and a
#: diagnostic run are not `ResourceKind`s: they have no customer loader.
MATCH_KIND = "MATCH_CANDIDATE"
#: Slice 5 §3.6: the access kind of a staff read of one opportunity.
OPPORTUNITY_KIND = "OPPORTUNITY"
DIAGNOSTIC_KIND = "MATCH_DIAGNOSTIC_RUN"
#: Slice 6 step 2: a task, staff-only by role; it has no customer loader.
TASK_KIND = "TASK"
#: Slice 7 step 2: a communication thread, the object of a staff message.
THREAD_KIND = "COMMUNICATION_THREAD"
#: Slice 8 step 2: an external lead, the object of the Delta's three
#: operations by `lead_id` (§3.0), and the kind the queue's list access names.
EXTERNAL_LEAD_KIND = "EXTERNAL_LEAD"
#: Slice 9 step 2: the objects of the AI assistance's operations.
OBSERVATION_KIND = "OBSERVATION"
PROPOSAL_KIND = "AI_PROPOSAL"


@dataclass(frozen=True, slots=True)
class AccessDenied:
    reason: DenyReason
    detail: str | None = None


class AccessService:
    """Role gate, scoped load, and the audit each outcome requires."""

    def __init__(
        self,
        session: Session,
        subject: Subject,
        policies: PolicyTable,
        auditor: AccessAuditor,
        trace_id: str,
    ) -> None:
        self._session = session
        self._subject = subject
        self._policies = policies
        self._auditor = auditor
        self._trace_id = trace_id

    @property
    def subject(self) -> Subject:
        return self._subject

    def authorize_operation(self, operation_id: str) -> Decision:
        """Stages 3-4 plus the INV-2 gate, auditing every denial."""
        decision = self._policies.check_role(operation_id, self._subject)
        if decision.allowed:
            return decision

        if decision.reason is DenyReason.ROLE_CONFIGURATION_ANOMALY:
            # INV-2: the anomaly itself is the finding, not just the denial.
            self._auditor.role_configuration_anomaly(
                subject=self._subject,
                operation_id=operation_id,
                trace_id=self._trace_id,
                offending=self._subject.role_anomaly or frozenset(),
            )
        else:
            self._auditor.denied(
                subject=self._subject,
                operation_id=operation_id,
                trace_id=self._trace_id,
                reason_code=decision.reason.value if decision.reason else "DENY",
            )
        return decision

    def _may_learn_of_conflict(self, conflict: ClaimAuthorityConflict) -> bool:
        """Who may be told that a claim conflict exists.

        A known conflicting claimant already knows they claimed the resource,
        so confirming that the claim is contested tells them nothing they could
        not infer, and leaves them able to act on it. Authorized staff need it
        to resolve the condition. Everyone else is an unrelated actor and gets
        the ordinary concealment.

        This says only WHETHER a conflict exists. The other claimant's identity
        and the conflict's details never leave the audit record.
        """
        if self._subject.account_id in conflict.accounts:
            return True
        return bool(self._subject.roles - {Role.CUSTOMER})

    def read_resource(
        self, kind: ResourceKind, resource_id: uuid.UUID, operation_id: str
    ) -> LoadResult:
        """Load one resource through its actor-scoped loader.

        Routes call this; they never call a loader directly, so the audit below
        cannot be skipped by forgetting it at a call site.
        """
        loader = LOADERS[kind]
        try:
            result = loader(self._session, self._subject, resource_id)
        except ClaimAuthorityConflict as conflict:
            # INV-1. The condition is always explicit INTERNALLY: the audit
            # record below carries the full detail for operations regardless of
            # what the caller is told.
            entitled = self._may_learn_of_conflict(conflict)
            self._auditor.claim_authority_conflict(
                subject=self._subject,
                operation_id=operation_id,
                trace_id=self._trace_id,
                resource_kind=conflict.kind.value,
                resource_id=conflict.resource_id,
                accounts=conflict.accounts,
                disclosed=entitled,
            )
            if not entitled:
                # An unrelated actor learns nothing: a 409 here would reveal
                # that the id exists and that something notable is true of it,
                # which is the disclosure /me/* concealment exists to prevent.
                return LoadResult(
                    kind, resource_id, None, DenyReason.OBJECT_NOT_AUTHORIZED,
                )
            return LoadResult(
                kind, resource_id, None, DenyReason.CLAIM_AUTHORITY_CONFLICT,
            )

        if result.authorized:
            self._auditor.read(
                subject=self._subject,
                operation_id=operation_id,
                trace_id=self._trace_id,
                resource_kind=kind.value,
                resource_id=result.resource_id,
            )
        else:
            self._auditor.denied(
                subject=self._subject,
                operation_id=operation_id,
                trace_id=self._trace_id,
                reason_code=(result.reason or DenyReason.OBJECT_NOT_AUTHORIZED).value,
                resource_kind=kind.value,
                resource_id=resource_id,
            )
        return result

    def read_staff_resource(
        self, kind: ResourceKind, resource_id: uuid.UUID, operation_id: str
    ) -> LoadResult:
        """A staff read of an arbitrary object.

        Permitted by role, and RECORDED: RFC-001 R6.2 satisfies the
        business-purpose requirement structurally rather than by asking the
        caller to assert one, and R6.3 makes the read auditable.
        """
        result = STAFF_LOADERS[kind](self._session, self._subject, resource_id)
        if result.authorized:
            self._auditor.read(
                subject=self._subject, operation_id=operation_id,
                trace_id=self._trace_id, resource_kind=kind.value,
                resource_id=result.resource_id,
            )
        else:
            self._auditor.denied(
                subject=self._subject, operation_id=operation_id,
                trace_id=self._trace_id,
                reason_code=(result.reason or DenyReason.OBJECT_NOT_AUTHORIZED).value,
                resource_kind=kind.value, resource_id=resource_id,
            )
        return result

    def read_party_timeline(
        self, party_id: uuid.UUID, operation_id: str, *, page: int, page_size: int
    ) -> LoadResult | timeline.Page:
        """A scoped list: one party's interactions.

        A list about one object still needs that object's gate, so the party
        is loaded through the staff loader first. Without it the endpoint
        would answer "no interactions" for an id that does not exist and for
        an id that does but is empty, and a caller could enumerate parties by
        the difference — or, worse, read a timeline for a party the loader
        would have refused.

        Returns the denial when the gate refuses, and the page when it does
        not. R6.3c: the page is audited once, for the access, never per row.
        """
        gate = STAFF_LOADERS[ResourceKind.PARTY](self._session, self._subject, party_id)
        if not gate.authorized:
            self._auditor.denied(
                subject=self._subject, operation_id=operation_id,
                trace_id=self._trace_id,
                reason_code=(gate.reason or DenyReason.OBJECT_NOT_AUTHORIZED).value,
                resource_kind=ResourceKind.PARTY.value, resource_id=party_id,
            )
            return gate

        page_result = timeline.read_party_timeline(
            self._session, party_id, page=page, page_size=page_size
        )
        self.record_list_access(
            operation_id=operation_id,
            resource_kind="INTERACTION",
            result_count=len(page_result.items),
            query_shape={"party_id": str(party_id), "page": page_result.page,
                         "page_size": page_result.page_size},
        )
        return page_result

    def list_property_relations(
        self, property_id: uuid.UUID, *, include_ended: bool, page: int,
        page_size: int, operation_id: str,
    ):
        """G3-6 retrieve, on the READ session, audited once for the page.

        Staff-only by role (ADMIN, OPERATOR, REVIEWER); a relation is not a
        customer resource and has no loader. Raises the relations service's
        `PropertyNotFound` for an unknown property, which the route maps.
        """
        from . import relations as relation_service

        items, total = relation_service.list_relations(
            self._session, property_id=property_id, include_ended=include_ended,
            page=page, page_size=page_size,
        )
        self.record_list_access(
            operation_id=operation_id,
            resource_kind="PARTY_PROPERTY_RELATION",
            result_count=len(items),
            query_shape={"property_id": str(property_id),
                         "include_ended": include_ended,
                         "page": page, "page_size": page_size},
        )
        return items, total

    def list_willingness_statements(self, property_id: uuid.UUID, *, page: int,
                                    page_size: int, operation_id: str):
        """D05, on the READ session, audited once for the page (R6.3c). Staff
        only by role: a statement is not a customer resource, and no loader
        reads it."""
        from . import willingness as willingness_service

        items, total = willingness_service.list_statements(
            self._session, property_id=property_id, page=page, page_size=page_size)
        self.record_list_access(
            operation_id=operation_id,
            resource_kind="WILLINGNESS_STATEMENT",
            result_count=len(items),
            query_shape={"property_id": str(property_id), "page": page,
                         "page_size": page_size},
        )
        return items, total

    def list_identity_candidates(self, *, status: str | None, page: int,
                                 page_size: int, operation_id: str):
        """Step 7, on the READ session, audited once for the page (R6.3c).
        Staff-only by role (ADMIN, OPERATOR, REVIEWER): a candidate is not a
        customer resource and has no loader."""
        from . import identity as identity_service

        items, total = identity_service.list_candidates(
            self._session, status=status, page=page, page_size=page_size)
        self.record_list_access(
            operation_id=operation_id, resource_kind="IDENTITY_CANDIDATE",
            result_count=len(items),
            query_shape={"status": status, "page": page, "page_size": page_size},
        )
        return items, total

    def reason_codes(self) -> list[dict]:
        """The active reason codes, by category then code: master data, no read
        audit (R6.3). `label_en` is a string in the contract and nullable in
        the table: a missing one is left out."""
        rows = self._session.execute(text(
            'SELECT code, category, label_ar, label_en FROM turab.reason_codes '
            'WHERE active ORDER BY category COLLATE "C", code COLLATE "C"')).mappings()
        return [{k: v for k, v in row.items() if v is not None} for row in rows]

    def request_queue(self, *, operation_id: str):
        """The requests queue, on the READ session, audited once (R6.3c)."""
        items = request_service.queue(self._session)
        self.record_list_access(
            operation_id=operation_id, resource_kind=ResourceKind.REQUEST.value,
            result_count=len(items),
            query_shape={"needs": ["QUALIFICATION", "RECONFIRMATION"]},
        )
        return items

    def pilot_report(self, *, start, end, operation_id: str):
        """The pilot report, on the READ session, audited once, as a list: which
        parameters were given, and no result (Slice 10 step 3)."""
        from . import pilot_report

        report = pilot_report.report(self._session, start=start, end=end)
        self.record_list_access(
            operation_id=operation_id, resource_kind="PILOT_REPORT", result_count=1,
            query_shape={"from": start, **({"to": end} if end else {})},
        )
        return report

    def property_review_queue(self, *, operation_id: str):
        """The properties review queue, on the READ session, audited once
        (R6.3c)."""
        from . import properties as property_service

        rows = property_service.review_queue(self._session)
        self.record_list_access(
            operation_id=operation_id, resource_kind="PROPERTY", result_count=len(rows),
            query_shape={"reasons": list(property_service.REVIEW_REASONS)},
        )
        return rows

    def external_lead_queue(self, *, operation_id: str):
        """The external-leads queue, on the READ session, audited once."""
        from . import external_leads as lead_service

        rows = lead_service.queue(self._session)
        self.record_list_access(
            operation_id=operation_id, resource_kind="EXTERNAL_LEAD",
            result_count=len(rows),
            query_shape={"excluded_statuses": sorted(lead_service.CLOSED_STATUSES)},
        )
        return rows

    def external_lead_page(self, *, operation_id: str, limit: int, after):
        """Slice 8 step 2, Delta §3.4: one page of the open leads, on the READ
        session, audited once per page. The cursor's value is not recorded;
        whether the page followed one is."""
        from . import lead_workflow

        rows, next_cursor = lead_workflow.queue_page(self._session, limit=limit, after=after)
        self.record_list_access(
            operation_id=operation_id, resource_kind=EXTERNAL_LEAD_KIND,
            result_count=len(rows),
            query_shape={"excluded_statuses": sorted(lead_workflow.TERMINAL),
                         "limit": limit, "after_cursor": after is not None},
        )
        return rows, next_cursor

    def read_call_brief(self, lead_id: uuid.UUID, operation_id: str):
        """Slice 8 step 2, Delta §3.3 and §3.0: the brief of one lead, staff-only
        by role, RECORDED as `read_opportunity` records its read. A lead_id
        naming no lead is refused `OBJECT_NOT_AUTHORIZED`, the denial recorded
        with the kind and the id, and no brief is computed beyond that lookup.
        Returns the contract's `LeadCallBrief`, or an `AccessDenied`."""
        from . import lead_workflow

        brief = lead_workflow.call_brief(self._session, lead_id)
        if brief is None:
            self._auditor.denied(
                subject=self._subject, operation_id=operation_id,
                trace_id=self._trace_id,
                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,
                resource_kind=EXTERNAL_LEAD_KIND, resource_id=lead_id)
            return AccessDenied(DenyReason.OBJECT_NOT_AUTHORIZED)
        self._auditor.read(subject=self._subject, operation_id=operation_id,
                           trace_id=self._trace_id, resource_kind=EXTERNAL_LEAD_KIND,
                           resource_id=lead_id)
        return brief

    def _recorded(self, found: bool, kind: str, resource_id: uuid.UUID, operation_id: str,
                  detail: str) -> AccessDenied | None:
        """The one record of a staff read by id: the read, or the denial of an
        id that names nothing (RFC-001 R6.3a, R5.3b)."""
        if not found:
            self._auditor.denied(
                subject=self._subject, operation_id=operation_id, trace_id=self._trace_id,
                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,
                resource_kind=kind, resource_id=resource_id)
            return AccessDenied(DenyReason.OBJECT_NOT_AUTHORIZED, detail)
        self._auditor.read(subject=self._subject, operation_id=operation_id,
                           trace_id=self._trace_id, resource_kind=kind, resource_id=resource_id)
        return None

    def read_ai_proposals(self, observation_id: uuid.UUID, operation_id: str):
        """Slice 9 step 2, Delta §3: the contract's `AiProposalList`."""
        from . import ai_proposals

        exists = self._session.execute(
            text("SELECT 1 FROM turab.observations WHERE observation_id = :o"),
            {"o": observation_id}).first() is not None
        return self._recorded(exists, OBSERVATION_KIND, observation_id, operation_id,
                              "not an available observation") or {
            "proposals": [ai_proposals.view(r)
                          for r in ai_proposals.listed(self._session, observation_id)]}

    def read_match_narrative(self, match_id: uuid.UUID, operation_id: str):
        """Slice 9 step 2, Delta §5: the contract's `MatchNarrative`."""
        from . import assistance

        said = assistance.match_narrative(self._session, match_id)
        return self._recorded(said is not None, MATCH_KIND, match_id, operation_id,
                              "not an available match") or said

    def read_property_flags(self, property_id: uuid.UUID, operation_id: str):
        """Slice 9 step 2, Delta §6. An alias reads as its canonical property,
        by the staff loader, which records the read."""
        from . import assistance

        found = self.read_staff_resource(ResourceKind.PROPERTY, property_id, operation_id)
        if not found.authorized:
            return AccessDenied(found.reason, "not an available property")
        return {"property_id": str(found.resource_id),
                "flags": assistance.property_flags(self._session, found.resource_id)}

    def read_request_flags(self, request_id: uuid.UUID, operation_id: str):
        """Slice 9 step 2, Delta §7 (M-14)."""
        from . import assistance

        found = self.read_staff_resource(ResourceKind.REQUEST, request_id, operation_id)
        if not found.authorized:
            return AccessDenied(found.reason, "not an available request")
        return {"request_id": str(request_id),
                "flags": assistance.request_flags(self._session, request_id)}

    def read_discovery(self, request_id: uuid.UUID, operation_id: str):
        """Slice 9 step 6, Delta §2: the contract's `Discovery`. Raises the
        matching run's `RunRefused`."""
        from . import discovery

        found = self.read_staff_resource(ResourceKind.REQUEST, request_id, operation_id)
        if not found.authorized:
            return AccessDenied(found.reason, "not an available request")
        return discovery.discover(self._session, request_id)

    def read_thread_summary(self, thread_id: uuid.UUID, operation_id: str):
        """Slice 9 step 6, Delta §3: the contract's `ThreadSummary`."""
        from . import thread_summary

        said = thread_summary.summary(self._session, thread_id)
        return self._recorded(said is not None, THREAD_KIND, thread_id, operation_id,
                              "not an available thread") or said

    def evaluate_request_freshness(self, last_confirmed_at):
        """Freshness as a DERIVED value, computed on the read session.

        Not stored: the contract has no field for it, and a copy of a derived
        value is a second truth that can disagree with `last_confirmed_at`.
        The threshold comes from the active matching policy, never from code
        (Reference Spec §15.1).
        """
        return freshness.evaluate(self._session, last_confirmed_at=last_confirmed_at)

    def request_provenance(self, request_id: uuid.UUID):
        """The change history of a request already cleared by its gate."""
        return request_service.provenance_for(self._session, request_id)

    def request_criteria(self, request_id: uuid.UUID):
        """The structured criteria of a request already cleared by its gate.

        Called only after `read_staff_resource` has authorized the request, so
        it carries no gate of its own — and takes the id it was given rather
        than re-deriving it, so there is no path here that reaches a request
        the caller was not already handed.
        """
        return request_service.criteria_for(self._session, request_id)

    def property_provenance(self, property_id: uuid.UUID):
        """The recorded provenance of a property already cleared by its gate.

        Same contract as `request_criteria`: no gate of its own, because it is
        called only after `read_staff_resource` authorized the property, and it
        takes the id it was given rather than re-deriving one.
        """
        from . import properties as property_service

        return property_service.provenance_for(self._session, property_id)

    def read_match(self, match_id: uuid.UUID, operation_id: str):
        """Slice 4 step 8: one stored match, staff-only by role, and RECORDED
        (R6.2, R6.3), as `read_staff_resource` records a staff read. A match
        is not a customer resource and has no customer loader (R9.2).

        An unknown id is refused as `OBJECT_NOT_AUTHORIZED`, the staff-read
        convention of every other staff loader (Slice 3,
        `test_on_the_staff_path_an_unknown_property_is_403`): one answer
        for "not there" and "not yours". Returns the contract's
        `MatchCandidate`, read from the stored rows, or an `AccessDenied`."""
        from .matching_run import match_view

        exists = self._session.execute(
            text("SELECT 1 FROM turab.match_candidates WHERE match_id = :m"),
            {"m": match_id}).scalar_one_or_none()
        if exists is None:
            self._auditor.denied(
                subject=self._subject, operation_id=operation_id,
                trace_id=self._trace_id,
                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,
                resource_kind=MATCH_KIND, resource_id=match_id)
            return AccessDenied(DenyReason.OBJECT_NOT_AUTHORIZED)
        self._auditor.read(subject=self._subject, operation_id=operation_id,
                           trace_id=self._trace_id, resource_kind=MATCH_KIND,
                           resource_id=match_id)
        return match_view(self._session, match_id)

    def read_opportunity(self, opportunity_id: uuid.UUID, operation_id: str):
        """Slice 5 step 4: one opportunity, staff-only by role, RECORDED (R6.2,
        R6.3; plan §3.6), as `read_match`. An unknown id is refused as
        `OBJECT_NOT_AUTHORIZED`, and that denial is recorded. Returns the
        contract's `InternalOpportunityView`, or an `AccessDenied`."""
        from . import opportunity_views

        view = opportunity_views.internal_view(self._session, opportunity_id)
        if view is None:
            self._auditor.denied(
                subject=self._subject, operation_id=operation_id,
                trace_id=self._trace_id,
                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,
                resource_kind=OPPORTUNITY_KIND, resource_id=opportunity_id)
            return AccessDenied(DenyReason.OBJECT_NOT_AUTHORIZED)
        self._auditor.read(subject=self._subject, operation_id=operation_id,
                           trace_id=self._trace_id, resource_kind=OPPORTUNITY_KIND,
                           resource_id=opportunity_id)
        return view

    def customer_opportunity(self, opportunity_id: uuid.UUID):
        """Slice 5 step 4: the frozen `CustomerOpportunityView` of an
        opportunity the customer loader has ALREADY authorized (and recorded):
        rendered on the read session, nothing further decided here."""
        from . import opportunity_views

        return opportunity_views.customer_view(self._session, opportunity_id)

    def list_tasks(self, *, status: str | None, priority: str | None,
                   assigned_to_me: bool, page: int, page_size: int, operation_id: str):
        """Slice 6 step 2 (G6-9), on the READ session, audited once for the
        page with its count (R6.3c). Staff-only by role: a task is not a
        customer resource and has no loader."""
        from . import tasks as task_service

        items, total = task_service.list_tasks(
            self._session, status=status, priority=priority,
            assigned_to=self._subject.account_id if assigned_to_me else None,
            page=page, page_size=page_size)
        self.record_list_access(
            operation_id=operation_id, resource_kind=TASK_KIND, result_count=len(items),
            query_shape={"status": status, "priority": priority,
                         "assigned_to_me": assigned_to_me, "page": page,
                         "page_size": page_size})
        return items, total

    def match_queue(self, *, operation_id: str):
        """Slice 5 step 4: the match queue (G5-11), on the READ session,
        audited once with its count, not its ids (R6.3c)."""
        from . import opportunity_views

        items = opportunity_views.match_queue(self._session)
        self.record_list_access(
            operation_id=operation_id, resource_kind=MATCH_KIND, result_count=len(items),
            query_shape={"membership": "G5-11", "excluded_eligibility": ["REJECTED"]})
        return items

    def opportunity_queue(self, *, operation_id: str):
        """Slice 5 step 5: the opportunity queue (G5-11 (a)), on the READ
        session, audited once with its count, not its ids (R6.3c)."""
        from . import opportunity_views

        items = opportunity_views.opportunity_queue(self._session)
        self.record_list_access(
            operation_id=operation_id, resource_kind=OPPORTUNITY_KIND,
            result_count=len(items),
            query_shape={"membership": "G5-11 (a)", "excluded_status": ["CLOSED"]})
        return items

    def read_latest_diagnostic(self, request_id: uuid.UUID, operation_id: str):
        """Slice 4 step 8: the latest diagnostic run of a request (G4-15:
        counts and blocker summary only), staff-only and RECORDED.

        The request is loaded first through the staff loader, which records
        the read or the denial, so an unknown request answers as every staff
        read does. A request that exists and has never been run returns
        None: the route answers 404, since there is no diagnostic to
        conceal. "Latest" is the greatest `run_at`; equal instants are
        ordered by `diagnostic_run_id`, descending, so the answer is
        deterministic."""
        result = self.read_staff_resource(ResourceKind.REQUEST, request_id, operation_id)
        if not result.authorized:
            return result
        row = self._session.execute(text("""
            SELECT diagnostic_run_id, jsonb_build_object(
                       'diagnostic_run_id', diagnostic_run_id, 'request_id', request_id,
                       'run_at', run_at,
                       'ready_opportunity_count', ready_opportunity_count,
                       'actionable_unknown_count', actionable_unknown_count,
                       'near_match_count', near_match_count,
                       'blocker_summary', blocker_summary,
                       'suggested_actions', suggested_actions,
                       'relaxation_scenarios', relaxation_scenarios)::text AS body
              FROM turab.match_diagnostic_runs WHERE request_id = :r
             ORDER BY run_at DESC, diagnostic_run_id DESC LIMIT 1"""),
            {"r": request_id}).mappings().first()
        if row is None:
            return None
        self._auditor.read(subject=self._subject, operation_id=operation_id,
                           trace_id=self._trace_id, resource_kind=DIAGNOSTIC_KIND,
                           resource_id=row["diagnostic_run_id"])
        from .. import exact_json
        return exact_json.loads(row["body"])

    def record_list_access(
        self, *, operation_id: str, resource_kind: str, result_count: int,
        query_shape: dict | None = None,
    ) -> None:
        """R6.3c. One record for the whole list."""
        self._auditor.list_access(
            subject=self._subject,
            operation_id=operation_id,
            trace_id=self._trace_id,
            resource_kind=resource_kind,
            result_count=result_count,
            query_shape=query_shape,
        )
