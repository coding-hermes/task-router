# Task-router release readiness — 2026-12-09 15:58 tick

Measured 2026-12-09 16:00–16:03 UTC by tick `task-router-releng-2026-12-09-15-58-08`.
Live probes: `gh run list` / `gh run view` / jobs API at 16:00–16:02Z; release-driver `check` at 16:02Z
(`/home/kara/.hermes/cache/scratch/releng-tr-1558`, clean detached worktree at the tip);
`/health` on 9391 at payload `ts 2026-12-09T16:01:12Z`; `ss -ltnp` at 16:01Z; `df` at 16:02Z;
GitReins ref search at 16:02Z; QA evidence read at 16:02Z.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact, no service mutation,
no worker dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision

**NO CUT.** One of the four blockers carried by the 15:30 pass is now **cleared**; three remain. Ordered by
what actually refuses a cut first:

1. **The release tooling can still build one tree and tag another** — open P1 `RELEASE-2026-12-09-001`.
   Re-verified structurally this pass at the tip (see §3): the `cut` path builds from the project directory
   while the tag names `--base`, and `check` has no gate comparing the two. The shared checkout is dirty on
   three runtime data files and 34 commits behind, so a cut launched from it would still build one tree and
   tag another.
2. **No candidate-bound GitReins verdict** (`RELEASE-2026-11-14-002`): 340 `verdict.json` files under
   `refs/gitreins/history`, zero hits for the tip `a2ba8f84`, the certified candidate `080f10a3`, or the
   exact-SHA-green product tree `2c5c58f8` / `def7a9a3`.
3. **First-publication channel does not exist and its authorization row is still deferred.**
   `RELEASE-2026-10-22-001`: `deferred=true`, `defer_review_by=2026-12-20`, reason "owner-gated: AC #1 requires
   the owner to explicitly authorize task-router and the release version/baseline SHA". 0 local tags,
   0 remote tags, 0 GitHub Releases; `ci.yml` has no tag trigger.

**CLEARED this pass:** exact-tip CI. Run `48328615879` at `2c5c58f8` — the run the 15:30 pass left
`in_progress` — reached **terminal success at 15:59:21Z** (§2). The 15:30 pass's blocker #1 no longer holds.

If the three remaining gates cleared, the cut would be **v0.3.0** (pins promoted, `CHANGELOG [0.3.0]`).

## 1. Candidate and carry

- Authority `coding-hermes/task-router` (origin, SSH). Default branch `main` per `ls-remote --symref`.
  `origin/main` = `a2ba8f84cdc3d6b8021da993e1beedc3f7ed38bc` (fetched 16:00Z).
- Local shared checkout `9c72a852` is **1 ahead / 34 behind**, dirty on `data/tables/model_catalog.jsonl`,
  `data/tables/models.jsonl`, `data/tables/probe_gaps.jsonl`. Read-only this pass; not fast-forwarded
  (owner `RELEASE-2026-12-01-001`).
- Product-path delta, exclusion set `':!.coding-hermes' ':!docs/releases' ':!reports' ':!releng'`:
  - `080f10a3`→`a2ba8f84`: **0 paths**. The 7 commits between them touch only `tasks.jsonl`,
    `events.jsonl`, and the 14:37 / 15:30 evidence artifacts.
  - `085d`-class re-fire guard: `2c5c58f8`→`a2ba8f84`: **0 paths** (4 commits, board + artifact only).
- No tag-triggered workflow: `.github/workflows/` holds only `ci.yml` (`push: branches: [main]`,
  `pull_request`, `workflow_dispatch`), so a tag push starts no verification run.

## 2. CI truth per SHA — blocker cleared, tally re-measured

`gh run list --repo coding-hermes/task-router --limit 30`, read 16:00–16:02Z:

| SHA | run id | status | conclusion | created → updated |
|---|---|---|---|---|
| `a2ba8f84` (tip) | 48339632524 | in_progress | — | 15:42:04 → 15:42:09 |
| `544baea4` | 48339322767 | in_progress | — | 15:40:37 → 15:40:41 |
| `5534463f` | 48338607434 | in_progress | — | 15:37:13 → 15:37:17 |
| `40db1cbd` | 48338269830 | in_progress | — | 15:35:37 → 15:35:41 |
| `2c5c58f8` | 48328615879 | completed | **success** | 14:49:39 → **15:59:21** |
| `def7a9a3` | 48327954116 | completed | **success** | 14:46:22 → 15:37:30 |
| `16b19243` | 48327869371 | completed | **success** | 14:45:57 → 15:51:06 |
| `080f10a3` | 48320920883 | completed | **success** | 14:11:52 → 15:05:39 |
| `d6fd16d0` | 48320032317 | completed | **success** | 14:07:20 → 15:04:21 |
| `e8f7d140` | 48315000875 | completed | **success** | 13:40:57 → 14:47:34 |
| `5254e24d` | 48314851250 | completed | **success** | 13:40:09 → 14:30:52 |
| `adc84c31` | 48314515480 | completed | **success** | 13:38:20 → 14:42:47 |

**Exact-SHA green now exists at the product tree.** Run `48328615879` (`2c5c58f8`) job `test` conclusion
`success`, every step green including **"Full test suite (pure JSON — no duckdb needed)"**, "Guard test command
(gitreins parity)", "Fresh-clone resolve smoke", and the seven named invariant gates. Product delta
`2c5c58f8`→tip = **0 paths**, so this is the newest **BOUND-VIA-PRODUCT-TREE** green; it is not a literal
exact-tip run, and the tip `a2ba8f84` (bookkeeping-only) has its own run still in flight.

**FLAKY-ARM TALLY on product-identical trees** (every SHA below measured at **0 product paths** to the tip):
completed runs in the 30-run window are **25 success / 1 failure**. Red of record: run `48306387303` at
`2cacd8f4` (12:53:44Z), step "Full test suite (pure JSON — no duckdb needed)", summary
`1 failed, 3359 passed, 13 skipped`, single FAILED line
`tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`.
1F/25P. The arm **moved toward green**: the same step passed at `2c5c58f8`. The tally and the move are
recorded as an audit event on `RELEASE-2026-12-09-003`. That row **stays open**: a workflow success is not
proof the named test executed or passed, which is that row's own acceptance criterion — the attribution
question (flaky vs environment vs real) is unproven and is not re-asserted here.

## 3. Release driver preflight — fresh at this candidate

Repository-owned publish path: `scripts/release_driver.py` (`check` / `build` / `verify-checksums` / `cut`)
with `Makefile` targets `release-check`, `release-build`, `release-dry-run`. `check` is the read-only gate;
it was the only driver verb invoked, in a clean detached worktree at the exact tip
(`git status --porcelain` = 0 lines):

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base a2ba8f84cdc3 is an ancestor of origin/main (a2ba8f84cdc3)
CHECK PASSED: v0.3.0 is cuttable from <detached worktree>  (nothing was written)
```

All five mechanical preconditions pass at the exact tip. No artifact build was run this fire.

**P1 re-verified as still live** (structural read of `scripts/release_driver.py` at the tip, no invocation):
`cmd_cut` resolves `--project-dir` (default cwd) and calls `build_artifacts(project_dir, …)` while the tag is
created at `--base`; `cmd_check`'s gate list (existing local tag, existing remote tag, dirty worktree,
`--base` ancestor of `--landed-ref`, version pins) contains **no comparison of the checked-out tree against
`--base`**. So the same preflight passes on a tree that is not the base. The file has one commit
(`cc8c0c7b`) and no fix has landed since the row was filed (05:29Z).

## 4. GitReins

`git grep -l <sha> refs/gitreins/history` over **340** `verdict.json` entries: 0 hits for `a2ba8f84`,
0 for `2c5c58f8`, 0 for `def7a9a3`, 0 for `080f10a3`. No candidate-bound judgment exists. Owner
`RELEASE-2026-11-14-002`, unchanged. Search was against the history **ref**, not a disk-wide sweep.

## 5. Dogfood / QA coverage

Newest battery `qa-20261209T040412Z` (`evidence.jsonl`, 28 rows, `bunker-qa.sh`, created 2026-12-09T04:06Z)
tested `05d52427`, an **ancestor** of the tip with **0 product-path delta** — bound. Cell census read this pass:
`target-binding`/`launch`/`collect`/`tmpdir-preflight` OK; **`tests`, `lint`, `fresh-install`, `ci-pass`
UNVERIFIED**; `docker_build`/`compose_config`/`ui-probe`/`upgrade` N/A; `chaos-corruption`,
`chaos-disconnect`, `chaos-resource` UNVERIFIED, `chaos-shutdown`/`docker-deploy` SKIPPED,
`chaos-errorpath` INFO; `toolchain-bootstrap` **1 FAIL / 7 OK / 1 INFO** among its repeats;
`evidence-outside-repo` WARN. Not release coverage: the core cells are unverified, so the gap is
"battery exists, core cells unverified", unchanged from the 15:30 pass.

## 6. Semver census — carried, bound to an unchanged product tree

Not re-run: the only trigger for a fresh census is a nonzero product-path delta, and the delta since
`080f10a3` (and since `2c5c58f8`) is **0 paths**. The 15:30 measurement stands, bound to that tree:

```
feat=160  fix=360  perf=10  test=55  docs=145  ci=6
non_conventional=63  other_conventional=1014  recognized_conventional=1009
bump_rule=minor ; breaking_subjects=0 ; breaking_footers=0
range f04ac474..2c5c58f8: total 2190 (non-merge 2086 + merges 104)
```

`f04ac474` is the never-tagged in-tree v0.2.0 baseline. **Bump: minor → v0.3.0.**

## 7. Version hygiene

`pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__` == newest `CHANGELOG.md`
heading `[0.3.0] - 2026-11-22`. Read at `origin/main`, not the working file. The driver's pin-agreement gate
passes on the same reading (§3). No stale pin.

## 8. Serving and deployed binary — staleness

- `127.0.0.1:9391` (read-only proxy, pid 1685976, python3 `scripts/router_server.py --mode read-only`) `/health`
  → **200** at payload `ts 2026-12-09T16:01:12Z`: `code.loaded_commit cb40a823ea08`,
  `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, `code.repo_commit 9c72a8524344`,
  `code.stale true`, `runtime.source_dirty false`, `runtime.ready true`, `inflight 1`.
  **Measured distance to the candidate:** `cb40a823` is **57 commits** behind `a2ba8f84` with **14
  product-path** differences (exclusion set `':!.coding-hermes' ':!docs' ':!reports'`). The deployed listener
  serves a product tree 14 paths behind the release candidate. Owner `RELEASE-2026-11-08-001`, open.
- `127.0.0.1:9092` → **connection refused** (`http=000`); `ss -ltnp` shows only the socat front on
  `100.97.236.14:9092` (pid 4104334), no backend bind. Unchanged; owner `RELEASE-2026-12-09-002`.
- `127.0.0.1:9093` (read-only web UI) `/` → **200** (pid 2166934 bound on 127.0.0.1:9093).

## 9. Host

- `/` **232G free, 87% used** at 16:02Z (`/dev/nvme0n1p2`, 1.8T). Prior readings this day: 233G at 15:32Z,
  231G at 14:44Z, 195G at 14:04Z, 107G at 11:29Z. Point-in-time observation, no attribution
  (owner `RELEASE-2026-11-14-004`).
- `git worktree list` → **82 trees**. No tree was reaped by this verify-only pass.

## 10. Board and blockers (read from `origin/main`, not the working file)

Tip board: **641 rows**, **224 nonterminal** (204 pending / 8 blocked / 6 review / 3 todo / 3 failed).
`RELEASE-*` family: **18 ids — 15 pending, 3 complete**, **0 duplicate ids**. Pending:
`10-22-001` (authorization, deferred to 2026-12-20) · `11-07-001` (public posture) · `11-08-001` (serving stale) ·
`11-09-001` (stranded driver landing) · `11-14-001` (no tag/Release baseline) · `11-14-002` (no candidate
verdict) · `11-14-003` (false red-CI premise) · `11-14-004` (disk) · `11-26-001` (driver clean-tree gate) ·
`12-01-001` (checkout divergence) · `12-08-001` (CI incomplete / runner loss) · `12-08-002` (guard parity) ·
`12-09-001` (driver tree/tag mismatch, P1) · `12-09-002` (9092 dead front) · `12-09-003` (full-suite failure
investigation).

**No new row filed this pass.** Every measurement either duplicates an open owner or is carried by this
artifact; the one movement (the CI arm going green) is an audit event on the row that owns it, per the
no-duplicate-dispatch rule.

## 11. Movements and corrections this pass

1. **Blocker movement, not a product finding.** The 15:30 pass's "exact-tip CI is not terminal" is
   **superseded**: run `48328615879` at `2c5c58f8` completed **success** at 15:59:21Z. No product-path change
   separates `2c5c58f8` from the tip, so the release candidate now has a terminal green at its product tree.
2. **FLAKY-ARM TALLY move recorded** on `RELEASE-2026-12-09-003` (audit event): 1F/25P among completed runs
   on product-identical trees, and the previously failing step now green at `2c5c58f8`. The row stays open on
   its own acceptance criterion (workflow success ≠ the named test executing).
3. **No figure from a prior pass is retracted this pass.** The 15:30 correction (2190 total = 2086 non-merge +
   104 merges; the 14:37 "2499 non-merge" figure not reproducible) stands and is carried unchanged.

## 12. What was not measured

- The tip `a2ba8f84` has its own run `48339632524` still `in_progress` at write time; four runs are queued.
  This artifact does not claim literal exact-tip green.
- No artifact build, no dogfood run, no service restart, no worker dispatch, no tag, no Release.
- Root cause of the 12:53 failure was not diagnosed (owned by `RELEASE-2026-12-09-003`).
- GitReins search was against the history ref only.
- `:9092` was probed on loopback only; the tailnet front `100.97.236.14:9092` was not re-probed.

## 13. Next actions for a cut

1. Land `RELEASE-2026-12-09-001` so the cut path cannot tag a base different from the tree it builds.
2. A full-mode GitReins run graded at the cut SHA (closes `RELEASE-2026-11-14-002`).
3. An owner statement naming `task-router`, `v0.3.0` and a baseline SHA (lifts `RELEASE-2026-10-22-001`).
4. Then the repository's own dry-run then cut path from a clean checkout at the base — never a hand-cut tag.

Evidence SHA: `a2ba8f84cdc3d6b8021da993e1beedc3f7ed38bc`. No tag, no Release, no artifact published this fire.
