# OPS-WORKTREE-CENSUS-20261205 — fire task-router-ops-2026-12-08-05-45-34

Tick slug `task-router-ops-2026-12-08-05-45-34`, fresh fire (gate: slug count 0 in
published events at origin/main 2b55c143; positive control: predecessor slug
`2026-12-07-18-12-27` counts 1 on the same path). Contract read: predecessor note
`task-router-ops-2026-12-07-18-12-27.md` (next-fire contract §NEXT-FIRE).

## Census (live at origin/main 2b55c143)

- `git -C /home/kara/task-router worktree list --porcelain | grep -c '^worktree '` = **59**
  (58 at the 12-07 fire close -> +1 = `/home/kara/.hermes/cache/scratch/task-router-ops-194238`,
  a clean+merged scratch residue tree of the 12-07 tick itself; triaged this fire).
- Prune dry-run at start: not re-run (preceded the 6 diff arms; end-state prune covers it).

## Evidence-tree subset arms (per next-fire contract) — all six tested

Copies compared against canonical `/home/kara/task-router/data/state/outcomes.jsonl`
(241,574,661 B, mtime 2026-12-08T00:32Z) / `data/tables/benchmarks.jsonl` (1,919,274 B).

Byte-prefix (`cmp -n <treebytes> tree canonical`):

- probe-024053c-5th/wt primary: FAIL at byte 6,527,411 / line 13,471 — canonical row
  same (session_id 20260827_193124_70df47, ts 1787877093.62, model kimi-k3-fast) but
  profile_id stamped `P0_FORE` where tree has `null`: canonical in-place rewrite.
- wt-024053-d6 benchmarks bak (1,803,794 B): FAIL at byte 20,102 / line 75 — same
  (model fireworks deepseek-v4-flash-0731, category artificial_analysis_agentic,
  score 0.41); canonical `valid_from` 2026-11-17 vs tree 2026-11-16: canonical supersedes.

Row-level key sets (`sed -nE 's/.*"session_id": "([^"]*)", .*"ts": ([0-9.]+)[},].*/\1|\2/p'`
-> `LC_ALL=C sort -u` -> `LC_ALL=C comm -23 tree canonical`; extraction covers all rows):
- tree copy line counts: probe primary 453,305 rows; docs-0240 primary 453,241 rows.
- canonical: 478,382 unique keys.
- **probe-024053c-5th: 218 keys absent from canonical** (spot-proof:
  session 0b492adf-6a9c-4479-a72d-db697e01c202 greps 0 in canonical).
- **wt-docs-0240: 221 keys absent** (221 = same 198-key overlap + per-tree extras).
- lost-row union across both trees: **241 (session_id, ts) keys** in
  `lost-session-keys.txt` (this directory). These rows were dropped from the canonical
  line (Sep-27 cost-backfill rebuild window: `outcomes.jsonl.backup-2026*` snapshots are
  117-135 MB, far below the tree copies' 227 MB) — the tree copies are NOT supersets of
  canonical; canonical is NOT a superset of them. Direction is mixed: the canonical rows
  that diverge carry strictly more stamped fields, but 241 full outcome rows exist only
  in the tree copies.

Verdicts:
- **probe-024053c-5th/wt: KEPT** — subset arm literal-UNMET (218-row residual).
- **wt-docs-0240: KEPT** — subset arm literal-UNMET (221-row residual).
- their 187/188 MB `outcomes.jsonl.bak-verdicts-20261117-*` copies: pre-verdict snapshots
  of the same primary; not removable while the primary is kept.
- **wt-024053-d6: REMOVED** — outcomes.jsonl 0 B; remaining ignored content:
  2 x benchmarks bak (superseded valid_from rows above) + byte-identical derived files
  (`proxy-smoke.jsonl`, `quality-artifact.json`, `dummy-scheduler-runs.jsonl`,
  `modelsdev-cache.json` all cmp==0 vs canonical). Regenerable.
- **wt-024053-d6b: REMOVED** — outcomes.jsonl 0 B; only byte-identical derived files.
- **wt-qa1203: REMOVED** — no outcomes store; all state files cmp==0 vs canonical.
- **kb-tr-registry-chd (moved tree): REMOVED** — no outcomes store; state files cmp==0.
- **task-router-ops-194238 (scratch dir): REMOVED** — this fire's census arm triage:
  porcelain empty (only `!! .coding-hermes/board/.lock`, `!! scripts/__pycache__/`),
  HEAD ancestor of origin/main (merge-base rc=0), 51 MB regen-only; scratch-dir 24h
  idle prune would strand the registration otherwise.

Removals: 5 x plain `git worktree remove <path>` from /home/kara/task-router, each
rc=0, zero --force, zero processes holding any path (`/proc/*/cwd` sweep before the
batch) and no sibling `task-router-ops` process live.

## Result arms

- `git -C /home/kara/task-router worktree list --porcelain | grep -c '^worktree '` = **54**
  (59 - 5 removals).
- `git -C /home/kara/task-router worktree prune --verbose --dry-run` = empty (no stale
  entries).
- Survivors: 53 kept trees + main; per-tree ahead-counts recorded at the 12-07 fire
  (33 ahead>0 / 25 ahead=0 over 58) — this fire's delta changes only the removal set
  above; survivors of that list are unchanged except the 2 additions/removals recorded here.

## Count arm — graded UNMET-as-written, arithmetic re-derived (population grew)

Literal arm "52 or less": 59 - 6 evidence trees = 53, minus the scratch residue tree
= 54. The 2-tree gap to 52 is exactly the two trees whose PRIMARY the subset arm
cannot clear. Per the frozen contract ("never delete evidence to hit the number") the
rows-kept stay kept. **Path to 52** (owner-decision, next fire either arm closes the row):

1. Owner rules the 241 lost (session_id, ts) outcome rows residue (they are already
   outside the serving canonical line) -> remove the two big trees -> 52 -> close.
2. A worker reconciles them back into `data/state/outcomes.jsonl` (or into a dated
   snapshot the owner keeps) -> trees become strict subsets -> remove -> 52 -> close.

## Deliberately left alone

- The 2 big evidence trees (kept per the subset rule; see above).
- All 53 other survivors (classified 12-07; not re-triaged this fire except the +1).
- Host disk trajectory (`TR-1000976681059318`): outside this row's freeze (charter
  boundary; monitoring lane). df not re-measured this fire; the removals moved ~3 MB +
  51 MB scratch tree only.
- TR-1000976681059309 (123 GB bak-verdicts snapshots in canonical data/state): filed,
  owner-adjacent, outside this row's freeze; the two kept 187/188 MB tree copies are
  part of the same evidence family as that row's finding.
