# Slice 9 · step 1 — the proposals' record, the extractor, the service

**Scope, and on whose authority.** Plan §7, step 1, under the user's order of
2026-12-26: «أبدأ بكتابة خطة الشريحة 9 ومراجعتها وتنفيذها على الوجه الامثل»
("start writing the plan of Slice 9, review it, and execute it in the best
way"). It is not read as covering R-1, K06, OQ8-1, a scope beyond SALE, a
release, or a connection to an outside AI provider.

**Status: delivered, not independently reviewed.** Nobody but us has read its
code or re-run PostgreSQL, the suite or the mutations. The numbers below are
ours, bound to the tree.

**What does not change:**
- **R-1 UNMET:** no real event, no deployment, no secret;
- **K06 UNPROVEN:** a database guard is not counted as K06;
- **OQ8-1:** `raw_text` capture is not widened;
- **SALE only;**
- **not a release authorization.**

**Commits:**
- `c630d77`: the step's code, its tests, its two mutation scripts;
- `6e35632`: the before record (§5) and the mutation records (§6);
- `4f185e5`, `bbadeb8`, `a592fed`: the evidence round (§7);
- `b038a44`: Slice 8's closure evidence, regenerated from the new bound run;
- then this note, plan revision 2, the Contract Delta corrected, the hashes.

---

## 1. Migration `0010_ai_proposals`

- **`ai_proposals`:** what the extractor read, with every trace field of the
  Spec's §17.3. The words are not copied, only where they stand in the text.
- **`ai_proposal_decisions`:** the one human decision on each proposal.
- **Both are append-only and audited on insert.** A trigger refuses to approve
  a proposal with no single value.
- **Four reason codes** of a new category, `AI_PROPOSAL`; no free text.
- **The downgrade is refused** while a proposal exists.
- **The ledger** (`db/gate/migration_deltas.py`) declares 51 objects for `0010`,
  each with its digest, a reason and its proving tests.

## 2. The extractor, `src/turab/assistance/extract.py`

**It is not a language model.** It is a pure, versioned set of rules for Arabic
and French advertisements: the same text always gives the same proposals.

- **Two readings are never settled by the machine:** «3 مليار» with no unit
  gives one ambiguous proposal holding both amounts. A person corrects it.
- **Phone numbers are blanked before anything is read,** so the words shown to
  a person never hold one.
- **What it proposes nothing about:** a rent, a negated document, a shell, a
  place it does not know, a number written in words it does not know.
- **Its confidence says how explicit the words are.** It is not a probability,
  and no gate and no score reads it.

## 3. The service, `src/turab/services/ai_proposals.py`

- **`propose`** stores what was read about one property. Asked again, it
  writes no second row.
- **`decide`** records a person's final decision, taken under a lock: two
  people at once leave one decision.
- **Only an approved or corrected ATTRIBUTE writes anything else:** one claim,
  born `DECLARED`. An approved price, area or location changes nothing.
- **`listed`** cuts the words from the stored text at the read, and compares
  the proposal with the property's present value.

**No route yet:** nothing here is reachable over HTTP until step 2.

## 4. Limits

- **The quality of the reading is not measured.** The texts are synthetic and
  ours; there is no real corpus (R-1). We claim no accuracy figure.
- **The words shown rest on the stored text not changing** after the proposal.
  No code path changes `raw_text`.
- **`CONSTRUCTION_STATE` is never proposed:** the registry seeds no option for
  it (Q9-2).

## 5. The before record

`evidence/SLICE9-STEP1-BEFORE.txt`, at `a653e5e` in isolated worktrees, twice,
identical: **339 failed, 0 passed, 0 errors.** Every failure says that the
step's module, table or code does not exist. The record shows that nothing
existed before; the mutations show what the tests can tell apart.

## 6. Mutations

| Script | Mutants | Kills | Records |
|---|---|---|---|
| `db/dev/mutate_slice9_step1.py`, whole | 72 | **72/72**, twice | `SLICE9-STEP1-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0010.py`, whole | 31 | **31/31**, twice | `SLICE9-STEP1-0010-MUTATIONS(-REPEAT).txt` |
| `db/dev/mutate_0009.py`, A1, A2, G1 to G6 | 8 | **8/8**, twice | `SLICE9-STEP1-RERUN-0009-MUTATIONS(-REPEAT).txt` |

- **Why 0009 is re-run:** this step pins `0009`'s scratch tests to revision
  `0009`, now that head is `0010`. The eight mutants are those of the tests
  whose text changed.
- **All ran at `c630d77`,** the two runs of each in two clean worktrees with
  separate databases, at the same time. The outcomes are identical.

## 7. The evidence round

| Record | Result | Commit |
|---|---|---|
| Authorization matrix | **4886/4886** (2172 distinct test functions) | `4f185e5` |
| PostgreSQL gate | **PASS** | `bbadeb8` |
| Suite (`record_test_run.py`) | tests=4886, failures=0, errors=0, skipped=0; `run_binding`: **`bound`** | `a592fed` |

- **The three runs were made at `c630d77`,** the suite in the main tree, the
  matrix and the gate each in its own clean worktree, every scratch database
  separate. The commits after it touch `docs/` and `README.md` only.
- **343 tests more than Slice 8 step 8's 4543:** the step's 339, and the two
  that `test_mutation_tools.py` runs on each of the two mutation scripts.
- **`slice8_evidence.py`** is regenerated from this run; `--check` exits 0. The
  evidence files of Slices 6 and 7 stay bound to their own closures.
- **No matrix rule is added:** the step adds no operation.

## 8. Interpretations

Each is ours; none is reviewed.
1. **Land and built area are two kinds** (plan §9, row 11), so that a text
   giving both keeps both.
2. **An extracted price is not compared with the property's:** the stored
   price belongs to an offer and may be private; the list shows no comparison
   for it.
3. **A corrected value is the person's claim,** so its claim carries no
   extractor name and no confidence.
