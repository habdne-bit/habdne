# Contract Delta · Slice 9 — the deferred rows

**Status: written with Slice 9 plan revision 6,** on the user's decision of
2026-12-26 to deliver every deferred row before the slice is closed; reviewed
by us, not independently.
**Kind:** a contract **ADDITION** of three operations. `openapi_v0.2.3.yaml` is
not modified. One existing operation's default changes, and that is not here:
it is CORRECTION-010.
**Addendum:** `docs/contract/addenda/ADD-SLICE9-B_deferred_rows.yaml`, bound to
this text by its sha256.

The rules of `CONTRACT_DELTA_SLICE9_ai_assistance.md` §1 hold for the three,
with one change: recording an image generates nothing, so it works while the
assistance is switched off.

## 1. `POST /properties/{property_id}/images`

`postPropertiesPropertyIdImages`; ADMIN, OPERATOR; staff-only; idempotent.
Body: `content_base64`, and `observed_at` if known. Records that this image was
seen for this property.

- **The image itself is not kept.** The server decodes it, computes the SHA-256
  of its bytes, and stores the digest, the media type and the size.
- `201 {property_image_id, property_id, content_hash, media_type, byte_size,
  created_at}`. The same image for the same property again answers the first
  record and writes nothing.
- `403 OBJECT_NOT_AUTHORIZED`: the property names nothing.
- `409 IDENTITY_ALIAS_NOT_CANONICAL`: the property is an identity alias.
- `422 VALIDATION_FAILED`: not base64; empty; over 5 MiB decoded; or not a JPEG,
  a PNG or a WebP by its first bytes.
- **"Identical" means the same bytes.** A copy a messaging service compressed
  again is another file.

## 2. `GET /requests/{request_id}/discovery`

`getRequestsRequestIdDiscovery`; ADMIN, OPERATOR, REVIEWER; an audited read;
`503` while switched off. Properties whose words mean what the request's words
ask for. `{request_id, vocabulary_version, wanted, properties}`.

- `wanted`: the concepts read in the request's `local_location_detail` and in
  its free criteria (`TEXT_SEMANTIC`, `CUSTOM_ATTRIBUTE`).
- `properties`, 20 at most: `{property_id, offer_id, concepts, similar_place,
  hard_gate_status}`. `concepts` are the wanted ones found in the property's
  words; `similar_place` says the two place details are written alike.
- A property's words: its `local_location_detail`, and the observations behind
  its active claims.
- **Rules constrain; semantics discover** (Spec §12.3). Only the matching
  engine's own candidates are read, and one that fails a REQUIRED criterion is
  left out. No score is given. Nothing is stored; no match and no opportunity
  is created. A person runs the matching.
- `409 REQUEST_NOT_MATCHABLE`, `409 MATCHING_INPUT_REFUSED`: as the matching run
  answers them.

## 3. `GET /communication/threads/{thread_id}/summary`

`getCommunicationThreadsThreadIdSummary`; ADMIN, OPERATOR; an audited read;
`503` while switched off. What a thread holds, computed at the read.

`{thread_id, messages, calls, first_at, last_at, awaiting_reply, last_outcome,
content, topics, facts}`:

- `messages`: `{inbound, outbound, internal}`, counts. `calls`: a count.
- `awaiting_reply`: the last message that is not internal is inbound.
- `last_outcome`: the last outcome code recorded on the thread, or null.
- `content`: `READ`; `NO_CONSENT`, when the thread has no archive consent in
  force now, even if a body was archived before; or `NONE`.
- `topics`: concept codes. `facts`: `{kind, attribute_code, value, candidates,
  origin, origin_id}`, read by the deterministic rules from archived bodies and
  from the notes staff wrote on calls. `origin` is `MESSAGE` or `CALL`.
- **No stored word is quoted, and no text leaves the system:** a summary is
  made by the rules whatever provider is configured, for no frozen consent
  covers sending a message to a third party.
- REVIEWER is left out: a fact may be a price a seller expects in private.
