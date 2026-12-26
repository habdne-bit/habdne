# Slice 9 · step 6 — semantic discovery, a thread's summary, the provider layer

**Scope, and on whose authority.** Plan §11, step 6, under the user's decision
of 2026-12-26 to complete every deferred row and then close the slice, and
their answer to Q9-1: «طبقة جاهزة دون وصل» (a layer ready, connected to
nothing). It is not read as covering R-1, K06, OQ8-1, a scope beyond SALE, a
real connection to a provider, or a release.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code or re-run PostgreSQL, the suite or the mutations. The numbers below are
ours, bound to the tree.

**What does not change:**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** nothing in this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `2976163`: the code, the contract, the tests, the mutation script, and the
  closure evidence's generator with no deferred scope row (step 7's code);
- `0f67799`: the before record (§5) and the mutation records (§6);
- `42b5549`, `e1e8a0d`, `d8fc9a5`: the evidence round (§7);
- `74ddbea`, `f13c2fc`: Slice 8's and Slice 9's closure evidence, regenerated from
  the new bound run;
- then this note, plan revision 8 and the hashes.

---

## 1. What it adds

| Row | Delivered |
|---|---|
| semantic candidate discovery | `GET /requests/{request_id}/discovery` (ADMIN, OPERATOR, REVIEWER): of the matching engine's own candidates, those whose words mean what the request's words ask for. A closed vocabulary of 23 concepts in Arabic, dialect and French, `concepts-1.0.0` |
| summaries of calls and messages | `GET /communication/threads/{thread_id}/summary` (ADMIN, OPERATOR): counts, times, whether a reply is awaited, the last outcome, topics and facts |
| a language model | `assistance/provider.py`: the whole layer, with **no provider in its list**. `TURAB_AI_PROVIDER` unset, or `rules`, is the deterministic extractor; any other name is `503 AI_PROVIDER_NOT_CONNECTED` |

The contract is now 80 operations. Both reads are recorded, write nothing, and
answer `503` while the assistance is switched off.

## 2. What it does not do

- **Discovery is not a gate and gives no score** (Spec §12.3). A property that
  fails a REQUIRED criterion never appears; nothing is stored; a person runs
  the matching.
- **A summary quotes no stored word** and never goes to a provider, whatever is
  configured: no consent of the frozen five covers a third party.
- **A message's body is read only under an archive consent in force now.** Once
  the consent is withdrawn the summary says `NO_CONSENT`.
- **No text leaves the system.** No module under `src/` imports a network
  client, and the evidence's generator fails if one does, or if a provider is
  listed.

## 3. What a provider could not do, if one were connected

Tested against stand-ins written in the tests:
- it is handed the text with phone numbers and e-mail addresses masked;
- an answer out of shape, too long, or late writes nothing: `503
  AI_PROVIDER_FAILED`, and the rules do not answer in its place;
- what it reads must be quoted from the text; a quote that is not there, a
  value outside the registry, or an attribute that could hold words is dropped;
- where our rules read the same words, theirs stands; where they find a text
  ambiguous, it does not settle it; where it differs from them, a person
  decides;
- a place is only ever the one our rules read in the quote;
- its own confidence is ignored; provider, model, model version and prompt
  version are stored (Spec §17.3).

## 4. Limits

- **No model has read anything here.** How well one would read, what it would
  cost, and whether the masking is enough for real texts are not known. Names
  are **not** masked: only phone numbers and e-mail addresses are.
- **A provider's call would run inside the command's transaction,** for as long
  as 20 seconds. Whoever connects one must decide whether to move it out.
- **The vocabulary is ours,** and no native reviewer has read it. It finds only
  what it lists. pgvector and pg_trgm stay "after real data" (Spec §26 (I)).
- **Discovery reads every candidate's words at each request.** Its time on a
  large stock has not been measured.
- **A note staff wrote is read without an archive consent:** it is their record,
  not the message's body.

## 5. The before record

`evidence/SLICE9-STEP6-BEFORE.txt`, at `5f19e5b` (step 5's code) in isolated
worktrees, twice, identical: **177 failed, 167 passed, 0 errors.** Of the step's
own 178 tests 176 failed; the two that passed hold what the step must not
change: with no provider named, the extractor answers.

## 6. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice9_step6.py`, whole | 65 | **65/65**, twice | `SLICE9-STEP6-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step4.py`, whole | 18 | **18/18**, twice | `SLICE9-STEP6-RERUN-S9S4-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step2.py`, whole | 55 | **55/55**, twice | `SLICE9-STEP6-RERUN-S9S2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step1.py`, 25 of them | 25 | **25/25**, twice | `SLICE9-STEP6-RERUN-S9S1-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_identity.py`, whole | 38 | **38/38**, twice | `SLICE9-STEP6-RERUN-IDENTITY-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice4_step8.py`, G1, G2, G3, G4, G6 | 5 | **5/5**, twice | `SLICE9-STEP6-RERUN-S4S8-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice5_step4.py`, I1, I2, Q11 | 3 | **3/3**, twice | `SLICE9-STEP6-RERUN-S5S4-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice5_step5.py`, Q8 | 1 | **1/1**, twice | `SLICE9-STEP6-RERUN-S5S5-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice6_step2.py`, G6 | 1 | **1/1**, twice | `SLICE9-STEP6-RERUN-S6S2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice7_step3.py`, R8 | 1 | **1/1**, twice | `SLICE9-STEP6-RERUN-S7S3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice7_step4.py`, L13 | 1 | **1/1**, twice | `SLICE9-STEP6-RERUN-S7S4-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step2.py`, T45, T46, T47, T49 | 4 | **4/4**, twice | `SLICE9-STEP6-RERUN-S8S2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step4.py`, I18 | 1 | **1/1**, twice | `SLICE9-STEP6-RERUN-S8S4-MUTATIONS(-REPEAT).txt` |

- **What the first trial found:** six of the 65 survived it (V10, D4, D10, P10,
  P13, P24). Each was a gap in a test, not a defect of the code; the tests were
  strengthened before the commit.
- **What the before record found:** one test passed on the code without the
  feature (`test_no_word_of_either_side_is_answered`: a `404` holds no word
  either). It now asserts the answer first, and the record was made again.
- **Why the older ones are re-run:** they mutate a file this step edits, or a
  test this step edits kills them. E15 of `mutate_slice9_step4.py` had lost its
  line and is rewritten for what replaced it; E17 and E18 are new.
- **`mutate_identity.py` is re-run whole:** the test whose failures under I37
  depended on random ids (step 5's note, §5) now takes exactly one row.
- **All ran at `2976163`,** each run in a clean worktree, on a database built for
  it. The outcomes of the two runs are identical.

## 7. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **5442/5442** (2358 distinct test functions) | `42b5549` |
| PostgreSQL gate | **PASS** | `e1e8a0d` |
| Suite (`record_test_run.py`) | tests=5442, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `d8fc9a5` |

- **The three runs were made at `2976163`,** the suite in the main tree, the
  matrix and the gate each in its own clean worktree, every scratch database
  separate. The commits after it touch `docs/` and `README.md` only.

## 8. What building it corrected

The Contract Delta, in two places, before the two reads were bound to it
(plan §11.6, rows 24 and 25):
- **a call's note and an outcome are not on the thread.** The commands on an
  opportunity record them there and name no thread, so §3 as first written
  would have shown none, ever. They are read from the thread's opportunity, for
  the thread's own person: a buyer's outcome does not show on the seller's
  thread;
- **`MATCHING_INPUT_REFUSED` is `422`,** as the matching run answers it.

## 9. Interpretations

Each is ours; none is reviewed.
1. **"Semantic" is met by a vocabulary of meanings,** not by embeddings, which
   would need a model.
2. **A property's words are those behind its active claims,** and its own place
   detail. A text only proposed for it may speak of another property.
3. **REVIEWER does not read a summary:** a fact may be a price a seller expects
   in private.
