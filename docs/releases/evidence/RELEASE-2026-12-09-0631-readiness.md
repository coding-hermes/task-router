# task-router Release Readiness Sweep — 2026-12-09 (tick task-router-releng-2026-12-09-06-31-29)

Measured by tick `task-router-releng-2026-12-09-06-31-29`, pass-01 (first fire of this tick id; prior fire `task-router-releng-2026-12-09-06-03-46`, artifact `docs/releases/evidence/RELEASE-2026-12-09-0603-readiness.md`). Releng verification lane — VERIFY, do not develop. All times UTC unless a unit-state line names a host-local offset. Every SHA below was resolved against the fetched remote before use.

## Decision

**NO CUT — carried, unchanged blocker set.** Mechanical gates are green at the remote tip; the cut is held by the same two non-mechanical blockers as the prior fire:

1. `RELEASE-2026-10-22-001` — first publication of `v0.3.0` is owner-gated. No owner statement naming task-router, a version, and a baseline SHA has ever been recorded in this row's history (standing 2026-11-15 / 2026-12-01 corrections; silence = UNCUT for a channel that has never been used).
2. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict exists. Re-proven this fire, not carried: 340 `verdict.json` files under `refs/gitreins/history`, zero hits for the tip and zero for the prior candidate.

One measured change since the prior fire is recorded as an audit event on its owning row rather than a new row: the `:9092` tailnet forward unit is now also inactive (owner `RELEASE-2026-11-08-001`). Shared-checkout divergence widened from 1 ahead / 6 behind to 1 ahead / 8 behind (owner `RELEASE-2026-12-01-001`); it is restated inside the same audit event. No new `RELEASE-*` work row is filed this fire.

No tag, no Release, no version edit, no build artifact, no service mutation, no deploy.

## 1. Identity and tip

- Product root `/home/kara/task-router`; `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router`; default branch `main` (confirmed by fetch, not assumed).
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` resolves to `/home/kara/task-router/.coding-hermes/board` (product repo board).
- **Remote tip (certified surface this fire): `5848e5bdb503c3c39e6fc5cc44879ade09f48d22`** — `board(releng): 2026-12-09 06-03 sweep — NO CUT, two audit events`. Fetched twice during the pass (06:32Z and 06:41Z); unchanged.
- Prior certified tip: `c4306ec9fb8bc8cc97c19b4388066188d9820c6e` (`board(releng): re-anchor 2026-12-09 05-38 sweep to tip 5a0807ad`).
- Products green of record at an ancestor with zero product delta: `398c967b...` (run 48218446950, success).
- Shared checkout: HEAD `9c72a8524344546cc617fc6f58a5cdf0527acd5e`, **1 ahead / 8 behind** `origin/main`, tree clean (`git status --porcelain` empty).
  - The ahead commit is a fleet-harvester board commit (`chore(board): harvest stranded board rows from tick task-router-releng-2026-12-09-05-21-55 (SCHED-GAP-17041)`), board-only: `tasks.jsonl` +1 row, `events.jsonl` +1 event. That row id (`RELEASE-2026-12-09-001`) is present in the remote board with a later `updated_at`, so the harvested content is carried upstream; the local commit is redundant, not lost work.
  - It is diverged from origin, so it cannot be pushed as-is. This pass did not push it, did not rebase it, and did not rewrite it. All measurements and both carriers were made from a detached worktree at the remote tip (`/home/kara/task-router-wt-releng-0631`).
- Process census: the only repo-cwd PIDs are the repo's own read-only services — 1685976 (`scripts/router_server.py --mode read-only`, :9391) and 2166934 (`router_web.py --host 127.0.0.1 --port 9093 --mode read-only`). No selftest, judge, guard, or test battery owned the checkout during measurement.

## 2. Product delta — ZERO product paths; census carried

- `git diff --name-only c4306ec9fb8bc8cc97c19b4388066188d9820c6e 5848e5bdb503c3c39e6fc5cc44879ade09f48d22 -- . ':!releng' ':!.coding-hermes' ':!docs/releases' ':!reports'` → **0 paths**.
- The three paths between the prior certified tip and this tip are bookkeeping only: `.coding-hermes/board/tasks.jsonl`, `.coding-hermes/board/events.jsonl`, `docs/releases/evidence/RELEASE-2026-12-09-0603-readiness.md`. None can reach the shipped package.
- Therefore the product tree at the tip is byte-identical to the certified candidate. Census and bump are carried, not re-counted (last full census, unchanged tree): **2046 non-merge commits `f04ac474..1331c4aa`, feat 160 / fix 360 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0 → minor**. Standing proposal remains **v0.3.0**; no major bump is proposed.
- Version pins re-proven at the tip: `pyproject.toml` `0.3.0` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest CHANGELOG heading `## [0.3.0] - 2026-11-22`.
- Scope limit: excluding `docs/releases` means this diff does not prove equivalence of release-note/readiness documents under that tree; those are not compiled into the package.

## 3. CI truth (per-SHA; never "the latest run on main")

| SHA | Run / check-run | State at measurement (06:35–06:42Z) | Note |
|---|---|---|---|
| `5848e5bd` (tip) | 48241656374 / 148089924019 | **in_progress**, started 06:10:38Z | exact-tip CI **PENDING**, not red |
| `497e7c2c` | 48241551370 / 148089589122 | in_progress, started 06:09:54Z | prior artifact carrier |
| `c4306ec9` (prior certified tip) | 48239248825 / 148081949421 | in_progress, started 05:51:52Z, step 8/15 (`Guard test command (gitreins parity)`) — **advancing**, steps 1–7 completed | runner `GitHub Actions 1000050891` |
| `5a0807ad` | 48238995526 | in_progress at prior fire; superseded carrier | ops evidence |
| `398c967b` (product green of record) | 48218446950 | **success** (03:07:23Z → 04:15:11Z) | tree product-identical to this tip |
| `05d52427` | 48204843748 | success | releng correction carrier |

- The in-flight runs are **normal in-flight, not a stall**: this repository's full suite has run ~36–68 minutes per green run in the last eight runs; the oldest of these started 44 minutes before measurement and its job step counter is advancing.
- No red run exists at any live head. The last product red of record remains `3971ab66` (run 48108808508), the `RELEASE-2026-12-08-002` guard-parity flake leg — owned by that row, not inherited here.
- Honest limit: this tip has **no completed exact-SHA CI yet**. The product green of record is `398c967b` (run 48218446950), whose tree is product-identical to the tip; that is BOUND-VIA-PRODUCT-TREE, not an exact-tip green, and it is recorded that way.

## 4. Release tooling and the driver check

- Repository-owned tooling present and unchanged: `scripts/release_driver.py` (`check` / `build` / `verify-checksums` / `cut`, fail-closed, dry-run by default with a single explicit publish flag), `Makefile` targets `release-check` / `release-build` / `release-dry-run` (each hard-guards on the in-checkout venv interpreter), runbook `docs/releases/release-readiness.md`, prior body `docs/releases/v0.2.0-release-body.md`.
- **Driver `check` PASSED at the tip** in a detached worktree at `5848e5bd` (nothing written). Verbatim receipt:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 5848e5bdb503 is an ancestor of origin/main (5848e5bdb503)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/task-router-wt-releng-0631 (nothing was written)
```

  This invocation passed `--base` equal to the checked-out SHA, so it does **not** exercise the driver-mismatch defect; that defect (`RELEASE-2026-12-09-001`) is carried as previously reproduced and is unchanged because the script is unchanged.
- Gate order read from the script, unchanged: version pins → clean tree → local tag absent → remote tag absent → base landed → CHANGELOG section extractable → (publish leg only) forge CLI on PATH → build → annotated tag at base → tag push → Release create with `dist/` assets. The driver contains **no hosted-CI gate**; exact-SHA CI is verified by this lane, not by the script.

## 5. GitReins / dogfood

- `refs/gitreins/history` (ref `54543061e08bf64ce6c8a53fd2e780fd0176c317`) holds **340** `verdict.json` files. `git grep -l` for `5848e5bdb503c3c39e6fc5cc44879ade09f48d22` → **0 hits**; for `c4306ec9fb8bc8cc97c19b4388066188d9820c6e` → **0 hits**. The candidate-bound verdict gap (`RELEASE-2026-11-14-002`) is open and independently re-proven this fire.
- Dogfood: latest record remains fire15 (2026-12-01), records-only, `PROVENANCE-CLEAN`; it measures no product tree and is not release-grade. QA battery `qa-20261207T140508Z` binds ancestor `d40a4de621d3` with zero product-path delta to the candidate — partial credit, not the gate. No newer battery directory found this fire.

## 6. Channel, posture, host, serving

- Release surface: `git tag --list` → **0 local**; `git ls-remote --tags origin` → **0 remote**; `gh release list` → **empty**. The distribution channel has never been used; first publication is a channel-creation decision, not a tag counter.
- Deployed artifact: **ABSENT** — no `router` executable on PATH; the only installed metadata is the repo venv editable install reporting `0.1.0`. There is nothing deployed to be stale for the CLI surface.
- Forge posture re-measured this fire via the API (read-only): repository `public`; `secret_scanning` = **disabled**; `secret_scanning_push_protection` = **disabled**; `secret_scanning_validity_checks` = **disabled**; dependabot security updates **disabled**; `branches/main/protection` → **404 Branch not protected**. Unchanged from filing; owner row `RELEASE-2026-11-07-001`.
- Serving: `:9391 /health` → **200** (pid 1685976, loaded `cb40a823ea08`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`; `stale: true` is the commit-pointer flag, owned by `RELEASE-2026-11-08-001`; `repo_commit` reports the diverged local HEAD `9c72a852`). `:9093` → **HTTP 200** read-only. `:9092` → **connection refused** (curl exit 7; probe HTTP code 000). Both `task-router-server.service` and `task-router-api-tailnet.service` report `ActiveState=inactive`, `Result=success`, `ExecMainStatus=0`, `NRestarts=0` — the tailnet forward, which the prior fire measured as active since 2026-12-08 06:15:54Z, is now also down. Recorded as an audit event on `RELEASE-2026-11-08-001`.
- Runtime data cache: registry data 2390 models, newest valid-from 2026-12-08 (age 1 day); probe refreshed 05:28Z (66 min at measurement). Not cut-gating; carried observation.
- Host disk `/` → **171G free, 91% used** (prior fire: 177G free / 90%). The improvement of the preceding three fires did not continue this fire; `RELEASE-2026-11-14-004` remains the owning row for the trajectory.

## 7. Blockers and board state (read from `origin/main`'s committed board at the tip)

Board sizes: **639 rows**; nonterminal **222** = 202 pending + 8 blocked + 6 review + 3 todo + 3 failed, cross-checked against `jq -r '.status' | sort | uniq -c` (complete 396, done 11, superseded 9, closed 1).

| Row | Status | Pri | Why it holds a cut |
|---|---|---|---|
| RELEASE-2026-10-22-001 | pending | P1 | Owner authorization + first-publication channel creation (the gate) |
| RELEASE-2026-11-14-002 | pending | P2 | No candidate-bound GitReins verdict (§5) |
| RELEASE-2026-12-09-001 | pending | P1 | Driver build/tag commit mismatch (§4) |
| RELEASE-2026-11-14-001 | pending | P1 | `v0.2.0` shipped in-tree, never tagged → baseline absent |
| RELEASE-2026-11-14-003 | pending | P1 | Correction commit 75914c15 rewrote only `updated_at` |
| RELEASE-2026-11-07-001 | pending | P1 | Public posture: secret scanning / push protection / branch protection disabled (§6) |
| RELEASE-2026-11-14-004 | pending | P1 | Host disk trajectory (171G free / 91%) |
| RELEASE-2026-12-01-001 | pending | P1 | Shared-checkout divergence (refreshed this fire: 1 ahead / 8 behind, §1 and §8) |
| RELEASE-2026-11-08-001 | pending | P2 | Serving `stale=true` + `:9092` backend and tailnet forward both down (§8) |
| RELEASE-2026-11-26-001 | pending | P2 | Driver clean-tree refusal on runtime residue |
| RELEASE-2026-11-09-001 | pending | P3 | Stranded driver branch reconciliation |
| RELEASE-2026-12-08-001 | pending | P1 | Runner-loss red — cleared by rerun per its own note; row not yet re-read by its owner |
| RELEASE-2026-12-08-002 | pending | P1 | Guard-parity flake on ask candidate cache (1F/4P tally) |

Open P0 outside the release family: `TR-390` (pending), `TR-1000397261104277` (review). Neither is in the shipped release path; both are recorded so the shortfall is not read as an exhaustive blocker claim.

## 8. Measurements recorded as events this pass (no new rows)

- **`:9092` tailnet forward now down too.** At the prior fire the backend unit was inactive while `task-router-api-tailnet.service` was active and forwarding to a dead port. This fire both units report `ActiveState=inactive` with `Result=success`, so the advertised tailnet listener is gone as well, and the remaining exposure is the `:9391`/`:9093` read-only listeners reporting `stale: true` with no consumer acting on the flag. Recorded as an audit event on `RELEASE-2026-11-08-001` (serving-posture owner). Not cut-gating: the release surface is a package + tag, and the CLI is not deployed.
- **Shared-checkout divergence refreshed.** Local HEAD `9c72a852` is 1 ahead / 8 behind `origin/main` (prior fire measured 1 ahead / 6 behind). The ahead commit is the stranded harvester board commit described in §1; it is redundant with the remote row it carries. Recorded in the same audit event on `RELEASE-2026-12-01-001` (shared-checkout divergence owner). This pass did not push, rebase, or rewrite that commit and did not fast-forward the shared checkout.

## 9. Mutations, in order

1. Evidence artifact carrier (this file) — committed in a detached worktree at `5848e5bd` and pushed to `origin/main`.
2. Board carrier — note appended to the rolling row `RELEASE-2026-10-22-001`; one audit event each on `RELEASE-2026-11-08-001` and `RELEASE-2026-12-01-001` with `--no-tick-write`; committed and pushed on top of the artifact carrier.
3. DuckBrain ledger record `/releng/ticks/task-router-releng-2026-12-09-06-31-29/pass-01` in namespace `task-router`, read back at the exact key.
4. Delivery to the lane thread.

Nothing else was written. No tag, Release, version edit, build artifact, service mutation, or deploy. The stranded local harvester commit `9c72a852` was left untouched; the shared checkout was not fast-forwarded, reset, or restored. The probe worktree `/home/kara/task-router-wt-releng-0631` is deregistered at the end of the pass.

## 10. Known issues material for any release body

- `RELEASE-2026-12-09-001` — the release driver does not verify that the tagged base equals the tree it built from.
- `RELEASE-2026-11-08-001` — both read-only listeners self-report `stale: true`, no consumer acts on the flag, and since 2026-12-09 the `:9092` backend and its tailnet forward are both down.
- Runtime cache reload errors (`JSONDecodeError` on `registry.json`) — a newer registry may not be picked up without a restart.
- Raw disabled forge security settings on a public repository (`RELEASE-2026-11-07-001`).
