# تُراب — TURAB

> منصة عقارية محلية تبدأ من حاجة المشتري، وتنظم العرض المتاح وغير المعلن،
> وتطابق بينهما للوصول إلى فرصة عقارية حقيقية.

## Project status

| Gate | Status |
|---|---|
| Hardened static audit (v0.2.3) | PASS — 131 FK references |
| **PostgreSQL 16+ Execution Gate** | **PASS** — 8 steps, 70/70 assertions |
| Technical database baseline | **FROZEN** at `schema_v0.2.3.sql` |
| Slice −1 — Tooling baseline | Complete |
| Slice 0 — Application Skeleton + Security Boundaries | **Complete** |
| Slice 1 — PARTY / Contact / Account / Consent | **Feature-complete; D7 closed**, submitted for closure review — all 11 contract operations wired |
| Slice 2 — REQUEST / Criteria / Freshness | **CLOSED within its agreed scope** (acceptance review of `73be3a7`) — see [`docs/gate/SLICE_2_PROGRESS.md`](docs/gate/SLICE_2_PROGRESS.md) |
| Slice 3 — PROPERTY / OFFER / SOURCE / Truth / Identity | **CLOSED at `96e36e6`**, within the approved exceptions — see [`docs/gate/SLICE_3_CLOSURE.md`](docs/gate/SLICE_3_CLOSURE.md) |
| Slice 4 — Deterministic Matching Core | **CLOSED at `58368d1`**, within the approved scope — see [`docs/gate/SLICE_4_CLOSURE.md`](docs/gate/SLICE_4_CLOSURE.md) |
| Slice 5 — Human Review → OPPORTUNITY | **CLOSED at `339dbc4`**, SALE only — see [`docs/gate/SLICE_5_CLOSURE.md`](docs/gate/SLICE_5_CLOSURE.md) |
| Slice 6 — Match Diagnostic / Information Work | **CLOSED at `ce8cfa0`**, SALE only — see [`docs/gate/SLICE_6_CLOSURE.md`](docs/gate/SLICE_6_CLOSURE.md) |
| Slice 7 — Communication / WhatsApp Record | **CLOSED at `abee0f9`**, SALE only — see [`docs/gate/SLICE_7_CLOSURE.md`](docs/gate/SLICE_7_CLOSURE.md); **R-1 UNMET: no real event may be received**; K06 UNPROVEN; not a release authorization |
| R-1 — the relay (Meta's boundary) | **Plan revision 13**; step 1 (Meta's GET, Meta's signature, the inbound limit, mutual TLS) **CLOSED at `e9fac51`** ([`docs/gate/R1_STEP1_DELIVERY.md`](docs/gate/R1_STEP1_DELIVERY.md)); step 2 (the transformation, the relay's signature, `thread_ref`) **CLOSED at `da3d778`** ([`docs/gate/R1_STEP2_DELIVERY.md`](docs/gate/R1_STEP2_DELIVERY.md)); step 3 (the delivery to TURAB, §5.1's answers) **CLOSED at `79c232b`** ([`docs/gate/R1_STEP3_DELIVERY.md`](docs/gate/R1_STEP3_DELIVERY.md)); step 4 (duty 7, OVERSIZE, R-1's evidence and closure record) **CLOSED at `63a3e95`** ([`docs/gate/R1_STEP4_DELIVERY.md`](docs/gate/R1_STEP4_DELIVERY.md); closure record [`docs/gate/R1_CLOSURE_RECORD.md`](docs/gate/R1_CLOSURE_RECORD.md): conditions 9, the barriers' state, and 11, the run entry point, **NOT MET**); step 5 (the run entry point `python -m turab_relay`) **CLOSED at `4f2f430`** ([`docs/gate/R1_STEP5_DELIVERY.md`](docs/gate/R1_STEP5_DELIVERY.md)); **every step closed; R-1 not closed:** conditions 9 (the operators' measurement of the barriers) and 11 (the deployment's layers in front of the relay) open; the relay's code is tested on synthetic notifications only; no deployment, no secret — see [`docs/gate/R1_RELAY_PLAN.md`](docs/gate/R1_RELAY_PLAN.md) (Meta's requirements: [`docs/gate/evidence/R1-META-SOURCES.txt`](docs/gate/evidence/R1-META-SOURCES.txt)); **R-1 UNMET: no real event may be received** |
| Slice 8 — External Acquisition / Assisted Entry / Self-service | **Closed at `d7b0532` under the delegation of 2026-12-18, the closure accepted by the user on 2026-12-25**, not independently reviewed, with limits and deferred rows — see [`docs/gate/SLICE_8_CLOSURE.md`](docs/gate/SLICE_8_CLOSURE.md); plan revision 21; the work proceeded **under the delegation** (P2 accepted, CORRECTION-009 approved, Q-C3 decided, steps 1 to 5 authorized; each step accepted under the delegation, **not independently reviewed**); **step 1 delivered** (`0009` applied as approved, the lead workflow service; bound run `2a8b1c3`) — see [`docs/gate/SLICE_8_STEP1_DELIVERY.md`](docs/gate/SLICE_8_STEP1_DELIVERY.md); **step 2 delivered** (the addendum activated: the contact attempt, the status, the Call Brief, the paged queue; bound run `49ddeac`) — see [`docs/gate/SLICE_8_STEP2_DELIVERY.md`](docs/gate/SLICE_8_STEP2_DELIVERY.md); **step 3 delivered** (CORRECTION-009 applied; the REQUEST conversion, its body parsed exactly; the unknown lead `403`, recorded; bound run `c4a3a80`) — see [`docs/gate/SLICE_8_STEP3_DELIVERY.md`](docs/gate/SLICE_8_STEP3_DELIVERY.md); **step 4 delivered** (the Direct Interest: eligible at the moment of writing for every caller, absent and not eligible one answer, one `ACTIVE` interest per pair; bound run `2aa0773`) — see [`docs/gate/SLICE_8_STEP4_DELIVERY.md`](docs/gate/SLICE_8_STEP4_DELIVERY.md); **step 5 delivered** (the four mandatory tests end to end; the closure evidence, [`docs/gate/SLICE_8_EVIDENCE.md`](docs/gate/SLICE_8_EVIDENCE.md), not a STOP GATE; bound run `c9990a1`) — see [`docs/gate/SLICE_8_STEP5_DELIVERY.md`](docs/gate/SLICE_8_STEP5_DELIVERY.md); **step 6 delivered** (Q-C3: exact parsing on four routes; three defects of step 3's conversion fixed; bound run `be738ce`) — see [`docs/gate/SLICE_8_STEP6_DELIVERY.md`](docs/gate/SLICE_8_STEP6_DELIVERY.md); **step 7 delivered after the closure** (Q-C4: exact parsing on the criteria route; a defect of steps 3 and 6 fixed; bound run `6863bf9`) — see [`docs/gate/SLICE_8_STEP7_DELIVERY.md`](docs/gate/SLICE_8_STEP7_DELIVERY.md); **step 8 delivered after the closure** (`GET /requests/{id}` shows a number as it is stored; bound run `10d4aa6`) — see [`docs/gate/SLICE_8_STEP8_DELIVERY.md`](docs/gate/SLICE_8_STEP8_DELIVERY.md); the plan — see [`docs/gate/SLICE_8_PLAN.md`](docs/gate/SLICE_8_PLAN.md); PROPERTY assisted entry, real self-service and PROPERTY claims declared deferred; SALE only; R-1 UNMET; K06 UNPROVEN; not a release authorization |
| Slice 9 — AI Assistance / Advanced Identity Signals | **Closed** at `2976163` on the user's order of 2026-12-26, not by a review: every row of the allowed scope delivered — see [`docs/gate/SLICE_9_CLOSURE.md`](docs/gate/SLICE_9_CLOSURE.md); none of its steps is independently reviewed — see [`docs/gate/SLICE_9_PLAN.md`](docs/gate/SLICE_9_PLAN.md); **step 1 delivered** (`0010`, the deterministic extractor, the proposal service; bound run `a592fed`) — see [`docs/gate/SLICE_9_STEP1_DELIVERY.md`](docs/gate/SLICE_9_STEP1_DELIVERY.md); **step 2 delivered** (the addendum's six operations, 77 in all; `TURAB_AI_ASSISTANCE`, off unless exactly `on`; bound run `c8c0ad6`) — see [`docs/gate/SLICE_9_STEP2_DELIVERY.md`](docs/gate/SLICE_9_STEP2_DELIVERY.md); **step 3 delivered** (identity signals `rules-0.3.0`, asked for by name; the default unchanged; bound run `2971533`) — see [`docs/gate/SLICE_9_STEP3_DELIVERY.md`](docs/gate/SLICE_9_STEP3_DELIVERY.md); **step 4 delivered** (the closure evidence; bound run `ee1fde3`) — see [`docs/gate/SLICE_9_EVIDENCE.md`](docs/gate/SLICE_9_EVIDENCE.md); **step 5 delivered** (`0011`: the four states of construction, identical images; `rules-0.3.0` the default, by CORRECTION-010; 78 operations; bound run `5913e74`) — see [`docs/gate/SLICE_9_STEP5_DELIVERY.md`](docs/gate/SLICE_9_STEP5_DELIVERY.md); **step 6 delivered** (semantic discovery; a thread's summary; the provider layer, connected to nothing; 80 operations; bound run `d8fc9a5`) — see [`docs/gate/SLICE_9_STEP6_DELIVERY.md`](docs/gate/SLICE_9_STEP6_DELIVERY.md); **no language model is connected**: a deterministic extractor proposes, a person decides; SALE only; R-1 UNMET; K06 UNPROVEN; not a release authorization |
| Slice 10 — Pilot Instrumentation | **Closed** at `70f59d0` on the user's word of 2026-12-26, not by a review, with its limits — see [`docs/gate/SLICE_10_CLOSURE.md`](docs/gate/SLICE_10_CLOSURE.md); its four steps delivered, none independently reviewed: the customer's answer ([`docs/gate/SLICE_10_STEP1_DELIVERY.md`](docs/gate/SLICE_10_STEP1_DELIVERY.md)), the reason codes and the requests queue ([`docs/gate/SLICE_10_STEP2_DELIVERY.md`](docs/gate/SLICE_10_STEP2_DELIVERY.md)), the pilot report, 81 operations in all ([`docs/gate/SLICE_10_STEP3_DELIVERY.md`](docs/gate/SLICE_10_STEP3_DELIVERY.md)), the closure evidence ([`docs/gate/SLICE_10_EVIDENCE.md`](docs/gate/SLICE_10_EVIDENCE.md)); bound run `737eb97`; plan revision 4 — see [`docs/gate/SLICE_10_PLAN.md`](docs/gate/SLICE_10_PLAN.md); it builds the instrument, and proves nothing about the hypothesis: no real data exist; SALE only; R-1 UNMET; K06 UNPROVEN; not a release authorization |

Standing: K06 **PASS in the test environment only**, as computed in
[`docs/gate/K06_EVIDENCE.md`](docs/gate/K06_EVIDENCE.md), not independently reviewed; the
same proof on the deployed server is a condition of any deployment; **closed**
at `7f6a83d` on the user's word of 2026-12-27, not by a review, with its limits
([`docs/gate/K06_CLOSURE.md`](docs/gate/K06_CLOSURE.md),
[plan](docs/gate/K06_PLAN.md) revision 6). Not a release authorization; R-1 UNMET. SALE only: rent is deferred (DL-14), and G4-5R with it. The current
suite count and its binding to the tree are in
[`docs/gate/evidence/TEST-RUN-PROVENANCE.txt`](docs/gate/evidence/TEST-RUN-PROVENANCE.txt);
the rules evidenced, in the authorization matrix below. The effective
contract holds 85 operations, 82 of them served ([`docs/api/API_INVENTORY_GENERATED.md`](docs/api/API_INVENTORY_GENERATED.md)).

Handoff package: **v1.0.3** (official), vendored byte-for-byte.

- Gate results and artifact digests: **[`docs/gate/GATE_RUN_REPORT.md`](docs/gate/GATE_RUN_REPORT.md)**
- Freeze record and pinned commit: **[`docs/gate/TECHNICAL_BASELINE_FROZEN.md`](docs/gate/TECHNICAL_BASELINE_FROZEN.md)**
- Object-level authorization design, **FINAL / APPROVED**: **[`docs/rfc/RFC-001-object-level-authorization.md`](docs/rfc/RFC-001-object-level-authorization.md)**
- Authorization evidence: **[`docs/gate/AUTHORIZATION_EVIDENCE_MATRIX.md`](docs/gate/AUTHORIZATION_EVIDENCE_MATRIX.md)**
- Slice 0 closure: **[`docs/gate/SLICE_0_CLOSURE_PACK.md`](docs/gate/SLICE_0_CLOSURE_PACK.md)**
- Slice 1 closure: **[`docs/gate/SLICE_1_CLOSURE_PACK.md`](docs/gate/SLICE_1_CLOSURE_PACK.md)**
- Slice 2 progress, gaps and STOP GATE B: **[`docs/gate/SLICE_2_PROGRESS.md`](docs/gate/SLICE_2_PROGRESS.md)**
- Adopted REQUEST state transitions: **[`docs/gate/REQUEST_STATE_TRANSITIONS.md`](docs/gate/REQUEST_STATE_TRANSITIONS.md)**
- Response to the independent review: **[`docs/gate/REVIEW_RESPONSE_R-S2.md`](docs/gate/REVIEW_RESPONSE_R-S2.md)**
- RFC-001 Appendix A (INV-1 / INV-2): **[`docs/rfc/RFC-001-APPENDIX-A-invariants.md`](docs/rfc/RFC-001-APPENDIX-A-invariants.md)**
- Migration policy (R14.4–R14.7): **[`docs/gate/MIGRATION_POLICY.md`](docs/gate/MIGRATION_POLICY.md)**
- Alembic evidence pack and stated limits: **[`docs/gate/ALEMBIC_EVIDENCE_PACK.md`](docs/gate/ALEMBIC_EVIDENCE_PACK.md)**
- **Design Ledger** — adopted, deferred and blocked decisions: **[`docs/DESIGN_LEDGER.md`](docs/DESIGN_LEDGER.md)**
- Contract corrections (never edit the frozen package): **[`docs/contract/`](docs/contract/)**
- **Core Release Gate inventory** — the 49 red-team scenarios against their tests; **met for SALE in the test environment, with one recorded exception: C01's rent half, which is not built** (48 evidenced, 1 excepted); not independently reviewed, not a release authorization: **[`docs/gate/RELEASE_GATE_INVENTORY.md`](docs/gate/RELEASE_GATE_INVENTORY.md)**
- Environment notes: **[`docs/gate/ENVIRONMENT_NOTES.md`](docs/gate/ENVIRONMENT_NOTES.md)**
- INV-1 / INV-2, approved text and where each half is enforced: **[`docs/gate/INV-1-and-INV-2.md`](docs/gate/INV-1-and-INV-2.md)**
- Run evidence per commit: **[`docs/gate/evidence/`](docs/gate/evidence/)**
- Defect record (BOLA on the Slice 1 command surface, closed): **[`docs/gate/DEFECT-001-command-surface-object-gate.md`](docs/gate/DEFECT-001-command-surface-object-gate.md)**

Slices follow `06_IMPLEMENTATION/IMPLEMENTATION_SLICES_v0.2.md` in order; no
advanced AI work begins before the Core Hypothesis Stop Gate passes.

## Layout

| Path | Contents |
|---|---|
| `docs/handoff/` | The official Developer Handoff **v1.0.3** package, vendored **unmodified** — the authority baseline. Read `docs/handoff/README.md` first. Never edited in place: corrections arrive as a new official package. |
| `docs/gate/` | Execution gate run reports |
| `db/gate/` | Gate harness: contract tests, runner, OpenAPI lint, API inventory generator |
| `db/dev/` | Development database reset (`reset_db.sh`) — applies the frozen baseline, then **stamps** the initial Alembic revision |
| `db/migrations/` | Alembic. The frozen schema **is** the initial migration; autogenerate is refused. See [`docs/gate/MIGRATION_POLICY.md`](docs/gate/MIGRATION_POLICY.md) |
| `db/fixtures/` | Developer fixtures — a coherent Adrar world, authorization edge cases EC1–EC8, market edge cases MF1–MF8 |
| `docs/rfc/` | Design RFCs awaiting or carrying decisions |
| `docs/contract/` | Numbered contract corrections applied on top of the frozen OpenAPI. A correction may only **narrow**; the published package is never edited |
| `docs/api/` | Generated, do not edit: the **effective contract** (frozen package + approved corrections) and the API inventory derived from it |
| `src/turab/` | The service. `auth/` holds actor resolution, the policy layer, scoped loaders and access audit; `services/` the application layer; `api/` the HTTP edge |
| `tests/` | Architecture, policy, authorization, INV-1/INV-2, audit and HTTP tests |
| `.github/workflows/` | CI — rebuilds a clean database from zero, then runs the authorization suite |

Authority order when two documents disagree is fixed by
`docs/handoff/00_START_HERE/FILE_AUTHORITY_AND_VERSION_POLICY.md`. Contradictions
are never resolved silently in code — implementation stops at the affected point
and a decision is raised.

## Running the gate

```bash
db/gate/run_gate.sh      # requires PostgreSQL 16+, standard PG* env vars
```

The runner verifies package integrity, runs the static audit, rebuilds a clean
database, applies the schema, applies the seed twice for idempotency, runs the
database-level contract tests, and lints the OpenAPI contract. Any failure is a
release blocker.


## Running the service and its tests

```bash
python3.12 -m venv .venv && ./.venv/bin/pip install -e ".[dev]"
db/dev/reset_db.sh --fixtures          # a database to work against
./.venv/bin/python -m pytest -q        # needs a full git clone (EN-03)
./.venv/bin/python db/gate/authorization_evidence.py   # regenerate the matrix
```

The service connects as `turab_app`, which owns nothing and can delete nothing
but expired idempotency keys. Given the owner's address, it refuses every request
that needs the database. `reset_db.sh` creates and provisions that role for
development; elsewhere the owner creates it and runs
`db/ops/provision_app_role.py` after each migration (K06,
[`docs/gate/K06_PLAN.md`](docs/gate/K06_PLAN.md) §3).

The owner also runs `db/ops/erase_archived_content.py` every day: it erases the
content of archived messages a year old, or whose consent was revoked, and
`--check` fails when that is late (J03,
[`docs/gate/J03_PLAN.md`](docs/gate/J03_PLAN.md) §6).

Authorization is enforced structurally: routes import no session, repository or
SQLAlchemy, and reach data only through application services backed by
actor-scoped, policy-checked loaders. Architecture tests hold that line; the
cross-account 404 sweep proves it end to end.
