# Slice 9 — AI Assistance / Advanced Identity Signals
## Implementation plan — **revision 9**

**Status: revision 9. All seven steps delivered; Slice 9 is closed on the user's
order of 2026-12-26 (`SLICE_9_CLOSURE.md`), not by a review. Written, reviewed by us (§9) and
authorized for execution by the user on 2026-12-26:** «أبدأ بكتابة خطة الشريحة 9 ومراجعتها
وتنفيذها على الوجه الامثل» ("start writing the plan of Slice 9, review it, and
execute it in the best way"). The review is ours. **Nothing here is
independently reviewed.**

**Standing conditions, unchanged:** R-1 UNMET (no real event, no deployment,
no secret); K06 UNPROVEN; OQ8-1 open (`raw_text` capture is not widened);
SALE only; **not a release authorization.**

| Rev | Commit | What changed |
|---|---|---|
| 1 | `fd1c8b7` | the plan, with our own review (§9); the Contract Delta |
| 2 | `0ab53be` | step 1 delivered; what building found (§9, rows 11 to 14), the Contract Delta corrected before any addendum was bound to it |
| 3 | `ddcbca0` | step 2 delivered: the addendum active, the six operations, the switch |
| 4 | `d268bec` | step 3 delivered: `rules-0.3.0`, asked for by name only |
| 5 | `d08c030` | step 4 delivered: the closure evidence; the closure record proposed |
| 6 | `de50b70` | the user's decision to deliver every deferred row before closing: §11, the second Contract Delta |
| 7 | `d20d085` | step 5 delivered: `0011`, the state of construction, identical images, `rules-0.3.0` the default |
| 8 | `f30ccca` | step 6 delivered: discovery, a thread's summary, the provider layer connected to nothing; what building it found (§11.6, rows 24 to 28) |
| 9 | (named by the next commit) | step 7: the closure evidence with no deferred row; the slice closed on the user's order |

---

## 0. The short version

- **No language model is connected.** The authorization names no provider, and
  a provider needs a secret, a network path and a decision on sending personal
  text abroad. The slice is delivered with a **deterministic, versioned
  extractor** in the provider's place (§5, Q9-1).
- **The extractor proposes; a person decides.** Every proposal keeps its
  provider, model, versions, source observation, confidence and value; every
  decision is kept beside it, append-only.
- **An approved attribute becomes a claim, born `DECLARED`,** through the
  existing `record_claim`. An approved price, area or location changes
  nothing: the person applies it with the existing commands.
- **It can be switched off,** and is off unless switched on. The core does not
  depend on it.

## 1. Sources

| What | Where |
|---|---|
| Objective, allowed and prohibited scope, data to retain | `docs/handoff/06_IMPLEMENTATION/IMPLEMENTATION_SLICES_v0.2.md`, Slice 9 |
| AI may / may not; the trace fields | Developer Reference Spec v0.1, §17.1–17.3 |
| "Engine decides evidence; LLM may verbalize evidence"; no "Match 87%" | the same, §16 |
| Extraction confidence is not a verification level | the same, §6.1; invariant 9 of §23 |
| Identity pipeline and signals; no automatic merge | the same, §8.1–8.3; M-09, M-10; red-team E01–E04 |
| Locations: no new canonical value from free text; Ksar Tililane ≠ the new town | the same, §9, §9.1 |
| "بوثائق" alone is `UNSPECIFIED_DOCUMENT`; right and document are separate; «كركاسة» is not a property type | the same, §9.2, §9.3 |
| Prices canonical in DZD; the market says «مليون/مليار سنتيم»; a person confirms an ambiguous value | the same, §9.4 |
| Three rejections in one area: a flag, the REQUEST unchanged | the same, §24, M-14 |
| Deferred until real data: pg_trgm, pgvector, image hash, probabilistic ER, LTR | the same, §26 (I), §28 |
| The core continues with AI disabled | the same, §26 (H), §30 |
| No AI process changes Required/Preferred/Flexible values without an explicit command | `API_CONTRACTS_v0.2.md` |
| A new AI role, state or privacy effect needs a Change Proposal | Handoff Master v1.0.3, §13 |

**The slices document lists no mandatory test for this slice.** The cross-slice
Definition of Done applies. The acceptance conditions of §7 are ours.

**Outside facts the extractor relies on:**
- **1 dinar = 100 centimes,** and prices are commonly spoken in centimes:
  Wikipedia, "Algerian dinar" (<https://en.wikipedia.org/wiki/Algerian_dinar>).
  We did not read the text of the law that set the unit (Loi n° 64-111). The
  frozen spec's own «مليون/مليار سنتيم» is the authority for the usage.
- **"F3" counts main rooms** (living room and bedrooms, not the kitchen or the
  bathroom): SeLoger, "Qu'est-ce qu'un appartement T3 ?"
  (<https://edito.seloger.com/node/21091>), a French usage; we found no
  Algerian regulation. So "F3" proposes `ROOMS = 3`, never `BEDROOMS = 2`.

## 2. What exists, and what is missing

- `claims` already carries `extracted_by`, `extraction_model_version` and
  `extraction_confidence`, and is born `DECLARED`. Claims are PROPERTY-only
  (decision G3-11).
- **F9-1.** No table holds a proposal or a human decision on it.
- **F9-2.** No operation in the contract creates, shows or decides one.
- **F9-3.** `CONSTRUCTION_STATE` is an `ENUM` with **no option seeded:** no
  value of it can be stored. The extractor proposes none (§6).
- **F9-4.** No operation writes `evidence_artifacts`, so "identical images"
  has no data to read.
- **F9-5.** `property_identity_candidates.algorithm_version` defaults to
  `rules-0.2.0` in the frozen schema. A new version of ours takes another
  name, `rules-0.3.0`, so a defaulted row can never pass for it.
- **F9-6.** An opportunity's close reason can be `BUYER_REJECTED`; none says
  "because of the area". The M-14 flag can only say "possible".

## 3. The scope, row by row

| Allowed by the frozen slice | Here |
|---|---|
| extract structured fields from Arabic/French/Algerian text | **delivered** by rules: rooms, bedrooms, floors, floor number, document type and status, right type, area |
| normalize local expressions and prices | **delivered** by rules |
| propose location mapping | **delivered** against the canonical list and the confirmed aliases |
| propose property-identity candidates | **delivered:** `rules-0.3.0`, asked for by name |
| verbalize the deterministic explanation | **delivered** from fixed Arabic wording |
| flag contradictions / missing information | **delivered,** with M-14 |
| propose semantic candidate discovery | **deferred:** pgvector is deferred by §28 |
| summarize calls/messages | **deferred:** it needs a language model (Q9-1), and message content lives under its own consent (G7-9) |

**Prohibited, and how each is held:**

| Prohibition | Held by |
|---|---|
| create an Opportunity | no code path from a proposal to one; a test compares every other table before and after |
| change REQUEST criteria silently | the slice writes no request table; the same test |
| declare legal verification | an approved proposal is a `DECLARED` claim; no level is accepted or written |
| merge properties | `rules-0.3.0` writes `PENDING_REVIEW` only, through the existing path |
| expose private commercial facts | the narrative is built from codes, never from a value; proposals are seen by ADMIN and OPERATOR only, who alone may record observations |
| send communications | the slice sends nothing and opens no connection |

## 4. Change Proposal (Handoff Master §13)

- **The problem.** A stored text is read by a person who retypes each fact.
- **Why the present design is not enough.** F9-1, F9-2: §17.3's trace has
  nowhere to live. A claim made directly by a parser would skip the person.
- **Effect.** Foundation: none. Data model: two tables, four reason codes.
  API: six new operations, none changed. Migration: `0010`. Tests: §7.
- **Design Ledger class.** *Adopt Now:* the proposal record, the human
  decision, the rule-based extractor. *Prepare:* the provider fields a language
  model would fill. *Defer:* a language model, summaries, semantic discovery,
  image hash, pg_trgm, pgvector.
- **Risks.** §8.
- **The product owner's decision:** the user's order of 2026-12-26, quoted
  above, read as covering this design. It is not read as covering Q9-1 to Q9-3.

## 5. Design

### 5.1 Migration `0010_ai_proposals`

**`ai_proposals`**, append-only (UPDATE and DELETE refused), audited on INSERT:

| Column | Note |
|---|---|
| `proposal_id` | uuid, primary key |
| `observation_id` | the source, NOT NULL, `ON DELETE RESTRICT` |
| `property_id` | the subject the person named, NOT NULL, `ON DELETE RESTRICT` |
| `kind` | `ATTRIBUTE`, `LAND_AREA`, `BUILT_AREA`, `AREA` (the text does not say of what), `PRICE`, `LOCATION` |
| `attribute_code` | set for `ATTRIBUTE` only |
| `value` | jsonb; NULL when ambiguous |
| `candidates` | jsonb array: the readings, when ambiguous |
| `span_start`, `span_end` | where in the text; **the words themselves are not copied** |
| `provider`, `model`, `model_version`, `parser_version` | §17.3 |
| `extraction_confidence` | `numeric(5,4)` in [0, 1] |
| `created_by_account_id`, `created_at` | |

One proposal per observation, property, kind, attribute and parser version.

**`ai_proposal_decisions`**, append-only, audited on INSERT, keyed by
`proposal_id` (one final decision each): `decision` (`APPROVED`, `CORRECTED`,
`REJECTED`), `corrected_value` (CORRECTED only), `reason_code` (CORRECTED and
REJECTED only, category `AI_PROPOSAL`), `claim_id` (the outcome),
`decided_by_account_id`, `decided_at`. A trigger refuses APPROVED on a proposal
with no single value.

**Reason codes:** `AI_VALUE_WRONG`, `AI_NOT_IN_SOURCE`, `AI_AMBIGUOUS_SOURCE`,
`AI_OTHER_PROPERTY`. **No free text,** as in Slice 8 (Q-A4).

**Downgrade** refused while a proposal exists.

### 5.2 The extractor: `src/turab/assistance/extract.py`

- **Pure:** text, property type and the location list in; proposals out. No
  database, no network, no clock.
- **Versions:** provider `turab-rules`, model `deterministic-extractor`, model
  version `0.1.0`, parser version `extract-0.1.0`. A rule change is a new
  parser version.
- **Folding, for matching only:** Arabic-Indic digits, the alef, ya and
  ta-marbuta forms, diacritics and tatweel, French accents, case. Spans point
  into the original text.
- **A number counts only with its unit or its word.** Phone numbers are blanked
  before anything is read, so one followed by «دج» is not a price.
- **A number written in words that the rules do not know is never read as
  one:** «خمسين مليون» proposes nothing. «1.200 م2» is 1200. Digits that may
  belong to the words before them are ambiguous.
- **Two different readings of one field are one ambiguous proposal,** its
  value NULL and both readings listed. It cannot be approved, only corrected
  or rejected.
- **A price without its unit is ambiguous:** «3 مليار» may be centimes or
  dinars. A text that speaks of renting proposes no price (SALE only).
- **A negated document proposes nothing** («بدون دفتر عقاري», "sans livret
  foncier"). A document being processed proposes `DOCUMENT_STATUS =
  IN_PROCESS`, not the document.
- **Confidence is a class, not a probability:** 0.9 explicit, 0.6 a weaker
  form, 0.3 ambiguous. It is shown as extraction confidence and enters no gate
  and no score.
- **At most 20,000 characters.**

### 5.3 Six operations (Contract Delta, `drafts/CONTRACT_DELTA_SLICE9_ai_assistance.md`)

| Operation | Roles | Off switch |
|---|---|---|
| `POST /observations/{observation_id}/ai-proposals` | ADMIN, OPERATOR | refused when off |
| `GET /observations/{observation_id}/ai-proposals` | ADMIN, OPERATOR | works |
| `POST /ai-proposals/{proposal_id}/decision` | ADMIN, OPERATOR | works |
| `GET /matches/{match_id}/narrative` | ADMIN, OPERATOR, REVIEWER | refused when off |
| `GET /properties/{property_id}/assistance-flags` | ADMIN, OPERATOR, REVIEWER | refused when off |
| `GET /requests/{request_id}/assistance-flags` | ADMIN, OPERATOR, REVIEWER | refused when off |

- **The switch** is the variable `TURAB_AI_ASSISTANCE`; only the exact value
  `on` switches on. Off answers `503 AI_ASSISTANCE_DISABLED`, after the role
  check, with nothing written and no key consumed.
- **What a person already has to decide stays decidable when off:** the record
  belongs to people, not to the extractor.
- **The two commands are separation-sensitive (INV-2),** as `postObservations`
  and `postClaims` are: an account holding both OPERATOR and REVIEWER is
  refused. A decision that writes a claim must not be an easier way to one.
- **The list shows the matched words** (for example «3 مليار سنتيم»), cut from
  the stored text at the read by the span. They match one of the extractor's
  patterns, so they hold no name and no phone number. They are not stored, not
  in the command's answer, and not in an audit row. This rests on the stored
  text not changing after the proposal; no code path changes `raw_text`.

### 5.4 Identity signals `rules-0.3.0`

Asked for by name in the existing `algorithm_version`; the default stays
`rules-0.1.0`, whose output does not change. It adds to it:

| Signal | Class (§8.2) | From |
|---|---|---|
| a phone with verified control shared by two offering parties | strong | `contact_points`, `VERIFIED_CONTROL` only |
| the same number of floors | medium | current resolved values |
| a different floor number, **both confirmed** | contradiction | current resolved values whose claim is at `DETAILS_MATCHED` or `PROFESSIONAL_CHECK` |

The explanation names the signal, never the number. A pair already proposed
under `rules-0.1.0` keeps its row: one row per pair is the frozen index's rule.

## 6. Declared, not delivered

1. A language model, or any outside provider (Q9-1).
2. Summaries of calls and messages (Q9-1).
3. Semantic discovery; pgvector, pg_trgm, image hash (frozen deferral, §28).
4. `CONSTRUCTION_STATE` (F9-3, Q9-2).
5. Identical images as an identity signal (F9-4).
6. RENT.
7. Reading `communication_messages`, or `sources.raw_text`: the extractor reads
   `observations.raw_text` only.

## 7. Steps and acceptance

Each step: tests first and seen to fail; the before record twice; mutations
twice; matrix, gate and a bound suite; a delivery note; a plan revision.

| Step | Delivers | Accepted when |
|---|---|---|
| **1** | `0010`; the extractor; the proposal and decision service | the frozen language rules of §1 hold as tests; both tables append-only by SQL; an approval writes exactly one `DECLARED` claim with its trace; every other table unchanged; two decisions at once leave one |
| **2** | the addendum; the six operations; the switch | parity across contract, inventory and policy table at 77 operations; positive and negative authorization for each; idempotent commands; off means `503` and nothing written, with the core's operations answering as before; the narrative never holds a number from the match |
| **3** | `rules-0.3.0` | `rules-0.1.0` output byte for byte as before; no merge; an unverified phone and an unconfirmed floor give no signal |
| **4** | the closure evidence and record; README | every row of §3 linked to a named passing test, or listed as deferred |

**Quality of extraction is measured on synthetic text we wrote.** There is no
real corpus (R-1). No accuracy figure is claimed.

## 8. Risks

| Risk | Answer |
|---|---|
| a person approves without reading | the words matched are shown beside the value; an ambiguous one cannot be approved |
| a rule misreads a dialect form we did not think of | nothing is applied without a person; the parser version is kept, so its errors can be counted |
| a common word read as a town («السبع», «تيت», "Tit") | a bare name is confidence 0.6, and a location is never applied |
| personal data spreads | no text is copied: a proposal holds a closed code, a number or a location id |
| the switch gives a false sense of the core's independence | a test runs the core's operations with it off |

## 9. Our own review

Made against §1's sources before this revision was committed. Each row is a
point where the obvious design was examined and not kept:

| # | The obvious design | Why not | Settled as |
|---|---|---|---|
| 1 | the two commands take the role check only | a decision writes a claim, so it would be an INV-2 bypass to `postClaims` | both separation-sensitive (§5.3) |
| 2 | "livret foncier en cours" proposes the document | the hard gate reads `DOCUMENT_TYPE`; the document does not exist yet | the status only (§5.2) |
| 3 | a price without a unit is centimes, the usual meaning | §9.4 asks for a person's confirmation when ambiguous | ambiguous, both readings listed |
| 4 | "F3" is two bedrooms and a living room | the text says three rooms; the split is an inference | `ROOMS = 3` only |
| 5 | store the matched words with the proposal | the audit row and the idempotency record would copy text | the span stored; the words cut at the read (§5.3) |
| 6 | a corrected value's claim names the extractor | a person is its author | no extraction field on that claim; the decision row links the two |
| 7 | the new identity version is `rules-0.2.0` | it is the column's own default | `rules-0.3.0` (F9-5) |
| 8 | any different floor number is a contradiction | §8.2 says «مؤكدة» | only when both are confirmed |
| 9 | REVIEWER may list proposals | an extracted price may be what a seller privately expects; REVIEWER records no observation | ADMIN and OPERATOR only |
| 10 | the switch stops everything | a person's open decisions would be stuck | it stops generation only |

Found while building, in revision 2:

| # | What the first text said | Why not | Settled as |
|---|---|---|---|
| 11 | one `AREA` kind with a `basis` | one proposal per field would lose the land or the built area when a text gives both | three kinds, `{area_m2}` alone |
| 12 | a missing document is `UNKNOWN` or nothing | the matching rules read `UNSPECIFIED_DOCUMENT` as not known too | the flag is raised for the three |
| 13 | two active claims that differ are contradictory | a claim stays `ACTIVE` after a person resolves the attribute, so the flag would never go | a resolution settles what came before it; later claims are compared with it |
| 14 | three rejected opportunities | one property reopened and rejected three times says nothing of the place | three different properties |

## 10. Reserved for the user

- **Q9-1. Connect a language model?** It needs a provider, a secret, a budget,
  and a decision on sending personal text outside the system. Our
  recommendation: not before R-1 is met and OQ8-1 is decided.
- **Q9-2. Options for `CONSTRUCTION_STATE`?** Master data, yours to set.
- **Q9-3. Make `rules-0.3.0` the default?** The default is the frozen
  contract's. Our recommendation: after real pairs have been reviewed.

**Answered on 2026-12-26: §11.1.**

## 11. The deferred rows (revision 6)

### 11.1 The user's decisions

The closure of revision 5 was put to the user, who answered on 2026-12-26: «لا،
نقفل كل البنود المؤجلة ثم نغلق الشريحة ٩ تماما» ("no, we complete all the
deferred rows, then close Slice 9 completely"). Asked about the two rows only
they could settle:

- **Q9-1:** «طبقة جاهزة دون وصل»: the provider layer is built and tested
  against a stand-in, and left off. No provider, no secret, no text sent.
- **Q9-2:** «أربع قيم»: finished; semi-finished; carcass (concrete shell);
  under construction.
- **Q9-3** follows from the first answer: `rules-0.3.0` becomes the default.

**What we read it as covering:** §6's rows 1 to 5, and the closure once they are
delivered. **Not** R-1, K06, OQ8-1, RENT (§6 row 6, outside the baseline's
SALE scope), a real connection to a provider, or a release.

### 11.2 Two frozen conditions this passes over, stated

- **Spec §26 (I)** puts image hash, pg_trgm and pgvector in "Optimization later,
  only after real data justify it". There is no real data (R-1). The user's
  decision brings the two **scope rows** forward, not the three techniques:
  the rows are met by a closed vocabulary and by equal bytes. pgvector would
  need a model's embeddings, and is not available on this server.
- **The frozen default** of `postIdentityCandidatesGenerate` is `rules-0.1.0`.
  Changing it is a correction of the contract: **CORRECTION-010**, a new kind
  of entry, `request_default_changes`, validated by the runtime.

### 11.3 Migration `0011_deferred_rows`

- **Four options of `CONSTRUCTION_STATE`:** `FINISHED` (مكتمل, Fini),
  `SEMI_FINISHED` (نصف مكتمل, Semi-fini), `SHELL` (كركاسة / هيكل خرساني,
  Carcasse / Gros œuvre), `UNDER_CONSTRUCTION` (قيد الإنجاز, En cours de
  construction). The attribute stays apart from the property's type (§9.2).
- **`property_images`,** append-only, audited on INSERT: `property_image_id`,
  `property_id`, `evidence_id` (one `evidence_artifacts` row of kind
  `IMAGE_FILE`), `content_hash` (64 hexadecimal digits), `media_type`,
  `byte_size`, `created_by_account_id`, `created_at`. One row per property and
  digest. **The bytes are not stored.**
- **Downgrade:** refused while an image is recorded, or while any claim,
  resolution, proposal or attribute holds one of the four options.

### 11.4 The rows

| Row | Design |
|---|---|
| `CONSTRUCTION_STATE` | the extractor reads it: a new parser version, `extract-0.2.0`. «قيد الإنجاز» alone may speak of a document, so it counts only beside a building's word |
| identical images | `rules-0.3.0` gains `identical_images`: two images or more in common is strong evidence, as §8.2 says «عدة صور متطابقة»; one is named and is no evidence |
| the default | `rules-0.3.0`, by CORRECTION-010. `rules-0.1.0` stays, by name, byte for byte as before |
| semantic discovery | `GET /requests/{id}/discovery`; a closed, versioned vocabulary of concepts in Arabic, dialect and French |
| summaries | `GET /communication/threads/{id}/summary`; counts, topics and facts by the rules; bodies only under an archive consent in force |
| a language model | `assistance/provider.py`: a strict protocol, an injected transport, **none registered**. `TURAB_AI_PROVIDER` unset or `rules` is the extractor; any other name is `503 AI_PROVIDER_NOT_CONNECTED` |

**`rules-0.3.0` is amended, not renamed.** A version names an algorithm, so
changing one is normally a new version. This one was delivered hours ago, ran
only on test databases, and no candidate of it is stored anywhere. After the
slice closes, a change is a new version.

**The provider layer's rules,** which hold whatever is connected later:
- phone numbers and e-mail addresses are masked before the text is handed over;
- the answer is JSON of one shape; anything else writes nothing, `503
  AI_PROVIDER_FAILED`;
- each item quotes the text, and a quote not found there is dropped: the span
  is ours, never the model's;
- a value must pass the registry; a place is resolved by our rules from the
  quote, never from an id the model gives;
- the model's own confidence is ignored;
- provider, model, model version and prompt version are stored (§17.3).

### 11.5 Steps

| Step | Delivers | Accepted when |
|---|---|---|
| **5** | `0011`; `CONSTRUCTION_STATE`; the image operation and signal; CORRECTION-010 | the four options read and claimed; no image byte stored; one common image is no evidence, two are; the default is `rules-0.3.0` in the code and the effective contract; `rules-0.1.0` by name as before |
| **6** | discovery; the thread's summary; the provider layer | a property that fails a REQUIRED criterion never appears; nothing is written by a read; no body is read without a consent in force; with no transport registered, no name connects; a stand-in's malformed or invented answers write nothing false |
| **7** | the closure evidence with no deferred scope row; the closure record | every row of the allowed scope linked to a passing test |

### 11.6 Our review of this section

| # | The first idea | Why not | Settled as |
|---|---|---|---|
| 15 | the client sends the image's digest | a wrong digest would be strong evidence, false | the server computes it from the bytes |
| 16 | store the image | storage, retention and consent for pictures of homes are decided nowhere | the digest only |
| 17 | one identical image is strong | §8.2 says several; projects reuse one brochure (M-10) | two or more |
| 18 | discovery over every property | it would show what the hard gate refuses | the engine's candidates, its hard gate applied |
| 19 | discovery gives a similarity score | §12.3: not a gate; a number invites one | concepts in common, no number |
| 20 | observations the extractor read for the property | a proposal may be rejected as `AI_OTHER_PROPERTY` | those behind an active claim only |
| 21 | a summary by the model, when connected | no consent of the frozen five covers a third party | always by the rules |
| 22 | archived bodies are read for a summary after a revocation, as the timeline shows them | a new use of the content after consent ended | a consent in force now |
| 23 | an unknown provider name falls back to the rules | a person would believe a model answered | `503` |

Found while building step 6, in revision 8:

| # | What the first text said | Why not | Settled as |
|---|---|---|---|
| 24 | a call's note and an outcome are read on the thread | the commands on an opportunity record them there and name no thread: a summary would show none, ever | those of the thread's opportunity too, for the thread's own person |
| 25 | `MATCHING_INPUT_REFUSED` is `409` | the matching run answers `422` | `422` |
| 26 | a model's reading is taken wherever the quote is found | it could settle «3 مليار», which §9.4 leaves to a person, or miss a denial outside its quote | where our rules read the words, their reading of the whole text stands; where a model differs from them, it is ambiguous |
| 27 | a model may fill any registered attribute | one that holds words could copy a name into a proposal | closed codes, numbers and yes or no only |
| 28 | step 7 has a round of its own | its code is the evidence's generator, committed with step 6's | one round for both; what follows is documents |
