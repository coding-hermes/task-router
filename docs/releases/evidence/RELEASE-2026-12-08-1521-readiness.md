# task-router Release Readiness Sweep — 2026-12-08 (tick task-router-releng-2026-12-08-15-21-02)

Measured by tick `task-router-releng-2026-12-08-15-21-02`. Releng verification lane — VERIFY, do not develop.
All times UTC. Every SHA below was resolved with `git rev-parse` before use.

## Decision

**NO CUT — carried, with one NEW mechanical blocker.**

1. First publication of `v0.3.0` remains owner-gated. No owner statement naming task-router + a version + a
   baseline SHA has ever been recorded. The rolling row `RELEASE-2026-10-22-001` note history carries the
   standing 2026-11-15 and 2026-12-01 corrections: silence is the default and no tag is created. Agent-authored
   board text, a scheduler tick, and the runbook's older "authorized" phrasing in
   `docs/releases/release-readiness.md` §2 are **not** authorization — that phrasing predates the correction and
   the row's later notes supersede it.
2. Candidate-bound GitReins verdict: **ABSENT** (gap carried, `RELEASE-2026-11-14-002`).
3. NEW this pass: exact-tip CI on `1331c4aa` is **RED by hosted-runner loss** (infrastructure, not a test verdict).
   The product candidate `5bcdf018` is GREEN. See §3.

## 1. Identity and tip movement

- Product root: `/home/kara/task-router`; release remote `origin` = `github.com:coding-hermes/task-router.git`
  (fork name irrelevant — org/repo derived from the remote, per lane rule).
- Board: `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` →
  `/home/kara/task-router/.coding-hermes/board` (symlink resolves; boardctl `-C` used for writes).
- Candidate (commit under measurement): `1331c4aade30141001ed78099261db4e73381088` = `origin/main` (fetched at
  tick start, parity 0/0 against the remote ref).
- Shared checkout `/home/kara/task-router` sits at `5bcdf018` (1 behind), clean — no product work was moved there.
- Prior certified candidate (12-07 pass-01 + 12-08 pass-01/02/fire-10-24-49): `b34fe247e334e09d3ace8ff3c455e58c39cd6b73`.

## 2. Product delta and census — NONZERO product paths this pass

`git diff --name-only b34fe247e334 1331c4aade30` = 22 paths:

- **PRODUCT (14)** — all from `5bcdf018` "data(router): 12-08 arrival-day sweep": 12 × `data/` files
  (`tables/{models,model_catalog,model_aliases,model_notes,model_perf,model_tier,benchmarks,provider_rules,projects,probe_gaps}.jsonl`,
  `null_reasons.jsonl`, `state/seed_cache/manifest.json`) + 2 × `tests/test_routing_quality_corpus.py`,
  `tests/test_tr168_model_uniqueness.py`.
- **BOOKKEEPING (8)** — `.coding-hermes/board/{tasks,events}.jsonl`, 4 × `.coding-hermes/evidence/OPS-WORKTREE-CENSUS-*`
  + `TR-1000976681059318-disk-attribution-20260808.md`, 2 × `docs/releases/evidence/RELEASE-*-readiness.md`.

A nonzero product delta re-opens the census; it does not re-open the bump decision on its own.

Census (packaged `conventional-commit-census.py`, repo `f04ac474`..`1331c4aade30`): **2046 non-merge commits**
(2031 carried + 15 landed since `b34fe247`), `feat=160`, `fix=360`, `perf=10`, `ci=6`, `docs=122`, `test=55`,
`other_conventional=1000` (board/data/ops/dogfood/qa bookkeeping subjects), `non_conventional=63`,
`breaking_subjects=0`, `breaking_footers=0`, `bump_rule=minor`. Standing proposal **v0.3.0** stands; the version
surface was already promoted on 2026-11-22 (`RELEASE-2026-11-15-001`).

## 3. CI truth (per-SHA, never "latest run on main")

| SHA | Run | Result | Note |
|---|---|---|---|
| `5bcdf018` (product candidate) | 48058804477 | **success** | carrier of the 12-08 data sweep; full workflow terminal |
| `1331c4aa` (tip) | 48071991537 | **failure** | job 147496953514 `test`; step "Full test suite" has NO conclusion; job ran 13:36:31→14:45:35Z (69m04s). Annotation: "The hosted runner lost communication with the server." NO test/log verdict exists — the log blob 404s. Re-queued as attempt 2 (queued at measurement time). |
| `2aca0a0c` | 48044854612 | success | |
| `a22532ce` | 48041815454 | success | |
| `42d2e319` | 48016489435 | success | |
| `65a90a6f` | 48011834686 | success | |
| `71a6dbb1` | 48009957672 | success | |
| `62cbba15` | 48009765814 | success | |
| `5ce4710b` | 47998579604 | success | |
| `b34fe247` | 47838456178 | success | prior candidate |

Classification: the tip tree differs from the GREEN `5bcdf018` by exactly one path —
`.coding-hermes/board/tasks.jsonl` (bookkeeping). This is a **publication-state red on a product-identical tree**,
not a product red: no shipped path changed, and the failure mode is runner loss, not a failing step.
Exact-tip GREEN is nevertheless **ABSENT** and the release doctrine ("never release on red CI") plus the repo's
pre-push gate both key on it, so it is recorded as a blocker until a completed green run exists on the tip.

## 4. Release tooling (repository-owned; Bane doctrine: ship a release script + docs)

- `scripts/release_driver.py` — fail-closed `check` / `build` / `cut` verbs; `cut --execute` is the ONE publish
  path (annotated tag at base, tag push, `gh release create` with promoted CHANGELOG section + dist/ + SHA256SUMS).
- `Makefile` → `release-check` / `release-build` / `release-dry-run`.
- `docs/releases/release-readiness.md` — the runbook (driver semantics, gate inventory, no-cut conditions).

**Driver check at the candidate, verify-only, from a detached worktree at `1331c4aa`, nothing written — exit 0:**

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 1331c4aade30 is an ancestor of origin/main (1331c4aade30)
CHECK PASSED: v0.3.0 is cuttable ... (nothing was written)
```

Version hygiene: `pyproject.toml` 0.3.0 == `task_router/__init__.py` 0.3.0 == newest CHANGELOG heading `[0.3.0]`
(2026-11-22). Release surface untouched: **0 local tags, 0 remote tags, 0 GitHub Releases** (probed live).

## 5. GitReins verdict binding

`git grep -c` over the `refs/gitreins/history` ref returns **0 hits** for `5bcdf0185f19` and **0 hits** for
`1331c4aade30`: no verdict grades the candidate tree or the tip. `RELEASE-2026-11-14-002` stays open.
Partial credit carried, not used as the gate: QA battery `qa-20261207T140508Z` binds `d40a4de621d3` (ancestor of
the candidate). Latest dogfood record remains records-only `dogfood-20261201-03-03-09-fire13` (2026-12-02) — stale,
promising-but-rough, not release-grade.

## 6. Live service posture (deployed staleness)

- `:9391` (router_server, read-only) answers `{"status":"ok","service":"task-router/1.0"}`;
  `code.loaded_commit=cb40a823ea08`, `code.repo_commit=5bcdf0185f19`,
  `code.loaded_source_sha == code.live_source_sha == fa77b06ebd3566fd`, `stale=true`.
  `stale` is commit-pointer-only: the served source digest equals the checkout's, so serving content is equivalent
  to the product candidate (`RELEASE-2026-11-08-001` owns the flag).
- `:9093` web UI HTTP 200 `{"mode":"read-only","ready":true}`; `:9092` and `:9391` listeners bound (tailnet + local).
- OBSERVATION (new, not filed as a row): the runtime cache reports `reload_errors=6`, last
  `load failed: JSONDecodeError: Expecting value: line 1 column 1 (char 0)` on `registry.json` at
  `2026-12-08T12:15:19Z`, with `served_stale=0`, `hit_rate=1.0`, `cached_files=1`. Serving is not degraded, but a
  newer registry may not be picked up by the watcher. No product path changed this pass, so it does not gate the
  cut; it needs an owner before it becomes a dispatchable row.

## 7. Carrier state and the new blocker

The pre-push gate (`ci_gate_check` + coverage/null-debt arms) **refused** the board/evidence carrier while `main`'s
tip is red: `pre-push: refused (1 of 2 push(es) to main had red CI ...)`. The gate is correct — a board carrier
recording a red is not the red's fix, so the loud override was deliberately NOT used. The carrier therefore lands
only after a completed green run exists on the tip.

Harvest disclosure: an earlier firing of this lane today (tick `task-router-releng-2026-12-08-15-03-39`) committed
row `RELEASE-2026-12-08-001` ("Release candidate CI incomplete after hosted runner lost communication", P1) in a
scratch worktree at `1c062be5` but could not push it (same gate). This pass independently reproduced that finding
(run id, job id, annotation text, 69m runtime) and **landed that commit as the first carrier of this push**, then
based this artifact on top of it — no duplicate row was filed.

## 8. Blocker set carried to the next pass

| # | Blocker | Row | Class |
|---|---|---|---|
| 1 | Exact-tip CI red by hosted-runner loss; green run owed on `1331c4aa` or its successor | `RELEASE-2026-12-08-001` (landed by this pass, P1) | MECHANICAL / publication-state |
| 2 | No candidate-bound GitReins verdict (`5bcdf018`, `1331c4aa`) | `RELEASE-2026-11-14-002` | EVIDENCE |
| 3 | First publication of v0.3.0 not authorized by the owner | `RELEASE-2026-10-22-001` | AUTHORIZATION |
| 4 | Serving `stale` flag never consumed (pointer-only today) | `RELEASE-2026-11-08-001` | POSTURE (P2) |

Ordering note: the driver's own preflight passes end-to-end, so the first blocker a worker can actually close is
the CI green (mechanical), not the authorization.

## 9. Mutations in order (this pass)

1. Harvested sibling board commit `1c062be5` (row `RELEASE-2026-12-08-001`) → pushed to `origin/main`.
2. This artifact committed in the detached worktree at that tip → pushed.
3. Rolling-row carrier on `RELEASE-2026-10-22-001` (note append + `ci_result` token) → pushed.
4. DuckBrain ledger key, namespace `task-router`, domain `event`,
   `/releng/ticks/task-router-releng-2026-12-08-15-21-02/pass-01`.
5. Delivery report.

No tag, no Release, no package artifact, no service mutation, no version edit.

Ledger lineage: family shape is per-tick `pass-01` keys under `/releng/ticks/<tick>/`. Newest prior keys today:
`.../task-router-releng-2026-12-08-10-24-49/pass-01` (board-only fire) and
`.../task-router-releng-2026-12-08-15-03-39/pass-01` (sibling, stranded carrier — harvested here).

## 10. Post-push re-read (same pass, after the carriers landed)

- Run `48071991537` **attempt 2** completed **SUCCESS** at `2026-12-08T16:36:13Z` on `1331c4aa` — the whole battery
  (full suite, gitreins guard parity, fresh-clone smoke, registry integrity, null-debt, chain diversity, TR-251
  boundary + evidence replay, outcome probes, proxy harness) passed. Blocker #1 in §8 is therefore **CLEARED BY
  RERUN**: exact-tip CI is green and the pre-push CI gate admits further pushes.
- Carriers pushed: `1331c4aa..3971ab66` = three commits — harvested board row `1c062be5`, this artifact `ec262851`,
  rolling-row carrier `3971ab66`. Pre-push receipts: `CI GATE: OK ... newest run is success (ci, run 48071991537)`,
  `board_commit_boundary_gate: OK (0 completion flips)`, `inv4 (TR-362): PASS (0 routable perf-less lanes)`.
- Carrier CI for `3971ab66` is INTERIM/PENDING at write time; the next fire owns reading it.
- Blocker table §8 stands with item 1 marked CLEARED (evidence: attempt-2 success) and items 2-4 unchanged.
- A follow-up docs-only commit (`§10` itself) is the second carrier of this pass, pushed from the same detached
  worktree; it changes no product path.
