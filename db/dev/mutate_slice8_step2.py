"""Slice 8 step 2, the addendum's four operations: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step2.py [T1 T2 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of step 2 (the approved Delta §3.0 to §3.4,
§4; plan §6.3, §6.8), in the file that carries it:
- T1-T14, T51: the routes: the checks and their order (§3.0), the answer to
  a lead gone at the lock, the bodies' schema (the date-time, the closed
  object, the status `allOf`);
- T15-T23: the queue's parameters: the limit's bounds and form, the cursor's
  shape;
- T24-T30: the page's query and its cursor (§3.4);
- T31-T40: the Call Brief (§3.3);
- T41-T50: audit and the recorded denials (§3.0, §4), a code, a role.

The staff lock of the status route is not mutated apart from the attempt's
(T51): the role gate refuses every role the lock refuses, so no call tells
either apart; the architecture guard holds each, as T51 shows for one.

Not mutated, with its reason: `statement_timestamp()` as the brief's
`as_of`: any time of the read answers the tests alike.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTES = "src/turab/api/routes/lead_workflow.py"
SVC = "src/turab/services/lead_workflow.py"
ACCESS = "src/turab/services/access.py"
COMMAND = "src/turab/services/command.py"
PROBLEMS = "src/turab/api/problems.py"
ADDENDUM = "docs/contract/addenda/ADD-SLICE8_external_lead_workflow.yaml"
TESTS = "tests/test_slice8_step2.py"

MUTATIONS = [
 # --- T1-T9: the routes ----------------------------------------------------------------
 ("T1 the attempt without its role check", ROUTES,
  "        lambda: command.authorize(ATTEMPT),\n", ""),
 ("T2 the status move without its role check", ROUTES,
  "        lambda: command.authorize(STATUS),\n", ""),
 ("T3 the attempt without its lead check", ROUTES,
  "        lambda: command.authorize_lead_exists(lead_id, ATTEMPT)))", "))"),
 ("T4 the status move without its lead check", ROUTES,
  "        lambda: command.authorize_lead_exists(lead_id, STATUS)))", "))"),
 ("T5 every check evaluated before any answer", ROUTES,
  "    for check in checks:\n        decision = check()\n",
  "    for decision in [check() for check in checks]:\n"),
 ("T6 a lead gone at the attempt's lock answered 404", ROUTES,
  "                operator_account_id=command.subject.account_id)\n"
  "        except lead_service.LeadNotFound:\n            raise LeadVanished() from None\n",
  "                operator_account_id=command.subject.account_id)\n"
  "        except lead_service.LeadNotFound:\n            raise\n"),
 ("T7 a lead gone at the status move's lock answered 404", ROUTES,
  "                consent_id=body.consent_id, reason_code=body.reason_code)\n"
  "        except lead_service.LeadNotFound:\n            raise LeadVanished() from None\n",
  "                consent_id=body.consent_id, reason_code=body.reason_code)\n"
  "        except lead_service.LeadNotFound:\n            raise\n"),
 ("T8 occurred_at taken in any form the parser takes", ROUTES,
  "        if not isinstance(value, str) or not _DATE_TIME.fullmatch(value):",
  "        if False:"),
 ("T9 the offset optional in occurred_at", ROUTES,
  '    r"([Zz]|[+-][0-9]{2}:[0-9]{2})", re.ASCII)',
  '    r"([Zz]|[+-][0-9]{2}:[0-9]{2})?", re.ASCII)'),
 ("T10 the bodies open to unknown fields", ROUTES,
  '    model_config = ConfigDict(extra="forbid")', '    model_config = ConfigDict()'),
 ("T11 CONSENTED without its party and grant passes the schema", ROUTES,
  '            if not {"party_id", "consent_id"} <= carried:',
  "            if False:"),
 ("T12 a party and a grant beside another status", ROUTES,
  '        elif carried & {"party_id", "consent_id"}:', "        elif False:"),
 ("T13 a closure without a reason passes the schema", ROUTES,
  '            if "reason_code" not in carried:', "            if False:"),
 ("T14 a reason beside another status", ROUTES,
  '        elif "reason_code" in carried:', "        elif False:"),
 # --- the queue's parameters ---------------------------------------------------------
 ("T15 the limit's default 100", SVC,
  "PAGE_DEFAULT, PAGE_MIN, PAGE_MAX = 50, 1, 200",
  "PAGE_DEFAULT, PAGE_MIN, PAGE_MAX = 100, 1, 200"),
 ("T16 a limit of 201 accepted", SVC,
  "PAGE_DEFAULT, PAGE_MIN, PAGE_MAX = 50, 1, 200",
  "PAGE_DEFAULT, PAGE_MIN, PAGE_MAX = 50, 1, 201"),
 ("T17 a limit of 0 accepted", SVC,
  "PAGE_DEFAULT, PAGE_MIN, PAGE_MAX = 50, 1, 200",
  "PAGE_DEFAULT, PAGE_MIN, PAGE_MAX = 50, 0, 200"),
 ("T18 a limit's form not checked", ROUTES,
  '_INTEGER = re.compile(r"-?[0-9]{1,9}", re.ASCII)',
  '_INTEGER = re.compile(r".{1,9}", re.ASCII)'),
 ("T19 a cursor of any length", SVC,
  "    if len(cursor) > CURSOR_MAX_LENGTH or not _CURSOR_ALPHABET.fullmatch(cursor):",
  "    if not _CURSOR_ALPHABET.fullmatch(cursor):"),
 ("T20 a cursor with more keys than the three", SVC,
  "    if not isinstance(doc, dict) or set(doc) != _CURSOR_KEYS:",
  "    if not isinstance(doc, dict) or not _CURSOR_KEYS <= set(doc):"),
 ("T21 a cursor of any version", SVC,
  "    if type(version) is not int or version != 1 or",
  "    if type(version) is not int or"),
 ("T22 a cursor whose version is true", SVC,
  "    if type(version) is not int or version != 1 or",
  "    if not isinstance(version, int) or version != 1 or"),
 ("T23 a cursor without an offset", SVC,
  "    if instant.tzinfo is None:\n        raise CursorInvalid()\n", ""),
 # --- T24-T30: the page's query and its cursor ---------------------------------------
 ("T24 the page after a cursor includes the cursor's own row", SVC,
  "                           > (CAST(:at AS timestamptz), CAST(:id AS uuid))",
  "                           >= (CAST(:at AS timestamptz), CAST(:id AS uuid))"),
 ("T25 the page after a cursor ordered by time alone", SVC,
  "> (CAST(:at AS timestamptz), CAST(:id AS uuid))\n"
  "                     ORDER BY discovered_at, external_lead_id",
  "> (CAST(:at AS timestamptz), CAST(:id AS uuid))\n"
  "                     ORDER BY discovered_at DESC, external_lead_id"),
 ("T26 the first page includes the terminal leads", SVC,
  "                     WHERE status NOT IN ('CONVERTED', 'DECLINED', 'CLOSED')\n"
  "                     ORDER BY",
  "                     WHERE true\n                     ORDER BY"),
 ("T27 the later pages include the terminal leads", SVC,
  "                     WHERE status NOT IN ('CONVERTED', 'DECLINED', 'CLOSED')\n"
  "                       AND (discovered_at",
  "                     WHERE true\n                       AND (discovered_at"),
 ("T28 no next page seen: LIMIT n", SVC,
  '            {"at": after[0], "id": after[1], "n": limit + 1}).mappings().all()',
  '            {"at": after[0], "id": after[1], "n": limit}).mappings().all()'),
 ("T29 the next cursor from the page's first item", SVC,
  "    last = page[-1]\n", "    last = page[0]\n"),
 ("T30 the cursor's time to the second", SVC,
  '.isoformat(timespec="microseconds")', '.isoformat(timespec="seconds")'),
 # --- T31-T38: the Call Brief --------------------------------------------------------
 ("T31 a revoked grant is current", SVC,
  "                              AND g.revoked_at IS NULL) AS consent_current",
  "                              ) AS consent_current"),
 ("T32 a grant of any status is current", SVC,
  "AND g.scope = 'ASSISTED_ENTRY' AND g.status = 'GRANTED'",
  "AND g.scope = 'ASSISTED_ENTRY'"),
 ("T33 a grant of any scope is current", SVC,
  "AND g.scope = 'ASSISTED_ENTRY' AND g.status = 'GRANTED'", "AND g.status = 'GRANTED'"),
 ("T34 a grant of any party is current", SVC,
  "                            WHERE g.party_id = el.party_id\n",
  "                            WHERE true\n"),
 ("T35 an unverified point is verified", SVC,
  "                              AND cp.control_status = 'VERIFIED_CONTROL')",
  "                              )"),
 ("T36 a point of any party is the lead's", SVC,
  "                            WHERE pcp.party_id = el.party_id\n",
  "                            WHERE true\n"),
 ("T37 the last attempt is the last recorded", SVC,
  "ORDER BY a.occurred_at DESC, a.recorded_at DESC, a.attempt_id DESC",
  "ORDER BY a.recorded_at DESC, a.attempt_id DESC"),
 ("T38 a REQUEST lead's payload fields not missing", SVC,
  "        missing += REQUEST_PAYLOAD_REQUIRED\n", "        pass\n"),
 ("T39 a PROPERTY lead's conversion not said unavailable", SVC,
  '        permission_needed.append("PROPERTY_CONVERSION_NOT_AVAILABLE")\n', "        pass\n"),
 ("T40 ASSISTED_ENTRY never needed", SVC,
  '    permission_needed = [] if held["CONSENT_CURRENT"] else ["ASSISTED_ENTRY"]',
  "    permission_needed = []"),
 # --- T41-T49: audit, the recorded denials, the codes, the roles -----------------------
 ("T41 the attempt's lead update not audited", SVC,
  "        {\"s\": status, \"t\": occurred_at, \"l\": lead_id})\n"
  "    _audit_update(session, lead_id, before)\n",
  "        {\"s\": status, \"t\": occurred_at, \"l\": lead_id})\n"),
 ("T42 the status move not audited", SVC,
  "        {\"s\": to, \"p\": party_id, \"r\": reason_code, \"l\": lead_id})\n"
  "    _audit_update(session, lead_id, before)\n",
  "        {\"s\": to, \"p\": party_id, \"r\": reason_code, \"l\": lead_id})\n"),
 ("T43 the unknown lead's command denial not recorded", COMMAND,
  "        if exists is None:\n"
  "            self._auditor.denied(\n"
  "                subject=self._subject, operation_id=operation_id,\n"
  "                trace_id=self._trace_id,\n"
  "                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,\n"
  "                resource_kind=EXTERNAL_LEAD_KIND, resource_id=lead_id)\n",
  "        if exists is None:\n"),
 ("T44 the lead check allows every id", COMMAND,
  "            {\"l\": lead_id}).scalar_one_or_none()\n        if exists is None:\n"
  "            self._auditor.denied(\n"
  "                subject=self._subject, operation_id=operation_id,\n"
  "                trace_id=self._trace_id,\n"
  "                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,\n"
  "                resource_kind=EXTERNAL_LEAD_KIND",
  "            {\"l\": lead_id}).scalar_one_or_none()\n        if False:\n"
  "            self._auditor.denied(\n"
  "                subject=self._subject, operation_id=operation_id,\n"
  "                trace_id=self._trace_id,\n"
  "                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,\n"
  "                resource_kind=EXTERNAL_LEAD_KIND"),
 ("T45 the unknown lead's brief denial not recorded", ACCESS,
  "        if brief is None:\n            self._auditor.denied(\n"
  "                subject=self._subject, operation_id=operation_id,\n"
  "                trace_id=self._trace_id,\n"
  "                reason_code=DenyReason.OBJECT_NOT_AUTHORIZED.value,\n"
  "                resource_kind=EXTERNAL_LEAD_KIND, resource_id=lead_id)\n",
  "        if brief is None:\n"),
 ("T46 the brief's read not recorded", ACCESS,
  "        self._auditor.read(subject=self._subject, operation_id=operation_id,\n"
  "                           trace_id=self._trace_id, resource_kind=EXTERNAL_LEAD_KIND,\n"
  "                           resource_id=lead_id)\n        return brief\n",
  "        return brief\n"),
 ("T47 the page's list access not recorded", ACCESS,
  "        rows, next_cursor = lead_workflow.queue_page(self._session, limit=limit, "
  "after=after)\n        self.record_list_access(",
  "        rows, next_cursor = lead_workflow.queue_page(self._session, limit=limit, "
  "after=after)\n        (lambda **_: None)("),
 ("T48 the brief's denial without its detail", ROUTES,
  "        return for_denial(brief.reason, trace_id_of(request), customer_scoped=False,\n"
  "                          detail=NOT_AVAILABLE)",
  "        return for_denial(brief.reason, trace_id_of(request), customer_scoped=False)"),
 ("T49 a terminal lead's attempt answered 422", PROBLEMS,
  '    ProblemCode.EXTERNAL_LEAD_TERMINAL: (409, "External lead closed"),',
  '    ProblemCode.EXTERNAL_LEAD_TERMINAL: (422, "External lead closed"),'),
 ("T50 the status move open to REVIEWER", ADDENDUM,
  "      operationId: postExternalLeadsLeadIdStatus\n"
  "      summary: Move an external lead to a status the workflow allows\n"
  "      tags: [External Leads]\n"
  "      security: [{BearerAuth: []}]\n"
  "      x-roles: [ADMIN, OPERATOR]\n",
  "      operationId: postExternalLeadsLeadIdStatus\n"
  "      summary: Move an external lead to a status the workflow allows\n"
  "      tags: [External Leads]\n"
  "      security: [{BearerAuth: []}]\n"
  "      x-roles: [ADMIN, OPERATOR, REVIEWER]\n"),
 ("T51 the attempt without its staff lock", ROUTES,
  "        lambda: command.authorize_staff_only(\n"
  "            ATTEMPT, \"recording a contact attempt is a staff action\"),\n", ""),
]


def _check_anchors() -> None:
    """Each anchor must name ONE site in its file: the runner replaces every
    occurrence, and a second site would weaken two rules under one name. Each
    mutation has its own label. Run before a run, never on import."""
    for name, rel, old, new in MUTATIONS:
        source = (ROOT / rel).read_text()
        assert source.count(old) == 1, (name, source.count(old))
        assert old != new, name
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 8 step 2: which test refuses which weakening of the four operations",
        TESTS, MUTATIONS, sys.argv[1:])
