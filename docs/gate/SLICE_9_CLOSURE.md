# Slice 9 — Closure record

**Slice 9 — AI Assistance / Advanced Identity Signals**

**Status: closure proposed at `3b686d2` and NOT ACCEPTED (2026-12-26):** the user
decided that the deferred rows are delivered first (plan §11). Step 7 rewrites
this record. Within
the SALE scope only, with the limits of §1 and the deferred rows of §2. **None
of steps 1 to 4 has been independently reviewed.** A review may reopen any of
it.

**This is not a release authorization.** R-1 stays UNMET, a condition before
any real event, and K06 stays UNPROVEN.

**Slice 9 is not proposed as "every allowed row delivered":** two rows of the
allowed scope are not delivered (§2), and no language model is connected.

**Baseline:** Developer Handoff v1.0.3, technical pack v0.2.3, frozen.

**Plan:** `docs/gate/SLICE_9_PLAN.md`, revision 5.

---

## 0. On whose authority

The user's words of 2026-12-26: «أبدأ بكتابة خطة الشريحة 9 ومراجعتها وتنفيذها على
الوجه الامثل» ("start writing the plan of Slice 9, review it, and execute it in
the best way").

- **It covers** the plan, our own review of it (plan §9) and its execution.
- **It does not name the closure.** Closing a slice has been a decision of a
  review or of the user, so this record proposes and does not decide.
- **We do not read it as covering** R-1, K06, OQ8-1, a scope beyond SALE, a
  release, or a connection to an outside AI provider.

## 1. The limits the slice carries

1. **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`). Every text the extractor was
   tested on is synthetic and ours. **No accuracy figure is claimed.**
2. **K06 is UNPROVEN** (EN-02). The application role is a superuser and owns
   every table. `0010`'s refusals are trigger- and constraint-level, never
   counted as K06.
3. **G4-5R is open.** SALE only; a text that speaks of renting proposes no
   price.
4. **OQ8-1 is open:** `raw_text` capture is not widened. The extractor reads
   `observations.raw_text` only.
5. **The words shown beside a proposal rest on the stored text not changing.**
   No code path changes it; a superuser could.
6. **The narrative and the flags are computed at each read** and not stored.
7. **The narrative's Arabic wording is ours;** no native reviewer has read it.
8. **Identity blocking is unchanged:** a shared phone alone proposes no pair.
9. **The inventory of writes and imports reads the statements** under `src/`.
   It is not a guarantee against a superuser's writes.
10. **The results are ours.** No independent run exists.
11. **The earlier slices' records stay their trees' records.** Only
    `SLICE_8_EVIDENCE.md` was regenerated with each new bound run.
12. **Two older mutants no longer apply:** W4 and R3 of
    `mutate_slice4_step7.py`. Later slices moved the lines they name. Every
    other anchor of the mutation scripts is found on this tree.
13. **The container pauses at times,** once for 15 s in our runs. A pause
    failed one race test in step 2's first matrix run; six watches were
    widened to 30 s (step 3's note, §7). A longer pause could fail a run again.

## 2. Declared not delivered (plan §6)

| Row | Why |
|---|---|
| a language model, or any outside provider | needs a provider, a secret, a budget, and a decision on sending personal text abroad (Q9-1) |
| semantic candidate discovery | frozen deferral, Spec §28 |
| summaries of calls and messages | needs Q9-1; message content lives under its own consent (G7-9) |
| `CONSTRUCTION_STATE` | the registry seeds no option for it (Q9-2) |
| identical images as an identity signal | no operation stores an image (F9-4) |
| `rules-0.3.0` as the default | the default is the frozen contract's (Q9-3) |

## 3. The steps

| Step | Content | Code; bound run | Delivery note | Mutations (own script) |
|---|---|---|---|---|
| 1 | migration `0010`; the deterministic extractor; the proposal and decision service | `c630d77`; `a592fed` | `SLICE_9_STEP1_DELIVERY.md` | 72/72, and `0010` 31/31, each twice |
| 2 | the addendum's six operations; the narrative; the flags; the switch | `7592fdc`; `c8c0ad6` | `SLICE_9_STEP2_DELIVERY.md` | 55/55, twice |
| 3 | identity signals `rules-0.3.0` | `19a7f06`; `2971533` | `SLICE_9_STEP3_DELIVERY.md` | 19/19, twice |
| 4 | the closure evidence and this record | `3b686d2`; `ee1fde3` | this record | 16/16, twice |

**Step 4 adds no product code:** nothing under `src/` changes, so it has no
before record, as Slice 8's step 5 had none.

## 4. The acceptance conditions (plan §7), and where each is held

| Condition | Held by |
|---|---|
| the frozen language rules hold as tests | `SLICE_9_EVIDENCE.md` §1; `test_slice9_step1.py` |
| both tables append-only by SQL; the only writer is the service | step 1's `0010` tests and mutants; the evidence's §5 |
| an approval writes exactly one `DECLARED` claim with its trace, and changes nothing else | the evidence's §2, §3 |
| two decisions at once leave one | the evidence's §4 |
| 77 operations in the contract, the inventory and the policy table | `verify_policy_parity.py`; the evidence's §7 |
| positive and negative authorization for each operation | the authorization matrix (S9-2); the evidence's §4 |
| off means `503` and nothing written, and the core answers as before | the evidence's §4 |
| the narrative never holds a number from the match | the evidence's §1 (`test_a_real_match_is_narrated_without_a_number`) |
| `rules-0.1.0` answers as before; no merge | the evidence's §1, §2 |
| an unverified phone and an unconfirmed floor give no signal | `test_slice9_step3.py`; mutants V5 to V13 of step 3 |
| every row of the scope linked to a passing test, or listed as deferred | the evidence's §1, §2, §6 |

## 5. The evidence

| Evidence | Result | Record |
|---|---|---|
| Closure evidence (not a STOP GATE) | generated from the bound run; `slice9_evidence.py --check` exits 0 | `SLICE_9_EVIDENCE.md` (`0263b98`) |
| Suite | 5119 passed, 0 failed, 0 errors, 0 skipped; `bound` | `evidence/TEST-RUN-PROVENANCE.txt` (`ee1fde3`) |
| PostgreSQL gate | PASS | `evidence/gate-run.txt` (`4862f83`) |
| Authorization matrix | 5119/5119 (2260 distinct test functions) | `AUTHORIZATION_EVIDENCE_MATRIX.md` (`117a15b`) |
| Contract | the effective contract current; the same 77 operations in the contract, the inventory and the policy table | `generate_effective_contract.py --check`, `verify_policy_parity.py`, at `3b686d2` |
| Step 4 mutations | 16/16, twice, identical, at `3b686d2` | `evidence/SLICE9-STEP4-MUTATIONS(-REPEAT).txt` (`2076833`) |

- **The three runs were made at `3b686d2`,** the suite in the main tree, the
  matrix and the gate each in its own clean worktree. The commits after it
  touch `docs/` and `README.md` only.
- **The mutation records of steps 1 to 3 are their own trees' records.** They
  were not run again on this tree, except where a step's note says so.
- **These results are ours.** Nobody else has re-run them.

## 6. What building the slice corrected

- **The plan,** in four places (plan §9, rows 11 to 14).
- **An older mutation script,** which later code had stopped from running
  (step 3's note, §5).
- **The tests,** where a first mutation trial left a survivor: two in step 2,
  one in step 3. Each was a gap in a test, not a defect of the code.

## 7. Reserved for the user

- **The closure itself.**
- **Q9-1. Connect a language model?** Our recommendation: not before R-1 is met
  and OQ8-1 is decided.
- **Q9-2. Which options has `CONSTRUCTION_STATE`?** Master data, theirs to set.
- **Q9-3. Make `rules-0.3.0` the default?** Our recommendation: after real pairs
  have been reviewed.

## 8. Next

- **R-1 before any real event.**
- **K06's remedy** stays an independent condition before any release gate.
- **No code for Slice 10** before its plan is approved.
- **This is not a release authorization.**
