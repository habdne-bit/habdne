# Slice 9 — Closure record

**Slice 9 — AI Assistance / Advanced Identity Signals**

**Status: Slice 9 is closed at `2976163` on the user's order of 2026-12-26
(§0), not by a review.** Within the SALE scope only, with the limits of §1.
**None of steps 1 to 7 has been independently reviewed.** A review may reopen
any of it.

**This is not a release authorization.** R-1 stays UNMET, a condition before
any real event, and K06 stays UNPROVEN.

**Every row of the allowed scope is delivered** (`SLICE_9_EVIDENCE.md` §1). **No
language model is connected:** the user chose the layer ready and connected to
nothing (§2).

**Baseline:** Developer Handoff v1.0.3, technical pack v0.2.3, frozen.

**Plan:** `docs/gate/SLICE_9_PLAN.md`; revision 9 records this closure.

---

## 0. On whose authority

- **The slice:** «أبدأ بكتابة خطة الشريحة 9 ومراجعتها وتنفيذها على الوجه الامثل»
  ("start writing the plan of Slice 9, review it, and execute it in the best
  way"), 2026-12-26.
- **The closure:** proposed at `3b686d2` with six rows not delivered, and not
  accepted. The user answered on 2026-12-26: «لا، نقفل كل البنود المؤجلة ثم
  نغلق الشريحة ٩ تماما» ("no, we complete all the deferred rows, then close
  Slice 9 completely"). The rows are delivered (§2), so this record closes the
  slice.
- **We do not read it as covering** R-1, K06, OQ8-1, a scope beyond SALE, a
  release, or a connection to an outside AI provider.

## 1. The limits the slice carries

1. **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`). Every text and image tested on is
   synthetic and ours. **No accuracy figure is claimed.**
2. **K06 is UNPROVEN** (EN-02). The application role is a superuser and owns
   every table. `0010`'s and `0011`'s refusals are trigger- and
   constraint-level, never counted as K06.
3. **G4-5R is open.** SALE only; a text that speaks of renting proposes no
   price.
4. **OQ8-1 is open:** `raw_text` capture is not widened.
5. **No language model is connected.** The layer was tested with stand-ins
   written in the tests; how well a real one would read is not known (step 6's
   note, §4).
6. **"Identical images" means the same bytes.** A copy compressed again by a
   messaging service is another file.
7. **Discovery finds what its vocabulary lists.** pgvector, pg_trgm and a
   perceptual image hash stay "Optimization later, only after real data justify
   it" (Spec §26 (I)); none is a row of the allowed scope.
8. **The words shown beside a proposal rest on the stored text not changing.**
   No code path changes it; a superuser could.
9. **The narrative, the flags, discovery and a summary are computed at each
   read** and not stored.
10. **The Arabic wording and vocabulary are ours;** no native reviewer has read
    them.
11. **Identity blocking is unchanged:** a shared phone or image alone proposes
    no pair.
12. **The inventory of writes and imports reads the statements** under `src/`.
    It is not a guarantee against a superuser's writes.
13. **The results are ours.** No independent run exists.
14. **The earlier slices' records stay their trees' records.** Only
    `SLICE_8_EVIDENCE.md` was regenerated with each new bound run.
15. **Two older mutants no longer apply:** W4 and R3 of
    `mutate_slice4_step7.py`. Later slices moved the lines they name.
16. **The container pauses at times,** once for 15 s in our runs. A pause
    longer than 30 s could fail a race test.

## 2. The rows once deferred (plan §6), and what became of them

| Row | Now |
|---|---|
| a language model, or any outside provider | **the layer delivered, connected to nothing** (step 6), as the user chose on Q9-1. Connecting one waits for R-1 and is a decision of its own |
| semantic candidate discovery | delivered (step 6) |
| summaries of calls and messages | delivered, by the rules (step 6) |
| `CONSTRUCTION_STATE` | delivered, with the user's four options (step 5; Q9-2) |
| identical images as an identity signal | delivered (step 5) |
| `rules-0.3.0` as the default | delivered, by CORRECTION-010 (step 5; Q9-3) |
| RENT | not delivered: outside the baseline's SALE scope, never a row of this slice |

## 3. The steps

| Step | Content | Code; bound run | Delivery note | Mutations (own script) |
|---|---|---|---|---|
| 1 | migration `0010`; the deterministic extractor; the proposal and decision service | `c630d77`; `a592fed` | `SLICE_9_STEP1_DELIVERY.md` | 72/72, and `0010` 31/31, each twice |
| 2 | the addendum's six operations; the narrative; the flags; the switch | `7592fdc`; `c8c0ad6` | `SLICE_9_STEP2_DELIVERY.md` | 55/55, twice |
| 3 | identity signals `rules-0.3.0` | `19a7f06`; `2971533` | `SLICE_9_STEP3_DELIVERY.md` | 19/19, twice |
| 4 | the closure evidence; the closure proposed | `3b686d2`; `ee1fde3` | this record's first text | 16/16, twice |
| 5 | migration `0011`; the state of construction; identical images; the default | `5f19e5b`; `5913e74` | `SLICE_9_STEP5_DELIVERY.md` | 27/27, `0011` 20/20, CORRECTION-010 6/6, each twice |
| 6 | discovery; a thread's summary; the provider layer | `2976163`; `d8fc9a5` | `SLICE_9_STEP6_DELIVERY.md` | 65/65, twice |
| 7 | the closure evidence with no deferred row; this record | `2976163`; `d8fc9a5` | this record | 18/18, twice |

**Step 7 has no round of its own.** Its code, the evidence's generator, was
committed with step 6's, so step 6's bound run, matrix, gate and mutations are
of the same tree. What follows that commit touches `docs/` and `README.md`
only.

## 4. The acceptance conditions (plan §7, §11.5), and where each is held

| Condition | Held by |
|---|---|
| the frozen language rules hold as tests | the evidence's §1; `test_slice9_step1.py` |
| both proposal tables and the image table append-only by SQL; their only writers are their services | the tests and mutants of `0010` and `0011`; the evidence's §5 |
| an approval writes exactly one `DECLARED` claim with its trace, and changes nothing else | the evidence's §2, §3 |
| two people at once leave one decision, one image | the evidence's §4 |
| 80 operations in the contract, the inventory and the policy table | `verify_policy_parity.py`; the evidence's §7 |
| positive and negative authorization for each operation | the authorization matrix (S9-2, S9-5, S9-6) |
| off means `503` and nothing written, and the core answers as before | the evidence's §4 |
| the narrative never holds a number from the match | the evidence's §1 |
| `rules-0.1.0` answers by name as before; no merge | the evidence's §1, §2 |
| one common image is no evidence, two are; no image byte is stored | the evidence's §1, §4 |
| a property that fails a REQUIRED criterion never appears in discovery | the evidence's §1 |
| no body is read without a consent in force | the evidence's §1 |
| no provider is connected, and a stand-in's false answers write nothing false | the evidence's §4, §5 |
| every row of the scope linked to a passing test | the evidence's §1; the generator fails otherwise |

## 5. The evidence

| Evidence | Result | Record |
|---|---|---|
| Closure evidence (not a STOP GATE) | generated from the bound run; `slice9_evidence.py --check` exits 0 | `SLICE_9_EVIDENCE.md` (`f13c2fc`) |
| Suite | 5442 passed, 0 failed, 0 errors, 0 skipped; `bound` | `evidence/TEST-RUN-PROVENANCE.txt` (`d8fc9a5`) |
| PostgreSQL gate | PASS | `evidence/gate-run.txt` (`e1e8a0d`) |
| Authorization matrix | 5442/5442 (2358 distinct test functions) | `AUTHORIZATION_EVIDENCE_MATRIX.md` (`42b5549`) |
| Contract | the effective contract current; the same 80 operations in the contract, the inventory and the policy table | `generate_effective_contract.py --check`, `verify_policy_parity.py`, at `2976163` |

- **The mutation records of the earlier steps are their own trees' records,**
  except where a later step's note says they were run again.
- **These results are ours.** Nobody else has re-run them.

## 6. What building the slice corrected

- **The plan and its two Contract Deltas,** in nine places (plan §9, rows 11 to
  14; §11.6, rows 24 to 28).
- **Two older mutation scripts,** which later code had stopped from running
  (step 3's note, §5; step 6's note, §6).
- **The tests,** where a mutant survived: two in step 2, one in step 3, one in
  step 5's first round (stopped, and not evidence), six in step 6's trial. Each
  was a gap in a test, not a defect of the code.

- **A statement of ours:** step 3's note said its mutation pairs were identical;
  one mutant's were not. Corrected in place, and the cause removed (steps 5 and
  6's notes).

## 7. Reserved for the user

- **Connecting a real provider:** which one, its key, its budget, and whether
  personal text may be sent outside the system. Our recommendation: not before
  R-1 is met and OQ8-1 is decided.
- **OQ8-1,** as before.

## 8. Next

- **R-1 before any real event.**
- **K06's remedy** stays an independent condition before any release gate.
- **No code for Slice 10** before its plan is approved.
- **This is not a release authorization.**
