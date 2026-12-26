"""Slice 8 step 1, the lead workflow service: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step1.py [S1 S2 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of `services/lead_workflow.py` (plan §5A.1,
the approved Delta §3.1 and §3.2, F8-13):
- S1-S12: the attempt: the terminal refusal, the channel, the clock, the
  derived status, `last_contact_at`, the lead's lock;
- S13-S29: the status command: the inputs, the table of moves, the reason,
  the grant read FOR SHARE and each of its conditions, what it writes.

Many of these weakenings are also refused by `0009`'s trigger, the backstop:
the test then fails because the refusal is the database's, not the typed
error the command owes (`LeadInputInvalid`, `TransitionNotAllowed`). That is
the kill: the command's own check is what answers before any write.

Not mutated, each with its reason:
- either half of the outcome check (`outcome_code not in OUTCOME_STATUS`,
  `_code_in(..., "LEAD_CONTACT")`): `OUTCOME_STATUS`'s four keys are the four
  LEAD_CONTACT codes `0009` inserts (`test_a_the_eight_codes_are_in_their_
  categories`), so each half refuses exactly what the other does; removing
  both at once is not a single site;
- the moment of the input checks (before the lock): moving them after the
  lock refuses the same calls with the same errors; nothing is written in
  between, so no test can tell them apart.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

SVC = "src/turab/services/lead_workflow.py"
TESTS = "tests/test_slice8_step1.py"

MUTATIONS = [
 # --- S1-S12: the attempt ------------------------------------------------------------
 ("S1 an attempt on a terminal lead recorded", SVC,
  "    if lead[\"status\"] in TERMINAL:\n        raise LeadTerminal()\n"
  "    if channel not in ATTEMPT_CHANNELS:", "    if channel not in ATTEMPT_CHANNELS:"),
 ("S2 any channel of the column's type accepted", SVC,
  "    if channel not in ATTEMPT_CHANNELS:", "    if False:"),
 ("S3 EMAIL among the attempt's channels", SVC,
  'ATTEMPT_CHANNELS = frozenset({"PHONE", "WHATSAPP", "SMS", "IN_PERSON", "OTHER"})',
  'ATTEMPT_CHANNELS = frozenset({"PHONE", "WHATSAPP", "SMS", "IN_PERSON", "OTHER", "EMAIL"})'),
 ("S4 a future occurrence left to the database", SVC,
  "    if occurred_at > now:", "    if False:"),
 ("S5 a future occurrence within a year accepted", SVC,
  "    if occurred_at > now:", "    if occurred_at > now.replace(year=now.year + 1):"),
 ("S6 the status derived from every status", SVC,
  "OUTCOME_STATUS[outcome_code] if lead[\"status\"] in REACHABLE_FROM",
  "OUTCOME_STATUS[outcome_code] if True"),
 ("S7 the status never derived", SVC,
  "    status = (OUTCOME_STATUS[outcome_code] if lead[\"status\"] in REACHABLE_FROM\n"
  "              else lead[\"status\"])",
  "    status = lead[\"status\"]"),
 ("S8 NO_ANSWER leads to UNREACHABLE", SVC,
  '    "LEAD_NO_ANSWER": "CONTACT_ATTEMPTED",', '    "LEAD_NO_ANSWER": "UNREACHABLE",'),
 ("S9 an UNREACHABLE lead's status not derived", SVC,
  'REACHABLE_FROM = frozenset({"DISCOVERED", "CONTACT_ATTEMPTED", "UNREACHABLE"})',
  'REACHABLE_FROM = frozenset({"DISCOVERED", "CONTACT_ATTEMPTED"})'),
 ("S10 last_contact_at overwritten by an earlier occurrence", SVC,
  "last_contact_at = GREATEST(last_contact_at, CAST(:t AS timestamptz))",
  "last_contact_at = CAST(:t AS timestamptz)"),
 ("S11 last_contact_at not written", SVC,
  ",\n                       last_contact_at = GREATEST(last_contact_at, CAST(:t AS timestamptz))",
  ""),
 ("S12 the lead read without its lock", SVC,
  "last_contact_at\n                  FROM turab.external_leads WHERE external_lead_id = :l"
  " FOR UPDATE\"\"\"",
  "last_contact_at\n                  FROM turab.external_leads WHERE external_lead_id = :l\"\"\""),
 # --- S13-S29: the status command ----------------------------------------------------
 ("S13 a status outside the command accepted", SVC,
  "    if to not in COMMAND_MOVES:", "    if False:"),
 ("S14 a closure without a reason left to the database", SVC,
  "    if closing and reason_code is None:", "    if False:"),
 ("S15 a reason elsewhere left to the database", SVC,
  "    if not closing and reason_code is not None:", "    if False:"),
 ("S16 CONSENTED without its party or grant passes the input check", SVC,
  "    if consenting and (party_id is None or consent_id is None):", "    if False:"),
 ("S17 a party elsewhere accepted", SVC,
  "    if not consenting and (party_id is not None or consent_id is not None):", "    if False:"),
 ("S18 the table of moves not checked", SVC,
  "    if lead[\"status\"] not in COMMAND_MOVES[to]:", "    if False:"),
 ("S19 a move added: DISCOVERED -> CONSENT_PENDING", SVC,
  '    "CONSENT_PENDING": frozenset({"CONTACTED"}),',
  '    "CONSENT_PENDING": frozenset({"CONTACTED", "DISCOVERED"}),'),
 ("S20 a move dropped: CONSENTED -> PENDING_INFO", SVC,
  '    "PENDING_INFO": frozenset({"CONSENTED"}),', '    "PENDING_INFO": frozenset(),'),
 ("S21 the closure's code not checked", SVC,
  '    if closing and not _code_in(session, reason_code, "LEAD_CLOSURE"):', "    if False:"),
 ("S22 the grant read without its lock (F8-13)", SVC,
  " " * 22 + "FROM turab.consent_grants WHERE consent_id = :c FOR SHARE\"\"\"",
  " " * 22 + "FROM turab.consent_grants WHERE consent_id = :c\"\"\""),
 ("S23 a missing grant not refused", SVC, "        if (grant is None or grant", "        if (grant"),
 ("S24 the grant's status not checked", SVC,
  '        if (grant is None or grant["status"] != "GRANTED" or grant["revoked_at"]',
  '        if (grant is None or grant["revoked_at"]'),
 ("S25 the grant's revoked_at not checked", SVC,
  '        if (grant is None or grant["status"] != "GRANTED" or grant["revoked_at"] is not None\n',
  '        if (grant is None or grant["status"] != "GRANTED"\n'),
 ("S26 the grant's scope not checked", SVC,
  " " * 16 + 'or grant["scope"] != "ASSISTED_ENTRY" or', " " * 16 + "or"),
 ("S27 the grant's party not checked", SVC,
  " " * 16 + 'or grant["scope"] != "ASSISTED_ENTRY" or grant["party_id"] != party_id):',
  " " * 16 + 'or grant["scope"] != "ASSISTED_ENTRY"):'),
 ("S28 the party not recorded", SVC,
  "party_id = COALESCE(CAST(:p AS uuid), party_id),", "party_id = party_id,"),
 ("S29 the reason not recorded", SVC,
  "                       close_reason_code = :r\n",
  "                       close_reason_code = close_reason_code\n"),
]


def _check_anchors() -> None:
    """Each anchor must name ONE site: the runner replaces every occurrence,
    and a second site would weaken two rules under one name. Each mutation
    has its own label. Run before a run, never on import."""
    source = (ROOT / SVC).read_text()
    for name, _rel, old, _new in MUTATIONS:
        assert source.count(old) == 1, (name, source.count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 8 step 1: which test refuses which weakening of the lead workflow",
        TESTS, MUTATIONS, sys.argv[1:])
