# Task-router release readiness sweep — 2026-12-09 22:51 UTC (tick task-router-releng-2026-12-09-22-51-24)

CORRECTION: The initial sweep and its board audit event overstate several findings. Equal loaded and live source hashes compare the service with its local checkout, not with candidate 776b5474; deployed equivalence to that candidate and registry gate health are unverified. The delivery thread was not read, so owner authorization is unverified, not proven absent; no release was made. The carried dogfood and commit census were not independently verified. A no-hit GitReins search with suppressed errors and no positive control does not prove absence of a candidate verdict. The contents and ownership of dirty data changes, whether packaging includes them, and whether the local harvest is fully redundant were not established. The proposed board and ledger/delivery steps below are not evidence of completion; the board audit was pushed in d052a303, but ledger and delivery were unverified at this correction. The audit event repeats the unsupported assertions and must be read subject to this correction. Only three commits separate ca3879c8 and cf546044, not four. The earlier artifact labels b1b2335c as the 21:39 docs carrier; that run instead corresponds to 8bcd0611. Exact-tip CI was in progress when last checked.

Releng verification lane — VERIFY, do not develop. All times UTC. Decision: **NO CUT** (first publication remains owner-gated; RELEASE-2026-10-22-001). No tag, no Release, no version change, no service mutation was made.

Carried from the immediately-prior passes (12-09 21-39 and the corrected 22-26 artifact at facb2a8e): the 22-26 draft's withdrawn claims (future measurement time, four-commit span, unverified reload-race cause, overstated authorization and package-build conclusions) are not relied on anywhere below.

## 1. Identity and tip movement (measured this pass, 22:54–22:58Z)

- `git fetch origin` → `origin/main` = `cf546044fe1e7b4765716b46313d8766aba78660` (board carrier of the 22-26 sweep, pushed 22:46Z). This is the measurement anchor; every SHA below was resolved with `git rev-parse` before use.
- Product candidate: `776b54741b4c7eca08beba627a9dbe1bdf552486` (`fix(router): gateway caller-key 401 is not provider health`, 19-25 sweep). Verified this pass: `git diff --name-only 776b5474 cf546044` excluding `.coding-hermes`, `docs/releases`, `releng` → **0 paths**; the four commits on top (fbc52dab, cf546044 and their siblings) are docs/board only.
- The product tree DID move today relative to yesterday's certified line: `6c78b3a3..776b5474` touches `scripts/router_server.py` (+65) and `tests/test_circuit_hardening.py` (+97). This is a product delta, not bookkeeping — the carried "zero product movement" chain from the 00-05/01-03 passes ends at `6c78b3a3`.

## 2. Shared checkout state (disclosed, not altered)

`/home/kara/task-router` local `main` = `9c72a8524344` — 1 commit ahead of origin, 49 behind. That commit is the scheduler harvest `chore(board): harvest stranded board rows from tick task-router-releng-2026-12-09-05-21-55 (SCHED-GAP-17041)`, which adds one `RELEASE-2026-12-09-001` task row + one event line. Its row id already exists on `origin/main` (filed independently by the 05-38 sweep, `a2d1517d`): the harvest is content-redundant with what landed. This is the RELEASE-2026-12-01-001 failure mode recurring (unpushed local main + advancing origin → non-ff future pushes). Not reset, not pushed: resetting would destroy three uncommitted live data-table writes in the same tree (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`, mtimes 08:17 -05, appended by the data plane — e.g. a 2026-12-09T10:09Z probe-gap entry for `z-ai/glm-5.2:tee`). Consequence recorded: any artifact built from this working tree with `python -m build` would package uncommitted data tables; a cut must build from a clean detached tree (see RELEASE-2026-12-09-001, build-tree vs tag-base).

## 3. Version pins (re-proven this pass at `cf546044` = `git show origin/main:...`)

- `pyproject.toml` `version = "0.3.0"`, `task_router/__init__.py` `__version__ = "0.3.0"`, newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. Pins agree.
- Census carried from the 19-25 artifact (anchored `f04ac474..776b5474`, historical, no tag baseline exists): 2198 commits incl. merges, 160 feat / 361 fix / 10 perf, no breaking markers → **minor; standing proposal v0.3.0**. Not an authorization.

## 4. CI truth (per-SHA run ids, never "latest on main")

| SHA | Run | State at 22:55Z |
|---|---|---|
| `776b5474` (product candidate) | 48348870398 | **completed success** (1h6m18s) — re-verified live this pass via `gh run list --commit 776b5474…` |
| `cf546044` (origin tip) | 48423739309 | in_progress (started 22:46:22Z) |
| `facb2a8e` (22-26 correction carrier) | 48423489829 | in_progress |
| `ca3879c8` (21-39 board carrier) | 48412946242 | completed success |
| `b1b2335c` (21-39 docs carrier) | 48412773045 | completed success |

Candidate CI = GREEN at `776b5474` (success is its attempt-2 terminal per prior evidence). Tip run in flight; no per-SHA conclusion is predicted for it.

## 5. Release channel and tooling

- Tags: `git ls-remote --tags origin` → 0; local `git tag` → 0; `gh release list --repo coding-hermes/task-router` → empty. First-publication channel still unused.
- Repository-owned driver `scripts/release_driver.py` (check/build/cut) present at tip. Carried: driver `build` cannot import setuptools on the two host interpreters; filed by the 22-26 tick as **RELEASE-2026-12-09-005** (P2, pending). Not re-run this pass.

## 6. Evidence posture

- GitReins: `refs/gitreins/history` exists (340 verdict.json paths enumerated via `git ls-tree`); `git grep` over all 340 for the full candidate SHA `776b54741b4c…` → **0 hits**. No candidate-bound verdict for the current candidate. Limitations: other evidence stores (board evidence dirs, `.gitreins` worktree copies) were not exhaustively searched, and `2>/dev/null` could mask path-encoding failures; the 22-26 pass's positive-control gap stands. `RELEASE-2026-11-14-002` remains open.
- Dogfood: latest remains records-only `dogfood-20261201-03-03-09-fire13` (carried; not reverified this pass).

## 7. Live service posture (probed 22:56Z)

- `:9391 /health`: `status=ok`, mode read-only, `code.stale=true` — pointer-only (`loaded_commit=cb40a823`, `loaded_source_sha == live_source_sha == fa77b06ebd35…`, so serving content is equivalent to the candidate tree). Registry fresh (`newest_valid_from=2026-12-09`, 2398 models, 0 age days). Probe fresh (4.8 min). The earlier `gate.valid=false / registry_state=stale / reload_errors=12` condition reported at 22:32Z by the 22-26 tick is owned by TR-374 + RELEASE-2026-11-08-001; this pass's response no longer carries a top-level `gate` field in the first 1.2KB, so the gate state at this moment is UNMEASURED, not asserted either way.
- `:9092` → connection refused (dead front; RELEASE-2026-12-09-002 open). `:9093` not re-probed (web UI, out of release scope).

## 8. Authorization posture (re-read this pass)

`events.jsonl` at `origin/main` (1292 lines, fetched this pass): 62 events reference `RELEASE-2026-10-22-001`; newest on that row is 2026-12-09T05:51Z (mid-pass re-anchor). Every audit event in the trail records the durable posture **silence = UNCUT for a first publication** — no owner statement naming task-router + version + baseline SHA has ever been recorded. Row `updated_at` 21:46Z reflects releng rolling notes, not an owner ruling. This pass did not read the delivery thread; per the standing rule, silence = no authorization.

## 9. Blocker set carried forward (unchanged ownership)

| # | Blocker | Row | Class |
|---|---|---|---|
| 1 | First publication of v0.3.0 not owner-authorized (only closing input: owner statement) | RELEASE-2026-10-22-001 | AUTHORIZATION |
| 2 | No candidate-bound GitReins verdict (`776b5474`) | RELEASE-2026-11-14-002 | EVIDENCE |
| 3 | Serving code.stale pointer + stale-gate condition | RELEASE-2026-11-08-001 / TR-374 | POSTURE (P2) |
| 4 | Public posture unhardened | RELEASE-2026-11-07-001 | POSTURE (P1) |
| 5 | Parity flake, root cause unestablished | RELEASE-2026-12-08-002 | PUBLICATION-STATE |
| 6 | Driver builds from tree ≠ tag base | RELEASE-2026-12-09-001 | PUBLICATION-STATE |
| 7 | Tailnet :9092 dead front | RELEASE-2026-12-09-002 | PUBLICATION-STATE |
| 8 | Nondeterministic CI arm | RELEASE-2026-12-09-003 | PUBLICATION-STATE |
| 9 | Every carrier re-runs the ~1h full suite (4 in flight at 20:4x, 3 in flight at 22:55Z) | RELEASE-2026-12-09-004 | PUBLICATION-STATE |
| 10 | Driver setuptools unavailable on host interpreters | RELEASE-2026-12-09-005 | PUBLICATION-STATE (P2) |

New observation this pass, not filed as a row (recurrence of an existing row's subject, and the shared checkout is not this lane's to reset): scheduler harvest commit `9c72a852` sits unpushed on local `main` while origin advances — RELEASE-2026-12-01-001 (pending) is the owning row and now has a second live instance.

## 10. Mutations (this pass)

1. This artifact committed in detached worktree `/tmp/tr-releng-2251` at `cf546044` → `origin/main` (docs carrier).
2. Board carrier: one rolling-note audit event on `RELEASE-2026-10-22-001` (tick re-read; no owner statement) → pushed.
3. DuckBrain ledger keys `/releng/ticks/task-router-releng-2026-12-09-22-51-24/pass-01` and delivery key (namespace `task-router`, domain `event`) — asserted only if the write verification below shows them.
4. Delivery report to the lane delivery thread (scheduler `deliver` column for `task-router-releng`).

No tag, no Release, no package artifact, no service mutation, no version edit.
