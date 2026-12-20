# Slice 8 · step 4 — the Direct Interest

**Scope, and on whose authority.** Step 4 of `SLICE_8_PLAN.md`'s sequence:
the Direct Interest (G8-7), `POST /interests` (`postInterests`), by the rules
of §5A.5 (items 1 to 7) and §5A.7, with the tests of §6.1 rows 2 and 4 and
acceptance condition 6b.

It is authorized by **the delegation of 2026-12-18** (plan revision 12):
steps 1 to 5 are authorized by it. The operation needs no Delta: "**6.
`postInterests`** needs no Delta: it is frozen. Its rules are §5A.5." (the
plan, §5A.4, after Q-B3).

**Status: accepted under the delegation, not independently reviewed.** No
reviewer has read this step, re-run PostgreSQL, the suite or the mutations.
The numbers below are ours, bound to the tree.

**What this step does not contain:**
- **no INTEREST → REQUEST conversion:** deferred (G8-8); an interest stays
  an interest, and nothing reads it to make anything else;
- no closure evidence (step 5); no Q-C3 (step 6);
- no contract change, no correction, no migration: the operation, its body
  and the `interests` table are frozen as they are.

**What does not change (the delegation cannot cover it):**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** no guard of this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened; this step reads no source;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `095981d`: `public_listing.is_listed`, the service, the route, the code
  `INTEREST_ALREADY_ACTIVE`, `interests` audited by the command layer, the
  tests, the mutation script;
- `28f67d1`: the before record, on `095981d`'s tests (§6);
- `1e6f4c3`: the mutation records (§7);
- `c2ea194`, `c8f6872`, `2aa0773`: the evidence round (§8);
- then this note, plan revision 16 and the hashes.

---

## 1. Eligibility: `public_listing.is_listed`

**The rule is the public list's, whole** (§5A.5 item 1): the `PUBLIC`
supply mode; an `ACTIVE` offer on the property; that offer's currently
valid `PUBLIC_LISTING_ALLOWED` binding of its own party (the binding not
revoked and started, its grant `GRANTED`, undated revocation, started, of
the scope, of the offer's party); R6-P1 (the availability one of
`LISTABLE_AVAILABILITY`); not an identity alias.
- **One statement for one property,** appended to `public_listing.py`. It
  reuses `_LISTABLE_OFFERS`, the list's own text for the offer and consent
  conditions, unchanged; the property's four predicates restate `_PAGE`'s,
  less its two optional filters (location, type).
- **Read inside the command's transaction,** in `prepare`, so the moment
  of eligibility is the moment of writing (Read Committed: the snapshot of
  the statement).
- **The property is aliased `q`, not `p`.** With `p`, three of the
  property's lines would repeat `_PAGE`'s word for word, and Slice 3's
  mutations P11, P12 and P13 (`db/dev/mutate_public_list.py`), which anchor
  on those lines and replace every occurrence, would have weakened both
  queries under one name. Checked: every anchor of the 1219 in
  `db/dev/mutate_*.py` has the same number of sites as at `9936dde`.
- **It agrees with the list.** `test_is_listed_agrees_with_the_public_list`
  builds a listed world, checks `is_listed` and `list_public_properties`
  both answer *listed*, changes one fact (each of the seven cases of §2),
  and checks both answer *not listed*; a property that does not exist is
  not listed.

## 2. The service (`services/interests.py`)

**`prepare`, before the key** (`CommandService.run`: after the replay
lookup, before the claim):
1. **the party exists** (`SELECT 1 FROM turab.parties`), else
   `PartyNotFound`: `404 NOT_FOUND`, no detail, as every party route;
2. **the property is listed now** (`is_listed`), else `PropertyNotListed`:
   one class, raised without a message, for absent and not eligible alike.

A refusal there is decided before any write, the claim included: no row,
no key consumed, no audit row (§5A.5 item 3). A call with the same key
committed meanwhile answers instead (`committed_if_any`).

**`record`, the one write** (§5A.5 item 6):
- **one `INSERT INTO turab.interests (party_id, property_id)`** (status by
  the column's default, `ACTIVE`), under a savepoint;
- **`23505` on `ux_active_interest_per_pair`** → `InterestAlreadyActive`,
  `409 INTEREST_ALREADY_ACTIVE` (item 5). Two concurrent inserts are
  serialized by that partial index: the second waits on the first's entry
  and fails once it commits. No lock is taken; the index is the guard;
- **`23503` on `interests_property_id_fkey` or `interests_party_id_fkey`**
  (a row deleted between `prepare` and the `INSERT`) → the absent answers,
  not a `500`;
- **the audit row,** written by the command layer (§5A.7):
  `audit_rows.write(session, "interests", id, "INSERT", None, row)`, and
  `interests` added to `AUDITED_BY_COMMAND`. The frozen schema attaches no
  audit trigger to `interests`;
- **the answer:** `{interest_id, status}`, the status read back from the
  row (`ACTIVE`).

**The code** `INTEREST_ALREADY_ACTIVE` is added to `ProblemCode` and to the
catalogue at `(409, "Interest already active")`. Its detail is fixed text
and names no party or id.

## 3. The route (`api/routes/interests.py`)

`@router.post("/interests", operation_id="postInterests", status_code=201)`,
the operation id literal (Slice 3's gate script reads only literals),
registered in `app.py`. **The order:**
1. **the role** (`x-roles`: CUSTOMER, ADMIN, OPERATOR): `403
   ROLE_NOT_PERMITTED` otherwise, as every command;
2. **the party scope** (`authorize_party_scope`): a CUSTOMER names only
   their own party; another party is denied, recorded (`party-scope`,
   `OBJECT_NOT_AUTHORIZED`), and **concealed**: `for_denial(...,
   customer_scoped=True)`, `404 NOT_FOUND` with no detail (§5A.5 item 2).
   Staff pass for any party;
3. **the command:** replay, `prepare`, the key, `record`, through the
   shared `_run` plumbing (`extra_errors=InterestError`).

**The body:** `InterestCreate`, both ids required uuids, closed
(`extra="forbid"`), as the frozen component (`additionalProperties:
false`). A refusal is `422 VALIDATION_FAILED`, nothing written, no key.

## 4. Absent and not eligible: one answer (§5A.5 item 3; §6.1 row 4; 6b)

`test_an_ineligible_property_answers_exactly_as_an_absent_one`, 7 cases ×
2 callers (a customer, `ACC_AMINA`, and staff, `ACC_OPERATOR`):
- **the cases:** not `PUBLIC`; no `ACTIVE` offer; the binding revoked; the
  grant revoked; the grant re-scoped; R6-P1; an identity alias. The plan
  names five; the two grant cases are added from the list's own tests;
- **each starts listed:** the world is checked in `GET /public/properties`,
  one fact changes, and the world is checked gone from it;
- **then two calls, each through `_refusal`:** the ineligible property and
  a property id that does not exist, each with a new key. For each, **every
  table of the schema** is digested before and after (row count and an md5
  of the ordered rows), and must not change; the key must not be recorded;
- **compared:** the status (`404`), and the whole body but `trace_id`
  (`code`, `title`, no `detail`, no `field_errors`); the access-audit
  records each call left (the same for both);
- **the positive control:** a twin world, built alike and left listed, is
  answered `201` for the same caller and party.

**Why the control.** The before record's first run (§6) showed that,
without it, these 14 tests (and the unknown party's, §5) passed at the base:
the base has no route, and the application's `404` for an unknown path is
the same `NOT_FOUND` body. The control makes each test fail where the
route does not exist. It was added before the code commit was amended.

## 5. The tests (`tests/test_slice8_step4.py`, 48)

| Group | Tests | What they hold |
|---|---|---|
| The operation | 3 | the app's OpenAPI document has one `POST /interests`, `postInterests`, `201`; the code at `409`; `interests` audited by the command layer |
| Who may call | 6 | `401` without a token; `403` for a role outside `x-roles` (`REVIEWER`); a customer for their own party (`201`, the row: `ACTIVE`, no `converted_request_id`); another party concealed (the absent body, the denial recorded, no row); staff for any party (OPERATOR, ADMIN); an unknown party for staff (`404`, the absent body; control `201`) |
| Eligibility | 14 + 7 + 2 | §4's 14; `is_listed` against the list (7); a property listed through one offer while another is not consented is eligible; an interest written while eligible stays `ACTIVE` after delisting, and a later attempt is the absent answer |
| Replay, one per pair | 6 | the same key replays the same body, one row; the same key with another body is `409 IDEMPOTENCY_KEY_CONFLICT`; a new key on an active pair is `409 INTEREST_ALREADY_ACTIVE`, nothing written, the key free; a `CLOSED` interest does not block a new one (the index is partial); two concurrent inserts (two sessions, the second waiting on the first's index entry) make one row and one `InterestAlreadyActive`; over HTTP, a call racing an uncommitted insert of the pair waits, then answers `409`, its key free |
| The guards | 3 | `prepare` refuses an unknown party; `record` maps a party or a property removed after `prepare` to the absent answers |
| One write | 1 | after a `201`, of every table only `interests`, `audit_log` and `idempotency_records` change, each by one row; `requests`, `match_candidates`, `tasks`, `opportunities`, `communication_threads` unchanged; the audit row: `INSERT`, the actor, no old row, the new row's status, party and property, the operation in its context |
| The body | 5 | an unknown key, no property, no party, not a uuid, a null party: `422`, nothing written, the key free |

**Isolation.** The tests commit to the shared test database; each builds
its own location and rows. The snapshots read whole tables, which no other
test writes while one runs.

## 6. The before record

`evidence/SLICE8-STEP4-BEFORE.txt`, at the base `9936dde`, in an isolated
worktree, with the test file of `095981d`:
- **the setup is valid at the base:** `interests` and every table read are
  in the frozen schema, so every fixture is written without error, and no
  test errors;
- **run 1 and run 2: 48 failed, 0 passed;** the same 48 both times;
- **every failure is an assertion on what step 4 adds,** or the absence of
  a name step 4 adds:
  - 34: the route does not exist, so the call is `404` where `201`, `401`,
    `403`, `409`, `422` or a recorded denial is expected (in the race test,
    no call waits);
  - 11: `services/interests.py` does not exist (the 7 agreement cases, the
    concurrent inserts, the 3 guards);
  - 3: the code, the OpenAPI path and the audited table do not exist.

## 7. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice8_step4.py` (the route, the service, `is_listed`, the audited table, the catalogue, against `tests/test_slice8_step4.py`) | 18 | **18/18**, twice | `SLICE8-STEP4-MUTATIONS(-REPEAT).txt` |

- **The pair ran at `28f67d1`,** on a clean tree, twice (10:41 and 10:44
  UTC).
  Each run killed every mutant.
- **The two runs are identical,** compared two ways, as at steps 2 and 3:
  the outcomes in order (115 lines) and the text as a multiset with what
  varies normalized.
- **A trial before the code commit** (on the uncommitted tree, outside the
  record) also killed all 18. It found no survivor. What writing the
  mutations found: `prepare`'s party read (I5) and `record`'s foreign-key
  mappings (I8, I9) each guard what the other also refuses, so no HTTP call
  tells either alone apart. The three guard tests reach each one directly,
  and were written for them.
- **Not mutated, each with its reason** (in the script's docstring):
  - **eligibility moved from `prepare` into the handler:** the handler's
    refusal rolls the claim back with the rest of the transaction, so no
    call tells the two apart;
  - **the status returned from the row rather than the literal:** the
    column's default is `ACTIVE`;
  - **the savepoint around the `INSERT`:** without it the mapped refusal
    still rolls the whole transaction back.

## 8. The full suite and the evidence round

**The full runs before the commit:** one, alone, passed **4212 of 4212**
(before the three guard tests were added); the step's file then passed
48 of 48, and the trial of the mutations found no survivor.

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **4217/4217** (2025 distinct test functions) | `c2ea194` |
| PostgreSQL gate | **PASS** (version consistency PASS) | `c8f6872` |
| Suite (`record_test_run.py`) | tests=4217, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `2aa0773` |

- **The gate and the suite ran on a clean tree;** the source fingerprint
  (`32f60593…`) is the mutation pair's, since only records changed between
  them.
- **The contract is unchanged:** `verify_policy_parity.py` PASS (71
  operations); `generate_effective_contract.py --check` PASS.
- **`stop_gate_c_evidence.py --check` reports `SLICE_3_STOP_GATE_C.md`
  stale,** as at steps 2 and 3 (last generated at `96e36e6`). Step 4
  leaves it as it is. The binding is checked by `run_binding.py`: `bound`.

**Local equal to remote** after the last push.

## 9. Interpretations made under the delegation

Each is ours, made where the texts leave a choice; none is reviewed.
1. **Staff are held to the same eligibility.** G8-7 asks the question and
   recommends "to everyone"; §5A.5 item 1 writes it as recommended. Applied
   under the delegation: an OPERATOR or ADMIN recording an interest for a
   party is refused a property not listed, with the same `404`.
2. **Eligibility is read before the pair's uniqueness.** A party with an
   `ACTIVE` interest in a property that has since left the list is
   answered the absent `404`, not `409`: the listing state is never
   disclosed through the second answer.
3. **The party is read before the property.** For staff, an unknown party
   is `404` with the absent body; a customer's own party always exists.
4. **Eligibility is the property's.** One listable offer suffices, as for
   the list; the interest names no offer, and an unconsented second offer
   does not make the property ineligible.
5. **The two grant cases** (revoked; re-scoped) are tested beside the
   plan's five, since the rule is the list's whole rule.
6. **The `409`'s detail** is a fixed sentence naming no party, property
   or id (G8-7 (b): "naming no other party").

## 10. What step 4 leaves, and to whom

- **Step 5:** the four mandatory tests end to end, the acceptance
  conditions, and the closure evidence, with the deferred rows of §0.4
  listed as limits (G8-8 among them: no INTEREST → REQUEST).
- **Step 6 (Q-C3):** `ExactJsonBody` and `validated` on `POST`/`PATCH
  /requests`, `POST /properties/{id}/offers` and `PATCH /offers/{id}`, each
  route's tests pinned first.
- **`SLICE_3_STOP_GATE_C.md`** stays stale, as at steps 2 and 3; the
  binding is checked by `run_binding.py`.
