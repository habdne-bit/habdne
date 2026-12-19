# Slice 8 · step 3 — the REQUEST conversion

**Scope, and on whose authority.** Step 3 of `SLICE_8_PLAN.md`'s sequence:
- the REQUEST conversion (G8-5 (i)), its lineage, and the claim after it;
- with P2's parts (`ExactJsonBody`, `validated`, budgets bounded by
  `BIGINT_MAX`) and P2's delivery §6 obligations;
- **Q-C2:** the unknown lead's `404` pinned, then `403`, recorded;
- **CORRECTION-009** entered in `CONTRACT_CORRECTIONS.yaml`.

It is authorized by **the delegation of 2026-12-18** (plan revision 12).
- CORRECTION-009 was approved there as in the row `0b` package, to enter in
  step 3.
- Steps 1 to 5 are authorized by the delegation.

**Status: accepted under the delegation, not independently reviewed.** No
reviewer has read this step, re-run PostgreSQL, the suite or the mutations.
The numbers below are ours, bound to the tree.

**What this step does not contain:**
- **no PROPERTY conversion:** it stays `409
  EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE` (G3-10 Q-2 (b));
- no Direct Interest (step 4);
- no Q-C3: `POST`/`PATCH /requests` and the offers' prices keep their
  parsing until step 6;
- no migration: step 3 writes to existing tables only.

**What does not change (the delegation cannot cover it):**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** no guard of this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened; the conversion reads no raw
  text and copies none into the request;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `c418dc7`: Q-C2's first half, the unknown lead's current answer pinned
  (`404 NOT_FOUND`, nothing written, the key free), passing at that tree;
- `db300ae`: CORRECTION-009, the regenerated contract and inventory, the
  route, the service, the exact writer's options, the tests, the mutation
  script;
- `1579a56`: the before record, on `db300ae`'s tests;
- `0ad12de`: the contract comparison (§1);
- `0027876`: the mutation records (§8);
- `6ba9202`, `35829e0`, `c4a3a80`: the evidence round (§9);
- then this note, plan revision 15 and the hashes.

---

## 1. CORRECTION-009, applied

`docs/contract/CONTRACT_CORRECTIONS.yaml`, sha256 `5281c8ed…`, carries
CORRECTION-009 in `request_body_narrowings`.
- **It is the row `0b` package's entry** (the draft's §3,
  `docs/gate/drafts/CORRECTION-009-lead-conversion-payload.DRAFT.md`) with
  two fields changed: `decision` (approved under the delegation, applied in
  step 3, not independently reviewed) and `approved` (`2026-12-18`).
  `test_correction_009_is_the_drafts_entry_with_its_decision_and_approval_set`
  holds every other field equal to the draft's.
- **What it says:** `target` and `payload` required; when `target` is
  `REQUEST`, `payload` is the frozen `RequestCreate` without `party_id`,
  `management_mode` and `claim_status`, closed (`add_all_of`, the step P
  keyword). Its `runtime_rule`: the body parsed exactly, judged on the
  effective body; the storage bound F-3 stated by the route.
- **The reference document:**
  `docs/contract/CORRECTION-009-lead-conversion-payload.md`, sha256
  `450f9b46…`, made from the draft. Its §3 is the applied entry literally
  (`test_the_reference_document_carries_the_applied_entry_literally`).

**The contract regenerated** with the gate's own generators:
- `docs/api/openapi_effective_v0.2.3.yaml` (sha256 `e469f0b4…`) and
  `docs/api/API_INVENTORY_GENERATED.md` (sha256 `96f44f81…`): **71
  operations, 15 corrections**;
- the policy parity check: **PASS**; the generator's `--check`: **PASS**.

**Against the expected contract**
(`evidence/SLICE8-STEP3-EFFECTIVE-COMPARISON.py` / `.txt`). Step 2 compared
its diff without CORRECTION-009. With both in force, the cumulative diff
(`a529611`, before step 2, `→ db300ae`) is the one
`drafts/SLICE8_EFFECTIVE_CONTRACT_EXPECTED.txt` §1 and §2 describe:
- **The inventory:** 8 changed lines each side, 7 in common. The eighth is
  the source's sha256.
- **The effective contract:** 627 changed lines, 609 of them in the
  expected diff. The other 18 are digests (the corrections', the
  addendum's) and the decision/approval texts written at activation: the
  addendum's (three lines on each of its four operations) and
  CORRECTION-009's (three lines of `decision`, one of `approved`). The
  script checks that no other line is there: **0**.
- **What the expected diff has and the actual does not** (13 lines): the
  draft texts these replace (`DRAFT …`, `approved: None`, `… not
  approved.`) and the drafts' digests.

## 2. The route

`POST /external-leads/{lead_id}/convert`, in
`src/turab/api/routes/external_leads.py` (sha256 `c9155189…`). Like every
route module, it has no session, no repository and no SQLAlchemy.

**The order of the checks**, each before the command's transaction, so a
refusal writes nothing and consumes no idempotency key:
1. **the body parsed from its bytes,** its numbers exact (`ExactJsonBody`,
   P2): not UTF-8 or nested too deeply `400`; not JSON or a non-finite
   number `422 VALIDATION_FAILED`;
2. **the contract's verdict** (`_judged`): the runtime's judge
   (`contract.body_violations`) on the effective body, CORRECTION-009
   included. A refusal is `422 VALIDATION_FAILED`, each place named; an
   unknown key `UNKNOWN_FIELD`; no value echoed;
3. **the route's models** (`validated`): `ExternalLeadConvert`, then, for a
   `REQUEST`, `RequestConversionPayload`, its errors located under
   `payload`. They add what the schema does not state: the closure of the
   top level and of a criterion, the columns' bounds (`le=BIGINT_MAX` on
   both budgets, F-3; `sort_order` a `smallint`), and `budget_target_dzd ≤
   budget_max_dzd`;
4. **the role,** then **the staff-only lock:** `403 ROLE_NOT_PERMITTED`;
5. **the lead (Q-C2):** a `lead_id` naming no lead is **`403
   OBJECT_NOT_AUTHORIZED`**, the denial recorded with the kind
   `EXTERNAL_LEAD` and the id, as on the attempt, the status and the brief.

The body is judged before the role, as FastAPI judged the frozen body
model before the handler ran, and as on every other body route.

**A lead deleted by hand between the check and the lock:** `LeadNotFound`,
mapped to `LeadVanished`, answered as the check answers (`403`), never
`404`; the transaction rolled back, the key free.

**The answer:** `201 {request_id, property_id: null, status}`. `status` is
the lead's, `CONVERTED` (§10).

**The operation id stays a literal in the decorator.** Slice 3's gate
script (`db/gate/stop_gate_c_evidence.py`) finds a route by the literal
`operation_id="…"`. With a constant, three tests of
`tests/test_evidence_binding.py` errored in the first full run (§9).

## 3. The service

`lead_workflow.convert_to_request` (`src/turab/services/lead_workflow.py`,
sha256 `7e4f1de2…`), in §5A.6's order, in one transaction:
1. **the lead `FOR UPDATE`** (none: `LeadNotFound`);
2. **a `PROPERTY` target or a `PROPERTY` lead:** `409
   EXTERNAL_LEAD_CONVERSION_NOT_AVAILABLE`;
3. **a terminal lead** (`CONVERTED`, `DECLINED`, `CLOSED`): `409
   EXTERNAL_LEAD_TERMINAL`;
4. **a status other than `CONSENTED` or `PENDING_INFO`:** `409
   EXTERNAL_LEAD_TRANSITION_NOT_ALLOWED`;
5. **the lead's party** absent, or not the body's `party_id`: `409
   CONSENT_NOT_CURRENT`;
6. **the grant `FOR SHARE`:** of the lead's party, `ASSISTED_ENTRY`,
   `GRANTED`, `revoked_at` NULL; otherwise `409 CONSENT_NOT_CURRENT`;
7. **the request:** `request_service.create_request` with the payload's
   given fields, `management_mode = ASSISTED`, `claim_status = UNCLAIMED`,
   status `RAW`;
8. **the binding:** the grant bound to the request for `ASSISTED_ENTRY`
   (`consent_service.bind_consent`);
9. **the provenance:** one observation, the given fields as claims, the
   lead's `source_id` as the source reference, channel `STAFF_RECORDED`;
10. **the criteria,** each through `add_criterion`, with the same source;
11. **the lead marked:** `status = 'CONVERTED'`, `converted_request_id` set;
    the row before and after written by `audit_rows` (`external_leads` has
    no trigger);
12. the answer `{request_id, status: CONVERTED}`.

**A failure after the first write** (an unknown criterion code, `422`)
rolls everything back: no request, no binding, no claim, no audit row, the
lead unchanged, the key free.

**The lock** on the grant: a revocation waits for a conversion that read
the grant; a conversion waits for a revocation in progress and then
refuses. **The lock on the lead:** two conversions at once make one
request; the second waits, then answers `EXTERNAL_LEAD_TERMINAL`.

**`refuse_conversion` is removed** from `services/external_leads.py`
(sha256 `742258da…`); `ConversionNotAvailable` remains, now raised by the
conversion service for a `PROPERTY` target or lead.

## 4. Exactness (P2's delivery §6)

- **`exact_json.dumps`** (`src/turab/exact_json.py`, sha256 `677d8755…`)
  takes two options: `sort_keys`, and `default` for a type it does not
  write (a UUID, a datetime). Without them its output is unchanged.
  `holds_decimal(value)` is new.
- **The idempotency fingerprint**
  (`services/idempotency.py`, sha256 `931c190c…`): a body holding a
  `Decimal` is written by `exact_json.dumps(sort_keys=True, default=str)`,
  so `1.5` and `"1.5"` no longer share a fingerprint. **Every other body
  keeps the formula before step 3,** byte for byte, so no stored
  fingerprint changes; a non-finite float and a non-string key, which the
  exact writer refuses, among them.
- **A criterion's `value`** (`services/requests.py`, sha256 `4f8ec095…`)
  and **the provenance's claims and observation payload**
  (`services/provenance.py`, sha256 `f3766542…`) are written by
  `exact_json.dumps(default=str)`. A value sent as
  `0.1000000000000000055511151231257827021181583404541015625` is stored as
  that JSON number in the criterion, the claim and the observation.
- **`validated`** (`src/turab/api/exact_json.py`, sha256 `30d97aa4…`)
  takes `at`, the place of a nested body, so the payload's errors are
  named `payload.…`.

## 5. Q-C2

- **First half, `c418dc7`:** `test_converting_an_unknown_lead_is_404`
  strengthened to hold the frozen answer exactly: `404 NOT_FOUND`, "no such
  external lead", no denial recorded, nothing written, the key free. It
  passed at that tree.
- **Second half, `db300ae`:** the same test, renamed
  `test_converting_an_unknown_lead_is_403_recorded_and_writes_nothing`,
  holds `403 OBJECT_NOT_AUTHORIZED` "not an available lead", one denial
  recorded (kind `EXTERNAL_LEAD`, the id), nothing written, the key free.
  The before record shows it failing at the base on the `404`.

## 6. The tests

| File | Tests | What |
|---|---|---|
| `tests/test_slice8_step3.py` | 94 | the conversion, through HTTP and the service |

**Against the plan, item by item:**

| Plan | Test |
|---|---|
| G8-5 (i), §5A.6: a REQUEST lead converts to one `RAW` assisted request of its party | `test_a_request_lead_converts_to_one_raw_assisted_request_of_its_party` (`CONSENTED`, `PENDING_INFO`) |
| §5A.6: the grant bound | `test_the_grant_is_bound_to_the_request_for_assisted_entry` |
| lineage | `test_every_provenance_row_carries_the_leads_source` |
| §5A.7: the audit | `test_the_command_is_audited_with_the_produced_request` (the request's INSERT, the lead's UPDATE, each with the operation in its context) |
| K05 | `test_a_replay_answers_the_first_conversion_and_writes_nothing_more`; `test_a_key_reused_with_a_number_and_then_its_string_is_a_conflict` |
| §6 row 3: claimed after conversion, same id, one claim event, no copy | `test_a_converted_request_is_claimed_in_place` |
| G3-10 Q-2 (b): no PROPERTY conversion | `test_a_property_conversion_stays_refused`; `test_a_property_lead_is_not_converted_to_a_request` |
| the status machine | `test_nothing_is_converted_before_consented` (5 statuses); `test_a_terminal_lead_is_not_converted` (3) |
| §6.2a: consent current under its lock | `test_without_a_current_grant_of_the_leads_party_nothing_is_converted` (5 cases); `test_a_revocation_waits_for_the_conversion_that_read_the_grant`; `test_a_conversion_waits_for_a_revocation_in_progress_then_refuses` |
| the lead's lock | `test_two_conversions_of_one_lead_at_once_make_one_request` |
| atomicity | `test_a_failure_after_the_first_write_leaves_nothing` |
| §6.3: roles, the unknown lead | `test_a_customer_or_reviewer_is_refused_before_any_lead_is_read`; `test_an_unknown_lead_is_403_recorded_before_any_write_or_key` (operator, admin); `test_a_lead_gone_at_the_lock_is_answered_as_an_unknown_lead`; `test_the_unknown_lead_answers_as_on_the_other_lead_operations` |
| CORRECTION-009 §5: the route agrees with the contract | `test_the_route_refuses_what_the_contract_refuses` (15 bodies); `test_where_the_route_is_stricter_than_the_contract_it_says_why` (5, each with its reason) |
| K04: typed input | `test_a_body_without_target_or_payload_is_422`; `…payload_with_a_field_it_does_not_declare…` (4); `…without_a_required_field…` (2); `test_incoherent_budgets_are_422` |
| the contract and the model | `test_correction_009_is_the_drafts_entry…`; `test_the_reference_document_carries_the_applied_entry_literally`; `test_the_effective_contract_carries_the_narrowed_body_the_runtime_reads`; `test_the_payload_model_is_request_create_without_the_three_fields` |
| §5A.6: the conversion activates nothing | `test_a_conversion_activates_nothing_and_matches_nothing` (RENT, BUY: no other table changes; matching `409 REQUEST_NOT_MATCHABLE`); `test_a_converted_rent_request_activated_later_is_still_refused_by_g4_5r` (`422 MATCHING_INPUT_REFUSED`) |

**One expectation of the plan, measured otherwise.** §6.7 expects the
matching run on a converted RENT request to answer `422` naming G4-5R, "as
today". The request a conversion produces is `RAW`, and the matching run
reads only `ACTIVE` and `NEEDS_CONFIRMATION` requests: it answers **`409
REQUEST_NOT_MATCHABLE`** first. G4-5R's `422 MATCHING_INPUT_REFUSED` is
reached once the request is moved to `ACTIVE` by the state commands. Both
are tested; nothing is matched either way. Plan revision 15 records it
under §6.7.

**§6.2a, item by item:** the revocation committed while a conversion holds
the grant (the conversion first); the revocation in progress (the
conversion waits, then refuses, writing nothing); the lead `CONSENTED`
whose grant was revoked afterwards (`revoked after CONSENTED`); the
mutation removing `FOR SHARE` (T20, §8).

**Against P2's delivery §6, item by item:**

| P2 §6 | Test |
|---|---|
| the body parsed by `ExactJsonBody`, validated with `validated` | `test_a_body_that_does_not_parse_is_a_classified_refusal_before_the_key` (4); the body tests above |
| budgets read as `JsonInteger` with `BIGINT_MAX` (F-3) | `test_an_integral_budget_is_converted_and_stored_exactly` (`1.0`, `1E+3`, `9007199254740993.0`, `9223372036854775807.0`, each stored exactly); `test_a_budget_that_is_not_an_integer_is_refused_as_the_schema_refuses_it` (4); `test_a_budget_the_column_cannot_hold_is_refused_as_not_storable` (`1e400`, 5000 digits, `BIGINT_MAX + 1`) |
| the fingerprint of a body holding a `Decimal` | `test_the_fingerprint_of_a_body_with_a_decimal_is_exact`; `test_the_fingerprint_of_a_body_without_a_decimal_is_unchanged` (7); the key conflict through the route |
| `jsonb` written exactly | `test_a_criterions_value_is_stored_exactly_in_jsonb` (the criterion, the claim, the observation) |
| an exact non-integer `number` | none in `RequestCreate`'s stored columns; a criterion's free JSON value is the case, in the test above |
| Q-C2 | §5 |

**Four existing files changed, each for a stated reason:**
- `tests/test_slice3_sources.py`: Q-C2 (§5);
- `tests/test_contract_add_all_of.py`: CORRECTION-009 is now the one
  approved correction using `add_all_of`, and the effective body is its
  result (`test_only_correction_009_uses_add_all_of_and_it_is_the_effective_body`
  replaces `test_no_approved_correction_uses_add_all_of`); the test's own
  corrections replace any narrowing of the same operation;
- `tests/test_correction_001.py`: "the effective contract changes nothing
  else" now applies an `add_all_of` entry as the generator does;
- `tests/test_slice8_step1.py`:
  - `test_no_service_statement_writes_a_null_party_to_a_lead`: three
    `UPDATE`s of a lead, the conversion's among them, none naming
    `party_id`;
  - the `future` attempt is a day ahead of the module's import, not ten
    minutes. The full suite now runs past ten minutes after `NOW` is taken,
    so `NOW + 10 min` was no longer future when the case ran (the first
    full run, §9). Step 1's mutation S5 ("a future occurrence within a year
    accepted") is still refused by it.

## 7. The before record

`evidence/SLICE8-STEP3-BEFORE.txt`, at the base `c418dc7`, in an isolated
worktree, with the test files of `db300ae` (the step's file and the four
existing files, each whole).
- **The setup is valid at the base:** steps 1 and 2 are there, so every
  fixture is written without error, and no test errors.
- **Run 1 and run 2: 83 failed, 249 passed;** the same 83 both times.
- **Every failure is an assertion on what step 3 adds,** or the absence of
  a name, a file or a contract body step 3 adds:
  - 43: the frozen refusal (`409 …CONVERSION_NOT_AVAILABLE`) answers where
    a conversion or a typed refusal is expected;
  - 23: the contract declares no conversion body, so the judge the
    agreement tests call has none;
  - 5: Q-C2, `404` where `403` is expected;
  - 5: step 3's names or files do not exist;
  - 5: what step 3 changes in the contract or the code (CORRECTION-009 in
    the corrections, the effective body, `add_all_of`, the Decimal
    fingerprint, the conversion's `UPDATE`);
  - 1: a body not UTF-8 is `422` from the frozen body, not `400`;
  - 1: the conversion waits on no revocation in progress.
- **The 14 passes of the step's file** hold at the base too: the PROPERTY
  refusals (2), the role stage (2), three parse refusals already made by
  the base (P2), and the fingerprint of bodies without a `Decimal` (7),
  which step 3 must leave unchanged.

## 8. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice8_step3.py` (the route, the conversion service, the exact writer, the fingerprint, the criterion's and the provenance's serialization, CORRECTION-009's entry, against `tests/test_slice8_step3.py`) | 40 | **40/40**, twice | `SLICE8-STEP3-MUTATIONS(-REPEAT).txt` |

- **The pair ran at `0ad12de`,** on a clean tree, twice (11:09 and 11:23
  UTC). Each run killed every mutant; no mutant needed a correction, so
  there is no first trial to record.
- **The two runs are identical,** compared two ways, as at step 2:
  - **the outcomes, in order:** each mutant's header, its counts, its
    FAILED names, and the survivors line (174 lines);
  - **the text, as a multiset,** after normalizing what varies between
    runs (times, `datetime` values, durations, UUIDs whole, cut or elided,
    a foreign-key message's key values).
- **The mutants the plan names:**
  - **T20, the grant read without `FOR SHARE`** (§6.2a): killed by the
    revocation that waits for the conversion and by the conversion that
    waits for the revocation;
  - **T13, the lead read without its lock:** killed by
    `test_two_conversions_of_one_lead_at_once_make_one_request`, written
    for it;
  - **T34, every body fingerprinted by the exact writer:** killed by the
    non-finite float and the integer key, the two bodies the exact writer
    refuses, added for it;
  - **T40, CORRECTION-009 without `payload` required:** killed by the
    three contract tests and by the agreement case `payload absent`.

**What writing the mutations found, each closed by a test before the
pair:** the lead's `FOR UPDATE` had no test that two conversions at once
tell apart (T13), and the fingerprint's fallback had no body the exact
writer refuses (T34).

## 9. The full suite and the evidence round

**The full runs before `db300ae` was committed:**
- **the first** (`-x`) stopped at `tests/test_correction_001.py`, which
  did not yet apply an `add_all_of` entry (§6);
- **one was discarded:** a second pytest session ran against the same
  test database at the same time, and the two dropped each other's
  database. None of its results is used;
- **the next, run alone,** found 1 failure and 3 errors outside the
  step's file, both fixed (§2, §6):
  - `tests/test_evidence_binding.py`: 3 errors, Slice 3's gate script not
    finding the conversion's route through a constant;
  - `tests/test_slice8_step1.py`'s `future` case: 1 failure, the clock;
- **after them,** the suite passed whole: **4165 of 4165**.

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **4165/4165** (2002 distinct test functions) | `6ba9202` |
| PostgreSQL gate | **PASS** (71 operations; version consistency PASS) | `35829e0` |
| Suite (`record_test_run.py`) | tests=4165, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `c4a3a80` |

- **The gate and the suite ran on a clean tree** at `6ba9202` and
  `35829e0`; the source fingerprint was the mutation pair's
  (`485e36aa…`), since only records changed between them.
- **`stop_gate_c_evidence.py --check` reports `SLICE_3_STOP_GATE_C.md`
  stale,** as at step 2 (last generated at `96e36e6`). Step 3 leaves it as
  it is. The binding itself is checked by `run_binding.py`: `bound`.

**Local equal to remote** after the last push.

## 10. Interpretations made under the delegation

Each is ours, made where the texts leave a choice; none is reviewed.
1. **The answer's `status` is the lead's, `CONVERTED`.** The frozen
   response schema says `status: string` only. The request's status (`RAW`)
   is readable from the request.
2. **The provenance records the payload's given fields only,** not
   `management_mode` and `claim_status`, which the conversion sets and the
   payload cannot carry.
3. **The observation's kind is the provenance service's default**
   (`FORM_SUBMISSION`); its channel is `STAFF_RECORDED` and its source the
   lead's.
4. **The payload model is closed** although the contract's verdict, run
   first, already refuses a payload's unknown key; the model holds the
   storage bounds and the budgets' coherence, which the contract does not
   state.
5. **The body is judged before the role** (§2).

## 11. What step 3 leaves, and to whom

- **Step 4:** Direct Interest (G8-7).
- **Step 5:** the mandatory tests end to end and the closure evidence.
- **Step 6 (Q-C3):** `ExactJsonBody` and `validated` on `POST`/`PATCH
  /requests`, `POST /properties/{id}/offers` and `PATCH /offers/{id}`, each
  route's tests pinned first.
- **Not mutated, each with its reason** (in the script's docstring):
  - **the route's staff-only lock** apart from the role: the role gate
    refuses every role the lock refuses, so no call tells them apart; the
    architecture guard holds it;
  - **`RequestConversionPayload`'s closure:** the contract's verdict
    refuses a payload's unknown key first; the field-for-field test holds
    the model's configuration;
  - **`exclude_unset` on the payload's dump:** unset fields are absent or
    null, and the service writes no null.
- **`SLICE_3_STOP_GATE_C.md`** stays stale, as at step 2 (last generated at
  `96e36e6`); the binding is checked by `run_binding.py`.
