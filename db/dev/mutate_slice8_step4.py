"""Slice 8 step 4, the Direct Interest: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step4.py [I1 I2 ...] > /outside/the/tree.txt

Each mutation weakens ONE rule of step 4 (plan §5A.5 items 1 to 7, §5A.7),
in the file that carries it:
- I1-I4: the route: the role, the party scope and its concealment, the
  closed body;
- I5-I11: the service: the party read, the eligibility read, the three
  constraint mappings, the audit row, the audited table;
- I12-I17: `public_listing.is_listed`, predicate by predicate;
- I18: the code's status in the catalogue;
- I19: rent, which is not published (C01).

Not mutated, each with its reason:
- eligibility moved from `prepare` into the handler: the handler's refusal
  rolls the key's claim back with the rest of the transaction, so no call
  tells the two apart; `prepare` keeps it out of the transaction's writes
  by construction (Slice 4, G4-15 D6);
- the `status` returned from the row rather than the literal "ACTIVE": the
  column's default is ACTIVE, so no call tells them apart;
- the savepoint around the INSERT: without it the mapped refusal still
  rolls the whole transaction back, and nothing is written either way.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

ROUTE = "src/turab/api/routes/interests.py"
SVC = "src/turab/services/interests.py"
LIST = "src/turab/services/public_listing.py"
AUDIT = "src/turab/services/audit_rows.py"
PROBLEMS = "src/turab/api/problems.py"
TESTS = "tests/test_slice8_step4.py"

MUTATIONS = [
 # --- I1-I4: the route ------------------------------------------------------------------
 ("I1 the role not checked", ROUTE,
  '    decision = command.authorize("postInterests")\n    if not decision.allowed:\n',
  '    decision = command.authorize("postInterests")\n    if False:\n'),
 ("I2 the party scope not checked", ROUTE,
  "    scope = command.authorize_party_scope(body.party_id)\n    if not scope.allowed:\n",
  "    scope = command.authorize_party_scope(body.party_id)\n    if False:\n"),
 ("I3 another party answered 403, not concealed", ROUTE,
  "trace_id_of(request), customer_scoped=True)\n\n    def prepare",
  "trace_id_of(request), customer_scoped=False)\n\n    def prepare"),
 ("I4 the body open", ROUTE,
  '    model_config = ConfigDict(extra="forbid")\n\n    party_id',
  '    model_config = ConfigDict(extra="ignore")\n\n    party_id'),
 # --- I5-I11: the service ---------------------------------------------------------------
 ("I5 the party not read", SVC,
  "    if exists is None:\n", "    if False:\n"),
 ("I6 the eligibility not read", SVC,
  "    if not is_listed(session, property_id):\n", "    if False:\n"),
 ("I7 the active-pair index not mapped", SVC,
  "        if constraint == ACTIVE_PAIR_INDEX:\n", "        if False:\n"),
 ("I8 the property's foreign key not mapped", SVC,
  '        if constraint == "interests_property_id_fkey":\n', "        if False:\n"),
 ("I9 the party's foreign key not mapped", SVC,
  '        if constraint == "interests_party_id_fkey":\n', "        if False:\n"),
 ("I10 no audit row", SVC,
  '    audit_rows.write(session, "interests", interest_id, "INSERT", None,\n'
  '                     audit_rows.row_json(session, "interests", interest_id))\n', ""),
 ("I11 interests not audited by the command layer", AUDIT,
  '    "interests": "interest_id",\n', ""),
 # --- I12-I17: is_listed ----------------------------------------------------------------
 ("I12 not the named property", LIST,
  "         WHERE q.property_id = :property_id\n", "         WHERE TRUE\n"),
 ("I13 supply_mode = PUBLIC dropped", LIST,
  "           AND q.supply_mode = 'PUBLIC'\n", ""),
 ("I14 no listable offer required", LIST,
  "           AND EXISTS (SELECT 1 FROM listable l WHERE l.property_id = q.property_id)\n", ""),
 ("I15 any listable offer, of any property", LIST,
  "EXISTS (SELECT 1 FROM listable l WHERE l.property_id = q.property_id)",
  "EXISTS (SELECT 1 FROM listable l)"),
 ("I16 R6-P1 dropped", LIST,
  "           AND q.current_availability::text = ANY(:listable_availability)\n", ""),
 ("I17 aliases eligible", LIST,
  "           AND NOT EXISTS (SELECT 1 FROM turab.property_identity_aliases a\n"
  "                            WHERE a.alias_property_id = q.property_id))\n", ")\n"),
 # --- I18: the catalogue ----------------------------------------------------------------
 ("I18 INTEREST_ALREADY_ACTIVE a 422", PROBLEMS,
  '    ProblemCode.INTEREST_ALREADY_ACTIVE: (409, "Interest already active"),\n',
  '    ProblemCode.INTEREST_ALREADY_ACTIVE: (422, "Interest already active"),\n'),
 # --- I19: C01, QC-2 (a). `mutate_public_list.py` weakens the shared query; here one use --------
 ("I19 interest in a property offered only for rent", LIST, "    WITH listable AS ({_LISTABLE_OFFERS})",
  "    WITH listable AS ({_LISTABLE_OFFERS.replace(\"= 'SALE'\", 'IS NOT NULL')})"),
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
    run("TURAB — Slice 8 step 4: which test refuses which weakening of the Direct Interest",
        TESTS, MUTATIONS, sys.argv[1:])
