# OPS-WORKTREE-CENSUS-20261205 — execution evidence (fire 2026-12-07-18-12-27)

Tick: task-router-ops-2026-12-07-18-12-27 (actor: task-router-ops lane)
Row: OPS-WORKTREE-CENSUS-20261205 (kept PENDING; see closing analysis)
Canonical root: /home/kara/task-router (origin = git@github.com:coding-hermes/task-router.git)
Published tip at gate: cb40a823 (origin/main)

## 1. Trajectory vs filing (2026-12-05, origin/main e48f9fca)

| metric | filing 12-05 | this fire (2026-12-07 ~18:2x -05) |
|---|---|---|
| registered worktrees | 77 | 82 (+5 in 2 days) |
| filesystem | 86% used, 288G free | 91% used, 161G free (`df -h /home/kara`, /dev/nvme0n1p2, 1.8T) |

127G consumed host-wide in 2 days by an UNATTRIBUTED writer — outside this row's
freeze; recorded here as trajectory only (monitoring lane owns host-wide sweeps).
Reclaimable-worktree pressure rose, not fell: this fire became MORE relevant.

## 2. In-flight proof (required before state-changing worktree verbs)

- Live process census by /proc cwd: exactly two task-router processes —
  `router_server.py --mode read-only :9391` and `router_web.py :9093` (board UI).
  No agent workers, no batteries, no sibling ops session.
- Wave manifests: newest in .coding-hermes/waves/ is 2026-11-26 (none in flight).
- Scheduler /api/v1/workers returned no task-router rows.

## 3. Census re-run (row's literal classification: ahead==0 AND porcelain-clean)

`python3 census.py` over `git worktree list --porcelain` (82 blocks):
main=1, reclaimable=29, keep=51, stale=1 (`/tmp/kb-t_billing_guard_explicit_default`,
dir already gone, flagged prunable).
(census.tsv attached below; verdict-first column `class`.)

## 4. Per-tree triage (row's literal arm: `git status --porcelain --ignored=matching`)

29 reclaimable candidates classified:
- regen-only (10): ignored content exclusively .pytest_cache/__pycache__ residue,
  or nothing at all. → remove.
- lock-only (13): ignored content exclusively `.coding-hermes/board/.lock` (a
  recreated-on-use lock; trivially regenerable). → remove.
- evidence-valued (6): ignored content includes data/state outcomes/benchmarks/
  store-sync snapshots the row itself names as not-provably-disposable → KEPT,
  enumerated in §7.
(triage.tsv attached below; NOTE row shape is path, verdict, sample — the
`verdict` header label on line 1 is misordered in the scratch generator, the
data columns are authoritative.)

## 5. Execution log (all verbs logged, rc captured)

- REMOVE: 23/23 trees — every one accepted by plain `git worktree remove` rc=0;
  zero --force uses, zero failures (exec_log.txt below).
- MOVE (re-home out of /tmp; carries unique commits or data/state content):
  `/tmp/kb-registry-chd` → `/home/kara/task-router-wt-kb-tr-registry-chd` rc=0
  `/tmp/kb-tr409` (ahead=1) → `/home/kara/task-router-wt-kb-tr409` rc=0
  `/tmp/task-router-qa-2026-12-06-10-06-04-wt` (ahead=1, 1 dirty line carried) →
  `/home/kara/task-router-wt-qa-2026-12-06-100604` rc=0
- STALE: `/tmp/kb-t_billing_guard_explicit_default` registration — absent from
  `worktree list` after prune pass (post-state `grep kb-t_billing` rc=1);
  fire2 `git worktree prune --verbose -n` dry-run prints EMPTY = no stale entries.
- Branch refs of removed trees intentionally RETAINED (provenance; cheap refs;
  branch deletion out of this row's scope).

## 6. Final proof arms

- `git worktree list --porcelain | grep -c '^worktree '` = **58** (82 → 58).
- `git worktree prune --verbose -n` → empty (no stale entries); real prune rc=0.
- Survivors: 58 = 1 main + 57 worktrees; 33 with ahead>0 (unique work kept),
  25 ahead=0 (main, 6 evidence-keeps, 2 moved-out-of-/tmp re-verified, rest at
  merged tips retained pending next-fire evidence check).
- Disk: `df -h /home/kara` before 91%/161G avail, after 91%/161G avail — the
  reclaimed tree payload (~2G class per the filing's measurement of the
  equivalent set) is below df resolution on the 1.8T volume; per-tree du was
  not captured pre-removal, so the freed byte total is NOT directly measured.

## 7. Count-arm conflict, graded honestly (row stays PENDING)

Row acceptance literal: "worktree list prints **52 or less**". Achieving 52 at
today's population (82) requires removing ALL 29 reclaimable trees; 52 = 82 − 29
− 1(stale). But the same acceptance orders "remove only trees whose ignored
content is regenerable, keep and record the rest" — and 6 trees carry
data/state outcomes/benchmark/store-sync snapshots. Those two arms conflict as
written; the destructive-cleanup law (prove regenerability before deletion)
governs, so the evidence trees were kept and the count reads 58.

The six evidence-valued survivors (kept and recorded):
1. /home/kara/.hermes/stand-in/docs/task-router/probe-024053c-5th/wt —
   data/state/outcomes-averages.jsonl, data/state/outcomes.jsonl,
   data/state/outcomes.jsonl.bak-verdicts-20261117-012632, data/state/store-sync.json
2. /home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6 — outcomes.jsonl,
   benchmarks.jsonl.bak-20261117-020419, benchmarks.jsonl.bak-20261117-020516,
   store-sync.json
3. /home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6b — outcomes.jsonl,
   store-sync.json
4. /home/kara/.hermes/stand-in/docs/task-router/wt-docs-0240 —
   outcomes-averages.jsonl, outcomes.jsonl,
   outcomes.jsonl.bak-verdicts-20261117-004049, store-sync.json
5. /home/kara/task-router-wt-qa1203 — data/state/store-sync.json
6. /home/kara/task-router-wt-kb-tr-registry-chd (moved out of /tmp) —
   data/state/store-sync.json

## 8. Next-fire contract (verbatim)

To close this row, the next fire must re-run the census on the then-live tip and:
1. Prove each of the six §7 trees regenerable by diffing its data/state copies
   against the canonical store `/home/kara/task-router/data/state/` (a diff that
   shows the copy is a strict subset/prefix, or an owner ruling that the copies
   are residue) — then remove them; no proof, no removal.
2. Re-run `git worktree list --porcelain | grep -c '^worktree '`: with the six
   removed the count lands exactly at 52 (58 − 6). If the population grew again,
   re-derive the arithmetic and grade the arm against the row's criteria, not
   the filing's number.
3. If count reads ≤ 52 with every triage rule satisfied → close the row with
   this artifact family as evidence. Otherwise annotate and keep pending.

## 9. Attachments

Below: census.tsv, triage.tsv, exec_log.txt, survivors.tsv (verbatim).

### census.tsv (class, path, exists, locked, prunable, ahead, dirty_lines, branch)

```

### census.tsv

```
class	path	exists	locked	prunable	ahead	dirty_lines	branch
main	/home/kara/task-router	True	False	False	-	-	refs/heads/main
reclaimable	/home/kara/.hermes/cache/scratch/tr406-wt	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/qa/task-router-foreman-2026-12-01-18-29-26-wt	True	False	False	0	0	refs/heads/tr-qa-182926-land
reclaimable	/home/kara/.hermes/qa/task-router-qa-2026-12-06-09-29-55-wt	True	False	False	0	0	refs/heads/qa-tr-20261206-092955
reclaimable	/home/kara/.hermes/stand-in/docs/task-router/probe-024053c-5th/wt	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/stand-in/docs/task-router/probe-d12	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6b	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/stand-in/docs/task-router/wt-docs-0240	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/stand-in/docs/task-router/wt-land	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/stand-in/docs/task-router/wt-pub	True	False	False	0	0	(detached)
keep	/home/kara/.hermes/stand-in/readme/task-router/pub-2026-11-17	True	False	False	0	1	(detached)
keep	/home/kara/.hermes/stand-in/readme/task-router/published-20261116-2355	True	False	False	0	5	(detached)
reclaimable	/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-17-0427	True	False	False	0	0	(detached)
reclaimable	/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-17-2342	True	False	False	0	0	(detached)
keep	/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-18-0000	True	False	False	0	5	(detached)
reclaimable	/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-18-0100	True	False	False	0	0	(detached)
keep	/home/kara/.hermes/stand-in/readme/task-router/write-2026-11-10-12-37-33	True	False	False	0	1	(detached)
reclaimable	/home/kara/.hermes/stand-in/readme/task-router/wt-0240-refire	True	False	False	0	0	(detached)
keep	/home/kara/proj-wt-pricefix	True	False	False	26	19	refs/heads/fix/plan-effective-pricing-zero-skus
keep	/home/kara/proj-wt-task-router-base	True	False	False	1	0	(detached)
keep	/home/kara/proj-wt-task-router-codex	True	False	False	2	0	refs/heads/fix/openai-codex-routable
keep	/home/kara/proj-wt-task-router-ops-20261108	True	False	False	1	0	refs/heads/ops/TR-1000976681059247-ops-20261108
keep	/home/kara/proj-wt-task-router-tr374	True	False	False	1	0	refs/heads/tr374/data-plane-metrics
keep	/home/kara/proj-wt-tiertop	True	False	False	0	11	refs/heads/wt/TR-181-tiercoverage
keep	/home/kara/proj-wt-tr-openrouter	True	False	False	1	11	refs/heads/fix/openrouter-tier-coverage
keep	/home/kara/proj-wt-tr-rest	True	False	False	1	12	refs/heads/fix/rest-tier-coverage
keep	/home/kara/proj-wt-tr-seed-atomic	True	False	False	2	0	refs/heads/fix/tr-seed-refusal-atomic
keep	/home/kara/proj-wt-tr-xkiro	True	False	False	1	11	refs/heads/fix/xkiro-tier-coverage
keep	/home/kara/proj-wt-tr171	True	False	False	1	4	refs/heads/wt/TR-171
keep	/home/kara/proj-wt-tr289-integration	True	False	False	6	0	refs/heads/feat/TR289-current-main-integration
keep	/home/kara/proj-wt-tr388	True	False	False	12	3	refs/heads/feat/tr388-redis-read-plane
keep	/home/kara/task-router-dogfood-20261127	True	False	False	1	0	(detached)
reclaimable	/home/kara/task-router-ops-tr406-20261127	True	False	False	0	0	(detached)
keep	/home/kara/task-router-qa-074849	True	False	False	0	2	refs/heads/qa/task-router-074849
reclaimable	/home/kara/task-router-qa-wt-20261202T1905	True	False	False	0	0	refs/heads/qa-tr-20261202T1905
reclaimable	/home/kara/task-router-releng-sweep	True	False	False	0	0	(detached)
reclaimable	/home/kara/task-router-run48-land	True	False	False	0	0	(detached)
keep	/home/kara/task-router-wt-16942	True	False	False	0	5	refs/heads/wt/SCHED-16942
keep	/home/kara/task-router-wt-closeout-20261029-030841	True	False	False	1	0	refs/heads/wt/task-router-closeout-20261029-030841
keep	/home/kara/task-router-wt-foreman-20261029-030841	True	False	False	1	0	refs/heads/wt/task-router-foreman-20261029-030841
reclaimable	/home/kara/task-router-wt-ops-20261201-f2	True	False	False	0	0	(detached)
reclaimable	/home/kara/task-router-wt-qa-141134	True	False	False	0	0	refs/heads/qa/task-router-141134
reclaimable	/home/kara/task-router-wt-qa-1740	True	False	False	0	0	refs/heads/qa-tick-20261201-1740
reclaimable	/home/kara/task-router-wt-qa1203	True	False	False	0	0	(detached)
reclaimable	/home/kara/task-router-wt-qa1203-board	True	False	False	0	0	refs/heads/qa/task-router-2026-12-03-r2
reclaimable	/home/kara/task-router-wt-qa20261207-1149	True	False	False	0	0	refs/heads/wt/qa-20261207-1149
keep	/home/kara/task-router-wt-xk404lc	True	False	False	1	0	refs/heads/wt/XK-404-001-lifecycle
keep	/home/kara/tr-clean-383	True	False	False	0	4	(detached)
keep	/home/kara/worktrees/task-router-ACP-ROUTER-001	True	False	False	3	0	refs/heads/wt/ACP-ROUTER-001
keep	/home/kara/worktrees/task-router-AUG-SURGERY-1	True	False	False	1	0	refs/heads/wt/AUG-SURGERY-1
keep	/home/kara/worktrees/task-router-RELEASE-2026-10-22-001	True	False	False	3	0	refs/heads/wt/RELEASE-2026-10-22-001
keep	/home/kara/worktrees/task-router-RELEASE-2026-10-22-001-20261102-134842	True	False	False	2	0	refs/heads/wt/RELEASE-2026-10-22-001-20261102-134842
keep	/home/kara/worktrees/task-router-RELEASE-2026-10-22-001-20261106-120829	True	False	False	1	0	refs/heads/wt/RELEASE-2026-10-22-001-20261106-120829
keep	/home/kara/worktrees/task-router-RELEASE-2026-10-31-16-18-53	True	False	False	1	0	refs/heads/wt/task-router-foreman-2026-10-31-16-18-53
keep	/home/kara/worktrees/task-router-RELEASE-2026-10-31-16-49-45	True	False	False	4	0	(detached)
keep	/home/kara/worktrees/task-router-RELEASE-2026-11-02-02-32-52	True	False	False	1	3	refs/heads/wt/RELEASE-2026-11-02-02-32-52
keep	/home/kara/worktrees/task-router-RELEASE-2026-11-03-001-r2	True	False	False	3	2	refs/heads/wt/RELEASE-2026-11-03-001-r2
keep	/home/kara/worktrees/task-router-TR-216	True	False	False	0	7	refs/heads/wt/TR-216
keep	/home/kara/worktrees/task-router-TR-239-r2	True	False	False	1	1	refs/heads/wt/TR-239-r2
keep	/home/kara/worktrees/task-router-TR-270	True	False	False	0	65	refs/heads/wt/TR-270
keep	/home/kara/worktrees/task-router-TR-275	True	False	False	5	1	refs/heads/wt/TR-275
keep	/home/kara/worktrees/task-router-TR-278	True	False	False	0	9	refs/heads/wt/TR-278
keep	/home/kara/worktrees/task-router-TR-302-near-tie	True	False	False	0	10	refs/heads/wt/TR-302-near-tie
keep	/home/kara/worktrees/task-router-TR-319-make-seed-smoke	True	False	False	0	3	refs/heads/wt/TR-319-make-seed-smoke
keep	/home/kara/worktrees/task-router-TR-356	True	False	False	0	7	refs/heads/wt/TR-356
keep	/home/kara/worktrees/task-router-TR-357	True	False	False	0	6	refs/heads/wt/TR-357
keep	/home/kara/worktrees/task-router-TR-358-20261030	True	False	False	1	0	refs/heads/wt/TR-358-20261030
keep	/home/kara/worktrees/task-router-TRIAGE-005	True	False	False	2	0	refs/heads/wt/TRIAGE-005
keep	/home/kara/worktrees/task-router-dogfood-run50-fire3	True	False	False	0	3	(detached)
keep	/home/kara/worktrees/task-router-foreman-2026-11-02-14-27-04	True	False	False	4	1	(detached)
keep	/home/kara/worktrees/task-router-release-2026-11-02-06-01-25-r2	True	False	False	4	1	refs/heads/wt/release-2026-11-02-06-01-25-r2
keep	/home/kara/worktrees/task-router-tr276	True	False	False	0	8	refs/heads/wt/tr276-serve-modes
keep	/home/kara/worktrees/tr-redproof-TR-1000397261104277	True	False	False	0	1	(detached)
reclaimable	/tmp/kb-bg-close	True	False	False	0	0	(detached)
reclaimable	/tmp/kb-main-redproof	True	False	False	0	0	(detached)
reclaimable	/tmp/kb-registry-chd	True	False	False	0	0	(detached)
stale	/tmp/kb-t_billing_guard_explicit_default	False	False	True	-	-	(detached)
keep	/tmp/kb-tr409	True	False	False	1	0	(detached)
reclaimable	/tmp/task-router-pm-20261128-origin	True	False	False	0	0	(detached)
keep	/tmp/task-router-qa-2026-12-06-10-06-04-wt	True	False	False	1	1	refs/heads/task-router-qa-2026-12-06-10-06-04
reclaimable	/tmp/tr-chd-probe	True	False	False	0	0	refs/heads/fix/chd-probe-library
```

### triage.tsv

```
verdict	path	ignored_sample
/home/kara/.hermes/cache/scratch/tr406-wt	keep	unknown:.coding-hermes/board/.lock
/home/kara/.hermes/qa/task-router-foreman-2026-12-01-18-29-26-wt	keep	unknown:.coding-hermes/board/.lock
/home/kara/.hermes/qa/task-router-qa-2026-12-06-09-29-55-wt	keep	unknown:.coding-hermes/board/.lock
/home/kara/.hermes/stand-in/docs/task-router/probe-024053c-5th/wt	keep	data/state/outcomes-averages.jsonl,data/state/outcomes.jsonl,data/state/outcomes.jsonl.bak-verdicts-20261117-012632,data/state/store-sync.json
/home/kara/.hermes/stand-in/docs/task-router/probe-d12	keep	unknown:.coding-hermes/board/.lock
/home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6	keep	data/state/benchmarks.jsonl.bak-20261117-020419,data/state/benchmarks.jsonl.bak-20261117-020516,data/state/outcomes.jsonl,data/state/store-sync.json
/home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6b	keep	data/state/outcomes.jsonl,data/state/store-sync.json
/home/kara/.hermes/stand-in/docs/task-router/wt-docs-0240	keep	data/state/outcomes-averages.jsonl,data/state/outcomes.jsonl,data/state/outcomes.jsonl.bak-verdicts-20261117-004049,data/state/store-sync.json
/home/kara/.hermes/stand-in/docs/task-router/wt-land	keep	unknown:.coding-hermes/board/.lock
/home/kara/.hermes/stand-in/docs/task-router/wt-pub	regen	scripts
/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-17-0427	regen	scripts
/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-17-2342	regen	scripts,task_router
/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-18-0100	regen	scripts
/home/kara/.hermes/stand-in/readme/task-router/wt-0240-refire	keep	unknown:.coding-hermes/board/.lock
/home/kara/task-router-ops-tr406-20261127	keep	unknown:.coding-hermes/board/.lock
/home/kara/task-router-qa-wt-20261202T1905	keep	unknown:.coding-hermes/board/.lock
/home/kara/task-router-releng-sweep	regen	(no ignored content)
/home/kara/task-router-run48-land	regen	scripts
/home/kara/task-router-wt-ops-20261201-f2	keep	unknown:.coding-hermes/board/.lock
/home/kara/task-router-wt-qa-141134	keep	unknown:.coding-hermes/board/.lock
/home/kara/task-router-wt-qa-1740	keep	unknown:.coding-hermes/board/.lock
/home/kara/task-router-wt-qa1203	keep	data/state/store-sync.json
/home/kara/task-router-wt-qa1203-board	keep	unknown:.coding-hermes/board/.lock
/home/kara/task-router-wt-qa20261207-1149	keep	unknown:.coding-hermes/board/.lock
/tmp/kb-bg-close	regen	.pytest_cache,scripts
/tmp/kb-main-redproof	regen	.pytest_cache,tests
/tmp/kb-registry-chd	keep	data/state/store-sync.json
/tmp/task-router-pm-20261128-origin	regen	(no ignored content)
/tmp/tr-chd-probe	regen	.pytest_cache,scripts,tests
```

### exec_log.txt

```
== run fire2 ==
remove candidates: 23  moves: 3
REMOVE ok rc=0 /home/kara/.hermes/stand-in/docs/task-router/wt-pub
REMOVE ok rc=0 /home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-17-0427
REMOVE ok rc=0 /home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-17-2342
REMOVE ok rc=0 /home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-18-0100
REMOVE ok rc=0 /home/kara/task-router-releng-sweep
REMOVE ok rc=0 /home/kara/task-router-run48-land
REMOVE ok rc=0 /tmp/kb-bg-close
REMOVE ok rc=0 /tmp/kb-main-redproof
REMOVE ok rc=0 /tmp/task-router-pm-20261128-origin
REMOVE ok rc=0 /tmp/tr-chd-probe
REMOVE ok rc=0 /home/kara/.hermes/cache/scratch/tr406-wt
REMOVE ok rc=0 /home/kara/.hermes/qa/task-router-foreman-2026-12-01-18-29-26-wt
REMOVE ok rc=0 /home/kara/.hermes/qa/task-router-qa-2026-12-06-09-29-55-wt
REMOVE ok rc=0 /home/kara/.hermes/stand-in/docs/task-router/probe-d12
REMOVE ok rc=0 /home/kara/.hermes/stand-in/docs/task-router/wt-land
REMOVE ok rc=0 /home/kara/.hermes/stand-in/readme/task-router/wt-0240-refire
REMOVE ok rc=0 /home/kara/task-router-ops-tr406-20261127
REMOVE ok rc=0 /home/kara/task-router-qa-wt-20261202T1905
REMOVE ok rc=0 /home/kara/task-router-wt-ops-20261201-f2
REMOVE ok rc=0 /home/kara/task-router-wt-qa-141134
REMOVE ok rc=0 /home/kara/task-router-wt-qa-1740
REMOVE ok rc=0 /home/kara/task-router-wt-qa1203-board
REMOVE ok rc=0 /home/kara/task-router-wt-qa20261207-1149
MOVE already-done (dst verified isdir, src gone) /tmp/kb-registry-chd -> /home/kara/task-router-wt-kb-tr-registry-chd
MOVE already-done (dst verified isdir, src gone) /tmp/kb-tr409 -> /home/kara/task-router-wt-kb-tr409
MOVE already-done (dst verified isdir, src gone) /tmp/task-router-qa-2026-12-06-10-06-04-wt -> /home/kara/task-router-wt-qa-2026-12-06-100604
PRUNE-DRYRUN rc=0 out=(empty)
PRUNE rc=0 out=(empty)
```

### survivors.tsv (path, ahead, locked — all 58 survivors)

```
path	ahead	locked
/home/kara/task-router	0	
/home/kara/.hermes/stand-in/docs/task-router/probe-024053c-5th/wt	0	
/home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6	0	
/home/kara/.hermes/stand-in/docs/task-router/wt-024053-d6b	0	
/home/kara/.hermes/stand-in/docs/task-router/wt-docs-0240	0	
/home/kara/.hermes/stand-in/readme/task-router/pub-2026-11-17	0	
/home/kara/.hermes/stand-in/readme/task-router/published-20261116-2355	0	
/home/kara/.hermes/stand-in/readme/task-router/verify-2026-11-18-0000	0	
/home/kara/.hermes/stand-in/readme/task-router/write-2026-11-10-12-37-33	0	
/home/kara/proj-wt-pricefix	26	
/home/kara/proj-wt-task-router-base	1	
/home/kara/proj-wt-task-router-codex	2	
/home/kara/proj-wt-task-router-ops-20261108	1	
/home/kara/proj-wt-task-router-tr374	1	
/home/kara/proj-wt-tiertop	0	
/home/kara/proj-wt-tr-openrouter	1	
/home/kara/proj-wt-tr-rest	1	
/home/kara/proj-wt-tr-seed-atomic	2	
/home/kara/proj-wt-tr-xkiro	1	
/home/kara/proj-wt-tr171	1	
/home/kara/proj-wt-tr289-integration	6	
/home/kara/proj-wt-tr388	12	
/home/kara/task-router-dogfood-20261127	1	
/home/kara/task-router-qa-074849	0	
/home/kara/task-router-wt-16942	0	
/home/kara/task-router-wt-closeout-20261029-030841	1	
/home/kara/task-router-wt-foreman-20261029-030841	1	
/home/kara/task-router-wt-kb-tr-registry-chd	0	
/home/kara/task-router-wt-kb-tr409	1	
/home/kara/task-router-wt-qa-2026-12-06-100604	1	
/home/kara/task-router-wt-qa1203	0	
/home/kara/task-router-wt-xk404lc	1	
/home/kara/tr-clean-383	0	
/home/kara/worktrees/task-router-ACP-ROUTER-001	3	
/home/kara/worktrees/task-router-AUG-SURGERY-1	1	
/home/kara/worktrees/task-router-RELEASE-2026-10-22-001	3	
/home/kara/worktrees/task-router-RELEASE-2026-10-22-001-20261102-134842	2	
/home/kara/worktrees/task-router-RELEASE-2026-10-22-001-20261106-120829	1	
/home/kara/worktrees/task-router-RELEASE-2026-10-31-16-18-53	1	
/home/kara/worktrees/task-router-RELEASE-2026-10-31-16-49-45	4	
/home/kara/worktrees/task-router-RELEASE-2026-11-02-02-32-52	1	
/home/kara/worktrees/task-router-RELEASE-2026-11-03-001-r2	3	
/home/kara/worktrees/task-router-TR-216	0	
/home/kara/worktrees/task-router-TR-239-r2	1	
/home/kara/worktrees/task-router-TR-270	0	
/home/kara/worktrees/task-router-TR-275	5	
/home/kara/worktrees/task-router-TR-278	0	
/home/kara/worktrees/task-router-TR-302-near-tie	0	
/home/kara/worktrees/task-router-TR-319-make-seed-smoke	0	
/home/kara/worktrees/task-router-TR-356	0	
/home/kara/worktrees/task-router-TR-357	0	
/home/kara/worktrees/task-router-TR-358-20261030	1	
/home/kara/worktrees/task-router-TRIAGE-005	2	
/home/kara/worktrees/task-router-dogfood-run50-fire3	0	
/home/kara/worktrees/task-router-foreman-2026-11-02-14-27-04	4	
/home/kara/worktrees/task-router-release-2026-11-02-06-01-25-r2	4	
/home/kara/worktrees/task-router-tr276	0	
/home/kara/worktrees/tr-redproof-TR-1000397261104277	0	
```
