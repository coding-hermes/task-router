# task-router release readiness sweep — 2026-12-10 01:02 UTC (tick `task-router-releng-2026-12-10-01-02-13`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Every SHA resolved with `git rev-parse` before use. Measurements taken 01:03Z–01:10Z.

**Decision: NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation. Product tree is byte-identical to the certified candidate; the standing blockers are unchanged.

## 0. Lineage and predecessor reconciliation

- No key, row, event or artifact exists under this tick id — `grep -c` of `task-router-releng-2026-12-10-01-02-13` against `tasks.jsonl`, `events.jsonl`, the committed evidence tree and the DuckBrain partition returns 0. This is pass-01.
- Predecessor `task-router-releng-2026-12-10-00-44-45` landed **both** its artifact and its board mutations in carrier `28ca56f00cb1cecc6d4f5948ef44d1ba89d6843b` (3 files: 2 board JSONL, 1 evidence artifact). Its two planned DuckBrain keys are PRESENT and read back in namespace `task-router`, partition `event/2026-12`, keys `/releng/ticks/task-router-releng-2026-12-10-00-44-45/pass-01` and `…/pass-01-delivery`. Nothing owed by that fire is still outstanding.
- Earlier keyless fires on 12-09 (`23-17-49`, `23-34-50`) were disclosed by the 23-47 artifact; that record stands, not re-litigated here.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main` (`git ls-remote --symref origin HEAD` → `refs/heads/main`).
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` → `/home/kara/task-router/.coding-hermes/board` (resolves to the product board, not to itself).
- Authority tip at fetch and at record time: **`28ca56f00cb1cecc6d4f5948ef44d1ba89d6843b`** — unchanged across this pass.
- Certified product candidate (carried, re-verified by ancestry and delta): **`776b54741b4c7eca08beba627a9dbe1bdf552486`** (`fix(router): gateway caller-key 401 is not provider health`); `git merge-base --is-ancestor 776b5474 28ca56f0` → true.
- Local shared checkout: HEAD `9c72a852`, **1 ahead / 58 behind** `origin/main`, plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Not reset, not pushed, not fast-forwarded by this verify-only pass. Owning row `RELEASE-2026-12-01-001`.
- Contention census (`contention-census.sh`): the only repo-cwd processes are the repo's own read-only servers — `1685976` (`scripts/router_server.py --mode read-only`, :9391) and `2166934` (`router_web.py --mode read-only`, :9093) — plus this shell. No guard, test, build or sibling releng session owns the checkout. Newest wave manifest `task-router-foreman-2026-11-26-14-08-39.json` (mtime 2026-11-26) names no worktree.

## 2. Product delta — one non-shipped doc path

- `git diff --name-only 776b5474 28ca56f0 -- . ':!releng' ':!.coding-hermes' ':!docs/releases'` → **1 path: `docs/health-plane.md`** (from `1fdd113a`).
- Ship-path proof, re-measured this fire rather than carried: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`, so the wheel ships `task_router/` only; `git grep 'health-plane' 28ca56f0 -- task_router/` → **0 hits**, so the doc is not read or embedded by shipped code.
- Therefore **zero shipped product paths** changed; a v0.3.0 artifact built from this tip is byte-identical to one built from the certified candidate.
- Full delta `776b5474..28ca56f0` is 21 commits: 1 doc path, the board's two JSONL files and 10 evidence artifacts.

## 3. Commit census — RE-MEASURED fresh this fire (not carried)

`conventional-commit-census.py /home/kara/task-router f04ac474 776b5474` over the unchanged product tree, endpoint `776b5474`:

| Bucket | Count |
|---|---|
| feat | 160 |
| fix | 361 |
| perf | 10 |
| docs | 148 |
| test | 55 |
| ci | 6 |
| other_conventional | 1014 (board 618, data 165, dogfood 45, records 37, qa 35, releng 23, ops 21, evidence 14) |
| non_conventional | 63 |
| **sum_check (non-merge total)** | **2094** |
| breaking subjects / footers | 0 / 0 |

`bump_rule=minor` → standing proposal **v0.3.0**. There is no tag baseline, so this is a whole-history inventory, not a since-release range; it establishes the bump shape, not an authorization. Recounting at a bookkeeping tip would mix endpoints, so the range stays pinned at the product candidate.

## 4. Version hygiene — three surfaces agree at the tip

Read from `28ca56f0`: `pyproject.toml version = "0.3.0"` == `task_router/__init__.py __version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. No drift.

## 5. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 01:07Z | Note |
|---|---|---|---|
| `776b5474` (product candidate) | 48348870398 · check-run 148587877869 | **completed success** | the exact-SHA gate — green, re-read via `commits/<sha>/check-runs` |
| `28ca56f0` (tip / predecessor carrier) | 48443593161 | **in_progress** (started 00:52:44Z) | bookkeeping-only carrier; no conclusion predicted |
| `1fdd113a` | 48441465973 | in_progress (00:38:07Z) | doc + bookkeeping |
| `ccc5394d` | 48439063360 | in_progress (00:21:57Z) | bookkeeping |
| `de5ce4b6` | 48438757022 | in_progress (00:19:59Z) | bookkeeping |
| `aecc842a` | 48435835905 | in_progress (00:00:58Z) | bookkeeping |
| `d761db4e` | 48435450148 | completed success (01:03:35Z) | bookkeeping carrier |
| `4afadf4b` | 48426077213 | completed success (00:05:37Z) | bookkeeping carrier |

20-run window census: **15 completed success, 0 failure, 5 in flight** — every in-flight run is a bookkeeping or evidence carrier. The known nondeterministic arm (`RELEASE-2026-12-09-003`) did not fire in this window; its red of record remains `48108808508` (`RELEASE-2026-12-08-002`, root cause unestablished). Exact-tip green for `28ca56f0` is **UNVERIFIED/PENDING** this pass, not claimed.

## 6. Release channel and repository tooling

- Tags: `git tag` → 0 local; `git ls-remote --tags origin` → 0 refs. Releases: `gh release list --repo coding-hermes/task-router` → empty. The first-publication channel remains unused; no tag exists that could be force-moved.
- Repository-owned release path present at tip: `scripts/release_driver.py` (fail-closed `check` / `build` / `cut`), `Makefile` targets `release-check`, `release-build`, `release-dry-run`, runbook `docs/releases/release-readiness.md`. Fallback tooling is not used; the repo's own driver is the cut path.
- `scripts/release_driver.py check` re-run **fresh this fire** at the exact tip in an isolated detached worktree (`/home/kara/.hermes/cache/scratch/tr-releng-0102` at `28ca56f0`): exit **0**, five gates green — version pins agree (`pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0`), worktree clean, local tag absent, remote tag absent, base `28ca56f0` is an ancestor of `origin/main`. Nothing was written.
- Build leg (`RELEASE-2026-12-09-005`) not re-probed this fire — carried unchanged; the driver's `build` path is the outstanding mechanical gap, and this lane does not build in verify-only mode.

## 7. Deployed-service staleness (probed 01:06:44Z)

- `:9391` `/health` 200: `status=ok`, `mode=read-only`, `stale=true`, `loaded_commit=cb40a823ea08` (loaded 2026-12-07T16:07:12Z), `repo_commit=9c72a8524344` — the **local shared checkout's** stale HEAD, not the authority tip. `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, so the running process matches its own checkout; the checkout predates the candidate. The 23-47 per-file receipt (`scripts/router_server.py` `66d9b400` at the candidate vs `b6a64ab4` at `cb40a823`) stands: the serving tree predates the candidate's gateway-hop fix. Owning rows `RELEASE-2026-11-08-001` (P2), `TR-374` — not re-filed.
- Registry at `:9391`: 2398 models, `newest_valid_from` 2026-12-09, age 0 days. Provider probe 68.3 min old: 29 providers, **DOWN 17 / OK 8 / TIMEOUT 1 / DISABLED 3** — unchanged shape from the 23:52 and 00:47 readings; monitoring-lane scope, not release scope.
- `:9093` HTTP **200 at `/`** (`router_web.py --mode read-only`, pid 2166934); its `/health` path answers 404 — recorded so later passes probe the endpoint that exists rather than inheriting a wrong path. `:9092` refused (`000`), the known dead front (`RELEASE-2026-12-09-002`).
- Host: `/dev/nvme0n1p2` **91% used, 162G free**; load 9.48 / 8.57 / 8.27. Free space fell from 167G (00:47Z, predecessor) and from 261G (12-09 ~21:2xZ); cause remains unattributed — audit event on the owning disk row `RELEASE-2026-11-14-004`, no new row.

## 8. Evidence posture

- GitReins ref readable and positive-controlled this fire: `refs/gitreins/history` holds **340 commits**; control `d02ce021d825fd6507f7123d391e1d29f0200950` → rc **0**, hits present. Against that proven-searchable ref: candidate `776b54741b4c7eca08beba627a9dbe1bdf552486` → rc **1**, zero hits; tip `28ca56f00cb1cecc6d4f5948ef44d1ba89d6843b` → rc **1**, zero hits. Scope is that ref and those SHAs — absence under the probed ref, not proof that no candidate-bound verdict exists anywhere. `RELEASE-2026-11-14-002` stays open.
- Dogfood: no fresh battery this fire; the newest remains records-only `dogfood-20261201-03-03-09-fire13`, carried and not release-grade (carried from the 15:30 and 00:44 readings, not re-verified).

## 9. Authorization posture (re-read, not inherited)

`RELEASE-2026-10-22-001` is `pending`, `deferred=true`, `defer_review_by` **2026-12-20**, `updated_at` 2026-12-10T00:51:02Z (releng rolling note, not an owner ruling). The row carries an `owner_approval` dated 2026-11-11 crediting Bane in chat; that statement names neither task-router nor a version nor a baseline SHA, which is exactly what AC1 and `defer_reason` require for a first-ever publication. No later owner event appears in `events.jsonl` (newest events at 00:50–00:51Z are this lane's own audit events). **Silence = UNCUT.** The lane is deferred to 2026-12-20 and must not re-ask.

## 10. Board census (read from `origin/main`, 644 rows)

Terminal: 396 complete, 11 done, 9 superseded, 1 closed. Non-terminal: **227** — 207 pending, 8 blocked, 3 failed, 6 review, 3 todo. `RELEASE-*` rows: **21 — 18 pending, 3 complete** (`RELEASE-2026-11-03-001`, `-11-06-001`, `-11-15-001`). One row more than the 00-09/00-44 reading is `RELEASE-2026-12-10-001` (cadence), filed by the 00-44 pass.

## 11. Blocker set carried forward (ownership unchanged)

| # | Blocker | Row | Class |
|---|---|---|---|
| 1 | First publication of v0.3.0 not owner-authorized; lane deferred to 2026-12-20 | `RELEASE-2026-10-22-001` | AUTHORIZATION |
| 2 | No candidate-bound GitReins verdict (`776b5474`, `28ca56f0`) | `RELEASE-2026-11-14-002` | EVIDENCE |
| 3 | Serving tree predates the candidate; stale pointer never consumed | `RELEASE-2026-11-08-001` / `TR-374` | POSTURE (P2) |
| 4 | Public posture unhardened (secret scanning, push protection, validity checks, branch protection all disabled — re-probed this fire) | `RELEASE-2026-11-07-001` | POSTURE (P1) |
| 5 | Parity flake, root cause unestablished | `RELEASE-2026-12-08-002` | PUBLICATION-STATE |
| 6 | Driver can build artifacts from a tree ≠ the tag base | `RELEASE-2026-12-09-001` | PUBLICATION-STATE |
| 7 | Tailnet `:9092` dead front | `RELEASE-2026-12-09-002` | PUBLICATION-STATE |
| 8 | Nondeterministic CI arm | `RELEASE-2026-12-09-003` | PUBLICATION-STATE |
| 9 | Every carrier re-runs the 30–64 min full suite | `RELEASE-2026-12-09-004` | PUBLICATION-STATE |
| 10 | Driver build leg cannot import setuptools in the repo venv | `RELEASE-2026-12-09-005` | PUBLICATION-STATE (P2) |
| 11 | Unpushed local main (1 ahead, 58 behind) + advancing origin | `RELEASE-2026-12-01-001` | HYGIENE |
| 12 | Lane cadence ~48 fire/day vs daily contract | `RELEASE-2026-12-10-001` | COST/CADENCE (P2) |

The cut waits on the owner statement plus blockers 2, 5, 6, 10 — not permission alone: the driver's build leg and the missing candidate verdict are mechanically closable by a worker. Every mechanical preflight this lane can run is green at the tip.

## 12. Mutations in order (this pass)

1. **This artifact and the board mutations land as ONE carrier commit** from the isolated worktree at `28ca56f0`, pushed to `origin/main`. Deliberate deviation from the two-commit default: 5 full-suite runs were already in flight and each carrier costs 30–64 CI-minutes (`RELEASE-2026-12-09-004`, `RELEASE-2026-12-10-001`); one push instead of two halves this fire's CI cost. Both paths sit in the same committed tree and are verified from it.
2. **PLANNED:** DuckBrain keys `/releng/ticks/task-router-releng-2026-12-10-01-02-13/pass-01` and `…/pass-01-delivery`, namespace `task-router`, written only after the carrier lands; a failed write is reported absent, never asserted.
3. **PLANNED:** delivery report to the lane thread `telegram:-1003310984808:137810` (the scheduler `deliver` column for `task-router-releng`).

No tag, no Release, no version edit, no service restart, no shared-checkout reset or fast-forward.
