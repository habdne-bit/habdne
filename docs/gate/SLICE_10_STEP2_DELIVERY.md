# Slice 10 · step 2 — two answers that were empty

**Scope, and on whose authority.** Plan §5.2 and §7, step 2, approved by the user
on 2026-12-26 with Q10-3 settled as recommended. It is not read as covering R-1,
K06, OQ8-1, a scope beyond SALE, or a release.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code or re-run PostgreSQL, the suite or the mutations. The numbers below are
ours, bound to the tree.

**What does not change:**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** nothing in this step counts as K06;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `a269852`: the code, the tests, the mutation script;
- `384b508`: the before record (§4) and the mutation records (§5);
- the evidence round (§6) is the one of steps 2, 3 and 4 together.

---

## 1. What it adds

Two operations answered an empty list while the data existed (F10-4).

| Operation | Before | Now |
|---|---|---|
| `GET /reason-codes` | `{"items": []}` | the contract's array: every active code, by category then code |
| `GET /backoffice/queues/requests` | no item, ever | the requests to qualify or to reconfirm, as the plan's table says |

The queue, by priority, then `created_at`, then id:

| Request | `priority` | `reason` |
|---|---|---|
| `NEEDS_CONFIRMATION` | HIGH | `NEEDS_CONFIRMATION` |
| `ACTIVE`, stale now | HIGH | `REQUEST_STALE` |
| `ACTIVE`, never confirmed | HIGH | `NEVER_CONFIRMED` |
| `RAW`, `CONTACTED`, `QUALIFIED` | NORMAL | `QUALIFICATION` |

## 2. What it does not do

- **It moves no request.** A stale one is listed; the existing job alone changes
  its status.
- **No role changes.** A customer still reads neither. A customer's screen must
  therefore carry the six feedback codes itself (decision 5).
- **An item names nobody:** the request's id, its age, its priority, its reason.

## 3. Limits

- **An `ACTIVE`, fresh request with a missing or vague field is not listed:** no
  rule defines "missing".
- **No paging:** the contract declares no parameter, and `next_cursor` is null.
- **A client that read `items` from `/reason-codes` must now read an array.** The
  contract always said so; the server did not follow it.

## 4. The before record

`evidence/SLICE10-STEP2-BEFORE.txt`, at `8ca0b8b` in isolated worktrees, twice,
identical: **20 failed, 3 passed, 0 errors.**

## 5. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice10_step2.py`, whole | 18 | **18/18**, twice | `SLICE10-STEP2-MUTATIONS(-REPEAT).txt` |

- **All ran at `70f59d0`,** the last code commit of steps 2 to 4, each run in a clean
  worktree, on a database built for it. The two runs killed the same mutants, by
  the same tests.

## 6. The evidence round

The slice's four steps share one round, made at `70f59d0`: the tree that holds them
all.
Step 3's note, §6, gives its records. At `a269852` itself, step 2's own tests were
run and passed; the whole suite was not.

## 7. Interpretations

Each is ours; none is reviewed.
1. **`reason` holds a word of ours:** the contract gives a string and names no
   vocabulary.
2. **A request never confirmed is urgent:** a match needs its date.
3. **A code without an English label is sent without that field,** because the
   contract gives a string and the table allows none.
