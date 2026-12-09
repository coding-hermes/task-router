# task-router Release Readiness Sweep — 2026-12-09 (tick task-router-releng-2026-12-09-06-46-11)

Measured by tick `task-router-releng-2026-12-09-06-46-11`, pass-01 (first fire of this tick id; no prior ledger key for it). Prior fire in this lineage: tick `task-router-releng-2026-12-09-06-31-29`, artifact `docs/releases/evidence/RELEASE-2026-12-09-0631-readiness.md`, carrier `81bc11b5`. Ninth deliverable-keyed releng fire of 2026-12-09 (distinct tick ids with keys: 00-05-54, 00-37-07, 01-44-07, 03-48-58, 04-23-10, 05-21-55, 05-38-49, 06-03-46, 06-31-29; this fire is the tenth). Releng verification lane — VERIFY, do not develop. All times UTC. Every SHA below was resolved with `git rev-parse` against the fetched remote before use.

## Decision

**NO CUT — carried, unchanged decision class.** The mechanical gates are green at the remote tip; the cut is held by two non-mechanical blockers:

1. `RELEASE-2026-10-22-001` — first publication of `v0.3.0` is owner-gated. No owner statement naming task-router, a version, and a baseline SHA has ever been recorded in this row's history. The row's 2026-11-15 and 2026-12-01 corrections supersede the 2026-11-29 "BREW auth-recorded" annotation; silence = UNCUT for a channel that has never been used.
2. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict exists. Independently re-proven this fire against the judge ref, not carried.

One evidence correction is published this pass (§5): the QA battery partial credit carried by the last four sweeps is **stale by 14 product paths** at the current tip, and the battery directory itself is no longer on disk. This does not change the decision — it was partial credit, never the gate — but the claim of "zero product-path delta to the candidate" is no longer true and is corrected here and as an audit event on its owning row.

No tag, no Release, no version edit, no build artifact, no service mutation, no deploy.

## 1. Identity and tip

- Product root `/home/kara/task-router`; `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router`; default branch `main` (confirmed by fetch, not assumed).
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` resolves to `/home/kara/task-router/.coding-hermes/board` (product repo board; `readlink -f` moved it, so it is a real symlink to the canonical board).
- **Remote tip (certified surface this fire): `81bc11b56343163768b1e7a96fe77eb59c4221f0`** — `board(releng): 2026-12-09 06-31 sweep — NO CUT, two audit events`. Re-fetched at 06:48Z and 06:52Z; unchanged both times.
- Prior certified tip: `5848e5bdb503c3c39e6fc5cc44879ade09f48d22` (tick 06-31's certified surface).
- Shared checkout: HEAD `9c72a8524344546cc617fc6f58a5cdf0527acd5e`, **1 ahead / 10 behind** `origin/main`, tree clean (`git status --porcelain` empty).
  - The ahead commit is the fleet-harvester board commit `chore(board): harvest stranded board rows from tick task-router-releng-2026-12-09-05-21-55 (SCHED-GAP-17041)`, board-only (`tasks.jsonl` +1 row, `events.jsonl` +1 event); `RELEASE-2026-12-09-001` is present in the remote board with a later `updated_at`, so the harvested content is carried upstream and the local commit is redundant, not lost work. It is diverged, so it cannot be pushed as-is; this pass did not push, rebase, or rewrite it and did not fast-forward the shared checkout. All measurement and both carriers were made from a detached worktree at the remote tip.
- Process census before measurement: only the repo's own read-only services hold the checkout — pid 1685976 (`scripts/router_server.py --mode read-only`, `:9391`) and pid 2166934 (`router_web.py` `:9093`, read-only). No selftest, judge, guard, or test battery owned this checkout. Ambient `gitreins judge` / `pytest` processes on the host belong to other repositories (DBR-005, GR-250, get-h3/digest) and were not touched.

## 2. Product delta — ZERO product paths; census carried

- `git diff --name-only 5848e5bdb503c3c39e6fc5cc44879ade09f48d22 81bc11b56343163768b1e7a96fe77eb59c4221f0 -- . ':!releng' ':!.coding-hermes' ':!docs/releases' ':!reports'` → **0 paths**.
- The only three paths between the prior certified tip and this tip are bookkeeping: `.coding-hermes/board/tasks.jsonl`, `.coding-hermes/board/events.jsonl`, `docs/releases/evidence/RELEASE-2026-12-09-0631-readiness.md`. None can reach the shipped package.
- The product tree is therefore byte-identical to the certified candidate; census and bump rule carry without re-counting (last full census on this unchanged tree: 2046 non-merge commits `f04ac474..1331c4aa`, feat 160 / fix 360 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0 → minor). Standing proposal **v0.3.0**; no major bump proposed.
- Version pins re-proven at the tip: `pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest CHANGELOG heading `## [0.3.0] - 2026-11-22`.
- Scope limit: excluding `docs/releases` means this diff does not prove equivalence of release-note documents under that tree; those are not compiled into the package.

## 3. CI truth (per-SHA; never "the latest run on main")

| SHA | Workflow run / check-run | State at measurement (06:48–06:54Z) | Note |
|---|---|---|---|
| `81bc11b5` (tip) | 48245485113 / 148102802909 | **in_progress**, started 06:39:38Z (15 min) | exact-tip CI **PENDING**, not red |
| `1498474e` | 48245186144 | in_progress, started 06:37:17Z | prior artifact carrier |
| `5a0807ad` | 48238995526 | **success** (52m56s) | ops evidence carrier, product-identical tree |
| `398c967b` (product green of record) | 48218446950 / check-run success | **success** (03:07:27Z → 04:15:11Z) | tree product-identical to this tip (0 product paths) |
| `05d52427` | 48204843748 | success | releng correction carrier |

- Five push runs are in flight on main. This is normal queued load, not a stall: this repository's full suite has needed roughly 36–68 minutes per green run across the last eight runs, and every completed run in the window succeeded.
- No red run exists at any live head. The last product red of record remains `3971ab66` (run 48108808508), the guard-parity flake leg owned by `RELEASE-2026-12-08-002`; the runner-loss red (run 48071991537) was cleared by rerun per `RELEASE-2026-12-08-001`.
- Honest limit: this tip has **no completed exact-SHA CI yet**. The product green of record is `398c967b` (run 48218446950) on a product-identical tree — BOUND-VIA-PRODUCT-TREE, not an exact-tip green, and recorded that way.

## 4. Release tooling and the driver check

- Repository-owned tooling present and unchanged: `scripts/release_driver.py` (`check` / `build` / `verify-checksums` / `cut`; fail-closed; dry-run by default with one explicit publish flag), `Makefile` targets `release-check` / `release-build` / `release-dry-run` (each hard-guards on the in-checkout venv interpreter), runbook `docs/releases/release-readiness.md`, prior body `docs/releases/v0.2.0-release-body.md`.
- **Driver `check` PASSED at the tip** in a detached worktree at `81bc11b5` (nothing written). Receipt lines, verbatim:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 81bc11b56343 is an ancestor of origin/main (81bc11b56343)
CHECK PASSED: v0.3.0 is cuttable from the detached worktree (nothing was written)
```

  The invocation passed the checked-out SHA as the base, so it does **not** exercise the driver-mismatch defect; that defect (`RELEASE-2026-12-09-001`) is carried as previously reproduced, and `scripts/release_driver.py` has had no commit since `cc8c0c7b`, so the unguarded code path is unchanged.
- Gate order read from the script, unchanged: version pins → clean tree → local tag absent → remote tag absent → base landed → CHANGELOG section extractable → (publish leg only) forge CLI on PATH → build → annotated tag at base → tag push → Release create with `dist/` assets. The driver contains **no hosted-CI gate**; exact-SHA CI is verified by this lane, not by the script.

## 5. GitReins / dogfood — correction published

- `refs/gitreins/history` (ref `54543061e08bf64ce6c8a53fd2e780fd0176c317`, unchanged from the prior fire) holds **340** `verdict.json` files. Full-40-character `git grep` for the tip `81bc11b56343163768b1e7a96fe77eb59c4221f0` → **0 hits**; for the product green of record `398c967be158871fd4992e3a92b7340ad838ba63` → **0 hits**. The candidate-bound verdict gap (`RELEASE-2026-11-14-002`) is open and independently re-proven this fire.
- **CORRECTION — the carried QA partial credit is stale.** The 2026-12-07 sweep recorded QA battery `qa-20261207T140508Z` as testing `d40a4de6` with a zero product-path delta to the then-candidate `b34fe247`; later sweeps carried that as "zero product-path delta to the candidate". Measured this fire: `git diff --name-only d40a4de621d3 81bc11b56343 -- . ':!releng' ':!.coding-hermes' ':!docs/releases' ':!reports'` → **14 product paths** (`data/tables/*.jsonl` ×10, `data/null_reasons.jsonl`, `data/state/seed_cache/manifest.json`, `tests/test_routing_quality_corpus.py`, `tests/test_tr168_model_uniqueness.py`). The 12-08 product move (the 14-path delta recorded by that day's 15:21 fire) is exactly what broke the binding. The battery head remains an ancestor, but the battery is **14 product paths stale**, including two test modules, so it is not coverage of the current candidate.
- The battery directory `qa-20261207T140508Z` is also **absent from disk** under the product repo's evidence tree and the scratch tree: only four batteries survive (`qa-20261123T051905Z`, `qa-20261201T172326Z`, `qa-20261205T070055Z`, `qa-20261206T192219Z`). The citation survives only in board and artifact prose, so the receipt cannot be re-read. Both halves of the correction are filed as one audit event on `RELEASE-2026-11-14-002`, which owns the evidence-adequacy gap.
- Dogfood: latest record set remains the 2026-11-27/12-01 dogfood lineage, records-only, and it measures no product tree; it is not release-grade. No newer battery directory was found this fire.

## 6. Channel, posture, host, serving

- Release surface: **0 local tags**, **0 remote tags** (`git ls-remote --tags origin` empty), **0 GitHub Release objects** (`gh release list` → `[]`). The channel has never been used; first publication is a channel-creation decision, not a tag counter.
- Deployed artifact: **ABSENT** — no `router` executable on PATH; the only installed metadata is the repo venv editable install, whose `task_router.egg-info` reports `0.2.0` (stale, gitignored, versus the 0.3.0 pins). There is no deployed CLI to be stale.
- Forge posture re-measured via the API (read-only): repository `public`; `secret_scanning` **disabled**; `secret_scanning_push_protection` **disabled**; `secret_scanning_validity_checks` **disabled**; `secret_scanning_non_provider_patterns` **disabled**; dependabot security updates **disabled**; `branches/main/protection` → **404 Branch not protected**. Unchanged from filing; owner row `RELEASE-2026-11-07-001`.
- Serving: `:9391 /health` → **200** (pid 1685976, `loaded_commit cb40a823ea08`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`; `stale: true` is the commit-pointer flag owned by `RELEASE-2026-11-08-001`; `repo_commit` reports the diverged local HEAD `9c72a852`; probe refreshed 06:38Z, 29 providers, 11 OK / 14 DOWN / 1 TIMEOUT / 3 DISABLED). `:9093` → **200** read-only. `:9092` → **connection refused** (probe HTTP code 000). Both `task-router-server.service` and `task-router-api-tailnet.service` report `ActiveState=inactive`, `Result=success`, `NRestarts=0`. Unchanged from the prior fire's audit event; no new event filed for an unchanged reading.
- Runtime data cache: registry 2390 models, newest valid-from 2026-12-08 (age 1 day); runtime `reload_errors=6` (`JSONDecodeError` on `registry.json`) persists — serving is not degraded, but a newer registry may not be picked up without a restart. Not cut-gating; carried observation.
- Host disk `/` → **166G free, 91% used** (prior fire: 171G / 91%). Ordinary drift inside the total owned by `RELEASE-2026-11-14-004`; no threshold crossing this pass.

## 7. Blockers and board state (read from `origin/main`'s committed board at the tip)

Board sizes: **639 rows**; nonterminal **222** = 202 pending + 8 blocked + 6 review + 3 todo + 3 failed, cross-checked against `jq -r '.status' | sort | uniq -c` (complete 396, done 11, superseded 9, closed 1).

| Row | Status | Pri | Why it holds a cut |
|---|---|---|---|
| RELEASE-2026-10-22-001 | pending | P1 | Owner authorization + first-publication channel creation (the gate) |
| RELEASE-2026-11-14-002 | pending | P2 | No candidate-bound GitReins verdict; QA partial credit now stale (§5) |
| RELEASE-2026-12-09-001 | pending | P1 | Driver builds from the project directory but tags the requested base (§4) |
| RELEASE-2026-11-14-001 | pending | P1 | `v0.2.0` shipped in-tree, never tagged → baseline absent |
| RELEASE-2026-11-14-003 | pending | P1 | Correction commit `75914c15` rewrote only `updated_at` |
| RELEASE-2026-11-07-001 | pending | P1 | Public posture: secret scanning / push protection / branch protection disabled (§6) |
| RELEASE-2026-11-14-004 | pending | P1 | Host disk trajectory (166G free / 91%) |
| RELEASE-2026-12-01-001 | pending | P1 | Shared-checkout divergence (1 ahead / 10 behind; increase is this lane's own carriers) |
| RELEASE-2026-11-08-001 | pending | P2 | Serving `stale=true`; `:9092` backend and tailnet forward both down (§6) |
| RELEASE-2026-11-26-001 | pending | P2 | Driver clean-tree refusal on runtime residue |
| RELEASE-2026-11-09-001 | pending | P3 | Stranded driver branch reconciliation |
| RELEASE-2026-12-08-001 | pending | P1 | Runner-loss red — cleared by rerun per its own note; row not yet re-read by its owner |
| RELEASE-2026-12-08-002 | pending | P1 | Guard-parity flake on ask candidate cache (1F/4P tally) |

No new `RELEASE-*` work row is filed this fire. One audit event is appended (§5); no other board mutation beyond the rolling-row note.

## 8. Measurements recorded this pass

- **QA partial-credit correction** (§5) — audit event on `RELEASE-2026-11-14-002`: the QA battery is 14 product paths stale at the tip (including two test modules) and its directory no longer exists on disk; the "zero product delta" line carried since 12-08 is withdrawn.
- **Shared-checkout divergence** carries at 1 ahead / 10 behind. The increase from the prior fire's 1/8 is exactly the prior fire's own two carriers advancing origin; the ahead commit is unchanged and no material change is claimed, so no duplicate event is filed on `RELEASE-2026-12-01-001` this pass.
- Serving, posture, disk, tags, Releases: unchanged readings (§6) — stated in the artifact, not re-filed as events.

## 9. Mutations, in order

1. Evidence artifact carrier (this file) — committed in a detached worktree at `81bc11b5`, pushed to `origin/main`.
2. Board carrier — one audit event on `RELEASE-2026-11-14-002` plus the pass note on the rolling row `RELEASE-2026-10-22-001`; committed and pushed on top of the artifact carrier.
3. DuckBrain ledger record `/releng/ticks/task-router-releng-2026-12-09-06-46-11/pass-01` in namespace `task-router`, read back at the exact key.
4. Delivery to the lane thread.

Nothing else was written. No tag, Release, version edit, build artifact, service mutation, or deploy. The stranded local harvester commit `9c72a852` was left untouched; the shared checkout was not fast-forwarded, reset, or restored. No competing test, judge, or guard owned the checkout during measurement.

## 10. Known issues material for any release body

- `RELEASE-2026-12-09-001` — the release driver does not verify that the tagged base equals the tree it built from.
- `RELEASE-2026-11-08-001` — both read-only listeners self-report `stale: true`, and since 2026-12-09 the `:9092` backend and its tailnet forward are both down.
- Runtime cache reload errors (`JSONDecodeError` on `registry.json`) — a newer registry may not be picked up without a restart.
- Raw disabled forge security settings on a public repository (`RELEASE-2026-11-07-001`).
- QA coverage of the current candidate is absent: the only battery ever cited is 14 product paths stale and its evidence directory is gone (`RELEASE-2026-11-14-002`).
