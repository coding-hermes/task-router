# Task-router release readiness — 2026-12-09 21:13 tick

Measured 2026-12-09 21:14–21:22Z by tick `task-router-releng-2026-12-09-21-13-09`.

Live probes this fire: `git fetch origin --prune` and product-path diff at 21:14Z; `gh run list`
+ per-SHA check-runs + 40-run census at 21:16Z; release-driver `check` in a clean detached worktree
at the tip at 21:18Z; `/health` on :9391, `:9093/health`, `:9092` at 21:16Z; `df`/`uptime`/
`git worktree list`/proc-cwd census at 21:17Z; GitReins ref search at 21:17Z; board and events read
from `git show origin/main:...` at 21:15Z.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact, no service
mutation, no worker dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision — NO CUT (carry)

Product tree **identical** to the certified candidate `776b5474`
(`git diff --name-only 776b5474 7baad985 -- . ':!releng' ':!.coding-hermes' ':!docs/releases'
':!reports'` → **0 paths**). Candidate exact-SHA CI is **terminal green** (run `48348870398`
attempt 2, check-run `148587877869`, completed/success 20:21:04Z). The repository's own driver
preflight was re-run fresh at the new tip `7baad985` and passed all five mechanical gates
(EXIT=0, nothing written).

Blocker order is unchanged and all four remain open:

1. **Release tooling can build one tree and tag another** — P1 `RELEASE-2026-12-09-001`: the
   driver's cut verb tags `--base` while building from the project directory, and its gate list
   holds no tree-vs-base comparison. (Re-confirmed this fire by reading the preflight gate list:
   five checks, none compares build source to the tagged base.)
2. **Exact-tip green is not deterministic** — P2 `RELEASE-2026-12-09-003`: two measured failures of
   `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`
   on product-identical trees, byte-identical commit green on the retry. No rate claimed from two
   instances; the tally is carried, not advanced (no new failure in this window).
3. **No candidate-bound GitReins verdict** — `RELEASE-2026-11-14-002`: 340 `verdict.json` entries
   under `refs/gitreins/history`, newest history dir `2026-11-26/df0d320f`, **zero** hits for the
   tip `7baad985…` or the candidate `776b5474…`.
4. **First publication not authorized** — P1 `RELEASE-2026-10-22-001` (`pending`, `deferred=true`,
   `defer_review_by=2026-12-20`), owner-gated by AC #1. 0 local tags, 0 remote tags, 0 Releases;
   `ci.yml` has no tag trigger.

Were those four cleared, the cut would be **v0.3.0** (pins agree, `CHANGELOG` newest heading
`[0.3.0]`, census bump rule minor with 0 breaking markers — carried on an unchanged product tree).

## 1. Identity, tip and carry

- Authority remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge
  `coding-hermes/task-router` derived from that URL, not the folder name.
- `origin/main` at fetch (21:14Z) = `7baad9859d31924569c21fc34415c7aa0382ad9e` ("chore(board):
  releng sweep 2026-12-09 20-47 — file RELEASE-2026-12-09-004, audit event on -003, rolling note on
  the cut gate"). Two commits since the 20-47 fire's measured tip `2587e3e8`: `b1b2335c`
  (artifact) and `7baad985` (board). Changed paths across that span: `.coding-hermes/board/tasks.jsonl`,
  `.coding-hermes/board/events.jsonl`, `docs/releases/evidence/RELEASE-2026-12-09-2047-readiness.md`
  — bookkeeping by both subject and path.
- Certified candidate carried: `776b54741b4c7eca08beba627a9dbe1bdf552486`.
- Shared checkout `/home/kara/task-router` sits at `9c72a852` — **1 ahead / 42 behind** `origin/main`,
  dirty on `data/tables/model_catalog.jsonl`, `data/tables/models.jsonl`,
  `data/tables/probe_gaps.jsonl`. Read-only this pass: not fast-forwarded, not reconciled (owner
  `RELEASE-2026-12-01-001`). The local-only commit `9c72a852` is a board harvest whose rows are
  present upstream — superseded, not stranded.
- Contention census (proc-cwd sweep, own shell excluded): only the repo's two long-running
  read-only servers own the checkout (PID 1685976 on :9391, PID 2166934 on :9093). No selftest,
  judge, guard, build, or sibling releng process. Newest `.coding-hermes/waves/*.json` manifest is
  `task-router-foreman-2026-11-26-14-08-39.json` (13 days old) — no live wave.

## 2. Product delta — zero, census carried

- `git diff --name-only 776b5474 7baad985 -- . ':!releng' ':!.coding-hermes' ':!docs/releases' ':!reports'`
  → **0 paths** (exit 0).
- Last product movement remains `776b5474` (`fix(router): gateway caller-key 401 is not provider
  health`): 2 paths — `scripts/router_server.py`, `tests/test_circuit_hardening.py`.
- Census carried unchanged from the 19:25 pass over `f04ac474` → `776b5474`: 2198 commits
  (2094 non-merge + 104 merges), feat 160 / fix 361 / perf 10, `breaking_subjects=0`, anchored
  `BREAKING CHANGE` footers 0 → **bump rule minor → v0.3.0**. Not re-run: the product tree is
  byte-identical and a re-count over the same range would only restate it.
- Version pins re-read by the driver this fire: `pyproject.toml` `0.3.0`,
  `task_router/__init__.py` `__version__ = "0.3.0"`, `CHANGELOG.md` newest heading `[0.3.0]`.

## 3. CI truth per SHA

`gh run list` / `gh api .../actions/runs?per_page=40`, read 21:16Z.

| SHA | run id | status at 21:16Z | note |
|---|---|---|---|
| `7baad985` (tip) | 48403561140 | **in_progress** (19m) | board carrier of the 20-47 fire; exact-SHA receipt pending |
| `b1b2335c` | 48403223285 | **in_progress** (21m) | artifact carrier |
| `2587e3e8` | 48399856272 | **in_progress** (39m) | 20-29 correction carrier |
| `cad05c10` | 48399600489 | **in_progress** (40m) | board carrier |
| `182f69b0` | 48399341288 | **in_progress** (41m) | artifact carrier |
| `3f6edf58` | 48397586019 | **in_progress** (50m) | 19-25 artifact carrier |
| `776b5474` (candidate) | 48348870398 | **success** (attempt 2, 20:21:04Z) | attempt 1 was failure |

40-run window: **34 completed = 33 success / 1 failure** (`48306387303` on `2cacd8f4`, the arm's
red of record on `RELEASE-2026-12-09-003`); **6 in_progress**, every one a bookkeeping or evidence
carrier whose diff is `.coding-hermes/board/*` or `docs/releases/evidence/*`.

**New measurement this fire — queue depth moved 4 → 6.** The 20-47 pass measured four runs in
flight at 20:52Z; at 21:16Z six are in flight simultaneously and the oldest (`3f6edf58`, started
20:25:59Z) is at 50 minutes without a conclusion. The tip's own exact-SHA gate therefore does not
exist yet, and it certifies a tree that was already certified via `776b5474`. Carried as an audit
event on `RELEASE-2026-12-09-004` (measurement moved), not as a new row.

The candidate's green stays **terminal and exact-SHA**. A carrier's green is not the product's CI;
the product binding is `776b5474`. No failure rate is claimed from two arm instances.

## 4. Release preflight — re-run fresh at the tip

`scripts/release_driver.py check --tag v0.3.0 --base 7baad985…` in a clean detached worktree at
`/home/kara/.hermes/cache/scratch/releng-tr-2116` (`git status --porcelain` = 0 lines). Exit status
captured without a pipe:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 7baad9859d31 is an ancestor of origin/main (7baad9859d31)
CHECK PASSED: v0.3.0 is cuttable from … (nothing was written)
```

The gate list is version pins → clean tree → local tag → remote tag → base ancestry. It contains no
comparison between the tree the build runs in and the base the tag will point at, which is exactly
the `RELEASE-2026-12-09-001` defect. The `cut` verb's own checks were not invoked (that verb builds
and can publish; a verify-only pass cites it, it does not run it).

## 5. Release layers — absent

- Local tags: **0** (`git tag` empty). Remote tags: **0** (`git ls-remote --tags origin` empty, and
  `gh api .../tags` → 0). Releases: **0** (`gh api .../releases` → 0). No draft, no prerelease, no
  assets, therefore nothing to re-hash and no tag/forge divergence to reconcile.
- Consistent with `RELEASE-2026-11-14-001` (v0.2.0 shipped in-tree at `f04ac474` but untagged) and
  the owner gate on `RELEASE-2026-10-22-001`.

## 6. Candidate-bound verdicts

- `refs/gitreins/history` holds 1 ref carrying **340** `verdict.json` files; newest history dirs
  `2026-11-25/d314eba8`, `2026-11-26/7caab936`, `2026-11-26/df0d320f`.
- `git grep -l 7baad9859d31924569c21fc34415c7aa0382ad9e refs/gitreins/history` → no hits.
  Same for the candidate `776b54741b4c7eca08beba627a9dbe1bdf552486` → no hits.
- No verdict exists within 13 days of the tip; `RELEASE-2026-11-14-002` stays open. Carried, not
  re-filed.

## 7. Deployment staleness (TR-255 class)

`:9391/health` (read-only router server, mode `read-only`) at 21:16Z:

```
{"status": "ok", "service": "task-router/1.0", "commit": "cb40a823ea08", "stale": true,
 "code": {"loaded_commit": "cb40a823ea08", "loaded_at": "2026-12-07T16:07:12+00:00",
          "repo_commit": "9c72a8524344", "stale": true, "error": null},
 "registry": {"models": 2398, "newest_valid_from": "2026-12-09", "age_days": 0},
 "probe": {"age_minutes": 40.2, "providers": 29,
           "provider_status_counts": {"DOWN": 16, "OK": 10, "DISABLED": 3}}}
```

- Servers are alive and self-report `stale=true` against `repo_commit` taken from the shared
  checkout's HEAD (`9c72a852`, itself stale). Loaded code is from 2026-12-07T16:07Z.
- Distance from loaded `cb40a823` to tip `7baad985`: **67 commits, of which 2 touch `*.py`**
  (`776b5474` router 401 fix, `5bcdf018` data-sweep/alias change). The stale severity is therefore
  small in code terms but unresolved: nothing consumes the flag (`RELEASE-2026-11-08-001`).
- The row's recorded premise has MOVED: it names loaded `9d1bf7c`, 133 commits behind HEAD
  `e304776`; measured now loaded `cb40a823`, 67 behind `7baad985`. Recorded as an audit event on
  `RELEASE-2026-11-08-001`, status untouched — a restart happened without the row being updated,
  and the unconsumed-flag defect is unchanged.
- `:9093/health` → `{"error": "not found"}` (listener up, route absent); `:9092` → connection
  refused (curl exit, HTTP 000). Consistent with `RELEASE-2026-12-09-002` (tailnet read-only front
  is a socat listener with no live server); carried unchanged.

## 8. Host headroom

- `/` 1.8T, 1.5T used, **262G free, 85%** — improved from the 97% recorded on
  `RELEASE-2026-11-14-004`; the row's premise no longer holds at this reading.
- load average 5.39 / 6.47 / 6.40, uptime 18 days 20h. 68 registered git worktrees on this repo,
  many prunable and stale from November lanes; not reaped by this pass (destructive, not
  verify-only).

## 9. Board census

`git show origin/main:.coding-hermes/board/tasks.jsonl` (642 rows): complete 396, pending 205,
done 11, superseded 9, blocked 8, review 6, failed 3, todo 3, closed 1. RELEASE-family rows: 19
(16 pending, 3 complete) — unchanged in count by this carrier; no row changes status.

## 10. What this pass wrote

- This artifact (evidence carrier).
- Rolling note appended to `RELEASE-2026-10-22-001` (the cut contract row).
- Audit event on `RELEASE-2026-12-09-004`: queue depth 4 → 6 in-flight full-suite runs, oldest at
  50 min, all on bookkeeping trees.
- Audit event on `RELEASE-2026-11-08-001`: stale-flag premise moved (`9d1bf7c`/133 → `cb40a823`/67).
- No new RELEASE row: nothing measured here is a new defect class, and every finding maps to an
  existing owner (`-001` tooling, `-003` arm, `-004` queue, `-11-14-002` verdict, `-11-08-001`
  staleness, `-10-22-001` authorization).

Measured by tick `task-router-releng-2026-12-09-21-13-09`
