# K06 — Closure record

**K06 — hard-delete defense**

**Status: K06 is closed at `7f6a83d`, in the test environment only, on the user's word of
2026-12-27 (§0), not by a review.** With the limits of §1. **None of steps 1 to 3 has been
independently reviewed.** A review may reopen any of it.

**K06's own status is not stated here.** It is computed, in `K06_EVIDENCE.md`, by
`db/gate/k06_evidence.py`, and stated nowhere by hand (plan §5, step 3).

**This is not a release authorization.** R-1 stays UNMET.

**Baseline:** Developer Handoff v1.0.3, technical pack v0.2.3, frozen. **No frozen file
and no database schema is changed:** no migration was added.

**Plan:** `docs/gate/K06_PLAN.md`; revision 5 recorded the proposal, revision 6 records
this closure.

---

## 0. On whose authority

- **The plan:** «نعم» ("yes"), 2026-12-27, to the question whether to write a plan for
  K06 and review it, without executing it before the user approves.
- **The execution:** «أوافق على خطة K06 بالتوصيات الثلاث، وعلى بدأ تنفيذ خطواتها الثلاث»
  ("I approve K06's plan with its three recommendations, and the start of its three
  steps"), 2026-12-27.
- **The closure:** proposed at `3fc502d`. Asked «هل توافق على إغلاق K06 عند `7f6a83d`، في
  بيئة الاختبار فقط وبالحدود المذكورة أعلاه؟» ("do you approve closing K06 at `7f6a83d`,
  in the test environment only and with the limits stated above?"), the user answered
  «موافق» ("agreed"), 2026-12-27. The limits stated in that message were: no deployment
  covered, the proof to be made again on the deployed server first; an update is not a
  delete, and a false audit row can still be added; the key of an unreferenced row of two
  other tables can be changed; a connection is judged once, when it opens; tests that
  call a service without HTTP run as the owner; the evidence of Slices 6 to 10 still says
  "K06 UNPROVEN"; no independent review; R-1 unmet; SALE only; not a release
  authorization.
- **We do not read any of these answers as covering** R-1, OQ8-1, Q10-5, a scope beyond
  SALE, a release, a deployment or a pull request.

## 1. The limits carried

1. **The test environment only** (QK-3). Before any deployment, the owner runs
   `provision_app_role.py` on the deployed server, and K06's test is run there. This is a
   condition of deployment, beside R-1's.
2. **One condition of several.** The release gate also asks for all A–H scenarios and all
   the other critical K scenarios.
3. **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`). **G4-5R is open:** SALE only.
4. **An UPDATE is not a delete.** The application may overwrite what its commands may
   change. The audit log keeps the values, and the application cannot change it.
5. **The application can still add a false audit row,** or name another person as the
   actor.
6. **The key of an unreferenced `observations` or `resource_consent_bindings` row can be
   changed** (step 1's note, §2).
7. **A connection is judged once, when it opens** (step 2's note, §2).
8. **The owner and a superuser can still delete,** outside the application.
9. **No operation gives a person a role,** and the application may not. The day one is
   built, the matrix must be decided again (step 2's note, §6).
10. **The evidence of Slices 6 to 10 still says "K06 UNPROVEN".** It is the record of
    earlier trees, when that was true, and is no longer regenerated. The present status is
    `K06_EVIDENCE.md`'s.
11. **The results are ours.** No independent run exists.

## 2. The steps

| Step | Content | Code; bound run | Delivery note | Mutations (own script) |
|---|---|---|---|---|
| 1 | the role, its matrix, K06's test | `9207c4f`; `13fadec` | `K06_STEP1_DELIVERY.md` | 37/37, twice |
| 2 | the guard; the application runs under the role | `a08cfda`, `99e672f`; `ebb7feb` | `K06_STEP2_DELIVERY.md` | 31/31, and the privileges 68/68, each twice |
| 3 | the evidence, and K06's status; this record | `7f6a83d`; `093f5bc` | this record | 16/16, twice |

## 3. The decision this closes: G5-13 (b), point by point

| Point | Held by |
|---|---|
| `DELETE` refused, for each of the six tables | `K06_EVIDENCE.md` §1 |
| `TRUNCATE` refused (42501) | the same |
| `ALTER TABLE … DISABLE TRIGGER` refused (42501) | the same |
| `SET session_replication_role = replica` refused (42501) | the same |
| the full suite passes as `turab_app` | the same, §4: every test that builds the application gives it the limited role's connection. **A test of a service called without HTTP runs as the owner** |

**Two departures from G5-13's proposal,** which left the exact shape to this plan:
- a table added later is **closed** to the application until someone decides, where the
  proposal had default privileges;
- **the PostgreSQL gate still runs as the owner.** It tests the frozen schema and its
  triggers, and does not run the application.

## 4. What step 3 adds

- **`k06_evidence.py`** computes the status from the bound run and the tree. Each of the
  30 refusals and of the 6 administrative deletions is looked for by its full name. One
  that is absent, failed or skipped, and the status is UNPROVEN and the command fails.
  So does a run not bound to this tree, a test that gives the application the owner's
  connection, or a DELETE granted on one of the six.
- **Before record:** `evidence/K06-STEP3-BEFORE.txt`. Without the generator, its tests
  cannot start.
- **The two mutation runs** killed the same mutants by the same number of tests. One line
  differs: three warnings of the test runner in the first, two in the second.
- **The tests now drop a role left by an interrupted run** (step 2's note, §7).
- **EN-02** keeps its text and gains a dated addendum. The authorization matrix has three
  rules for K06 and no longer states a status.

## 5. The evidence

| Evidence | Result | Record |
|---|---|---|
| K06's evidence and status | generated from the bound run; `k06_evidence.py --check` exits 0 | `K06_EVIDENCE.md` (`b41125b`) |
| Suite; the application in it under the role | 5878 passed, 0 failed, 0 errors, 0 skipped; `bound` | `evidence/TEST-RUN-PROVENANCE.txt` (`093f5bc`) |
| PostgreSQL gate | PASS | `evidence/gate-run.txt` (`9ba6af2`) |
| Authorization matrix | 5878/5878 (2516 distinct test functions) | `AUTHORIZATION_EVIDENCE_MATRIX.md` (`76b40a3`) |

**These results are ours.** Nobody else has re-run them.

## 6. What the work corrected

- **The guard's first version** missed a role one `SET ROLE` away from a power it did not
  inherit (`99e672f`; step 2's note, §7).
- **A privilege nobody used:** giving a person a role.
- **Before this work, nothing in the database stopped the application's connection from
  emptying the audit log or going round the delete triggers.** We found no code of ours
  that did either.

## 7. What remains, and whose it is

| Matter | Whose |
|---|---|
| the same proof on a deployed server | a condition of deployment |
| R-1; OQ8-1; Q10-5; a scope beyond SALE; a release | the user's |
