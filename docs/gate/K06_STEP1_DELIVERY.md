# K06 · step 1 — the role, its matrix and K06's test

**Scope, and on whose authority.** Plan §5, step 1, approved by the user on
2026-12-27 with QK-1 to QK-3 as recommended. It is not read as covering R-1,
OQ8-1, a scope beyond SALE, a deployment or a release.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code or re-run PostgreSQL, the suite or the mutations.

**What does not change:**
- **K06 is still UNPROVEN.** This step proves what a limited role is refused. The
  application does not run under that role before step 2, and K06's status is
  written by step 3's generator alone;
- **R-1 UNMET; SALE only; not a release authorization.**

**Commits:**
- `9207c4f`: the code, the tests, the mutation script;
- `13fadec`: the suite's bound run (§5);
- `95121cd`: the before record (§3) and the mutation records (§4);
- `c6a9f49`: the authorization matrix; `cd5c7b7`: the PostgreSQL gate;
  `b2c7e3f`: the evidence of Slices 8 to 10, regenerated from the new run.

---

## 1. What it adds

- **`src/turab/db/app_role.py`:** the one matrix of what the application may do.
- **`db/ops/provision_app_role.py --role turab_app`:** run by the owner after each
  migration. It grants the matrix and takes back everything else, then reads the
  catalog back; any difference, and nothing is kept.
- **K06's test, under that role.** Each of the six tables holds a row, and each of
  five ways to empty it is refused with SQLSTATE 42501, `insufficient_privilege`:

| Way | On each of the six |
|---|---|
| `DELETE` | 42501, also with all six delete triggers disabled by the owner |
| `TRUNCATE … CASCADE` | 42501 |
| `ALTER TABLE … DISABLE TRIGGER`, then `DELETE` | 42501 |
| `SET session_replication_role = replica`, then `DELETE` | 42501 |
| `DROP TABLE … CASCADE` | 42501 |

A trigger's refusal is P0001. None is counted here.

- **The audit log:** no DELETE, UPDATE or TRUNCATE; and no temporary table, so the
  diversion the plan measured (F4) is closed.
- **Fixtures:** `app_database_url` and `app_engine`, beside the owner's `engine`.

## 2. Limits

- **The key of two tables can be changed when nothing refers to the row.** A row
  lock needs UPDATE on a column, and the primary key is the one granted. Measured,
  and pinned by `test_what_a_lock_grant_still_allows`:
  - `ai_proposals`, `match_candidates`: refused by a trigger;
  - `observations`, `resource_consent_bindings`: **accepted** for such a row.

  No other column of the four can be changed, no row can be removed, and none of
  the four is one of K06's six.
- **The owner can still do everything.** That is the deliberate administrative
  procedure of the Handoff Master §9, and `test_the_owner_still_can` keeps it.
- **A role's password is its operator's.** The command reads none.

## 3. The before record

`evidence/K06-STEP1-BEFORE.txt`, at `e6f8369` in isolated worktrees, twice,
identical: **19 failed, 8 passed, 51 errors.** The record says why eight passed.

## 4. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_k06_step1.py`, whole | 37 | **37/37**, twice | `K06-STEP1-MUTATIONS(-REPEAT).txt` |

- **15 give the application one privilege too many,** in the matrix itself, so that
  the command's own check agrees: DELETE and TRUNCATE on each of the six, DELETE
  and UPDATE on the audit log, TRIGGER on `requests`. **22 weaken the command.**
- The two runs killed the same mutants by the same tests. Their texts differ in
  eight lines, by the name of the test database in an error's text.

**Not done here: each UPDATE and DELETE grant removed, one by one.** The plan put it
in this step. Only a request served under the role can miss a privilege, and that
begins in step 2. It is step 2's.

## 5. The evidence round, at `9207c4f`

| Record | Result |
|---|---|
| Suite, one database, one run | **5748 passed**, 0 failed, 0 skipped; `run_binding`: bound |
| Authorization matrix, its own database | regenerated, 5748 |
| PostgreSQL gate | PASS |

## 6. Interpretations

Each is ours; none is reviewed.
1. **PUBLIC's privileges are taken back as well as the role's.** A privilege granted
   to PUBLIC is held by the application.
2. **The command refuses a role with CREATEDB, CREATEROLE, BYPASSRLS or REPLICATION
   too.** The plan named the superuser; §3 of the plan excludes the four.
3. **A privilege it cannot take back is a refusal.** PostgreSQL's REVOKE removes only
   what the revoking role granted; one granted by a third role stays, and the
   command then keeps nothing and says which.

## 7. Found while doing it

- **One of our new tests failed only after the others,** in a whole run: it added one
  to every budget, and another test stores the largest a `bigint` holds. The test
  was corrected before the commit.
