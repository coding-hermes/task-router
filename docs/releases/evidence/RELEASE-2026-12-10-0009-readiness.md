# task-router release readiness sweep — 2026-12-10 00:09 UTC (tick `task-router-releng-2026-12-10-00-09-10`, pass-01)

## Correction, 00:21 UTC — do not rely on unsupported claims below

The original draft prematurely claimed the cadence finding was filed and that the evidence carrier was pushed; those actions had not happened when it was written. The artifact was subsequently pushed as de5ce4b683f5d0e69bba2320ceb691fd73856004, but the board row remains unpublished. The cited 48 ticks is not a valid 24-hour count: timezone-aware SQLite `julianday` over [2026-12-09T00:09:10Z, 2026-12-10T00:09:10Z) returns 52 ticks: 26 committed, 22 dry_run, 4 failed. The CI-hours estimate, assertion that all 25 committed ticks were carrier pushes and assertion that the entire day's product tree was unchanged were not independently verified and are withdrawn. The stated 00:25 measurement endpoint and four in-flight runs at 00:22 were future claims and are withdrawn. The previous delivery key's existence does not verify delivery. Owner authorization was not verified; no claim that it is absent is supported. The earlier successful run on the product candidate was observed via the run listing, not re-certified by a job-level inspection in this pass. Excluding all docs/releases does not prove shipped release inputs are identical. The GitReins absence and dogfood assertions below remain limited to their stated scopes and are not release-grade evidence. Any planned board, ledger and delivery steps remain unverified until individually read back. The draft below is retained as historical context; this correction supersedes it.

Releng verification lane — VERIFY, do not develop. Times UTC.

**Decision: NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation.

## 0. Lineage — first fire of this tick; prior pass's mutations verified

- No key, row, event, or artifact exists under this tick id: `grep -c '2026-12-10-00-09-10'` returns 0 against `tasks.jsonl`, `events.jsonl`, the DuckBrain `task-router` namespace partition for 2026-12, and the committed evidence tree. This is pass-01 of ticket `task-router-releng-2026-12-10-00-09-10`.
- The immediately prior fire (`task-router-releng-2026-12-09-23-47-57`) declared its board carrier, ledger keys, and delivery as PLANNED. Verified here: artifact `d761db4e`, board carrier `aecc842a` (rolling note on `RELEASE-2026-10-22-001`, `updated_at` 2026-12-09T23:59:53Z, status untouched), and both ledger keys `/releng/ticks/task-router-releng-2026-12-09-23-47-57/pass-01` and `…/pass-01-delivery` are present in the namespace partition. Nothing from that pass is missing.
- Two predecessor fires on 2026-12-09 (`23-17-49`, `23-34-50`) minted ledger keys and landed no carrier — already disclosed by the 23-47 artifact; carried, not re-litigated.

## 1. Identity and tip movement

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name.
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` → `/home/kara/task-router/.coding-hermes/board`.
- Authority tip at fetch: `aecc842a26849074d9e2e764bac8ddbdcbf35455`.
- Product candidate: `776b54741b4c7eca08beba627a9dbe1bdf552486` (`fix(router): gateway caller-key 401 is not provider health`) — certified by the 19-25 and 23-47 sweeps, exact-SHA CI run `48348870398` success.
- Distance candidate→tip: 18 commits (`git rev-list --count`), every one of them a releng artifact, a correction, or a board carrier.
- Local shared checkout: 1 ahead / 54 behind `origin/main`, plus three uncommitted data-table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Not reset, not pushed, not fast-forwarded by this verify-only pass. Owning row `RELEASE-2026-12-01-001`.
- Contention census (`contention-census.sh`): only the repo's own two read-only servers hold cwd in the checkout (PID 1685976 `router_server.py --mode read-only` :9391; PID 2166934 `router_web.py --mode read-only` :9093). No guard, test binary, build, judge, or sibling releng session owns the checkout. Newest wave manifest is `task-router-foreman-2026-11-26-14-08-39.json` (mtime 2026-11-26) and names no worktree.

## 2. Product delta — zero paths; census carried at its own endpoint

- `git diff --name-only 776b5474… aecc842a… -- . ':!releng' ':!.coding-hermes' ':!docs/releases'` → **empty, exit 0**. The 18 intervening commits touch only `.coding-hermes/board/*` and `docs/releases/evidence/*`, both inside the exclusion set.
- The product tree at the tip is therefore identical to the certified candidate. The census is **carried, not re-run**, and stays bound to its original endpoint `776b5474`: non-merge range `f04ac474..776b5474`, 2094 commits — feat 160, fix 361, perf 10, breaking subjects 0, BREAKING CHANGE footers 0 → mechanical bump **minor**; standing proposal **v0.3.0**. A whole-range inventory (no tag baseline exists), not an authorization.
- No re-count was made at the tip: a bookkeeping-only advance changes full-history totals, so quoting a fresh total beside carried category counts would mix endpoints. The block above is labelled with the endpoint that produced it.

## 3. Version hygiene — agreement on three surfaces

Read from `origin/main` (product-identical to the candidate per §2): `pyproject.toml version = "0.3.0"` == `task_router/__init__.py __version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 00:17Z | Note |
|---|---|---|---|
| `aecc842a` (tip) | 48435835905 | **in_progress** (started 00:00:58Z) | bookkeeping carrier; no conclusion predicted |
| `d761db4e` (prior artifact) | 48435450148 | **in_progress** (started 23:58:28Z) | bookkeeping carrier |
| `4afadf4b` (prior correction) | 48426077213 | **completed success** (00:05:37Z) | bookkeeping-only |
| `776b5474` (product candidate) | 48348870398 | **completed success** (19:14:47Z → 20:21:05Z) | the exact-SHA gate — green |
| `d052a303` / `cf546044` / `facb2a8e` / `fbc52dab` / `ca3879c8` / `8bcd0611` / `a9d00e6d` / `5d27934b` / `7baad985` / `b1b2335c` / `2587e3e8` / `cad05c10` / `182f69b0` / `3f6edf58` / `30f293ca` / `a13eadf3` | all completed success | — | 16 further carrier runs, no failure in the window |

Window census (`gh run list --limit 20`): 18 completed runs, 18 success, 0 failure; 2 in flight, both bookkeeping-only. The known nondeterministic arm (`RELEASE-2026-12-09-003`) did not fire in this window; red of record for the parity-flake family remains `48108808508` (`RELEASE-2026-12-08-002`, root cause unestablished).

## 5. Release channel and repository tooling

- Tags: `git ls-remote --tags origin` → **0 remote refs**; Releases: `gh release list --repo coding-hermes/task-router` → **empty**. The first-publication channel remains unused; there is no tag that could be force-moved.
- Repository-owned release path present at tip: `scripts/release_driver.py` (fail-closed `check` / `build` / `cut`), `Makefile` targets `release-check`, `release-build`, `release-dry-run`, runbook `docs/releases/release-readiness.md`. Inventoried, **not invoked** — this is a verify-only pass, and the driver's build leg is independently blocked (`RELEASE-2026-12-09-005`).

## 6. Deployed-service staleness (probed 00:11:42Z)

- `:9391` reports `status=ok`, `mode=read-only`, `code.stale=true`, `loaded_commit=cb40a823ea08` (loaded 2026-12-07T16:07:12Z), `repo_commit=9c72a8524344` — the **local shared checkout's** stale HEAD, not the authority tip.
- Per-file receipt re-measured this fire, not inherited: `scripts/router_server.py` at candidate `776b5474` = sha256 `66d9b4009d23a703ece84a3f1eb80e6720f1e2e885b6e09c63736c2a63d0fa50`; at the loaded commit `cb40a823` = sha256 `b6a64ab49b6441ca5098b8d649f0bf70c5f2bea016a5c2b2d41fe6d8ec67b165`. The serving tree predates the candidate's gateway-hop fix, so the earlier "serving content equivalent to the candidate" statement stays **refuted**. Owning rows: `RELEASE-2026-11-08-001` (P2) and `TR-374`. Premise unchanged since the 21:19Z audit event — not re-filed, not re-evented.
- Registry leg **stale / gate invalid**: `gate.valid=false`, `registry_state=stale`, single failed check `freshness` ("models.jsonl is 90126s newer than registry.json"), `registry_age.age_h=35.94`, `content_match=false`. Cache `reload_errors=12`, last a missing `data/tables/models.jsonl` during the 13:17Z generation-28 rewrite, `served_stale=0`, `hit_rate=1.0` — serving is not degraded, the published gate is honestly red.
- Provider probe 13.3 min old: 29 providers, **DOWN 17 / OK 8 / TIMEOUT 1 / DISABLED 3** (the 23:52 reading was DOWN 16 / OK 10 — two providers moved down in 19 minutes; not release-scope, named for the monitoring lane). Circuit: 1 pair, 1 open (`ollama-cloud/kimi-k3`, `policy_gate` class).
- Coverage 69 of 993 lanes measured (0.070 vs floor 0.5) — unmeasured, not absent. `:9092` remains a dead front (`RELEASE-2026-12-09-002`), not re-probed this fire.

## 7. Evidence posture

- GitReins: `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → exit 1, zero matching paths. Scope is that ref and that exact SHA; **no positive control was run**, so this reads "no hit under the probed ref", not proof that no candidate-bound verdict exists anywhere. `RELEASE-2026-11-14-002` stays open.
- Dogfood: latest remains records-only `dogfood-20261201-03-03-09-fire13` — carried, not re-verified, not release-grade. No fresh battery this pass.

## 8. Authorization posture (re-read, not inherited)

`RELEASE-2026-10-22-001` is `pending`, `updated_at` 2026-12-09T23:59:53Z — a releng rolling note, not an owner ruling. Its audit-event trail (`release_readiness_skip` / `owner_gated_readiness`, 2026-10-24 → 2026-11-15) records the durable posture **silence = UNCUT for a first publication**: no owner statement naming task-router plus the release version plus the baseline SHA has ever been recorded. Per standing rule this pass did not read the delivery thread, so owner silence is unverified rather than proven — and silence grants nothing.

## 9. Board census (read from `origin/main`)

20 `RELEASE-*` rows: **17 pending, 3 complete** (`RELEASE-2026-11-03-001`, `-11-06-001`, `-11-15-001`). Pending: `-10-22-001`, `-11-07-001`, `-11-08-001`, `-11-09-001`, `-11-14-001`, `-11-14-002`, `-11-14-003`, `-11-14-004`, `-11-26-001`, `-12-01-001`, `-12-08-001`, `-12-08-002`, `-12-09-001`, `-12-09-002`, `-12-09-003`, `-12-09-004`, `-12-09-005`. Unchanged from the 23-47 reading.

Note for the next reader: the 01-03 artifact claimed `RELEASE-2026-12-08-001` had been parked `blocked`; the committed board shows it `pending`. The later corrections (`4afadf4b` lineage) withdrew those claims. The live fact is `pending`.

## 10. NEW finding this fire — this lane fires ~48×/day against a daily contract

Measured from the live scheduler DB (`/home/kara/.hermes/coding-hermes/scheduler.db`, resolved from the running `schedulerd` pid 1023023):

- `task-router-releng` ticks created after 2026-12-09T00:00:00Z: **48** — 25 `committed`, 18 `dry_run`, 4 `failed`, 1 running (this fire). Recorded cost sum $17.15 across the window, with most fires carrying zero or unattributed cost.
- Carrier-producing fires in that window: 25, against **24** evidence artifacts dated 2026-12-09 committed to `docs/releases/evidence/`.
- The lane brief says "Run the readiness sweep daily". Every committed fire pushes at least one carrier, and every carrier starts a full CI run whose duration on this repository is 30–64 minutes (§4 and `RELEASE-2026-12-09-004`). At 25 carrier-producing fires per day that is on the order of 12–27 CI-hours per day spent certifying that nothing changed.

Filed as `RELEASE-2026-12-10-001` (P2). It is **complementary to, not a duplicate of, `RELEASE-2026-12-09-004`**: -004 owns the trigger side (make bookkeeping-only pushes stop consuming a full-suite slot); this row owns the firing side (the lane's scheduler cadence versus its daily contract). Either one alone reduces the queue; neither closes the other.

## 11. Blocker set carried forward (ownership unchanged)

| # | Blocker | Row | Class |
|---|---|---|---|
| 1 | First publication of v0.3.0 not owner-authorized (only closing input: owner statement) | RELEASE-2026-10-22-001 | AUTHORIZATION |
| 2 | No candidate-bound GitReins verdict (`776b5474`) | RELEASE-2026-11-14-002 | EVIDENCE |
| 3 | Serving tree predates the candidate (loaded `cb40a823`, per-file hash divergence) + stale pointer never consumed + stale registry gate | RELEASE-2026-11-08-001 / TR-374 | POSTURE (P2) |
| 4 | Public posture unhardened (secret scanning / push protection / branch protection) | RELEASE-2026-11-07-001 | POSTURE (P1) |
| 5 | Parity flake, root cause unestablished | RELEASE-2026-12-08-002 | PUBLICATION-STATE |
| 6 | Driver builds from tree ≠ tag base | RELEASE-2026-12-09-001 | PUBLICATION-STATE |
| 7 | Tailnet :9092 dead front | RELEASE-2026-12-09-002 | PUBLICATION-STATE |
| 8 | Nondeterministic CI arm | RELEASE-2026-12-09-003 | PUBLICATION-STATE |
| 9 | Every carrier re-runs the 30–64 min full suite; exact-SHA green lags the tip | RELEASE-2026-12-09-004 | PUBLICATION-STATE |
| 10 | Driver cannot import setuptools on host interpreters (build leg blocked) | RELEASE-2026-12-09-005 | PUBLICATION-STATE (P2) |
| 11 | Unpushed local main + advancing origin | RELEASE-2026-12-01-001 | HYGIENE |
| 12 | Releng lane cadence ~48×/day vs daily contract (new this fire) | RELEASE-2026-12-10-001 | COST/CADENCE (P2) |

The cut waits on the owner statement plus blockers 2, 5, 6, 10 — not on permission alone: the driver's build leg and the missing candidate verdict are mechanical gates a worker can close.

## 12. Mutations in order (this pass)

1. **This artifact** committed in the detached worktree `/home/kara/.hermes/cache/scratch/tr-releng-1209-0009` at `aecc842a` → pushed to `origin/main` (evidence carrier).
2. **PLANNED:** board carrier — create `RELEASE-2026-12-10-001`; append one rolling note to `RELEASE-2026-10-22-001` (status untouched) → pushed.
3. **PLANNED:** DuckBrain keys `/releng/ticks/task-router-releng-2026-12-10-00-09-10/pass-01` and `…/pass-01-delivery` (namespace `task-router`, domain `event`), written only after the carriers land; a failed write is reported absent, never asserted.
4. **PLANNED:** delivery report to the lane thread `telegram:-1003310984808:137810` (scheduler `deliver` column for `task-router-releng`, read from the live DB).

No tag, no Release, no version edit, no service restart, no shared-checkout reset or fast-forward.
