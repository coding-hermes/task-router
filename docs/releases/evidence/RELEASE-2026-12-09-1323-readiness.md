# Task-router release readiness — 2026-12-09 13:23 tick

Measured 2026-12-09 13:23–13:38 UTC by tick `task-router-releng-2026-12-09-13-23-36`.
Measurement window ends with the artifact's own write; the last live probes were 9391 `/health` at 13:37:19Z and the 9092 refusals at 13:33Z.
Carrier note: this artifact is commit `adc84c3142e89438ab5cca6f6cadd5755b6ecb99` and its board carrier is `5254e24d7e90b9a25b342345670768263b3fba21`; both spawned their own CI runs over the same product tree (0 product-path delta from `b7070431`), so their results are bookkeeping-carrier CI, not candidate CI.
Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no service mutation, no worker dispatch this fire.

## Decision

**NO CUT — the same three gates that held the 13:12 pass still hold; one new serving finding filed.**

1. **Exact-tip CI not terminal.** Origin tip `b7070431` run `48311456725` is `in_progress` (started 2026-12-09T13:21:54Z). The three runs ahead of it (12:50, 13:08, 13:08) are also `in_progress`; a green run on this repo takes ~51 min (run `48301380713`, the last success). No cut binds to an unfinished run.
2. **No candidate-bound GitReins verdict.** `git grep -c` over `refs/gitreins/history` returns zero hits for `b7070431`, `53ec7651` and the prior green `83f4da0e`. The newest local verdict (`7caab936`) grades `d02ce021`. `RELEASE-2026-11-14-002` remains open.
3. **Owner authorization for first publication remains pending.** `RELEASE-2026-10-22-001` is `pending`, `deferred: true` until 2026-12-20. No version+baseline-named authorization exists.

If these cleared, the cut would be **v0.3.0** (minor; pins already promoted).

## 1. Candidate and what carries

- Authority: `coding-hermes/task-router` (git remote `origin`, SSH), `origin/main` = `b70704313e99735281a678c037d5160c2323c915` (fetched live at 13:37Z). Local shared checkout `9c72a852` is 1 ahead / 20 behind — read only, never used for measurement and never fast-forwarded.
- Product-path delta `83f4da0e` → `b7070431` with `':!.coding-hermes' ':!docs/releases' ':!reports'`: **zero paths**. The only movement since the last green run is releng evidence artifacts and board rows. Product tree byte-identical to the green run `48301380713`.
- Version surface at candidate (read from `git show origin/main:`): `pyproject.toml` 0.3.0 == `task_router/__init__.py` `__version__` 0.3.0 == newest `CHANGELOG.md` heading `[0.3.0]`.
- Tags / Releases: `git ls-remote --tags origin` → 0 tags; `gh release list` → 0 releases.
- Whole-history semver census carried unchanged from the prior pass (product tree unchanged, so no re-census is due this fire): 2499 non-merge commits, no `BREAKING CHANGE` footer and no `!` subject in release scope. Minor stands; proposal `v0.3.0`.

## 2. Release driver preflight (fresh, at candidate)

Repository-owned publish path: `scripts/release_driver.py` (check / build / verify-checksums / cut) plus `Makefile` targets `release-check`, `release-build`, `release-dry-run`. No tag-triggered workflow; `.github/workflows/` `ci.yml` fires on push-to-main, pull_request and workflow_dispatch only.

Probe from a clean detached worktree at `b7070431`:

```
$ python3 scripts/release_driver.py check --tag v0.3.0 --base origin/main
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base b70704313e99 is an ancestor of origin/main (b70704313e99)
CHECK PASSED: v0.3.0 is cuttable from <detached worktree> (nothing was written)
```

`check` is the read-only gate: all five mechanical preconditions pass at the candidate. No build was re-run this fire (the 13:12 pass built sdist + wheel + SHA256SUMS successfully under system python at a product-identical tree); the build output is NOT reproduced here and remains bound to that pass's SHA.

## 3. CI truth per SHA

`gh api repos/coding-hermes/task-router/commits/<sha>/check-runs` and `gh run list --json headSha`:

| SHA | subject | run id | status | conclusion |
|---|---|---|---|---|
| b7070431 | docs(releng): 13:12 sweep | 48311456725 | in_progress | — |
| 53ec7651 | docs(releng): correct premature readiness claims | 48309054124 | in_progress | — |
| c1c3c9e5 | docs(releng): 12-09 12-58 sweep | 48308927543 | in_progress | — |
| 2cacd8f4 | docs(releng): correct premature claims | 48306387303 | completed | **failure** |
| 34b52e5d | docs(releng): 12-09 12-44 sweep | 48305883020 | in_progress | — |
| 83f4da0e | docs(releng): 12-09 12-14 sweep | 48301380713 | completed | success |

Four runs are executing concurrently with no concurrency group, which is why 12:50 and 13:08 runs are still open after 45 / 29 minutes.

### Red at 2cacd8f4 — classified FLAKY, tallied, not a product finding

Failing step: `Full test suite (pure JSON — no duckdb needed)`; summary line `1 failed, 3359 passed, 13 skipped, 6 warnings in 1322.12s`. Failing arm: `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`.

Product-path diff `34b52e5d..2cacd8f4` = 0 paths, so the arm is being exercised against an identical product tree in both directions:

- `34b52e5d` — same step, `success`
- `2cacd8f4` — same step, `failure` (arm above)
- `53ec7651` — same step, `success` (step completed; job still on guard step)
- local rerun at the candidate tree, module scope: `44 passed in 100.88s` (`tests/test_execution_decision.py` via the shared checkout's venv).

Tally on this arm across product-identical trees: **1 failure / 3 passes**. Escalation-grade is 7+. Reported as a flaky arm; no row filed, no worker dispatched. The only failure in the last 20 runs is this one.

## 4. Serving and deployed binary

- `127.0.0.1:9391` (read-only proxy, pid 1685976, `router_server.py --mode read-only --port 9391`, up since 2026-12-07T16:07:12Z) answers `/health`: `commit cb40a823ea08`, `stale: true`, `loaded_source_sha fa77b06ebd3566fd` == `live_source_sha fa77b06ebd3566fd`, `repo_commit 9c72a8524344`, measured 2026-12-09T13:37:19Z. Product-path delta between the loaded source and `origin/main` is zero → **flag-only stale** (the flag compares against the shared checkout's HEAD, which is 20 commits behind the authority tip).
- `100.97.236.14:9092` / `127.0.0.1:9092` — **DEAD FRONT (new finding)**. The tailnet socat front (`task-router-api-tailnet.service`, pid 4104334) accepts the connection and returns an empty reply; its journal records `connect(127.0.0.1:9092) Connection refused` on every attempt at 13:27–13:33Z, and nothing binds `127.0.0.1:9092`. The backend unit `task-router-server.service` ("Task Router HTTP API (read-only, 127.0.0.1:9092)") is `inactive (dead)` since 2026-12-07 03:31:41 -05 (08:31:41Z), last exit `status=0/SUCCESS` after 4d13h with memory peak 6.3G. A fleet agent had already logged `curl: (7) Failed to connect to 127.0.0.1 port 9092` at 2026-12-09T08:04:47Z.
  **Correction:** the 13:12 artifact's `":9092 /health: commit cb40a823ea08 ... measured 13:18:22Z"` describes the **9391** proxy payload; 9092 has refused connections for two days. Filed as `RELEASE-2026-12-09-002` (P1, bug) this fire.
- No restart, no unit change: verify-only lane.

## 5. Board and blockers

14 pending `RELEASE-*` rows at the tip board (13 carried + the new `RELEASE-2026-12-09-002`):

RELEASE-2026-10-22-001 (authorization, deferred to 2026-12-20) · 11-07-001 (public posture) · 11-08-001 (serving stale) · 11-09-001 (stranded driver landing, deferred) · 11-14-001 (baseline/no tags) · 11-14-002 (no candidate verdict) · 11-14-003 (false red-CI premise) · 11-14-004 (disk) · 11-26-001 (driver clean-tree gate) · 12-01-001 (checkout divergence) · 12-08-001 (CI incomplete) · 12-08-002 (guard parity) · 12-09-001 (build from a different commit) · **12-09-002 (new: 9092 dead front)**.

No duplicate row filed for the flaky arm or for the carried blockers.

## 6. What was not measured

- Exact-tip CI at `b7070431` was still running at write time; this artifact does not claim green.
- No candidate-bound GitReins verdict (35–60 min graded run; deliberately not manufactured by a releng tick).
- Dogfood battery not re-run (carried; product tree unchanged).
- The `2cacd8f4` red's root cause inside the arm is not diagnosed — only its non-reproducibility is measured.

## 7. Next actions for a cut

1. Let run `48311456725` reach a terminal conclusion at `b7070431`; if red and the failing arm is this same flake, re-run the job and record the arm tally rather than opening a product finding.
2. A foreman grades the cut SHA with a full-mode GitReins run (closes `RELEASE-2026-11-14-002`).
3. Owner posts an explicit authorization naming `task-router v0.3.0` and a base SHA (lifts `RELEASE-2026-10-22-001`).
4. Then run the repository's dry-run target and the driver's cut subcommand through the driver, never by hand.

Evidence SHA: `b70704313e99735281a678c037d5160c2323c915`. No tag, no Release, no artifact published this fire.
