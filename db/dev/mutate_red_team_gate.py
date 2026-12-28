"""The release-gate tests and the missing-party answer: which test refuses which weakening.

    .venv/bin/python db/dev/mutate_red_team_gate.py [A1 F1 ...] > /outside/the/tree.txt

A: D01, D03, E01, E03 and K04. F: the three answers for a missing party. P: one of the 22 keyed
operations of `tests/test_red_team_gate.py` whose body is left out of the key's
fingerprint. R: the same operation with its key ignored. Each runs its own test.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

GATE = "tests/test_red_team_gate.py"
MISSING = "tests/test_missing_party_404.py"
OFFERS, PROPERTIES = "src/turab/services/offers.py", "src/turab/services/properties.py"
IDENTITY, COMMAND = "src/turab/services/identity.py", "src/turab/services/command.py"
D01 = f"{GATE}::test_d01_a_change_to_one_offer_leaves_the_others_untouched"
D03 = f"{GATE}::test_d03_each_reconfirmation_moves_its_own_clock_only"
E01 = f"{GATE}::test_e01_confirming_same_keeps_every_source_offer_and_claim_as_it_was"
E03 = f"{GATE}::test_e03_units_that_share_images_confirmed_distinct_get_no_alias"
K04 = f"{GATE}::test_k04_a_generic_patch_refuses_the_field_and_changes_nothing"
K05 = f"{GATE}::test_k05_the_key_replays_its_body_and_refuses_another"
STAFF = f"{MISSING}::test_staff_get_404_and_nothing_is_written"

SIBLINGS = "(SELECT property_id FROM turab.property_offers WHERE offer_id = {})"
FIRST_STEP = "        # 1. The alias FIRST (trg_identity_same_requires_alias).\n"
FORBID = 'class _Body(BaseModel):\n    model_config = ConfigDict(extra="forbid")'
PATCH_FIELD = {"offers": "/offers/{offer_id}", "parties": "/parties/{party_id}",
               "properties": "/properties/{property_id}", "requests": "/requests/{request_id}"}

MUTATIONS = [
 ("A1 a new price reaches the property's other offers", OFFERS,
  '{assignments} "\n             "WHERE offer_id = :offer_id"',
  '{assignments} "\n             "WHERE property_id = ' + SIBLINGS.format(":offer_id") + '"', D01),
 ("A2 a confirmation reaches the property's other offers", OFFERS,
  "AS at) s\n                WHERE offer_id = :o",
  "AS at) s\n                WHERE property_id = " + SIBLINGS.format(":o"), D01),
 ("A3 confirming the property confirms its offers", PROPERTIES,
  '        {"a": availability, "at": confirmed_at, "p": property_id},\n    )\n',
  '        {"a": availability, "at": confirmed_at, "p": property_id},\n    )\n'
  '    session.execute(text("UPDATE turab.property_offers SET "\n'
  '        "commercial_terms_last_confirmed_at = now() WHERE property_id = :p"),'
  ' {"p": property_id})\n', D03),
 ("A4 confirming the offer confirms its property", OFFERS,
  '        {"at": confirmed_at, "o": offer_id},\n    )\n',
  '        {"at": confirmed_at, "o": offer_id},\n    )\n'
  '    session.execute(text("UPDATE turab.properties SET availability_last_confirmed_at = now()"\n'
  '        " WHERE property_id = ' + SIBLINGS.format(":o") + '"), {"o": offer_id})\n', D03),
 ("A5 the alias's source links lose their primary mark", IDENTITY, FIRST_STEP,
  '        session.execute(text("UPDATE turab.property_offer_sources SET is_primary = false "\n'
  '            "WHERE offer_id IN (SELECT offer_id FROM turab.property_offers "\n'
  '            "WHERE property_id = :a)"), {"a": alias})\n' + FIRST_STEP, E01),
 ("A6 the alias's offers are moved to the canonical", IDENTITY, FIRST_STEP,
  '        session.execute(text("UPDATE turab.property_offers SET property_id = :c "\n'
  '            "WHERE property_id = :a"), {"a": alias, "c": canonical_property_id})\n'
  + FIRST_STEP, E01),
 ("A7 a source is added for the merge", IDENTITY, FIRST_STEP,
  '        session.execute(text("INSERT INTO turab.sources (kind) VALUES (\'OTHER\')"))\n'
  + FIRST_STEP, E01),
 ("A8 DISTINCT makes an alias", IDENTITY,
  "    # 2. The decision. What keeps a final decision",
  '    if decision == "CONFIRMED_DISTINCT":\n'
  '        session.execute(text("INSERT INTO turab.property_identity_aliases "\n'
  '            "(alias_property_id, canonical_property_id, source_identity_candidate_id, "\n'
  '            "resolved_by_account_id) VALUES (:a, :c, :i, :w)"),\n'
  '            {"a": pair[1], "c": pair[0], "i": candidate_id, "w": reviewer_account_id})\n'
  "    # 2. The decision. What keeps a final decision", E03),
 *[(f"A{n} the {name} PATCH drops an undeclared field silently",
    f"src/turab/api/routes/{name}.py", FORBID, FORBID.replace("forbid", "ignore"),
    f"{K04}[status-{path}]") for n, (name, path) in enumerate(PATCH_FIELD.items(), 9)],
 ("F1 a consent is granted unchecked", "src/turab/services/consent.py",
  "    require_party(session, party_id)\n", "", f"{STAFF}[ACC_OPERATOR-consents-body0]"),
 ("F2 a phone is attached unchecked", "src/turab/services/parties.py",
  "    require_party(session, party_id)\n", "",
  f"{STAFF}[ACC_OPERATOR-contact-points/phone-body1]"),
 ("F3 a request is created unchecked", "src/turab/services/requests.py",
  "        parties.require_party(session, party_id)\n", "        pass\n",
  f"{MISSING}::test_a_request_for_a_party_that_does_not_exist_is_422_and_writes_nothing"
  "[ACC_OPERATOR]"),
]

PAYLOAD = "        policy = self._policies.get(operation_id)\n        use_idempotency ="
USE = "policy.requires_idempotency if policy else True\n"


#: The 22 of `CASES` in the test module.
OPERATIONS = [
 ("/parties/{party_id}/consents", "postPartiesPartyIdConsents"),
 ("/parties/{party_id}/contact-points/phone", "attachPartyPhoneContactPoint"),
 ("/consents/bindings", "postConsentsBindings"),
 ("/consents/{consent_id}/revoke", "postConsentsConsentIdRevoke"),
 ("/external-leads", "postExternalLeads"),
 ("/requests/{request_id}/state", "postRequestsRequestIdState"),
 ("/requests/{request_id}/reconfirm", "postRequestsRequestIdReconfirm"),
 ("/properties", "postProperties"),
 ("/properties/{property_id}/reconfirm", "postPropertiesPropertyIdReconfirm"),
 ("/properties/{property_id}/relations", "postPropertiesPropertyIdRelations"),
 ("/properties/{property_id}/relations/{relation_id}/end", "postPropertyRelationEnd"),
 ("/offers/{offer_id}/state", "postOffersOfferIdState"),
 ("/offers/{offer_id}/sources", "postOffersOfferIdSources"),
 ("/offers/{offer_id}/reconfirm", "postOffersOfferIdReconfirm"),
 ("/observations", "postObservations"),
 ("/claims", "postClaims"),
 ("/claims/{claim_id}/verification-events", "postClaimsClaimIdVerificationEvents"),
 ("/resolutions", "postResolutions"),
 ("/identity/candidates/generate", "postIdentityCandidatesGenerate"),
 ("/identity/candidates/{candidate_id}/review", "postIdentityCandidatesCandidateIdReview"),
 ("/records/claim", "postRecordsClaim"),
 ("/ai-proposals/{proposal_id}/decision", "postAiProposalsProposalIdDecision"),
]

MUTATIONS += [
    (f"P{n} {operation}: the body is not in the fingerprint", COMMAND, PAYLOAD,
     f'        if operation_id == "{operation}":\n            payload = None\n' + PAYLOAD,
     f"{K05}[{path}]")
    for n, (path, operation) in enumerate(OPERATIONS, 1)
] + [
    (f"R{n} {operation}: the key is ignored", COMMAND, USE,
     USE.replace("\n", "")
     + f'\n        use_idempotency = use_idempotency and operation_id != "{operation}"\n',
     f"{K05}[{path}]")
    for n, (path, operation) in enumerate(OPERATIONS, 1)
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new, _own in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    survivors = run("TURAB — the release gate's missing tests, and the missing-party answer",
                    tuple(dict.fromkeys(m[4] for m in MUTATIONS)), MUTATIONS, sys.argv[1:])
    sys.exit(1 if survivors else 0)
