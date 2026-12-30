# D05 — a POTENTIAL property evaluated on its owner's recorded willingness
## Implementation plan — **revision 3**

**Status: APPROVED by the user on 2026-12-29,** with QD-1 to QD-6 each as recommended, option (a),
and its four steps to be carried out to the end. Written and reviewed by us (§8), **not
independently reviewed**. Revision 2 records that approval and corrects one sentence of §4: the
expected price is not copied into the provenance row, which says only whether one was stated.

**Carried out, 2026-12-30:** step 1 at `4b68d98`, step 2 at `b1169c3`, step 3 at `d4bf13e`, step 4's
bound run at `f4c788e`, 6290 passed, and the same number on GitHub. Migration 0013 was written
together with its tests, so those were not seen failing first; the ten faults put into it
(`evidence/D05-MUTATIONS.txt`, M1 to M10) show that they can. The one departure from §6 is written
in step 3.

**Goal:** close the part of red-team scenario D05 that is not built, and with it G03's alternative
("or potential commercial snapshot"). Nothing else.

**Standing conditions, unchanged:** R-1 UNMET (no real event, deployment or secret); K06 PASS in
the test environment only; OQ8-1 open; SALE only; no pull request; **not a release
authorization.** After this plan C01 (RENT) and J03 (retention) stay partial, so **the Core Release
Gate stays not met**.

---

## 1. What the sources say

| Source (`docs/handoff/`) | Text |
|---|---|
| Red-team tests v0.2, D05 | "Potential property may be evaluated without offer id only if structured willingness/commercial context exists and re-confirmation/permission gates behave according to policy." |
| The same, G03 | a criterion is explainable against the exact offer id/version "or potential commercial snapshot" |
| Implementation Slices v0.2, Slice 4, test 6 | "potential property may be evaluated without an offer only when structured willingness context exists" |
| ADR-01 | `evaluated_offer_id` is null "only for a `POTENTIAL` property evaluated from an internal willingness/commercial snapshot rather than an active offer" |
| API_CONTRACTS v0.2, §6 | the commercial snapshot holds "POTENTIAL willingness data when no offer exists" |
| Developer Reference Spec v0.1, §15.1 | the freshness duration is configurable, and may differ for Potential |
| The same, §15.2 | the engine may use a secret `seller_expectation` for price compatibility; the buyer must not see it unless the scope allows |
| The same, §15.3 | an Opportunity's property is available "or Potential that can be confirmed" (translated) |
| The same, §25 (P07) and §28 | "Potential, 320 m², expected 2.38B → Reconfirm willingness before Opportunity"; reason code `OWNER_WILLINGNESS_UNKNOWN` |

**No source says** where willingness is recorded, by whom, with which fields, or for how long it
stays fresh. Those are §5's questions.

**The decision this plan would supersede:** G4-9 (a), "not evaluated in this slice". Its option
(b), a contract Delta with a table or claims and an operation, is what follows.

## 2. What was measured, on 2026-12-29

By one temporary probe on a development database, rolled back and deleted. It is not evidence.

| # | Measured | Consequence |
|---|---|---|
| M-1 | The database accepts a match with no offer for a POTENTIAL property, and refuses it for a PUBLIC one ("Non-potential property match requires evaluated_offer_id") | the frozen tables of matches need no change |
| M-2 | Nothing holds willingness; `OWNER_WILLINGNESS` is refused as a claim ("not a registered attribute"), and the reason code is not seeded | a migration is needed under either option of QD-1 |
| M-3 | The commercial and the permission snapshots both fail without an offer | each needs a second branch |
| M-4 | `budget_max_sale@1` never uses a private expectation when there is no asking price: 20 against a maximum of 30, and 40 against 30, are both UNKNOWN | without a new version a POTENTIAL property could never pass a budget |
| M-5 | `diagnostic.relaxation@1` fails with a `TypeError` on a budget failure with no asking price | a new version, or a run would answer `500` |
| M-6 | `action.next@1` names a PROPERTY_OFFER whose id is null | a new version |
| M-7 | The check made at approval, revalidation and sharing fails (`NoResultFound`) without an offer | approving such a match would answer `500` |
| M-8 | The replay accepts only the current version of `action.next` (`reconstruct.py:244`) | raising it would make every old match look wrong; the replay must run the version each match recorded |
| M-9 | `supply_mode` is set at creation and never changes | a PUBLIC property does not become POTENTIAL later |

## 3. The record: a willingness statement

**A new table, `property_willingness_statements`, by migration `0013`.** One row per statement;
rows are never changed or deleted (the frozen `prevent_immutable_history_change()`).

| Column | Rule |
|---|---|
| `property_id`, `party_id`, `recorded_by_account_id`, `recorded_at` | who said it, and who wrote it down |
| `transaction_type` | `SALE` only, by a CHECK |
| `stance` | `WILLING` or `NOT_WILLING`. A withdrawal is a new `NOT_WILLING` row |
| `expected_price_dzd` | optional, private; refused with `NOT_WILLING` |
| `price_negotiable` | YES, NO, or UNKNOWN by default |
| `permission_scope` | how much may be shared; `SUMMARY_ONLY` by default |
| `stated_at` | when the party said it; the server's clock if omitted, never the future |

The migration also seeds `OWNER_WILLINGNESS_UNKNOWN` (category FRESHNESS), the spec's own code.
Its downgrade is refused once a statement exists.

**Two operations, staff only,** by an addendum bound to a Contract Delta:

- `POST /properties/{property_id}/willingness-statements` (ADMIN, OPERATOR; idempotency key);
- `GET` on the same path (ADMIN, OPERATOR, REVIEWER), paged, as for relations.

| Refusal | Answer |
|---|---|
| the property does not exist / is an alias | `404` / the present alias refusal |
| it is not POTENTIAL | `409 PROPERTY_NOT_POTENTIAL` (new) |
| it has an offer: the terms belong there | `409 PROPERTY_HAS_OFFER` (new) |
| the party has no relation to it in force | `409 PARTY_NOT_RELATED` (new) |
| an unknown key, a future date, a price with `NOT_WILLING` | `422`; no submitted value echoed |

- **Reconfirming is stating again.** There is no second command.
- **In force** means: the party's latest statement by `stated_at`, while its relation is in force.
  Ending the relation ends its effect. The relation still grants no authority (RFC-001 R4.5).
- **Written in one transaction:** the row, its provenance row (`STAFF_RECORDED`) and its audit row.
  The property is locked `FOR NO KEY UPDATE`, so an approval in progress and a refusal being
  recorded wait for each other.
- **Consent is not asked for at this step**, as for an offer. Without a `PRIVATE_MATCHING_ONLY`
  consent bound to the property, by the operation that exists, no match can be approved (§4).

## 4. The evaluation

**Candidates.** Precedence as today, with one new outcome. A POTENTIAL property with no offer, for
a BUY request:

| Statements in force | Outcome |
|---|---|
| none | `POTENTIAL_WITHOUT_OFFER`, as today |
| any `NOT_WILLING` | excluded, `OWNER_NOT_WILLING` (new), even if another party is willing |
| `WILLING` only | **one candidate**, on the most recent one |

A RENT request never uses a statement. Alias and UNAVAILABLE still come first. A property that has
an offer, in any state, follows its offers and never a statement: that is today's rule.

**The snapshot** is `kind: "POTENTIAL"`: the statement's id and fields, the party, its relation
codes, and how many parties are willing. `evaluated_offer_id` and `offer_version` are null.

**Price**, by the table approved for SALE (G4-5), with the expected price where the asking price
would stand:

| Expected price | Result |
|---|---|
| not stated | UNKNOWN, `PRICE_NOT_KNOWN` |
| ≤ maximum | PASS |
| > maximum, not negotiable | FAIL, `BUDGET_EXCEEDED` |
| > maximum, otherwise | UNKNOWN, `PRICE_NEGOTIATION_UNCONFIRMED` |

The figure stands in the statement, in the copy its audit row keeps, and in the internal commercial
snapshot of the match and of its Opportunity. The criterion's row, its delta, the diagnostic, the
tasks and the customer's view never carry it. A budget failure is therefore reported without a
"raise the maximum by" suggestion, which would give the price away.

**Gates.**

- *Re-confirmation:* a statement older than its window (QD-6) makes the freshness gate FAIL with
  `OWNER_WILLINGNESS_UNKNOWN`: the match is NEEDS_CONFIRMATION, and its next action is
  `CONTACT_PARTY` on the property. `offer_freshness` stays NOT_APPLICABLE (G4-11).
- *Permission:* the rule of G4-10, on the property's bindings and the stating party. None: UNKNOWN;
  only revoked ones: FAIL. Neither can be approved.

**Approval, revalidation and sharing** read the facts again, with these in place of the offer's two:

| Fact now | Class |
|---|---|
| willing, the same terms as evaluated, fresh (a newer statement with the same terms counts) | VALID |
| willing, but stale; terms changed; an offer now exists | NEEDS_CONFIRMATION: run again |
| a refusal in force, or no statement in force | INVALID |

**Versions.** Seven pinned functions gain a new version: `criterion.transaction_intent@2`,
`criterion.budget_max_sale@2`, `freshness.gate@2`, `permission.gate@2`, `action.next@2`,
`diagnostic.actions@2`, `diagnostic.relaxation@2`. No old version changes, each new one gives the old
one's answer for every offer, and an old match replays under the versions it recorded (M-8). As at
every registry change (G4-19), the next run of a request stores new matches beside the old ones.

## 5. Decisions asked of the user — all answered (a) on 2026-12-29

| # | Question | Options | Recommended |
|---|---|---|---|
| QD-1 | Where is willingness recorded? | (a) its own append-only table; (b) a claim on the property | **(a)**. A claim's value has no fixed fields, its status can be rewritten, and a claim can be resolved into an attribute of the property, where a private price must not stand |
| QD-2 | Who records it? | (a) staff only; (b) also the owner's own account | **(a)**. An owner with an account can make an offer; D05 asks for no more. (b) can be added later without changing the table |
| QD-3 | Is a fresh statement enough to open an Opportunity? | (a) yes, inside its window, checked again at approval; (b) no, the party must confirm again after each match | **(a)**. P07 says "reconfirm willingness before Opportunity" without saying whether a recent statement counts; (b) would mean a call to the owner for every candidate |
| QD-4 | How far does such a match go? | (a) evaluation, approval, Opportunity and sharing; (b) evaluation only, approval refused | **(a)**. Spec §15.3 names Potential among the properties of an Opportunity. (b) is smaller, and leaves an ELIGIBLE match with nowhere to go |
| QD-5 | Several parties on one property? | (a) any refusal stops it, otherwise the most recent willing statement is used; (b) one match per willing party, whatever the others say | **(a)**. TURAB does not decide who owns a property, so it should not go ahead against a recorded refusal. A person whose relation was recorded wrongly is dealt with by ending the relation |
| QD-6 | How long does willingness stay fresh? | (a) as an offer's terms, 14 days in the active policy; (b) its own duration, by a new policy version | **(a)**. It stands in the offer's place, and no source gives a number. (b) needs one from you |

## 6. Steps

Every step: the tests first, seen failing; then the code; the related files; one deliberate fault per
guard (`db/dev/mutate_d05.py`), none surviving; a delivery commit.

### Step 1 — the statement

- **Create** `db/migrations/versions/0013_willingness_statements.py`,
  `docs/gate/drafts/CONTRACT_DELTA_D05_willingness.md`, `docs/contract/addenda/ADD-D05_willingness.yaml`,
  `services/willingness.py` (`record`, `list_statements`, `in_force(session, property_id)`),
  `api/routes/willingness.py`, `tests/test_d05_willingness.py`.
- **Modify** `api/problems.py` (three codes); `db/app_role.py` (`INSERT` and `SELECT` only); K05's
  list and the operation counts: 82 → 84, served 79 → 81, keyed 42 → 43.

| Tests, by what they assert | |
|---|---|
| a statement is stored with its provenance and audit rows; the same key replays | record |
| each refusal of §3 writes nothing, and leaves the key free | refusals |
| UPDATE, DELETE and a RENT row are refused by the database | append-only, SALE |
| a customer is refused both operations, and no customer or public answer holds the price | privacy |
| a later statement entered late with an earlier date does not take effect | `stated_at` |
| under the limited role, over HTTP | the role's matrix |

### Step 2 — the evaluation

- **Modify** `matching/candidates.py`, `snapshots.py`, `gates.py`, `rules.py`, `criteria.py`,
  `diagnostic_rules.py`, `diagnostic.py`, `explain.py`, `reconstruct.py`, `rule_pins.py`,
  `registry_history.py`; `services/matching_run.py` (the willingness branch, two task titles);
  `services/discovery.py` (keeps to offers).
- **Tests that state today's refusal change:** the POTENTIAL cases of `test_slice4_step3`; the one
  of `test_slice4_step8` stays, for a property with no statement.

| Tests, by what they assert | |
|---|---|
| no statement, a refusal, a refusal beside a willing party, an ended relation, a RENT request: not evaluated, with its reason | D05, "only if" |
| willing, consented, fresh: ELIGIBLE, no offer id, the statement in the snapshot | D05, clause 1; G03 |
| one second inside and outside the window | D05, re-confirmation |
| no consent, a revoked one, another party's | D05, permission |
| every row of the price table; the figure is in no criterion row, diagnostic, task or customer answer | §15.2 |
| each new version equals the old one on every offer input tried | no change for offers |
| a match stored before this change replays with no disagreement; so does a new one | M-8 |
| two runs with the same facts give one match; a new statement gives a new one | hash |

### Step 3 — the opportunity

- **Added while doing it** (the plan had missed it): `services/communication.py` read the sale and
  the seller from the offer alone, so no call or message could be recorded on an Opportunity without
  one. Both now come from the statement when there is no offer.
- **Modify** `services/currency.py` (the second table), `match_review.py` (`OWNER_WILLINGNESS_UNKNOWN`
  → `CONTACT_PARTY`), `opportunity_commands.py`, `pilot_report.py` (a stale statement counts under
  "offer", as the commercial terms).

| Tests, by what they assert | |
|---|---|
| approval opens one Opportunity with no offer; its scope is the statement's | §15.3 |
| each row of the table of facts, at approval, revalidation and sharing | §4 |
| a refusal recorded during an approval waits, and the next check sees it | locks |
| the customer's view holds no price, party or statement | privacy |
| a second approval for the same request and property is refused | H04 |

### Step 4 — evidence

The whole suite here and on GitHub; the bound run; the gate; the authorization matrix; K06's evidence
regenerated; the inventory's revision 5: D05 and G03 *evidenced* only if every clause has a passing
test, with §7's limits beside them.

## 7. What it would not do

- **A property that has ever had an offer is not evaluated on a statement**, even if the offer was
  withdrawn. ADR-01's "rather than an active offer" would allow more; today's decided rule is kept.
- **Nobody is contacted by the system.** The next action is a task for staff.
- **A POTENTIAL property without a statement raises no task;** the diagnostic names it.
- **Whether the staff wrote down what the party really said** cannot be checked by the system. The
  statement is DECLARED knowledge, not a verified one.
- **The semantic suggestions (Slice 9) keep to offers.**
- **If the owner makes an offer after the Opportunity opened,** that Opportunity asks for
  confirmation; it is closed and a new match approved, as for a change of offer (G5-9).
- **How long statements are kept** is not decided here: it is J03's open question (OQ7-1).
- RENT: untouched (G4-5R).

## 8. Our own review, before this revision was committed

| # | The obvious design | Why not | Settled as |
|---|---|---|---|
| 1 | a DRAFT offer standing for willingness | D05 is about no offer; it would put words of sale in the owner's mouth | its own record |
| 2 | a yes/no column on the property | no author, no date, no history: not "structured", and it changes the property's version | a dated statement by a party |
| 3 | put the expected price in the asking price | the diagnostic prints it, and an asking price may be shown to customers | the private field, and a new price rule |
| 4 | change the pinned functions in place | old matches would no longer replay | new versions |
| 5 | raise `action.next` and nothing more | every old match would then fail its replay (M-8) | the recorded version is run |
| 6 | one match per willing party | matches without an offer would supersede one another, and the diagnostic's keys are property and offer | one per property (QD-5) |
| 7 | mark willingness as the offer's freshness | G4-11 decided NOT_APPLICABLE when no offer is evaluated | its own subject in the gate |
| 8 | stop at evaluation, and leave approval as it is | an ELIGIBLE match would answer `500` when approved (M-7) | step 3, or a typed refusal under QD-4 (b) |
| 9 | any newer statement makes an open Opportunity uncertain | then reconfirming would spoil what it confirms | only changed terms do |

**Coverage.** D05 "only if": step 2, rows 1 and 2. Re-confirmation: step 2, row 3, and step 3, row 2.
Permission: step 2, row 4. G03's alternative: step 2, row 2. No clause is left without a test.

**If QD-4 is answered (b),** step 3 shrinks to one typed refusal at approval and its test.
