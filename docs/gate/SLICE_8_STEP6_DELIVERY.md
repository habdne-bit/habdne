# Slice 8 · step 6 (Q-C3) — exact parsing on the four `JsonInteger` routes

**Scope, and on whose authority.** Step 6 of `SLICE_8_PLAN.md`'s sequence:
`ExactJsonBody` and `validated` on `POST /requests`, `PATCH /requests/{id}`,
`POST /properties/{id}/offers` and `PATCH /offers/{id}`, each route's
answers pinned first. Q-C3 was decided **yes** by **the delegation of
2026-12-18** (plan revision 12).

**Status: accepted under the delegation, not independently reviewed.** No
reviewer has read this step, re-run PostgreSQL, the suite or the mutations.
The numbers below are ours, bound to the tree.

**What does not change (the delegation cannot cover it):**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** no refusal of this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `a1b53dd`: the change, the tests, the mutation script, two older scripts'
  anchors;
- `52a85c0`: the before record, on `a1b53dd`'s tests (§5);
- `c335cef`: the mutation records (§6);
- `c7198e7`, `bdab137`, `be738ce`, `f279d38`: the evidence round (§7);
- then this note, plan revision 18 and the hashes.

---

## 1. What changes, on each of the four routes

| Body | Before (M16.3, M17) | Now |
|---|---|---|
| `1e-400` in an integer field | stored as `0` | `422` on the field, before the key |
| `1.0000000000000001`, `0.99999999999999999` | stored as `1` | `422` on the field, before the key |
| `9007199254740993.0` | stored as `9007199254740992` | stored as written |
| `9223372036854775807.0` | refused | stored as written |

- **The model is applied where FastAPI applied it:** after the
  authentication, before the role, the scope and `If-Match`. The tests pin
  that order.
- **The fingerprint is of the exact values.** For a body that holds no
  `Decimal` its bytes are the earlier ones, so a key used before this
  change still replays.
- **A criterion's `value` on `POST /requests` is exact too:** stored as
  written, and two different values that one double represents are
  two bodies (`409 IDEMPOTENCY_KEY_CONFLICT`, where the first was replayed).

## 2. Defects step 3 left on the conversion, found here

Reviewing this change showed three, on `POST /external-leads/{id}/convert`,
delivered in step 3. **Each is reproduced by the before record** at
`a7c5768`, and fixed in `a1b53dd`, for the conversion and the four routes.

1. **A body not declared JSON was accepted.** `text/plain`, or no
   `Content-Type`, answered `201`; FastAPI refuses both. `ExactJsonBody` now
   follows FastAPI's rule (`application/json` or `application/*+json`).
2. **A number a `jsonb` cannot hold answered `500`.** PostgreSQL's `numeric`
   holds "up to 131072 digits before the decimal point; up to 16383 digits
   after the decimal point" (PostgreSQL 16 documentation, 8.1 Numeric
   Types); `1e131072` or `1e-16384` as a criterion's value reached it and
   overflowed. `1e99999999999999999999`, whose exponent Python's `decimal`
   refuses, also answered `500`. Nothing was written in either case.
3. **`1e4300` and `1e131071` answered a `422` carrying Python's own
   message** about its limit for integer strings.

All are now a classified `422`, before the key, nothing written.

**The bound before the decimal point is Python's, not PostgreSQL's:** 4300
digits (`sys.int_max_str_digits`), because a `jsonb` prints `1e5000` in full
and Python's `json` then refuses to read it back. `1e4299` and `1e-16383`
are stored and read back.

## 3. Other visible differences

- **An empty body, or one not declared JSON, is `422` before the
  authentication.** An anonymous caller read `401` there. Malformed JSON was
  already answered before the authentication, as FastAPI does. The
  alternative, handing the body on unparsed, would let a route that forgot
  `validated` accept it.
- **A body that is not UTF-8** (`\xff\xfe{}`) is `400`; it was `422`.
- **A JSON syntax error names no field;** FastAPI named a byte position.
- **The application's own `/openapi.json` no longer describes these four
  bodies,** since the routes declare no model to FastAPI. The contract is the
  effective contract file, which is unchanged.

## 4. What does not change

- **The contract:** `verify_policy_parity.py` PASS (71
  operations); `generate_effective_contract.py --check` PASS; no contract file
  is touched.
- **`POST /requests/{id}/criteria` still parses with FastAPI, and still
  rounds.** Q-C3 names four routes and this is a fifth. Measured on
  `a1b53dd`'s code: a `sort_order` of `1e-400` is stored as `0`, and a
  `value` of `0.10000000000000000001` as `0.1`. So the same criterion is
  stored exactly by `POST /requests` and as the nearest double here. **This
  is a limit, put for decision** (§9).
- **`extraction_confidence`** (`JsonNumber`) and **the areas**
  (`PositiveArea`) are floats by decision and are not touched.
- **No migration.**

## 5. The before record

`evidence/SLICE8-STEP6-BEFORE.txt`, at `a7c5768` in an isolated worktree,
twice, identical: **123 passed** (every `test_pinned_*`), **54 failed** (every
`test_q_c3_*`), each by an assertion, 0 errors.

A first pair of runs had three failures raised as a `KeyError` (the base's
`500` body has no `detail`). The test was changed so that they fail by the
assertion, the code commit was amended, and both runs were taken again.

## 6. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice8_step6.py`, X1 to X14 (each route through floats; the model after the role, after the version; the fingerprint in JSON mode; the declared type; the three numeric bounds) | 14 | **14/14**, twice | `SLICE8-STEP6-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_prep_numbers.py` (P2's, on the changed parser) | 25 | **25/25**, twice | `SLICE8-STEP6-RERUN-PREP-NUMBERS-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_input_hardening.py` (on the changed `json_types.py` and routes) | 16 | **16/16**, twice | `SLICE8-STEP6-RERUN-INPUT-HARDENING-MUTATIONS(-REPEAT).txt` |

- **The pairs ran at `52a85c0`,** on a clean tree. Each script ran twice, and the two runs' outcomes and messages are
  identical. The first runs started at 21:10, 21:20 and 21:24 UTC, the second
  at 21:31, 21:41 and 21:45 UTC, 2026-12-25. Three trials in a worktree before
  the commit found no survivor.
- **The two older scripts are re-run because this step edits what they
  mutate.** One anchor of each (P1, M9) follows its line; the mutations are
  the same.
- **Not mutated:** the services and the columns below the routes; their own
  scripts mutate them, and this step does not change them.

## 7. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **4452/4452** (2074 distinct test functions) | `c7198e7` |
| PostgreSQL gate | **PASS** | `bdab137` |
| Suite (`record_test_run.py`) | tests=4452, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `be738ce` |
| Closure evidence (`slice8_evidence.py`) | regenerated; `--check` exits 0: no problem | `f279d38` |

- **No matrix rule is added.** The step adds no authorization rule; the
  order of the stages is held by the step's pinned tests.
- **`SLICE_8_EVIDENCE.md` is regenerated** from this run, as step 5's note
  said it would be.

## 8. Interpretations made under the delegation

Each is ours, made where the texts leave a choice; none is reviewed.
1. **An undeclared or empty body is refused by the parser** (§3), at the
   cost of `422` where an anonymous caller read `401`.
2. **The bound of 4300 digits** (§2): what cannot be read back is refused.
3. **The three defects of §2 are fixed here,** not in a step of their own:
   the four routes would have taken them over with the parser.
4. **`POST /requests/{id}/criteria` is left as it is** (§4): the delegation
   decided Q-C3 on four named routes.

## 9. What step 6 leaves

- **For decision, Q-C4:** the same change on `POST /requests/{id}/criteria`
  (§4). Recommended: yes, as a step of its own, its answers pinned first.
- **The slice's closure record,** `SLICE_8_CLOSURE.md`, on this evidence.
