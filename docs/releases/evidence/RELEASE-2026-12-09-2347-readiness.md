# task-router release readiness sweep — 2026-12-09 23:47 UTC (tick task-router-releng-2026-12-09-23-47-57, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurement window 23:52–23:58Z. Every SHA cited was resolved with `git rev-parse` / `git ls-remote` before use.

Decision: **NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation.

## 0. Corrections and lineage (read before the body)

- This pass does **not** rely on the withdrawn claims of the 22-51 sweep (`RELEASE-2026-12-09-2251-readiness.md`, corrected by `4afadf4b`): the "serving content equivalent to the candidate tree" statement is **refuted below** (§6), not carried; the 22-51 artifact's unverified ledger/delivery assertions are not inherited.
- Two immediate predecessors — ticks `task-router-releng-2026-12-09-23-17-49` and `task-router-releng-2026-12-09-23-34-50` — each minted a DuckBrain `…/pass-01` key (verified: keys exist under `/releng/ticks/` in namespace `task-router`) but landed **no evidence artifact and no board carrier** on `origin/main`. Their sweeps were incomplete by their own words. This pass measures the same tip independently and lands the durable record they owed.
- Prior figure variance disclosed: earlier fires report 2198 commits "incl. merges" (19-25) and 2110 (23-34-50). This pass's count is re-measured with the stated range and method: **2094 non-merge** commits `f04ac474..776b5474` (§2). The variants differ by anchor/count method; no reconciliation to 2110 was possible from the committed evidence, and it is not used here.

## 1. Identity and tip movement

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote (not the folder name).
- Board symlink `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` → `/home/kara/task-router/.coding-hermes/board` (product repo).
- `git ls-remote origin refs/heads/main` at 23:53Z → `4afadf4ba975d2852db5205c5db6f03d20c9e28c` (the 22-51 correction carrier). This is the measurement anchor; it did not move during the pass.
- Product candidate: `776b54741b4c7eca08beba627a9dbe1bdf552486` (`fix(router): gateway caller-key 401 is not provider health`, 19-25 sweep).
- Local `main` = `9c72a8524344546cc617fc6f58a5cdf0527acd5e` — **1 ahead / 52 behind** `origin/main`, carrying the scheduler harvest commit `9c72a852` (adds one `RELEASE-2026-12-09-001` task row + one event line that already exist on origin). Three uncommitted data-table writes in the same tree (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Not reset, not pushed, not fast-forwarded by this verify-only pass. Owning row `RELEASE-2026-12-01-001`.
- Contention census: only the repo's own long-running servers hold cwd in the checkout (PID 1685976 `router_server.py --mode read-only` :9391, PID 2166934 `router_web.py --mode read-only` :9093). No guard, test binary, build, judge or sibling releng session owns the checkout. Newest wave manifest is `task-router-foreman-2026-11-26-14-08-39.json` (mtime 11-26), names no worktree.

## 2. Product delta and census

- `git diff --name-only 776b54741b4c… 4afadf4ba975… -- . ':!releng' ':!.coding-hermes' ':!docs/releases'` → **0 paths**. Every commit on top of the candidate is docs/board bookkeeping.
- Census re-measured live this pass (`conventional-commit-census.py`, range `f04ac474..776b5474`, non-merge): **2094** commits — feat **160**, fix **361**, perf **10**, breaking subjects **0**, BREAKING CHANGE footers **0**. Recognized conventional 1017; `other_conventional` 1014 (board 618, data 165, dogfood 45, records 37, qa 35, releng 23, ops 21, evidence 14); non-conventional 63. Sum check passed (2094).
- Mechanical bump rule **minor**; standing proposal **v0.3.0**. This is a semver reading of a whole-range inventory (no tag baseline exists), **not** an authorization.

## 3. Version pins (read from `origin/main`, product-identical to the candidate per §2)

`pyproject.toml version = "0.3.0"` == `task_router/__init__.py __version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. Pins agree.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 23:57Z | Note |
|---|---|---|---|
| `776b5474` (product candidate) | 48348870398 | **completed success** (19:14:47Z → 20:21:05Z) | re-verified live this pass via `gh run list --commit` |
| `4afadf4b` (origin tip) | 48426077213 | **in_progress** (started 23:00:15Z, ~57 min) | bookkeeping-only advance; no conclusion predicted |

Candidate CI is green at the exact candidate SHA. The tip's own run is **pending**, so this pass certifies `776b5474` and carries the tip as a bookkeeping-only advance of a certified tree — it does not certify the tip. The recurring cost of that re-run is owned by `RELEASE-2026-12-09-004`. Red of record for the parity-flake arm remains 48108808508 (`RELEASE-2026-12-08-002`, root cause unestablished).

## 5. Release channel and repository tooling

- Tags: `git tag` → 0 local; `git ls-remote --tags origin` → 0 remote. `gh release list --repo coding-hermes/task-router` → empty. First-publication channel still unused; no tag exists to force-move.
- Repository-owned release path present at tip: `scripts/release_driver.py` (fail-closed `check` / `build` / `cut`), `Makefile` targets `release-check` (l.162), `release-build` (l.166), `release-dry-run` (l.170), runbook `docs/releases/release-readiness.md`. Inventoried, **not invoked** this pass (a verify-only pass does not run the driver; its `build` leg is independently blocked, see `RELEASE-2026-12-09-005`).
- Pre-push gates on gated-branch pushes: `ci_gate_check.py`, `board_commit_boundary_gate.py`, `null_debt_invariants.py --inv4-diff`. No escape-hatch env was set by this pass.

## 6. Live service posture (`:9391`, probed 23:52:12Z)

- `status=ok`, `mode=read-only`, `code.stale=true`. `loaded_commit=cb40a823ea08`, `loaded_at=2026-12-07T16:07:12Z`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, and the process reports `repo_commit=9c72a852` — the **local shared checkout's** stale HEAD, not the authority tip.
- **The 22-51 "content equivalent to the candidate tree" claim is refuted.** Per-file measurement: `scripts/router_server.py` at candidate `776b5474` = sha256 `66d9b4009d23a703ece84a3f1eb80e6720f1e2e885b6e09c63736c2a63d0fa50`; at the loaded commit `cb40a823` = sha256 `b6a64ab49b6441ca5098b8d649f0bf70c5f2bea016a5c2b2d41fe6d8ec67b165`. The serving tree **predates the product candidate's router fix**. Loaded→tip distance is 77 commits, of which **2** touch `scripts/`, `tests/` or `task_router/` (776b5474 and 5bcdf018). Owning rows: `RELEASE-2026-11-08-001` (whose 2026-12-09T21:19Z audit event already recorded loaded `cb40a823`, stale flag unconsumed) and `TR-374`. Not re-filed; not re-evented (premise unchanged, only the per-file receipt is sharper).
- Registry leg **stale / gate invalid**: `gate.valid=false`, `registry_state=stale`, single failed check `freshness` — "models.jsonl is 90126s newer than registry.json — re-run scripts/router_seed.py". `registry_age.age_h=35.6`, `content_match=false`. Cache `reload_errors=12`, `last_reload_error` = missing `data/tables/models.jsonl` at 2026-12-09T13:17:25Z (a rewrite window; generation 28 now holds the file at 4,484,195 bytes), `served_stale=0`, `hit_rate=1.0`. Serving is not degraded; the published gate is honestly red.
- Provider probe age 60.9 min (period 3600s, not due): 29 providers, **DOWN 16 / OK 10 / DISABLED 3**. Circuit: 3 pairs, **2 open** (`morph/morph-dsv41flash`, `ollama-cloud/kimi-k3`, both `api_down`), 1 `policy_gate`. Coverage: 69 of 993 lanes measured (0.070 vs floor 0.5, price-first basis) — unmeasured, not absent.
- `:9092` remains a dead front (`RELEASE-2026-12-09-002`, not re-probed this pass). `:9093` out of release scope.
- Disk: `/dev/nvme0n1p2` 1.8T, **116G avail, 94% used**. Owned by `RELEASE-2026-11-14-004` / TR-1000976681059318; observed, not acted on.

## 7. Evidence posture

- GitReins: `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → **exit 1, zero matching paths**. Scope: that ref and that exact 40-char SHA. **No positive control was run**, so this is "no hit under the probed ref", not proof no candidate-bound verdict exists anywhere; worktree copies under `.gitreins/` and board evidence dirs were not searched. `RELEASE-2026-11-14-002` stays open.
- Dogfood: latest remains records-only `dogfood-20261201-03-03-09-fire13` — carried, not re-verified, not release-grade. No fresh battery this pass.
- Candidate build: not attempted (blocked by `RELEASE-2026-12-09-005`; building from the shared checkout would also package three uncommitted data tables).

## 8. Authorization posture (re-read, not inherited)

`RELEASE-2026-10-22-001` remains `pending`, `updated_at` 2026-12-09T21:46:00Z (a releng rolling note, not an owner ruling). Every recorded audit event in its trail states the durable posture **silence = UNCUT for a first publication**: no owner statement naming task-router + the release version + the baseline SHA has ever been recorded. This pass did not read the delivery thread; per the standing rule that is unverified, not proof of absence — and silence grants nothing.

## 9. Board census (read from `origin/main`, not the working file)

20 `RELEASE-*` rows: **17 pending, 3 complete** (`RELEASE-2026-11-03-001`, `-11-06-001`, `-11-15-001`). Pending set: `-10-22-001` (cut gate), `-11-07-001`, `-11-08-001`, `-11-09-001`, `-11-14-001`, `-11-14-002`, `-11-14-003`, `-11-14-004`, `-11-26-001`, `-12-01-001`, `-12-08-001`, `-12-08-002`, `-12-09-001`, `-12-09-002`, `-12-09-003`, `-12-09-004`, `-12-09-005`.

Every observation in this pass maps to an **already-open** row (§10). No new row was filed; nothing in the measurements is unowned.

## 10. Blocker set carried forward (ownership unchanged)

| # | Blocker | Row | Class |
|---|---|---|---|
| 1 | First publication of v0.3.0 not owner-authorized (only closing input: owner statement) | RELEASE-2026-10-22-001 | AUTHORIZATION |
| 2 | No candidate-bound GitReins verdict (`776b5474`) | RELEASE-2026-11-14-002 | EVIDENCE |
| 3 | Serving tree predates the candidate (loaded `cb40a823`, per-file hash divergence) + stale pointer never consumed + stale gate | RELEASE-2026-11-08-001 / TR-374 | POSTURE (P2) |
| 4 | Public posture unhardened (secret scanning / push protection / branch protection) | RELEASE-2026-11-07-001 | POSTURE (P1) |
| 5 | Parity flake, root cause unestablished | RELEASE-2026-12-08-002 | PUBLICATION-STATE |
| 6 | Driver builds from tree ≠ tag base | RELEASE-2026-12-09-001 | PUBLICATION-STATE |
| 7 | Tailnet :9092 dead front | RELEASE-2026-12-09-002 | PUBLICATION-STATE |
| 8 | Nondeterministic CI arm | RELEASE-2026-12-09-003 | PUBLICATION-STATE |
| 9 | Every carrier re-runs the 30–64 min full suite; exact-SHA green lags the tip | RELEASE-2026-12-09-004 | PUBLICATION-STATE |
| 10 | Driver cannot import setuptools on host interpreters (build leg blocked) | RELEASE-2026-12-09-005 | PUBLICATION-STATE (P2) |
| 11 | Unpushed local main + advancing origin (harvest `9c72a852`) | RELEASE-2026-12-01-001 | HYGIENE |

The cut waits on the owner statement plus blockers 2, 5, 6, 10 — not on permission alone: the driver's build leg (§5) and the missing candidate verdict are mechanical gates a worker can close.

## 11. Mutations in order

1. **This artifact** committed in detached worktree `/home/kara/.hermes/cache/scratch/tr-releng-2347` at `4afadf4b` → pushed to `origin/main` (evidence carrier).
2. **PLANNED:** one rolling note appended to `RELEASE-2026-10-22-001` (tick re-read; no owner statement), status untouched → pushed (board carrier).
3. **PLANNED:** DuckBrain keys `/releng/ticks/task-router-releng-2026-12-09-23-47-57/pass-01` and `…/pass-01-delivery` (namespace `task-router`, domain `event`), written only after the carriers land; a failed write is reported as absent, never asserted.
4. **PLANNED:** delivery report to the lane thread (scheduler `deliver` column for `task-router-releng`).

No tag, no Release, no version edit, no service restart, no shared-checkout reset or fast-forward.
