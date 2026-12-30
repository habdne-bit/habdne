"""Red-team D05, a POTENTIAL property on its owner's word: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_d05.py [M1 S1 E1 O1 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of `docs/gate/D05_PLAN.md` in the file that carries it:
M the migration, S the statement, E the evaluation, O the opportunity.

The migration was written together with its tests, so those were not seen failing first; the
M mutations are what shows that they can.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

MIG = "db/migrations/versions/0013_willingness_statements.py"
SAID = "src/turab/services/willingness.py"
ROUTE = "src/turab/api/routes/willingness.py"
CAND = "src/turab/matching/candidates.py"
SNAP = "src/turab/matching/snapshots.py"
RULES = "src/turab/matching/rules.py"
GATES = "src/turab/matching/gates.py"
DIAG = "src/turab/matching/diagnostic_rules.py"
WORDS = "src/turab/matching/explain.py"
AGAIN = "src/turab/matching/reconstruct.py"
RUN = "src/turab/services/matching_run.py"
FIND = "src/turab/services/discovery.py"
NOW = "src/turab/services/currency.py"
REVIEW = "src/turab/services/match_review.py"
CMDS = "src/turab/services/opportunity_commands.py"
CALLS = "src/turab/services/communication.py"
PILOT = "src/turab/services/pilot_report.py"

M_TESTS = "tests/test_migration_0013_willingness_statements.py"
S_TESTS = "tests/test_d05_willingness.py"
E_TESTS = "tests/test_d05_evaluation.py"
O_TESTS = "tests/test_d05_opportunity.py"

MUTATIONS = [
 # --- the migration ----------------------------------------------------------------------------
 ("M1 a statement about a RENT", MIG, "CHECK (transaction_type = 'SALE')", "CHECK (true)",
  M_TESTS),
 ("M2 any stance", MIG, "CHECK (stance IN ('WILLING', 'NOT_WILLING'))", "CHECK (true)", M_TESTS),
 ("M3 a negative price", MIG, "CHECK (expected_price_dzd >= 0)", "CHECK (true)", M_TESTS),
 ("M4 a refusal with a price", MIG, "stance = 'WILLING' OR expected_price_dzd IS NULL", "true",
  M_TESTS),
 ("M5 a statement rewritten", MIG, "BEFORE UPDATE OR DELETE", "BEFORE DELETE", M_TESTS),
 ("M6 a statement deleted", MIG, "BEFORE UPDATE OR DELETE", "BEFORE UPDATE", M_TESTS),
 ("M7 not audited", MIG, "AFTER INSERT\n", "AFTER UPDATE\n", M_TESTS),
 ("M8 deleted with its property, party or recorder", MIG, "ON DELETE RESTRICT",
  "ON DELETE CASCADE", M_TESTS),
 ("M9 the reason in another category", MIG, "'FRESHNESS'", "'MATCH'", M_TESTS),
 ("M10 the downgrade drops statements", MIG, "IF n > 0 THEN", "IF false THEN", M_TESTS),

 # --- the statement ----------------------------------------------------------------------------
 ("S1 the latest entered, not the latest said", SAID,
  '_LATEST = "s.stated_at DESC, s.recorded_at DESC,', '_LATEST = "s.recorded_at DESC,', S_TESTS),
 ("S2 of two at one moment, any", SAID,
  "s.recorded_at DESC, s.willingness_statement_id DESC", "s.recorded_at ASC", S_TESTS),
 ("S3 a relation that ended still counts", SAID,
  "AND r.party_id = s.party_id\n                      AND {CURRENT})",
  "AND r.party_id = s.party_id)", S_TESTS),
 ("S4 the property not locked", SAID, '"FOR NO KEY UPDATE"', '""', S_TESTS),
 ("S5 an alias accepted", SAID, "        refuse_alias(session, property_id)\n",
  "        pass\n", S_TESTS),
 ("S6 a property that is not potential accepted", SAID, '    if supply != "POTENTIAL":\n',
  "    if False:\n", S_TESTS),
 ("S7 beside an offer", SAID,
  '"WHERE property_id = :p)"), {"p": property_id}).scalar_one():',
  '"WHERE property_id = :p AND false)"), {"p": property_id}).scalar_one():', S_TESTS),
 ("S8 by a party with no relation in force", SAID,
  'f"WHERE property_id = :p AND party_id = :party AND {CURRENT})"),',
  '"WHERE property_id = :p AND party_id = :party)"),', S_TESTS),
 ("S9 said in the future", SAID, "stated_at is not None and stated_at > now", "False", S_TESTS),
 ("S10 the price in the provenance row", SAID, 'row["expected_price_dzd"] is not None,\n',
  'row["expected_price_dzd"],\n', S_TESTS),
 ("S11 a customer records one", ROUTE,
  "    for decision in (command.authorize(operation), command.authorize_staff_only(\n"
  '            operation, "recording a willingness statement is a staff action")):\n',
  "    for decision in ():\n", S_TESTS),
 ("S12 a customer reads them", ROUTE, "    if not decision.allowed:\n        return for_denial("
  "decision.reason, trace_id_of(request),\n                          customer_scoped",
  "    if False:\n        return for_denial(decision.reason, trace_id_of(request),\n"
  "                          customer_scoped", S_TESTS),
 ("S13 a refusal that names a price", ROUTE,
  'self.stance == "NOT_WILLING" and "expected_price_dzd" in', 'False and "" in', S_TESTS),
 ("S14 a time without an offset", ROUTE, "if value.tzinfo is None:", "if False:", S_TESTS),

 # --- the evaluation: only if ------------------------------------------------------------------
 ("E1 a RENT request uses a statement", CAND, ']) if offer_type == "SALE" else {}', "])",
  E_TESTS),
 ("E2 a refusal ignored", CAND, "            if refusals:", "            if False:", E_TESTS),
 ("E3 only the last to speak may refuse", CAND, "for s in statements\n", "for s in statements[:1]\n",
  E_TESTS),
 ("E4 the first to speak evaluated", CAND, 'statements[0]["willing', 'statements[-1]["willing',
  E_TESTS),
 ("E5 the willing parties not counted", CAND, ", len(statements)))", ", 1))", E_TESTS),
 ("E6 a property with an offer follows the statement", CAND,
  'row["supply_mode"] == "POTENTIAL" and row["offers_on_property"] == 0',
  'row["supply_mode"] == "POTENTIAL"', E_TESTS),
 # --- re-confirmation and permission
 ("E7 the window of a request", SNAP, '_state(statement["stated_at"], days["offer_terms"], as_of)',
  '_state(statement["stated_at"], days["request"], as_of)', E_TESTS),
 ("E8 a stale statement passes", GATES, '    if "willingness" in freshness:\n', "    if False:\n",
  E_TESTS),
 ("E9 anyone's consent on the property counts", SNAP,
  "binding_state(binding, party_id, as_of)",
  'binding_state(binding, binding["grant_party_id"], as_of)', E_TESTS),
 ("E10 a consent missing said to be an offer's", GATES,
  'subject = "OFFER" if permission.get("offer_id") is not None else "PROPERTY"',
  'subject = "OFFER"', E_TESTS),
 ("E11 no one asked to contact the owner", GATES,
  ',\n                                  ("WILLINGNESS", "PROPERTY", "CONTACT_PARTY")):', "):",
  E_TESTS),
 ("E12 an action on an offer that is not there", GATES,
  'terms = "PROPERTY_OFFER" if subjects["PROPERTY_OFFER"] is not None else "PROPERTY"',
  'terms = "PROPERTY_OFFER"', E_TESTS),
 ("E13 the diagnostic asks for a price", DIAG, '(3, "PROPERTY", "CONTACT_PARTY")',
  '(3, "PROPERTY", "CONFIRM_PRICE")', E_TESTS),
 ("E14 the wording speaks of an offer", WORDS,
  'PROPERTY_PERMISSION_WORDING if reason["subject"] == "PROPERTY"',
  'PROPERTY_PERMISSION_WORDING if False', E_TESTS),
 ("E24 the offer reconfirmed before the request", GATES,
  '    for subject, entity, kind in (("REQUEST", "REQUEST", "RECONFIRM_REQUEST"),\n'
  '                                  ("PROPERTY", "PROPERTY", "RECONFIRM_PROPERTY"),\n'
  '                                  ("OFFER", "PROPERTY_OFFER", "CONFIRM_PRICE"),\n',
  '    for subject, entity, kind in (("OFFER", "PROPERTY_OFFER", "CONFIRM_PRICE"),\n'
  '                                  ("REQUEST", "REQUEST", "RECONFIRM_REQUEST"),\n'
  '                                  ("PROPERTY", "PROPERTY", "RECONFIRM_PROPERTY"),\n',
  E_TESTS),
 # --- the price
 ("E15 the figure in the criterion's row", RULES, '{"expected_price_stated": ask is not None}',
  '{"expected_price_stated": ask}', E_TESTS),
 ("E16 the distance in the criterion's row", RULES, "(None if private or maximum is None",
  "(None if maximum is None", E_TESTS),
 ("E17 the figure proposed as a relaxation", DIAG,
  ' and "asking_price_dzd" in c["property_value"]:', ":", E_TESTS),
 ("E18 the price not read", RULES, '"expected_price_dzd" if private else "asking_price_dzd"',
  '"asking_price_dzd"', E_TESTS),
 ("E19 the task speaks of the offer's price", RUN,
  '    ("CONFIRM_PRICE", "PROPERTY"): "Confirm the price the owner expects",  # D05\n', "",
  E_TESTS),
 ("E20 suggested without an offer", FIND, "if c.offer_id is not None]", "if True]", E_TESTS),
 # --- replay
 ("E21 an old next action replayed by the new version", WORDS, "*(version or NEXT_ACTION)",
  "*NEXT_ACTION", E_TESTS),
 ("E23 the recorded next action not passed on", AGAIN,
  """,
        version=tuple(engine["next_action"].split("@")))""", ")", E_TESTS),
 ("E22 the statement's freshness not replayed", AGAIN, '.get("kind") == "POTENTIAL":',
  '.get("kind") == "NONE":', E_TESTS),

 # --- the opportunity --------------------------------------------------------------------------
 ("O1 a refusal only needs confirmation", NOW, '"NOT_WILLING": INVALID',
  '"NOT_WILLING": NEEDS_CONFIRMATION', O_TESTS),
 ("O2 no word in force only needs confirmation", NOW, '"NOT_STATED": INVALID',
  '"NOT_STATED": NEEDS_CONFIRMATION', O_TESTS),
 ("O3 changed terms still valid", NOW, '"TERMS_CHANGED": NEEDS_CONFIRMATION',
  '"TERMS_CHANGED": VALID', O_TESTS),
 ("O4 an offer made since still valid", NOW, '"OFFER_EXISTS": NEEDS_CONFIRMATION',
  '"OFFER_EXISTS": VALID', O_TESTS),
 ("O5 another party's word taken", NOW, 'TERMS = ("party_id", ', "TERMS = (", O_TESTS),
 ("O6 another price taken", NOW, '"expected_price_dzd", "price_negotiable")',
  '"price_negotiable")', O_TESTS),
 ("O7 another negotiability taken", NOW, '"expected_price_dzd", "price_negotiable")',
  '"expected_price_dzd")', O_TESTS),
 ("O8 another's refusal not looked for", NOW, 'refusals = [s for s in stated if',
  "refusals = [s for s in stated[:1] if", O_TESTS),
 ("O9 the window of a request", NOW, 'fresh(stated_at, days["offer_terms"])',
  'fresh(stated_at, days["request"])', O_TESTS),
 ("O10 the permission read on the old statement", NOW,
  'said["stated_at"], said["willingness_statement_id"]',
  'said["stated_at"], evaluated["willingness_statement_id"]', O_TESTS),
 ("O11 the relations not locked", NOW,
  "             ORDER BY party_property_relation_id FOR SHARE", "", O_TESTS),
 ("O12 the relations locked after the property", NOW,
  "    if offer_id is None:\n        session.execute(text(\"\"\"\n"
  "            SELECT 1 FROM turab.party_property_relations WHERE property_id = :p\n",
  "    if offer_id is None:\n        session.execute(text(\"SELECT 1 FROM turab.properties \"\n"
  "            \"WHERE property_id = :p \" + mode), {\"p\": property_id})\n"
  "        session.execute(text(\"\"\"\n"
  "            SELECT 1 FROM turab.party_property_relations WHERE property_id = :p\n", O_TESTS),
 ("O13 a refusal in flight not waited for", NOW,
  'mode = "FOR UPDATE" if exclusive else "FOR SHARE"',
  'mode = "FOR UPDATE" if exclusive else ""', O_TESTS),
 ("O14 contact first asked for an offer only", CMDS,
  "(b.offer_id = :o OR b.property_id = :p) AND b.purpose", "b.offer_id = :o AND b.purpose",
  O_TESTS),
 ("O15 a refusal speaks of an offer", CMDS,
  "'owner' if opportunity['current_offer_id'] is None else 'offer'", "'offer'", O_TESTS),
 ("O16 a later match said to be of an offer", REVIEW,
  'return "property" if match["evaluated_offer_id"] is None else "offer"', 'return "offer"',
  O_TESTS),
 ("O17 a review's task speaks of the offer's price", REVIEW,
  "    if match[\"evaluated_offer_id\"] is None and task_type in TITLES_WITHOUT_OFFER:\n",
  "    if False:\n", O_TESTS),
 ("O18 a review cannot ask for the owner", REVIEW,
  '    "OWNER_WILLINGNESS_UNKNOWN": "CONTACT_PARTY",  # D05\n', "", O_TESTS),
 ("O19 a call with the owner refused", CALLS,
  "ELSE (m.commercial_context_snapshot->>'party_id')::uuid END AS seller", "END AS seller",
  O_TESTS),
 ("O20 the sale read from the offer alone", CALLS,
  "ELSE m.commercial_context_snapshot->>'transaction_type'\n", "\n", O_TESTS),
 ("O21 a stale statement not reported", PILOT,
  "THEN NOT {_fresh('said.stated_at', 'offer_terms')}", "THEN false", O_TESTS),
 ("O22 another's word refreshes it in the report", PILOT,
  "           AND s.party_id = (m.commercial_context_snapshot->>'party_id')::uuid) said",
  ") said", O_TESTS),
]


def _check_anchors() -> None:
    for name, rel, old, new, test in MUTATIONS:
        source = (ROOT / rel).read_text(encoding="utf-8")
        assert source.count(old) >= 1, (name, source.count(old))
        assert source.replace(old, new) != source, (name, "changes nothing")
        assert (ROOT / test).is_file(), (name, test)


if __name__ == "__main__":
    _check_anchors()
    run("D05: mutation evidence", (M_TESTS, S_TESTS, E_TESTS, O_TESTS), MUTATIONS,
        set(sys.argv[1:]))
