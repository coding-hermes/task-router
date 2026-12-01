# task-router release readiness — 2026-12-01 (tick task-router-releng-2026-12-01-20-30-52, pass-01)

board root: /home/kara/task-router (shared checkout, == origin/main at measurement)
product checkout: /home/kara/task-router (same tree; remote git@github.com:coding-hermes/task-router.git)
lane workdir stand-in: /home/kara/.hermes/stand-in/releng-lane/task-router (board symlink only — its .coding-hermes/board resolves to the product board)
candidate: 7ffffc2db8a6c5827d5fa2e097b04b9fbb75fb8a (origin/main tip at measurement)
prior candidate: 359a8cda71f42b4c83239a164904762fe1710f91 (2026-11-26 pass)
delta: 359a8cda..7ffffc2d, 61 product paths (data tables + tests + scripts + skills doc) — MATERIAL, fresh census run
measured in the shared checkout (read-only) plus a detached scratch worktree for the driver preflight; product tree untouched by this pass.

## Decision: NO CUT (owner-gated)

Authorization remains the only failing gate class, but this pass CORRECTS the
authorization record: the 2026-11-29 owner-brew annotation [auth-recorded] on
RELEASE-2026-10-22-001 (commit 0b8af009, authored by the fleet identity
totalwindupflightsystems) is a misapplied premise. It cited "a standing owner
authorization (2026-10-22)" — that date is the ROW ID's mint date
(RELEASE-2026-10-22-001 is the authorization REQUEST row), and the row's own
note history contradicts the premise:

- 2026-10-27 note: "Owner authorization still absent — state unchanged since last tick."
- 2026-11-05 note: "Decision unchanged: NO CUT — no owner authorization naming
  task-router, a release version and a baseline SHA is on record; a scheduler
  tick is not authorization."
- "R4" in the row summary is a GitReins judge-run suffix
  (RELEASE-2026-10-22-001-R4, verdict e9274ede), not a ruling ordinal.
- 2026-11-15 refire + 2026-11-26 correction: scheduler tick prompts and
  agent-authored board text are not consent; first-ever publication is
  channel creation requiring an explicit owner instruction naming version and
  baseline SHA.

No owner statement exists anywhere in the row. The cut stays UNCUT.

## Fresh census (material delta triggered)

conventional-commit-census.py f04ac474..7ffffc2d: 1974 non-merge commits
(sum check 1974/1974), breaking_subjects=0, breaking_footers=0 →
bump_rule=minor → v0.3.0, matching the promoted surface (2026-11-22).
Buckets: fix=355, feat=159, docs=120, other_conventional=944
(board/data/dogfood/records/qa/releng/evidence/ops bookkeeping), test=53,
ci=6, perf=10, non_conventional=62 (subjects printed in full by the parser).

## Mechanical gates — ALL GREEN at 7ffffc2d

| gate | reading |
|---|---|
| version pins | pyproject=0.3.0, __init__=0.3.0, CHANGELOG newest heading [0.3.0] (2026-11-22 promotion holds) |
| driver preflight | CHECK PASSED in a clean detached worktree at 7ffffc2d (5 ok lines, nothing written) |
| shared-checkout preflight | CHECK PASSED (worktree clean — the six runtime-residue entries from 2026-11-26 are gone) |
| tags/releases | 0 local tags, 0 remote tags, 0 GitHub Releases (git tag -l, gh release list) |
| exact-SHA CI | run 46715666346 completed/success at 7ffffc2db8a6 (push event, 2026-12-01T18:31:03Z). NOTE: 5 consecutive runs on the 5 preceding SHAs (2ea0fb12, b9703db0, cfbad6af, 479a29de, 95e529ab) were RED (TR-403 baseline ratchet red, fixed by 7ffffc2d itself) |
| gitreins verdict | NO verdict binds the candidate: grep of .gitreins/history for the full 40-char SHA returns nothing; newest history dirs are 2026-11-25/26 (2986be67, d314eba8, a2dc8089, 681fdacc-era). Verdict gap row RELEASE-2026-11-14-002 stays open and widens (candidate moved again) |
| dogfood coverage | run51 (2026-12-01, docs/dogfood/2026-12-01-run51-integration.md, tested 71608737, target-binding OK) is ancestor-bound but NOT certifying: 24 product paths changed after it (11 data tables + registry/state data + 7 test files + skills doc). Not release-grade coverage for the candidate |
| disk | 83% used, 313G free (improved from 86%/247G on 11-26; RELEASE-2026-11-14-004 condition improving) |

## Posture changes measured this pass

1. :9092 router_server listener is DOWN (connection refused, 2026-12-01T20:39Z) —
   on 2026-11-26 it was listening with flag-only staleness. :9391 is UP,
   loaded_commit 182224f1 (2026-11-30T17:07Z), loaded_source_sha ==
   live_source_sha 5d598490 (source-current, flag-stale only), registry fresh
   (newest_valid_from 2026-12-01), gate 14/14 ok. Recorded as an audit event
   on RELEASE-2026-11-08-001.
2. Dirty-tree gate: currently unhit — the shared checkout is clean, so
   RELEASE-2026-11-26-001's false positive does not fire today. The gate code
   itself is unchanged; the row stays pending until the residue class is
   excluded structurally.

## Blockers in the driver's own gate order

1. Authorization (owner): no owner statement on record naming task-router,
   version and baseline SHA. RELEASE-2026-10-22-001 with the BREW mispremise
   corrected this pass.
2. Release-grade evidence gap (RELEASE-2026-11-14-002): no gitreins verdict at
   the candidate; dogfood run51 24 paths stale. Row pending, foreman-owned.
3. First-publication execution: the cut path (driver cut verb) has never run
   (0 tag-push runs in CI history); owner instruction executes it mechanically
   via the documented §3.2/§3.3 procedure, which now passes preflight end to
   end at the current tip.

## Row dispositions this pass

- RELEASE-2026-10-22-001: correction note appended (BREW auth premise answered; the earlier same-field statements hold).
- RELEASE-2026-11-14-001: note — tags/releases still zero; census re-confirmed minor v0.3.0 at 7ffffc2d; exact-SHA CI green run 46715666346.
- RELEASE-2026-11-14-002: note — verdict gap re-measured; dogfood run51 not certifying (24 paths).
- RELEASE-2026-11-08-001: audit event — 9092 down, 9391 source-current.
- RELEASE-2026-11-14-004: note — disk 83% / 313G free.
- RELEASE-2026-11-26-001: note — gate unhit today (checkout clean); residue class absent.
- No new rows: every finding owns an existing row.

## Observations (measured, deliberately not filed)

- Waves: newest wave file 2026-11-26 09:10 (5 days old); no live wave mid-pass.
- One /proc occupant on the checkout: PID 3183405 = router_server read-only :9391
  (serving daemon, ambient, not test contention).
- DuckBrain ledger: /releng/ticks/task-router-releng-2026-12-01-20-30-52 absent
  before this fire → first fire (pass-01); family holds 11-26 (pass-01+02),
  11-15, 11-14 keys.
- Board validate: FAIL with 465 errors / 632 warnings, ALL in committed upstream
  content — the named first signature (.coding-hermes/board/events.jsonl:1202,
  old-millis id 1000310731439450 descending below 1794115000000000147) exists in
  origin/main (last events.jsonl commit 9e079b61, 2026-11-27 dogfood fire); this
  pass touched only tasks.jsonl row notes, so no validator error is a regression
  of this pass. Pre-existing class; left to the owning board lane.
- WAVE_BUDGET 2 unused: remaining blockers are owner decisions or foreman-owned
  rows; dispatching would duplicate pending work.

## Receipts

- CI at candidate: run 46715666346, workflow ci, headSha 7ffffc2db8a6c5827d5fa2e097b04b9fbb75fb8a, completed/success.
- Driver: check verb, tag v0.3.0, base 7ffffc2db8a6 → CHECK PASSED (detached tree and shared checkout; nothing written).
- Census: conventional-commit-census.py f04ac474..7ffffc2d → 1974 non-merge, breaking 0/0, bump_rule=minor.
- Health: :9391 loaded_source_sha == live 5d598490, stale=true (flag-only, loaded_commit 182224f1); :9092 connection refused.
- df /: 1.8T total, 1.4T used, 313G free, 83%.
- Corrected prior pass binding: candidate_sha in this file supersedes 359a8cda (2026-11-26) for any product-path diff.

## Correction (2026-12-01, committed same tick): shared-checkout divergence found at push time

The initial carrier of this artifact was committed (1086210c) on the shared
checkout's LOCAL main, whose parent is e1862d66e38d — a commit origin/main does
not carry. Local main and origin/main DIVERGE (merge-base 479a29de; left-right
5/7). The carrier was re-landed onto the authority tip by cherry-pick and
pushed as bda191e0 (parent 7ffffc2d, fast-forward, board-merge-driver merged
622 rows clean). The divergence and the reconcile direction are filed as
RELEASE-2026-12-01-001 (P1). The measured candidate (7ffffc2d), the census
range, the CI receipts and every gate reading above are unchanged: the 7
local-only commits on the diverged side are self-declared bookkeeping
(records(dogfood) fire-13/14/15, pm cycles 11/12) with empty product deltas.
The first copy of this artifact exists only in the local diverged lineage
(1086210c on /home/kara/task-router); the copy of record is the one at
origin/main bda191e0.
