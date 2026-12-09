# Task-router release readiness — 2026-12-09 20:47 tick

Measured 2026-12-09 20:48–21:00Z by tick `task-router-releng-2026-12-09-20-47-59`.

Live probes this fire: `git fetch` + product-path diffs at 20:49Z; `gh run list` / per-SHA
check-runs / attempt-1 job + log fetch at 20:52–20:55Z; release-driver `check` in a clean
detached worktree at the tip at 20:54Z; `/health` on :9391 and loopback probes on :9093/:9092 at
20:50Z; `df`/`uptime`/`git worktree list` at 20:50Z; GitReins ref search at 20:51Z; scheduler
`/api/v1/projects` (paged, `total=743`) and `/api/v1/ticks` at 20:51–20:53Z; board and events read
from `git show origin/main:...` at 20:51Z.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact, no service
mutation, no worker dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision — NO CUT (carry)

The product tree is **identical** to the candidate `776b5474`
(`git diff --name-only 776b5474 origin/main` with the structural exclusions → **0 paths**), whose
exact-SHA CI is **terminal green** (run `48348870398` attempt 2; check-run `148587877869`
`completed/success` at 20:21:04Z). Blocker order is unchanged and all four are still open:

1. **Release tooling can build one tree and tag another** — P1 `RELEASE-2026-12-09-001`
   (the driver's cut verb tags `--base` while building from the project dir; its gate list holds no
   tree-vs-base comparison).
2. **Exact-tip green is not deterministic** — P2 `RELEASE-2026-12-09-003`. This fire adds a
   second measured failure of the same test arm (see §3) and appends it to that row.
3. **No candidate-bound GitReins verdict** — `RELEASE-2026-11-14-002`; 340 `verdict.json` entries
   under `refs/gitreins/history`, zero hits for the tip or for `776b5474`.
4. **First publication not authorized** — `RELEASE-2026-10-22-001` (`pending`, `deferred=true`,
   `defer_review_by=2026-12-20`); 0 local tags, 0 remote tags, 0 Releases; `ci.yml` has no tag
   trigger.

Were those cleared the cut would be **v0.3.0**: pins agree, `CHANGELOG` newest heading `[0.3.0]`,
census bump rule minor with 0 breaking markers (carried on an unchanged product tree).

## 1. Identity, tip and carry

- Authority remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge
  `coding-hermes/task-router` derived from that URL, not from the folder name.
- `origin/main` at fetch (20:49Z) = `2587e3e854786eb9758328469a340e2a24482d19` — the 20-29 fire's
  correction commit. Three commits since the last carrier `3f6edf58`: `182f69b0` (artifact),
  `cad05c10` (board), `2587e3e8` (artifact correction). Changed paths across that span:
  `.coding-hermes/board/tasks.jsonl` and `docs/releases/evidence/RELEASE-2026-12-09-2029-readiness.md`
  only — bookkeeping by both subject and path.
- Certified candidate carried: `776b54741b4c7eca08beba627a9dbe1bdf552486` (exact-tip terminal green,
  run `48348870398` attempt 2).
- Shared checkout `/home/kara/task-router` sits at `9c72a852` — **1 ahead / 40 behind** `origin/main`,
  dirty on `data/tables/model_catalog.jsonl`, `data/tables/models.jsonl`,
  `data/tables/probe_gaps.jsonl` (17 insertions, no deletions). Read-only this pass; not
  fast-forwarded and not reconciled (owner `RELEASE-2026-12-01-001`). The local-only commit
  `9c72a852` is a board harvest whose rows are present upstream — superseded, not stranded.
- Contention census: the only repo-CWD process owners are the repo's two long-running read-only
  servers (PID 1685976 on :9391, PID 2166934 on :9093) plus this pass's own shell and scratch
  worktree. No selftest, judge, guard, build, or sibling releng session owns the checkout.

## 2. Product delta — zero, census carried

- `git diff --name-only 776b5474 2587e3e8 -- . ':!releng' ':!.coding-hermes' ':!docs/releases' ':!reports'`
  → **0 paths**.
- The last product movement remains `776b5474` (`fix(router): gateway caller-key 401 is not provider
  health`): 2 paths — `scripts/router_server.py`, `tests/test_circuit_hardening.py`.
- Census carried unchanged from the 19:25 pass over `f04ac474` → `776b5474`: 2198 commits (2094
  non-merge + 104 merges), feat 160 / fix 361 / perf 10, `breaking_subjects=0`, anchored
  `BREAKING CHANGE` footers 0 → **bump rule minor → v0.3.0**. Not re-run: the product tree is
  byte-identical, and a re-count over the same range would only restate it.
- Version pins re-read at the tip worktree by the driver this fire: `pyproject.toml` `0.3.0`,
  `task_router/__init__.py` `__version__ = "0.3.0"`, `CHANGELOG.md` newest heading `[0.3.0]`.
- Two lane-report artifacts dated 2026-12-09 sit inside the exclusion set (`docs/releases`), so the
  zero above does not certify them as non-shipping inputs; `docs/releases/release-readiness.md` is a
  runbook and no release note file was changed this fire.

## 3. CI truth per SHA

`gh run list --repo coding-hermes/task-router`, read 20:52Z.

| SHA | run id | status at 20:52Z | note |
|---|---|---|---|
| `2587e3e8` (tip) | 48399856272 | **in_progress** (14m) | bookkeeping carrier; receipt re-taken at delivery |
| `cad05c10` | 48399600489 | **in_progress** (15m) | board carrier |
| `182f69b0` | 48399341288 | **in_progress** (17m) | artifact carrier |
| `3f6edf58` | 48397586019 | **in_progress** (26m) | 20-29 artifact carrier |
| `776b5474` (candidate) | 48348870398 | **success** (attempt 2, 20:21:04Z) | attempt 1 on the byte-identical commit was **failure** |
| `30f293ca` | 48345344072 | success | |

30-run window (read 20:52Z): **26 completed = 25 success / 1 failure** (`48306387303`, `2cacd8f4`,
the arm's red of record on `RELEASE-2026-12-09-003`); 4 in_progress (the table above).

**New measurement this fire — the nondeterministic arm failed a second time, and I fetched the
attempt-1 log rather than inheriting the claim.** `repos/.../actions/runs/48348870398/attempts/1/jobs`
returns job `test` `conclusion=failure`, failing step `Full test suite (pure JSON — no duckdb
needed)`. The attempt-1 artifact log carries exactly:

```
1 failed, 3364 passed, 13 skipped, 6 warnings in 1938.24s (0:32:18)
2026-12-09T16:58:40Z FAILED tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged
```

That is the same test, same step, same shape as the 12:53Z red (`48306387303`: "1 failed, 3359
passed, 13 skipped"). The arm has now failed **twice on product-identical trees**, and the
immediately following attempt on the byte-identical commit passed. No failure rate is claimed from
two instances; the row's tally is updated by an audit event this fire instead.

The candidate's green is **terminal and exact-SHA**. A carrier's green is not the product's CI; the
product binding is `776b5474`.

Queue pressure is visible for the first time: four bookkeeping-only pushes each start a ~1h
full-suite run, so the exact-SHA gate the cut depends on now lags ~25–30 min behind the tip it is
certifying. Filed as `RELEASE-2026-12-09-004` (§9).

## 4. Release preflight — re-run fresh at the tip

`scripts/release_driver.py check --tag v0.3.0 --base 2587e3e8…` in a clean detached worktree at
`/home/kara/.hermes/cache/scratch/releng-tr-2047` (`git status --porcelain` = 0 lines). Exit status
captured without a pipe:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 2587e3e85478 is an ancestor of origin/main (2587e3e85478)
CHECK PASSED: v0.3.0 is cuttable from …/releng-tr-2047 (nothing was written)
EXIT=0
```

Two limits restated: the driver does not consult CI at all (green-on-SHA is a separate manual step in
its runbook), and it does not compare the tree it would build against `--base` — open P1
`RELEASE-2026-12-09-001`.

Repository-owned release tooling inventoried, not invoked beyond `check`: `scripts/release_driver.py`
(fail-closed check/build/cut; cut is the single publish path — annotated tag at the base, tag push,
GitHub Release carrying the promoted CHANGELOG section, dist tree + SHA256SUMS), `Makefile` targets
`release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`.
Pre-push gates on the gated branch: `ci_gate_check.py`, `board_commit_boundary_gate.py`,
`null_debt_invariants.py --inv4-diff`. No escape-hatch env was set this fire.

## 5. GitReins

`git grep -l <sha> refs/gitreins/history` over **340** `verdict.json` entries: **0 hits** for
`2587e3e8` and **0** for `776b5474`. No candidate-bound judgment exists. Owner
`RELEASE-2026-11-14-002` unchanged.

## 6. Release channel and authorization

- Tags: `git tag` → 0 local; `git ls-remote --tags origin` → 0 refs. Releases: `gh release list` →
  empty. The first-publication channel is still unused.
- `.github/workflows/` holds only `ci.yml` (`push: branches: [main]`, `pull_request`,
  `workflow_dispatch`) — a tag push starts no verification run.
- `RELEASE-2026-10-22-001`: `pending`, `deferred=true`, `defer_review_by=2026-12-20`, last updated
  2026-12-09T20:35:58Z by the 20-29 fire's rolling note. No owner statement naming task-router + a
  version + a baseline SHA exists — silence = UNCUT for a first publication (standing 2026-11-15 /
  2026-12-01 corrections).

## 7. Serving and deployed binary — staleness

- `127.0.0.1:9391` `/health` at 20:50:06Z: `status ok`, `mode read-only`,
  `code.loaded_commit cb40a823ea08`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`,
  `code.repo_commit 9c72a8524344`, `code.stale true`, `registry.models 2398`, `registry.age_days 0`,
  `probe.age_minutes 13.8` (29 providers: **10 OK / 16 DOWN / 3 DISABLED**; the 20:30Z reading was
  11 OK / 15 DOWN / 3 DISABLED).
- Distance to the tip: `cb40a823` → `2587e3e8` is **65 commits** with **16 product-path**
  differences (exclusion set `':!.coding-hermes' ':!docs' ':!reports'`): 13 `data/tables/*` files,
  `data/null_reasons.jsonl`, `data/state/seed_cache/manifest.json`, `scripts/router_server.py`, and
  three test files. The listener serves a product tree materially behind the release candidate.
  Owner `RELEASE-2026-11-08-001`, open (P2).
- `127.0.0.1:9093` (read-only web UI) → **200**. `127.0.0.1:9092` → **000**, nothing bound on
  loopback; owner `RELEASE-2026-12-09-002`, open.

## 8. Host

`/` → **219G free, 88% used** (`/dev/nvme0n1p2`, 1.8T) at 20:50Z — improved from 177G / 90% at
20:30Z. Load average 4.73 at 20:50Z. `git worktree list` → **86** trees. This verify-only pass
reaped nothing and mutated no service.

## 9. Board

Tip board (`origin/main`): **641 rows**, no duplicate ids in the id projection. Status census: 396
complete, 204 pending, 11 done, 9 superseded, 8 blocked, 6 review, 3 todo, 3 failed, 1 closed.
`RELEASE-*` family: **18 ids** — 15 pending, 3 complete.

Readback of the 20-29 fire's board carrier — **landed**, verified against the tip's committed row
(`RELEASE-2026-10-22-001`, `updated_at` 2026-12-09T20:35:58Z), not against its own claim; the note
tail carries the four ordered blockers and the driver `CHECK PASSED` line.

Filed this fire (dedupe-checked against 641 rows for cadence, cooldown, CI-queue, workflow and
full-suite terms — no existing row owns either):

- **`RELEASE-2026-12-09-004`** (P3, chore): every evidence/bookkeeping carrier re-triggers the
  ~30–64 min full suite; four were in flight at 20:52Z, so the exact-SHA gate the cut depends on
  lags the tip by ~25–30 min. Acceptance: a deterministic, verifiable policy (path-ignore or commit
  convention) proven not to weaken `ci_gate_check.py`'s admission rule, with a before/after run
  count on the same tree class.
- **Audit event on `RELEASE-2026-12-09-003`**: the arm's second measured failure (attempt 1 of
  `48348870398`, counters and test name in §3). Row status untouched — it still owns the fix.

Also carried without a new row: the stranded sibling carrier (§11) and the fleet-ops cadence
observation (§10) — neither is dispatchable work on this board.

## 10. Fleet-ops observation — lane cadence is fleet-wide, not this lane's config (not filed here)

The scheduler's own records, read this fire from `/api/v1/ticks` (400-tick window spanning
2026-12-09 13:40Z → 20:52Z) and `/api/v1/projects` (paged over `total=743`):

- `task-router-releng`: **13 ticks in that 7h11m window**; the previous tick completed at
  20:38:48Z and this one spawned at 20:47:59Z — a **9m11s** gap.
- Its project row: `admission_mode=cooldown`, `cooldown_s=86400`, `cooldown_floor_s=21600`,
  `cooldown_pin_s=86400` (pinned by `fleet-toml-import`), `bump_active=false`, `no_progress_ticks=0`,
  `consecutive_failures=0`, `daily_budget_usd=0`, `spent_daily_usd=13.2819425`.
- **Not lane-specific**: across the same window the fleet's releng lanes each fired 14–17 times
  (dagger-v2 17, consensus 16, duckbrain 16, boardctl/monitoring/muster 15, crier/gitreins/
  voice-mode/warpfs 14), and the repo already holds **18** readiness artifacts dated 2026-12-09
  against a 86400 s cooldown.

Conclusion: admission is running far above policy **fleet-wide**, so this is a scheduler-side
finding, not a task-router config defect — it cannot be fixed from this repo, and it is not filed on
this board. Delivered for the fleet owner.

**Correction to the 20-29 artifact.** That pass reported the row's `last_run_at=null` and read it as
"the scheduler never stamped the run". The projects API exposes no `last_run_at` field at all; the
fields are `last_tick_started` / `last_tick_completed`, and both are populated
(`2026-12-09T15:47:59-05:00` / `15:38:48-05:00`). The contradiction with the cooldown is therefore
real and measured, not an artefact of a null field. That pass's `38 records / 32 stems` count for
the DuckBrain key family is unaffected.

## 11. Stranded sibling carrier — third disclosure, now classified

Tick `task-router-releng-2026-12-09-19-04-06` still holds unpushed commit `6d4876a4` (its
`RELEASE-2026-12-09-1904-readiness.md`, 186 lines) in
`/home/kara/.hermes/cache/scratch/releng-tr-1904`, with `events.jsonl` and the artifact additionally
dirty.

Classified this fire rather than re-disclosed blind: its central measurement — the attempt-1 red at
`776b5474`, with the failing test named — is now **on the board** via this fire's audit event on
`RELEASE-2026-12-09-003`, and its other findings were superseded by the 19:25 and 20:29 passes
(which measured the attempt-2 green that refutes its "tip is red" headline). The carrier is therefore
redundant, not lost work. Not pushed — a verify-only pass must not publish another tick's carrier —
and it is safe to reap when the scratch tree prunes.

## 12. Mutations in order (this pass)

1. This artifact committed in the detached worktree at `2587e3e8` and pushed to `origin/main`
   (evidence carrier), subject to the repo's pre-push gates; the gate verdict is recorded at
   delivery.
2. Board carrier: `RELEASE-2026-12-09-004` created (P3); audit event appended to
   `RELEASE-2026-12-09-003`; rolling note appended to `RELEASE-2026-10-22-001`; pushed. No status
   change on any existing row.
3. Scratch worktree `releng-tr-2047` reaped.
4. DuckBrain ledger, namespace `task-router`, domain `event`:
   `/releng/ticks/task-router-releng-2026-12-09-20-47-59/pass-01`, then a `-delivery` sibling
   carrying the send receipt.
5. Delivery to the lane thread resolved live from the scheduler row
   (`telegram:-1003310984808:137810`).

No tag, no Release, no package artifact, no service mutation, no version edit.

## 13. What was not measured

- The tip carrier's own run `48399856272` and the three carriers behind it were **in_progress** at
  record time; their terminal readings are re-taken at delivery and owed to the next pass if still
  unfinished. No verdict here is predicted.
- No artifact build (`release-build`), no dry-run of the cut path, no dogfood battery, no GitReins
  run, no service restart.
- The failing arm's root cause is still unestablished; two instances do not fix an order/time
  dependency or rule one out, and no failure rate is published from them.
- `:9092` was probed on loopback only; the tailnet front was not re-probed.
- The shared checkout's three dirty `data/tables` files were not attributed to a writer.
- The cadence observation names a fleet-wide symptom and no cause; the scheduler's admission code
  was not read this pass.

## 14. Next actions for a cut (unchanged)

1. Land `RELEASE-2026-12-09-001` so the cut path cannot tag a base different from the tree it builds.
2. Close `RELEASE-2026-12-09-003` with a deterministic fix, so the exact-tip green is reproducible
   rather than a coin flip.
3. A full-mode GitReins run graded at the cut SHA (closes `RELEASE-2026-11-14-002`).
4. An owner statement naming `task-router`, `v0.3.0` and a baseline SHA (lifts
   `RELEASE-2026-10-22-001`, deferred to 2026-12-20).
5. Then the repository's own dry-run, then its cut verb from a clean checkout at the base — never a
   hand-cut tag.
