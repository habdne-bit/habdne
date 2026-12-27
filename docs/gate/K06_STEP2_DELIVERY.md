# K06 · step 2 — the application runs under the limited role, or not at all

**Scope, and on whose authority.** Plan §5, step 2, approved by the user on
2026-12-27 with QK-1 to QK-3 as recommended. It is not read as covering R-1,
OQ8-1, a scope beyond SALE, a deployment or a release.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code or re-run PostgreSQL, the suite or the mutations.

**What does not change:**
- **K06's status is still UNPROVEN here.** Step 3's generator alone computes it;
- **R-1 UNMET; SALE only; not a release authorization.**

**Commits:**
- `a08cfda` and `99e672f`: the code, the tests, the mutation scripts;
- `ebb7feb`: the suite's bound run (§5);
- `e381b4e`: the before record (§3) and the mutation records (§4);
- `2177891`: the authorization matrix; `8e39924`: the PostgreSQL gate; `84296dd`: the evidence of
  Slices 8 to 10, regenerated from the new run.

---

## 1. What it adds

- **The guard.** Each new database connection of the application is judged before its
  first statement, for every role it is or can become by `SET ROLE`. It is refused if
  one of them:
  1. is a superuser;
  2. owns anything in `turab`;
  3. holds DELETE, TRUNCATE or TRIGGER on one of the six tables;
  4. can change, delete or empty the audit log, or put a trigger on it;
  5. can create a temporary table, or an object in `turab`.

  `/ready` then answers 503. The error gives the reason, never the address, user or
  password. **Nothing turns the guard off** (QK-1).
- **Where it stands:** `create_app_engine`, and `create_app` for an engine built
  elsewhere. So the service, `backfill_message_interactions.py`,
  `recover_webhook_events.py` and the freshness pass are all judged.
- **The suite's application runs as `turab_app`:** 69 places in 55 test files name
  `app_engine`. The owner's engine arranges the data and serves the schema's own tests.
- **`reset_db.sh`** creates and provisions `turab_app` for development.
- **Operators:** `MIGRATION_POLICY.md` §5 and the README say which address goes where.

## 2. Limits

- **A connection is judged once, when it opens.** A power given to the role afterwards
  is seen by the next new connection, not by one already open.
- **The guard judges the five powers above, not the whole matrix.** A DELETE granted by
  hand on another table is found by the provisioning command, not by the guard.
- **A test that calls a service without HTTP still runs as the owner.** The same
  services are called over HTTP under the limited role.
- **`count_webhook_events.py` keeps its operator's own connection,** as the plan says.
  It only counts, in a read-only transaction.

## 3. The before record

`evidence/K06-STEP2-BEFORE.txt`, at `9ee70ef` in isolated worktrees, twice, identical:
**53 failed, 91 passed.** The record says why 91 passed.

## 4. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_k06_step2.py`, whole | 31 | **31/31**, twice | `K06-STEP2-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_k06_grants.py`, whole | 68 | **68/68**, twice | `K06-STEP2-GRANT-REMOVALS(-REPEAT).txt` |

- **The guard, 31:** each of the five conditions, each privilege it names, which roles
  it judges, where it is attached, and what the refusal says.
- **The privileges, 68: every one but SELECT and the sequence's USAGE is taken away,
  one by one, and a test of an operation that needs it fails.** This is what the plan
  asked of UPDATE and DELETE; the row locks and the INSERTs are added.
- **How each test was found:** a listener recorded, over the whole suite, which test's
  statements use which privilege under the role.

## 5. The evidence round, at `99e672f`

| Record | Result |
|---|---|
| Suite, one database, one run | **5818 passed**, 0 failed, 0 skipped; `run_binding`: bound |
| Test ids of the plan's base run (`737eb97`) | all 5668 are present and pass but one, whose name holds the hour of the run (`test_a_bad_confirmation_time…[<time>-in the future]`): the same test passes under a new name |
| Authorization matrix, its own database | regenerated, 5818 |
| PostgreSQL gate | PASS |

## 6. Interpretations

Each is ours; none is reviewed.
1. **INSERT on `user_account_roles` is no longer granted** (the plan's 42 tables are
   41). No route and no command gives a role; the function that would has no caller.
   The plan's rule: "A grant whose removal nothing notices is taken out". **If an
   operation for giving roles is built, this must be decided again.**
2. **The fourth condition is wider than the plan's** ("DELETE or UPDATE on
   `audit_log`"): TRUNCATE, TRIGGER, and UPDATE of a single column rewrite it too.
3. **The plan's `test_every_entry_point_is_guarded` is several tests:** the two
   commands and the freshness pass, `create_app` with and without an engine, and a
   search that finds no other way to open the database under `src/`.

## 7. Found while doing it

- **The guard's first version missed a role one `SET ROLE` away from a power it did not
  inherit:** a member of a superuser that owns nothing, or of a role that may delete.
  Found by us while writing this note's limits, shown by three failing tests, corrected
  in `99e672f`. The provisioning command already refused any membership.
- **Five privileges had no test under the limited role.** `test_k06_privileges.py` uses
  them over HTTP: a consent revoked, a second main phone (two privileges), a first login,
  an expired key replaced.
- **The one failure of the first whole run** was a house rule on the shape of mutation
  scripts, broken by a new one, and corrected before the first commit.
- **The guard's mutation runs were made again.** We stopped a first round to correct the
  guard, and it left two of our test roles on the server. In the second round those tests
  stopped at "role already exists", so most of the guard's mutants looked like survivors.
  That output is discarded; the roles were dropped, and both runs repeated whole at
  `99e672f`. Step 3 makes the tests drop such a role themselves.
