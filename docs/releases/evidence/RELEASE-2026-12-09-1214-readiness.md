# Task-router release readiness — 2026-12-09 12:14 tick

Measured 2026-12-09 around 12:15–12:25 UTC by tick `task-router-releng-2026-12-09-12-14-59`. Verify-only: NO CUT. Candidate authority: `coding-hermes/task-router` `origin/main` at `28e5fc590b6232bbcf1c74832fe96d4f5cef2424`. The shared checkout is diverged (1 board-only commit ahead, 2 behind, plus 3 dirty `data/tables` files) and was not modified or pushed by this pass. All driver checks ran in a detached worktree at the authority SHA, clean.

## Decision

**NO CUT — unchanged decision class from the 11:21 pass.** The cut remains owner-gated and evidence-gated:

1. `RELEASE-2026-10-22-001` — first publication of `v0.3.0` is owner-gated. No owner statement naming task-router, a version, and a baseline SHA has ever been recorded in this row's `events.jsonl` history (re-read at tip; every prior audit event 2026-10-24 → 2026-11-15 records authorization absent / silence = UNCUT for a channel that has never been used). This lane does not adjudicate a new authorization.
2. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict exists at the tip (`refs/gitreins/history` grep for the full 40-char tip SHA returned no hit; 340 verdict.json paths at `54543061e08bf64ce6c8a53fd2e780fd0176c317`). Independently re-proven this fire, not carried.
3. Mechanical gate pending: exact-tip CI for `28e5fc590b6232bbcf1c74832fe96d4f5cef2424` is **in_progress** at 12:22Z (run `48293288616`, check `148266048419` in_progress). The prior tip `267b25948776b9f87bd5cabb43536de4bb25ece5` was success (run `48247390601` / check `148109137003` completed 2026-12-09T08:05:19Z). In-progress is not green and not red — the cut cannot be certified on an unfinished run.
4. Build artifact gate still red: `scripts/release_driver.py build` in the detached worktree at the tip failed `setuptools is not importable` (build backend `setuptools.build_meta`, venv Python 3.12.13, no `setuptools`; isolated output, no artifact produced). Existing `RELEASE-2026-11-09-001` / `RELEASE-2026-12-09-001` already own this backend-builder binding; no new row filed.

No tag, no Release, no version edit, no service mutation, no deploy. Zero product-path movement since the last certified surface — census and bump carry.

## 1. Identity and tip

- Product root `/home/kara/task-router`; `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router`; default branch `main` (confirmed via `git ls-remote --symref origin HEAD` = `refs/heads/main`).
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` → `/home/kara/task-router/.coding-hermes/board` (product repo board, `readlink -f` verified; scheduler `repo_url` agrees).
- **Authority tip (measured this fire): `28e5fc590b6232bbcf1c74832fe96d4f5cef2424`** — `board(releng): record task-router release sweep observations`. Fetched at 12:18Z; stable (second fetch matched).
- Prior tip measured 11:21 pass: `267b25948776b9f87bd5cabb43536de4bb25ece5` — `board(releng): 2026-12-09 06-46 sweep — NO CUT, QA-credit correction event`. Two commits ahead of that prior tip: `19bf82a2` (`docs(releng): record task-router readiness sweep`) and `28e5fc59` (board releng observation). Both are bookkeeping (board + evidence).
- Shared checkout: `HEAD 9c72a8524344546cc617fc6f58a5cdf0527acd5e`, 1 ahead / 14 behind `origin/main` after fetch (14 = divergent board evidence commits since `05d52427`), dirty (`M data/tables/model_catalog.jsonl`, `M data/tables/models.jsonl`, `M data/tables/probe_gaps.jsonl` — runtime data refresh, not product code). The ahead commit `9c72a852 chore(board): harvest stranded board rows from tick task-router-releng-2026-12-09-05-21-55 (SCHED-GAP-17041)` is board-only (`tasks.jsonl` +1, `events.jsonl` +1); the same content exists upstream in later board carriers, so the local commit is redundant, not lost work — it cannot be pushed as-is due to divergence. This pass did not rebase, reset, or push the shared checkout; all measurement and the evidence carrier were made from the detached worktree.
- Process census before measurement: repo-cwd holders are the read-only services `1685976` (`scripts/router_server.py --mode read-only` on `:9391`) and `2166934` (`router_web.py --mode read-only` on `:9093`). No selftest, judge, guard, or test battery owns the task-router checkout (ambient `gitreins guard` / `pytest` on the host belong to other repos: `auger`, `get-h3/consensus`, not this checkout). The host also runs two `socat` relays on `:9092`/`:9391` — infra, not workers.

## 2. Product delta — zero product paths; census carried

```
git diff --name-only 267b25948776b9f87bd5cabb43536de4bb25ece5 28e5fc590b6232bbcf1c74832fe96d4f5cef2424 -- . ':!.coding-hermes' ':!docs/releases' ':!reports'
→ 0 paths (re-run this fire; same exclusions as 11:21 pass)
```

Full diff between those tips (no exclusions):

```
.coding-hermes/board/events.jsonl
.coding-hermes/board/tasks.jsonl
docs/releases/evidence/RELEASE-2026-12-09-0646-readiness.md
docs/releases/evidence/RELEASE-2026-12-09-1121-readiness.md
```

All four are bookkeeping (board + evidence). None can reach the shipped wheel/sdist. The product tree is therefore identical between `267b2594` (green tip) and `28e5fc59` (current tip) — census carries without recount. Historical whole-history census from `f7bdd83b4d0c24cdf45244c55f7d67780cfd3b8a` to `28e5fc59` (re-run for reporting, not decision-driving): 2511 non-merge commits, `feat 280 / fix 443 / perf 10 / docs 154 / test 66 / other_conventional 1140`, `breaking_subjects 0`, `breaking_footers 0` → `bump_rule=minor`. The decision-driving earlier segment `f04ac474..1331c4aa` (prior certified lineage) remains `2046 commits, feat 160 / fix 360 / perf 10, 0 breaking` → standing proposal `v0.3.0` (minor). No `!` subjects and no `BREAKING CHANGE` footers detected — no major proposed. Version pins at tip agree: `pyproject.toml 0.3.0` == `task_router/__init__.py 0.3.0` == newest `CHANGELOG.md` heading `[0.3.0] - 2026-11-22`.

## 3. CI truth (per-SHA, never "latest run on main")

| SHA (short) | Role | Run | Check | Status at 12:22Z |
|---|---|---|---|---|
| `28e5fc59` (`28e5fc590b62…`) | **current tip** | `48293288616` | `148266048419` (`test`) | **in_progress** |
| `19bf82a2` | bookkeeping predecessor | `48292929703` | — | **in_progress** |
| `267b2594` (`267b25948776…`) | prior green tip | `48247390601` | `148109137003` | **success** 2026-12-09T08:05:19Z |
| `81bc11b5` (`81bc11b56343…`) | earlier green tip | `48245485113` | — | **success** |

Current tip CI is still running at record time — per-SHA conclusions are what they are at delivery, not predicted. A future fire that finds this tip's run completed success can carry the prior green lineage; a run that completes failure must be classified per `gate-red-classification` (publisher vs product, arm identity via step + failure-summary counters).

## 4. Release tooling (repository-owned; inventoried, not invoked beyond read-only probes)

- `scripts/release_driver.py` — single publish path (`cut --execute` → annotated tag at `--base`, tag push, `gh release create` with promoted `CHANGELOG` section + `dist/` + `SHA256SUMS`). Fail-closed: every preflight is an executed read-only command.
- `Makefile` → `release-check` / `release-build` / `release-dry-run` (each requires `TAG=`; `cut` without `--execute` is dry-run by default).
- `docs/releases/release-readiness.md` — runbook; current posture `NO CUT`, version surface promoted `0.3.0`.

Read-only probes at tip (detached worktree, clean):

- `scripts/release_driver.py check --tag v0.3.0` → **CHECK PASSED** (`version pins agree`, `worktree clean`, `local tag absent v0.3.0`, `remote tag absent on origin`, `base 28e5fc590b62 is ancestor of origin/main`).
- `scripts/release_driver.py build` → **failed** `setuptools is not importable — PEP 517 build backend required` (same failure as 11:21 pass; backend `setuptools.build_meta`, isolated output path, no artifact produced; no install attempted).
- No tag-triggered workflow exists (`.github/workflows/ci.yml` fires on `push: branches: [main]` / `pull_request` / `workflow_dispatch` only — tag pushes trigger nothing by design).
- Tags: `git tag -l` → 0 local; `git ls-remote --tags origin` → 0 remote. Releases: `gh release list` → empty. The first-publication channel remains unused.

## 5. GitReins / dogfood (carried; independently re-measured where stated)

- **GitReins:** `refs/gitreins/history` at `54543061e08bf64ce6c8a53fd2e780fd0176c317`, 340 `verdict.json` paths. Full-40-char `git grep` for `28e5fc590b6232bbcf1c74832fe96d4f5cef2424` returned exit 1 / zero matches — no exact-candidate verdict in the searched ref. Newest history dirs remain `2026-11-26`. `RELEASE-2026-11-14-002` stays open. This is a search of that ref, not a claim about every possible verdict store.
- **Dogfood/QA:** carried, not rerun. Prior `06:46` artifact reported QA battery `qa-20261207T140508Z` 14 product paths stale relative to its candidate with battery directory unavailable, and described later dogfood records as not release-grade. Since `267b2594` and `28e5fc59` have zero product-path delta, that staleness observation remains accurate and is not re-proven.
- Board binding: the `gitreins judge` / `dogfood` evidence demanded by `RELEASE-2026-11-14-002` has not been produced at this lineage; the release driver does not satisfy it.

## 6. Release channel and live service posture

- Tags/Releases: zero, re-measured above.
- `:9391` `/health` (2026-12-09T12:22:19+00:00): `status ok`, `stale true`, `registry_state stale`, `gate.valid false`. `code.loaded_commit cb40a823ea08` vs `repo_commit 9c72a8524344` (shared checkout's stranded HEAD), `loaded_source_sha fa77b06ebd3566fd == live_source_sha fa77b06ebd3566fd` — loaded vs live are content-identical; staleness is pointer-only relative to the checkout's board-only commit. `registry.json` at `2026-12-08T12:15:19Z` is 24h older than `data/tables/models.jsonl` (lag `~86732s`); `data_cache.reload_errors 8` (last: `No such file or directory: …/models.jsonl` at `2026-12-09T12:20:51Z`) but `data_cache.hits 4 / misses 0 / served_stale 0 / hit_rate 1.0`. `:9093` returned 200; `:9092` (socat relay) connection-refused on direct probe — the `socat` listeners on `:9092`/`:9391` expose via `100.97.236.14`. These health observations do not establish serving-source equivalence to the release candidate; `RELEASE-2026-11-08-001` owns serving staleness.
- Root filesystem: `df -h /` → `1.8T size, 1.6T used, 155G available (92%)`; `df -BM` was `108776–108792M` earlier today and now effectively the same order of magnitude — point-in-time, not a runway estimate. Disk guard logged `107G free below 150G soft threshold` at 11:29Z while in cooldown (same order as prior fires). `RELEASE-2026-11-14-004` + `TR-1000976681059318` already own host headroom; no cleanup performed.
- No `router` executable found on `PATH`; editable-install metadata in the shared checkout reports `0.2.0` — not a complete census of deployed binaries.

## 7. Board census and authorization posture

- Board at tip: 639 rows — **222 nonterminal** (`202 pending, 8 blocked, 6 review, 3 todo, 3 failed`) at fetch before this carrier. The rolling cut-contract row `RELEASE-2026-10-22-001` stays `pending` (last update `2026-12-09T06:53:30Z` by the 06:46 sweep's audit). Its `detail.decision` field records `NO CUT (owner-gated) — mechanical gates ALL GREEN at b34fe247`; the 2026-11-29 `BREW auth` annotation was superseded by the 2026-11-15 / 2026-12-01 corrections (silence = UNCUT for first publication) — those corrections stand and are carried here.
- All other RELEASE rows are carried verbatim from `docs/releases/evidence/RELEASE-2026-12-09-1121-readiness.md` §9 lineage; the only new delta in this fire is bookkeeping board evidence carriers since `267b2594`. No new RELEASE row is filed by this pass — the observed build/CI states are already owned by existing rows (`RELEASE-2026-11-09-001`, `RELEASE-2026-12-09-001`, `RELEASE-2026-12-08-001`).
- Authorization re-read at tip: `events.jsonl` for `RELEASE-2026-10-22-001` still contains zero owner statements naming task-router + version + baseline SHA since the 06:46 sweep's re-read. Silence remains the posture.

## 8. Known gaps carried

- `RELEASE-2026-10-22-001` (owner authorization for first `v0.3.0` publication) — only closing input is an explicit owner statement.
- `RELEASE-2026-11-14-002` (candidate-bound GitReins verdict) — requires a judge that grades the tip SHA and lands in `refs/gitreins/history`; none found.
- `RELEASE-2026-11-08-001` (serving `stale` flag never consumed, pointer-only today) — posture, P2.
- `RELEASE-2026-11-07-001` (public posture unhardened — secret scanning / push protection / validity checks / branch protection) — posture, P1.
- `RELEASE-2026-12-09-001` (driver can build from a different commit than the tag) — binding gap, pending.
- `RELEASE-2026-12-08-002` (CI guard parity `test_ask_candidate_cache.py` flake, 1F/4P on product-identical trees) — owning row stays open, foreman-owned.

The cut at the next green-tip re-measurement waits only on the owner statement and a fresh candidate-bound verdict; mechanical `check` is already green and the product tree has not moved. The in-progress CI on `28e5fc59` must complete successfully before any future cut can be bound to this SHA.

## 9. Mutations in order (this pass)

1. Evidence artifact `docs/releases/evidence/RELEASE-2026-12-09-1214-readiness.md` committed in detached worktree at `28e5fc590b6232bbcf1c74832fe96d4f5cef2424` — **this commit**, pushed to `origin/main` as the evidence carrier.
2. No board carrier in this fire — board mutations from the prior two fires (`19bf82a2`, `28e5fc59`) already contain the rolling audit notes for the cut contract and related rows; the re-measured states in §§3–6 add observations but do not change status, so no new `boardctl update` / `boardctl event` was required.
3. Shared checkout left untouched (still at stranded `9c72a852` with dirty data tables; `git restore` + `git merge --ff-only origin/main` intentionally deferred to the operator-owner of `RELEASE-2026-12-01-001` / offline sync, since the tables are runtime-refreshed and the divergence is board-evidence only). `git rev-parse --short HEAD` still `9c72a85` after the push — expected, not a failed fast-forward.
4. Ledger and delivery are separate from the evidence carrier (recorded after the push).

No tag, no Release, no package artifact, no service restart, no version edit.
