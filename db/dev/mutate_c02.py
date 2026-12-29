"""Red-team C02, an interest converted: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_c02.py [C1 C2 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of the Contract Delta
(`docs/gate/drafts/CONTRACT_DELTA_C02_interest_conversion.md`) in the file that carries it.
The grant's own checks are here too, since this command now shares them.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTE = "src/turab/api/routes/interests.py"
SVC = "src/turab/services/interests.py"
REQ = "src/turab/services/requests.py"
GRANT = "src/turab/services/consent.py"
CMD = "src/turab/services/command.py"
TESTS = "tests/test_c02_interest_conversion.py"

MUTATIONS = [
 # --- the route -----------------------------------------------------------------------------
 ("C1 the role not checked", ROUTE,
  "    decision = command.authorize(operation)\n    if not decision.allowed:\n",
  "    decision = command.authorize(operation)\n    if False:\n"),
 ("C2 a request and an id accepted together, or neither", ROUTE,
  "        if (self.request is None) == (self.request_id is None):\n", "        if False:\n"),
 ("C3 the body open", ROUTE,
  '    model_config = ConfigDict(extra="forbid")\n\n    request:',
  '    model_config = ConfigDict(extra="ignore")\n\n    request:'),
 ("C4 staff need name no consent", ROUTE,
  "    if command.is_staff != (body.consent_id is not None):\n",
  "    if not command.is_staff and body.consent_id is not None:\n"),
 ("C5 a customer may name a consent", ROUTE,
  "    if command.is_staff != (body.consent_id is not None):\n",
  "    if command.is_staff and body.consent_id is None:\n"),
 ("C6 whose interest it is not checked", ROUTE,
  "    scope = command.authorize_interest_scope(interest_id, operation)\n"
  "    if not scope.allowed:\n",
  "    scope = command.authorize_interest_scope(interest_id, operation)\n    if False:\n"),
 ("C7 another's interest answered 403", ROUTE,
  "trace_id_of(request), customer_scoped=True)\n    given",
  "trace_id_of(request), customer_scoped=False)\n    given"),
 ("C8 a customer's request made as staff make one", ROUTE,
  "            by_staff=command.is_staff, consent_id", "            by_staff=True, consent_id"),
 ("C9 null accepted for the request", ROUTE,
  "    request: RequestConversionPayload = None",
  "    request: RequestConversionPayload | None = None"),
 ("C10 null accepted for the consent", ROUTE,
  "    consent_id: uuid.UUID = None", "    consent_id: uuid.UUID | None = None"),
 ("C11 null accepted for the request's id", ROUTE,
  "    request_id: uuid.UUID = None", "    request_id: uuid.UUID | None = None"),
 ("C12 the denial not recorded with its kind", CMD,
  "                reason_code=reason.value, resource_kind=result.kind.value,\n"
  "                resource_id=interest_id)",
  "                reason_code=reason.value)"),
 # --- which interest (rules 2 and 3) ----------------------------------------------------------
 ("C13 the interest read without its lock", SVC,
  "WHERE interest_id = :i FOR UPDATE", "WHERE interest_id = :i"),
 ("C14 no interest is not answered", SVC,
  "    if interest is None:\n        raise InterestNotFound()\n", ""),
 ("C15 an interest converted or closed converted again", SVC,
  '    if interest["status"] != "ACTIVE":\n', "    if False:\n"),
 ("C16 a closed interest converted", SVC,
  '    if interest["status"] != "ACTIVE":\n',
  '    if interest["status"] == "CONVERTED_TO_REQUEST":\n'),
 # --- staff's grant (rule 6) --------------------------------------------------------------------
 ("C17 staff's grant not checked", SVC,
  "    if by_staff:\n        consent_service.require", "    if False:\n        consent_service.require"),
 ("C18 the grant read without its lock", GRANT,
  "FROM turab.consent_grants WHERE consent_id = :c FOR SHARE\"\"\"",
  "FROM turab.consent_grants WHERE consent_id = :c\"\"\""),
 ("C19 a grant whose status is not GRANTED accepted", GRANT,
  'grant["status"] != "GRANTED" or ', ""),
 ("C20 a grant of another scope accepted", GRANT, 'or grant["scope"] != scope or', "or"),
 ("C21 a grant of another party accepted", GRANT,
  ' or grant["party_id"] != party_id):\n        raise ConsentNotCurrent',
  "):\n        raise ConsentNotCurrent"),
 # --- the request (rules 4 and 5) ------------------------------------------------------------------
 ("C22 what staff make recorded as self-managed", REQ,
  'management_mode="ASSISTED" if assisted else "SELF_MANAGED",\n'
  '        claim_status="UNCLAIMED" if assisted else "CLAIMED",',
  'management_mode="SELF_MANAGED",\n        claim_status="CLAIMED",'),
 ("C23 what a customer says recorded as staff's", REQ,
  "channel = UpdateChannel.STAFF_RECORDED if assisted else UpdateChannel.SELF_SERVICE",
  "channel = UpdateChannel.STAFF_RECORDED"),
 ("C24 the criteria dropped", REQ,
  '    for criterion in given.get("criteria") or ():', "    for criterion in ():"),
 ("C25 another party's request linked", SVC,
  '    if row is None or row["party_id"] != party_id:\n', "    if row is None:\n"),
 ("C26 a closed request linked", SVC, '    if row["status"] == "CLOSED":\n', "    if False:\n"),
 ("C27 the request to link read without its lock", SVC, " FOR NO KEY UPDATE", ""),
 ("C28 the request to link locked for sharing", SVC, " FOR NO KEY UPDATE", " FOR SHARE"),
 ("C29 the grant never bound", SVC,
  "    if by_staff and not _bound(session, consent_id, request_id):\n", "    if False:\n"),
 ("C30 the grant bound again", SVC,
  "    if by_staff and not _bound(session, consent_id, request_id):\n", "    if by_staff:\n"),
 ("C31 a binding no longer in force taken for one that is", SVC,
  "\n                   AND revoked_at IS NULL", ""),
 # --- what is written (rule 8) -----------------------------------------------------------------------
 ("C32 the interest left ACTIVE", SVC,
  "SET status = 'CONVERTED_TO_REQUEST', converted_request_id = :r",
  "SET converted_request_id = :r"),
 ("C33 the request not named on the interest", SVC,
  "SET status = 'CONVERTED_TO_REQUEST', converted_request_id = :r",
  "SET status = 'CONVERTED_TO_REQUEST', converted_request_id = COALESCE(NULL, "
  "converted_request_id, CASE WHEN false THEN :r END)"),
 ("C34 the conversion not audited", SVC,
  '    audit_rows.write(session, "interests", interest_id, "UPDATE", before,\n'
  '                     audit_rows.row_json(session, "interests", interest_id))\n', ""),
 ("C35 a link answered as a new request", SVC,
  '"CREATED" if linked_request_id is None else "LINKED"', '"CREATED"'),
]


def _check_anchors() -> None:
    """Each anchor names ONE site in its file; each mutation has its own label."""
    for name, rel, old, new in MUTATIONS:
        source = (ROOT / rel).read_text()
        assert source.count(old) == 1, (name, source.count(old))
        assert old != new, name
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB - red-team C02: which test refuses which weakening of the conversion",
        TESTS, MUTATIONS, sys.argv[1:])
