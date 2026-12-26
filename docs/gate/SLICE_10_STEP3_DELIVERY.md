# Slice 10 · step 3 — the pilot report

**Scope, and on whose authority.** Plan §5.3 and §7, step 3, approved by the user
on 2026-12-26 with Q10-4 settled as recommended. It is not read as covering R-1,
K06, OQ8-1, a scope beyond SALE, or a release.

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
- `c294ec9`: the code, the contract, the tests, the mutation script;
- `70f59d0`: step 4's generator and tests, the last code commit;
- `384b508`: the before records and the mutation records of steps 2 to 4;
- `5830aec`, `09bd356`, `737eb97`: the evidence round (§6);
- `f401237`, `e033e4e`, `846de87`: the closure evidence of Slices 8, 9 and 10, generated
  from the new bound run.

---

## 1. What it adds

`GET /backoffice/pilot-report?from=…&to=…`, for ADMIN: the eleven frozen metrics
over a window, quality first. The contract is now 81 operations, 78 of them
served.

- **Every number is defined** in
  `drafts/CONTRACT_DELTA_SLICE10_pilot_report.md`, bound to the addendum
  ADD-SLICE10 by its sha256. The answer carries the definitions' version,
  `pilot-0.1.0`.
- **One SQL statement, one snapshot:** no two numbers of an answer come from
  different moments.
- **Nothing to count is `null`,** never a 0 that reads as a result; a rate always
  carries its two counts.
- **Those still waiting are counted beside the median,** never inside it.

## 2. What it does not do

- **It proves nothing about the hypothesis.** Every row it has ever counted is
  synthetic and ours.
- **It gives no score, no target and nothing per employee,** and names no person
  and no record.
- **It writes nothing** but one access record, and adds no table, cache or job.

## 3. Limits

- **The *state* numbers have no history.** A past window can be read again; a
  past stale rate cannot.
- **The last weeks of a window look worse than they will:** what became of a
  request is read at the instant of the read.
- **Its cost grows with the data.** Measured on this machine, on synthetic rows
  in a rolled-back transaction, once per size: 0.6 s for 10,000 requests, as many
  properties and as many opportunities; 5.7 s for 30,000. Before PostgreSQL had
  gathered its statistics on the new rows: 4.7 s and 56 s. A pilot is far below
  both.
- **`NOT_RECORDED` will be large at first:** a request typed by staff carries no
  source (F10-8).
- **The pilot needs a database of its own:** no row is marked as a test.

## 4. The before record

`evidence/SLICE10-STEP3-BEFORE.txt`, at `a269852` in isolated worktrees, twice,
identical: **47 failed, 0 passed, 0 errors.**

## 5. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice10_step3.py`, whole | 64 | **64/64**, twice | `SLICE10-STEP3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice10_step1.py`, A4, A5, B1, B2, B3, B4 | 6 | **6/6**, twice | `SLICE10-RERUN-SLICE10-STEP1-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_correction_010.py`, whole | 6 | **6/6**, twice | `SLICE10-RERUN-CORRECTION-010-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_prep_add_all_of.py`, whole | 53 | **53/53**, twice | `SLICE10-RERUN-PREP-ADD-ALL-OF-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_prep_numbers.py`, 10 of them | 10 | **10/10**, twice | `SLICE10-RERUN-PREP-NUMBERS-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice4_step7.py`, T2, T3, R2, R4, C1 | 5 | **5/5**, twice | `SLICE10-RERUN-SLICE4-STEP7-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice4_step8.py`, G1, G2, G3, G4, G5, G6 | 6 | **6/6**, twice | `SLICE10-RERUN-SLICE4-STEP8-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice5_step2.py`, Z1, Z2, Z3, K1 | 4 | **4/4**, twice | `SLICE10-RERUN-SLICE5-STEP2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice5_step4.py`, I1, I2, Q11 | 3 | **3/3**, twice | `SLICE10-RERUN-SLICE5-STEP4-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice5_step5.py`, I5, L2, Q8, R7 | 4 | **4/4**, twice | `SLICE10-RERUN-SLICE5-STEP5-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice6_step2.py`, A3, G6, R4 | 3 | **3/3**, twice | `SLICE10-RERUN-SLICE6-STEP2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice7_step2.py`, M24 | 1 | **1/1**, twice | `SLICE10-RERUN-SLICE7-STEP2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice7_step3.py`, R8 | 1 | **1/1**, twice | `SLICE10-RERUN-SLICE7-STEP3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice7_step4.py`, L13 | 1 | **1/1**, twice | `SLICE10-RERUN-SLICE7-STEP4-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step2.py`, T43, T44, T45, T46, T47, T49 | 6 | **6/6**, twice | `SLICE10-RERUN-SLICE8-STEP2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step3.py`, T37 | 1 | **1/1**, twice | `SLICE10-RERUN-SLICE8-STEP3-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step4.py`, I11, I18 | 2 | **2/2**, twice | `SLICE10-RERUN-SLICE8-STEP4-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step7.py`, Y4, Y5 | 2 | **2/2**, twice | `SLICE10-RERUN-SLICE8-STEP7-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step8.py`, Z1 | 1 | **1/1**, twice | `SLICE10-RERUN-SLICE8-STEP8-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step2.py`, R14, R15, R16, R27 | 4 | **4/4**, twice | `SLICE10-RERUN-SLICE9-STEP2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice9_step6.py`, R3, R4 | 2 | **2/2**, twice | `SLICE10-RERUN-SLICE9-STEP6-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0008.py`, whole | 77 | **77/77**, twice | `SLICE10-RERUN-0008-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0009.py`, whole | 42 | **42/42**, twice | `SLICE10-RERUN-0009-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0010.py`, whole | 31 | **31/31**, twice | `SLICE10-RERUN-0010-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0011.py`, whole | 20 | **20/20**, twice | `SLICE10-RERUN-0011-MUTATIONS(-REPEAT).txt` |

- **All ran at `70f59d0`,** each run in a clean worktree, on a database built for
  it. The two runs killed the same mutants, by the same tests.
- **Three tests were strengthened by the trial before the commit:** Q3, W7 and
  O5 survived it. The report was right each time, but the tests' numbers
  coincided: one pair pending and one unsure, for instance. All three are killed
  in the runs above.
- **Why the older ones are re-run:** each changes a file that a step of this slice
  edits, or a test this slice edits kills it.

## 6. The evidence round of the four steps

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **5668/5668** (2453 distinct test functions) | `5830aec` |
| PostgreSQL gate | **PASS** | `09bd356` |
| Suite (`record_test_run.py`) | tests=5668, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `737eb97` |

- **One round for four steps.** The plan's §7 gives each step its own. Step 1's
  own round failed on an older test (its note, §6); steps 2, 3 and 4 follow
  without a delivery in between. `70f59d0` holds them all, so one round there covers
  each. It is a departure from the plan, and we declare it; Slice 9's steps 6
  and 7 shared one too.
- **The three runs were made at `70f59d0`,** the suite in the main tree, the matrix
  and the gate each in its own clean worktree, every scratch database separate.
  The commits after it touch `docs/` and `README.md` only.

## 7. Interpretations, and what building it corrected

Each is ours; none is reviewed.
1. **The draft Delta was corrected in three places** (its §5): the status of a
   missing policy is `500`, as it has been since Slice 4, not `409`; the access
   record keeps the names of the parameters, not their values; and what the
   draft left unsaid is said (decimals, tasks and pairs without a transaction,
   the exact shape).
2. **The origin of opportunities leaves out the consolidated duplicates,** so that
   it agrees with their count.
3. **An instant that has no value in UTC** (the first hours of year 1) is refused
   `422`. A test found that it answered `500`.
