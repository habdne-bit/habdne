# Slice 9 · step 5 — the state of construction, identical images, the default algorithm

**Scope, and on whose authority.** Plan §11, step 5, under the user's decision
of 2026-12-26 to complete every deferred row and then close the slice, and
their answers to Q9-1 to Q9-3 (plan §11.1). It is not read as covering R-1,
K06, OQ8-1, a scope beyond SALE, or a release.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code or re-run PostgreSQL, the suite or the mutations. The numbers below are
ours, bound to the tree.

**What does not change:**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** nothing in this step counts as K06; `0011`'s refusals are
  triggers and constraints;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `0980d4a`: the migration, the code, the contract, the tests, the mutation scripts;
- `5f19e5b`: one concurrency test rewritten (§5);
- `518a5cc`: the before record (§4) and the mutation records (§5);
- `086323b`, `a9ff82b`, `5913e74`: the evidence round (§6);
- `e70b56b`, `f907c76`: Slice 8's and Slice 9's closure evidence, regenerated from
  the new bound run;
- then this note, plan revision 7 and the hashes.

---

## 1. What it adds

| Row | Delivered |
|---|---|
| `CONSTRUCTION_STATE` | the user's four options, seeded by `0011`: مكتمل / Fini; نصف مكتمل / Semi-fini; كركاسة، هيكل خرساني / Carcasse, Gros œuvre; قيد الإنجاز / En cours de construction. The extractor (`extract-0.2.0`) reads them; a person approves; the claim is `DECLARED` |
| identical images | `POST /properties/{property_id}/images` (ADD-SLICE9-B; ADMIN and OPERATOR; idempotent). `rules-0.3.0` gains `identical_images`: two or more in common are strong evidence, as §8.2 says «عدة صور متطابقة» |
| the default | `rules-0.3.0`, by CORRECTION-010 (`docs/contract/CORRECTION-010-identity-default-version.md`) |

The contract is now 78 operations.

## 2. What it does not do

- **It keeps no image.** The server decodes the bytes, computes their SHA-256,
  and stores the digest, the media type and the size.
- **It merges nothing.** The signal goes into a `PENDING_REVIEW` candidate; a
  reviewer decides. The candidate names no digest and no count.
- **`rules-0.1.0` answers by name as before,** and a pair that has a candidate
  keeps it.
- **No request can ask for a state of construction:** no criterion is added.

## 3. Limits

- **"Identical" means the same bytes.** A messaging service that compresses a
  picture again makes another file, so copies of one photograph will often not
  be found identical. A perceptual hash is a technique Spec §26 (I) leaves for
  after real data.
- **The four options' spelling variants are ours,** and synthetic: how often
  the reading is right on real texts is not measured (R-1).
- **`rules-0.3.0` was amended, not renamed** (plan §11.4): it was hours old and
  no candidate of it is stored outside test databases.
- **`0011`'s downgrade is refused** while an image, or any value using one of
  the four options, is recorded.

## 4. The before record

`evidence/SLICE9-STEP5-BEFORE.txt`, at `ce2566d` in isolated worktrees, twice,
identical: **106 failed, 26 passed, 0 errors.** The 26 hold what the step must
not change.

## 5. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice9_step5.py`, whole | 27 | **27/27**, twice | `SLICE9-STEP5-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0011.py`, whole | 20 | **20/20**, twice | `SLICE9-STEP5-0011-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_correction_010.py`, whole | 6 | **6/6**, twice | `SLICE9-STEP5-C010-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step1.py`, 47 of them | 47 | **47/47**, twice | `SLICE9-STEP5-RERUN-S9S1-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0010.py`, whole | 31 | **31/31**, twice | `SLICE9-STEP5-RERUN-0010-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step2.py`, R18, R19 | 2 | **2/2**, twice | `SLICE9-STEP5-RERUN-S9S2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step3.py`, whole | 19 | **19/19**, twice | `SLICE9-STEP5-RERUN-S9S3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step4.py`, whole | 16 | **16/16**, twice | `SLICE9-STEP5-RERUN-S9S4-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_identity.py`, whole | 38 | **38/38**, twice | `SLICE9-STEP5-RERUN-IDENTITY-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_correction_004.py`, whole | 11 | **11/11**, twice | `SLICE9-STEP5-RERUN-C004-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_prep_add_all_of.py`, whole | 53 | **53/53**, twice | `SLICE9-STEP5-RERUN-ADD-ALL-OF-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_prep_numbers.py`, 10 of them | 10 | **10/10**, twice | `SLICE9-STEP5-RERUN-NUMBERS-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice5_step5.py`, I5 | 1 | **1/1**, twice | `SLICE9-STEP5-RERUN-S5S5-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice5_step6.py`, E1 | 1 | **1/1**, twice | `SLICE9-STEP5-RERUN-S5S6-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice6_step2.py`, 9 of them | 9 | **9/9**, twice | `SLICE9-STEP5-RERUN-S6S2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice7_step2.py`, 11 of them | 11 | **11/11**, twice | `SLICE9-STEP5-RERUN-S7S2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice7_step3.py`, 10 of them | 10 | **10/10**, twice | `SLICE9-STEP5-RERUN-S7S3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step4.py`, I11 | 1 | **1/1**, twice | `SLICE9-STEP5-RERUN-S8S4-MUTATIONS(-REPEAT).txt` |

- **A first round was stopped and is not evidence.** At `0980d4a`, M7 of
  `mutate_slice9_step5.py` (the property not locked) survived its first run.
  The product code was right; the test was not: it released two threads
  together and relied on them to interleave, and under load they ran one after
  the other. It now holds the first writer open until PostgreSQL reports the
  second one waiting: 4 of 4 runs fail on the mutant, 4 of 4 pass on the code.
  Every record here is of `5f19e5b`, after that change.
- **Why the older ones are re-run:** they mutate a file this step edits, or a
  test this step edits kills them.
- **All ran at `5f19e5b`,** each run in a clean worktree, on a database built for
  it. The two runs killed the same mutants, by the same tests, **except one:**
  I37 of `mutate_identity.py` (generation does not re-check aliases after its
  lock) failed 4 tests in the first run and 5 in the second. The two tests
  written for it failed in both. The others are cases of a third test, which
  under this mutant alone takes the first of two rows ordered by random ids, so
  it catches it by chance. Step 6 makes that test take exactly one row.
- **A statement of step 3 is corrected.** Its note said its pairs were
  identical. Its own records of I37 differ too, 6 tests and 3, for the same
  cause; the mutant was killed in both. Its other pairs, and those of steps 1, 2
  and 4, were compared again and are identical.

## 6. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **5259/5259** (2304 distinct test functions) | `086323b` |
| PostgreSQL gate | **PASS** | `a9ff82b` |
| Suite (`record_test_run.py`) | tests=5259, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `5913e74` |

- **The three runs were made at `5f19e5b`,** the suite in the main tree, the
  matrix and the gate each in its own clean worktree, every scratch database
  separate. The commits after it touch `docs/` and `README.md` only.

## 7. Interpretations

Each is ours; none is reviewed.
1. **«قيد الإنجاز» alone is not a state of construction:** it is said of a
   document too. It counts beside a word for a building only.
2. **One identical image is no evidence.** §8.2 says several, and projects
   reuse one brochure (M-10).
3. **Recording an image generates nothing,** so it works while the assistance
   is switched off.
4. **A changed default is a correction of the contract,** with a section and a
   validator of its own, not a narrowing.
