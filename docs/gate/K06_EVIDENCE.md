# K06 — hard-delete defense: evidence and status

**Generated** by `db/gate/k06_evidence.py` from `docs/gate/evidence/junit-run.xml`. **Do not edit.** K06's status is written here and nowhere by hand.

> K06: "Application role cannot hard-delete protected REQUEST/PROPERTY/OFFER/CLAIM/RESOLUTION/OPPORTUNITY history." (`RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`)

> **K06: PASS in the test environment.** **No deployment is covered. Not a release authorization. R-1 is UNMET. SALE only.** Its limits are §5.

- The JUnit run is recorded at commit `fc76fc86253479dd182ac3266110cf97276316e1`, source fingerprint `287ebb519ac74b7826fe93e24074dec9ecaa2ba5f179b2e990b938abdc377e95`, report sha256 `07f9ca2ccf9d1f057613f27f0226e53a1c92942b01d265b81be1a12f2fbd9757` (`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`, which names the server too).
- Counted in the report: 5991 test cases, 0 failures, 0 errors, 0 skipped.
- Binding (`db/gate/run_binding.py`): the report's digest and counts are the recorded ones, and the current tree's source fingerprint is the run's and the gate run's.
- Tests are named `module::name`.

## 1. K06's test (G5-13 (b))

Run as `turab_app`: `test_k06_application_role::test_k06_a_protected_table_cannot_be_emptied`. Each table holds a row. *Refused* is SQLSTATE 42501, `insufficient_privilege`, and the row still there. A trigger's refusal is P0001 and is not counted.

| K06's word | Table | `DELETE` | `TRUNCATE … CASCADE` | `DISABLE TRIGGER`, then `DELETE` | `session_replication_role = replica`, then `DELETE` | `DROP TABLE … CASCADE` | The owner still can |
|---|---|---|---|---|---|---|---|
| REQUEST | `requests` | refused | refused | refused | refused | refused | yes |
| PROPERTY | `properties` | refused | refused | refused | refused | refused | yes |
| OFFER | `property_offers` | refused | refused | refused | refused | refused | yes |
| CLAIM | `claims` | refused | refused | refused | refused | refused | yes |
| RESOLUTION | `resolved_values` | refused | refused | refused | refused | refused | yes |
| OPPORTUNITY | `opportunities` | refused | refused | refused | refused | refused | yes |

## 2. Around it

| Shown | Test | Status |
|---|---|---|
| The refusal is the privilege's (42501), not a trigger's: the same with all six delete triggers disabled | `test_k06_application_role::test_k06_the_refusal_is_the_privilege_not_the_trigger` | PASS |
| No guard can be replaced or dropped, and no table, trigger or schema created | `test_k06_application_role::test_the_guards_cannot_be_replaced` | PASS |
| The role cannot become the owner | `test_k06_application_role::test_the_role_cannot_become_the_owner` | PASS |
| No foreign key reaches one of the six from a table where DELETE is granted | `test_k06_application_role::test_no_cascade_reaches_a_protected_table` | PASS |
| The audit log cannot be deleted, changed or emptied, nor diverted to a temporary table | `test_k06_application_role::test_the_audit_log_cannot_be_rewritten` | PASS |
| The audit log cannot be deleted, changed or emptied, nor diverted to a temporary table | `test_k06_application_role::test_the_audit_log_cannot_be_diverted` | PASS |
| The role holds the decided privileges and no other, and every table is decided | `test_k06_application_role::test_the_catalog_equals_the_matrix` | PASS |
| The role holds the decided privileges and no other, and every table is decided | `test_k06_application_role::test_every_table_is_decided` | PASS |
| A role with a power too many is not provisioned | `test_k06_application_role::test_provisioning_refuses_a_powerful_role` | PASS |
| A role with a power too many is not provisioned | `test_k06_application_role::test_provisioning_refuses_an_owner` | PASS |
| A role with a power too many is not provisioned | `test_k06_application_role::test_provisioning_refuses_a_member_of_another_role` | PASS |
| A role with a power too many is not provisioned | `test_k06_application_role::test_provisioning_refuses_what_it_could_not_take_back` | PASS |

## 3. The application runs under no stronger role

| Shown | Test | Status |
|---|---|---|
| A stronger role is refused, one case for each power | `test_k06_guard::test_the_application_refuses` | PASS |
| A stronger role is refused, one case for each power | `test_k06_guard::test_a_member_of_the_owner_is_refused` | PASS |
| Every role the connection is or can become is judged | `test_k06_guard::test_a_role_is_judged_by_who_connected` | PASS |
| Every role the connection is or can become is judged | `test_k06_guard::test_a_role_is_judged_by_who_it_has_become` | PASS |
| Every role the connection is or can become is judged | `test_k06_guard::test_a_role_is_judged_by_what_it_can_become` | PASS |
| Every new connection is judged, and a refused one is closed | `test_k06_guard::test_every_new_connection_is_judged` | PASS |
| Every new connection is judged, and a refused one is closed | `test_k06_guard::test_a_refused_connection_is_closed` | PASS |
| Every new connection is judged, and a refused one is closed | `test_k06_guard::test_an_engine_already_in_use_is_judged_again` | PASS |
| The application built from its environment is judged, and nothing under `src/` opens a database outside the guard | `test_k06_guard::test_the_application_built_from_the_environment_is_guarded` | PASS |
| The application built from its environment is judged, and nothing under `src/` opens a database outside the guard | `test_k06_guard::test_no_engine_is_built_outside_the_guard` | PASS |
| The operators' commands refuse the owner and work under the limited role | `test_k06_guard::test_an_operator_command_refuses_the_owner` | PASS |
| The operators' commands refuse the owner and work under the limited role | `test_k06_guard::test_an_operator_command_works_under_the_limited_role` | PASS |
| A refusal names no connection detail | `test_k06_guard::test_a_refusal_names_no_connection_detail` | PASS |
| A database made by the reset script accepts the application and refuses the owner | `test_k06_guard::test_a_reset_database_accepts_the_application_and_refuses_the_owner` | PASS |

## 4. The application needs nothing more

G5-13 (b) asks that the full suite pass under the role. The suite's counts are above. Read in the tree:

- **The application is built on the limited role's engine** in 73 places of 59 test files. The other places:
  - `tests/test_observability.py`: a database that cannot be reached, on purpose.
  - `tests/test_k06_guard.py`: the guard's own tests: the owner's engine must be refused.
- **DELETE is granted on:** `idempotency_records`. TRUNCATE, TRIGGER and REFERENCES: on nothing. The matrix is `src/turab/db/app_role.py`.
- **Each privilege but SELECT and the sequence's USAGE is needed:** `db/dev/mutate_k06_grants.py` takes them away one by one, and a test fails each time (`evidence/K06-STEP2-GRANT-REMOVALS.txt`).

## 5. Limits (never PASS)

- **The test environment only.** No deployment exists. Running `db/ops/provision_app_role.py` and K06's test against the deployed server is a condition of any deployment, beside R-1's (QK-3).
- **One of several conditions.** The release gate asks for all A–H scenarios and all critical K scenarios. **R-1 is UNMET: no real event may be received**.
- **SALE only** (G4-5R open).
- **An UPDATE is not a delete.** The role may overwrite what its commands may change, in a protected row too. The audit log keeps the values before and after, and the role cannot change it.
- **The role can still add a false audit row,** and can name another person as the actor, because the actor is a setting of the session.
- **The key of an unreferenced `observations` or `resource_consent_bindings` row can be changed** through the privilege its row lock needs (`test_k06_application_role::test_what_a_lock_grant_still_allows`). Neither is one of the six.
- **The owner and a superuser can still delete:** an administrative procedure, outside the application (Handoff Master §9).
- **A test that calls a service without HTTP runs as the owner.** The same services are called over HTTP under the limited role.
- **The results are ours;** no step and no run has been independently reviewed or re-run.

**This document is not a release authorization.**
