# Slice 8 — Closure record

**Slice 8 — External Acquisition / Assisted Entry / Self-service**

**Status: Slice 8 is closed at `d7b0532` UNDER THE DELEGATION of
2026-12-18, not by a review.** Within the SALE scope only, with the limits
of §1 and the deferred rows of §2. **None of steps 1 to 6 has been
independently reviewed.** A review may reopen any of it.

**The closure was accepted by the user on 2026-12-25** (§0.1), and step 7
(Q-C4) and step 8 were delivered after it (§8, §9).

**This is not a release authorization.** R-1 stays UNMET, a condition before
any real event, and K06 stays UNPROVEN.

**Slice 8 does not close as "all six deliverables delivered"** (plan §0.4):
§2 lists what is declared not delivered.

**Baseline:** Developer Handoff v1.0.3, technical pack v0.2.3, frozen.

**Plan:** `docs/gate/SLICE_8_PLAN.md`; revision 18 (`d28a525`) records step
6, revision 19 this record.

---

## 0. On whose authority

The closures of Slices 3 to 7 were decisions of a review. **This one is not.**
It rests on the user's words of 2026-12-18, recorded in plan revision 12:

> «واصل بدون توقف ولا تسألني في كل خطوة فانا اعطيك كل الاذونات والصلاحيات
> لنهاء العمل»
> ("continue without stopping and do not ask me at each step; I give you all
> the permissions and authority to finish the work")

and on their repetition of 2026-12-25: «واصل دون توقف / راجع حسب ما هةو أفضل»
("continue without stopping / review as you judge best").

- **The plan's table of the delegation names steps 1 to 5 and Q-C3, not the
  closure.** Reading "to finish the work" as covering this record is **our
  interpretation**.
- **What a review decided before the delegation:** the plan's basis, the
  Delta and `0009` approved to proceed (review of `5054bd0`), the
  preparatory step `add_all_of` closed (review of `f77f8aa`).
- **What the delegation decided:** P2 accepted, CORRECTION-009 approved,
  Q-C3, steps 1 to 5.
- **What it cannot cover:** R-1, K06, OQ8-1, a scope beyond SALE, a release.

### 0.1 The closure accepted (2026-12-25)

Asked, with this record's limits before them, whether they accept the
slice's closure and whether Q-C4 should be applied, the user answered:

> «1- نعم / 2- نعم» ("1- yes / 2- yes")

- **The closure now rests on that acceptance,** no longer on our reading of
  the delegation alone.
- **It is a decision, not a review of the code:** the answer states no check
  made and no run repeated. "Not independently reviewed" stays true of steps
  1 to 8, and the results stay ours.

## 1. The limits the slice carries

**From the plan (§0.3):**
1. **R-1 is UNMET** (`R1_CLOSURE_RECORD.md`). No real WhatsApp event may be
   received. A contact attempt by WhatsApp is recorded by staff, never
   received.
2. **K06 is UNPROVEN** (EN-02). The application role is a superuser and owns
   every table. `0009`'s refusals are trigger- and constraint-level, never
   counted as K06.
3. **G4-5R is open.** The scope is SALE only.
4. **G3-10's decisions hold:** PROPERTY conversion stays refused (Q-2 (b));
   a conversion schema only by an approved change (CORRECTION-009).
5. **G3-2 is open:** `POST /records/claim` with a PROPERTY fails closed.
6. **D7 / CORRECTION-001:** `POST /parties` is ADMIN and OPERATOR only.
7. **DL-07:** nothing in TURAB creates a `user_accounts` row, binds an
   account to a party, or sets its login contact point. Accounts exist only
   through fixtures.
8. **Slice 3's publication rule** and the precautionary R6-P1 stand,
   accepted "for now".
9. **The frozen unpaged queue is not for operational volume** (G3-10 Q-8).
   The paged operation, `GET /backoffice/queues/external-leads/page`, is the
   operating path.

**Found or kept in this slice:**

10. **OQ8-1 is open:** `raw_text` capture is not widened.
11. **`CONSENTED` is history, never evidence.** Every conversion reads the
    grant again under `FOR SHARE`.
12. **Removed after the closure.** At the closure, `POST
    /requests/{id}/criteria` rounded the numbers it stored (step 7 removed
    it), and `GET /requests/{id}` showed stored numbers through doubles (step
    8 removed it).
13. **The writes' inventory reads the application's statements** under
    `src/`. It is not a guarantee against a superuser's writes.
14. **The results are ours.** No independent run exists.
15. **The earlier slices' records stay their trees' records:**
    `SLICE_3_STOP_GATE_C.md`, `SLICE_5_STOP_GATE_E.md`, `SLICE_6_EVIDENCE.md`
    and `SLICE_7_EVIDENCE.md` are not regenerated.

## 2. Declared not delivered (plan §0.4)

> **Since 2026-12-29** two of these rows are built, outside this slice and on the user's
> approval of `C02_A03_PLAN.md`: the PROPERTY entry after consent (red-team A03) and the
> INTEREST → REQUEST conversion (red-team C02). §1's limit 4 no longer holds for Q-2 (b). The
> table is kept as the slice was closed.

| Row | Why |
|---|---|
| assisted PROPERTY entry after consent | PROPERTY conversion stays refused (G3-10 Q-2 (b)); no relation path is decided |
| self-service create | works only for accounts nothing in TURAB can create (DL-07) |
| self-service PROPERTY claim | G3-2 |
| INTEREST → REQUEST conversion | G8-8: it does not exist; mandatory test 2 holds because of that |
| mandatory test 3 for a PROPERTY | G3-2 |

## 3. The steps

| Step | Content | Commits; bound run | Delivery note | Mutations (own script) |
|---|---|---|---|---|
| 1 | migration `0009`; the attempts record and the status machine | `a903973` to `fb5556a`; `2a8b1c3` | `SLICE_8_STEP1_DELIVERY.md` | `0009` 42/42 and the service 29/29, each twice |
| 2 | the addendum's four operations: attempts, status, Call Brief, paged queue | `422035a` to `d85da61`; `49ddeac` | `SLICE_8_STEP2_DELIVERY.md` | 51/51, twice |
| 3 | the REQUEST conversion with CORRECTION-009; Q-C2 | `c418dc7` to `0027876`; `c4a3a80` | `SLICE_8_STEP3_DELIVERY.md` | 40/40, twice |
| 4 | Direct Interest (G8-7) | `095981d` to `1e6f4c3`; `2aa0773` | `SLICE_8_STEP4_DELIVERY.md` | 18/18, twice |
| 5 | the mandatory tests end to end; the closure evidence | `d53b26c` to `8f85fcf`; `c9990a1` | `SLICE_8_STEP5_DELIVERY.md` | 23/23, twice |
| 6 | Q-C3: exact parsing on four routes; three defects of step 3's conversion | `a1b53dd` to `c335cef`; `be738ce` | `SLICE_8_STEP6_DELIVERY.md` | 14/14, twice |

Before them, the preparatory steps `add_all_of` (closed in the review of
`f77f8aa`) and P2, exact numbers (accepted under the delegation).

**Step 6 corrected step 3's delivered conversion:** it accepted a body not
declared JSON, and answered `500` for numbers no `jsonb` can hold. Step 3's
own evidence had not shown it.

## 4. The acceptance conditions (plan §7), and where each is held

| # | Condition | Held by | Not claimed |
|---|---|---|---|
| 1 | the four mandatory tests pass, a mutation pair killing each guard | `SLICE_8_EVIDENCE.md` §1 and §4; the steps' mutation records | test 3 for a PROPERTY (§2) |
| 2 | no active PROPERTY or REQUEST from a lead without contact and consent | §4 row 2, and §5: the only callers that create a request or a property | a superuser's writes (limit 13) |
| 3 | no REQUEST from an interest implicitly | §4 row 3 | the explicit conversion (§2) |
| 4 | no duplicate on claim | §4 row 4 | a PROPERTY claim (§2) |
| 5 | no floor field in a new projection (K03) | §4 row 5 | — |
| 6 | every new operation in an approved addendum bound by digest | §4 row 6, §7 | — |
| 6a | every conversion re-checks the grant under `FOR SHARE` | §4 row 6a, §2's races | — |
| 6b | not eligible and absent are one answer | §4 row 6b | — |
| 6c | the deferred rows listed as limits | §2 of this record; the evidence's §6 | — |
| 7 | the limits of §0.3 carried | §1 of this record | — |
| 8 | not a release authorization | stated here | — |

## 5. The evidence the slice was closed on

(The evidence of the present tree is in §9.)

**The tree with source fingerprint `a5951846…21dd5`.** The commits after the evidence
round touch `docs/` and `README.md` only.

| Evidence | Result | Record |
|---|---|---|
| Closure evidence (not a STOP GATE) | generated from the bound run; `slice8_evidence.py --check` exits 0 | `SLICE_8_EVIDENCE.md` (`f279d38`) |
| Suite | 4452 passed, 0 failed, 0 errors, 0 skipped; `bound` | `evidence/TEST-RUN-PROVENANCE.txt` (`be738ce`) |
| The run's destination and server | `host=127.0.0.1 port=5432 dbname=turab_authz_test`; system identifier `7710960827700648775` | the same |
| PostgreSQL gate | PASS | `evidence/gate-run.txt` (`bdab137`) |
| Contract | the effective contract current; the same 71 operations in the contract, the inventory and the policy table | `generate_effective_contract.py --check`, `verify_policy_parity.py`, run at `d7b0532`'s tree |
| Authorization matrix | 227 rules; 4452/4452 | `AUTHORIZATION_EVIDENCE_MATRIX.md` (`c7198e7`) |
| Step 6 mutations | 14/14, and two older scripts re-run (25/25, 16/16), each twice, identical, at `52a85c0` | `evidence/SLICE8-STEP6-*MUTATIONS*.txt` (`c335cef`) |

**The mutation records of steps 1 to 5 are their own trees' records.** They
were not run again on this tree, except where a step's note says so.

**These results are ours.** Nobody else has re-run them.

## 6. What a review would decide

- each step accepted under the delegation, and steps 7 and 8;
- the interpretations each delivery note lists.

## 7. Next

- **R-1 before any real event.**
- **K06's remedy** stays an independent condition before any release gate.
- **No code for a next slice** before its plan is approved.
- **This is not a release authorization.**

## 8. After the closure: step 7 (Q-C4)

`SLICE_8_STEP7_DELIVERY.md`; `cd35d86` to `3c1a8eb`. Not independently
reviewed.

- **`POST /requests/{id}/criteria` parses its body exactly,** the fifth route
  and the last with a `JsonInteger`.
- **It corrects a defect steps 3 and 6 delivered,** which this record did not
  know at the closure: a criterion beyond a double's range, written with a
  fraction, was stored, and every later read of that request answered `500`.
- **The evidence of step 7's tree** (source fingerprint
  `9840308d…6ea60`): matrix 4523/4523 (`bd58b80`); PostgreSQL gate PASS
  (`0dd265a`); suite 4523 passed, 0 failed, 0 errors, 0 skipped, `bound`
  (`6863bf9`); `SLICE_8_EVIDENCE.md` regenerated, `--check` exits 0
  (`3c1a8eb`); step 7's mutations 6/6, twice.

## 9. After the closure: step 8

`SLICE_8_STEP8_DELIVERY.md`; `1d49b9c` to `911a0f4`. Our recommendation, which
the user followed on 2026-12-26; not independently reviewed.

- **`GET /requests/{id}` shows a number as it is stored:** a criterion's
  value, and in the provenance the value recorded and the one replaced.
- **The evidence of the present tree** (source fingerprint
  `2979165d…96256`): matrix 4543/4543 (`f42b6f6`); PostgreSQL gate PASS
  (`a9cce96`); suite 4543 passed, 0 failed, 0 errors, 0 skipped, `bound`
  (`10d4aa6`); `SLICE_8_EVIDENCE.md` regenerated, `--check` exits 0
  (`911a0f4`); step 8's mutations 5/5, twice. `evidence/TEST-RUN-PROVENANCE.txt`
  and `gate-run.txt` hold these runs; the earlier ones are in the git history.
