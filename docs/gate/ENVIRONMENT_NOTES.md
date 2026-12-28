# Environment notes

Observations about the development environment that affect how results should
be read. Kept separate from engineering records on purpose: an environmental
interruption is not a defect, and a defect must not be excused as one.

---

## EN-01 · PostgreSQL is not running after a container restart

**Observed:** 2026-09-19, several times during one working session.
**Effect on results:** a test run started while the server is down reports
200+ errors that are all one connection failure. Those runs are not results.

### Evidence

| Observation | Value |
|---|---|
| `starting PostgreSQL 16.13` entries in `postgresql-16-main.log` | many, most recently 16:01:03, 16:17:08, 17:02:53 UTC |
| `database system was not properly shut down; automatic recovery in progress` | **12** occurrences |
| Log lines recording a shutdown request (`received … shutdown request`, `shutting down`) | **0** |
| Host uptime, measured at 17:12 UTC | **11 minutes** — the host booted at ≈17:01, immediately before the 17:02 start |
| Memory at the time of a restart | 576 MB used of 16 095 MB; no cgroup memory limit exposed |
| `dmesg` | not readable in this container, so an OOM kill could be neither confirmed nor excluded from that source |

### What the evidence supports

The server was **never asked to stop**: not once in the log. Combined with a
host uptime shorter than the session, the observations are consistent with
**the container being restarted by the platform, with PostgreSQL not
configured to start at boot**. Memory pressure is not supported — 3.6% of RAM
was in use — though the absence of `dmesg` means an external kill cannot be
excluded on that evidence alone.

### What is deliberately NOT concluded

No cause is asserted beyond the above. In particular this note does **not**
claim the application, the test suite or any migration caused it: no such link
was tested, and none of the restarts coincided with a specific operation in a
way that would support one. Equally it is not filed as "just the environment"
and forgotten — if a restart is ever observed to follow a particular operation
reproducibly, that is a new observation and this note is wrong.

**Observed again:** 2026-10-20, in a fresh cloud container, during the
addendum to Slice 6 step 1. The server refused connections; `/proc/uptime`
read 408 s, and the last lines of `postgresql-16-main.log` record no
shutdown request. The affected command (a probe database rebuild) was
re-run after `service postgresql start`; no result is reported from the
interrupted attempt.

### Handling

- `service postgresql start` and re-run; the affected run is discarded, not
  reported.
- `tests/conftest.py` now fails fast with one readable message naming this
  note, instead of 200+ identical connection errors. The check is
  `test_postgres_is_reachable`-adjacent and costs one connection attempt.
- Every result reported in the engineering records was produced by a run that
  completed against a live server. Where a run was interrupted, it was re-run
  and the re-run is what is reported.

---

## EN-02 · The application connects as a superuser that owns every table

**Observed:** 2026-10-05, Slice 5 step 0, measurement D
(`docs/gate/evidence/SLICE5-PLAN-MEASUREMENTS.txt`, at `658a86d`).
**Recorded:** in the review of `288bfdb`, which allowed this note to be
recorded now and kept the decision on the role separate (Slice 5 plan,
G5-13).

### Evidence
- **The role.** The application, the test suite and the gate all connect as
  `turab`, with `rolsuper = true`.
- **Ownership.** `turab` owns every table of the `turab` schema.
- **Privileges.** `has_table_privilege` is true for INSERT, UPDATE, DELETE
  and TRUNCATE on each of the six tables measured:
  - `match_reviews`;
  - `opportunities`;
  - `tasks`;
  - `interactions`;
  - `task_completion_events`;
  - `opportunity_responses`.

### What the evidence supports
- **No GRANT restricts the application.** Every protection of market history
  is a trigger:
  - `prevent_core_delete`;
  - `prevent_immutable_history_change`;
  - the gate triggers.
- **An ordinary statement fires those triggers.** Gate T9 and Slice 5's B18
  and B19 measured a refused DELETE.
- **A superuser, or the owner, is not bound by them.** Each of the following
  would avoid them. This is reasoned from the PostgreSQL 16 documentation,
  not measured here:
  - `ALTER TABLE … DISABLE TRIGGER`, which the owner may run (*ALTER TABLE*);
  - `SET session_replication_role = replica`, which a superuser may set
    (*Server Configuration — Client Connection Defaults*);
  - `TRUNCATE`, which "will not fire any ON DELETE triggers that might exist for the tables" (*TRUNCATE*, Notes).

### What is deliberately NOT concluded
- **This note is not a K06 result.** K06 reads: "Application role cannot
  hard-delete protected REQUEST/PROPERTY/OFFER/CLAIM/RESOLUTION/OPPORTUNITY
  history". Under this role, that has not been shown.
- **T9 is narrower than K06.** It proves that the triggers refuse an
  ordinary DELETE, and is labelled as such. It is not evidence for K06, and
  it is not cited as K06.
- **No document under `docs/gate` declares K06 PASS** at the time of this
  note.
- **No harm is claimed.** No path of the application issues TRUNCATE,
  DISABLE TRIGGER or `session_replication_role`.

### Handling
Until a non-superuser, non-owner application role has been tested and shown
unable to get past the guards:
- K06, and any release gate that depends on it, is reported **UNPROVEN**,
  never PASS;
- every result that rests on a trigger states that it holds against the
  application's ordinary statements only.

The remedy, and the point at which it becomes mandatory, are decided under
the Slice 5 plan, G5-13 (b). They are not decided here.

**Decided in the review of `3a797d8`:** G5-13 (b), option (ii). The remedy
is a separate, cross-cutting step, mandatory before any release gate. Until
a test under a non-superuser, non-owner application role passes, K06 stays
UNPROVEN, and STOP GATE E's document states it so.

### Addendum of 2026-12-27 — the remedy is made
The text above is kept as it was written. It was true until `99e672f`.
- **The application no longer connects as `turab`.** It connects as
  `turab_app`, which is not a superuser and owns nothing
  (`K06_STEP1_DELIVERY.md`), and it refuses a role that could get past the
  guards (`K06_STEP2_DELIVERY.md`).
- **`turab` is still a superuser that owns every table.** It is now the owner's
  role: migrations, provisioning, the PostgreSQL gate and the tests' own
  arrangement use it. The application's requests do not.
- **K06's status is not stated here.** It is computed in `K06_EVIDENCE.md`.

---

## EN-03 · The suite needs the full git history

**Observed:** 2026-10-20, in a fresh cloud container whose clone was
shallow (50 commits; `git rev-parse --is-shallow-repository` → `true`),
during the review of `b6a08e7`.

### Evidence

| Observation | Value |
|---|---|
| Full suite on the shallow clone | 2416 passed, **10 errors**, all in `tests/test_slice4_stop_gate_d.py` |
| Where they fail | the `tree` fixture: `git archive <commit>` on the commit `SLICE_4_STOP_GATE_D.md` is bound to, which a 50-commit clone does not contain |
| After `git fetch --unshallow` | the same 10 tests pass; the suite is 2426/2426 |

### What the evidence supports

The fixture rebuilds the tree STOP GATE D records from the commit it is
bound to (review of `f5a9d88`, decision 2), so it needs that commit's
objects. A shallow clone lacks them. The 10 errors are an environment
condition, not results: they say nothing about the code under test.

### What is deliberately NOT concluded

That only these 10 tests depend on history. Only this file failed on a
50-commit clone; a shallower clone could reach other history-dependent
code (for example `git diff` against a recorded commit) not exercised
here.

### Handling

- Run the suite on a full clone (`git fetch --unshallow`) before reporting
  a result. A run on a shallow clone is discarded, not reported.
- A run discarded for this reason is named as such, as EN-01 asks for a
  run interrupted by a stopped server.

---

## EN-04 · The suite did not run on GitHub

**Observed:** 2026-12-27, during the release gate's inventory
(`RELEASE_GATE_INVENTORY.md` §3). Repaired in the change that adds this note.

### Evidence

| Observation | Value |
|---|---|
| Runs of the workflow up to `9ab72df` | 352; 5 succeeded, all on 2026-09-18 |
| Since `d9e65b7` (2026-09-19) | 345 failed at "Install client tooling", 1 cancelled |
| The job that runs the suite | skipped every time: it waits for the job that failed |
| The repaired steps on a clean clone, a new Python 3.12 environment, the newest packages | `run_gate.sh` exits 0; the suite passes in three parts |

### What the evidence supports

Two settings stopped every run at the installation: Python 3.11, where
`pyproject.toml` requires 3.12, and `ubuntu-latest`, whose image no longer
offers `postgresql-client-16`. Four more would have affected the suite's job, as
the clean clone showed:

| Setting before | What it breaks |
|---|---|
| a checkout of one commit | the tests that read recorded commits (EN-03) |
| packages outside `.venv` | the tests that start `.venv/bin/python` by its path |
| `pytest` | 36 test files do not load: they import `tests.*`, and `pytest` does not add the repository's root to the import path (`python -m pytest` does) |
| the evidence step without `--no-run` | nothing; it runs the whole suite a second time |

The first run that reached the suite (`fe15861`, run 52295605841) passed 5934 of
5938 cases. The four failures had two causes that the clean clone could not show:

| Cause | Repair |
|---|---|
| Python 3.12.16 there, 3.12.3 here: `ipaddress` now counts `::ffff:127.0.0.1` as loopback, so the relay accepted over plain `http` a spelling that `R1_STEP3_DELIVERY.md` §9.2 refuses | the relay's code decides it, and no longer asks Python |
| the server answered on every local address, and tests need `127.0.0.2` to refuse | the workflow publishes the server on `127.0.0.1` alone |

### What is deliberately NOT concluded

- That the next run on GitHub passes. The clean clone is not GitHub's machine;
  only a run there is evidence of it.
- That a pass there stays reproducible. The project fixes no package version, so
  each run installs the newest ones, and a new release can fail an unchanged
  commit.
- That the results recorded since 2026-09-19 were wrong. They are local runs,
  each bound to its commit. They were never confirmed on GitHub.

### Handling

- The settings are in `.github/workflows/postgres-execution-gate.yml`, each
  with its reason beside it.
- After a push, the run on GitHub is read. A record that says "CI passes" names
  the run.
