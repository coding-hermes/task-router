# Task-router release readiness — 2026-12-09 15:30 tick

Measured 2026-12-09 15:30–15:36 UTC by tick `task-router-releng-2026-12-09-15-30-02`.
Live probes: `gh run list`/`gh run view` at 15:31, 15:34Z; release-driver `check` at 15:33Z;
`/health` on 9391 at 15:32:55Z (payload `ts`); socket census at 15:32Z; `df` at 15:32Z.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact, no service mutation,
no worker dispatch.

## Decision

**NO CUT.** The blockers are gates and evidence, not tooling: all five release-driver preconditions pass at the
exact tip. Ordered by what actually refuses a cut first:

1. **Exact-tip CI is not terminal.** Run `48328615879` at `2c5c58f8` is `in_progress` (job `test` in progress at
   15:34Z and 15:44Z). The cut contract requires a terminal success at the tag SHA; an open run is unverified,
   not red.
2. **The release tooling is unsafe from this checkout** — open P1 `RELEASE-2026-12-09-001`: the driver builds
   artifacts from the project directory but tags the requested base, and preflight never compares the two. The
   shared checkout is 1 ahead / 28 behind with three dirty runtime data files, so a cut launched from it would
   build one tree and tag another.
3. **No candidate-bound GitReins verdict** (`RELEASE-2026-11-14-002`): 340 `verdict.json` files under
   `refs/gitreins/history`, zero hits for the tip `2c5c58f8` and zero for the certified candidate `080f10a3`.
4. **First-publication channel does not exist and its authorization row is still deferred.**
   `RELEASE-2026-10-22-001`: `deferred=true`, `defer_review_by=2026-12-20`, reason "owner-gated: AC #1 requires
   the owner to explicitly authorize task-router and the release version/baseline SHA". 0 local tags,
   0 remote tags, 0 GitHub Releases.

If those cleared, the cut would be **v0.3.0** (pins already promoted, `CHANGELOG [0.3.0]`).

## 1. Candidate and carry

- Authority `coding-hermes/task-router` (origin, SSH). `origin/main` = `2c5c58f88d1ec5d968e361dd0928f33babb40338`
  (fetched 15:31Z).
- Local shared checkout `9c72a852` is **1 ahead / 28 behind**, dirty on `data/tables/model_catalog.jsonl`,
  `data/tables/models.jsonl`, `data/tables/probe_gaps.jsonl`. Read-only this pass; not fast-forwarded
  (owner `RELEASE-2026-12-01-001`).
- Product-path delta `080f10a3`→`2c5c58f8` (`':!.coding-hermes' ':!docs/releases' ':!reports' ':!releng'`):
  **0 paths**. Three files changed in total — `tasks.jsonl`, `events.jsonl`, the 14:37 evidence artifact.
- Certified candidate `080f10a3`: exact-SHA CI **terminal success**, run `48320920883` (14:11:52Z → 15:05:39Z).
- Tags / Releases: `git tag` → 0; `git ls-remote --tags origin` → 0; `gh release list` → empty.
- No tag-triggered workflow: `.github/workflows/` holds only `ci.yml` (`push: branches: [main]`,
  `pull_request`, `workflow_dispatch`), so a tag push starts no verification run.

## 2. Semver census — re-measured this pass, not carried

Packaged helper `conventional-commit-census.py` over `f04ac474..2c5c58f8`:

```
feat=160  fix=360  perf=10  test=55  docs=145  ci=6
non_conventional=63  other_conventional=1014  recognized_conventional=1009
sum_check=2086 (must equal 2086)
breaking_subjects=0 []   breaking_footers=0 []
bump_rule=minor
```

**Bump: minor → v0.3.0.** `f04ac474` is the never-tagged in-tree v0.2.0 baseline.

**Correction to two figures in circulation.** 2086 is the whole range; 2046 was its non-merge subset
(2086 = 2046 non-merge + 40 merge commits), so the 13:23 and 12-08 counts reconcile. The **"2499 non-merge
commits"** figure in `RELEASE-2026-12-09-1437-readiness.md` §1 does **not** reproduce from this range by this
helper and is superseded by the count above. The class counts (feat 160 / fix 360 / perf 10) agree with every
prior pass, so the v0.3.0 proposal is unchanged by the correction.

## 3. Release driver preflight — fresh at this candidate

Repository-owned publish path: `scripts/release_driver.py` (`check` / `build` / `verify-checksums` / `cut`) with
`Makefile` targets `release-check`, `release-build`, `release-dry-run`. `check` is the read-only gate; it was the
only driver verb invoked, in a clean detached worktree at the exact tip (`git status --porcelain` = 0 lines):

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 2c5c58f88d1e is an ancestor of origin/main (2c5c58f88d1e)
CHECK PASSED: v0.3.0 is cuttable from <detached worktree>  (nothing was written)
```

All five mechanical preconditions pass at the exact tip. No artifact build was run this fire.

**Tooling caveat carried** (`RELEASE-2026-12-09-001`, still open P1): the same preflight passes while the
checked-out tree and the requested base disagree, because the build reads the project directory and the tag
names the base. Cutting requires a clean checkout whose tree is identical to the base — this shared checkout is
neither clean nor at the tip.

## 4. CI truth per SHA

`gh run list --repo coding-hermes/task-router --limit 20 --json …`, read 15:31–15:34Z:

| SHA | run id | status | conclusion | created → updated |
|---|---|---|---|---|
| `2c5c58f8` (tip) | 48328615879 | in_progress | — | 14:49:39 → 14:49:43 |
| `def7a9a3` | 48327954116 | in_progress | — | 14:46:22 → 14:46:27 |
| `16b19243` | 48327869371 | in_progress | — | 14:45:57 → 14:46:01 |
| `080f10a3` | 48320920883 | completed | **success** | 14:11:52 → 15:05:39 |
| `d6fd16d0` | 48320032317 | completed | **success** | 14:07:20 → 15:04:21 |
| `e8f7d140` | 48315000875 | completed | **success** | 13:40:57 → 14:47:34 |

Three runs are open (queue depth 20–50 min; a green suite is ~22 min of test time), so the exact-tip green
invariant is **unverified** this pass, not failed. The newest terminal receipt on a product-identical tree is
`080f10a3` / run `48320920883` (product delta to the tip: 0 paths) — **BOUND-VIA-PRODUCT-TREE**, not exact-tip.

Historical red in the window: run `48306387303` at `2cacd8f4` (12:53Z → 13:16Z, step "Full test suite (pure JSON
— no duckdb needed)", summary `1 failed, 3359 passed, 13 skipped`, single FAILED line
`tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`). That run's tree
is product-identical to the tip. Flakiness is **unproven** and the owning row `RELEASE-2026-12-09-003` was
corrected to an investigation with withdrawn acceptance thresholds; this pass does not re-assert it. One failure
in a run set of nine product-identical completed runs, counted as a tally, not a verdict.

## 5. Version hygiene

`pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__` == newest `CHANGELOG.md` heading
`[0.3.0]`. The driver's pin-agreement gate passes on the same reading (§3). No stale pin found.

## 6. Serving and deployed binary — staleness now quantified

- `127.0.0.1:9391` (read-only proxy, pid 1685976, python3 `scripts/router_server.py --mode read-only`) `/health`
  → **200** at payload `ts 2026-12-09T15:32:55Z`: `loaded_commit cb40a823ea08`,
  `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, `repo_commit 9c72a8524344`, `code.stale true`,
  `runtime.source_dirty false`, `runtime.ready true`, `inflight 1`.
  **Measured distance:** `cb40a823` is an ancestor of the tip at **53 commits** with **14 product paths** of
  difference — so the deployed listener serves a product tree 14 paths behind the release candidate. Prior passes
  called this "unverified"; it is now measured, and it is a real gap (owner `RELEASE-2026-11-08-001`).
- `127.0.0.1:9092` → **connection refused** (curl exit 7, `http=000`) at 15:32Z; `ss -ltnp` shows only the socat
  front on `100.97.236.14:9092` (pid 4104334), no backend bind. Unchanged from `RELEASE-2026-12-09-002`.
- `127.0.0.1:9093` (read-only web UI) `/` → **200** (pid 2166934 bound on 127.0.0.1:9093).

## 7. Host

- `/` **233G free, 87% used** at 15:32Z (`/dev/nvme0n1p2`, 1.8T). Prior readings this day: 231G free at 14:44Z,
  195G at 14:04Z, 107G at 11:29Z. Point-in-time observation, no attribution (owner `RELEASE-2026-11-14-004`).
- `git worktree list` → **81 trees**, 1 marked prunable. Disk-pressure substrate named by
  `RELEASE-2026-11-14-004`; no tree was reaped by this verify-only pass.

## 8. Board and blockers

Tip board (`git show origin/main:.coding-hermes/board/tasks.jsonl`): **641 rows**, **224 nonterminal**
(204 pending / 8 blocked / 6 review / 3 todo / 3 failed), 0 duplicate `RELEASE-*` ids.

`RELEASE-*` family: **18 ids — 15 pending, 3 complete**. Pending:
`10-22-001` (authorization, deferred to 2026-12-20) · `11-07-001` (public posture) · `11-08-001` (serving stale) ·
`11-09-001` (stranded driver landing) · `11-14-001` (no tag/Release baseline) · `11-14-002` (no candidate
verdict) · `11-14-003` (false red-CI premise) · `11-14-004` (disk) · `11-26-001` (driver clean-tree gate) ·
`12-01-001` (checkout divergence) · `12-08-001` (CI incomplete / runner loss) · `12-08-002` (guard parity) ·
`12-09-001` (driver tree/tag mismatch, P1) · `12-09-002` (9092 dead front) · `12-09-003` (full-suite failure
investigation).

**No new row filed this pass:** every measurement either duplicates an open owner or is carried by the artifact.

## 9. Corrections published this pass

1. **"No owner statement has ever been recorded" is too strong.** `RELEASE-2026-10-22-001` carries
   `owner_approval = {date: 2026-11-11, by: "Bane (in chat)", verbatim: "approved on scheduler restart and the
   release stuff - we have a release skill for the release agent and it covers this stuff; CI can run on the
   random bunker hosts", effects: ["…", "release decision UNBLOCKED: cut per the release-engineering skill"]}`.
   A recorded owner statement exists. What is absent is a statement **naming this project, the version and a
   baseline SHA** — exactly what the row's AC #1 and `defer_reason` require, and what a first-ever publication
   (channel creation: 0 tags, 0 Releases, no tag-triggered publisher) needs. The row stays deferred; the premise
   "no owner text at all" is retracted.
2. **Dogfood is not eight days stale.** Newest QA battery `qa-20261209T040412Z` (`evidence.jsonl` sha256
   `c34659862c2c89faefccb14e0b663d1f3087626f8b399aacf1177fb776dcc41a`, 28 rows, harness `bunker-qa.sh`,
   created 2026-12-09T04:06Z) tested `05d52427`, an **ancestor** of the tip with a **0-path product delta**.
   It is not release coverage: `tests`, `lint`, `fresh-install` and `ci-pass` cells are all **UNVERIFIED**;
   `docker_build`/`compose_config`/`ui-probe`/`upgrade` are N/A; `toolchain-bootstrap` has one FAIL leg among
   its repeats. So the coverage gap is "battery exists, core cells unverified", not "stale by eight days".
3. **Census figure** (§2): 2086 is the range total (2046 non-merge + 40 merges); the "2499 non-merge" figure in
   the 14:37 artifact does not reproduce.

## 10. What was not measured

- Exact-tip CI at `2c5c58f8` was still running at write time; this artifact does not claim green.
- No artifact build, no dogfood run, no service restart, no worker dispatch.
- Root cause of the 12:53 failure was not diagnosed (owned by `RELEASE-2026-12-09-003`).
- GitReins search was against the `refs/gitreins/history` ref only, not a disk-wide sweep.
- `:9092` was probed on loopback only; the tailnet front `100.97.236.14:9092` was not re-probed this fire.

## 11. Next actions for a cut

1. Let run `48328615879` reach a terminal conclusion; re-read the named arm if it is red.
2. Land `RELEASE-2026-12-09-001` so the cut path cannot tag a base different from the tree it builds.
3. A full-mode GitReins run graded at the cut SHA (closes `RELEASE-2026-11-14-002`).
4. An owner statement naming `task-router`, `v0.3.0` and a baseline SHA (lifts `RELEASE-2026-10-22-001`).
5. Then the repository's own dry-run then cut path from a clean checkout at the base — never a hand-cut tag.

Evidence SHA: `2c5c58f88d1ec5d968e361dd0928f33babb40338`. No tag, no Release, no artifact published this fire.

## Correction (same tick, before delivery)

**§2's reconciliation arithmetic is wrong and is corrected here.** The packaged helper's `sum_check=2086`
counts **non-merge** commits; the range also holds **104 merge commits**, for **2190 commits total**:

```
git rev-list --count            f04ac474..2c5c58f8  → 2190
git rev-list --count --no-merges f04ac474..2c5c58f8 → 2086
git rev-list --count --merges    f04ac474..2c5c58f8 → 104
```

So 2086 is the non-merge count, not "2046 non-merge plus 40 merges"; 2046 is the non-merge count at the 12-08
candidate `1331c4aa`, and **40 additional non-merge commits** are what reconcile 2046 → 2086. The "2499
non-merge" figure in `RELEASE-2026-12-09-1437-readiness.md` still does not reproduce. No bucket count, no
breaking-change finding, and no part of the minor decision changes.

**Dogfood figure in the preceding ledger fire.** `task-router-releng-2026-12-09-15-22-45` recorded "run51 tested
`71608737`; 45 non-board/non-release-doc paths differ". `71608737` is an ancestor of the tip with a **45
product-path** delta — an older tree than the battery already on disk (`05d52427`, 0 paths, §9.2). No stored
battery under `~/.hermes/qa/evidence/task-router/` mentions `71608737`, so that coverage line is superseded by
§9.2 for this candidate.

