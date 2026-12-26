# Slice 9 · step 3 — advanced identity signals, `rules-0.3.0`

**Scope, and on whose authority.** Plan §5.4 and §7, step 3, under the user's
order of 2026-12-26 to write, review and execute the plan of Slice 9. It is not
read as covering R-1, K06, OQ8-1, a scope beyond SALE, or a release.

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
- `19a7f06`: the signals, their tests, the mutation script;
- `3f0785b`: six test files' watches widened (§7);
- `b50b1ab`: seven anchors of an older mutation script tied to their own site (§5);
- `9108bc2`: the before record (§4), the mutation records (§5) and the watch's
  record (§7);
- `b0949d9`, `3b2ae40`, `2971533`: the evidence round (§6);
- `44eccf7`: Slice 8's closure evidence, regenerated from the new bound run;
- then this note, plan revision 4 and the hashes.

---

## 1. What it adds

`POST /identity/candidates/generate` accepts `rules-0.3.0` in its existing
`algorithm_version`. It holds every signal of `rules-0.1.0`, and three of
Developer Reference Spec v0.1 §8.2 more:

| Signal | Class | Holds when |
|---|---|---|
| `shared_verified_phone` | strong | two **different** offering parties hold one phone whose control was verified |
| `floors_equal` | medium | both properties have the same current number of floors |
| `floor_number_contradiction` | contradiction | both floors are **confirmed**, and they differ |

**A floor is confirmed** when the current value is the one its source claim
holds, the claim is still `ACTIVE`, and its level is `DETAILS_MATCHED` or
`PROFESSIONAL_CHECK`. A document only seen does not confirm it.

## 2. What it does not do

- **The default is unchanged.** Without a version, or with `rules-0.1.0`, the
  answer and the stored row are what they were; a test compares them as text on
  a pair that has every new signal. Changing the default is Q9-3.
- **It merges nothing.** It writes a `PENDING_REVIEW` candidate; a reviewer
  decides, as before.
- **It gives no number or phone away.** The explanation names a signal only.
- **A pair already proposed keeps its row,** one per pair by the frozen index:
  the new version adds nothing to a pair `rules-0.1.0` has already proposed.
- **Two different numbers of floors are no contradiction, and the same
  confirmed floor is no evidence:** §8.2 says neither.

## 3. Limits

- **Blocking is unchanged.** Two properties are compared only when their type
  and known location are the same, so a shared phone alone proposes no pair.
- **Identical images are not a signal** (F9-4): no operation stores one.
- **How often a signal is right is not measured.** The pairs are synthetic and
  ours (R-1).

## 4. The before record

`evidence/SLICE9-STEP3-BEFORE.txt`, at `b9efa10` in isolated worktrees, twice,
identical: **28 failed, 2 passed, 0 errors.** The two that pass hold what the
step must not change: the default's answer, asked for by name or not.

## 5. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice9_step3.py`, whole | 19 | **19/19**, twice | `SLICE9-STEP3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_identity.py`, whole | 38 | **38/38**, twice | `SLICE9-STEP3-RERUN-IDENTITY-MUTATIONS(-REPEAT).txt` |
| `mutate_slice5_step6.py`, R1 to R3, C1, E1 | 5 | **5/5**, twice | `SLICE9-STEP3-RERUN-S5S6-MUTATIONS(-REPEAT).txt` |
| `mutate_slice5_step5.py`, S3, S6, S10, W1 to W4 | 7 | **7/7**, twice | `SLICE9-STEP3-RERUN-S5S5-MUTATIONS(-REPEAT).txt` |
| `mutate_slice7_step2.py`, M11, M15 to M19 | 6 | **6/6**, twice | `SLICE9-STEP3-RERUN-S7S2-MUTATIONS(-REPEAT).txt` |
| `mutate_slice7_step3.py`, M1, M4, M6, S5, T1, R5 | 6 | **6/6**, twice | `SLICE9-STEP3-RERUN-S7S3-MUTATIONS(-REPEAT).txt` |
| `mutate_slice7_step4.py`, B1 to B4, L9, L11 | 6 | **6/6**, twice | `SLICE9-STEP3-RERUN-S7S4-MUTATIONS(-REPEAT).txt` |
| `mutate_slice8_step1.py`, S1, S6, S7, S12, S22, S24 to S27, S29 | 10 | **10/10**, twice | `SLICE9-STEP3-RERUN-S8S1-MUTATIONS(-REPEAT).txt` |
| `mutate_slice8_step3.py`, T13, T16, T20, T21, T26, T32 | 6 | **6/6**, twice | `SLICE9-STEP3-RERUN-S8S3-MUTATIONS(-REPEAT).txt` |
| `mutate_slice8_step4.py`, I7, I11, I18 | 3 | **3/3**, twice | `SLICE9-STEP3-RERUN-S8S4-MUTATIONS(-REPEAT).txt` |

- **Why the older ones are re-run:** `mutate_identity.py` and E1 of
  `mutate_slice5_step6.py` mutate the file this step edits; the others are
  those a test with a widened watch kills (§7).
- **`mutate_slice8_step1.py` no longer ran.** Slice 8's step 3 repeated the
  lines seven of its anchors name (S1, S12, S22, S24 to S27), and the script
  refuses an anchor with two sites. Each is tied to its first site again; the
  mutations are the same, and the seven are re-run here. Slice 8's records of
  that script were made before, and stand for their own tree.
- **What the first trial found:** V8 (a phone of a party that offers nothing)
  survived it. The test put such a phone on one side of the pair only, and
  which side the query starts from depends on the ids. It now covers both.
- **All ran at `b50b1ab`,** each run in a clean worktree, on a database
  built for it. The outcomes of the two runs are identical, except for one
  mutant. **Corrected on 2026-12-26 (step 5's note, §5):** this note first said
  all were. I37 of `mutate_identity.py` failed 6 tests in one run and 3 in the
  other; the two tests written for it failed in both.

## 6. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **5090/5090** (2245 distinct test functions) | `b0949d9` |
| PostgreSQL gate | **PASS** | `3b2ae40` |
| Suite (`record_test_run.py`) | tests=5090, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `2971533` |

- **The three runs were made at `b50b1ab`,** the suite in the main tree, the
  matrix and the gate each in its own clean worktree, every scratch database
  separate. The commits after it touch `docs/` and `README.md` only.
- **No matrix rule is added:** the step adds no operation and changes no role.

## 7. Six test files' watches widened

Step 2's first matrix run failed on a pause of the whole container
(`SLICE_9_STEP2_DELIVERY.md` §8). A race test watches for one backend waiting
on another, and gave up after 5, 8 or 10 seconds. It now gives up after 30, as
most of the suite's race tests do.

- **Files:** `test_slice5_step5.py`, `test_slice5_step6.py`,
  `test_slice7_step2.py` (used by Slice 7's steps 3 and 4 too),
  `test_slice8_step1.py`, `test_slice8_step3.py`, `test_slice8_step4.py`. One
  number changes in each; no product code does.
- **It hides nothing.** In Slices 5 and 7 a thread that ends without waiting is
  reported at once, whatever the cap. In Slice 8 a missing lock is still a
  failure, after 30 s instead of 5.
- **Shown on purpose:** `evidence/SLICE9-STEP3-WATCH.txt`. With a pause of 9 s
  put before the second share, the old watch fails with the same message and
  the new one passes.
- **It does not remove the pauses.** One longer than 30 s would still fail a
  run.

## 8. Interpretations

Each is ours; none is reviewed.
1. **"Confirmed" (§8.2, «مؤكدة»)** is read as the two levels at which a person
   matched the details or a professional checked them.
2. **One party offering both properties is not also a shared phone:**
   `rules-0.1.0` already says it as `shared_offer_party`.
