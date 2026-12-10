# task-router release readiness sweep — 2026-12-10 00:44 UTC (tick `task-router-releng-2026-12-10-00-44-45`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Every SHA resolved with `git rev-parse` before use. Measurements taken 00:46Z–00:58Z.

**Decision: NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation.

## 0. Lineage and predecessor reconciliation

- No key, row, event, or artifact exists under this tick id: `grep -c` of the tick string against `tasks.jsonl`, `events.jsonl` and the committed evidence tree returns 0, and `gh run list` shows no carrier authored by it. This is pass-01.
- Predecessor `task-router-releng-2026-12-10-00-09-10` landed its artifact (`de5ce4b6`) and its correction (`ccc5394d`) but **its two planned board writes never landed**. Verified against `origin/main`: there is no `RELEASE-2026-12-10-*` row, and `grep -c '2026-12-10-00-09-10'` against `RELEASE-2026-10-22-001.foreman_note` returns 0. This pass completes both (see §10).
- Earlier 12-09 fires that minted ledger keys without carriers (`23-17-49`, `23-34-50`) are already disclosed by the 23-47 artifact; carried, not re-litigated.

## 1. Identity and tip movement

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name.
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` → `/home/kara/task-router/.coding-hermes/board`.
- Authority tip at fetch: `1fdd113a6dee185d854b74f1e8c7390983805fae`.
- Product candidate: `776b54741b4c7eca08beba627a9dbe1bdf552486` (`fix(router): gateway caller-key 401 is not provider health`) — carried from the 19-25 / 23-47 / 00-09 sweeps, exact-SHA CI re-read this fire (§4).
- Distance candidate→tip: **21 commits**, all releng artifacts, corrections, board carriers, plus one health-plane doc commit.
- Local shared checkout: HEAD `9c72a852`, **1 ahead / 57 behind** `origin/main`, plus three uncommitted data-table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Not reset, not pushed, not fast-forwarded by this verify-only pass. The 1-ahead commit is a sibling harvester's board commit — not this lane's work, not pushed here. Owning row `RELEASE-2026-12-01-001`.
- Contention census: the only repo-cwd PIDs are the repo's own read-only services — `1685976` (`scripts/router_server.py --mode read-only`, :9391) and `2166934` (board tooling, :9093). No guard, test, build or sibling releng session owns the checkout. Newest wave manifest `task-router-foreman-2026-11-26-14-08-39.json` (mtime 2026-11-26) names no worktree.

## 2. Product delta — zero SHIPPED paths; one non-shipped doc path

- `git diff --name-only 776b5474 1fdd113a -- . ':!releng' ':!.coding-hermes' ':!docs/releases'` → **1 path: `docs/health-plane.md`** (commit `1fdd113a`, `docs(health-plane): record as-built proxy auth semantics and served-row evidence`).
- Classified by ship-path, not by directory: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`, so the wheel ships `task_router/` only; `docs/health-plane.md` is referenced from code **only in comments** (`Makefile` lines 35/95, `scripts/router_stale_watchdog.py:49`), never read or embedded at runtime. It cannot reach the shipped artifact.
- Therefore **zero shipped paths** changed; the product tree that a v0.3.0 artifact would be built from is byte-identical to the certified candidate.
- Census **carried, not re-run**, and stays bound to its own endpoint `776b5474`: non-merge range `f04ac474..776b5474`, 2094 commits — feat 160, fix 361, perf 10, breaking subjects 0, BREAKING CHANGE footers 0 → mechanical bump **minor**; standing proposal **v0.3.0**. A whole-history inventory (no tag baseline exists), not an authorization. Restating the range against a bookkeeping tip would mix endpoints; `1fdd113a` adds one `docs:` commit and changes no bucket.

## 3. Version hygiene — three surfaces agree at the tip

Read from `origin/main` (`1fdd113a`): `pyproject.toml version = "0.3.0"` == `task_router/__init__.py __version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 00:52Z | Note |
|---|---|---|---|
| `1fdd113a` (tip) | 48441465973 | **in_progress** (started 00:38:11Z) | bookkeeping + doc commit; no conclusion predicted |
| `ccc5394d` (prior correction) | 48439063360 | **in_progress** (00:22:01Z) | bookkeeping carrier |
| `de5ce4b6` (prior artifact) | 48438757022 | **in_progress** (00:20:02Z) | bookkeeping carrier |
| `aecc842a` (prior board carrier) | 48435835905 | **in_progress** (00:01:02Z) | bookkeeping carrier |
| `d761db4e` (23-47 artifact) | 48435450148 | **in_progress** (23:58:28Z) | bookkeeping carrier |
| `4afadf4b` (23-47 correction) | 48426077213 | **completed success** (00:05:37Z) | bookkeeping-only |
| `776b5474` (product candidate) | 48348870398 | **completed success** (check-run 148587877869, started 19:14:55Z) | the exact-SHA gate — green |
| 13 further carrier runs (`d052a303`, `cf546044`, `facb2a8e`, `fbc52dab`, `ca3879c8`, `8bcd0611`, `a9d00e6d`, `5d27934b`, `7baad985`, `b1b2335c`, `2587e3e8`, `cad05c10`, `182f69b0`) | — | completed success | no failure in the window |

Window census (`gh run list --limit 20`): **15 completed success, 0 failure, 5 in flight** — every in-flight run is a bookkeeping carrier. The known nondeterministic arm (`RELEASE-2026-12-09-003`) did not fire in this window; red of record for the parity-flake family remains `48108808508` (`RELEASE-2026-12-08-002`, root cause unestablished).

## 5. Release channel and repository tooling

- Tags: `git tag` → 0 local; `git ls-remote --tags origin` → 0 remote refs. Releases: `gh release list --repo coding-hermes/task-router` → empty. The first-publication channel remains unused; there is no tag that could be force-moved.
- Repository-owned release path present at tip: `scripts/release_driver.py` (fail-closed `check` / `build` / `cut`), `Makefile` targets `release-check`, `release-build`, `release-dry-run`, runbook `docs/releases/release-readiness.md`.
- **Driver preflight re-run fresh this fire** at the tip in an isolated worktree (`/home/kara/.hermes/cache/scratch/tr-releng-1044`, scratch branch `scratch/releng-1044`, clean): exit **0**, five gates passed — version pins agree (`pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0`), worktree clean, local tag absent, remote tag absent, base `1fdd113a` is an ancestor of `origin/main`. Nothing was written.
- Build leg re-measured (row `RELEASE-2026-12-09-005`): `/usr/bin/python3` (3.14.4) **can** import setuptools (78.1.1); the repo `.venv` interpreter still cannot (`ModuleNotFoundError`). The blocker is the project venv, not the host interpreters as a class — narrowed in an audit event, not re-filed.

## 6. Deployed-service staleness (probed 00:47:12Z)

- `:9391` reports `status=ok`, `mode=read-only`, `code.stale=true`, `loaded_commit=cb40a823ea08` (loaded 2026-12-07T16:07:12Z), `repo_commit=9c72a8524344` — the **local shared checkout's** stale HEAD, not the authority tip. `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, so the running process matches its own checkout; the checkout itself predates the candidate. The 23-47 per-file receipt (`scripts/router_server.py` `66d9b400` at the candidate vs `b6a64ab4` at `cb40a823`) still stands: the serving tree predates the candidate's gateway-hop fix. Owning rows `RELEASE-2026-11-08-001` (P2), `TR-374` — not re-filed, not re-evented.
- Registry at `:9391`: 2398 models, `newest_valid_from` 2026-12-09, age 0 days. Provider probe 48.8 min old: 29 providers, **DOWN 17 / OK 8 / TIMEOUT 1 / DISABLED 3** — unchanged from the 23:52 reading; monitoring-lane scope, not release scope.
- Host: `/dev/nvme0n1p2` **91% used, 167G free**; load 8.50 / 8.93 / 8.69. Top consumers under `/home/kara`: `.lmstudio` 70G, `.cache` 43G, `comfy` 16G, `.sabnzbd` 13G, `go` 10G, `.duckbrain-live` 9G, `warpfs-review-tick-20261029` 9G, `.git.quarantine-20261103` 8.7G. Free space has fallen from 261G (recorded 12-09 ~21:2xZ) to 167G in roughly three hours; cause unattributed — audit event on the owning disk row `RELEASE-2026-11-14-004`, no new row.

## 7. Evidence posture

- GitReins ref readable and positive-controlled this fire: `refs/gitreins/history` holds **340 commits**; control `git grep -c d02ce021d825fd6507f7123d391e1d29f0200950` (a graded commit) → exit **0**, 5 paths. Against that proven-searchable ref: candidate `776b54741b4c7eca08beba627a9dbe1bdf552486` → exit **1**, zero hits; tip `1fdd113a6dee185d854b74f1e8c7390983805fae` → exit **1**, zero hits. Scope is that ref and those SHAs — absence under the probed ref, not proof that no candidate-bound verdict exists anywhere. `RELEASE-2026-11-14-002` stays open.
- Dogfood: latest remains records-only `dogfood-20261201-03-03-09-fire13` — carried, not re-verified, not release-grade. No fresh battery this pass.

## 8. Authorization posture (re-read, not inherited)

`RELEASE-2026-10-22-001` is `pending`, `deferred=true`, `defer_review_by` **2026-12-20**, `defer_reason` "owner-gated: AC #1 requires the owner to explicitly authorize task-router and the release version/baseline SHA"; `updated_at` 2026-12-09T23:59:53Z (a releng rolling note, not an owner ruling). Its audit-event trail records the durable posture: **silence = UNCUT for a first publication** — no owner statement naming task-router plus the release version plus the baseline SHA has ever been recorded. This lane is deferred to 2026-12-20 and must not re-ask.

## 9. Board census (read from `origin/main`, 643 rows)

Terminal: 396 complete, 11 done, 9 superseded, 1 closed. Non-terminal: **206 pending**, 8 blocked, 3 failed, 6 review, 3 todo. `RELEASE-*` rows: **20 — 17 pending, 3 complete** (`RELEASE-2026-11-03-001`, `-11-06-001`, `-11-15-001`). Unchanged from the 00-09 reading except for the row this pass files (§10).

## 10. NEW this fire — completing the predecessor's two unwritten board mutations

1. Filed **`RELEASE-2026-12-10-001`** (P2, cadence): the lane fires ~48×/day against a daily contract. Measurement owned by the 00-09 pass (live scheduler DB, 52 ticks in `[2026-12-09T00:09:10Z, 2026-12-10T00:09:10Z)` — 26 committed, 22 dry_run, 4 failed) and corroborated live this fire: **5 full-suite runs in flight** at 00:52Z, every one a bookkeeping carrier, against 30–64 min suite duration. Complementary to, not a duplicate of, `RELEASE-2026-12-09-004` (that row owns the trigger side; this one owns the firing side).
2. Appended the rolling note on **`RELEASE-2026-10-22-001`** (status untouched).
3. Audit event on **`RELEASE-2026-12-09-005`**: build-leg premise narrowed — system Python 3.14.4 imports setuptools 78.1.1; only the repo venv lacks it.
4. Audit event on **`RELEASE-2026-11-14-004`**: disk re-measured 91% / 167G free (from 86% / 261G at ~21:2xZ), consumers named.

## 11. Blocker set carried forward (ownership unchanged)

| # | Blocker | Row | Class |
|---|---|---|---|
| 1 | First publication of v0.3.0 not owner-authorized; lane deferred to 2026-12-20 | `RELEASE-2026-10-22-001` | AUTHORIZATION |
| 2 | No candidate-bound GitReins verdict (`776b5474`, `1fdd113a`) | `RELEASE-2026-11-14-002` | EVIDENCE |
| 3 | Serving tree predates the candidate; stale pointer never consumed | `RELEASE-2026-11-08-001` / `TR-374` | POSTURE (P2) |
| 4 | Public posture unhardened (secret scanning / push protection / branch protection) | `RELEASE-2026-11-07-001` | POSTURE (P1) |
| 5 | Parity flake, root cause unestablished | `RELEASE-2026-12-08-002` | PUBLICATION-STATE |
| 6 | Driver can build artifacts from a tree ≠ the tag base | `RELEASE-2026-12-09-001` | PUBLICATION-STATE |
| 7 | Tailnet `:9092` dead front | `RELEASE-2026-12-09-002` | PUBLICATION-STATE |
| 8 | Nondeterministic CI arm | `RELEASE-2026-12-09-003` | PUBLICATION-STATE |
| 9 | Every carrier re-runs the 30–64 min full suite | `RELEASE-2026-12-09-004` | PUBLICATION-STATE |
| 10 | Driver build leg cannot import setuptools in the repo venv (narrowed this fire) | `RELEASE-2026-12-09-005` | PUBLICATION-STATE (P2) |
| 11 | Unpushed local main (1 ahead, 57 behind) + advancing origin | `RELEASE-2026-12-01-001` | HYGIENE |
| 12 | Lane cadence ~48×/day vs daily contract | `RELEASE-2026-12-10-001` | COST/CADENCE (P2) |

The cut waits on the owner statement plus blockers 2, 5, 6, 10 — not permission alone: the driver's build leg and the missing candidate verdict are mechanically closable by a worker. Every mechanical preflight this lane can run is green at the tip.

## 12. Mutations in order (this pass)

1. **This artifact and the board changes land as ONE carrier commit** from the isolated worktree at `1fdd113a` → pushed to `origin/main`. Deliberate deviation from the two-commit default: with 5 full-suite runs already in flight and each carrier costing 30–64 CI-minutes (`RELEASE-2026-12-09-004`, `RELEASE-2026-12-10-001`), one push instead of two halves this fire's CI cost. Both paths are in the same committed tree and are verified from it.
2. **PLANNED:** DuckBrain keys `/releng/ticks/task-router-releng-2026-12-10-00-44-45/pass-01` and `…/pass-01-delivery` (namespace `task-router`), written only after the carrier lands; a failed write is reported absent, never asserted.
3. **PLANNED:** delivery report to the lane thread `telegram:-1003310984808:137810` (scheduler `deliver` column for `task-router-releng`).

No tag, no Release, no version edit, no service restart, no shared-checkout reset or fast-forward.
