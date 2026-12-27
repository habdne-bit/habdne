# K06 — The application cannot hard-delete protected history
## Implementation plan — **revision 6**

**Status: APPROVED by the user on 2026-12-27, with QK-1 to QK-3 settled as
recommended (§9), and its three steps ordered:** «أوافق على خطة K06 بالتوصيات
الثلاث، وعلى بدأ تنفيذ خطواتها الثلاث» ("I approve the K06 plan with the three
recommendations, and starting its three steps"). The approval covers neither R-1,
OQ8-1, a scope beyond SALE, a deployment, a release nor a pull request. The user asked for this plan and its
review on 2026-12-27: to «هل تريد أن أكتب خطة لمعالجة K06 وأراجعها، دون تنفيذها قبل
موافقتك عليها؟» ("do you want me to write a plan to remedy K06 and review it,
without executing it before you approve it?") the answer was «نعم» ("yes"). It is
written and reviewed by us (§8); **nothing here is independently reviewed.**

**Standing conditions, unchanged:** K06 UNPROVEN until §5's test passes; R-1 UNMET
(no real event, no deployment, no secret); OQ8-1 open; SALE only; **not a release
authorization.**

| Rev | Commit | What changed |
|---|---|---|
| 1 | `57e829d` | the plan, its measurements, our own review (§8) |
| 2 | `cc7e6e1` | the user's approval; QK-1 to QK-3 settled as recommended. No design change |
| 3 | `033f3cf` | step 1 delivered (`K06_STEP1_DELIVERY.md`). The removal of each UPDATE and DELETE grant, one by one, moves from step 1 to step 2, where a request is first served under the role |
| 4 | `5182656` | step 2 delivered (`K06_STEP2_DELIVERY.md`). INSERT on 41 tables, not 42: nothing in the application gives a role. The guard judges every role the connection can become, and its fourth condition also covers TRUNCATE, TRIGGER and UPDATE of one column of `audit_log` |
| 5 | `be008e7` | step 3 delivered: K06's status is computed (`K06_EVIDENCE.md`). Closure proposed to the user (`K06_CLOSURE.md`), not decided |
| 6 | (named by the next commit) | K06 closed at `7f6a83d` on the user's word of 2026-12-27, in the test environment only, with its limits (`K06_CLOSURE.md` §0, §1) |

---

## 0. The short version

- **The gap is real, and now measured.** Today's database role gets past the
  delete guards of all six protected tables, in each of the four ways tried. An
  ordinary DELETE also empties the audit log.
- **The remedy is a second role, `turab_app`,** which owns nothing and holds only
  what the application uses. It was refused on every one of those attempts.
- **A limited role alone is not enough.** With it, seven audited changes left no
  row in the audit log, by way of a temporary table. The plan closes that too.
- **It is feasible at once.** With the application under that role, 5665 of the
  suite's 5668 tests pass; the other three fail because of our probe, not the
  application.
- **The application refuses to run under a privileged role,** so the remedy cannot
  be lost by a wrong connection setting.
- **Three steps, no migration, no change to the API or the frozen package.**

## 1. Sources

| What | Where |
|---|---|
| K06: "Application role cannot hard-delete protected REQUEST/PROPERTY/OFFER/CLAIM/RESOLUTION/OPPORTUNITY history." | `RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`, K06 |
| "all critical K scenarios pass" before the Core Release Gate | the same, Release Gate |
| "Application role has no ordinary hard-delete capability on core market history." | `API_CONTRACTS_v0.2.md` §8 |
| State closure rather than deletion; technical tables may cascade where no market provenance is erased | ADR-10 |
| No hard delete except by a deliberate, reviewed administrative procedure | Handoff Master v1.0.3, line 395 |
| «application DB role بلا DELETE على core entities، أو triggers/RESTRICT + soft closure» | `REFERENCE_Architecture_Review_v0.1.md`, line 511 (history, not authority) |
| The remedy is its own step, mandatory before any release gate; "Only that test may report K06 PASS"; its shape is left to this plan | Slice 5 plan, G5-13 (b)(ii); EN-02 |
| "The right to modify or destroy an object is inherent in being the object's owner, and cannot be granted or revoked in itself." | PostgreSQL 16, §5.7 *Privileges* |
| `TRUNCATE` "will not fire any ON DELETE triggers that might exist for the tables" | the same, *TRUNCATE*, Notes |
| "Only superusers and users with the appropriate SET privilege can change this setting." | the same, *Client Connection Defaults*, `session_replication_role` |
| Row locks (`FOR UPDATE`, `FOR SHARE`, …) require "UPDATE privilege as well (for at least one column of each table so selected)" | the same, *SELECT* |
| PUBLIC holds, by default, "CONNECT and TEMPORARY (create temporary tables) privileges for databases" | the same, §5.7 |

## 2. What was measured

`evidence/K06-PLAN-MEASUREMENTS.txt`; its probes stand beside it.

| # | Fact | Consequence |
|---|---|---|
| **F1** | Today's role is a superuser. On each of the six tables: DELETE is refused by the trigger, while DISABLE TRIGGER, `session_replication_role = replica` then DELETE, TRUNCATE CASCADE and DROP CASCADE are all accepted (24 of 24) | EN-02's reasoning is confirmed. The triggers stop carelessness, not a caller who can write SQL |
| **F2** | An ordinary DELETE or UPDATE of `audit_log` is accepted today; no trigger guards it | the record of who changed what is weaker than the history it describes |
| **F3** | A role with §3's matrix is refused all 30 attempts, each with SQLSTATE 42501, and both on `audit_log` | the remedy works at the privilege level, before any trigger |
| **F4** | That role can create a temporary table named `audit_log`. PostgreSQL finds it first, so the audit trigger writes there: 7 audited changes, 0 rows in the real log. With TEMPORARY revoked, the table is refused | TEMPORARY must be revoked from PUBLIC. G5-13's proposal did not name it |
| **F5** | Granting UPDATE only where an UPDATE statement exists fails 457 tests: the application locks rows it never changes | four tables need UPDATE on one column, for the lock alone |
| **F6** | With the final matrix 5665 of 5668 tests pass. The three others record the statements of the owner's engine, which no longer serves the request | the application needs nothing more on any path the suite drives through HTTP |
| **F7** | If the test arrangement runs under the limited role too, 1550 tests fail | the suite keeps two engines |
| **F8** | A role that is not a superuser built and migrated the whole database | the owner need not be a superuser either |
| **F9** | `audit_row_change()` finds `audit_log` today only because the role and the schema are both named `turab`. The application sets its path in `audited_transaction`, so its requests pass | no design may rest on the path of the role's name |
| **F10** | No foreign key cascades a delete into one of the six tables. One role check on a new connection takes about 0.1 ms | a DELETE elsewhere cannot reach them; the check costs nothing noticeable |

## 3. The privileges of `turab_app`

`LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOREPLICATION`, a member
of no role, owner of nothing.

| Privilege | On |
|---|---|
| USAGE | schema `turab`; the sequence of `audit_log` |
| SELECT | every table and view of `turab` |
| INSERT | the 41 tables the application or a trigger inserts into *(42 until revision 4: `user_account_roles` removed)* |
| UPDATE | the 22 tables it updates; `claims` because the verification trigger updates it |
| UPDATE of the primary key column only, for row locks | `ai_proposals`, `match_candidates`, `observations`, `resource_consent_bindings` |
| DELETE | `idempotency_records` alone, whose expired keys the application removes |
| **None** | TRUNCATE, REFERENCES, TRIGGER, CREATE, TEMPORARY anywhere; anything in `public`, `alembic_version` included; DELETE on the six tables and on `audit_log` |

The lists are those of the probe, run 3. On the four lock tables, a trigger
refuses the change itself where one exists; §7 names what remains.

**No default privileges, a departure from G5-13's proposal.** There, tables added
later were to be covered automatically. Here a new table is closed to the
application until the matrix names it, and a test fails until someone decides.

## 4. Design

**One matrix, in code: `src/turab/db/app_role.py`.**

```python
PROTECTED: tuple[str, ...]            # the six tables of K06
SELECT_ONLY, INSERT, UPDATE, DELETE: frozenset[str]
LOCK_ONLY: Mapping[str, str]          # table -> its primary key column
class PrivilegedRoleRefused(RuntimeError)
def grant_statements(role: str) -> list[str]
def privileged_reasons(cursor) -> list[str]   # [] means acceptable
def guard(engine: Engine) -> Engine           # idempotent
```

**One command: `db/ops/provision_app_role.py --role turab_app`.** The owner runs it
after every `alembic upgrade head`. In one transaction it revokes everything the
role holds in the database, revokes TEMPORARY from PUBLIC, grants the matrix, then
reads the catalog back and compares. It refuses a role that is missing, a
superuser, an owner or a member of another role, and a table that the matrix does
not name. **It creates no role and reads no password:** those belong to whoever
runs the server.

**One guard, on every new connection of the application.** `create_app_engine` and
`create_app` both attach it. It refuses, before the first statement of any request,
a role that:
1. is a superuser, or can become one *(revision 4: every role it can become is judged
   by all five)*;
2. owns anything in `turab`, or is a member of a role that does;
3. holds DELETE, TRUNCATE or TRIGGER on one of the six tables;
4. holds DELETE, UPDATE (of any column), TRUNCATE or TRIGGER on `audit_log`;
5. can create temporary tables, or objects in `turab`.

The error names the reasons, never the connection's address, user or password.
`/ready` then answers 503. There is no switch to turn it off (QK-1).

**Two connections, one variable.** `TURAB_DATABASE_URL` stays the only setting
(`db/migrations/env.py` says why). A migration process is given the owner's; the
application's process is given `turab_app`'s, and never the owner's.

**The tests.** `engine` stays the owner's, built with SQLAlchemy's `create_engine`,
for arrangement and for the schema's own tests. A new fixture, `app_engine`, serves
every `create_app(...)`: 69 lines in 55 files name it explicitly. A line
that is missed fails by itself, because the guard refuses the owner's engine.

## 5. Steps and acceptance

Each step: tests first and seen to fail; the before record twice; mutations
twice; matrix, gate and a bound suite; a delivery note; a plan revision.

### Step 1 — the role, its matrix and K06's test

**Files:** create `src/turab/db/app_role.py`, `db/ops/provision_app_role.py`,
`tests/test_k06_application_role.py`, `db/dev/mutate_k06_step1.py`; modify
`tests/conftest.py` (`app_database_url`, `app_engine`).

- [x] Write the tests and see them fail:
  - `test_k06_a_protected_table_cannot_be_emptied[table-way]`: 6 tables × DELETE,
    TRUNCATE CASCADE, DISABLE TRIGGER, `session_replication_role`, DROP. Each on a
    table that holds a row, each `sqlstate == "42501"`, and the row count unchanged.
  - `test_k06_the_refusal_is_the_privilege_not_the_trigger`: with the six delete
    triggers disabled by the owner, DELETE is still 42501.
  - `test_the_owner_still_can`: the owner disables a trigger and deletes, rolled
    back. Without it, the refusals could come from a broken setup.
  - `test_the_guards_cannot_be_replaced`: CREATE OR REPLACE of
    `prevent_core_delete`, CREATE TRIGGER, `SET ROLE` to the owner, CREATE in
    `turab` and `public`: all 42501.
  - `test_the_audit_log_cannot_be_rewritten_or_diverted`: DELETE and UPDATE 42501;
    CREATE TEMP TABLE 42501; an audited change adds its row to the real log.
  - `test_the_catalog_equals_the_matrix`: every table and column privilege read
    from `pg_class.relacl` and `pg_attribute.attacl`, both directions.
  - `test_every_table_is_decided`: the tables of `turab` equal the matrix's names;
    a table created by the test makes the command refuse.
  - `test_provisioning_twice_changes_nothing`, and `..._removes_an_extra_grant`.
  - `test_provisioning_refuses[missing | superuser | owner | member]`.
  - `test_no_cascade_reaches_a_protected_table`, from `pg_constraint`.
- [x] Implement. **Accepted when** the tests pass; these mutants are killed: DELETE
  or TRUNCATE granted on each of the six; TEMPORARY left; each refusal of the
  command removed; and, one by one, **each UPDATE and DELETE grant removed**, killed
  by an existing test of the operation that needs it. A grant whose removal nothing
  notices is taken out of the matrix. *(The removals, one by one: step 2,
  revision 3.)*

### Step 2 — the application runs under it, and under nothing stronger

**Files:** modify `src/turab/db/session.py`, `src/turab/app.py`,
`db/dev/reset_db.sh`, `db/dev/run_freshness_pass.py`, the 55 test files; create
`tests/test_k06_guard.py`, `db/dev/mutate_k06_step2.py`.

- [x] Write the tests and see them fail:
  - `test_the_application_refuses[reason]`: one role per condition of §4, each
    refused for its own reason; no request reaches a handler; nothing written.
  - `test_a_role_is_judged_by_who_connected`: a superuser after
    `SET ROLE turab_app` is refused.
  - `test_a_refusal_names_no_connection_detail`: neither host, database, user nor
    password in the error, the log or the body; `/ready` is 503.
  - `test_every_entry_point_is_guarded`: `create_app`, both recovery commands of
    `db/ops`, and the freshness pass.
  - `test_the_operator_commands_work_under_the_limited_role`.
- [x] Implement; move the 69 lines to `app_engine`; make the three tests of F6
  listen to it. `reset_db.sh` provisions the role for development, after refusing,
  as now, a name that looks like production. `count_webhook_events.py` keeps the
  operator's own connection: it opens read-only transactions only.
- [x] **Accepted when** every one of today's 5668 test ids is still present and
  passes, with no skip; the guard's five conditions are each a killed mutant; and
  the whole suite passes in one database, in one run, bound to its commit.

### Step 3 — the evidence, and K06's status

**Files:** create `db/gate/k06_evidence.py`, `docs/gate/K06_EVIDENCE.md`,
`docs/gate/K06_CLOSURE.md`; modify `ENVIRONMENT_NOTES.md` (EN-02),
`db/gate/authorization_evidence.py`, `README.md`.

- [x] `k06_evidence.py` reads the bound run and fails if one of step 1's K06 tests
  is absent, skipped or failed. **K06's status is written there and nowhere by
  hand.** EN-02 keeps its text and gains a dated addendum.
- [x] The closure documents of Slices 5 to 10 are not rewritten: they were true
  when written. The README names K06's current status and points to the evidence.
- [x] **Accepted when** `--check` passes, and fails on a report with one K06 test
  removed. The closure is then proposed to the user, not decided.

## 6. What K06's PASS would and would not say

**It would say:** in the test environment, the role the application connects with
cannot hard-delete a row of the six tables, by any of the ways tested, and the
application starts under no stronger role.

**It would not say:**
- that a deployment is configured so. None exists. Running the command and K06's
  test against the deployed server becomes a condition of deployment, beside R-1's;
- that a release is authorized. K06 is one of several conditions.

## 7. Risks and limits

| Risk or limit | Answer |
|---|---|
| **UPDATE stays.** The role may overwrite what its commands may change, in a protected row too | K06 is about hard deletes. An overwrite leaves its before and after in the audit log, which the role can no longer erase |
| The role can still insert a false audit row, or claim another actor, since the actor is a session setting | not closed here; it would need the audit function to run with its owner's rights, a schema change |
| On the lock tables, UPDATE of the primary key is granted | `ai_proposals` and `match_candidates` refuse it by trigger; for a referenced `observations` or binding row, the foreign key does. An unreferenced one could be renumbered. Step 1 measures each and records it |
| The owner and a superuser can still delete | intended: "a deliberate, reviewed administrative procedure" |
| Provisioning is forgotten after a migration | the new table is refused at once, loudly; nothing is opened silently |
| Tests that call a service directly use the owner's engine | the HTTP tests cover the same services under the limited role; the evidence says so |
| A connection pooler that hides who connected | none is used; the guard reads the server's answer, so it judges the pooler's role |

## 8. Our own review

| # | The obvious design | Why not | Settled as |
|---|---|---|---|
| 1 | one role, no longer a superuser, still the owner | an owner can disable its triggers and drop its tables (§1) | two roles |
| 2 | add TRUNCATE triggers to the six tables | the owner drops them; and the frozen schema would change | privileges, not more triggers |
| 3 | G5-13's shape as written | it leaves F4 open and opens later tables by default | TEMPORARY revoked; no default privileges |
| 4 | table-wide UPDATE for locks | more than a lock needs | one column (F5) |
| 5 | grants in a migration `0013` | roles belong to the server, not to one database: the migration would fail where the role is absent, and could not repair a later drift | a command that can be run again (QK-2) |
| 6 | prove K06 in tests only | a deployment could still connect as the owner, and every test would stay green | the guard |
| 7 | check once, when the application starts | the database may be down then, and later connections would go unchecked | each new connection |
| 8 | swap the engine inside `create_app` for tests, as our probe did | a test would not show which role it runs under | an explicit fixture |
| 9 | the role's own `search_path` | the application does not need it (F9), and it would hide a write made outside the audited path | not set |
| 10 | PASS once the refusals pass | a role refused everything also passes them; hence G5-13's second half | the full suite under the role, and `test_the_owner_still_can` |

**Coverage.** Each of the six tables of K06, and each of the five points of G5-13
(b), has a named test in step 1 or step 2.

## 9. Reserved for the user

**QK-1 to QK-3: settled as recommended, 2026-12-27.**

- **QK-1. Should the guard have an off switch, for emergencies?** *Recommended:*
  none. Emergency work is done with the owner's connection and `psql`, not through
  the application. *Alternative:* a variable that turns it off and logs each use.
- **QK-2. Where do the privileges live?** *Recommended:* the command of §4, run
  after each migration. *Alternative:* migration `0013`, with the role a
  precondition of every database.
- **QK-3. What may K06's status say once step 3 passes?** *Recommended:* "PASS in
  the test environment", with a deployment's own run as a separate condition.
  *Alternative:* UNPROVEN until a deployment exists.
