# Slice 8 · step 2 — the addendum's four operations

**Scope, and on whose authority.** Step 2 of `SLICE_8_PLAN.md`'s sequence:
the operations of the approved Contract Delta, carried by its addendum.
- `POST /external-leads/{lead_id}/contact-attempts` (Delta §3.1);
- `POST /external-leads/{lead_id}/status` (Delta §3.2);
- `GET /external-leads/{lead_id}/call-brief` (Delta §3.3);
- `GET /backoffice/queues/external-leads/page` (Delta §3.4).

It is authorized by **the delegation of 2026-12-18** (plan revision 12).
- The Delta was approved to proceed by the review of `5054bd0`.
- Steps 1 to 5 are authorized by the delegation.

**Status: accepted under the delegation, not independently reviewed.** No
reviewer has read this step, re-run PostgreSQL, the suite or the mutations.
The numbers below are ours, bound to the tree.

**What this step does not contain:**
- no conversion: CORRECTION-009, `ExactJsonBody`, `validated`, the
  `BIGINT_MAX` bound and Q-C2 are step 3;
- no Direct Interest (step 4);
- no migration: step 2 writes to `0009`'s tables only.

**What does not change (the delegation cannot cover it):**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** no guard of this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened, and the Call Brief never
  carries it;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `422035a`: the addendum, the routes, the service's additions, the codes,
  the regenerated contract and inventory, the tests, the mutation script;
- `06f91e0`: the before record, on `422035a`'s tests;
- `5911c6f`: T43 corrected; the first trial recorded (§7);
- `d85da61`: the mutation records and the contract comparison (§1, §7);
- `2f468ba`, `0ed0680`, `49ddeac`: the evidence round (§8);
- then this note, plan revision 14 and the hashes.

---

## 1. The addendum, activated

`docs/contract/addenda/ADD-SLICE8_external_lead_workflow.yaml`, sha256
`fbb0ae98…`.
- **Everything from `paths:` onward is the draft byte for byte**
  (`docs/gate/drafts/ADD-SLICE8_external_lead_workflow.DRAFT.yaml`).
  `test_the_addendum_carries_the_drafts_operations_and_components_unchanged`
  holds it so.
- **`delta_document` is the Delta where it was approved**
  (`docs/gate/drafts/CONTRACT_DELTA_SLICE8_external_lead_workflow.DRAFT.md`),
  and **`delta_sha256` is `7cc9eabe…`,** the text the review of `5054bd0`
  approved. The loader refuses the addendum if the two differ.
  `test_the_delta_is_the_approved_text_and_the_addendum_is_bound_to_it`
  holds both.
- **What changed from the draft:** the header comment and `decision`. They
  now say the addendum is activated in step 2 under the delegation, not
  independently reviewed.

**The contract regenerated** with the gate's own generators:
- `docs/api/openapi_effective_v0.2.3.yaml` and
  `docs/api/API_INVENTORY_GENERATED.md`: **71 operations** (67 + 4);
- the policy parity check: **PASS**.

**Against the expected contract**
(`evidence/SLICE8-STEP2-EFFECTIVE-COMPARISON.py` / `.txt`). The script puts
step 2's diff (`a529611 → 422035a`) beside the expected one
(`drafts/SLICE8_EFFECTIVE_CONTRACT_EXPECTED.txt` §1, §2), changed line by
changed line:
- **The inventory:** 8 changed lines each side, 7 in common. The eighth is
  the source's sha256, which differs because the source differs.
- **The effective contract:** 427 changed lines, 414 of them in the
  expected diff. The other 13 are the addendum's digest and its new
  `decision` text (three lines, on each of the four operations). The script
  checks that no other line is there: **0**.
- **What the expected diff has and step 2 does not** (208 lines):
  CORRECTION-009's parts (`postExternalLeadsLeadIdConvert`'s body, its
  `x-turab-correction`, the corrections' digest and list), and the draft's
  `decision` text. CORRECTION-009 is step 3.

## 2. The routes

`src/turab/api/routes/lead_workflow.py`, sha256 `672a2fd3…`, registered in
`app.py`. Like every route module, it has no session, no repository and no
SQLAlchemy.

**The order of the checks** (Delta §3.0). Each check is called only after
the one before it allowed (`_first_refusal`, lambdas written in each route
where the DEFECT-001 architecture test can see them):
1. **the role:** a CUSTOMER, or a REVIEWER on a command, is
   `403 ROLE_NOT_PERMITTED`, before any lead is read;
2. **on a command, the staff-only lock** (`authorize_staff_only`);
3. **the lead** (`authorize_lead_exists`, new in `services/command.py`): a
   `lead_id` naming no lead is **`403 OBJECT_NOT_AUTHORIZED`**, the denial
   recorded with the kind `EXTERNAL_LEAD` and the id; **never 404**. On a
   command it runs before the command's transaction, so **nothing is
   written and the idempotency key stays free.**

**A lead deleted by hand between the check and the lock** (no application
path deletes a lead): the service raises `LeadNotFound`. The route maps it
to `LeadVanished`, answered as the check answers (`403
OBJECT_NOT_AUTHORIZED`), never 404. The transaction is rolled back, so the
key is not consumed.

**The bodies** are the addendum's schemas, closed (`extra="forbid"`):
- **`LeadContactAttemptInput`:** the five channels, the four `LEAD_CONTACT`
  outcomes, and `occurred_at` an RFC 3339 `date-time` string with its
  offset. The check runs before the parser, which would also take a number
  of seconds or a time without an offset.
- **`LeadStatusChangeInput`:** the five targets; the `allOf` checked on the
  fields the body carries (`model_fields_set`): `party_id` and `consent_id`
  with `CONSENTED` and only there, a `reason_code` with `DECLINED`/`CLOSED`
  and only there. No optional field is nullable.

**The answers:**
- the attempt: `201 {attempt_id, lead_id, lead_status}`;
- the status: `200 {lead_id, status}`;
- the brief: the schema's `LeadCallBrief`;
- the page: `{items, next_cursor}`. `limit` is an integer from 1 to 200
  (default 50); a `limit` or a `cursor` outside that is `422
  VALIDATION_FAILED`, naming its field. The role is checked before either
  is read.

## 3. The service's additions

`src/turab/services/lead_workflow.py`, sha256 `a7b977bd…` (step 1's two
commands, plus what follows).

**The audit of the lead's `UPDATE`** (Delta §4). `external_leads` has no
audit trigger. Both commands now write the lead's row before and after
through `audit_rows`, the command layer's writer. The attempt is still
audited whole by `0009`'s trigger.

**The Call Brief** (Delta §3.3), **one statement**:
- the lead, its source's kind, its discovery time;
- its attempts: the count, and the latest by
  `occurred_at, recorded_at, attempt_id`;
- **`known` / `missing`:** `PARTY_IDENTIFIED`, `CONTACT_POINT_VERIFIED` (a
  contact point of the lead's party with `VERIFIED_CONTROL`),
  `CONSENT_CURRENT` (an `ASSISTED_ENTRY` grant of the lead's party,
  `GRANTED`, `revoked_at` NULL). For a `REQUEST` lead, the conversion's two
  required payload fields are always missing;
- **`permission_needed`:** `ASSISTED_ENTRY` when consent is not current;
  `PROPERTY_CONVERSION_NOT_AVAILABLE` for a `PROPERTY` lead;
- **`as_of`:** `statement_timestamp()`. The brief is computed at the read
  and stored nowhere. `CONSENT_CURRENT` authorizes nothing: every command
  re-checks the grant under its own lock.
- **It never carries** raw text, a URL, a reference, the raw payload, its
  metadata, or a contact point's value.

**The page** (Delta §3.4), **one statement per page, so one snapshot:**
- the open leads (`status NOT IN ('CONVERTED','DECLINED','CLOSED')`),
  ordered by `(discovered_at, external_lead_id)`, after the cursor's key,
  `LIMIT n+1`;
- the next cursor is the page's last item's key: base64url without
  padding of `{"v":1,"at":…,"id":…}`, `at` in UTC to the microsecond;
- **the cursor is read strictly:** at most 512 characters, the base64url
  alphabet, JSON, exactly the three keys, `v` the integer 1, `at` with an
  offset, `id` a UUID. Anything else is `422`.

**The read side** (`services/access.py`):
- **`read_call_brief`:** one recorded READ, or, for no lead, one recorded
  denial with the kind and the id, and `AccessDenied`;
- **`external_lead_page`:** one recorded LIST per page. Its `query_shape`
  holds the excluded statuses, the limit and whether a cursor was given;
  the cursor's value is not recorded.

## 4. The codes

`src/turab/api/problems.py`: `EXTERNAL_LEAD_TERMINAL`,
`EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED`, `CONSENT_NOT_CURRENT`, each `409`, as
the addendum declares them. `test_the_three_codes_are_409` holds the
catalogue to the addendum.

## 5. The tests

| File | Tests | What |
|---|---|---|
| `tests/test_slice8_step2.py` | 160 | the four operations, through HTTP and the service |

**Against the plan, item by item:**

| Plan | Test |
|---|---|
| §6.3: every new operation's roles in the addendum | `test_the_policy_table_enforces_the_four_operations_with_their_roles`; `test_without_a_token_every_operation_is_401` |
| §6.3: a CUSTOMER refused on every staff operation | `test_a_customer_is_refused_at_the_role_stage` (the four) |
| §6.3: a REVIEWER on the two commands, `403 ROLE_NOT_PERMITTED` before any lead is read | `test_a_reviewer_on_a_command_is_refused_before_any_lead_is_read` (an existing and an unknown lead answer alike; the one denial recorded is the role's, with no lead id; nothing written, the key free); `test_a_reviewer_reads_the_brief_and_the_page` |
| §6.3: the unknown lead, on the attempt, the status and the brief | `test_an_unknown_lead_is_403_recorded_and_writes_nothing` (each command: `403`, one recorded denial with the kind and the id, the rows of every table counted before and after, the key still free); `test_an_unknown_lead_has_no_brief_and_the_denial_is_recorded`; `test_the_unknown_lead_answers_alike_on_the_three_operations` |
| §6.3: the DEFECT-001 architecture test extended to each new command | `tests/test_architecture.py` reads every route module, so both new commands are checked; `test_the_command_routes_check_role_then_staff_then_the_lead` also reads the order of the three checks in each route's syntax tree |
| §6.2: K03, no leakage | `test_the_brief_has_exactly_the_schemas_fields`; `test_the_brief_never_carries_the_floor` (a lead whose raw text, URL, reference, payload and metadata, and whose party's contact point, carry markers; none is in the answer) |
| §6.2: K05, idempotency replay | `test_an_attempt_replays_with_its_key_and_conflicts_with_another_body`; `test_a_move_replays_with_its_key` |
| §6.2: K04, typed input | the closed schemas: `test_an_attempt_outside_the_schema_is_422_and_writes_nothing`, the status cases, and the two agreement tests below |
| §6.8: a walk returns each open lead once, in order, `next_cursor` null at the end | `test_a_walk_returns_each_open_lead_once_in_order` |
| §6.8: M6's case | `test_m6_a_lead_committed_behind_the_cursor_is_not_in_this_walk`: a transaction holds a lead uncommitted while a page is read; committed after, it sorts behind the cursor. Not in this walk; in a new walk, while it is still open |
| §6.8: a lead closed between two pages; a lead moved between open statuses | `test_a_lead_closed_between_pages_is_absent_and_a_moved_one_keeps_its_place` |
| §6.8: a malformed cursor `422`; `limit` outside 1 to 200 `422` | `test_a_malformed_cursor_is_422` (17 cases, a valid cursor longer than 512 among them); `test_a_well_formed_cursor_is_accepted`; `test_a_limit_outside_1_to_200_is_422` (8 cases) |
| §5A.8: one statement per page | `test_the_page_is_one_statement` (counted on the session the service is given) |
| Delta §3.1 | `test_an_attempt_is_recorded_and_the_status_derived`; `test_from_contacted_onward_an_attempt_leaves_the_status`; `…terminal_lead_is_409…`; `…in_the_future_is_422…`; `…without_a_key_is_400`; `…audited_once_by_the_trigger_and_the_lead_update_once`; `test_an_attempt_sends_nothing` |
| Delta §3.2 | `test_an_allowed_move_is_200` (the 18 moves); `test_a_move_the_table_refuses_is_409_and_writes_nothing` (the 32 others); `test_converted_is_never_set_here`; `test_consented_without_a_current_grant_is_409_and_writes_nothing` (five grant cases); `test_a_move_is_audited_with_the_row_before_and_after` |
| Delta §3.3 | the known/missing matrix; `test_a_point_of_another_party_is_not_the_leads`; `test_a_property_lead_says_its_conversion_is_not_available`; `test_the_brief_is_computed_at_the_read`; `test_the_attempts_summary_names_the_latest_occurrence`; `test_the_brief_is_audited_once_and_writes_nothing` |

**The agreement tests.** The bodies are judged twice: by the route, and by
an independent evaluator of the addendum's JSON Schema written in the test.
- `test_the_status_body_is_judged_as_the_addendum_judges_it`: 224 status
  bodies;
- `test_the_attempt_body_is_judged_as_the_addendum_judges_it`: the attempt
  bodies.

Each body must be accepted by both or refused by both.

**A lead deleted by hand:** `test_a_lead_deleted_by_hand_after_the_check_is_not_404`,
for each command.

**Three existing tests changed, each for a stated reason** (none written in
this step):
- `tests/test_http_endpoints.py` and `tests/test_observability.py`: the
  policy table holds 71 operations, not 67;
- `tests/test_correction_001.py::test_every_added_operation_carries_its_addendum_identity`:
  seven added operations, each with its addendum's id (ADD-G3-6's three,
  ADD-SLICE8's four), read from a `declared_by` map.

## 6. The before record

`evidence/SLICE8-STEP2-BEFORE.txt`, at the base `a529611`, in an isolated
worktree, with the test files of `422035a`.
- **The setup is valid at the base:** `0009` and step 1's service are
  there, so every fixture is written without error, and no test errors.
- **Run 1 and run 2: 161 failed, 2 passed;** the same 161 both times.
- **Every failure is an assertion on what step 2 adds:**
  - 148: the route answers 404 where the test expects its answer;
  - 5: the addendum or the routes' file does not exist;
  - 5: step 2's names do not exist;
  - 3: the counts in the three existing tests.
- **The two passes** hold at the base too: the frozen unpaged queue's
  roles (Q-B2 (b)), and the test's own transcription of the Delta's moves.

## 7. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice8_step2.py` (the routes, the service, `access.py`, `command.py`, the catalogue and the addendum, against `tests/test_slice8_step2.py`) | 51 | **51/51**, twice | `SLICE8-STEP2-MUTATIONS(-REPEAT).txt` |

- **The pair ran at `5911c6f`,** on a clean tree, twice. Each run killed
  every mutant.
- **The two runs are identical,** compared two ways:
  - **the outcomes, in order:** each mutant's header, its counts, its
    FAILED names, and the survivors line (213 lines);
  - **the text, as a multiset,** after normalizing what varies between
    runs: times, `datetime` values, durations, UUIDs (whole, cut by the
    runner's line width, or elided by pytest with `...`), and the key
    values a foreign-key message shows.

**The first trial** (`SLICE8-STEP2-MUTATIONS-FIRST-RUN.txt`, at `06f91e0`):
- two runs, alike. Each killed 50 of 51 mutants;
- **T43 "survived," but it was not a weakening.** Its replacement removed
  only the last line of the denial's call, which left the call unclosed.
  The test file failed at collection (152 errors), and no assertion ran;
- **T43 now removes the whole recording call** (`5911c6f`). Four cases of
  `test_an_unknown_lead_is_403_recorded_and_writes_nothing` kill it.

**What writing the mutations found, each fixed in a test before the first
trial:**
1. **The lead deleted after the check** was tested on one command only.
   It is now parametrized over both.
2. **A walk could loop forever** on a mutant that repeats a page. The walk
   is now bounded (5000 pages).
3. **The limit test depended on how many leads the shared database held.**
   It now tops the open leads up to at least 201, so each bound (1, 200,
   the default 50) is reached.
4. **A too-long cursor** would have been refused anyway, as malformed
   JSON. A valid cursor longer than 512 characters is now among the cases,
   so the length bound is tested on its own.

## 8. The full suite and the evidence round

**The first full run with step 2's code** (before the test gaps of §7
were closed) passed whole: 4065 of 4065. After them, the suite passes
whole: **4069 of 4069**, in the matrix run and in the bound run.

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **4069/4069** (1962 distinct test functions) | `2f468ba` |
| PostgreSQL gate | **PASS** | `0ed0680` |
| Suite (`record_test_run.py`) | tests=4069, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `49ddeac` |

- **Before the evidence round, PostgreSQL had stopped** (the container
  restarted). It was started again (EN-01). No result was taken while it
  was down.
- **`stop_gate_c_evidence.py --check` reports `SLICE_3_STOP_GATE_C.md`
  stale.** That Slice 3 document was last generated at `96e36e6` (1284
  tests), and no step since has regenerated it. Step 2 leaves it as it is.
  The binding itself is checked by `run_binding.py`: `bound`.

**Local equal to remote** after the last push.

## 9. What step 2 leaves, and to whom

- **Q-C2 and the conversion's unknown lead** stay `404` until step 3 pins
  it and moves it to `403`, recorded (plan sequence row 3).
- **The frozen unpaged queue** keeps its roles (Q-B2 (b)). Its limit of use
  (not at operational volume) is carried into the slice's closure record.
- **Not mutated, each with its reason** (in the script's docstring):
  - **the brief's `as_of`,** `statement_timestamp()`: any time of the read
    answers the tests alike;
  - **the status route's staff lock** apart from the attempt's (T51): the
    role gate refuses every role the lock refuses, so no call tells them
    apart. The architecture guard holds each lock, as T51 shows for one.
