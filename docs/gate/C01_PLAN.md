# C01 — rent: build it, or take it out of the first release
## Comparison and plan — **revision 2**

**Status: APPROVED by the user on 2026-12-31, and carried out the same day (§11).** Asked whether they
agreed to option C "with its three decisions" and to carrying out its steps (stop publishing rent
offers, with the tests; the evidence round; the exception recorded in the inventory), the user answered
«موافق». So QC-1 (a), QC-2 (a) and QC-3 (a) are decided. It approves no release, no deployment and no
real message. Written and reviewed by us (§9), **not independently reviewed**. Sections 1 to 10 are as
proposed in revision 1; what they call "today" is the state before this approval.

**Goal:** let the user decide what happens to C01, the only scenario of sections A to H that is not
evidenced in full.

**Standing conditions, unchanged:** R-1 UNMET (no real event, deployment or secret); K06 PASS in the
test environment only; J03's legal review not done; OQ8-1 open; SALE only; no pull request; **not a
release authorization.**

**Recommendation: option C (§4).** Rent leaves the first release by a recorded decision, rent offers
stop being published, and rent requests and offers can still be recorded.

---

## 1. What the project's sources say

| Source (`docs/handoff/`) | Text |
|---|---|
| **Foundation Baseline v1.0, §6.1** | «نوع المعاملة: البيع/الشراء أولًا. الكراء يؤجل ما لم يظهر سبب تجريبي قوي لإدخاله.» |
| The same, §4.2 | «الكراء نشط لكنه سلوك تشغيلي مختلف عن البيع، لذلك يوصى بعدم إدخاله في MVP إذا أردنا تركيزًا حقيقيًا.» |
| The same, §18 | «لا نضيف الكراء والخدمات والتمويل لمجرد أنها موجودة لدى المنافسين.» |
| The same, §23 (decision log) | «حصر MVP في البيع/الشراء مبدئيًا», status **«توجيه مبدئي»**, 13-09-2026 |
| Red-team tests v0.2, C01 | "BUY request can evaluate SALE offers only. RENT request can evaluate RENT offers only." |
| The same, gate | "The implementation may pass Core Release Gate only when all A–H scenarios pass and all critical K scenarios pass." |
| The same, D01 | one property has two SALE offers "and RENT 70k/month. Each offer remains independent." |
| ADR-01; API contracts v0.2; Slice 2 | the request has an explicit `transaction_intent = BUY \| RENT` |
| File authority policy, §1 and §2 | product meaning is level 1 (the Foundation); release and acceptance are level 8. "Product semantics defer upward to the Foundation." "Do not silently resolve a contradiction." |
| Handoff Master v1.0.3, §13 | a change of meaning needs a Change Proposal and the product owner's decision **before** any edit |

**What follows from them:**

- **The two levels disagree.** The Foundation defers rent. The gate counts C01 whole, with no
  exception. On what the product covers, the Foundation is the higher authority.
- **The Foundation's word is provisional.** Most lines of its decision log say «مؤكد» (confirmed);
  this one says «توجيه مبدئي» (preliminary direction). It is a strong ground for leaving rent out,
  not a final prohibition.
- **It names the condition for bringing rent in:** a strong reason from experience. No such reason is
  recorded in this repository.
- **The structure must know rent all the same.** D01, ADR-01 and Slice 2 require that rent be
  recorded and kept apart from sale.

## 2. What was measured

On the development database, 2026-12-31, at `b671150`.

| # | Fact | How |
|---|---|---|
| M-1 | A request evaluates only offers of its own type, in both directions. For a BUY request, a property offered only for rent is reported, not evaluated | `test_slice4_step3`, existing, run again: passed |
| M-2 | A RENT run is refused with `422 MATCHING_INPUT_REFUSED`, naming G4-5R. **No run can produce a rent match** | `test_slice4_step7`, `test_slice8_step3`, existing |
| M-3 | **No column and no contract field says whether a rent amount is per month or per year,** on a request or on an offer | schema and contract read |
| M-4 | **A rent offer is published today.** `GET /public/properties` answered `RENT`, `asking_price_dzd: 40000`, with nothing saying per what | probe, removed after |
| M-5 | A customer's own RENT request with a budget of 480,000 is accepted (201), its budget `REQUIRED` by default, and nothing says it cannot be matched | the same probe |
| M-6 | If rent offers are no longer published (one condition, in a throwaway copy), 3 tests of 394 in the 8 files that touch the public list fail. None of them is about rent: each needed one more offer and happened to use a rent one | run in the copy |
| M-7 | Refusing to **record** rent would remove evidence already given: D01 needs a rent offer, and STOP GATE B is shown on a rent request | `test_red_team_gate.py`, `test_slice2_stop_gate_b.py` |

**M-4 is a fault whatever is decided:** a public price that can be read as monthly or yearly may
mislead by a factor of twelve.

## 3. The period of a rent, outside the project

| # | Source | What it says | What it gives us |
|---|---|---|---|
| S-1 | Law 07-05 of 13 May 2007, JORADP 2007 No. 31, Civil Code art. 467 | a lease is for a fixed duration "en contrepartie d'un loyer connu" | duration and rent are both essential |
| S-2 | The same, art. 467 bis | the lease is in writing with a certain date, "sous peine de nullité" | a rent operation differs from a sale |
| S-3 | The same, art. 498 | rent is paid "aux termes convenus" or, failing agreement, "aux termes fixés par l'usage local" | **the law fixes no period: it must be asked, not assumed** |
| S-4 | TSA, 6 August 2018, on Algiers | 40,000 DA per month, a year's advance demanded, so 480,000 DA in cash; an agent says "dans presque 100% des cas" | **the same home can honestly be stated as 40,000 or 480,000** |
| S-5 | Algérie360, 29 October 2026 | many owners demand several months in advance, sometimes a year | the practice is still reported |
| S-6 | RESO Data Dictionary 2.1 (United States standard) | `LeaseAmountFrequency`: "The frequency the LeaseAmount is paid (e.g., monthly, weekly, annual)." | a listing standard keeps the period in a field of its own |

**Limits.** S-1 to S-3 were read by us by automated text extraction, not by a lawyer; whether they
have been amended since was not searched. S-4 and S-5 are press, not statistics. **No source on
advance payment in Adrar was found.** S-6 is a comparison, not a rule that binds TURAB.

## 4. The three options

| | **A. Build rent** | **B. Let it run with the price unknown** | **C. Take it out of the first release** |
|---|---|---|---|
| What it is | the period becomes a field; rent is compared, reviewed, shared and reported like a sale | a rent run is accepted; its price is always UNKNOWN | a recorded decision; recording stays, publishing stops, evaluation stays refused |
| Decision G4-5R | must be made | stays open | stays open, with the reason |
| Migration | one | none | none |
| Contract | new fields on requests and offers | the meaning of one answer | none |
| Rules | a new price rule and a new score version, pinned | the same two, without a comparison | none |
| Other parts to extend | opportunity, sharing, phone decisions, pilot report, text extraction | the same, or a rent match stops half-way | none |
| C01 | evidenced in full | the letter only | **not evidenced: a recorded exception** |
| Can the gate be called met? | yes, if everything else holds | formally | **"met for SALE, with one recorded exception"**, never plain "met" |
| Agrees with the Foundation? | only with a recorded experimental reason, which is missing | no | **yes** |
| Main risk | the largest change to a core already evidenced, for a use nobody has shown | work that leads nowhere (below) | someone reads the exception as a pass |

**Why not B.** A request's budget is `REQUIRED` by default (M-5), and a REQUIRED unknown always blocks
(G4-4). So a rent run would almost always answer NEED_MORE_INFORMATION and ask staff for a fact the
system has no place to record. Where the budget is only PREFERRED, a match could become eligible with
its price never compared. That satisfies C01's sentence and serves no one.

**Why not A now.** It is sound work, and §6 keeps its design. But the Foundation asks for a reason
from experience first, and there has been no experience yet: no real request has been received. What a
rent match needs beyond a price (advance, duration, furnishing) is better learned from requests than
guessed.

**Why C.** It follows the higher document, changes least, repairs M-4, and loses nothing: rent demand
can be recorded, which is how the missing reason would appear.

## 5. Decisions asked

| # | Question | Options | Recommended |
|---|---|---|---|
| **QC-1** | What happens to rent? | (a) out of the first release, option C · (b) built, option A · (c) price unknown, option B | **(a)** |
| **QC-2** | If out: what of recording rent? | (a) requests and offers are still recorded; rent offers are not published · (b) new rent requests are refused too · (c) nothing changes, M-4 included | **(a)**. (b) costs STOP GATE B's evidence and hides the demand; (c) leaves a misleading price in public |
| **QC-3** | How is the gate reported afterwards? | (a) "met for SALE in the test environment, with one recorded exception: C01's rent half" · (b) "not met" until rent is built | **(a)**, with the exception in the same sentence every time |

**What QC-1 (a) means for the gate.** The frozen test file is not edited; it still has no exception.
The user, as product owner, decides that the first release is judged on SALE. That is a change in how
the gate is applied, recorded as such, and not a proof that C01 passes.

**A limit of QC-2 (a).** A person whose rent request is recorded must be told that rent is not served
yet. No screen exists to say it. It becomes a condition of the first interface, and until then of the
staff member who records the request.

### The Change Proposal (Handoff Master §13), for QC-1 (a)

1. **Problem:** the acceptance gate counts a transaction the Foundation defers.
2. **Why today's design is not enough:** rent is refused at evaluation but published without a period,
   and the gate has no way to state a scope.
3. **Effect:** Foundation none; data model none; API contract none (the public list may already hold
   any set of offers); migration none; tests: three adjusted, new ones in §7.
4. **Design Ledger class:** *Defer* for rent; *Prepare* for its structure, which stays.
5. **Risks:** the exception mistaken for a pass; a property offered only for rent disappears from the
   public list, and interest in it can no longer be registered.
6. **Decision:** the user's, before any edit.

**When rent comes back.** The user reopens it by a new decision. The figure to look at is how many
rent requests were recorded beside the purchase requests, which one query on `requests` gives. No
threshold is proposed: any number written today would be invented.

## 6. If the user chooses A: the design

Outline only; it would become its own plan revision before any code.

- **The period is a field:** `rent_period`, `MONTH` or `YEAR`, on a rent request's budget and on a
  rent offer. Never guessed from the size of the amount (S-4).
- **Comparison:** twelve times a monthly amount against a yearly one, in whole dinars, so nothing is
  rounded.
- **A rent with no period:** UNKNOWN, with a task to ask. Rows already recorded stay without one.
- **The table of G4-5 applies,** without the seller's expectation, which exists for SALE only.
- **Publishing:** a rent offer is published only with its period.
- **Steps:** (1) migration, contract and entry; (2) price rule, score and explanation, in new pinned
  versions; (3) review, opportunity, sharing, phone decisions and pilot report; (4) deliberate faults,
  whole suite and evidence.
- **Not covered:** advance, duration, furnishing, short stays, and an owner's willingness to let.

## 7. If the user chooses C: the steps

**Step 1. Rent is no longer published.**

- *File:* `src/turab/services/public_listing.py`, the one query `_LISTABLE_OFFERS`, which serves both
  the public list and the check made when interest is registered.
- *Tests written first,* in `tests/test_slice3_public.py`, `tests/test_slice8_step4.py` and
  `tests/test_slice4_step3.py`:
  - `test_a_rent_offer_is_not_published`: a property with a consented SALE offer and a consented RENT
    offer lists the SALE offer alone;
  - `test_a_property_offered_only_for_rent_is_absent_from_the_public_list`;
  - `test_interest_in_a_property_offered_only_for_rent_is_refused_like_an_unlisted_one`: `404`, and
    nothing written;
  - `test_the_schema_refuses_a_rent_match_on_a_sale_offer`: the direction of the database's own guard
    that has no test today.
- *Adjusted:* the three tests of M-6 use a SALE offer in place of the rent one. What each proves does not change.
- *Unchanged and run again:* D01, STOP GATE B, and the refusal of a rent run.

**Step 2. The evidence round.** Deliberate faults for step 1 (the condition removed, reversed, or
applied to only one of its two uses); the whole suite; the bound run; the matrix, K06 and gate checks;
GitHub's run on the same commit.

**Step 3. The record.** This file's decisions; `RELEASE_GATE_INVENTORY.md` revision 7, where C01 reads
**"Exception by the user's decision; the rent half not built"** and is counted apart from the evidenced
scenarios; G4-5R marked deferred in `SLICE_4_PLAN.md`; the README's scope line. **The gate's new
sentence is written only after step 2 passes.**

## 8. What this plan would not do

- It builds no rent evaluation, and does not decide G4-5R.
- It edits nothing in `docs/handoff/`.
- It deletes no recorded rent request or offer.
- It authorizes no release, deployment, real message or real event. R-1, K06 on the deployed server and
  J03's four legal questions remain, whatever is chosen here.

## 9. Our own review, before this revision was committed

| # | The easy reading | Why not | Settled as |
|---|---|---|---|
| 1 | C01 already passes: no rent request ever evaluated a sale offer | true of the separation (M-1), but a rent request evaluates nothing at all, so its half is not shown | C01 stays partial |
| 2 | the Foundation settles it, so no decision is needed | its line is "preliminary", and the policy forbids resolving a contradiction silently | QC-1 is asked |
| 3 | treat every rent as monthly, as D01 does | D01 speaks of one example offer; S-3 leaves the period to the parties, and S-4 shows one rent stated both ways | a field, in A |
| 4 | out of scope means refusing to record rent | it would remove evidence of D01 and STOP GATE B (M-7) | QC-2 (a) |
| 5 | out of scope means changing nothing | a price without a period stays public (M-4) | step 1 |
| 6 | keep the offer public and hide its price | the public would still be shown something not served | not published at all |
| 7 | propose a number of rent requests that would reopen the question | no source gives one | none proposed |

**Coverage.** C01's first sentence: evidenced already. Its second: built in A, excepted in C. No option
is described as closing it for free.

## 10. Sources

- `docs/handoff/01_PRODUCT_BASELINE/TURAB_Foundation_Baseline_v1.0_FINAL.docx`, §4.2, §6.1, §18, §23
- `docs/handoff/00_START_HERE/FILE_AUTHORITY_AND_VERSION_POLICY.md`;
  `TURAB_Developer_Handoff_Master_v1.0.3.md`, §13
- `docs/handoff/07_QA_ACCEPTANCE/RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`, C01, D01 and the gate
- `docs/gate/SLICE_4_PLAN.md`, G4-4, G4-5 and G4-5R
- Law 07-05, JORADP 2007 No. 31: `https://www.joradp.dz/FTP/jo-francais/2007/F2007031.pdf`
- TSA, "La face cachée du marché de la location à Alger", 2018-08-06:
  `https://www.tsa-algerie.com/la-face-cachee-du-marche-de-la-location-a-alger/`
- Algérie360, "Location en Algérie : bail, préavis et droits", 2026-10-29:
  `https://www.algerie360.com/location-logement-algerie-bail-droits/`
- RESO Data Dictionary 2.1: `https://dd.reso.org/DD2.1/Property/LeaseAmountFrequency/`

## 11. What was carried out, and its evidence

| Step | Done | Evidence |
|---|---|---|
| 1 | one condition in `_LISTABLE_OFFERS`: SALE offers only. It serves the public list and the check made when an interest is registered | two tests in `test_slice3_public.py`; one case, "offered only for rent", in the two eligibility tests of `test_slice8_step4.py`; one test of the database's guard in `test_slice4_step3.py` |
| 2 | 47 deliberate faults, none survived; the whole suite; the bound run; the gate, matrix and K06 checks | `evidence/C01-MUTATIONS.txt`, `evidence/TEST-RUN-PROVENANCE.txt` |
| 3 | the inventory's revision 7; G4-5R marked deferred in `SLICE_4_PLAN.md`; the Design Ledger's DL-14; the README | those files |

- **The tests of the new rule failed first** on the old code, for the expected reason. The test of the
  database's guard passed at once, because the guard existed; removing the guard made it fail.
- **A difference from §7:** the interest test is a new case of an existing test, which already compares
  the answer with an absent property's, for a customer and for staff, and checks that nothing is
  written. No separate test was written.
- **The contract did not change.**
- **The bound run** at `41579a1`: 6374 passed, none failed or skipped. All of it is ours: **not
  independently reviewed**.
- **What remains of rent:** requests and offers are recorded; a rent run is refused, naming G4-5R; no
  rent price is public.
