# Slice 10 · step 1 — the customer's answer to an opportunity

**Scope, and on whose authority.** Plan §5.1 and §7, step 1, approved by the user
on 2026-12-26 with Q10-1 and Q10-2 settled as recommended. It is not read as
covering R-1, K06, OQ8-1, a scope beyond SALE, or a release.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code or re-run PostgreSQL, the suite or the mutations. The numbers below are
ours, bound to the tree.

**What does not change:**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** nothing in this step counts as K06; `0012`'s refusals are a
  trigger's;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `b2913e3`: a database error no longer logs a statement's values (§3);
- `73c0c28`: the migration, the code, the contract, the tests, the mutation scripts;
- `8ca0b8b`: an older test corrected (§6);
- `55e6e18`: the before record (§4) and the mutation records (§5);
- the bound run is the one of the four steps together (§6).

---

## 1. What it adds

| Part | Delivered |
|---|---|
| the operation | `POST /opportunities/{opportunity_id}/responses`, in the frozen contract since the start and never built: 77 of the 80 operations are now served |
| who | the customer, on an opportunity of their own request that was shared; ADMIN and OPERATOR, writing down what the customer told them |
| the status | `INTERESTED` and `NEED_MORE_INFORMATION` move `SHARED` to `ENGAGED`; `NOT_SUITABLE` is recorded and moves nothing (Q10-1) |
| the reason | `PRICE`, `LOCATION`, `AREA`, `CONDITION`, `DOCUMENT` (seeded by `0012`) or `OTHER`; required with `NOT_SUITABLE`, by CORRECTION-011 (Q10-2) |
| the record | an answer is kept as given: `0012` refuses UPDATE and DELETE on it |

## 2. What it does not do

- **It changes no request, criterion, property, offer or match,** closes nothing
  and sends nothing.
- **It never moves a status back,** and a later answer rewrites no earlier one.
  All are kept.
- **It adds no table and no column.**

## 3. Limits

- **No queue tells staff that a customer answered.** It is on the person's
  timeline (plan §6, row 6).
- **No operation gives the customer's comment back.** It is in its own row, and
  in no audit row, interaction, response or log. Staff who need it have no
  screen for it yet.
- **The route is stricter than the schema in one place:** a comment holding the
  NUL character is refused `422`, because PostgreSQL cannot store it.
- **A fault found here, older than this step, and corrected first (`b2913e3`):**
  the log line of a database error carried the values of the failed statement.
  It now carries the error's type and SQLSTATE only. **Not covered:** the web
  server that would run TURAB may print an unhandled error's traceback itself,
  and PostgreSQL's own message can quote a value. That was not measured; there
  is no deployment.
- **`0012`'s downgrade is refused,** as `0007`'s. The tests of `0007` to `0011`
  therefore build their database at their own revision.

## 4. The before record

`evidence/SLICE10-STEP1-BEFORE.txt`, at `a2ce77e` in isolated worktrees, twice,
identical: **98 failed, 95 passed, 0 errors.**

## 5. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice10_step1.py`, whole | 28 | **28/28**, twice | `SLICE10-STEP1-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0012.py`, whole | 9 | **9/9**, twice | `SLICE10-STEP1-0012-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_error_log.py`, whole | 2 | **2/2**, twice | `SLICE10-STEP1-ERROR-LOG-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_correction_004.py`, whole | 11 | **11/11**, twice | `SLICE10-STEP1-RERUN-CORRECTION-004-MUTATIONS(-REPEAT).txt` |

- **All ran at `73c0c28`,** each run in a clean worktree, on a database built for
  it. The two runs killed the same mutants, by the same tests.
- **Older scripts** that change a file this slice edits are re-run at the
  slice's last code commit, and recorded in step 3's note.

## 6. The evidence round

- **The round made at `73c0c28` failed, and is not this step's evidence.** The
  PostgreSQL gate passed; the suite and the matrix each had 1 failure in 5546:
  `test_slice1_timeline.py::test_a_party_with_no_interactions_gets_an_empty_page`.
- **The cause is in the test, not in the timeline.** It took a person of the
  shared fixtures to have no interaction. This step's tests, which run before it,
  record answers for that person's opportunities, and an answer is on their
  timeline, as intended. The test now makes a person of its own (`8ca0b8b`).
- **We had missed it** because our check before the commit ran the suite in four
  parts, each on its own database. The checks before a commit now include one
  run of the whole suite in one database.
- **The bound run that covers this step** is the one of the slice's last code
  commit, `70f59d0`: 5668 tests, no failure, none skipped; matrix, gate and suite.
  Step 3's note, §6, gives its records.

## 7. Interpretations

Each is ours; none is reviewed.
1. **An invalid or stale opportunity can still be answered.** The answer is an
   outcome, not a decision that the opportunity holds.
2. **A customer sees one answer, `404`, for an opportunity that is unknown,
   someone else's or not yet shared,** so that nothing is learnt by trying ids.
3. **A reason is accepted with any answer,** since the frozen metric names
   acceptance reasons too.
