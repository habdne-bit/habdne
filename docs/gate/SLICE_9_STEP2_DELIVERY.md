# Slice 9 · step 2 — the six operations, and the switch

**Scope, and on whose authority.** Plan §7, step 2, under the user's order of
2026-12-26 to write, review and execute the plan of Slice 9. It is not read as
covering R-1, K06, OQ8-1, a scope beyond SALE, a release, or a connection to an
outside AI provider.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code, its Contract Delta or its addendum, or re-run PostgreSQL, the suite or
the mutations. The numbers below are ours, bound to the tree.

**What does not change:**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** nothing in this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `7592fdc`: the addendum, the routes, the services, the switch, the tests, the
  mutation script, the regenerated contract and inventory;
- `60f3cb0`: the before record (§6) and the mutation records (§7);
- `6aa5705`, `fc78785`, `c8c0ad6`: the evidence round (§8);
- `0a6f1b1`: Slice 8's closure evidence, regenerated from the new bound run;
- then this note, plan revision 3 and the hashes.

---

## 1. The contract

`docs/contract/addenda/ADD-SLICE9_ai_assistance.yaml` adds six operations. It
is bound to the Contract Delta by its sha256, and the application refuses to
start if the two part. The frozen `openapi_v0.2.3.yaml` is not modified and no
existing operation changes. **77 operations** (71 + 6); parity PASS.

| Operation | Roles | When off |
|---|---|---|
| `POST /observations/{id}/ai-proposals` | ADMIN, OPERATOR | 503 |
| `GET /observations/{id}/ai-proposals` | ADMIN, OPERATOR | works |
| `POST /ai-proposals/{id}/decision` | ADMIN, OPERATOR | works |
| `GET /matches/{id}/narrative` | ADMIN, OPERATOR, REVIEWER | 503 |
| `GET /properties/{id}/assistance-flags` | ADMIN, OPERATOR, REVIEWER | 503 |
| `GET /requests/{id}/assistance-flags` | ADMIN, OPERATOR, REVIEWER | 503 |

## 2. The switch

- **`TURAB_AI_ASSISTANCE`,** read at each request. Only the exact value `on`
  switches on; unset, the assistance is off.
- **Off, nothing is generated,** nothing is written and no key is consumed.
- **What a person already has to decide stays decidable.** The proposals'
  record belongs to people, not to the extractor.
- **The core does not depend on it:** one test takes an observation, a claim, a
  resolution, a review, an opportunity and an identity generation through the
  API with the switch on, then off, and gets the same statuses.

## 3. The refusals

The checks run in the Delta's order: the role and the separation of duties;
staff only; the switch; the object; then the command.
- **An id that names nothing** is `403 OBJECT_NOT_AUTHORIZED`, recorded once
  with its kind, never `404`; the key stays free.
- **Both commands are separation-sensitive (INV-2),** as `postClaims` is: a
  decision that writes a claim may not be an easier way to one.
- **Four new codes:** `AI_ASSISTANCE_DISABLED` (503), `OBSERVATION_HAS_NO_TEXT`,
  `AI_PROPOSAL_DECIDED` and `AI_PROPOSAL_AMBIGUOUS` (409).

## 4. The narrative and the flags

- **The narrative** says the stored explanation in fixed Arabic wording. Its
  lines hold no value, amount, id, score or percentage. A test compares a
  match decided by a seller's private expectation with one decided by a public
  price: the lines are the same.
- **It decides nothing.** An eligible match is said to need a person's review.
- **A property's flags:** no location, no area, no known document or right,
  and claims that contradict one another now.
- **A request's flag (M-14):** three different properties in one place were
  rejected by the buyer. The close reason does not say why, so the flag says
  "possible", and the request is never changed.

## 5. What building it corrected

- **In step 1's service:** a row gone between the route's check and the command
  would have been answered `404`. It is now answered as the check answers.
- **In the Delta, before the addendum was bound:** the contradiction flag
  compared only claims with one another, and would have missed one claim
  against a value a person had resolved.
- **M-14 counts an identity alias and its canonical property once.**

## 6. The before record

`evidence/SLICE9-STEP2-BEFORE.txt`, at `6b25675` in isolated worktrees, twice,
identical: **164 failed, 2 passed, 0 errors.** The two that pass hold what the
step must not change: the core's own answers, and matching's list of values
read as not known. Four older test files pin what an addition changes (the
number of operations, twice, that of added operations, and the list of
separation-sensitive ones); their pins moved with it.

## 7. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice9_step2.py`, whole | 55 | **55/55**, twice | `SLICE9-STEP2-MUTATIONS(-REPEAT).txt` |
| `mutate_slice9_step1.py`, E14, S1 to S24 | 25 | **25/25**, twice | `SLICE9-STEP2-RERUN-S9S1-MUTATIONS(-REPEAT).txt` |
| `mutate_slice4_step7.py`, R4, C1 | 2 | **2/2**, twice | `SLICE9-STEP2-RERUN-S4S7-MUTATIONS(-REPEAT).txt` |
| `mutate_slice4_step8.py`, G1 to G4, G6 | 5 | **5/5**, twice | `SLICE9-STEP2-RERUN-S4S8-MUTATIONS(-REPEAT).txt` |
| `mutate_slice5_step2.py`, Z1, K1 | 2 | **2/2**, twice | `SLICE9-STEP2-RERUN-S5S2-MUTATIONS(-REPEAT).txt` |
| `mutate_slice5_step4.py`, I1, I2, Q11 | 3 | **3/3**, twice | `SLICE9-STEP2-RERUN-S5S4-MUTATIONS(-REPEAT).txt` |
| `mutate_slice5_step5.py`, Q8 | 1 | **1/1**, twice | `SLICE9-STEP2-RERUN-S5S5-MUTATIONS(-REPEAT).txt` |
| `mutate_slice6_step2.py`, G6, R4 | 2 | **2/2**, twice | `SLICE9-STEP2-RERUN-S6S2-MUTATIONS(-REPEAT).txt` |
| `mutate_slice7_step3.py`, R8 | 1 | **1/1**, twice | `SLICE9-STEP2-RERUN-S7S3-MUTATIONS(-REPEAT).txt` |
| `mutate_slice7_step4.py`, L13 | 1 | **1/1**, twice | `SLICE9-STEP2-RERUN-S7S4-MUTATIONS(-REPEAT).txt` |
| `mutate_slice8_step2.py`, T43 to T47, T49 | 6 | **6/6**, twice | `SLICE9-STEP2-RERUN-S8S2-MUTATIONS(-REPEAT).txt` |
| `mutate_slice8_step4.py`, I18 | 1 | **1/1**, twice | `SLICE9-STEP2-RERUN-S8S4-MUTATIONS(-REPEAT).txt` |

- **Re-run: the mutants of earlier scripts in the files this step edits**
  (`access.py`, `command.py`, `ai_proposals.py`, `problems.py`). The others of
  those scripts mutate files it does not touch.
- **What the first trial found:** two mutants survived it, both gaps in the
  tests. N7 (the criteria said in the stored order) had no test with keys out
  of order. R25 (a number JSON does not have) was refused later, by the claim's
  own check, so the test could not see the body type; it now asks on a proposal
  that does not exist. Both are killed.
- **One of them cannot be applied and is not counted:** R3 of
  `mutate_slice4_step7.py`. Its anchor in `command.py` was already gone at
  `c630d77`, before this step. We leave it named here, not repaired.
- **All ran at `7592fdc`,** the two runs of each in two clean worktrees with
  separate databases, at the same time. The outcomes are identical.

## 8. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **5058/5058** (2231 distinct test functions) | `6aa5705` |
| PostgreSQL gate | **PASS** | `fc78785` |
| Suite (`record_test_run.py`) | tests=5058, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `c8c0ad6` |

- **The three runs were made at `7592fdc`,** the suite in the main tree, the
  matrix and the gate each in its own clean worktree, every scratch database
  separate. The commits after it touch `docs/` and `README.md` only.
- **Six rules are added to the matrix** (S9-2).
- **The matrix was run twice, and the first run failed** (5057 of 5058): a
  Slice 5 race test, `test_two_shares_on_one_property_serialize_and_both_succeed`,
  reported that the second share never waited on the first.
  - **The cause is a pause of the whole container, not the lock.** At eight
    moments both runs, separate processes on separate databases, stopped
    together for 3.5 to 15 seconds. That test took 9.2 s in the matrix run and
    9.3 s in the suite's, where it passed; it takes about 1 s otherwise. Its
    watch closes after 8 s.
  - The second run, at the same commit, passed whole; it is the one recorded.
  - Step 3 widens the watch, and shows the failure and the remedy with a pause
    put in on purpose. Slice 6 had met the same pause and widened its own
    (`evidence/SLICE6-STEP2-R2D-WITNESS.txt`).

## 9. Limits

- **The narrative and the flags are computed at each read** and stored
  nowhere: what a person saw is not kept, only that they read it.
- **The flags read a property's own claims.** A claim recorded on an identity
  alias is not read for its canonical property.
- **The narrative's wording is ours.** No native reviewer has read it.

## 10. Interpretations

Each is ours; none is reviewed.
1. **REVIEWER does not see proposals:** a price read from a text may be what a
   seller expects in private (plan §9, row 9).
2. **The switch does not stop decisions** (plan §9, row 10).
3. **A resolution settles what came before it** (plan §9, row 13).
