# task-router release readiness — 2026-12-07 (tick task-router-releng-2026-12-07-15-42-30, pass-01)

board root: /home/kara/task-router (shared checkout, == origin/main at measurement, 0/0)
product checkout: /home/kara/task-router (remote git@github.com:coding-hermes/task-router.git)
lane workdir stand-in: /home/kara/.hermes/stand-in/releng-lane/task-router (board symlink only)
candidate: b34fe247e334e09d3ace8ff3c455e58c39cd6b73 (origin/main tip at measurement)
prior candidate: 7ffffc2db8a6c5827d5fa2e097b04b9fbb75fb8a (2026-12-01 pass)
delta: 7ffffc2d..b34fe247 — 57 non-merge commits, 37 product paths (data tables + catalogs,
scripts, tests, outcome-probes). MATERIAL → fresh census and fresh preflight run.
Probes ran read-only from the shared checkout plus a detached scratch worktree
(`/home/kara/.hermes/cache/scratch/trl-releng1207/wt`) for the driver preflight;
the product tree was not modified by this pass.

## Decision: NO CUT (owner-gated — unchanged class)

First-ever publication remains gated on an explicit owner instruction naming
version and baseline SHA. Row RELEASE-2026-10-22-001 owns the gate; its note
history (read whole) holds the standing sequence: agent-authored board text and
the 2026-11-29 BREW [auth-recorded] annotation are not consent (corrections of
2026-11-15 aa12c4b2 and 2026-12-01); scheduler tick prompts are not
authorization. No owner statement exists in the row. The 12-07 tick prompt
recites cut steps; per releases doctrine that is a template, not this
repository's authorization. Mechanical gates are ALL GREEN at b34fe247 (below),
so the cut is mechanically ready exactly as recorded on 2026-12-01.

## Fresh census (material delta triggered)

conventional-commit-census.py:
- delta range 7ffffc2d..b34fe247: 57 non-merge (fix=5, feat=1, test=2, chore=5,
  other_conventional=43 board/qa/records/pm/releng/ops/data bookkeeping,
  non_conventional=1), breaking_subjects=0, breaking_footers=0 → minor.
- full range f04ac474..b34fe247: 2031 non-merge, breaking 0/0 → bump_rule=minor.
Standing proposal v0.3.0 is unchanged and matches the promoted version surface.

## Mechanical gates — ALL GREEN at b34fe247

| gate | reading |
|---|---|
| version pins | pyproject=0.3.0, __init__=0.3.0, CHANGELOG newest heading [0.3.0] (2026-11-22 promotion holds) |
| driver preflight | check --tag v0.3.0 --base b34fe247 → CHECK PASSED in the detached scratch worktree (5 ok lines, nothing written); also passed with default base |
| shared-checkout preflight | NOT re-run in the shared checkout: it carries one untracked runtime residue file (registry.json.bak-20261207-complete-demote, sibling-authored 2026-12-07), so the worktree-clean gate would refuse there. Same residue class as RELEASE-2026-11-26-001; event appended on that row |
| tags/releases | 0 local tags, 0 remote tags (git ls-remote --tags origin), 0 GitHub Releases (gh release list) |
| exact-SHA CI | check-run 146695502794 (name "test") conclusion success at b34fe247 (gh api commits/b34fe247/check-runs, total_count=1); workflow run 47838456178, push event, completed/success 2026-12-07 ~15:14Z |
| gitreins verdict | NO verdict binds the candidate: full-40-char grep of .gitreins/history returns nothing; newest history dirs still 2026-11-25/26. Gap row RELEASE-2026-11-14-002 stays open and widened |
| dogfood coverage | QA battery qa-20261207T140508Z tested d40a4de6 (ancestor of the tip; b34fe247 differs ONLY by a board annotation commit — product-path delta d40a4de6..b34fe247 excluding .coding-hermes = 0, merge-base ancestor) — the first battery this sweep lineage that binds the candidate product tree. Battery carried failures: QA-TASKROUTER-4 loopback/_FakeResponse reproduced (2nd consecutive battery, 1F/958P/34S), pyproject declares [tool.ruff] but no gate runs it, ui-probe detector misses the served web UI. All deduped to existing open owner rows by the QA lane. docs/dogfood run51 (2026-12-01) remains ancestor-bound-not-certifying for 24+ paths |
| disk | 84% used, 283G free (12-01: 83%, 313G free) — RELEASE-2026-11-14-004 condition: no worsening trend of record beyond noise, still adequate |

## Posture change measured this pass — ALL three listeners DOWN

Read-only health probes 2026-12-07T15:5xZ: :9092 connection refused (same as
12-01), :9391 connection refused (UP on 2026-12-01 with flag-only staleness),
:9093 refused. pgrep finds no router_server process. On 2026-12-01 the serving
daemon was PID 3183405 on :9391 with loaded_source_sha == live source. The
registry-side serving surface is now fully down. Recorded as audit events on
RELEASE-2026-11-08-001 (serving posture owner row). This is a posture
observation for the serving owner, not a release gate: the release artifacts
(wheel/sdist) do not depend on a running daemon, and 12-01 already recorded
:9092 down without treating it as mechanical-gate red.

## Blockers in the driver's own gate order (unchanged order)

1. Authorization (owner): no owner statement on record naming task-router,
   version and baseline SHA. RELEASE-2026-10-22-001 pending.
2. Release-grade evidence gap (RELEASE-2026-11-14-002): no gitreins verdict at
   b34fe247; dogfood run51 stale. NEW PARTIAL CREDIT this pass: the QA battery
   bound above gives candidate-product-tree coverage, but the gitreins leg is
   still zero. Row stays pending, foreman-owned.
3. First-publication execution: driver cut verb never run (0 tag-push runs in
   CI history); preflight passes end to end at the current tip.

## Row dispositions this pass

- RELEASE-2026-10-22-001: structured detail repaired (candidate_sha/candidate_head
  → b34fe247, sweep tick id, ci_run 47838456178, delta 57 non-merge/37 product
  paths, evidence artifact + fingerprint) AND sweep note appended.
- RELEASE-2026-11-14-002: audit event — verdict gap re-measured at b34fe247 (no
  binding); QA battery qa-20261207T140508Z gives candidate-bound battery coverage
  (product delta 0); gitreins leg still zero.
- RELEASE-2026-11-08-001: audit event — all three listeners down (9092/9391/9093),
  no router_server process.
- RELEASE-2026-11-26-001: audit event — untracked registry.json.bak-* sibling
  residue present again in the shared checkout (2026-12-07 demote); dirty-tree
  preflight would refuse in the shared checkout today.
- RELEASE-2026-11-14-004: audit event — disk 84% used / 283G free.
- No new rows: every finding owns an existing open row.

## Observations (measured, deliberately not filed)

- Fire ordinal: ledger family (/fleet/projects/task-router-releng/ticks/, namespace
  scheduler) held no key for this tick id before this fire; board carriers and the
  release channel (0 tags / 0 releases since 2026-11-27) corroborate → FIRST fire
  (pass-01). Key minted at the family's bare-tick-key shape.
- WAVE_BUDGET 2 unused: the only failing gate class is owner authorization; the
  verdict gap is foreman-owned; battery reds are QA-foreman-owned rows (QA-TASKROUTER-4).
  Dispatching would duplicate pending work.
- Board validate pre-existing upstream class (events.jsonl old-millis ids) carried
  from 12-01 pass, not re-run this pass.

## Receipts

- CI at candidate: check-run 146695502794 success, run 47838456178, headSha
  b34fe247e334e09d3ace8ff3c455e58c39cd6b73, workflow ci (name "test"), completed.
- Driver: release_driver.py check --tag v0.3.0 --base b34fe247 → CHECK PASSED
  (detached scratch worktree; nothing written).
- Census: conventional-commit-census.py f04ac474..b34fe247 → 2031 non-merge,
  breaking 0/0, bump_rule=minor; delta 7ffffc2d..b34fe247 → 57 non-merge, material.
- Health: curl :9092/:9391/:9093 all refused; pgrep router_server empty.
- df /: 1.8T total, 1.5T used, 283G free, 84%.
- Product-path diff: 7ffffc2d..b34fe247 minus bookkeeping exclusions = 37 paths.

Measured by tick task-router-releng-2026-12-07-15-42-30 (lane task-router-releng).
