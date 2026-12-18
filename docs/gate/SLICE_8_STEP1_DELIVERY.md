# Slice 8 · step 1 — migration `0009` and the lead workflow service

**Scope, and on whose authority.** Step 1 of `SLICE_8_PLAN.md`'s sequence:
- `0009` applied, exactly as approved;
- the attempts record and the lead's status machine, as a service.

It is authorized by **the delegation of 2026-12-18** (plan revision 12).
- The Delta and `0009` were approved to proceed by the review of `5054bd0`.
- Steps 1 to 5 are authorized by the delegation.

**Status: accepted under the delegation, not independently reviewed.** No
reviewer has read this step, re-run PostgreSQL, the suite or the mutations.
The numbers below are ours, bound to the tree.

**What this step does not contain:**
- no route: the Delta's operations (contact attempts, status, the Call
  Brief, the paged queue) are step 2;
- no conversion (step 3);
- no Direct Interest (step 4).

No application path calls the service yet.

**What does not change (the delegation cannot cover it):**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** `0009`'s triggers are database guards, and none counts
  as K06;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `a903973`: the migration, the service, their tests, the ledger, the two
  mutation scripts; Q-A1; `0008`'s scratch tests pinned to `0008`;
- `91c6186`: the before record, on `a903973`'s tests;
- `ef4d614`: §6.6 completed (each terminal status, the `CONVERTED` request,
  the inventory) and M5 on the target database;
- `a75936a`: the before record re-measured on `ef4d614`'s tests;
- `fb5556a`: the mutation records (§5);
- `fb0536d`, `daed44a`, `2a8b1c3`: the evidence round (§8);
- then this note, plan revision 13 and the hashes.

---

## 1. `0009`, applied

`db/migrations/versions/0009_external_lead_workflow.py`, sha256 `e9d296b2…`.
- **Below its docstring, it is the approved draft byte for byte.** The
  draft is `docs/gate/drafts/0009_external_lead_workflow.DRAFT.py`, sha256
  `8fe94b9f…`, the one the review of `5054bd0` approved.
- **`test_the_approved_draft_is_the_one_reviewed`** holds the draft to that
  sha256.
- **`test_the_migration_executes_the_approved_text`** compares `UPGRADE`,
  `DOWNGRADE`, `LEAD_CODES`, `TRANSITIONS` and the code below the docstring
  with the draft's.

What it adds, as §5A.1 to §5A.3 write it:
- **A, the codes:** a pre-check that no `LEAD_*` code exists, then the eight
  codes (four `LEAD_CONTACT`, four `LEAD_CLOSURE`);
- **B, the attempts record** `external_lead_contact_attempts`:
  - `recorded_at` assigned by the server's clock (M13);
  - `ck_lead_attempt_not_future`;
  - its keys: `RESTRICT` to the lead and to the operator, `NO ACTION` to
    the code;
  - append-only, audited whole on insert;
  - no free text;
  - indexed by (lead, time);
- **C, the transition trigger:**
  - the 27 pairs;
  - `CONSENTED` needs a party;
  - a `LEAD_CLOSURE` reason on `DECLINED`/`CLOSED` and only there;
  - a terminal lead's workflow columns frozen, a link only becoming NULL;
- **the downgrade,** refused while an attempt exists or a lead carries a
  `LEAD_*` reason.

**The ledger** (`db/gate/migration_deltas.py`):
- **21 objects** declared for `0009`: 7 columns, 5 constraints, 3
  functions, 2 indexes, 4 triggers. Each has its digest, a reason and its
  proving tests.
- **`test_head_is_the_baseline_plus_exactly_the_declared_deltas`** holds
  head to the frozen baseline plus exactly these.
- **The count test** in `test_migrations.py` now derives the new tables
  and the foreign keys from the ledger's kinds.

## 2. The service

`src/turab/services/lead_workflow.py`, sha256 `437901fc…`. Two commands, each
in the caller's transaction, every refusal raised before any write:
- **`record_contact_attempt`** (Delta §3.1):
  - locks the lead `FOR UPDATE`;
  - refuses a terminal lead (`EXTERNAL_LEAD_TERMINAL`);
  - refuses a channel outside the five, an outcome outside the four
    `LEAD_CONTACT` codes, or a future `occurred_at` by the server's clock
    (`VALIDATION_FAILED`);
  - writes the attempt;
  - derives the status (§5A.1's first table: from `DISCOVERED`,
    `CONTACT_ATTEMPTED`, `UNREACHABLE` only);
  - keeps the latest `last_contact_at` (`GREATEST`).
- **`change_lead_status`** (Delta §3.2):
  - checks its inputs;
  - makes §5A.1's second table's 18 moves (`EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED`
    otherwise); `CONVERTED` is never set here;
  - for a closure: a `LEAD_CLOSURE` code;
  - for `CONSENTED`: the grant read `FOR SHARE` (F8-13), then `GRANTED`,
    `revoked_at` NULL, scope `ASSISTED_ENTRY`, the same party
    (`CONSENT_NOT_CURRENT` otherwise). `CONSENTED` records that a current
    grant was seen; it authorizes nothing later.

**Where each rule lives:**
- The service enforces the whole table.
- `0009`'s trigger is the backstop for the pairs, the party and the
  reasons.
- Only the service derives a status and checks the grant under its lock.

## 3. The tests

| File | Tests | What |
|---|---|---|
| `tests/test_migration_0009_external_lead_workflow.py` | 126 | `0009` by SQL and through Alembic |
| `tests/test_slice8_step1.py` | 111 | the service |

**Against plan §6.6, item by item:**

| §6.6 | Test |
|---|---|
| the applied text = the approved text | `test_the_migration_executes_the_approved_text`, `test_the_approved_draft_is_the_one_reviewed` |
| through Alembic: upgrade, downgrade refused with data, run without | `test_the_upgrade_refuses_if_a_lead_code_already_exists`; `test_the_downgrade_is_refused_with_data_and_runs_without`. The downgrade is refused once for an attempt, then for a lead closed with a `LEAD_*` reason and no attempt: each of the pre-check's two counts |
| the clock (M13) | `test_b_recorded_at_is_the_servers_clock_whatever_is_supplied`; `test_b_a_future_occurrence_is_refused_whatever_recorded_at_says` (none, 2099) |
| a `CONVERTED` lead: target, request, party | `test_qb1_a_converted_leads_target_cannot_become_null`, `…_request_cannot_be_deleted` (`prevent_core_delete`), `…_party_cannot_be_deleted` (`requests_party_id_fkey`) |
| M8's whole matrix | `test_c_the_trigger_allows_exactly_the_decided_transitions`: 90 pairs, 27 allowed |
| each guard of M9, M10, a mutation of each killed | parts B and C; §5 |
| Q-A1 | `test_slice3_sources.py`'s queue test writes its `DECLINED` row with `LEAD_DUPLICATE` |
| Q-B1 (a), each terminal status | `DECLINED`, `CLOSED`: the party's deletion accepted, `raw_payload` and `raw_text` kept. **`CLOSED` measured for the first time: accepted, as expected.** `CONVERTED`: refused. Re-pointing the party refused for each of the three |
| a NULL written by hand | `test_c_a_terminal_leads_party_may_become_null`, for each terminal status. **For `CONVERTED`, measured for the first time: it passes the guard,** as Q-B1 (a) declares |
| no service path writes a NULL party | `test_no_service_statement_writes_a_null_party_to_a_lead`, an inventory of every statement of `src/` writing `external_leads` (G7-19 (ii)): the capture's `INSERT`, and the two `UPDATE`s of `lead_workflow.py`. The attempt's names no `party_id`; the command's keeps it (`COALESCE`) |
| M5 on the target database | §6 |

**The races** (§6.2a's discipline, on step 1's two locks):
- **`test_a_revocation_waits_for_the_consented_command_that_read_the_grant`**
  (F8-13, M4): a revoking `UPDATE` from another transaction times out while
  the `CONSENTED` command is open, then passes.
- **`test_two_attempts_at_once_derive_from_the_committed_status`:** a
  second attempt waits on the lead's `FOR UPDATE` and derives from the
  status the first committed. Without the lock it would derive from
  `DISCOVERED`, and the trigger would refuse it.

**Two existing test files changed, each for a stated reason:**
- **`test_slice3_sources.py` (Q-A1):** the `DECLINED` row now carries its
  reason; the guard is unchanged.
- **`test_migration_0008_communication_records.py`:** its scratch database
  was built to head and assumed head was `0008`. Head is now `0009`, which
  made five of its tests fail on the first full run. The fixture now brings
  the scratch database down to `0008`, and each `upgrade head` names
  `0008`. What the tests measure is unchanged: `0009` is not theirs to
  measure.

## 4. The before record

`evidence/SLICE8-STEP1-BEFORE.txt`, at the base `26ac905`, in an isolated
worktree, with the test files of `ef4d614`. Two measurements:

| Measurement | Result | Why |
|---|---|---|
| 1. the base as it is | 218 failed, 19 passed | fixtures that write a `LEAD_*` reason fail on its key before their assertion |
| 2. the base + the eight codes as rows only (a worktree-only migration; no table, no trigger, no guard) | **200 failed, 37 passed** | **the record:** every failure is a missing guard (74), table or index (11), catalogue (1), file (2), version (1) or the missing module (111) |

- **This follows the review of P2,** which asked for a before record with
  a valid setup.
- **The 37 passes are what stays accepted at the base too:**
  - the 27 allowed pairs;
  - a NULL party for each terminal status;
  - the closed leads' party deletion;
  - the frozen schema's own `CONVERTED` protections;
  - two pure checks.
- **An earlier measurement,** on `a903973`'s files, gave the same result
  for each of the 227 ids common to both versions.

## 5. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_0009.py` (`0009` against its test file) | 42 | **42/42** | `SLICE8-STEP1-0009-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_slice8_step1.py` (the service against its tests) | 29 | **29/29** | `SLICE8-STEP1-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0008.py`, re-run: its test file changed | 77 | **77/77** | `SLICE8-STEP1-0008-RERUN-MUTATIONS(-REPEAT).txt` |

- **Each pair** ran at `a75936a`, a clean tree, twice. Each run of each pair killed every mutant.
- **The two runs of each are identical,** compared two ways:
  - **the outcomes, in order:** each mutant's header, its counts, its
    FAILED names, and the survivors line;
  - **the text, as a multiset,** after normalizing what varies between
    runs: times, `datetime` values, durations, UUIDs, and the key values a
    foreign-key message shows.
- **The first trial**
  (`SLICE8-STEP1-0009-MUTATIONS-FIRST-RUN.txt`,
  `SLICE8-STEP1-MUTATIONS-FIRST-RUN.txt`) ran on the files of `a903973`,
  before §6.6's additions. Nothing survived.

**What writing the mutations found, each fixed in a test before the first
trial:**
1. **The matrix oracle.** Both the migration's matrix and the service's
   table took the allowed set from the module under test. A mutant that
   adds or drops a pair would then change the test's expectation with it.
   Both oracles are now written out from §5A.1 in the test files (27 pairs;
   18 moves), and the service test also asserts that the module's table
   equals the oracle.
2. **`DECLINED → CLOSED`.** The matrix test changed a terminal lead's
   reason, so the frozen-columns rule refused the pair before the pair rule
   could. A mutant opening that way out (C4) would have survived. A
   terminal lead now keeps its reason in the matrix, and the refusal
   expected is the pair rule's own message.
3. **The downgrade's second count** (a lead with a `LEAD_*` reason) had no
   test. It has one now (G2, G3).
4. **The index,** a converted lead's request, and a closed `PROPERTY`
   lead's property had no test (B15, B16, C15, C16). Each has one now.
5. **A grant `REVOKED` with `revoked_at` NULL** is allowed by the frozen
   schema (one `CHECK` on the date only). Without that case, the status
   check (S24) would have survived. It is a case now.
6. **The lead's `FOR UPDATE`** had no test (S12). The two-attempts race is
   its test.

**Not mutated, each with its reason** (in the scripts' docstrings):
- **the trigger's timing, BEFORE → AFTER UPDATE:** the function only raises
  or returns NEW unchanged, so it refuses the same writes;
- **either half of the outcome check:** the four keys of `OUTCOME_STATUS`
  are the four `LEAD_CONTACT` codes;
- **the moment of the input checks:** nothing is written between them and
  the lock.

## 6. M5 on the target database

`evidence/SLICE8-STEP1-M5-TARGET.py` / `.txt` (plan §6.5: "M5 repeated on the
target database, its counts recorded").
- **There is no deployed database (R-1).** The target measured is a
  development database built by the base's own `reset_db.sh --fixtures`
  (at `0008`).
- **Before:**
  - no lead;
  - no workflow column set;
  - no interest;
  - no `LEAD_*` code;
  - no attempts table.
- **Then `alembic upgrade head` runs `0008 → 0009`, exit 0.**
- **After:** eight codes, the table.
- **Twice, identical.**

## 7. The full suite

**The first full run, with `0009` applied, had 5 failures:** `0008`'s
scratch tests, as §3 says. After the fix, the suite passes whole: **3905 of
3905**, in the matrix run and in the bound run (§8).

## 8. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **3905/3905** (1910 distinct test functions) | `fb0536d` |
| PostgreSQL gate | **PASS** | `daed44a` |
| Suite (`record_test_run.py`) | tests=3905, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `2a8b1c3` |

**Local equal to remote** after the last push.
