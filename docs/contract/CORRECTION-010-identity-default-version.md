# CORRECTION-010 — identity generation runs `rules-0.3.0` by default

| | |
|---|---|
| **Kind** | A changed request default, through the corrections overlay (`request_default_changes`, a new section) |
| **Operation** | `postIdentityCandidatesGenerate` (POST `/identity/candidates/generate`) |
| **Decision** | The user's decision of 2026-12-26 to complete every deferred row of Slice 9 (Slice 9 plan §11.1, Q9-3). This text is ours, **not independently reviewed** |
| **Frozen package** | `openapi_v0.2.3.yaml`, unchanged. Applied in `docs/api/openapi_effective_v0.2.3.yaml` |

## 1. What changes

| | Frozen | Effective |
|---|---|---|
| `algorithm_version.default` | `rules-0.1.0` | `rules-0.3.0` |
| every other part of the operation | — | unchanged |

- Every request accepted before is accepted now. One that omits the field gets
  the four signals of `rules-0.3.0` too: a shared verified phone, the number of
  floors, the confirmed floor, identical images.
- `rules-0.1.0` still runs by name, and answers as it did before.
- A pair that already has a candidate keeps it, whichever version wrote it.
- Neither version merges a property. A person decides (Developer Reference
  Spec v0.1 §8.3).

## 2. This is not a narrowing

The overlay so far only narrowed, or added an error response. A changed default
does neither, so it has a section and a validator of its own,
`load_request_default_changes`, used at startup and by the generator. It
refuses an entry that is stale, that changes nothing, that changes the type, or
that touches a body shared with another operation.

## 3. Going back

Remove the entry and set `DEFAULT_VERSION` in `services/identity.py` to
`rules-0.1.0`; a test holds the two together. No stored row needs a change:
each names the version that wrote it.
