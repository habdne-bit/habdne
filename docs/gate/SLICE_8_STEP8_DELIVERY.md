# Slice 8 · step 8 — `GET /requests/{id}` shows a number as it is stored

**Scope, and on whose authority.** The limit step 7's note named (§3): what is
stored exactly was read through doubles. We recommended a small step of its
own, and asked. **The user answered on 2026-12-26:** «دعنا نعمل بتوصياتك
واخياراتك» ("let us work by your recommendations and your choices"). We read
that as this step, which was the recommendation put; it is not read as
covering R-1, K06, OQ8-1, a scope beyond SALE, a release, or a next slice's
code.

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
- `1d49b9c`: the change, its tests, its mutation script;
- `51bacd8`: the before record (§3) and the mutation records (§4);
- `f42b6f6`, `a9cce96`, `10d4aa6`, `911a0f4`: the evidence round (§5);
- then this note, plan revision 21 and the hashes.

---

## 1. What changes in `GET /requests/{id}`

| Stored | Shown before | Shown now |
|---|---|---|
| `0.10000000000000000001` | `0.1` | as stored |
| `9007199254740993.5` | `9007199254740994.0` | as stored |
| `400.10` | `400.1` | `400.10` |
| `1e-16383` | `0.0` | as stored |
| a number with a fraction beyond a double's range | `500` | as stored |

- **In three places:** a criterion's `value`; in the `provenance`, the `value`
  recorded and the `previous` one it replaced.
- **How:** the `jsonb` is read as text and parsed exactly; the answer is
  written by `ExactJSONResponse`, as the commands' answers are.
- **The last row** cannot be stored through the API since step 7. A row an
  earlier tree stored no longer blocks the read of its request.
- **Everything else is as before:** the same keys in the same order, the same
  form, numbers still JSON numbers; authorization untouched.

**`provenance.read` serves every subject,** so the values of an offer's or a
property's claims are now read exactly too. Its only other caller, an offer's
status history, reads strings from it; no other answer changes.

## 2. The contract, and limits

- **The contract:** `verify_policy_parity.py` PASS (71
  operations); `generate_effective_contract.py --check` PASS; no contract file
  is touched.
- **No migration.**
- **Limit: a client that parses JSON numbers as doubles rounds them itself,**
  as JavaScript's `JSON.parse` does. The answer is exact; what a client makes
  of it is the client's.
- **Limit: `extraction_confidence` and the areas** stay floats, by decision.

## 3. The before record

`evidence/SLICE8-STEP8-BEFORE.txt`, at `39fc4f3` in an isolated worktree,
twice, identical: **9 failed, 9 passed**, each failure an assertion, 0 errors.
The 9 pinned tests pass; the 9 others fail.

## 4. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice8_step8.py`, Z1 to Z5 | 5 | **5/5**, twice | `SLICE8-STEP8-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step7.py`, Y1 to Y5 | 5 | **5/5**, twice | `SLICE8-STEP8-RERUN-STEP7-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step6.py`, X1, X2, X6, X7 | 4 | **4/4**, twice | `SLICE8-STEP8-RERUN-STEP6-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step3.py`, T37 to T39 | 3 | **3/3**, twice | `SLICE8-STEP8-RERUN-STEP3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_input_hardening.py`, whole | 16 | **16/16**, twice | `SLICE8-STEP8-RERUN-INPUT-HARDENING-MUTATIONS(-REPEAT).txt` |

- **Re-run: the mutants in the three files this step edits.** The others of
  those scripts mutate files it does not touch, and were not re-run.
- **All ran at `1d49b9c`,** the two runs of each in two clean worktrees with
  separate databases, at the same time. The outcomes are
  identical, and the messages but one line: a mutant with more messages than
  the runner prints, which picks them in the order of a random id.

## 5. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **4543/4543** (2102 distinct test functions) | `f42b6f6` |
| PostgreSQL gate | **PASS** | `a9cce96` |
| Suite (`record_test_run.py`) | tests=4543, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `10d4aa6` |
| Closure evidence (`slice8_evidence.py`) | regenerated; `--check` exits 0: no problem | `911a0f4` |

- **The three runs were made at `1d49b9c`,** the suite in the main tree, the
  matrix and the gate each in its own clean worktree, every scratch database
  separate. The commits after it touch `docs/` and `README.md` only.
- **20 tests more than step 7's 4523:** the step's 18, and the two that
  `test_mutation_tools.py` runs on each mutation script.
- **No matrix rule is added:** the step adds no authorization rule.

## 6. Interpretations

Each is ours; none is reviewed.
1. **The provenance belongs to the step:** showing a value exactly and its
   history rounded would show a change that did not happen.
2. **`400.10` is shown with its zero:** PostgreSQL keeps it, and "as stored"
   is the rule.
