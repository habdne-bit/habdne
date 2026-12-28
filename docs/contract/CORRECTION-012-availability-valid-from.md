# CORRECTION-012 — a reconfirmation may say since when the availability holds

| | |
|---|---|
| **Kind** | An optional request field added, through the corrections overlay (`request_field_additions`, a new section) |
| **Operation** | `postPropertiesPropertyIdReconfirm` (POST `/properties/{property_id}/reconfirm`) |
| **Decision** | The user's decision of 2026-12-28. The field's name, its bounds and this text are ours, **not independently reviewed** |
| **Frozen package** | `openapi_v0.2.3.yaml`, unchanged. Applied in `docs/api/openapi_effective_v0.2.3.yaml` |

## 1. Why

- `RED_TEAM_ACCEPTANCE_TESTS_v0.2.md`, F05: "Owner says on Sep 20 that property
  was sold Sep 5. `recorded_at` and `valid_from` must preserve the distinction."
- Developer Reference Spec v0.1 §7 defines `valid_from` and gives the same
  example; its test M-15 asks that the history tell the two apart.
- The frozen body of the reconfirmation has `availability`, `confirmed_at` and
  `notes`. None of them can say when the sale happened.

## 2. What changes

| | Frozen | Effective |
|---|---|---|
| `properties` | `availability`, `confirmed_at`, `notes` | the same, and `valid_from` (`string`, `date-time`) |
| `required` | `availability` | unchanged |
| the answer, the statuses, the roles | — | unchanged |

The three instants, on F05's example entered on the 20th:

| Instant | Where | Value |
|---|---|---|
| since when it is true | `valid_from` of the `current_availability` claim | 5 September |
| when it was last confirmed | `properties.availability_last_confirmed_at` | 20 September (`confirmed_at`, or now) |
| when TURAB was told | `recorded_at` of the claim, set by the database | 20 September |

## 3. The rules

- Omitted, the claim's `valid_from` stays empty. TURAB does not suppose "since
  today".
- `null`, a time without an offset, and a time later than the confirmation are
  refused: 422 `VALIDATION_FAILED`, nothing written, the key still free. The
  confirmation is `confirmed_at`, or now when it is omitted.
- The date moves neither the property's row nor its freshness.
- It is read in the database. No operation returns a property's provenance; one
  that did would be another contract addition.
- `POST /offers/{offer_id}/reconfirm` is not changed. F05 is about the property.

## 4. This is not a narrowing

It has a section and a validator of its own, `load_request_field_additions`,
used at startup and by the generator. The validator takes a field only in a body
the package leaves open. JSON Schema already allows an undeclared field there,
so no request the frozen contract refuses becomes accepted. It refuses an entry
that is stale, that makes the field required or nullable, that gives it a
default, or that touches a body shared with another operation.

## 5. Going back

Remove the entry, the field of `PropertyReconfirm` and the argument of
`reconfirm_availability`. No stored row needs a change, and no migration was
made: `claims.valid_from` is a column of the frozen schema.
