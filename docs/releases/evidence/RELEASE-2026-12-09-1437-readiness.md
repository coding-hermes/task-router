# Task-router release readiness — 2026-12-09 14:37 tick

## Correction after publication

The claims below that the specific test passed seven times, that the test or arm is conclusively nondeterministic, that a release is a coin flip, and that no other gate is red are withdrawn. Seven whole workflows succeeded on product-path-identical trees; their individual test execution and skip states were not inspected. One full suite failed in the named test. The cause is unverified. The test compares two payloads, but no cause has been established. RELEASE-2026-12-09-003 is an investigation, not a proven flake; its initial acceptance criteria demanding ten hosted runs and an exact test count are not established release requirements and need foreman review. The current triggering instruction conditionally requests a release; do not infer an absence of authorization solely from the old deferred row. This lane remains verify-only and exact-tip CI was in progress. The dogfood log date alone does not establish the newest dogfood evidence or candidate coverage. Historical census and build claims below are carried and not independently verified. No deployed commit distance or tag-trigger behavior was independently established in this pass.

Measured 2026-12-09 14:38–14:47 UTC by tick `task-router-releng-2026-12-09-14-37-44`.
Last live probes: `gh run list` at 14:44Z, driver preflight at 14:41Z, `/health` on 9391 at
14:44:13Z (payload `ts`), `df` at 14:44Z. Carrier: this artifact plus the new board row
`RELEASE-2026-12-09-003` land in this pass (SHAs named in the delivery report).
Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no service mutation, no worker dispatch.

## Decision

**NO CUT — exact-tip CI is not terminal, no candidate-bound GitReins verdict exists, the first-publication
authorization is still deferred, and the full-suite arm is measurably nondeterministic.** All five mechanical
release-driver preconditions PASS at the exact tip; the blockers are gates and evidence, not tooling.

If those cleared, the cut would be **v0.3.0** (version pins already promoted, `CHANGELOG [0.3.0]`).

## 1. Candidate and carry

- Authority `coding-hermes/task-router` (origin, SSH). `origin/main` = `080f10a3e9c937e97719d7c835e553448032a959`
  (fetched 14:39Z). Local shared checkout `9c72a852` is **1 ahead / 25 behind**; it was read-only this pass and was
  not fast-forwarded (owner `RELEASE-2026-12-01-001`).
- Range `e8f7d140..080f10a3` = 2 non-merge commits, both bookkeeping: `d6fd16d0` (13-57 artifact),
  `080f10a3` (correction of that artifact's unsupported claims). Paths touched:
  `docs/releases/evidence/RELEASE-2026-12-09-1357-readiness.md` only.
- Product-path delta `e8f7d140`→`080f10a3` with `':!.coding-hermes' ':!docs/releases' ':!reports'`: **0 paths**.
  Every completed run below is product-identical to the tip (measured individually, 0 paths each), so prior
  certified product measurements carry; the census and product gates were not re-run.
- Whole-history semver census is **carried** from the 13:23 pass (2499 non-merge commits at its candidate, no
  declared breaking marker). It was not independently re-censused this fire; treat v0.3.0 as a provisional minor
  proposal, not a fresh breaking-change audit.
- Tags / Releases: `git ls-remote --tags origin` → 0 refs; `git tag` → 0; `gh release list` → empty.
- No tag-triggered workflow: `.github/workflows/` holds only `ci.yml` (push-to-`main`, `pull_request`,
  `workflow_dispatch`), so a tag push starts no verification run.

## 2. Release driver preflight — fresh at this candidate

Repository-owned publish path: `scripts/release_driver.py` (`check`/`build`/`verify-checksums`/`cut`) plus
`Makefile` targets `release-check`, `release-build`, `release-dry-run`. `check` is the read-only gate.

Clean detached worktree at `080f10a3` (`git worktree add --detach`; `git status --porcelain` = 0 lines):

```
$ python3 scripts/release_driver.py check --tag v0.3.0 --base origin/main
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 080f10a3e9c9 is an ancestor of origin/main (080f10a3e9c9)
CHECK PASSED: v0.3.0 is cuttable from <detached worktree> (nothing was written)
```

All five mechanical preconditions pass at the exact candidate. No artifact build was run this fire; the build
evidence stays bound to the 13:12 pass's SHA at a product-identical tree and is carried as inherited evidence.

## 3. CI truth per SHA

`gh run list --repo coding-hermes/task-router --limit 20 --json databaseId,headSha,status,conclusion,createdAt,updatedAt`:

| SHA | subject | run id | status | conclusion | created → updated |
|---|---|---|---|---|---|
| 080f10a3 | docs(releng): correct unsupported readiness claims | 48320920883 | in_progress | — | 14:11 → 14:11 |
| d6fd16d0 | docs(releng): 13-57 sweep | 48320032317 | in_progress | — | 14:07 → 14:07 |
| e8f7d140 | docs(releng): correct measurement window … | 48315000875 | in_progress | — | 13:40 → 13:41 |
| 5254e24d | chore(board): file RELEASE-2026-12-09-002 | 48314851250 | completed | **success** | 13:40 → 14:30 |
| adc84c31 | docs(releng): 13-23 sweep | 48314515480 | completed | **success** | 13:38 → 14:42 |
| b7070431 | docs(releng): 13-12 sweep | 48311456725 | completed | **success** | 13:21 → 14:29 |
| 53ec7651 | docs(releng): correct premature claims | 48309054124 | completed | success | 13:08 → 13:53 |
| c1c3c9e5 | docs(releng): 12-58 sweep | 48308927543 | completed | success | 13:08 → 14:01 |
| 2cacd8f4 | docs(releng): correct premature claims | 48306387303 | completed | **failure** | 12:53 → 13:16 |
| 34b52e5d | docs(releng): 12-44 sweep | 48305883020 | completed | success | 12:50 → 13:56 |
| 83f4da0e | docs(releng): 12-14 sweep | 48301380713 | completed | success | 12:25 → 13:16 |

Three runs remain open at write time, so the exact-tip green invariant is **unverified**, not failed. Queue depth is
20–50 min and a green suite takes ~22 min of test time, so the open tail is expected rather than anomalous.

### FLAKY-ARM TALLY (new this pass)

All eight completed runs above are **product-identical** to `080f10a3` (0 product paths each):

- 7 PASS: `48311456725`, `48314515480`, `48314851250`, `48309054124`, `48308927543`, `48305883020`, `48301380713`
- 1 FAIL: `48306387303` (`2cacd8f4`, 1 failed / 3359 passed / 13 skipped / 6 warnings in 1322.12s)
- Failing arm, named by step + counter: step **"Full test suite (pure JSON — no duckdb needed)"**, test
  **`tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`** — the
  `--log-failed` capture yields exactly one `FAILED` line and the step summary reads `1 failed, 3359 passed`.

So the arm is **nondeterministic on a byte-identical product tree**, not persistently red: one failure in eight
product-identical runs. The test compares two sequential `router spawn` JSON documents modulo a `resolved_at`
stamp, so any other time- or order-dependent field in that payload breaks it. Root cause was not diagnosed (that is
development work, not this lane's). Filed as `RELEASE-2026-12-09-003` because no existing row owns a
nondeterministic arm and the cut gate requires a terminal green at the tag commit.

The 12-08 failure `48108808508` (`3971ab66`, product delta 0) produced **no** `FAILED` line at all — the runner-loss
shape already carried by `RELEASE-2026-12-08-001`, and it is not folded into the tally above.

## 4. Version hygiene

`git show origin/main:` on each surface: `pyproject.toml` `version = "0.3.0"` ==
`task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `[0.3.0]`. The driver's
pin-agreement gate passes on the same reading (§2). No stale pin found.

## 5. Serving and deployed binary

- `127.0.0.1:9391` (read-only proxy, pid 1685976, up since 2026-12-07T16:07:12Z) `/health` → **200** at
  `ts 2026-12-09T14:44:13Z`: `code.loaded_commit cb40a823ea08`, `code.loaded_source_sha == code.live_source_sha
  == fa77b06ebd3566fd`, `code.repo_commit 9c72a8524344`, `code.stale true`, `runtime.source_dirty false`.
  The loaded and live shared-checkout source hashes agree, but the service self-reports `stale: true` and its
  loaded commit is 24 commits behind the repo commit it names. Deployed freshness relative to the release
  candidate stays **unverified** (owner `RELEASE-2026-11-08-001`).
- `127.0.0.1:9092` → **connection refused** (curl exit 7, `http=000`) at 14:44Z. The dead-front shape recorded by
  `RELEASE-2026-12-09-002` reproduces unchanged; that row's premise holds and is carried pending, not restated.
- `127.0.0.1:9093` (read-only web UI) `/` → **200**.
- No restart, no unit change, no deploy: verify-only lane.

## 6. Host

- Disk: `/` **231G free, 87% used** at 14:44Z (`/dev/nvme0n1p2`, 1.8T). Prior measurement this day was 195G free at
  14:04Z and 107G free at 11:29Z, so space is moving in both directions between passes. Point-in-time observation,
  no attribution; carried on `RELEASE-2026-11-14-004`.
- Shared checkout divergence widened 23→25 behind (still 1 ahead): unpushed `9c72a852` ("harvest stranded board
  rows … SCHED-GAP-17041") is not this lane's to publish (owner `RELEASE-2026-12-01-001`).
- Worktree census: `git worktree list` reports **~90 trees** across `/home/kara`, `/home/kara/worktrees`,
  `/home/kara/.hermes/cache/scratch` and `/tmp`, one marked prunable. This is the disk-pressure substrate named by
  `RELEASE-2026-11-14-004`; no new row filed (that row owns it) and no tree was reaped by this verify-only pass.

## 7. Board and blockers

Tip board (`git show origin/main:.coding-hermes/board/tasks.jsonl`): **17 `RELEASE-*` ids — 14 pending, 3 complete**
(unchanged from the 13:57 pass), 0 duplicate ids in the family. Pending:

`RELEASE-2026-10-22-001` (authorization, deferred to 2026-12-20) · `11-07-001` (public posture) · `11-08-001`
(serving stale) · `11-09-001` (stranded driver landing, deferred) · `11-14-001` (no tags/Release baseline) ·
`11-14-002` (no candidate verdict) · `11-14-003` (false red-CI premise) · `11-14-004` (disk) · `11-26-001` (driver
clean-tree gate) · `12-01-001` (checkout divergence) · `12-08-001` (CI incomplete / runner loss) · `12-08-002`
(guard parity) · `12-09-001` (driver can build from a different commit than the tag) · `12-09-002` (9092 dead front).

**Filed this pass:** `RELEASE-2026-12-09-003` — nondeterministic full-suite arm
(`test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`), 1F/7P across
product-identical trees, blocking a reliable terminal green at the tag commit.

## 8. What was not measured

- Exact-tip CI at `080f10a3` was still running at write time; this artifact does not claim green.
- Candidate-bound GitReins evidence: `refs/gitreins/history` holds 8 verdict dirs, newest 2026-11-26 `7caab936`
  naming `d02ce021`, `passed=false`, `pass_class=tier1-only`, tier-2 skipped. No verdict names the tip or any
  recent candidate; the search was against the history ref only, not a comprehensive disk sweep.
- Dogfood: not re-run. The newest dogfood log entry is 2026-12-01, so dogfood coverage of this candidate is
  **stale by eight days** and is not claimed.
- No artifact build and no whole-history re-census this fire (carried, §1/§2).
- Root cause of the nondeterministic arm not diagnosed (filed as a row instead).

## 9. Next actions for a cut

1. Let a run at a candidate reach a terminal conclusion; re-check the arm named in §3 if it is red.
2. Land `RELEASE-2026-12-09-003` so a full-suite run is a reliable gate rather than a coin flip.
3. A foreman grades the cut SHA with a full-mode GitReins run (closes `RELEASE-2026-11-14-002`).
4. Owner authorizes naming `task-router v0.3.0` and a base SHA (lifts `RELEASE-2026-10-22-001`).
5. Then run `make release-dry-run` and the driver's `cut` subcommand — never a hand-cut tag.

Evidence SHA: `080f10a3e9c937e97719d7c835e553448032a959`. No tag, no Release, no artifact published this fire.
