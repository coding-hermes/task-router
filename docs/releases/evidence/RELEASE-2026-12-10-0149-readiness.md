# task-router release readiness sweep — 2026-12-10 01:49 UTC (tick `task-router-releng-2026-12-10-01-49-21`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Every SHA resolved with `git rev-parse` / copied verbatim from a tool result before use. Measurements taken 01:50Z–01:59Z.

**Decision: NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation. The product tree is byte-identical to the certified candidate; one board-level repair (permissive silence-default in the authorization row, §10) carries the fire.

## 0. Lineage and predecessor reconciliation

- No key, row, event or artifact exists under this tick id (`grep -c` of `task-router-releng-2026-12-10-01-49-21` against `tasks.jsonl`, `events.jsonl`, the committed evidence tree and the DuckBrain partition returns 0). This is **pass-01**.
- Predecessor `task-router-releng-2026-12-10-01-26-37` was a cite-don't-rerun stewardship pass: it minted its two ledger keys (`/releng/ticks/task-router-releng-2026-12-10-01-26-37/pass-01` and `…/pass-01-delivery`) and landed no new carrier, correctly, because its candidate was the unchanged predecessor carrier.
- Immediate carrier before this fire: `6590d2f51ae725a20b0ded3da375731c92d0b308` (tick `…-2026-12-10-01-02-13`) — 1 commit past `28ca56f0`, bookkeeping only (2 board JSONL files + 1 evidence artifact).

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main`.
- `git fetch --no-tags origin main` → rc=0. Authority tip: **`6590d2f51ae725a20b0ded3da375731c92d0b308`**, created 01:08:35Z and unchanged through 01:59Z.
- Certified product candidate (carried, re-verified by ancestry): **`776b54741b4c7eca08beba627a9dbe1bdf552486`** (`fix(router): gateway caller-key 401 is not provider health`); `git merge-base --is-ancestor 776b5474 6590d2f5` → true.
- Local shared checkout: HEAD `9c72a852`, **1 ahead / 59 behind** `origin/main`, plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Not reset, not pushed, not fast-forwarded by this verify-only pass — owning row `RELEASE-2026-12-01-001`.
- All measurements below were taken in a clean detached worktree at the authority tip (`tr-releng-1210`), never in the 59-behind shared checkout.

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 6590d2f5 -- . ':!docs/releases' ':!.coding-hermes'` → **1 path: `docs/health-plane.md`** (documentation only).
- Ship-path proof: `pyproject.toml` → `[tool.setuptools] packages = ["task_router"]`, so the wheel ships `task_router/` only. A doc outside that package cannot reach the artifact.
- `git diff --name-only 28ca56f0 6590d2f5` → 3 paths, all `.coding-hermes/board/{tasks,events}.jsonl` and `docs/releases/evidence/RELEASE-2026-12-10-0102-readiness.md`.
- Excluded from the product scope and NOT examined as shipped: `docs/`, `.coding-hermes/`, `docs/releases/`. Everything under `task_router/`, `scripts/`, `tests/`, `data/` is unchanged since `776b5474`.

## 3. Commit census — RE-MEASURED this fire at the same endpoint

`conventional-commit-census.py /home/kara/task-router f04ac474 776b5474` (endpoint pinned to the product candidate; a bookkeeping tip would mix endpoints):

| Bucket | Count |
|---|---|
| feat | 160 |
| fix | 361 |
| perf | 10 |
| docs | 148 |
| test | 55 |
| ci | 6 |
| chore | 277 |
| other_conventional | 1014 (board 618, data 165, dogfood 45, records 37, qa 35, releng 23, ops 21, evidence 14) |
| non_conventional | 63 |
| recognized_conventional (subtotal, not a bucket) | 1017 |
| **sum_check (non-merge total)** | **2094** |
| breaking subjects / BREAKING CHANGE footers | 0 / 0 |

`bump_rule=minor` → standing proposal **v0.3.0**. There is no tag baseline, so this is a whole-history inventory establishing the bump shape, not an authorization.

## 4. Version hygiene — three surfaces agree at the tip

Read from `6590d2f5`: `pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. No drift.

## 5. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 01:53Z | Note |
|---|---|---|---|
| `776b5474` (product candidate) | 48348870398 · check-run 148587877869 | **completed success** (re-read via `commits/<sha>/check-runs`) | the exact-SHA gate — green |
| `6590d2f5` (authority tip) | 48445873329 | **in_progress**, started 01:08:35Z (45 min at measurement); check-run `test` = in_progress | bookkeeping carrier; no conclusion predicted |
| `28ca56f0` | 48443593161 | **completed success** 01:46:44Z | was in_progress at the 01:26 fire — recovered this fire |
| `1fdd113a` | 48441465973 | **completed success** 01:46:46Z | was in_progress at the 01:26 fire — recovered this fire |

20-run window census: **19 completed success, 0 failure, 1 in progress**. No red run in the window; the nondeterministic arm owned by `RELEASE-2026-12-09-003` did not fire here. Exact-tip green for `6590d2f5` is **UNVERIFIED/PENDING** this pass.

## 6. Release channel and repository tooling

- Tags: `git tag --list` → 0 local; `git ls-remote --tags origin` (`--tags` flag, not a path pattern) → 0 remote refs. Releases: `gh release list --repo coding-hermes/task-router` → empty; `gh api repos/coding-hermes/task-router/tags` → 0. First publication remains unused; no tag exists that could be force-moved.
- Repository-owned path present at the tip: `scripts/release_driver.py` (fail-closed `check`/`build`/`cut`), `Makefile` targets `release-check`, `release-build`, `release-dry-run`, runbook `docs/releases/release-readiness.md`. No tag-triggered workflow exists (`ci.yml` triggers: push-main, pull_request, workflow_dispatch), so the driver is the single publish path; `gh release create` is not used.
- **Driver preflight, executed this fire** (read-only, nothing written):

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 6590d2f51ae7 is an ancestor of origin/main (6590d2f51ae7)
CHECK PASSED: v0.3.0 is cuttable from …/tr-releng-1210 (nothing was written)
```

exit 0. Note the driver's clean-tree gate passes in a clean detached worktree; it still refuses in the shared checkout on foreign runtime residue (`RELEASE-2026-11-26-001`).

## 7. GitReins verdicts

- History ref inventory: newest directory `2026-11-26`; the newest verdict is `.gitreins/history/2026-11-26/7caab936/verdict.json` — `commit` `d02ce021d825fd6507f7123d391e1d29f0200950`, `passed: false`, `pass_class: tier1-only`, `tier2_skipped: true`, task TR-382, evaluated 2026-11-26T17:50:15Z. `d02ce021` IS an ancestor of the tip; TR-382 is still `pending` on the board.
- **Zero verdicts exist for candidate `776b5474` or tip `6590d2f5`** (no history directory after 2026-11-26). The candidate-bound GitReins gate is UNVERIFIED/absent — `RELEASE-2026-11-14-002` stays open.
- Correction of datum, not of finding: `RELEASE-2026-11-14-002`'s title cites the newest verdict as 2026-11-08 (`a3e61bb`); the measured newest is 2026-11-26 (`d02ce021`). Its premise — no release-grade judge evidence at the candidate — is unchanged, so the row was NOT re-filed or retitled here; the corrected datum is recorded in this artifact and the lane report.

## 8. Dogfood

- `TASKROUTER-DOGFOOD-1` remains `pending` (`updated_at` 2026-12-01T10:16:18Z) and is unrelated to this cut (ask-loop `recall_ttl_s` defect). No dogfood battery ran against this candidate; classified **UNVERIFIED** for release purposes, not green and not red.

## 9. Deployed service staleness

| Probe | Result at 01:54Z |
|---|---|
| `:9391/health` | HTTP 200, `mode=read-only`, `loaded_commit=cb40a823ea08`, `loaded_at=2026-12-07T16:07:12Z`, `stale=true`, `loaded_source_sha == live_source_sha = fa77b06ebd3566fd`, `repo_commit=9c72a8524344` |
| distance | loaded `cb40a823` is **84 commits behind tip `6590d2f5`**, of which **2 touch product paths**: `776b5474` (the candidate router fix) and `5bcdf018` (data arrival sweep) |
| processes | pid 1685976 `scripts/router_server.py --mode read-only :9391`; pid 2166934 `router_web.py :9093` |

The served tree predates the candidate router fix and is owned by `RELEASE-2026-11-08-001` / TR-374. Not re-filed; no service mutation performed.

## 10. Board repair this fire — the permissive silence-default

Finding: authorization row `RELEASE-2026-10-22-001` carried the title fragment **“silence default = cut from promoted main SHA”** while every rolling note on the row, the row's `defer_reason`, and the release lane's doctrine say the opposite: first-ever publication requires an explicit owner statement naming the project, version and baseline SHA; **silence = UNCUT**. The two readings have coexisted for ~7 weeks, and the title is the field a dispatcher reads first, so a worker could tag on silence.

Repair (one structured row update, disclosed in the appended audit event): the title's default fragment is replaced with `silence = UNCUT (first publication needs an explicit owner statement)`; AC2 is amended to name that default and its date (`2026-12-20`, the recorded `defer_review_by`); AC3, whose named blocking row `RELEASE-2026-11-15-001` is now `complete`, is amended to name the actual open blockers (`12-09-001`, `12-09-003`, `11-14-002`). AC1 and AC4 are unchanged. The row's stale top-level bindings (candidate `b34fe247` from 12-07, run 47838456178) are rebound to candidate `776b5474` / run `48348870398` / this artifact.

## 11. Open blockers — ordered refusals at this candidate

1. Exact-tip CI `48445873329` in progress (not a gate result; `6590d2f5` green UNVERIFIED).
2. `RELEASE-2026-12-09-001` — the driver can build artifacts from a different commit than the one it tags.
3. `RELEASE-2026-12-09-003` — nondeterministic full-suite arm, root cause unestablished; no new failure this window.
4. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict.
5. `RELEASE-2026-10-22-001` (this row) — no owner statement; deferred to 2026-12-20, silence = UNCUT.

Also open and relevant to publication, not to code readiness: `RELEASE-2026-11-07-001` (public posture disabled: secret scanning, push protection, validity checks, branch protection), `RELEASE-2026-11-14-001` (no tag baseline for the in-tree 0.2.0), `RELEASE-2026-12-09-002` (:9092 read-only front dead), `RELEASE-2026-12-09-005` (build provisioning: setuptools on two host interpreters), `RELEASE-2026-12-09-004` / `RELEASE-2026-12-10-001` (bookkeeping carriers re-trigger the 30–64 min full suite; lane cadence ~48 ticks/day against a daily contract).

Board census at `origin/main`: **644 rows** — 396 complete, 207 pending, 11 done, 9 superseded, 8 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: 21 ids, 18 pending, 3 complete.

Host: 212G free, 88% used (improved from 162G / 91% at 01:02Z); loadavg 9.67.

## 12. What was not mutated

No tag, no tag push, no GitHub Release, no version file, no CHANGELOG heading, no build artifact, no `dist/` write, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row (the one row updated is the existing authorization row).

## 13. Evidence and carrier fields

- Artifact: `docs/releases/evidence/RELEASE-2026-12-10-0149-readiness.md` (this file).
- Carrier: the commit that carries this artifact plus the board readback (`tasks.jsonl` row `RELEASE-2026-10-22-001`, one `events.jsonl` audit event). Artifact + row + event land in ONE commit — a disclosed deviation from the two-commit default, taken to halve the 30–64 min full-suite CI cost that `RELEASE-2026-12-09-004` and `RELEASE-2026-12-10-001` own.
- Ledger: `/releng/ticks/task-router-releng-2026-12-10-01-49-21/pass-01` (+ `-delivery`) in namespace `task-router`, partition `event/2026-12`.
