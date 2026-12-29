# C02 and A03 — the interest converted by an explicit action; the property entered after consent
## Implementation plan — **revision 3**

**Status: APPROVED by the user on 2026-12-29, with QC-1, QA-1 and QA-2 settled as recommended
(§5), and its three steps ordered** («نعم واصل», in answer to the question that named them). The
approval covers neither R-1, OQ8-1, a scope beyond SALE, a deployment, a release nor a pull
request. Written and reviewed by us (§8), **not independently reviewed**. Steps are executed in
order, tests first and seen failing.

**Carried out, 2026-12-29:** steps 1 and 2 at `0432eb6`; step 3's bound run there, 6134 passed,
and the same number on GitHub. The one departure from §6: one function, `lead_workflow.convert`,
serves both kinds, in place of a separate `convert_to_property`.

**Goal:** close the parts of red-team scenarios C02 and A03 that are not built, and nothing else.

**Standing conditions, unchanged:** R-1 UNMET (no real event, deployment or secret); K06 PASS in
the test environment only; OQ8-1 open; SALE only; no pull request; **not a release
authorization.** After this plan C01, D05 and J03 stay partial, so **the Core Release Gate stays
not met**.

---

## 1. What the sources say

| Source (`docs/handoff/`) | Text |
|---|---|
| Red-team tests v0.2, C02 | "Creating INTEREST does not create REQUEST. Conversion requires explicit user action and results in a new or linked Request command." |
| Red-team tests v0.2, A03 | "An operator can create PARTY + assisted property/request after consent while `USER_ACCOUNT` remains absent." |
| Contract v0.2.3, `postInterests` | "The API may later offer an explicit convert-to-request action; it must never auto-create a request." |
| Developer Reference Spec v0.1, §10.1 | an interest never becomes a REQUEST automatically; a draft made from the property's features **may** be suggested if the user agrees |
| The same, §5.5 | lead → contact → party → consent → assisted draft; "No contact / no consent": never an active PROPERTY; no account made in the client's name |
| API_CONTRACTS v0.2, §4.3 | conversion "produces one domain resource and preserves source lineage"; a PROPERTY lead never becomes a REQUEST, nor the reverse |
| The same, §4.5 | "For an externally discovered record, source and assisted consent must be preserved." |

**Decisions this plan would supersede:** G8-8 (interest conversion deferred) and G3-10 Q-2 (b)
(PROPERTY conversion refused "until an explicit path for the relation and the consent binding is
defined. No relation is inferred from a conversion"). §4 is that explicit path.

## 2. What was measured, on 2026-12-29

| # | Measured | Consequence |
|---|---|---|
| M-1 | A grant bound to a property with no relation is refused by the database ("Property consent party has no active property relation"). With a relation written first **in the same transaction**, the binding is accepted (rolled-back probe) | A03 needs no migration, and must write the relation before the binding |
| M-2 | `interests` already has `converted_request_id` and the status `CONVERTED_TO_REQUEST`. It has no audit trigger | C02 needs no migration; the service writes the audit row, as it does for the insert |
| M-3 | The application's role is refused `UPDATE`, and `SELECT … FOR UPDATE`, on `interests` (42501) | the role's matrix gains `UPDATE` on `interests`. It is not one of K06's six protected tables; K06's evidence is regenerated all the same |
| M-4 | The contract mechanism allows one narrowing per operation; `postExternalLeadsLeadIdConvert` already has CORRECTION-009 | CORRECTION-009 is amended, not joined by a second entry |
| M-5 | That mechanism refuses `exclusiveMinimum`, which `PropertyCreate`'s two areas carry | its validator learns this one keyword first |
| M-6 | The Call Brief tells staff `PROPERTY_CONVERSION_NOT_AVAILABLE` for each PROPERTY lead, from an approved text bound by its digest | two rows of that text change, and the digest is re-bound on purpose |
| M-7 | `POST /properties` lets staff create an ASSISTED property with no consent; its body has no field for one | QA-1 |

## 3. C02 — `POST /interests/{interest_id}/convert-to-request`

A new operation, by an addendum bound to a Contract Delta. Roles CUSTOMER, ADMIN, OPERATOR, as
`postInterests`; idempotency key required.

**Body, closed:** exactly one of

- `request`: a new request, by the same schema as a REQUEST lead's conversion (`RequestCreate`
  without `party_id`, `management_mode`, `claim_status`);
- `request_id`: an existing request to link;

and `consent_id`: required from staff, refused from a CUSTOMER.

**Answer:** `200 {interest_id, status: "CONVERTED_TO_REQUEST", request_id, outcome}`, `outcome`
`CREATED` or `LINKED`.

| Rule | Decision |
|---|---|
| Explicit | nothing converts by itself. No value is taken from the property: whatever the request says, the caller sent |
| Whose interest | a CUSTOMER's own only; another's, or one that does not exist, is the same `404` with no detail, recorded as a denial. Staff get `404` for one that does not exist |
| New, by the CUSTOMER | `SELF_MANAGED` / `CLAIMED`, `RAW`, as `POST /requests` |
| New, by staff | a current `ASSISTED_ENTRY` grant of the interest's party, locked `FOR SHARE`, else `409 CONSENT_NOT_CURRENT`; `ASSISTED` / `UNCLAIMED`, `RAW`; the grant bound to the request |
| Linked | the request must be the same party's: another's, or none, is `422 LINKED_RECORD_NOT_FOUND` alike, the id not echoed; a CLOSED one is `409 REQUEST_CLOSED` (new code). The request itself does not change, its version included. Staff: the same grant, bound to it unless a binding in force already exists |
| Which interests | ACTIVE only, else `409 INTEREST_NOT_ACTIVE` (new code). A property delisted since does not prevent it, and the answer says nothing about the property |
| Concurrency | the interest is locked `FOR UPDATE`, so two conversions make one request |
| Written | the request and its provenance (`SELF_SERVICE` or `STAFF_RECORDED`), or nothing for a link; the binding; the interest's two columns; the audit rows. Never a match, an opportunity, a task or an account |

## 4. A03 — a PROPERTY lead's conversion

The frozen operation `POST /external-leads/{lead_id}/convert`, with CORRECTION-009 amended by a
branch for `target = PROPERTY`: `payload` is `PropertyCreate` without `management_mode` and
`claim_status`, closed, plus **`relation_code`, required**, one of the schema's seven codes. It is
a narrowing: the frozen `payload` is an open object.

In one transaction, in this order, each refusal before the first write:

1. the lead, locked: `target` must equal its kind (`409 EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE`,
   now for a mismatch only); terminal, or neither `CONSENTED` nor `PENDING_INFO`: the present 409s;
2. the grant, locked: current, `ASSISTED_ENTRY`, the lead's party's: the present rule, one code
   path for both kinds;
3. the property: `ASSISTED` / `UNCLAIMED`, by `create_property`;
4. the party's relation, by `create_relation`, with the code **the operator stated**, `DECLARED`,
   from now. It grants no authority (RFC-001 R4.5);
5. the grant bound to the property;
6. the lead: `CONVERTED`, `converted_property_id`.

- **Lineage:** every provenance row of steps 3 and 4 carries the lead's `source_id` (G3-10
  Q-4 (c)); the two services gain an optional `source_reference`.
- **No offer is made**, so the property is neither publicly listed nor matched: those need an
  ACTIVE offer, and listing its own `PUBLIC_LISTING_ALLOWED` consent. A test proves both, for a
  payload that says `PUBLIC` and `AVAILABLE`.
- **No account is made**, and a test counts them: for the property and for the party.
- **The Call Brief** names `payload.property_type`, `payload.supply_mode` and
  `payload.relation_code` as missing, and no longer says that the conversion does not exist.

## 5. Decisions of the user, 2026-12-29

| # | Question | Options | Recommended, and approved |
|---|---|---|---|
| QC-1 | Who may convert an interest? | (a) the customer, and staff holding the party's current consent; (b) the customer only | **(a)**. TURAB has no operation that creates an account, so under (b) nobody assisted could convert |
| QA-1 | `POST /properties` lets staff enter an assisted property with no consent recorded (M-7). `POST /requests` does the same for a request | (a) leave both, and state it in the inventory as a limit of A03; (b) refuse staff's ASSISTED creation outside a lead's conversion | **(a)**. A03 says what an operator *can* do after consent, and (b) would close the entry of people who come without a lead, which no source asks for. But under (a) recording the consent on that path rests on the staff, not on the system |
| QA-2 | Which relations may a consenting party have? | (a) all seven the schema knows; (b) without OCCUPANT, CONTACT_PERSON and OTHER | **(a)**. It is the database's present rule, and this consent covers entry only: listing needs its own |

## 6. Steps

Every step: the tests first, seen failing; then the code; the related files; one deliberate fault
per guard (`db/dev/mutate_*.py`), none surviving; a delivery commit.

### Step 1 — C02

- **Create** `docs/gate/drafts/CONTRACT_DELTA_C02_interest_conversion.md`,
  `docs/contract/addenda/ADD-C02_interest_conversion.yaml`, `tests/test_c02_interest_conversion.py`,
  `db/dev/mutate_c02.py`.
- **Modify** `services/interests.py`: `convert(session, *, interest_id, account_id, by_staff,
  consent_id, request, linked_request_id) -> {interest_id, status, request_id, outcome}`;
  `api/routes/interests.py`; `services/command.py`: `authorize_interest_scope`; `problems.py`: two
  codes; `db/app_role.py`: `interests` in `UPDATE`.
- **Share, not copy:** the grant's check moves out of `lead_workflow.convert_to_request` into
  `consent.require_current_grant(session, consent_id, party_id, scope)`, used by both; so does the
  creation of an assisted request.
- **Tests that state today's absence change, by this decision:**
  `test_slice8_step5::test_mandatory_2_no_operation_converts_an_interest` becomes "only the
  explicit operation writes it"; the operation counts (81 → 82, keyed 41 → 42) and K05's list;
  the decided writers in `slice8_evidence.py`. The closure records of Slice 8 stay as history.

| Tests, by what they assert | |
|---|---|
| expressing an interest still makes no request | C02, clause 1 |
| a customer's conversion makes one RAW request of theirs, and the interest points at it | clauses 2, 3 |
| a link makes no request, and leaves the linked one's row and version as they were | clause 3, "linked" |
| both `request` and `request_id`, neither, an unknown key, `consent_id` from a customer, none from staff: `422`, nothing written, the key free | body |
| another party's interest and none: the same bytes but the trace id | concealment |
| staff with no, revoked, wrong-scope or another party's grant: `409`, nothing written | consent |
| a CONVERTED or CLOSED interest; another party's request; a CLOSED request | the table of §3 |
| the same key replays; two keys at once give one request | concurrency |
| no match, opportunity, task or account; no number of the property in the new request | explicit |
| under the limited role, over HTTP | M-3 |

### Step 2 — A03

- **Create** `docs/contract/CORRECTION-009-A-property-payload.md`,
  `tests/test_a03_property_conversion.py`, `db/dev/mutate_a03.py`.
- **Modify** `docs/contract/CONTRACT_CORRECTIONS.yaml` (CORRECTION-009), `auth/contract.py`
  (`exclusiveMinimum`, a finite number, tested with exact decimals first),
  `services/lead_workflow.py` (`convert_to_property`, the brief), `services/properties.py` and
  `services/relations.py` (`source_reference`), `api/routes/external_leads.py`
  (`PropertyConversionPayload`, compared with `PropertyCreate` by a test), Slice 8's Delta and
  addendum (M-6), `slice8_evidence.py`.
- **Tests that state today's refusal change:** `test_slice8_step3::test_a_property_conversion_stays_refused`,
  the brief's two rows in `test_slice8_step2`, CORRECTION-009's equality with its draft (kept for
  the REQUEST branch).

| Tests, by what they assert | |
|---|---|
| the whole chain over HTTP: party, lead, contact, consent, conversion; one property; **no `user_accounts` row added** | A03 |
| no `relation_code`, an unknown one, `management_mode` or `party_id` in the payload, an area of 0: `422`, nothing written | payload |
| each status short of CONSENTED, each terminal one; each of the five bad grants of the REQUEST tests | gates |
| PROPERTY lead to REQUEST, and the reverse: `409` | kinds |
| a revocation during the conversion waits; two conversions give one property | concurrency |
| an unknown location: `422`, and no relation, binding or property left | one transaction |
| every provenance row carries the lead's source; the relation names the lead's party and the stated code | lineage |
| `PUBLIC` + `AVAILABLE`: not in the public list, and never evaluated by a matching run | §4 |

### Step 3 — evidence

The whole suite here and on GitHub; the bound run; the gate; the authorization matrix; K06's
evidence regenerated; the inventory's revision 4: A03 and C02 *evidenced* only if every clause
above has a passing test, with §7's limits beside them.

## 7. What it would not do

- **No operation lists interests.** The caller must hold the `interest_id` that `POST /interests`
  returned; staff cannot find a customer's interests through the API.
- **No draft is suggested from the property.** The spec says "may"; it stays unbuilt.
- **The customer's own path is proved with test accounts only:** TURAB creates none (DL-07).
- **A converted property cannot be claimed** by its owner's account: PROPERTY claims stay closed
  (G3-2).
- **A property already in TURAB is not recognised** at conversion: the lead can be closed as
  `LEAD_DUPLICATE`, or the two reviewed as identity candidates afterwards.
- `RENT` is accepted in the new request, as in `POST /requests`; its evaluation stays refused.

## 8. Our own review, before this revision was committed

| # | The obvious design | Why not | Settled as |
|---|---|---|---|
| 1 | infer OWNER_DECLARED from the conversion | G3-10 forbids inferring a relation | the operator states it |
| 2 | let `POST /interests` make the request when asked | the contract: "must never auto-create" | a separate operation |
| 3 | build only the new request | C02 says "new **or linked**" | both |
| 4 | fill the request from the property | puts words in the customer's mouth | nothing is filled |
| 5 | a second correction for the PROPERTY payload | the mechanism refuses two on one operation (M-4) | CORRECTION-009 amended |
| 6 | leave out the area's bound, which the mechanism cannot read (M-5) | the contract would then accept what the database refuses | the validator learns the keyword |
| 7 | copy the consent check for the property | two copies of one rule drift apart | one function |
| 8 | record a link as a claim on the request | the pilot report reads a request's first claim as its origin, and would count it wrongly | the interest's row, its audit row and the binding |
| 9 | leave the Call Brief as it is | it would tell staff that a conversion that exists does not | re-bound (M-6) |
| 10 | force the new property `PRIVATE` | no source says so; `supply_mode` alone lists nothing | as stated by the operator, and a test |

**Coverage.** C02's three clauses: step 1, rows 1 to 3. A03's property half and its account clause:
step 2, row 1; its request half is already evidenced. API_CONTRACTS §4.3's gates and lineage:
step 2, rows 3, 4 and 7. No clause of either scenario is left without a test.
