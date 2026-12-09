# Task-router release readiness — 2026-12-09 20:29 tick

Measured 2026-12-09 20:29–20:36Z by tick `task-router-releng-2026-12-09-20-29-04`.

Live probes this fire: `git fetch` + product-path diffs at 20:30Z; release-driver `check` in a clean
detached worktree at the tip at 20:32Z; `gh run list` / `--commit` per-SHA reads at 20:31–20:34Z;
`/health` on :9391 and loopback probes on :9093/:9092 at 20:30Z; GitReins ref search at 20:32Z; board
and events read from `git show origin/main:...` at 20:31–20:33Z; the lane's delivery target resolved
live from the scheduler projects API at 20:33Z.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact, no service
mutation, no worker dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision — NO CUT (carry)

The product tree is **identical** to the 19:25 pass's candidate `776b5474`, whose exact-tip CI is
**terminal green on attempt 2** (run `48348870398`, 20:21:05Z). The only commit after it is the 19:25
evidence carrier `3f6edf58`, which touches no product path. Everything the 19:25 pass measured on the
product is therefore carried with its binding intact; this fire re-measures the pieces that are
time-sensitive or cheap, and re-runs the repository's own preflight fresh at the tip.

Blocker order — unchanged from 19:25, all four still open:

1. **Release tooling can build one tree and tag another** — open P1 `RELEASE-2026-12-09-001`
   (structural: the driver's cut verb tags `--base` while building from the project dir; its check
   gate list holds no tree-vs-base comparison).
2. **Exact-tip green is not deterministic** — `776b5474` went failure → success across two attempts of
   the same commit; `RELEASE-2026-12-09-003` (P2, owner foreman) stays open on its acceptance: a
   deterministic fix plus a fresh full-suite green.
3. **No candidate-bound GitReins verdict** — `RELEASE-2026-11-14-002`; 340 `verdict.json` entries under
   `refs/gitreins/history`, zero hits for the tip or for `776b5474`.
4. **First publication not authorized** — `RELEASE-2026-10-22-001` (`pending`, `deferred=true`,
   `defer_review_by=2026-12-20`); 0 local tags, 0 remote tags, 0 Releases; `ci.yml` has no tag trigger.

Were those cleared the cut would be **v0.3.0**: pins agree, `CHANGELOG` newest heading `[0.3.0]`,
census bump rule minor with 0 breaking markers (carried on an unchanged product tree).

## 1. Identity, tip and carry

- Authority remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge
  `coding-hermes/task-router` derived from that URL, not from the folder name.
- `origin/main` at fetch (20:30Z) = `3f6edf58529014aabcd9f159c6ef35bd1887c86b` — the 19:25 evidence
  carrier; its only changed paths against `776b5474` are `docs/releases/evidence/RELEASE-2026-12-09-1925-readiness.md`
  and `.coding-hermes/board/events.jsonl`.
- Certified candidate carried: `776b54741b4c7eca08beba627a9dbe1bdf552486` (exact-tip terminal green,
  run `48348870398` attempt 2).
- Shared checkout `/home/kara/task-router` sits at `9c72a852` — **1 ahead / 37 behind** `origin/main`,
  dirty on `data/tables/model_catalog.jsonl`, `data/tables/models.jsonl`, `data/tables/probe_gaps.jsonl`.
  Read-only this pass; not fast-forwarded and not reconciled (owner `RELEASE-2026-12-01-001`).
  The local-only commit `9c72a852` is a board harvest whose row set is **fully present upstream**
  (0 row ids exist only locally; `RELEASE-2026-12-09-001` is at `origin/main` with a later
  `updated_at`), i.e. superseded rather than stranded work.
- Contention census (`scripts/contention-census.sh`): the only repo-CWD process owners are the repo's
  two long-running read-only servers (PIDs 1685976 on :9391, 2166934 on :9093) plus this pass's own
  shell. No selftest, judge, guard, build or sibling releng session owns the checkout. Newest wave
  manifest is from 2026-11-26 and names no worktree.

## 2. Product delta — zero, carried census

- `git diff --name-only 776b5474 3f6edf58 -- . ':!releng' ':!.coding-hermes' ':!docs/releases' ':!reports'`
  → **0 paths**.
- The last product movement remains `776b5474` (`fix(router): gateway caller-key 401 is not provider
  health`): 2 paths — `scripts/router_server.py`, `tests/test_circuit_hardening.py` — the first
  product-path change since `080f10a3`.
- Census carried unchanged from the 19:25 pass over `f04ac474` → `776b5474`: 2198 commits (2094
  non-merge + 104 merges), feat 160 / fix 361 / perf 10, `breaking_subjects=0`, anchored
  `BREAKING CHANGE` footers 0 → **bump rule minor → v0.3.0**. Not re-run: the product tree is
  byte-identical, and a re-count on the same range would only restate it.
- Version pins re-read at the tip worktree: `pyproject.toml` `0.3.0`, `task_router/__init__.py`
  `__version__ = "0.3.0"`, `CHANGELOG.md` newest heading `## [0.3.0] - 2026-11-22`.

## 3. CI truth per SHA

`gh run list --repo coding-hermes/task-router`, read 20:31–20:34Z.

| SHA | run id | status at 20:34Z | note |
|---|---|---|---|
| `3f6edf58` (tip) | 48397586019 | **in_progress** (created 20:25:59Z) | bookkeeping carrier; receipt re-taken at delivery |
| `776b5474` (candidate) | 48348870398 | **success** (attempt 2, 20:21:05Z) | attempt 1 on the same commit was **failure** — nondeterministic arm |
| `30f293ca` | 48345344072 | success | |
| `a13eadf3` | 48344817215 | success | |
| `c94c3ec4` | 48344497938 | success | |
| `2c5c58f8` | 48328615879 | success | older red of record on this arm was `48306387303` |

30-run window (read 20:34Z, completed only): **28 success / 1 failure** — the single failure is
`2cacd8f4` (`48306387303`, 12:53Z), the arm's red of record on `RELEASE-2026-12-09-003`; the tip run is
the only in-flight entry. The `776b5474` 1F→1P pair is a nondeterministic arm, not a standing product
regression, and this pass does **not** claim a failure rate from it.

The candidate's green is **terminal and exact-SHA**; the tip's own carrier run was still in progress at
record time. A carrier's green is not the product's CI — the product binding is `776b5474`.

## 4. Release preflight — re-run fresh at the tip

`scripts/release_driver.py check` in a clean detached worktree at
`/home/kara/.hermes/cache/scratch/releng-tr-2029` (`git status --porcelain` = 0 lines), exit status
captured without a pipe:

```
EXIT=0
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 3f6edf585290 is an ancestor of origin/main (3f6edf585290)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/releng-tr-2029 (nothing was written)
```

Two limits restated, because a green preflight invites over-reading: the driver does not consult CI at
all (green-on-SHA is a separate manual step in its runbook), and it does not compare the tree it would
build against `--base` — that is open P1 `RELEASE-2026-12-09-001`, unchanged this fire.

Repository-owned release tooling inventoried, not invoked beyond `check`: `scripts/release_driver.py`
(fail-closed check/build/cut; cut is the single publish path — annotated tag at the base, tag push,
GitHub Release carrying the promoted CHANGELOG section, dist tree + SHA256SUMS), `Makefile` targets
`release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`.
Pre-push gates on the gated branch: `ci_gate_check.py`, `board_commit_boundary_gate.py`,
`null_debt_invariants.py --inv4-diff`. No escape-hatch env was set this fire.

## 5. GitReins

`git grep -l <sha> refs/gitreins/history` over **340** `verdict.json` entries:
**0 hits** for `3f6edf58` and **0** for `776b5474`. No candidate-bound judgment exists; the search was
against the history ref, not a disk-wide sweep. Owner `RELEASE-2026-11-14-002` unchanged.

## 6. Release channel and authorization

- Tags: `git tag` → 0 local; `git ls-remote --tags origin` → 0 refs. Releases: `gh release list` →
  empty. The first-publication channel is still unused.
- `.github/workflows/` holds only `ci.yml` (`push: branches: [main]`, `pull_request`,
  `workflow_dispatch`) — a tag push starts no verification run, so post-cut CI must be dispatched by
  hand.
- `RELEASE-2026-10-22-001`: `pending`, `deferred=true`, `defer_review_by=2026-12-20`, last updated
  2026-12-09T16:08:53Z. No owner statement naming task-router + a version + a baseline SHA exists —
  silence = UNCUT for a first publication (standing 2026-11-15 / 2026-12-01 corrections).

## 7. Serving and deployed binary — staleness

- `127.0.0.1:9391` `/health` at 20:30:44Z: `status ok`, `mode read-only`,
  `code.loaded_commit cb40a823ea08`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`,
  `code.repo_commit 9c72a8524344`, `code.stale true`, `registry.models 2398`, `registry.age_days 0`,
  `probe.age_minutes 61.3` (29 providers: 11 OK / 15 DOWN / 3 DISABLED).
- Distance to the candidate: `cb40a823` → `3f6edf58` is **62 commits** with **16 product-path**
  differences (exclusion set `':!.coding-hermes' ':!docs' ':!reports'`): 13 `data/tables/*` files,
  `data/null_reasons.jsonl`, `data/state/seed_cache/manifest.json`, `scripts/router_server.py`, and
  three test files. The listener serves a product tree materially behind the release candidate.
  Owner `RELEASE-2026-11-08-001`, open (P2).
- `127.0.0.1:9093` (read-only web UI) → **200**. `127.0.0.1:9092` → **000**, nothing bound on loopback;
  owner `RELEASE-2026-12-09-002`, open.

## 8. Host

`/` → **177G free, 90% used** (`/dev/nvme0n1p2`, 1.8T) at 20:30Z — improved from 123G / 93% at the
19:31Z reading in the previous artifact. Load average 4.94 at 20:30Z. `git worktree list` → **86**
trees (84 at 19:25Z). This verify-only pass reaped nothing and mutated no service.

## 9. Board

Tip board (`origin/main`): **641 rows**, no duplicate ids in the id projection. Status census: 396
complete, 204 pending, 11 done, 9 superseded, 8 blocked, 6 review, 3 failed, 3 todo, 1 closed.
`RELEASE-*` family: **18 ids — 15 pending, 3 complete**, unchanged from the 19:25 census.

Readback of the 19:25 pass's board mutations — **both landed**, verified against the tip's events file,
not against its own claim:

- `RELEASE-2026-12-09-003`: audit event id `1794115000000000231`, actor `task-router-releng`,
  timestamp 2026-12-09T19:38:00Z, carrying the attempt-1/attempt-2 split and the `headroom_usd_per_s`
  probe transcript.
- `RELEASE-2026-12-08-001`: audit event id `1794115000000000232`, 2026-12-09T19:38:01Z, recording that
  the 01:03 pass's "parked blocked" claim never landed.

No new row is filed this fire: every measurement either duplicates an open owner's finding or is
carried by this artifact. The two observations that have no owner row are stated below and delivered,
not filed — one is a fleet-ops surface, the other is lane hygiene.

## 10. Observations without a row (deliberate)

1. **Cadence vs configured cooldown.** The scheduler row for `task-router-releng` reads
   `admission_mode=cooldown`, `cooldown_s=86400`, `last_run_at=null` — yet the lane minted **38**
   keyed records today (25 distinct tick stems, 2026-12-09 00:05 → 19:25, plus corrections and
   delivery siblings). The tick stream is running far above the configured daily cadence. Cause not
   examined this pass (a manual/operator-driven dispatch stream and a mis-set cooldown look identical
   from here); this is a fleet-ops observation, not a release blocker, and no row is filed because the
   owning surface is the scheduler config, not this repo.
2. **Stranded sibling carrier, second consecutive disclosure.** Tick
   `task-router-releng-2026-12-09-19-04-06` still holds unpushed commit `6d4876a4` (its readiness
   artifact) in `/home/kara/.hermes/cache/scratch/releng-tr-1904`, with `events.jsonl` and the artifact
   additionally dirty. It was not pushed by the 19:25 pass and is not pushed here — a verify-only pass
   must not publish another tick's carrier. Re-disclosed because the scratch tree is reapable and the
   working tree would take the artifact with it.

## 11. Mutations in order (this pass)

1. This artifact committed in the detached worktree at `3f6edf58` and pushed to `origin/main`
   (evidence carrier), subject to the repo's pre-push gates; the gate's verdict is recorded at delivery.
2. Board carrier: rolling note appended on `RELEASE-2026-10-22-001` (the cut gate) naming decision,
   candidate, carrier and blocker order. No status change, no new row.
3. DuckBrain ledger, namespace `task-router`, domain `event`:
   `/releng/ticks/task-router-releng-2026-12-09-20-29-04/pass-01` (planned write, after step 2 lands).
4. Delivery to the lane thread, resolved live from the scheduler projects API this fire
   (`telegram:-1003310984808:137810`), then a `-delivery` sibling key carrying the send receipt.

No tag, no Release, no package artifact, no service mutation, no version edit.

## 12. What was not measured

- The tip carrier's own CI run `48397586019` was **in_progress** at record time; its terminal reading is
  re-taken at delivery and owed to the next pass if it has not finished. No verdict here is predicted.
- No artifact build (`release-build`), no dry-run of the cut path, no dogfood battery, no GitReins run,
  no service restart.
- Failure probability of the nondeterministic arm, and whether the CI red pair actually straddled a
  minute boundary: still not established (carried from 19:25).
- `:9092` was probed on loopback only; the tailnet front was not re-probed.
- The local shared checkout's three dirty data files were not attributed to a writer.

## 13. Next actions for a cut

1. Land `RELEASE-2026-12-09-001` so the cut path cannot tag a base different from the tree it builds.
2. Close `RELEASE-2026-12-09-003` with a deterministic fix, so the exact-tip green is reproducible
   rather than a 1-in-2 draw.
3. A full-mode GitReins run graded at the cut SHA (closes `RELEASE-2026-11-14-002`).
4. An owner statement naming `task-router`, `v0.3.0` and a baseline SHA (lifts `RELEASE-2026-10-22-001`,
   deferred to 2026-12-20).
5. Then the repository's own dry-run, then its cut verb from a clean checkout at the base — never a
   hand-cut tag.

## 14. Correction (same tick, after delivery)

Section 10's cadence observation quoted "38 keyed records today (25 distinct tick stems)". The
record count is right for the pre-mint state; **the stem count is wrong** — 25 was read off a
`tail`-truncated key listing, not off the full family. Re-enumerated over every shard of
`~/duckbrain/namespaces/task-router/event/2026-12/*.jsonl`:

- before this pass minted: **38 keyed records, 32 distinct tick stems** (2026-12-09 00:05 → 19:25);
- after this pass minted its two keys: **40 records, 33 stems**.

The corrected figure strengthens rather than weakens the observation (the tick stream still runs far
above the row's 86400 s cooldown), but the number published in §10 and in the delivery message was
wrong and is corrected here. No other measurement in this artifact changes; the decision and the
blocker order are unaffected.
