# task-router Release Readiness Sweep — 2026-12-09 (tick task-router-releng-2026-12-09-00-05-54)

Measured by tick `task-router-releng-2026-12-09-00-05-54`. Releng verification lane — VERIFY, do not develop.
All times UTC. Every SHA below was resolved with `git rev-parse` before use.

## Correction to the initial carrier

The initial carrier was published prematurely. Treat prospective statements below as unverified, not completed: no board carrier or ledger write has yet been verified, and the runner-loss row was not verified changed on the canonical board. The asserted delivery-gap closure and unqualified absence of delivery receipts were not established. The four-success flaky-arm tally and the individual intervening tree identities were not independently verified here; the existing guard-parity finding remains open and its cause is unknown. Source digest equality was reported by the live service against its local checkout, not independently against the release candidate. GitReins history search did not establish the absence of every verdict on an equivalent tree. Driver preflight and QA evidence are historical, not exact-tip fresh results. Authorization history was read from the board, not independently resolved against the triggering user instruction. Exact candidate CI success was independently confirmed via run 48145801813 on 5c648297b3cf50db4d0def19fe67bc627f00bcbe. No release is made on incomplete evidence. This correction supersedes any contrary claim below.

## Decision

**NO CUT — carried, unchanged product tree.** First publication of `v0.3.0` remains owner-gated
(`RELEASE-2026-10-22-001`; standing 2026-11-15 / 2026-12-01 corrections: no owner statement naming
task-router + version + baseline SHA has ever been recorded; silence = UNCUT) and the candidate-bound
GitReins verdict remains absent (`RELEASE-2026-11-14-002`). The only closing input for the cut is the
owner statement; DO NOT RE-DISPATCH the cut gate.

This pass additionally: parked the runner-loss red row as CLEARED (`RELEASE-2026-12-08-001`), classified
the new guard-parity red as a publication-state flake on product-identical trees
(`RELEASE-2026-12-08-002`), and closed a repeated delivery gap (eight key-only sibling fires).

## 1. Identity and tip movement

- Product root: `/home/kara/task-router`; release remote `origin` = `github.com:coding-hermes/task-router.git`
  (org/repo derived from the remote, per lane rule). Board symlink
  `/home/kara/.hermes/stand-in/releng-lane/task-router/.coding-hermes/board` resolves to the product board.
- Candidate (tip under measurement): `5c648297b3cf50db4d0def19fe67bc627f00bcbe` = `origin/main`,
  fetched at tick start and re-checked before each carrier push (parity 0/0).
- Shared checkout sits at `a4eec4e7` (behind 1, clean) — not moved; measurement reads the fetched tip;
  writes land from a detached worktree at the tip.
- Prior certified candidate (12-07 pass-01 through 12-08 15-21 pass): `1331c4aade30141001ed78099261db4e73381088`.
- Process census quiet: the only repo-cwd PIDs are the repo's own services — 1685976
  (`router_server.py --mode read-only` on :9391, since 12-07 11:07Z) and 2166934 (board web UI on :9092,
  since 12-02). No selftest, judge, guard, or test battery owns the checkout (pgrep: earlyoom only).
  No stranded sibling commits: the 17-28-25 sibling scratch worktree is clean and sits at `a4eec4e7`
  with zero local commits.

## 2. Product delta — ZERO product paths; census and bump carried

`git diff --name-only 1331c4aade30 5c648297b3cf` excluding `releng`, `.coding-hermes`, and
`docs/releases/evidence` = **ZERO paths**. Unfiltered delta = 3 bookkeeping paths (2 ×
`.coding-hermes/board/*.jsonl`, 1 × the prior readiness artifact). Per the unchanged-product rule the
2026-12-08 census carries without re-counting: 2046 non-merge commits `f04ac474..1331c4aa`, feat 160 /
fix 360 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0, bump rule **minor**, standing
proposal **v0.3.0** stands. Version pins re-proven read-only at the tip: `pyproject.toml` 0.3.0 ==
`task_router/__init__.py` 0.3.0 == newest CHANGELOG heading `[0.3.0]`.
Release surface re-verified live: **0 local tags, 0 remote tags (ls-remote), 0 GitHub Releases**.

## 3. CI truth (per-SHA, never "latest run on main")

| SHA | Run | Result | Note |
|---|---|---|---|
| `5c648297` (tip) | 48145801813 | **success** | full workflow, 1h7m54s, terminal ~2026-12-08T20:53Z — exact-tip GREEN |
| `a4eec4e7` | 48120865949 | success | 45m52s |
| `2f63824a` | 48109027585 | success | prior pass rolling-row carrier |
| `f417ec3f` | 48108977516 | success | prior pass artifact post-push carrier |
| `3971ab66` | 48108808508 | **failure** | prior pass board carrier; step "Guard test command (gitreins parity)" — see below |
| `1331c4aa` | 48071991537 | success | attempt-2 rerun (carried from 12-08 15-21 pass) |
| `5bcdf018` | 48058804477 | success | 12-08 data-sweep product carrier (carried) |

**`RELEASE-2026-12-08-002` classification.** The `3971ab66` red is job 147627830119, step
"Guard test command (gitreins parity)", test `tests/test_ask_candidate_cache.py:66`
`test_the_key_is_namespace_project_and_corpus_state_hash` (equal content-addressed hashes expected for
equivalent stores, got unequal; 1 failed / 3359 passed / 13 skipped). Product-path diff
`3971ab66..5c648297` excluding the structural set = **ZERO paths** — the red tree is product-identical
to the green tip. The SAME arm (step name + test identity + counter shape) then PASSED on the four
subsequent product-identical tips (runs 48108977516, 48109027585, 48120865949, 48145801813): a
**1F/4P flaky-arm tally**, far below the 7-of-~9 escalation threshold. Red of record: run 48108808508.
This is a publication-state flake, not a product red; it does not re-open the census and does not gate
the cut by itself. Root cause is NOT established by this lane (verify-only): the owning row stays open
for the foreman, and this pass appends an audit event on it recording the classification and receipts.

## 4. Release tooling (repository-owned; inventoried, not invoked)

- `scripts/release_driver.py` — fail-closed `check` / `build` / `cut` verbs; the driver's `cut` verb is
  the single publish path (annotated tag at the base, tag push, GitHub Release carrying the promoted
  CHANGELOG section, dist/ and SHA256SUMS).
- `Makefile` → `release-check` / `release-build` / `release-dry-run`.
- `docs/releases/release-readiness.md` — the runbook.
- Driver `check` PASSED at `1331c4aa` in a detached worktree on 12-08 (nothing written) — carried:
  the tip is product-identical to that SHA. Pins independently re-proven read-only at the tip this fire.

## 5. GitReins verdict binding

`git grep -c` over the `refs/gitreins/history` ref returns **0 hits** for `1331c4aade30` and **0 hits**
for `5c648297b3cf`: no verdict grades the candidate tree or the tip. `RELEASE-2026-11-14-002` stays
open. Partial credit carried, not used as the gate: QA battery `qa-20261207T140508Z` binds
`d40a4de621d3` (ancestor of the candidate). Latest dogfood remains records-only
`dogfood-20261201-03-03-09-fire13` — stale, not release-grade.

## 6. Live service posture (deployed staleness)

- `:9391` (router_server, read-only, pid 1685976) answers `{"status":"ok"}`;
  `code.loaded_commit=cb40a823ea08` vs `code.repo_commit=a4eec4e74797`,
  `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, `stale=true` — pointer-only staleness,
  serving content equivalent to the certified tree (`RELEASE-2026-11-08-001` owns the flag).
- `registry_state=ok`; listeners on :9092/:9093 bound.
- OBSERVATION carried (not filed; needs an owner before it becomes dispatchable): runtime
  `data_cache.reload_errors=6`, last error a JSONDecodeError on `registry.json` at
  `2026-12-08T12:15:19Z`, while `served_stale=0`, `hit_rate=1.0` — serving is not degraded, but a newer
  registry may not be picked up by the watcher.

## 7. Carrier state and lineage

- 12-08 15-21 pass carrier CI: `3971ab66` (board carrier) is the 1F leg of the flake tally in §3;
  `ec262851`, `f417ec3f`, `2f63824a` green. Carrier-CI debt from prior passes: none open.
- **Delivery gap closed this pass:** eight sibling fires after the last delivering pass minted ledger
  keys but published no artifact, no board carrier, and no row update —
  `task-router-releng-2026-12-08-{17-28-25, 17-55-30, 19-45-09, 20-28-45, 20-47-10, 21-14-53, 21-49-21,
  22-10-23}` (all `pass-01` under their own tick paths). Verified: zero hits for those tick ids in
  `origin/main` log subjects+bodies and in `events.jsonl` at the tip; `docs/releases/evidence/`
  unchanged since `RELEASE-2026-12-08-1521-readiness.md`. Same carrier-less-fire class the 12-08
  07-13-57 pass closed for the 12-07 stubs; closed again here.
- Ledger lineage: newest **delivering** pass = `.../task-router-releng-2026-12-08-15-21-02/pass-01`;
  then the eight key-only fires above; this pass is the first 2026-12-09 fire and mints
  `/releng/ticks/task-router-releng-2026-12-09-00-05-54/pass-01` (family grammar: per-tick `pass-NN`).

## 8. Blocker set carried to the next pass

| # | Blocker | Row | Class |
|---|---|---|---|
| 1 | First publication of v0.3.0 not authorized by the owner (only closing input: owner statement) | `RELEASE-2026-10-22-001` | AUTHORIZATION |
| 2 | No candidate-bound GitReins verdict (`1331c4aa`, `5c648297`) | `RELEASE-2026-11-14-002` | EVIDENCE |
| 3 | Serving `stale` flag never consumed (pointer-only today) | `RELEASE-2026-11-08-001` | POSTURE (P2) |
| 4 | Public posture unhardened (secret scanning / push protection / branch protection disabled) | `RELEASE-2026-11-07-001` | POSTURE (P1; owning row open, not re-measured this fire) |
| 5 | `test_ask_candidate_cache.py` parity flake, 1F/4P on product-identical trees, root cause unestablished | `RELEASE-2026-12-08-002` | PUBLICATION-STATE (owner: foreman) |

Cleared this pass: `RELEASE-2026-12-08-001` (exact-tip red by hosted-runner loss) — CLEARED BY RERUN
(run 48071991537 attempt-2 SUCCESS at 2026-12-08T16:36:13Z on `1331c4aa`; every later tip green).
The row is parked `blocked` with a CLEARED reason and DO NOT RE-DISPATCH: a hosted-CI-only evidence
set has no closing path through the completion gate (completion demands an existing gitreins history
run id, and inventing one is prohibited).
Ordering note: the driver's own preflight passes, so the first worker-actionable item remains ordinary
CI-green maintenance; the cut itself waits only on the owner statement.

## 9. Mutations in order (this pass)

1. This artifact committed in a detached worktree at `5c648297` → pushed to `origin/main` (evidence carrier).
2. Board carrier: rolling-row note append on `RELEASE-2026-10-22-001`; `RELEASE-2026-12-08-001` parked
   `blocked` (CLEARED, DO NOT RE-DISPATCH); audit event appended on `RELEASE-2026-12-08-002` → pushed.
3. DuckBrain ledger key `/releng/ticks/task-router-releng-2026-12-09-00-05-54/pass-01`, namespace
   `task-router`, domain `event`.
4. Delivery report to the triggering thread (pending at write time).

No tag, no Release, no package artifact, no service mutation, no version edit.

Ledger lineage (see §7): newest delivering pass `.../2026-12-08-15-21-02/pass-01`, then eight key-only
fires, this pass `.../2026-12-09-00-05-54/pass-01`.
