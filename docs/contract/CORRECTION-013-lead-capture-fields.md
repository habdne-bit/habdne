# CORRECTION-013 — of a post, its link, kind and date alone

| | |
|---|---|
| **Kind** | A request-body narrowing, through the corrections overlay (`request_body_narrowings`, `add_all_of`) |
| **Operation** | `postExternalLeads` (POST `/external-leads`) |
| **Decision** | OQ8-1 (b), the user's, 2026-12-31. The rule on links (§3) and this text are ours, **not independently reviewed** |
| **Frozen package** | `openapi_v0.2.3.yaml`, unchanged. Applied in `docs/api/openapi_effective_v0.2.3.yaml` |

## 1. Why

- Foundation Baseline v1.0, on Facebook in Adrar: "ولا نخزن أو نعرض بيانات شخصية
  دون تواصل وموافقة واضحة". Its §22.1 asks for the consent of a post's author
  before their data is entered outside the source.
- Law 18-07 of 10 June 2018 (JORADP 2018 No. 34), article 32: when the data were
  not collected from the person, they are to be informed before the data are
  recorded; article 33 gives exceptions. Our reading, by automated extraction;
  **not a legal opinion.** `SLICE_8_PLAN.md` OQ8-1 had not named this article.
- Measured before the change, with synthetic text: the post's text, title and
  open fields were stored in `sources` and `external_leads`, **and copied into the
  audit log**, which the application cannot change or erase (K06). No code read
  them.

## 2. What changes

| Field | Frozen | Effective |
|---|---|---|
| `lead_kind`, `source.kind` | required | unchanged |
| `source.external_url`, `source.captured_at` | optional | optional; the link as §3 |
| `source.external_ref`, `source.title`, `source.raw_text`, `source.metadata` | optional | refused |
| `raw_payload` | optional | refused |
| the answer, the statuses, the roles | — | unchanged |

A refused field is refused even when empty. The rule holds for every kind of
source: a lead exists before consent, whatever it came from.

## 3. The rules

- 422 `VALIDATION_FAILED`: nothing written, the audit log included, and the key
  still free. The answer does not repeat the value.
- `external_url` is an `http` or `https` link. The frozen `format: uri` also admits
  `tel:`, `mailto:` and `data:`, which carry a number or a text. The added
  schema cannot say this (its validator reads no `pattern`), so it is a runtime
  rule, stricter than the schema.
- The service reads the three fields only, so a caller other than the route
  cannot store the rest.

## 4. What this does not cover

- **The link itself** may name a person (a profile, a number in a chat link).
  Whether it may be kept, and for how long, is a question for the lawyer.
- **`POST /observations`** takes a free text, and a staff member could type a
  post there. It is the record of a call or a meeting and cannot be closed the
  same way. The rule for staff: no text of a post is entered there before its
  author's consent. **Nothing enforces it.**
- **The columns stay** in the frozen schema, unused by this operation. Rows
  written earlier are synthetic (R-1: no real event), and none is changed.

## 5. The evidence

The rule's tests failed first on the old code, which answered 201. 19 deliberate faults, each
refused by a test (`docs/gate/evidence/CORRECTION-013-MUTATIONS.txt`). The bound run at `389bb38`:
6402 passed, none failed or skipped. All of it is ours, **not independently reviewed**.

## 6. Going back

Remove the entry, and put the fields back in `SourceInput`, `ExternalLeadCreate`
and `external_leads.capture`. No migration was made.
