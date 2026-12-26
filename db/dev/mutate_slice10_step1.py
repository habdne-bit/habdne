"""Slice 10 step 1, the customer's answer: which test refuses which weakened rule.

    .venv/bin/python db/dev/mutate_slice10_step1.py [S1 W3 ...] > /outside/the/tree.txt

- R*: the reason; S*: the state and the lock; W*: what is written; A*: who may
  answer; B*: the body; C*: CORRECTION-011. That
  an entry narrowing NOTHING is refused: `mutate_correction_004.py` C5.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

SVC = "src/turab/services/opportunity_responses.py"
CMD = "src/turab/services/command.py"
API = "src/turab/api/routes/matching.py"
AUD = "src/turab/services/audit_rows.py"
CON = "src/turab/auth/contract.py"
YML = "docs/contract/CONTRACT_CORRECTIONS.yaml"
TESTS = "tests/test_slice10_step1.py"

_SCOPE = "        result = load_opportunity(self._read_session, self._subject, opportunity_id)\n"
_STAFF = ("        if self.is_staff:\n"
          "            return self.authorize_opportunity_exists(opportunity_id, operation_id)\n")

MUTATIONS = [
 ("R1 any code is a reason", SVC,
  "if reason_code is not None and reason_code not in REASONS:", "if False:"),
 ("R2 OTHER is not a reason", SVC, '"DOCUMENT", "OTHER")', '"DOCUMENT")'),
 ("R3 the reason of a refusal only", SVC, '"reason": prepared.reason_code,',
  '"reason": prepared.reason_code if prepared.response == "NOT_SUITABLE" else None,'),
 ("S1 an unshared opportunity is answered", SVC, 'if opportunity["status"] == "NEW":',
  "if False:"),
 ("S2 a refusal engages", SVC, 'ENGAGING = frozenset({"INTERESTED", "NEED_MORE_INFORMATION"})',
  'ENGAGING = frozenset({"INTERESTED", "NEED_MORE_INFORMATION", "NOT_SUITABLE"})'),
 ("S3 a question does not engage", SVC,
  'ENGAGING = frozenset({"INTERESTED", "NEED_MORE_INFORMATION"})',
  'ENGAGING = frozenset({"INTERESTED"})'),
 ("S4 the first engagement is re-dated", SVC,
  'engages = opportunity["status"] == "SHARED" and prepared', "engages = prepared"),
 ("S5 the transaction's time", SVC, ":comment, clock_timestamp()", ":comment, now()"),
 ("S6 the opportunity is not locked", SVC,
  "    opportunity = _lock(session, opportunity_id)\n",
  "    opportunity = session.execute(text(\"SELECT opportunity_id, request_id, property_id, \"\n"
  "        \"status::text AS status FROM turab.opportunities WHERE opportunity_id = :o\"),\n"
  "        {\"o\": opportunity_id}).mappings().one()\n"),
 ("W1 the activity is not dated", SVC, "last_activity_at = :at\n",
  "last_activity_at = last_activity_at\n"),
 ("W2 no audit row", SVC, 'audit_rows.write(session, "opportunity_responses",',
  '(lambda *a: None)(session, "opportunity_responses",'),
 ("W3 the comment in the audit row", AUD,
  '    "opportunity_responses": ("comment",),\n', ""),
 ("W4 the comment in the interaction", SVC, "channel=None, note=None,",
  "channel=None, note=comment,"),
 ("W5 a customer recorded as staff", SVC,
  '"CUSTOMER" if staff_account_id is None else "STAFF"', '"STAFF"'),
 ("W6 a question is an ordinary note", SVC,
  'kind="INFO_REQUEST" if prepared.response == "NEED_MORE_INFORMATION" else "OTHER"',
  'kind="OTHER"'),
 ("W7 the comment lost", SVC, '"comment": comment})', '"comment": None})'),
 ("W8 the answer rewrites the request", SVC,
  "    engages = opportunity",
  "    session.execute(text(\"UPDATE turab.requests SET notes = 'x' WHERE request_id = :r\"),\n"
  "                    {\"r\": opportunity[\"request_id\"]})\n    engages = opportunity"),
 ("A1 a customer answers any opportunity", CMD, _SCOPE,
  _SCOPE + "        return ALLOW_DECISION\n"),
 ("A2 staff are not told apart", CMD, _STAFF, ""),
 ("A3 the customer's refusal is not recorded", CMD,
  "        if not result.authorized:\n            reason = result.reason or "
  "DenyReason.OBJECT_NOT_AUTHORIZED\n            self._auditor.denied(\n"
  "                subject=self._subject, operation_id=operation_id, trace_id=self._trace_id,\n"
  "                reason_code=reason.value, resource_kind=result.kind.value,\n"
  "                resource_id=opportunity_id)\n"
  "            return deny(reason, \"not an available opportunity\")",
  "        if not result.authorized:\n            reason = result.reason or "
  "DenyReason.OBJECT_NOT_AUTHORIZED\n"
  "            return deny(reason, \"not an available opportunity\")"),
 ("A4 the role is not checked", API, "for decision in (command.authorize(ANSWER),\n"
  "                     command", "for decision in (\n                     command"),
 ("A5 the customer is told it exists", API,
  "command.authorize_opportunity_scope(opportunity_id, ANSWER)):\n"
  "        if not decision.allowed:\n"
  "            return for_denial(decision.reason, trace_id_of(request),\n"
  "                              customer_scoped=not command.is_staff",
  "command.authorize_opportunity_scope(opportunity_id, ANSWER)):\n"
  "        if not decision.allowed:\n"
  "            return for_denial(decision.reason, trace_id_of(request),\n"
  "                              customer_scoped=False"),
 ("B1 a refusal without a reason", API,
  'if self.response == "NOT_SUITABLE" and self.reason_code is None:', "if False:"),
 ("B2 NUL reaches the database", API, 'if value is not None and "\\x00" in value:',
  "if False:"),
 ("B3 an open body", API,
  "    it answers with its own code.\"\"\"\n\n    model_config = ConfigDict(extra=\"forbid\")",
  "    it answers with its own code.\"\"\"\n\n    model_config = ConfigDict(extra=\"ignore\")"),
 ("B4 a comment may be null", API, '"note", "channel", "reason_code", "comment", mode="before"',
  '"note", "channel", "reason_code", mode="before"'),
 ("C1 the condition on another answer", YML, "            const: NOT_SUITABLE\n",
  "            const: INTERESTED\n"),
 ("C2 a condition alone is refused", CON,
  'if not require and not entry.get("add_all_of"):', "if not require:"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 10 step 1: which test refuses which weakened rule of the answer",
        TESTS, MUTATIONS, sys.argv[1:])
