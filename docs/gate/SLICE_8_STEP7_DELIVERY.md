# Slice 8 · step 7 (Q-C4) — exact parsing on the criteria route

**Scope, and on whose authority.** `ExactJsonBody` and `validated` on `POST
/requests/{id}/criteria`, the fifth route, which step 6 measured and put for
decision. **Decided yes by the user on 2026-12-25** («2- نعم»), in the answer
that also accepted the slice's closure («1- نعم»). It comes after the closure
at `d7b0532` and does not reopen what the closure lists as deferred.

**Status: delivered, not independently reviewed.** The user decided that the
step be made; nobody but us has read its code or re-run PostgreSQL, the
suite or the mutations. The numbers below are ours, bound to the tree.

**What does not change:**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** no refusal of this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `cd35d86`: the change, the tests, the mutation script;
- `89c28f4`: the before record (§4);
- `8912132`: the mutation records (§5);
- `bd58b80`, `0dd265a`, `6863bf9`, `3c1a8eb`: the evidence round (§6);
- then this note, plan revision 20 and the hashes.

---

## 1. What changes on `POST /requests/{id}/criteria`

| Body | Before | Now |
|---|---|---|
| `sort_order` `1e-400` | stored as `0` | `422` on the field, before the key |
| `sort_order` `1.0000000000000001` | stored as `1` | `422` on the field, before the key |
| `value` `0.10000000000000000001` | stored and answered as `0.1` | stored, answered and replayed as sent |
| two values one double represents, under one key | the first replayed | `409 IDEMPOTENCY_KEY_CONFLICT` |
| `value` `1e-16384` | stored as `0.0` | `422` on the field, before the key |

- **A change's history is exact.** When a criterion is changed, the
  provenance records the value it replaces. That value was read as a double:
  a criterion stored exactly by step 6 would have been recorded as another
  number. It is now read as stored.
- **The model is applied where FastAPI applied it:** after the
  authentication, before the role and the scope.
- **As on the four routes** (step 6's note §3): an empty body, or one not
  declared JSON, is `422` before the authentication (an anonymous caller read
  `401`); `\xff\xfe{}` is `400` (it was `422`); the application's own
  `/openapi.json` no longer describes this body.

## 2. A defect of steps 3 and 6, found here

**`POST /requests` and the conversion stored a criterion beyond a double's
range.** FastAPI's floats read `1e400` as infinity, which was refused; the
exact parser reads a finite number, and it was stored. **When the number has a
fraction** (10^400 and a half), PostgreSQL gives it back with that fraction,
the reader makes it infinity, and **every later `GET /requests/{id}` answered
`500`**. A customer could do this to their own request.

- **Measured** at `83efae8`: `201`, then `500` on the read.
- **Fixed for the six routes that parse exactly:** a number written with a
  fraction or an exponent, beyond a double's range (about 1.8 × 10^308), is a
  `422` on its field, as it was before steps 3 and 6. An integer written in
  digits is not affected, up to 4300 digits.
- **It replaces step 6's bound** of 4300 digits for such numbers, which was
  too wide. `1e4299`, which step 6's test stored, is now refused; that test
  case now sends the same integer in digits.
- **Why not a wider bound:** `test_input_hardening.py`, from before this
  slice, requires `1e400` refused on the criteria route. It is not edited.
- **No data is affected:** no real data exists (R-1), and no such row was
  created outside the tests.

## 3. What does not change, and a limit

- **The contract:** `verify_policy_parity.py` PASS (71
  operations); `generate_effective_contract.py --check` PASS; no contract file
  is touched.
- **No migration.**
- **Limit: `GET /requests/{id}` still reads through doubles.** It shows a
  criterion's value, and the values in its provenance, as the nearest
  double; what is stored is exact, and the command's own answer is. The same
  holds for `extraction_confidence` and the areas, floats by decision.

## 4. The before record

`evidence/SLICE8-STEP7-BEFORE.txt`, at `83efae8` in an isolated worktree,
twice, identical: **21 failed, 48 passed**, each failure an assertion, 0
errors. The 47 pinned tests pass, and one case of the limits test, already
right.

## 5. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice8_step7.py`, Y1 to Y6 | 6 | **6/6**, twice | `SLICE8-STEP7-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step6.py`, re-run: its files changed | 14 | **14/14**, twice | `SLICE8-STEP7-RERUN-STEP6-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_input_hardening.py`, re-run | 16 | **16/16**, twice | `SLICE8-STEP7-RERUN-INPUT-HARDENING-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_prep_numbers.py`, re-run | 25 | **25/25**, twice | `SLICE8-STEP7-RERUN-PREP-NUMBERS-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step3.py`, T37 only, the one in a changed file | 1 | **1/1**, twice | `SLICE8-STEP7-RERUN-STEP3-T37-MUTATIONS(-REPEAT).txt` |

- **The pairs ran at `89c28f4`,** each script in its own clean worktree and
  database, four at a time. The two runs of
  each have identical outcomes and messages.
- **Two anchors of step 6's script** follow the lines that changed: X7, and
  X13, which now removes the new bound.
- **A trial before the commit** killed every mutant. One of its mutants, the
  model applied after the scope, was dropped: the same assertion killed it as
  the model after the role, so it showed nothing more.

## 6. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **4523/4523** (2092 distinct test functions) | `bd58b80` |
| PostgreSQL gate | **PASS** | `0dd265a` |
| Suite (`record_test_run.py`) | tests=4523, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `6863bf9` |
| Closure evidence (`slice8_evidence.py`) | regenerated; `--check` exits 0: no problem | `3c1a8eb` |

- **The three runs were made at one commit,** `8912132`, the
  suite in the main tree, the matrix and the gate each in its own clean
  worktree and databases.
- **A first pair of matrix and suite was discarded.** The suite passed whole,
  but the matrix's run had 5 setup errors: the two shared the scratch
  database of `0008`'s tests. Both were run again with every scratch database
  separate; the gate, which shares none, was kept.
- **A full suite before the commit had two failures,** the two cases of §2's
  input-hardening test; the bound was corrected, not the test. The suite
  then passed whole (4523) before the round.
- **No matrix rule is added:** the step adds no authorization rule.

## 7. Interpretations

Each is ours; none is reviewed.
1. **The defect of §2 is fixed here,** not in a step of its own: this route
   would have taken it over.
2. **The answer and the history of this route are part of "the same
   change",** since both would have misstated the value it now stores.
3. **`GET /requests/{id}` is left as it is** (§3): the decision names one
   route.
