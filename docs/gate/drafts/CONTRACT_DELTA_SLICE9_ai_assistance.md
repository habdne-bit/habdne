# Contract Delta · Slice 9 — AI assistance

**Status: written with Slice 9 plan revision 1,** authorized with it by the
user's order of 2026-12-26; reviewed by us, not independently.
**Kind:** a contract **ADDITION:** six operations the frozen contract does not
have. `openapi_v0.2.3.yaml` is not modified. No existing operation changes.
**Addendum:** `docs/contract/addenda/ADD-SLICE9_ai_assistance.yaml`, bound to
this text by its sha256.

## 1. Rules common to the six

1. **Order of the checks:** the role; on a command, the staff-only second
   lock and INV-2; the switch; the object; then the command itself. A refusal
   writes nothing and consumes no key.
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
| `AREA` | `{area_m2, basis}`; `basis` is `LAND`, `BUILT` or `UNSPECIFIED` |
| `PRICE` | `{amount_dzd}`, an integer of dinars |
| `LOCATION` | `{location_id}`, one existing active location |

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
`{match_id, eligibility, language, lines}`: the stored explanation in fixed
Arabic wording, one line for the verdict and one for each criterion and reason.

- Built from codes and the registry's labels only. **No value, no amount, no
  id, no score, no percentage.**
- It decides nothing and is stored nowhere.

## 6. `GET /properties/{property_id}/assistance-flags`

`getPropertiesPropertyIdAssistanceFlags`; ADMIN, OPERATOR, REVIEWER; an audited
read. `{property_id, flags}`; each flag is `{code, attribute_code}`.

- `MISSING_LOCATION`, `MISSING_AREA`;
- `MISSING_ATTRIBUTE` for `DOCUMENT_TYPE` and `RIGHT_TYPE` when no current
  value is resolved, or it is `UNKNOWN`;
- `CONTRADICTORY_CLAIMS`: two active claims on one attribute hold different
  values.

## 7. `GET /requests/{request_id}/assistance-flags`

`getRequestsRequestIdAssistanceFlags`; ADMIN, OPERATOR, REVIEWER; an audited
read. `{request_id, flags}`; each flag is `{code, location_id, count}`.

- `POSSIBLE_LOCATION_PREFERENCE_MISMATCH` (M-14): three or more of the
  request's opportunities were closed `BUYER_REJECTED` for properties in one
  location. The close reason does not say why, so the flag says "possible".
- **The request is never changed.**
