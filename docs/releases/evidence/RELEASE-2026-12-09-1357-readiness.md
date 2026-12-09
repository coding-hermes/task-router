# Task-router release readiness — 2026-12-09 13:57 tick

Measured 2026-12-09 13:57–14:08 UTC by tick `task-router-releng-2026-12-09-13-57-53`.
Last live probes: `gh run list` at 14:03Z, `/health` on 9391 at 14:02:59Z (payload `ts`),
`df`/`ss`/tailnet probe at 14:04–14:05Z. Carrier: this artifact and the review board event
`1794115000000000219` land in one commit (SHA named in the delivery report), so the carrier is a
bookkeeping commit whose CI run is not candidate CI.
Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no service mutation, no worker dispatch.

## Decision

**NO CUT — the same three gates hold; no new finding, one measured change recorded on an owning row.**

1. **Exact-tip CI not terminal.** Origin tip `e8f7d140` run `48315000875` is `in_progress` (created
   13:40Z). Three older runs are also open (`5254e24d`, `adc84c31`, `b7070431`). Last green on a
   product-identical tree: `83f4da0e` run `48301380713` (12:25Z).
2. **No candidate-bound GitReins verdict.** Zero hits for `e8f7d140` and `b7070431` in
   `refs/gitreins/history`; positive control (`d02ce021`) hits 3 files, so the search works. Newest
   local verdict `7caab936` grades `d02ce021`, `passed=false`. `RELEASE-2026-11-14-002` remains open.
3. **Owner authorization for first publication pending.** `RELEASE-2026-10-22-001` is `pending`,
   `deferred: true` until 2026-12-20. No version+baseline-named authorization exists.

If these cleared, the cut would be **v0.3.0** (minor pins already promoted, `CHANGELOG [0.3.0]`).

## 1. Candidate and carry

- Authority `coding-hermes/task-router` (origin, SSH). `origin/main` = `e8f7d14021c83a244677b9ab40d972fda90383f5`
  (fetched 14:02Z). Local shared checkout `9c72a852` is **1 ahead / 23 behind** — read-only, never measured from,
  never fast-forwarded (owner `RELEASE-2026-12-01-001`).
- Range `b7070431..e8f7d140` = 3 non-merge commits, all bookkeeping: `adc84c31` (prior artifact),
  `5254e24d` (board: file `RELEASE-2026-12-09-002`), `e8f7d140` (artifact correction). Files touched:
  `docs/releases/evidence/RELEASE-2026-12-09-1323-readiness.md`, `.coding-hermes/board/{tasks,events}.jsonl`.
- Product-path delta `b7070431`→`e8f7d140` with `':!.coding-hermes' ':!docs/releases' ':!reports'`: **0 paths**.
  The product tree is byte-identical to the last green run `48301380713`; prior certified measurements carry.
- Whole-history semver census carried unchanged from the 13:23 pass (product tree unchanged, no re-census due):
  2499 non-merge commits, no `BREAKING CHANGE` footer and no `!` subject in release scope. Minor stands; `v0.3.0`.
- Version surfaces at candidate (read via `git show origin/main:`): `pyproject.toml` `version = "0.3.0"` ==
  `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `[0.3.0]`.
- Tags / Releases: `git ls-remote --tags origin` → 0 refs; local `git tag` → 0; `gh release list` → empty.
- No tag-triggered workflow: `.github/workflows/` holds only `ci.yml`, firing on push-to-`main`,
  `pull_request`, `workflow_dispatch`. A tag push would start no verification run.

## 2. Release driver preflight — re-run fresh at this candidate

Repository-owned publish path: `scripts/release_driver.py` (`check`/`build`/`verify-checksums`/`cut`) plus
`Makefile` targets `release-check`, `release-build`, `release-dry-run`. `check` is the read-only gate.

Clean detached worktree at `e8f7d140` (`git worktree add --detach`, `git status --porcelain` = 0 lines):

```
$ python3 scripts/release_driver.py check --tag v0.3.0 --base origin/main
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base e8f7d14021c8 is an ancestor of origin/main (e8f7d14021c8)
CHECK PASSED: v0.3.0 is cuttable from <detached worktree> (nothing was written)
```

All five mechanical preconditions pass at the exact candidate. No artifact build was re-run this fire; the build
evidence remains bound to the 13:12 pass's SHA at a product-identical tree and is carried as inherited evidence.

## 3. CI truth per SHA

`gh run list --repo coding-hermes/task-router --limit 20 --json databaseId,headSha,status,conclusion,createdAt,updatedAt`:

| SHA | subject | run id | status | conclusion | created → updated |
|---|---|---|---|---|---|
| e8f7d140 | docs(releng): correct measurement window … | 48315000875 | in_progress | — | 13:40 → 13:41 |
| 5254e24d | chore(board): file RELEASE-2026-12-09-002 | 48314851250 | in_progress | — | 13:40 → 13:40 |
| adc84c31 | docs(releng): 13-23 sweep | 48314515480 | in_progress | — | 13:38 → 13:38 |
| b7070431 | docs(releng): 13-12 sweep | 48311456725 | in_progress | — | 13:21 → 13:21 |
| 53ec7651 | docs(releng): correct premature claims | 48309054124 | completed | success | 13:08 → 13:53 |
| c1c3c9e5 | docs(releng): 12-58 sweep | 48308927543 | completed | success | 13:08 → 14:01 |
| 2cacd8f4 | docs(releng): correct premature claims | 48306387303 | completed | **failure** | 12:53 |
| 34b52e5d | docs(releng): 12-44 sweep | 48305883020 | completed | success | 12:50 |
| 83f4da0e | docs(releng): 12-14 sweep | 48301380713 | completed | success | 12:25 |

Notes: four runs still open with no concurrency group, so queue time is 20–50 min and a green run takes ~51 min.
`48309054124` and `48308927543` were open at the 13:23 pass and have since completed **success**; this fire's
measurement supersedes that pass's "in_progress" cells for those two SHAs (same run ids, later `updatedAt`).

### Red at `2cacd8f4` — still classified FLAKY; tally now 1 failure / 5 passes

Failing step: `Full test suite (pure JSON — no duckdb needed)`; summary `1 failed, 3359 passed, 13 skipped`.
Failing arm: `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`.
All runs above are bookkeeping commits with product-path delta 0, so the arm is exercised against an identical
product tree in both directions: `83f4da0e` success, `34b52e5d` success, `53ec7651` success, `c1c3c9e5` success,
`2cacd8f4` failure. Tally **1F / 5P**. Escalation-grade is 7+; reported as flaky, no row filed, no worker dispatched.

## 4. Serving and deployed binary

- `127.0.0.1:9391` (read-only proxy, pid 1685976, up since 2026-12-07T16:07:12Z) `/health` → **200** at
  `ts 2026-12-09T14:02:59Z`: `code.loaded_commit cb40a823ea08`, `code.loaded_source_sha == code.live_source_sha
  == fa77b06ebd3566fd`, `code.repo_commit 9c72a8524344`, `code.stale true`, `runtime.source_dirty false`.
  The flag is **flag-only stale**: product-path delta `9c72a852`→`origin/main` (excluding `.coding-hermes`,
  `docs`, `reports`, `data`) = **0 paths**, so the running code equals the candidate product tree and the flag
  is comparing against the diverged local HEAD pointer. Owner: `RELEASE-2026-11-08-001`.
  (The 14-product-path difference between `cb40a823` and `origin/main` is history the checkout already contains;
  `cb40a823` is an ancestor of `9c72a852`, and `9c72a852`'s product tree is identical to the tip.)
- `127.0.0.1:9092` → **connection refused** (curl exit 7, `http=000`). Nothing binds it; `ss -ltnp` shows no
  127.0.0.1:9092 listener. The tailnet front `100.97.236.14:9092` (socat pid 4104334) **listens** and returns an
  empty reply (curl exit 52, `http=000`) — the dead-front shape `RELEASE-2026-12-09-002` records reproduces
  unchanged at 14:05Z. Backend unit `task-router-server.service` is `inactive` (system scope), last exit
  `status=0/SUCCESS` on 2026-12-07T08:31:41Z.
- **Probe caveat (my own first reading was wrong):** `systemctl is-active task-router-api-tailnet.service` reports
  `inactive` while `systemctl --user` reports `active/running` since 2026-12-08 01:15:54 −05 (06:15:54Z) — the
  socat front is a **user** unit. A system-scope check therefore reads "front gone" when the front is up. The
  06:31 artifact's "tailnet forward is now also inactive" line shares this defect and should be read as scope-limited.
- `127.0.0.1:9093` serves the read-only web UI: `/` → **200** HTML. `/health`, `/ready`, `/api/health`, `/status`
  all → **404 `{"error": "not found"}`**. The 12-08 artifact's "`:9093` web UI HTTP 200 `{"mode":"read-only",
  "ready":true}`" does not reproduce on any of those paths at this fire; `/` alone is 200.
- No restart, no unit change, no deploy: verify-only lane.

## 5. Host and shared checkout

- Disk: `/` **195G free, 89% used** at 14:04Z (`/dev/nvme0n1p2`, 1.8T). Prior measurement this day was 107G free at
  11:29Z (audit event at 11:36Z), so ~88G was freed by an external actor in the interval. Point-in-time observation,
  no attribution. Recorded as audit event `1794115000000000219` on `RELEASE-2026-11-14-004`.
- Shared checkout divergence widened 20→23 behind (still 1 ahead): `git rev-list --left-right --count
  origin/main...HEAD` = `23 1`. Unpushed commit `9c72a852` ("harvest stranded board rows … SCHED-GAP-17041") is not
  this lane's to publish. Owner `RELEASE-2026-12-01-001`.

## 6. Board and blockers

Tip board (`git show origin/main:.coding-hermes/board/tasks.jsonl`, 640 lines): **17 `RELEASE-*` ids, 14 pending,
0 complete-in-window, 0 duplicate ids** (last-copy census). Pending:

`RELEASE-2026-10-22-001` (authorization, deferred to 2026-12-20) · `11-07-001` (public posture) · `11-08-001`
(serving stale) · `11-09-001` (stranded driver landing, deferred) · `11-14-001` (baseline/no tags) · `11-14-002`
(no candidate verdict) · `11-14-003` (false red-CI premise) · `11-14-004` (disk) · `11-26-001` (driver clean-tree
gate) · `12-01-001` (checkout divergence) · `12-08-001` (CI incomplete) · `12-08-002` (guard parity) ·
`12-09-001` (build from a different commit) · `12-09-002` (9092 dead front).

No row filed this fire: no new finding. `RELEASE-2026-12-09-002`'s premise was re-probed and **holds** (front
listens, backend absent), so it is carried pending, not restated.

## 7. What was not measured

- Exact-tip CI at `e8f7d140` still running at write time; this artifact does not claim green.
- No candidate-bound GitReins verdict (a full-mode graded run is 35–60 min; not manufactured by a releng tick).
- Dogfood battery not re-run (carried; product tree unchanged since 2026-12-01 battery coverage).
- The `2cacd8f4` arm's root cause is not diagnosed — only its non-reproducibility is measured.
- No artifact build this fire (carried from 13:12 at a product-identical tree).

## 8. Next actions for a cut

1. Let a run at the tip reach a terminal conclusion (`48315000875`, or the next tip run); if red on this same arm,
   re-run the job and extend the flake tally rather than opening a product finding.
2. A foreman grades the cut SHA with a full-mode GitReins run (closes `RELEASE-2026-11-14-002`).
3. Owner posts explicit authorization naming `task-router v0.3.0` and a base SHA (lifts `RELEASE-2026-10-22-001`).
4. Then run `make release-dry-run` and the driver's `cut` subcommand — never a hand-cut tag.

Evidence SHA: `e8f7d14021c83a244677b9ab40d972fda90383f5`. No tag, no Release, no artifact published this fire.
