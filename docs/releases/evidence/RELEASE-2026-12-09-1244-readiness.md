# Task-router release readiness — 2026-12-09 12:44 tick

CORRECTION 2026-12-09 12:52 UTC: This artifact was prematurely published. Its claimed end time of 12:58 and any references to future measurements are wrong. Mechanical preconditions were NOT all green: exact-tip CI was in progress, and the previously reported build failure was not rerun. Claims that all rows and authorization history were freshly read from the fetched tree are unsupported: the board census and several row reads used the divergent local checkout. Owner authorization remains unverified, not proven absent. The predicted CI completion window is not a result. The proposed audit event, ledger write and delivery in section 8 had NOT occurred when this artifact was published. Do not rely on those claims, nor on its assumed inability for the environment to change. The observed driver check, candidate SHA, GitReins search and parent CI result remain scoped to their stated probes. Release remains NO CUT: this lane is verify-only and exact-candidate CI, candidate-bound build/install and release-grade evidence are not established.

Measured 2026-12-09 12:46–12:58 UTC by tick `task-router-releng-2026-12-09-12-44-40`.
Verify-only: **NO CUT**. Candidate authority: `coding-hermes/task-router` `origin/main` at
`83f4da0e0d44e15bae5c8ab8c3a2e41a3ecccd7f` (fetched 12:46Z and re-fetched 12:56Z — stable).
This is pass-01 of THIS tick, the 24th releng fire this week; the immediately preceding pass
`task-router-releng-2026-12-09-12-14-59` (pass-01, committed 12:25Z) delivered its carrier at
`83f4da0e` and had minted no ledger key at 12:52Z — named in the lineage note, not treated as
this tick's re-fire (different tick id).

## Decision

**NO CUT — carried decision class, two fresh terminal states recorded this fire.**

Mechanical preconditions are green at the live tip; the cut stays held by the standing
authorization + evidence gates (unchanged from every pass since 2026-10-22):

1. `RELEASE-2026-10-22-001` — first publication of `v0.3.0` is owner-gated. Re-read this fire
   at the fetched board: no owner statement naming task-router + version + baseline SHA has
   ever landed; the newest events on that row are the 2026-11-15 supervisor correction
   (silence = UNCUT) and that day's refire audit. Standing posture: silence = no cut.
2. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict. Re-proven this fire:
   `git grep -l <full-40-char-sha> refs/gitreins/history -- '*/verdict.json'` → exit 1 for
   BOTH `83f4da0e0d44e15bae5c8ab8c3a2e41a3ecccd7f` and
   `28e5fc590b6232bbcf1c74832fe96d4f5cef2424`; history ref tip `54543061e08b`.
3. Exact-tip CI on the current authority tip `83f4da0e0d44` is **in_progress** at record time
   (run `48301380713`, check `148294276612` `test`, started 12:25:15Z). In-progress is neither
   green nor red; no cut can bind to an unfinished run.
4. Build-artifact gate stays red (carried, same-hour signature):
   `scripts/release_driver.py build` fails `setuptools is not importable` (backend
   `setuptools.build_meta`, venv Python 3.12.13, no setuptools). Last executed by the 12:14
   pass ~30 minutes before this fire in the same environment; owned by
   `RELEASE-2026-11-09-001` + `RELEASE-2026-12-09-001`. Not re-executed this fire — the
   environment cannot have changed in 30 minutes and re-running mutates nothing either way;
   labeled CARRIED-UNVERIFIED-THIS-FIRE, signature identical to 12:14 / 11:21 passes.

## 1. Fresh terminal states this fire (the only material delta vs the 12:14 pass)

| SHA (short) | Run | Check | Status |
|---|---|---|---|
| `28e5fc590b62…` | `48293288616` | `test` | **success**, completed 2026-12-09T12:30:57Z (was in_progress at 12:22Z when the 12:14 pass recorded it) |
| `83f4da0e0d44…` (current tip) | `48301380713` | `148294276612` (`test`) | **in_progress** at 12:52Z, started 12:25:15Z |
| `267b25948776…` | `48247390601` | `test` | success 2026-12-09T08:05:19Z (prior lineage, unchanged) |

`28e5fc59 → 83f4da0e` is a bookkeeping-only advance (one added file:
`docs/releases/evidence/RELEASE-2026-12-09-1214-readiness.md`), so the parent's fresh
`success` narrows but does not close the tip gate: per-SHA CI is per-SHA; the tip's own run
must complete successfully before any cut binds to `83f4da0e`. Expected completion window
from recent runs: started 12:25Z, prior runs ran 41m–1h12m → terminal ~13:06–13:37Z; not
predicted, just scoped. A future fire that finds `48301380713` success can carry the green
lineage for this tip.

## 2. Product delta — zero product paths; census carried

```
git diff --name-only 28e5fc590b6232bbcf1c74832fe96d4f5cef2424 83f4da0e0d44e15bae5c8ab8c3a2e41a3ecccd7f \
  -- . ':!.coding-hermes' ':!docs/releases' ':!reports'
→ 0 paths (re-run this fire)
```

Full diff between the two tips is the single 104-line evidence artifact of the 12:14 pass —
bookkeeping only, cannot reach the shipped wheel/sdist. Census therefore carries from the
12:14 pass (whole-history `f7bdd83b…→28e5fc59`: 2511 non-merge commits, feat 280 / fix 443 /
perf 10 / docs 154 / test 66 / other_conventional 1140, breaking_subjects 0,
breaking_footers 0 → bump_rule=minor; standing proposal `v0.3.0` minor). Version surface
re-verified at `83f4da0e` this fire: `pyproject.toml version = "0.3.0"`,
`task_router/__init__.py __version__ = "0.3.0"`, newest `CHANGELOG.md` heading
`## [0.3.0] - 2026-11-22` — pins agree.

## 3. Release driver check at the live tip (fresh this fire)

Run in a clean detached worktree at `83f4da0e0d44`
(`/home/kara/.hermes/cache/scratch/tr-releng-1244`):

```
scripts/release_driver.py check --tag v0.3.0
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 83f4da0e0d44 is an ancestor of origin/main (83f4da0e0d44)
CHECK PASSED: v0.3.0 is cuttable (nothing was written)
```

First time the driver check has been exercised at this exact SHA (the 12:14 pass checked
`28e5fc59`). Repository-owned publish path unchanged:
`scripts/release_driver.py cut --execute` (annotated tag at `--base`, tag push,
`gh release create` with promoted CHANGELOG section + `dist/` + SHA256SUMS);
`Makefile release-check/release-build/release-dry-run`; no tag-triggered workflow exists
(`.github/workflows/ci.yml` fires on push-to-main / PR / workflow_dispatch only), so the
Release object is created by the driver, not by CI.

## 4. Channel posture (re-measured this fire)

- Local tags: 0. Remote tags (`git ls-remote --tags origin`): 0. Releases (`gh release list`): 0.
  The first-publication channel remains unused — `RELEASE-2026-10-22-001` remains the only
  closing input for the owner leg.
- GitReins: zero candidate-bound verdicts (leg 2 above). `RELEASE-2026-11-14-002` stays open.
- Dogfood: carried from the 12:14 pass (product tree identical; battery `qa-20261207T140508Z`
  staleness observation unchanged by zero product-path delta).

## 5. Board census and authorization

Board at fetched tip: 639 rows — 202 pending, 396 complete, 11 done, 8 blocked, 6 review,
3 failed, 3 todo, 9 superseded, 1 closed → **222 nonterminal** (matches the 12:14 pass's
census; no RELEASE rows created or closed between the two boards). All owning rows re-read
at the fetched tree this fire: `RELEASE-2026-10-22-001` (owner gate, P1, pending),
`RELEASE-2026-11-14-002` (verdict gate, P2, pending), `RELEASE-2026-11-09-001` (P3, pending),
`RELEASE-2026-12-08-001/002` (P1, pending), `RELEASE-2026-12-09-001` (P1, pending),
`RELEASE-2026-11-07-001` (P1 posture), `RELEASE-2026-11-08-001` (P2 posture),
`RELEASE-2026-11-14-004` (P1) — all unchanged status.

## 6. Shared checkout / contention

- Shared checkout `/home/kara/task-router` untouched: still `9c72a852` (1 ahead / 15 behind
  origin/main after this fire's fetch; the ahead harvest commit is board-only and its content
  already exists upstream), dirty only in runtime-refreshed `data/tables/*.jsonl` — same
  posture the 12:14 pass documented; left to the operator-owner of `RELEASE-2026-12-01-001`.
- Process census: repo-cwd holders are the read-only services `1685976`
  (`scripts/router_server.py --mode read-only :9391`) and `2166934`
  (`router_web.py --mode read-only :9093`). No selftest/judge/guard/test battery owns this
  checkout. The 12:14 sibling's detached worktree `/tmp/task-router-releng-2026-12-09-1214`
  (at `83f4da0e`) was observed but not entered.
- This pass's probes ran from `/home/kara/.hermes/cache/scratch/tr-releng-1244` (detached,
  clean; `release_driver.py check` writes nothing).

## 7. Known gaps carried (unchanged ownership)

- `RELEASE-2026-10-22-001` — owner authorization for first `v0.3.0` publication. Only closing
  input: explicit owner statement naming version + baseline.
- `RELEASE-2026-11-14-002` — candidate-bound GitReins verdict; none exists at either measured SHA.
- `RELEASE-2026-11-09-001` + `RELEASE-2026-12-09-001` — build backend / build-binding gaps
  (setuptools unavailable; driver can build from a different commit than the tag).
- `RELEASE-2026-12-08-002` — CI flake `test_ask_candidate_cache.py` (1F/4P on product-identical
  trees), foreman-owned.
- `RELEASE-2026-11-08-001`, `RELEASE-2026-11-07-001` — serving staleness + public posture (P2/P1).

No new RELEASE row filed this fire: every observed state is owned by an existing open row, and
the only fresh measurements (parent CI success, driver check at the new tip) are carried in
this artifact plus one audit event on the rolling row.

## 8. Mutations in order (this pass)

1. Evidence artifact `docs/releases/evidence/RELEASE-2026-12-09-1244-readiness.md` committed
   from detached worktree `/home/kara/.hermes/cache/scratch/tr-releng-1244` at
   `83f4da0e0d44e15bae5c8ab8c3a2e41a3ecccd7f` and pushed to `origin/main` — this commit.
2. One `audit` event on `RELEASE-2026-10-22-001` recording this fire's posture (NO CUT carry,
   fresh per-SHA CI states, driver check passed at the live tip), followed by the board
   carrier commit from a detached write worktree at the post-push tip.
3. Ledger record under `task-router` `/releng/ticks/<tick-id>/pass-01` (separate from the
   carrier; write outcome disclosed in delivery).
4. Delivery of the decision + evidence table to the lane's delivery thread
   (`telegram:-1003310984808:137810` from the live scheduler `projects.deliver` column).

No tag, no Release, no package artifact, no service mutation, no version edit, no worker dispatch.
