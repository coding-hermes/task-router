# Task-router release readiness — 2026-12-09 22:26 tick

Measured 2026-12-09 22:29–22:45Z by tick `task-router-releng-2026-12-09-22-26-34`.

Live probes this fire: `git fetch origin --no-tags` and the product-path diff at 22:30Z; hosted
run list plus per-SHA conclusions at 22:31Z; release-driver `check` in a clean detached worktree at
the tip, then `build` at 22:34–22:37Z; wheel install into a fresh venv at 22:37Z; `ls-remote --tags`,
the Releases API and the GitReins ref search at 22:31Z; `/health` on `:9391`, `:9093/health` and a
`:9092` connect at 22:32Z; `df`/`uptime`/worktree count at 22:34Z; board and rows read from
`git show origin/main:...` at 22:35Z.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no service mutation, no worker
dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision — NO CUT (carry; one blocker added, one measurement moved)

The product tree at the tip is **identical** to the certified candidate `776b5474`
(`git diff --name-only 776b5474 ca3879c8 -- . ':!releng' ':!.coding-hermes' ':!docs/releases'
':!reports'` → **0 paths**, exit 0), and the candidate's exact-SHA hosted run `48348870398` is
terminal green. The repository's own driver preflight was re-run fresh at the new tip and passed all
five mechanical gates. The cut is still blocked, now by five items:

1. **First publication not authorized** — P1 `RELEASE-2026-10-22-001` (`pending`, `deferred=true`,
   `defer_review_by=2026-12-20`). 0 local tags, 0 remote tags, 0 Releases: the channel is unused, so
   silence is UNCUT.
2. **Release tooling can build one tree and tag another** — P1 `RELEASE-2026-12-09-001`. Re-read at
   the tip: the build verb packs the project directory while the cut verb tags its own `--base`, and
   the five-gate preflight compares neither against the other.
3. **The documented build verb cannot run on this host's interpreters** — **new this fire**, P2
   `RELEASE-2026-12-09-005`. The driver imports the PEP 517 backend in-process; both `python3` and
   the repository's own `.venv` refuse with exit 3 (`setuptools is not importable`), so the only
   publish path stops before it produces an artifact. The build itself is sound: with a scratch venv
   carrying the declared backend it produced both artifacts and verified digests (§4).
4. **Exact-tip green is not deterministic** — P2 `RELEASE-2026-12-09-003`: two measured failures of
   the legacy router-spawn arm on product-identical trees, byte-identical commit green on retry. No
   new failure in this window; the tally is carried, not advanced.
5. **No candidate-bound GitReins verdict** — `RELEASE-2026-11-14-002`: 340 `verdict.json` entries in
   the history ref; **zero** hits for `776b5474…` and zero for the tip `ca3879c8…`.

Were those five cleared, the cut would be **v0.3.0** (pins agree, `CHANGELOG` newest heading
`[0.3.0]`, carried census bump rule minor, 0 breaking markers, unchanged product tree).

## 1. Identity, tip and carry

- Product root `/home/kara/task-router`; authority remote `origin` =
  `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from that
  URL, not the folder name. Lane row `task-router-releng` (`repo_url=local:/home/kara/task-router`)
  agrees; board symlink from the lane stand-in resolves into this repository's board.
- `origin/main` at fetch (22:30Z) =
  `ca3879c8943681ecb591dd24af8a470ef112d397` ("chore(board): releng sweep 2026-12-09 21-39 — audit
  event on -004, rolling note on the cut gate"), the board carrier of the immediately-prior fire.
- Certified candidate carried: `776b54741b4c7eca08beba627a9dbe1bdf552486`.
- Span `776b5474..ca3879c8` = **4 commits** (`5d27934b`, `a9d00e6d`, `8bcd0611`, `ca3879c8`), changed
  paths only `.coding-hermes/board/{tasks,events}.jsonl` and `docs/releases/evidence/*` —
  bookkeeping by both subject and path.
- Shared checkout `/home/kara/task-router` sits at `9c72a852` — **1 ahead / 46 behind** `origin/main`
  (the local-only harvest commit is not an ancestor of origin; its rows are present upstream, so it
  is superseded, not stranded), dirty on `data/tables/model_catalog.jsonl`,
  `data/tables/models.jsonl`, `data/tables/probe_gaps.jsonl`. Read-only this pass: not
  fast-forwarded, not reconciled, not restored (owner row `RELEASE-2026-12-01-001`).
- Contention census: four repo-cwd owners, none a runner — `1685976` (`:9391` read-only server,
  2d06h), `2166934` (`:9093` web UI, 7d03h), `698633` (a `bash` child of a hermes wrapper, 45m, no
  child runner), and `1465392` which had vanished before attribution. No guard, test binary, build,
  judge, or sibling releng session owns the checkout. Newest `.coding-hermes/waves/*.json` manifest
  remains the 2026-11-26 one and names no worktree — no live wave.

## 2. Product delta — zero, census carried

- `git diff --name-only 776b5474 ca3879c8 -- . ':!releng' ':!.coding-hermes' ':!docs/releases'
  ':!reports'` → **0 paths**, exit 0.
- Last product movement remains `776b5474` (`fix(router): gateway caller-key 401 is not provider
  health`): 2 paths, `scripts/router_server.py` and `tests/test_circuit_hardening.py`.
- Census carried unchanged from the 19:25 pass over `f04ac474` → `776b5474`: 2198 commits (2094
  non-merge + 104 merges), feat 160 / fix 361 / perf 10, `breaking_subjects=0`, anchored
  `BREAKING CHANGE` footers 0 → **bump rule minor → v0.3.0**. Not re-run: the product tree is
  byte-identical over the same range, so a re-count would restate it.
- Version pins re-read by the driver this fire: `pyproject.toml` `0.3.0`,
  `task_router/__init__.py` `__version__ = "0.3.0"`, `CHANGELOG.md` newest heading `[0.3.0]`, and the
  requested tag `v0.3.0` agreeing with all three.

## 3. CI truth per SHA

| SHA | run id | state at 22:31Z | note |
|---|---|---|---|
| `ca3879c8` (tip) | 48412946242 | **in_progress** (45m) | 21-39 board carrier; exact-SHA receipt pending |
| `8bcd0611` | 48412773045 | **in_progress** (46m) | 21-39 artifact carrier |
| `a9d00e6d` | 48407994303 | **completed/success** | was in_progress at the 21-39 fire — moved green |
| `5d27934b` | 48407683297 | **completed/success** | was in_progress — moved green |
| `7baad985` | 48403561140 | **completed/success** | was in_progress (47m) — moved green |
| `b1b2335c` | 48403223285 | **completed/success** | was in_progress (49m) — moved green |
| `776b5474` (candidate) | 48348870398 | **completed/success** | exact-SHA green (attempt 2), carried |

15-run window: **13 completed = 13 success / 0 failure**, 2 in progress (both this pass's
predecessor carriers). **Measurement moved — queue depth 4 → 2**, and all four runs the 21-39 pass
left in flight resolved green. No new failure of the flaky arm in this window; the carried 2F tally
on `RELEASE-2026-12-09-003` is unchanged, not advanced.

## 4. Release preflight, build and install — all three exercised

`scripts/release_driver.py check` at tag `v0.3.0`, base `ca3879c8…`, in a clean detached worktree
(`/home/kara/.hermes/cache/scratch/releng-tr-2233`, `git status --porcelain` = 0 lines). Exit status
captured without a pipe:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base ca3879c89436 is an ancestor of origin/main (ca3879c89436)
CHECK PASSED: v0.3.0 is cuttable from … (nothing was written)
```

Gate list is version pins → clean tree → local tag → remote tag → base ancestry. It still contains no
comparison between the tree the build runs in and the base the tag will point at (`-09-001`).

**Build (new this fire).** The driver's build verb imports `setuptools.build_meta` in-process, and
`pyproject` declares that backend only under `[build-system].requires` — not as a runtime extra.
Result on this host:

- `python3 scripts/release_driver.py build` → **exit 3**, "setuptools is not importable — the PEP 517
  build backend is required".
- The repository's own `.venv/bin/python` (uv-created, no setuptools) → **exit 3**, identical wording.
  The message's own advice ("python3.11 venvs bundle it") is false for a uv venv, so this is the
  documented path failing, not a hand-rolled one. Filed as `RELEASE-2026-12-09-005`.
- With a scratch venv whose only addition is the declared backend, the same verb → **BUILD OK**,
  2 artifacts + SHA256SUMS written to `/home/kara/.hermes/cache/scratch/releng-tr-2233-dist`, digests
  recomputed:
  `d285b04dc2a7908e6955a4775280ae5dd41f90e45aefe7fbbfcc113c1577398e task_router-0.3.0-py3-none-any.whl`,
  `3fa3bd053f52f4614e8e9e1558d760a8eb51eaab272cf938ca2831fc20c55a39 task_router-0.3.0.tar.gz`.

**Install (new this fire).** The wheel resolves into an empty venv (`--no-deps`, runtime is
stdlib-only by design) and the advertised entry point works:

- `import task_router` → `0.3.0`.
- The console script installs as **`router`** (not `task-router`) and `router --help` lists its
  command surface (chain-run, circuit, decide, metrics, probe, seed, server, spawn, status, validate,
  web, …). Entry-point name matches `[project.scripts]`.

The built tree is the tip tree, which is product-identical to the certified candidate, so these
artifacts describe the candidate. Nothing was published.

## 5. Release layers — absent

- Local tags: **0**. Remote tags: **0** (`git ls-remote --tags origin`, 0 lines). Releases: **0**
  (forge Releases API, empty). No draft, no prerelease, no asset; nothing to re-hash and no
  local/remote tag divergence to reconcile.
- Consistent with `RELEASE-2026-11-14-001` (v0.2.0 shipped in-tree at `f04ac474` but never tagged)
  and the owner gate on `RELEASE-2026-10-22-001`.

## 6. Candidate-bound verdicts

- `refs/gitreins/history` present (one ref); `git ls-tree -r` finds **340** `verdict.json` entries.
- `git grep -l 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history -- '*/verdict.json'`
  → **exit 1, 0 files**; same for `ca3879c8943681ecb591dd24af8a470ef112d397` → **exit 1, 0 files**.
- No verdict within 13 days of the tip; `RELEASE-2026-11-14-002` stays open. Dogfood remains the
  records-only `dogfood-20261201-03-03-09-fire13` and the newest QA battery binds an ancestor
  (`d40a4de6`), not the candidate — both carried, neither release-grade.

## 7. Deployment staleness and data-plane freshness (measurement moved)

`:9391/health` at 22:32:27Z, `mode=read-only`:

- Loaded code `cb40a823ea08` since 2026-12-07T16:07:12Z; `repo_commit` is taken from the shared
  checkout's HEAD (`9c72a852`), so `stale=true` is partly a property of that lagging checkout.
  Distance loaded→tip is now **71 commits, 2 of them touching `*.py`** (pattern `"*.py"`; the 21-39
  pass's "4 code commits" used a different pathspec — the two are not comparable). Owning row
  `RELEASE-2026-11-08-001` (P2) already carries the class; no second event filed.
- **New measurable state: the service's own gate is now INVALID.** `registry_state=stale`,
  `gate.valid=false`, sole failed check `freshness` — "models.jsonl is 90126s newer than registry.json"
  (registry 34.3h old, tables 9.3h old, content_match false). The 2026-12-09 01-03 pass measured
  `registry_state=ok`. Serving is not degraded (`served_stale=0`, data-cache hit rate 1.0, 2398
  models, newest `valid_from` today), but `/health` advertises a failed freshness gate.
- `data_cache.reload_errors` moved 6 → **12**, last error
  `No such file or directory: .../data/tables/models.jsonl` — a reload racing the seed's table
  rewrite. Reported as an audit event on `TR-374` (the row that owns exporting/alarming on exactly
  these data-plane health figures), not as a new row.
- `:9093/health` → `{"error": "not found"}` (listener up, route absent); `:9092` → connect refused
  (HTTP 000). Carried unchanged under `RELEASE-2026-12-09-002`.

## 8. Host headroom

- `/` 1.8T, 1.5T used, **259G free, 86%** (prior fire 261G / 86%). `RELEASE-2026-11-14-004`'s 97%
  premise stays superseded at this reading.
- load average 6.20 / 5.42 / 5.54, uptime 18 days 21h 41m. **86 registered git worktrees** on this
  repo (prior 87). Not reaped here: destructive, and this lane is verify-only.

## 9. Board census

`git show origin/main:.coding-hermes/board/tasks.jsonl` (642 rows): complete 396, pending 205,
done 11, superseded 9, blocked 8, review 6, todo 3, failed 3, closed 1. RELEASE-family rows: **19
(16 pending, 3 complete)** — unchanged in count; this carrier adds one pending row (`-09-005`) and
changes no status.

## 10. Lane hygiene

The 21-39 fire minted both `pass-01` and `pass-01-delivery`; the 21-13 fire before it minted only
`pass-01`, so its delivery stays **unverified** (carried from the prior artifact, not re-claimed
either way). This pass mints both keys for its own tick.

## 11. Lineage

- Continues the per-tick `pass-01` grammar of the family under namespace `task-router`
  (`/releng/ticks/<tick-id>/pass-01`). No numbered `pass-NN` series exists in this family — every
  sibling is `pass-01` under its own tick path, so the artifact series is a lower bound on fires.
- Predecessor: tick `task-router-releng-2026-12-09-21-39-08` (artifact
  `docs/releases/evidence/RELEASE-2026-12-09-2139-readiness.md`, carrier `8bcd0611`, board carrier
  `ca3879c8`).

## 12. Writes

Completed before this artifact was committed:

1. This artifact, committed in a detached worktree at `ca3879c8` and pushed to `origin/main`
   (evidence carrier).

Planned after it (labels deliberate — not yet verified):

2. Board carrier: new row `RELEASE-2026-12-09-005` (build backend unavailable on fresh
   interpreters); audit event on `RELEASE-2026-12-09-004` (queue depth 4 → 2, all four prior
   in-flight runs green); audit event on `TR-374` (serving gate now reports a failed freshness
   check); rolling note appended to `RELEASE-2026-10-22-001`. No status changes.
3. DuckBrain keys `/releng/ticks/task-router-releng-2026-12-09-22-26-34/pass-01` and
   `.../pass-01-delivery`, namespace `task-router`, domain `event`.
4. Delivery report to the lane thread `telegram:-1003310984808:137810`.

No tag, no Release, no package publication, no service mutation, no version edit, no worker
dispatch.

Measured by tick `task-router-releng-2026-12-09-22-26-34`
