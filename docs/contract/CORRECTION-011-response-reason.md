# CORRECTION-011 — "not suitable" names its reason

| | |
|---|---|
| **Kind** | Request-body narrowing, through the corrections overlay. It only narrows |
| **Operation** | `postOpportunitiesOpportunityIdResponses` (POST `/opportunities/{opportunity_id}/responses`) |
| **Decision** | Q10-2, Slice 10 plan: the user's decision of 2026-12-26. This text is ours, **not independently reviewed** |
| **Frozen package** | `openapi_v0.2.3.yaml`, unchanged. Applied in `docs/api/openapi_effective_v0.2.3.yaml` |

## 1. What changes

The frozen `OpportunityResponseInput` requires `response` only. The effective body
adds one condition: **when `response` is `NOT_SUITABLE`, `reason_code` is
required.** `INTERESTED` and `NEED_MORE_INFORMATION` may still omit it, and
`comment` stays optional.

- **Why:** Developer Reference Spec v0.1 §20 asks for «سبب سريع + تعليق
  اختياري» with «غير مناسب»; its §28 says that analytics do not rest on free text
  alone.
- **It is a narrowing:** every body the effective schema accepts, the frozen one
  accepts.
- **Always possible to meet:** `OTHER` is one of the reasons.

## 2. What it does not change

Which codes are reasons is not in the schema, as for the close of an
opportunity: `PRICE`, `LOCATION`, `AREA`, `CONDITION`, `DOCUMENT`, `OTHER`, and any
other code is refused `422 RESPONSE_REASON_NOT_ALLOWED` by
`services/opportunity_responses.py`.

## 3. The loader

It is the first entry that narrows by a condition alone.
`load_request_body_narrowings` now accepts an empty `require` when `add_all_of`
is given; an entry with neither is refused as before.
