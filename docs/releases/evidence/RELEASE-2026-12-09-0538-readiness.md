# task-router Release Readiness Sweep — 2026-12-09 (tick task-router-releng-2026-12-09-05-38-49)

Measured by tick `task-router-releng-2026-12-09-05-38-49`, pass-01 (first fire of this tick id). Releng verification lane — VERIFY, do not develop. All times UTC. Every SHA below was resolved with `git rev-parse` before use.

## Decision

**NO CUT.** Mechanical gates are green at the remote tip; the cut is held by two non-mechanical blockers, both unchanged this pass:

1. `RELEASE-2026-10-22-001` — first publication of `v0.3.0` is owner-gated. No owner statement naming task-router + version + baseline SHA has ever been recorded (standing 2026-11-15 / 2026-12-01 corrections; silence = UNCUT for a channel that has never been used).
2. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict exists (re-proven this fire: 0 hits for the tip and for the prior candidate in a 340-verdict history ref).

One new finding is filed this pass: `RELEASE-2026-12-09-001` — the repository release driver can build artifacts from a different commit than the one it tags (independently reproduced here).

No tag, no Release, no version edit, no build artifact, no service mutation, no deploy.

## 1. Identity and tip

- Product root `/home/kara/task-router`; `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router`; default branch `main`.
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` resolves to `/home/kara/task-router/.coding-hermes/board` (product repo board).
- Remote tip (certified surface): `398c967be158871fd4992e3a92b7340ad838ba63`.
- Prior certified candidate: `5c648297b3cf50db4d0def19fe67bc627f00bcbe` (exact-tip CI green, run 48145801813).
- Shared checkout: HEAD `9c72a8524344546cc617fc6f58a5cdf0527acd5e`, **1 ahead / 2 behind** origin/main, tree clean (`git status --porcelain` empty).
  - The ahead commit is a fleet-harvester board commit (`chore(board): harvest stranded board rows from tick task-router-releng-2026-12-09-05-21-55 (SCHED-GAP-17041)`), board-only: `.coding-hermes/board/tasks.jsonl` +1 row, `events.jsonl` +1 event.
  - It is DIVERGED from origin (origin carries `e4d4f6d7` and `398c967b`, which the local commit does not contain), so it cannot be pushed as-is. This pass did not push it, did not rebase it, and did not rewrite it. Its row content is carried in this pass's own board carrier under the same row id (see §7).
- Process census quiet: the only repo-cwd PIDs are the repo's own services — 1685976 (`scripts/router_server.py --mode read-only`, :9391) and 2166934 (`router_web.py --mode read-only`, :9093). No selftest, judge, guard, test battery or sibling releng session owns the checkout. Newest wave manifest is `task-router-foreman-2026-11-26-14-08-39.json` (stale, not active).

## 2. Product delta — ZERO product paths; census carried

- `git diff --name-only 5c648297b3cf 398c967be158 -- . ':!releng' ':!.coding-hermes' ':!docs/releases'` → **0 paths**.
- The seven commits between the candidate and the tip (`5f0af41a`, `071270dd`, `6c78b3a3`, `40dbffb0`, `05d52427`, `e4d4f6d7`, `398c967b`) touch only `.coding-hermes/board/*` and `docs/releases/evidence/*`.
- Therefore the product tree at the tip is byte-identical to the certified candidate. Census and bump are carried, not re-counted (last full census, unchanged tree): **2046 non-merge commits `f04ac474..1331c4aa`, feat 160 / fix 360 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0 → minor**. Standing proposal remains **v0.3.0**; no major bump is proposed.
- Version pins re-proven this fire at the tip: `pyproject.toml` `0.3.0` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest CHANGELOG heading `[0.3.0] - 2026-11-22`.
- Scope limit: the exclusion of `docs/releases` means this diff does not prove equivalence of release-note/readiness documents under that tree; those are not compiled into the package (no embed directives reference them).

## 3. CI truth (per-SHA; never "latest run on main")

| SHA | Run | State | Note |
|---|---|---|---|
| `398c967b` (tip) | 48218446950 | **success** (03:07:23Z → 04:15:11Z) | exact-tip green; check-run 148012157626 `test` success |
| `e4d4f6d7` | 48218243521 | success | ops evidence carrier |
| `05d52427` | 48204843748 | success | releng correction carrier |
| `40dbffb0` | 48204320848 | success | prior releng carrier |
| `6c78b3a3` | 48196909497 | success | ops annotation |
| `071270dd` | 48195878848 | success | releng correction |
| `5f0af41a` | 48195237117 | success | releng artifact carrier |
| `5c648297` (prior candidate) | 48145801813 | success | carried, consistent with §2 zero product diff |
| `3971ab66` | 48108808508 | failure | `RELEASE-2026-12-08-002` flake leg — red of record for that owning row, not inherited |

Eight consecutive green runs on `main`. No red run exists at any live head. Carrier CI for this pass is reported at delivery, never predicted here.

## 4. Release tooling and the driver-mismatch defect

- Repository-owned tooling present: `scripts/release_driver.py` (`check` / `build` / `verify-checksums` / `cut`, fail-closed, dry-run by default with `--execute` as the single publish path), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`.
- **Driver `check` PASSED at the tip** in a detached worktree at `398c967b` (nothing written): version pins agree, worktree clean, local tag absent, remote tag absent, base is an ancestor of `origin/main`.
- **NEW FINDING — `RELEASE-2026-12-09-001`.** `cmd_cut` builds artifacts from `project_dir` (the working tree) but tags `base_sha`; `run_preflight` verifies only that the base is an ancestor of `--landed-ref` and never compares the checked-out tree to the base. Reproduced in isolation this fire without mutating anything: from a worktree checked out at `398c967b`, `release_driver.py check --tag v0.3.0 --base 5c648297b3cf` printed `CHECK PASSED … (nothing was written)` and exited 0. The pair differs by four commits here (board and evidence only, so no divergent artifact exists in this instance), but the code path permits artifacts built from one tree and a tag pointing at another.
- Gate order read from the script (mechanical preconditions fire before any publish leg): version pins → clean tree → local tag absent → remote tag absent → base landed → CHANGELOG section extractable → (execute-only) `gh` on PATH → build → annotated tag at base → tag push → `gh release create` with `dist/` assets. The driver contains **no hosted-CI gate**; exact-SHA CI is verified by this lane, not by the script.
- Note: `release-check` / `release-build` / `release-dry-run` hard-guard on `$(VENV_PY)` inside the checkout, so they cannot run from a fresh worktree without a venv; the driver was therefore invoked directly with the canonical checkout's interpreter.

## 5. GitReins / dogfood

- `refs/gitreins/history` holds **340** `verdict.json` files. `git grep` for `398c967be158…` → **0 hits**; for `5c648297b3cf…` → **0 hits**. The candidate-bound verdict gap (`RELEASE-2026-11-14-002`) is open and independently re-proven, not carried.
- Latest dogfood record is fire15 (2026-12-01), records-only, `PROVENANCE-CLEAN` — it measures no product tree and is not release-grade. QA battery `qa-20261207T140508Z` binds ancestor `d40a4de621d3` with zero product-path delta to the candidate: partial credit, not the gate.

## 6. Release channel, posture, host

- Tags: `git tag --list` → 0 local; `git ls-remote --tags origin` → 0 remote. Releases: `gh release list` → empty. The distribution channel has never been used; first publication is a channel-creation decision, not a tag counter.
- `:9391` `/health` → 200: pid 1685976, loaded `cb40a823ea08` (2026-12-07T16:07Z), `loaded_source_sha == live_source_sha == fa77b06ebd3566fd` → serving content is byte-equivalent to the checked-out source; `stale: true` is the commit-pointer flag only and is owned by `RELEASE-2026-11-08-001`. `repo_commit` reports the local HEAD `9c72a852`.
- `:9093` → HTTP 200 read-only. `:9092` not re-probed this fire.
- Non-cut-gating observation carried from the prior pass and still present: runtime data-cache `reload_errors = 6`, last error `JSONDecodeError` on `registry.json` at 2026-12-08T15:26Z, `served_stale = 0`; registry gate itself reports `valid: true`, 14 checks, 0 failures.
- Host disk `/` → 123G free, 93% used (prior row read 58G free at filing; improved). `RELEASE-2026-11-14-004` remains the owning row for the disk trajectory.

## 7. Blockers and board state (read from `origin/main`'s committed board)

Board sizes: 638 rows total; nonterminal **221** (201 pending, 8 blocked, 6 review, 3 todo, 3 failed), cross-checked against `jq -r '.status' | sort | uniq -c`.

| Row | Status | Pri | Why it blocks a cut |
|---|---|---|---|
| RELEASE-2026-10-22-001 | pending | P1 | Owner authorization + first-publication channel creation (the gate) |
| RELEASE-2026-11-14-002 | pending | P2 | No candidate-bound GitReins verdict (§5) |
| RELEASE-2026-12-09-001 | pending | P1 | Driver build/tag commit mismatch (§4) — filed by this pass |
| RELEASE-2026-11-14-001 | pending | P1 | `v0.2.0` shipped in-tree, never tagged → baseline absent for any numeric continuity |
| RELEASE-2026-11-14-003 | pending | P1 | Correction commit 75914c15 rewrote only `updated_at`; false red-CI premise survived |
| RELEASE-2026-11-07-001 | pending | P1 | Public posture: secret scanning / push protection / branch protection disabled |
| RELEASE-2026-11-14-004 | pending | P1 | Host disk trajectory (improved to 123G free this fire) |
| RELEASE-2026-12-01-001 | pending | P1 | Shared-checkout divergence (this fire confirms a new 1-ahead/2-behind divergence, §1) |
| RELEASE-2026-11-08-001 | pending | P2 | Serving `stale=true` (pointer-only; content-equivalent) |
| RELEASE-2026-11-26-001 | pending | P2 | Driver clean-tree refusal on runtime residue |
| RELEASE-2026-11-09-001 | pending | P3 | Stranded driver branch reconciliation |
| RELEASE-2026-12-08-001 | pending | P1 | Runner-loss red — cleared by rerun 48071991537 attempt 2 per its note; row not yet re-read by its owner |
| RELEASE-2026-12-08-002 | pending | P1 | Guard-parity flake on ask candidate cache (1F/4P tally) |

Open P0 outside the release family: `TR-390` (pending), `TR-1000397261104277` (review). Neither is in the shipped release path; both are recorded here so the shortfall is not read as an exhaustive blocker claim.

## 8. Mutations, in order

1. Evidence artifact carrier (this file) — commit and push to `origin/main`.
2. Board carrier — rolling row `RELEASE-2026-10-22-001` note appended; new row `RELEASE-2026-12-09-001` created; one audit event; commit and push.
3. DuckBrain ledger record `/releng/ticks/task-router-releng-2026-12-09-05-38-49/pass-01` in namespace `task-router` (readback-verified exact key).
4. Delivery to the lane thread `telegram:-1003310984808:137810`.

Nothing else was written. The stranded local harvester commit `9c72a852` was left untouched; the shared checkout was not fast-forwarded, reset, or restored.

## 9. Known issues material for any release body

- `RELEASE-2026-12-09-001` — the release driver does not verify that the tagged base equals the tree it built from.
- `RELEASE-2026-11-08-001` — both read-only listeners self-report `stale: true` and no consumer acts on the flag.
- Runtime cache reload errors (`JSONDecodeError` on `registry.json`) — a newer registry may not be picked up without a restart.
- Raw disabled forge security settings (`RELEASE-2026-11-07-001`).
