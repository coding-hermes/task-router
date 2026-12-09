# Task-router release readiness — 2026-12-09 21:39 tick

Measured 2026-12-09 21:42–21:50Z by tick `task-router-releng-2026-12-09-21-39-08`.

Live probes this fire: `git fetch origin --prune` and product-path diff at 21:42Z; per-SHA
check-runs via the forge API plus a 40-run window at 21:43Z; release-driver `check` in a clean
detached worktree at the tip at 21:45Z; `git ls-remote --tags`, Releases API, GitReins ref search at
21:43Z; `/health` on :9391, `:9093/health`, `:9092` at 21:44Z; `df`/`uptime`/worktree count at
21:44Z; board, events and rows read from `git show origin/main:...` at 21:44Z.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact, no service
mutation, no worker dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision — NO CUT (carry; one measurement moved)

Product tree **identical** to the certified candidate `776b5474`
(`git diff --name-only 776b5474 a9d00e6d -- . ':!releng' ':!.coding-hermes' ':!docs/releases'
':!reports'` → **0 paths**, exit 0). Candidate exact-SHA CI is terminal green (run `48348870398`,
attempt 2, `completed/success` re-read this fire through the check-runs API). The repository's own
driver preflight was re-run fresh at the new tip `a9d00e6d` and passed all five mechanical gates
(exit 0, nothing written).

Blocker order is unchanged and all four remain open:

1. **Release tooling can build one tree and tag another** — P1 `RELEASE-2026-12-09-001`. The driver's
   cut verb tags its `--base` while building from the project directory, and the five-gate preflight
   holds no tree-vs-base comparison (re-confirmed this fire by reading the gate list, not by
   inference).
2. **Exact-tip green is not deterministic** — P2 `RELEASE-2026-12-09-003`: two measured failures of
   the legacy router-spawn arm on product-identical trees, byte-identical commit green on retry. No
   new failure in this window; the tally is carried, not advanced.
3. **No candidate-bound GitReins verdict** — `RELEASE-2026-11-14-002`: 340 `verdict.json` entries
   under `refs/gitreins/history`; **zero** hits for the candidate `776b5474…` and zero for the tip
   `a9d00e6d…`.
4. **First publication not authorized** — P1 `RELEASE-2026-10-22-001` (`pending`, `deferred=true`,
   `defer_review_by=2026-12-20`). 0 local tags, 0 remote tags, 0 Releases.

Were those four cleared, the cut would be **v0.3.0** (pins agree, `CHANGELOG` newest heading
`[0.3.0]`, carried census bump rule minor with 0 breaking markers on an unchanged product tree).

## 1. Identity, tip and carry

- Product root `/home/kara/task-router`; authority remote `origin` =
  `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from that
  URL, not the folder name. Scheduler row `task-router-releng` (project `task-router`,
  `repo_url=local:/home/kara/task-router`) agrees.
- `origin/main` at fetch (21:42Z) = `a9d00e6d3244734069d0a41e08e48bfc5e1a6665` ("chore(board): releng
  sweep 2026-12-09 21-13 — rolling note on the cut gate, audit events on -004 and -11-08-001"), the
  board carrier of the immediately-prior fire.
- Certified candidate carried: `776b54741b4c7eca08beba627a9dbe1bdf552486`.
- Span `776b5474..a9d00e6d` = **8 commits**, changed paths only
  `.coding-hermes/board/{tasks,events}.jsonl` and `docs/releases/evidence/*` — bookkeeping by both
  subject and path.
- Shared checkout `/home/kara/task-router` sits at `9c72a852` — **1 ahead / 44 behind** `origin/main`,
  dirty on `data/tables/model_catalog.jsonl`, `data/tables/models.jsonl`,
  `data/tables/probe_gaps.jsonl` (8/8/1 added lines). Read-only this pass: not fast-forwarded, not
  reconciled, not restored (owner row `RELEASE-2026-12-01-001`). The local-only commit `9c72a852` is
  a board harvest whose rows are present upstream — superseded, not stranded.
- Contention census: no selftest, judge, guard, build, or sibling releng session owns the checkout;
  the two long-running read-only servers persist (`:9391`, `:9093`). Newest
  `.coding-hermes/waves/*.json` manifest remains the 2026-11-26 one — no live wave.

## 2. Product delta — zero, census carried

- `git diff --name-only 776b5474 a9d00e6d -- . ':!releng' ':!.coding-hermes' ':!docs/releases'
  ':!reports'` → **0 paths**.
- Last product movement remains `776b5474` (`fix(router): gateway caller-key 401 is not provider
  health`): 2 paths — `scripts/router_server.py`, `tests/test_circuit_hardening.py`.
- Census carried unchanged from the 19:25 pass over `f04ac474` → `776b5474`: 2198 commits
  (2094 non-merge + 104 merges), feat 160 / fix 361 / perf 10, `breaking_subjects=0`, anchored
  `BREAKING CHANGE` footers 0 → **bump rule minor → v0.3.0**. Not re-run: the product tree is
  byte-identical over the same range, so a re-count would restate it.
- Version pins re-read by the driver this fire: `pyproject.toml` `0.3.0`,
  `task_router/__init__.py` `__version__ = "0.3.0"`, `CHANGELOG.md` newest heading `[0.3.0]`.

## 3. CI truth per SHA

| SHA | run id | status at 21:43Z | note |
|---|---|---|---|
| `a9d00e6d` (tip) | 48407994303 | **in_progress** (24m) | board carrier of the 21-13 fire; exact-SHA receipt pending |
| `5d27934b` | 48407683297 | **in_progress** (26m) | artifact carrier |
| `7baad985` | 48403561140 | **in_progress** (47m) | 20-47 board carrier |
| `b1b2335c` | 48403223285 | **in_progress** (49m) | 20-47 artifact carrier |
| `776b5474` (candidate) | 48348870398 | **completed/success** (attempt 2) | exact-SHA green re-read this fire |

40-run window: **36 completed = 35 success / 1 failure** (`48306387303` on `2cacd8f4`, the arm's red
of record on `RELEASE-2026-12-09-003`); **4 in_progress**, every one a bookkeeping or evidence
carrier whose changed paths are board or `docs/releases/evidence`.

**Measurement moved — queue depth 6 → 4.** The 21-13 pass measured six in flight at 21:16Z; at
21:43Z four are in flight and the oldest (`b1b2335c`, started 20:55:35Z) is at 49 minutes without a
conclusion. Two runs completed green in the interval (`2587e3e8` 48399856272, `cad05c10` 48399600489).
The tip's own exact-SHA gate still does not exist; it certifies a tree already certified via
`776b5474`. Recorded as an audit event on `RELEASE-2026-12-09-004` (measurement moved), not as a new
row.

## 4. Release preflight — re-run fresh at the tip

`scripts/release_driver.py check` at tag `v0.3.0`, base `a9d00e6d…`, in a clean detached worktree
(`/home/kara/.hermes/cache/scratch/releng-tr-2144`, `git status --porcelain` = 0 lines). Exit status
captured without a pipe:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base a9d00e6d3244 is an ancestor of origin/main (a9d00e6d3244)
CHECK PASSED: v0.3.0 is cuttable from … (nothing was written)
```

Gate list is version pins → clean tree → local tag → remote tag → base ancestry. It contains no
comparison between the tree the build runs in and the base the tag will point at — exactly the
`RELEASE-2026-12-09-001` defect. The cut verb was cited, not invoked: it builds and can publish, and
this is a verify-only pass.

## 5. Release layers — absent

- Local tags: **0**. Remote tags: **0** (`git ls-remote --tags origin`, 0 lines). Releases: **0**
  (forge API `releases` → length 0). No draft, no prerelease, no assets; nothing to re-hash and no
  local/remote tag divergence to reconcile.
- Consistent with `RELEASE-2026-11-14-001` (v0.2.0 shipped in-tree at `f04ac474` but never tagged)
  and the owner gate on `RELEASE-2026-10-22-001`.

## 6. Candidate-bound verdicts

- `refs/gitreins/history` is present (2 refs); it holds 340 `verdict.json` files, newest history dirs
  from 2026-11-25/26.
- `git grep -l 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → **0 files**; same
  for the tip `a9d00e6d3244734069d0a41e08e48bfc5e1a6665` → **0 files**.
- No verdict within 13 days of the tip; `RELEASE-2026-11-14-002` stays open.

## 7. Deployment staleness (TR-255 class)

`:9391/health` at 21:44:02Z:

```
{"status": "ok", "service": "task-router/1.0", "commit": "cb40a823ea08", "stale": true,
 "code": {"loaded_commit": "cb40a823ea08", "loaded_at": "2026-12-07T16:07:12+00:00",
          "repo_commit": "9c72a8524344", "stale": true, "error": null},
 "registry": {"models": 2398, "newest_valid_from": "2026-12-09", "age_days": 0},
 "probe": {"age_minutes": 67.7, "providers": 29,
           "provider_status_counts": {"DOWN": 16, "OK": 10, "DISABLED": 3}}}
```

- Servers alive; `stale=true` against `repo_commit` taken from the shared checkout's HEAD
  (`9c72a852`, itself behind). Loaded code dates from 2026-12-07T16:07Z.
- Distance from loaded `cb40a823` to tip `a9d00e6d`: **69 commits, 4 of which touch `*.py`**. The
  stale premise moved only marginally since the 21:19Z audit event (67 → 69); no second event filed
  this fire — the row `RELEASE-2026-11-08-001` (P2, unconsumed stale flag) already carries the
  measurement.
- `:9093/health` → `{"error": "not found"}` (listener up, route absent); `:9092` → HTTP 000
  (connection refused). Consistent with `RELEASE-2026-12-09-002`; carried unchanged.

## 8. Host headroom

- `/` 1.8T, 1.5T used, **261G free, 86%** (prior fire 262G / 85%). `RELEASE-2026-11-14-004`'s 97%
  premise remains superseded at this reading.
- load average 6.58 / 6.91 / 6.38, uptime 18 days 20h 52m. **87 registered git worktrees** on this
  repo — many prunable November-lane trees; not reaped by this pass (destructive, not verify-only).

## 9. Board census

`git show origin/main:.coding-hermes/board/tasks.jsonl` (642 rows): complete 396, pending 205,
done 11, superseded 9, blocked 8, review 6, todo 3, failed 3, closed 1. RELEASE-family rows: **19
(16 pending, 3 complete)** — unchanged in count and status by this carrier.

Carried correction of record: the 2026-12-09 01-03 fire's §8 claim that `RELEASE-2026-12-08-001`
was parked `blocked` never landed — the remote row reads `pending`, `updated_at 2026-12-08T15:11:07Z`.
The 19-25 fire's audit event correcting that claim is present on the row; this pass does not re-file
it.

## 10. Lane hygiene — prior fire's delivery receipt absent

The 21-13 fire minted `/releng/ticks/task-router-releng-2026-12-09-21-13-09/pass-01` at 21:21:22Z
but minted **no `pass-01-delivery` sibling**; the family's other recent fires carry the pair. Its
delivery to the lane thread is therefore **unverified** — not claimed either way. This pass mints both
keys for its own tick.

## 11. Lineage

- Continues the per-tick `pass-01` grammar of the family under namespace `task-router`
  (`/releng/ticks/<tick-id>/pass-01`). Predecessor: tick `task-router-releng-2026-12-09-21-13-09`
  (artifact `docs/releases/evidence/RELEASE-2026-12-09-2113-readiness.md`, carrier `5d27934b`, board
  carrier `a9d00e6d`). No numbered `pass-NN` series exists in this family — every sibling is
  `pass-01` under its own tick path.
- Artifact series is a lower bound on fires (carrier-less passes mint keys only); this artifact is the
  ordinal of record for its interval.

## 12. Writes

Completed before this artifact was committed:

1. This artifact, committed in a detached worktree at `a9d00e6d` and pushed to `origin/main`
   (evidence carrier).

Planned after it (labels are deliberate — not yet verified):

2. Board carrier: audit event on `RELEASE-2026-12-09-004` (queue depth 6 → 4, oldest 49 min);
   rolling note appended to `RELEASE-2026-10-22-001`; no status changes, no new row.
3. DuckBrain keys `/releng/ticks/task-router-releng-2026-12-09-21-39-08/pass-01` and
   `/releng/ticks/task-router-releng-2026-12-09-21-39-08/pass-01-delivery`, namespace
   `task-router`, domain `event`.
4. Delivery report to the lane thread `telegram:-1003310984808:137810`.

No tag, no Release, no package artifact, no service mutation, no version edit.

Measured by tick `task-router-releng-2026-12-09-21-39-08`
