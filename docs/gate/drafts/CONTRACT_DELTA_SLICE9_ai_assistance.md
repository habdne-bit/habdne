# Contract Delta · Slice 9 — AI assistance

**Status: written with Slice 9 plan revision 1, corrected in revision 2,**
authorized with it by the user's order of 2026-12-26; reviewed by us, not
independently. No addendum was bound to the first text.
**Kind:** a contract **ADDITION:** six operations the frozen contract does not
have. `openapi_v0.2.3.yaml` is not modified. No existing operation changes.
**Addendum:** `docs/contract/addenda/ADD-SLICE9_ai_assistance.yaml`, bound to
this text by its sha256.

## 1. Rules common to the six

1. **Order of the checks:** the role, and INV-2 on a command; on a command,
   the staff-only second lock; the switch; the object; then the command
   itself. A refusal writes nothing and leaves the key free.
2. **An id that names nothing** is `403 OBJECT_NOT_AUTHORIZED`, the denial
   recorded with the kind and the id; never `404` (RFC-001 R5.3b, §10 stage 5).
3. **The switch.** Four operations generate: propose, narrative, both flags.
   With `TURAB_AI_ASSISTANCE` not exactly `on`, they answer `503
   AI_ASSISTANCE_DISABLED`. The list and the decision work either way.
4. **Reads are audited once,** with the kind and the id, never with content.
5. **No answer quotes a stored text,** except `matched_text` of §3.

## 2. `POST /observations/{observation_id}/ai-proposals`

`postObservationsObservationIdAiProposals`; ADMIN, OPERATOR; idempotent.
Body: `{property_id}`. Runs the extractor on the observation's `raw_text` for
that property and stores what it proposes.

- `201` with every proposal of this observation, property and parser version,
  whether written now or before. Running it again writes no second row.
- `403 OBJECT_NOT_AUTHORIZED`: the observation or the property names nothing.
- `409 OBSERVATION_HAS_NO_TEXT`: no `raw_text`, or only blanks.
- `409 IDENTITY_ALIAS_NOT_CANONICAL`: the property is an identity alias.
- `422 VALIDATION_FAILED`: a text over 20,000 characters.
- **It changes no property, offer, request, claim or opportunity.**

A proposal: `proposal_id`, `observation_id`, `property_id`, `kind`,
`attribute_code`, `value` (null when ambiguous), `candidates`, `provider`,
`model`, `model_version`, `parser_version`, `extraction_confidence`,
`created_at`, `decision` (null while open).

| `kind` | `value` |
|---|---|
| `ATTRIBUTE` | the attribute's own value, valid under the registry |
| `LAND_AREA`, `BUILT_AREA` | `{area_m2}`, the text saying which of the two it is |
| `AREA` | `{area_m2}`, the text not saying of what |
| `PRICE` | `{amount_dzd}`, an integer of dinars |
| `LOCATION` | `{location_id}`, one existing active location |

There is one proposal per field: per `kind`, and per `attribute_code` for
`ATTRIBUTE`. Land and built area are two kinds, so a text that gives both
keeps both.

## 3. `GET /observations/{observation_id}/ai-proposals`

`getObservationsObservationIdAiProposals`; ADMIN, OPERATOR; an audited read.
The proposals of §2, each with two fields more, computed at the read:

- `matched_text`: the characters the proposal's span covers in the stored text
  now, or null if the text no longer reaches there;
- `comparison`: `SAME`, `DIFFERENT` or `NO_CURRENT_VALUE` against what the
  property holds now, or null when the proposal is ambiguous or is a price.

## 4. `POST /ai-proposals/{proposal_id}/decision`

`postAiProposalsProposalIdDecision`; ADMIN, OPERATOR; idempotent.
Body: `decision`; `corrected_value` with CORRECTED only; `reason_code` with
CORRECTED and REJECTED only.

- `201 {proposal_id, decision, claim_id}`. The decision is final.
- **An `ATTRIBUTE` approved or corrected writes one claim** through the
  existing rules, `DECLARED`, its origin the observation. An approved claim
  carries the extractor's name, version and confidence; a corrected one carries
  none of them. `claim_id` is null in every other case.
- **No other kind changes anything.** The person applies a price, an area or a
  location with the existing operations.
- `409 AI_PROPOSAL_DECIDED`; `409 AI_PROPOSAL_AMBIGUOUS` (APPROVED without a
  single value); `409 IDENTITY_ALIAS_NOT_CANONICAL`; `422` for a
  `corrected_value` its kind does not admit.

## 5. `GET /matches/{match_id}/narrative`

`getMatchesMatchIdNarrative`; ADMIN, OPERATOR, REVIEWER; an audited read.
`{match_id, eligibility, language, lines}`, `language` being `ar`: the stored
explanation in fixed Arabic wording. One line for the verdict; one for each
criterion, with its importance, its outcome and its reason; one for each
criterion the run left to a person; one for each freshness or permission reason.

- Built from codes and the registry's labels only: **`lines` hold no value, no
  amount, no id, no score, no percentage.** The seller's private expectation
  can decide a criterion; the line says the outcome and never that.
- A permission reason is worded from its basis, not from its seeded label
  (review of `a5ea6f5`).
- It decides nothing and is stored nowhere.

## 6. `GET /properties/{property_id}/assistance-flags`

`getPropertiesPropertyIdAssistanceFlags`; ADMIN, OPERATOR, REVIEWER; an audited
read. `{property_id, flags}`; each flag is `{code, attribute_code}`. An alias
answers as its canonical property, as every staff read does, with that id.

- `MISSING_LOCATION`: no canonical location. `MISSING_AREA`: neither a land nor
  a built area.
- `MISSING_ATTRIBUTE` for `DOCUMENT_TYPE` and `RIGHT_TYPE` when no current
  value is resolved, or it is `UNKNOWN` or `UNSPECIFIED_DOCUMENT`, the two
  values the matching rules read as not known.
- `CONTRADICTORY_CLAIMS`: the active claims on one attribute that are valid now
  hold different values. **A person's resolution settles what came before it:**
  after one, the comparison is between the resolved value and the claims
  recorded since. The two values that say "not known" contradict nothing.

## 7. `GET /requests/{request_id}/assistance-flags`

`getRequestsRequestIdAssistanceFlags`; ADMIN, OPERATOR, REVIEWER; an audited
read. `{request_id, flags}`; each flag is `{code, location_id, count}`.

- `POSSIBLE_LOCATION_PREFERENCE_MISMATCH` (M-14): `count`, three or more,
  different properties in one location were each the subject of an opportunity
  of this request closed `BUYER_REJECTED`. The close reason does not say why,
  so the flag says "possible". One property rejected three times, or known
  under an identity alias too, counts once.
- **The request is never changed.**
