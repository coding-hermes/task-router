# task-router release readiness sweep — 2026-12-10 02:48 UTC (tick `task-router-releng-2026-12-10-02-48-17`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Every SHA copied verbatim from a tool result (`git rev-parse` / `git log -1`) before use. Measurements taken 02:49Z–03:05Z.

**Decision: NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation. Product tree is byte-identical to the certified candidate; the fire carries one board-level refresh (rolling-row note + audit event + stale top-level evidence binding) and nothing else.

## 0. Lineage and predecessor reconciliation

- No key, row, event or artifact exists under this tick id: `grep -c task-router-releng-2026-12-10-02-48-17` over `git log -12 --format='%h %s%n%b'`, the DuckBrain `task-router` `event/2026-12` partition key family, and the committed evidence tree returns 0. This is **pass-01** of this tick, and the first firing (no re-fire to carry).
- Predecessor: `task-router-releng-2026-12-10-01-49-21` (pass-01), carrier `be5e95a9112430d5ed6cd038f994be0970d5895a` — the authority tip at this fire. Its artifact is `docs/releases/evidence/RELEASE-2026-12-10-0149-readiness.md`.
- Ledger family for this namespace, enumerated on the STORAGE path (`/home/kara/duckbrain/namespaces/task-router/event/2026-12/current.jsonl`), continues the `/releng/ticks/<tick>/pass-01` (+ `-delivery`) shape through `…-2026-12-10-01-49-21`. Ordinal for this tick is therefore `pass-01`.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main`.
- `git fetch --no-tags origin main` → rc=0 at 02:49Z. Authority tip: **`be5e95a9112430d5ed6cd038f994be0970d5895a`** (commit time 2026-12-10T02:00:23Z), unchanged through the carrier push.
- Certified product candidate (carried, re-proved by ancestry this fire): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**; `git merge-base --is-ancestor 776b5474 be5e95a9` → true.
- Local shared checkout: HEAD `9c72a852`, **1 ahead / 60 behind** `origin/main`, plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Not reset, not pushed, not fast-forwarded — owner row `RELEASE-2026-12-01-001`.
- All measurements ran in a clean detached worktree at the authority tip (`scratch/tr-releng-1210b`, HEAD asserted `be5e95a9`), never in the 60-behind shared checkout. Contention census: no runner, guard, judge or build owns the checkout; the two cwd holders are the read-only probe targets (`pid 1685976` :9391, `pid 2166934` :9093).

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 be5e95a9 -- . ':!docs/releases' ':!.coding-hermes'` → **1 path: `docs/health-plane.md`** (documentation only).
- Ship-path proof: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`; a doc outside that package cannot reach the wheel.
- Predecessor-tip delta `6590d2f5..be5e95a9` → 3 paths, all bookkeeping: `.coding-hermes/board/tasks.jsonl`, `.coding-hermes/board/events.jsonl`, `docs/releases/evidence/RELEASE-2026-12-10-0149-readiness.md`.
- Everything under `task_router/`, `scripts/`, `tests/`, `data/` is unchanged since `776b5474`; no re-census and no product-gate re-run is owed.

## 3. Commit census — CARRIED (measured at the certified candidate, not re-run)

The 01:49 pass measured `conventional-commit-census.py` over `f04ac474..776b5474`: feat 160, fix 361, perf 10, docs 148, test 55, ci 6, chore 277, other_conventional 1014, non_conventional 63, sum_check 2094, breaking 0/0, `bump_rule=minor`. Because the product paths are unchanged since that measurement, the census and its `minor` shape are **carried at measured SHA `776b5474`** — they are not a current-tip count. There is no tag baseline, so the standing proposal remains **v0.3.0**, a whole-history inventory, not an authorization.

## 4. Version hygiene — three surfaces agree at the tip

Read from `be5e95a9`: `pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. No drift. The driver's own pin-agreement check (below) confirms the same three surfaces.

## 5. CI truth (per-SHA, never "latest run on main")

| SHA | Run / check-run | State at 02:52Z | Note |
|---|---|---|---|
| `776b5474` (product candidate) | run 48348870398 · check-run 148587877869 | **completed success** (completed 2026-12-09T20:21:04Z) | exact-SHA product gate — green, re-read this fire via `commits/<sha>/check-runs` |
| `be5e95a9` (authority tip) | run 48453073614 · check-run 148833944727 | **in_progress**, started 2026-12-10T02:01:03Z (51 min at measurement) | bookkeeping carrier; no conclusion predicted, green UNVERIFIED |
| `6590d2f5` | run 48445873329 | completed success | predecessor tip carrier |
| `28ca56f0` | run 48443593161 | completed success | — |

20-run window census (`gh run list --limit 20`): **19 completed success, 0 failure, 1 in progress**. No red in the window; the nondeterministic arm owned by `RELEASE-2026-12-09-003` did not fire here. Exact-tip green for `be5e95a9` is **UNVERIFIED/PENDING** this pass — in flight at a bookkeeping carrier, not a gate result.

## 6. Release channel and repository-owned tooling

- Tags: `git tag --list` → 0 local; remote tag refs → 0. Releases: `gh release list --repo coding-hermes/task-router` → empty; `gh api repos/coding-hermes/task-router/tags` → 0. First publication remains unused; no tag exists that could be force-moved.
- Repository-owned path at the tip: `scripts/release_driver.py` (fail-closed `check` / `build` / `cut`), `Makefile` targets `release-check`, `release-build`, `release-dry-run`, runbook `docs/releases/release-readiness.md`. `ci.yml` triggers on push-main / pull_request / workflow_dispatch only, so no tag-triggered workflow exists; the in-repo driver is the single publish path and `gh release create` is not used.
- **Driver preflight executed this fire** (read-only `check`, nothing written), from the detached worktree at `be5e95a9`, exit status captured before any filtering:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base be5e95a91124 is an ancestor of origin/main (be5e95a91124)
CHECK PASSED: v0.3.0 is cuttable from …/tr-releng-1210b (nothing was written)
```

exit 0. The driver's clean-tree gate passes in a clean detached worktree and still refuses in the shared checkout on foreign runtime residue (`RELEASE-2026-11-26-001`). Provisioning caveat remains open as `RELEASE-2026-12-09-005`.

## 7. GitReins verdicts

- Newest history directory remains `2026-11-26`; newest verdict `.gitreins/history/2026-11-26/7caab936/verdict.json` — `commit d02ce021d825fd6507f7123d391e1d29f0200950`, `passed: false`, `pass_class: tier1-only`, `tier2_skipped: true`, evaluated 2026-11-26T17:50:15Z.
- Candidate binding probe: `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → **no hit (rc=1)**. Zero verdicts exist at the product candidate; the candidate-bound GitReins gate is UNVERIFIED/absent and `RELEASE-2026-11-14-002` stays open, unchanged from the predecessor.

## 8. Dogfood

- `TASKROUTER-DOGFOOD-1` remains `pending`; no dogfood battery ran against this candidate. Classified **UNVERIFIED** for release purposes — not green, not red.

## 9. Deployed service staleness

| Probe | Result at 02:52Z |
|---|---|
| `:9391/health` | HTTP 200, `mode=read-only`, `loaded_commit=cb40a823ea08`, `loaded_at=2026-12-07T16:07:12Z`, `stale=true`, `loaded_source_sha == live_source_sha = fa77b06ebd3566fd`, `repo_commit=9c72a8524344` |
| distance | loaded `cb40a823` is **85 commits behind tip `be5e95a9`**, of which **15 product-path files**: `scripts/router_server.py`, 3 tests (`test_circuit_hardening`, `test_routing_quality_corpus`, `test_tr168_model_uniqueness`) and 11 `data/` tables/manifests |
| `:9092` | connection refused (curl rc=000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | HTTP 404 on `/health` (different route surface; listener alive, pid 2166934) |
| processes | `pid 1685976` `scripts/router_server.py --mode read-only :9391` started 2026-12-07T16:07:10Z; `pid 2166934` `router_web.py :9093 --mode read-only` started 2026-12-02T14:26:53Z |

The served tree predates the candidate router fix and is owned by `RELEASE-2026-11-08-001` / TR-374. Not re-filed; no service mutation performed.

## 10. Rolling row — state read, one refresh written

Row `RELEASE-2026-10-22-001` at the authority tip: status `pending`, `deferred: true`, `defer_review_by 2026-12-20`, title `… silence = UNCUT (first publication needs an explicit owner statement)`. The 01:49 repair landed: the title no longer carries the permissive `silence default = cut` fragment, so the field a dispatcher reads first now agrees with the note history and doctrine.

Residual drift found and repaired this fire: the row's **top-level** `evidence_artifact` still pointed at `.coding-hermes/evidence/release-readiness-task-router-2026-11-07-2008.txt` and top-level `evidence_run_id` at `42409904921` (2026-11-07), while `detail.evidence_artifact` / `detail.evidence_run_id` carried the 01:49 values. That is the classic stale top-level binding; this pass rebinds the top level to this artifact, its digest and candidate run `48348870398`, and appends the sweep note plus one audit event in the same carrier.

## 11. Open blockers — ordered by the driver's own gate order

1. `RELEASE-2026-12-09-001` — the driver can build artifacts from a different commit than the one it tags (build/tag binding).
2. `RELEASE-2026-12-09-003` — nondeterministic full-suite arm, root cause unestablished; no new failure this window.
3. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict (re-proved absent this fire).
4. Exact-tip CI `48453073614` in progress (`be5e95a9` green UNVERIFIED; candidate `776b5474` green).
5. `RELEASE-2026-10-22-001` — no owner statement; deferred to 2026-12-20, **silence = UNCUT**.

Open and publication-relevant, not code-readiness: `RELEASE-2026-11-07-001` (public posture disabled), `RELEASE-2026-11-14-001` (no tag baseline for in-tree 0.2.0), `RELEASE-2026-11-26-001` (driver clean-tree gate vs runtime residue), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (:9092 dead front), `RELEASE-2026-12-09-005` (build provisioning), `RELEASE-2026-12-09-004` / `RELEASE-2026-12-10-001` (every bookkeeping carrier re-triggers the 30–64 min full suite; cadence ~48 fires/day against a daily contract).

Board census at `origin/main`: **644 rows** — 396 complete, 207 pending, 11 done, 9 superseded, 8 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: 21 ids — 18 pending, 3 complete.

Host: 252G free of 1.8T, 86% used; loadavg 5.40.

## 12. What was not mutated

No tag, no tag push, no GitHub Release, no version file, no CHANGELOG heading, no build artifact, no `dist/` write, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row. The single row touched is the existing authorization row (`RELEASE-2026-10-22-001`).

## 13. Rules fired (lane doctrine, this pass)

- Zero product delta ⇒ carried census + carried candidate verdict, with the measurement SHA named (`776b5474`), not a fabricated current-tip count.
- CI truth read per-SHA via `commits/<sha>/check-runs`; the in-flight tip carrier is recorded as PENDING, never as green and never as red.
- Driver preflight executed in a clean detached worktree on a scratch branch; exit status captured before filtering (the piped-`tail` exit trap avoided).
- Verdict absence proved by a 40-char `git grep` against `refs/gitreins/history` with its exit status captured, not by a working-copy listing alone.
- Stale top-level evidence binding on a rolling row corrected in one carrier, with the note append and the audit event.

## 14. Evidence and carrier fields

- Artifact: `docs/releases/evidence/RELEASE-2026-12-10-0248-readiness.md` (this file).
- Carrier: this artifact plus the board readback (`tasks.jsonl` row `RELEASE-2026-10-22-001`, one `events.jsonl` audit event) in ONE commit — the disclosed deviation from the two-commit default, taken for the same reason as the predecessor: every carrier re-triggers the 30–64 min full suite (`RELEASE-2026-12-09-004`, `RELEASE-2026-12-10-001`).
- Ledger: `/releng/ticks/task-router-releng-2026-12-10-02-48-17/pass-01` (+ `-delivery`) in namespace `task-router`, partition `event/2026-12`.
