# Task-router release readiness — 2026-12-09 19:25 tick

Measured 2026-12-09 19:26–20:24Z by tick `task-router-releng-2026-12-09-19-25-36`.
Live probes: `git fetch` + product-path diffs at 19:27Z; `gh run list` / `gh run view` /
`gh api …/attempts/{1,2}` at 19:28–19:33Z; release-driver `check` at 19:30Z in a clean detached worktree
at the tip; targeted pytest at 19:31Z (both directions — the new product file and the red arm);
`/health` on 9391 at 19:31Z; `ss`/loopback probes at 19:31Z; `df` at 19:31Z; GitReins ref search at
19:29Z; board read from `git show origin/main:.coding-hermes/board/tasks.jsonl`.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact, no service
mutation, no worker dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision

**NO CUT.** The blocker order is unchanged from the 19:04 pass; one blocker is *re-attributed* this
pass with a measured mechanism rather than a hypothesis, and one **prior board claim is corrected as
never-landed**.

1. **The exact tip is GREEN — but only on the second attempt of the same commit, so the green is not
   deterministic evidence.** `776b5474`, run `48348870398`: attempt 1 completed **failure** at
   16:58:44Z (`1 failed, 3364 passed, 13 skipped`, arm
   `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`);
   attempt 2 on the **identical commit** completed **success** at 20:21:04Z with all 19 steps green
   (full suite, guard parity, fresh-clone smoke, registry integrity, the seven invariant/gate steps).
   That removes "no green covers this tree" — the tip now has an exact-tip green — and it *confirms*
   the arm is nondeterministic rather than a standing product regression (same tree, 1F then 1P). What
   it does not do is make this tree's green reproducible: one red out of two attempts on byte-identical
   input is a release-state risk carried on `RELEASE-2026-12-09-003`, not a CI refusal.
2. **The release tooling can still build one tree and tag another** — open P1 `RELEASE-2026-12-09-001`,
   re-verified structurally at the tip (§4).
3. **No candidate-bound GitReins verdict** — `RELEASE-2026-11-14-002`; 340 `verdict.json` files under
   `refs/gitreins/history`, zero hits for the tip (§5).
4. **First publication is not authorized** — `RELEASE-2026-10-22-001` reads `pending`, `deferred=true`,
   `defer_review_by=2026-12-20`, last updated 16:08:53Z; 0 local tags, 0 remote tags, 0 Releases; `ci.yml`
   has no tag trigger (§6).

Were the four gates cleared, the cut would be **v0.3.0** (pins promoted, `CHANGELOG [0.3.0]`, census
bump rule minor, 0 breaking markers).

## 1. Candidate and carry

- Authority `coding-hermes/task-router` (origin, SSH). `origin/main` =
  `776b54741b4c7eca08beba627a9dbe1bdf552486` (fetched 19:27Z).
- Local shared checkout `9c72a852` is **1 ahead / 36 behind**, dirty on `data/tables/model_catalog.jsonl`,
  `data/tables/models.jsonl`, `data/tables/probe_gaps.jsonl`. Read-only this pass, not fast-forwarded
  (owner `RELEASE-2026-12-01-001`).
- **The product tree moved at 16:25Z** — `git diff --name-only 2c5c58f8 776b5474 --
  . ':!docs' ':!.coding-hermes' ':!reports'` returns **2 paths**: `scripts/router_server.py` (+65),
  `tests/test_circuit_hardening.py` (+97). Commit `776b5474` (`fix(router): gateway caller-key 401 is not
  provider health`) is the first product-path change since `080f10a3`.
- Census re-run this pass over the release range `f04ac474` (in-tree v0.2.0, 2026-09-24) → `776b5474`:
  **2198 commits** (2094 non-merge + 104 merges); feat 160, fix 361, perf 10, test 55, docs 148, ci 6,
  chore 277; `breaking_subjects=0`, `breaking_footers=0` → **bump rule minor → v0.3.0**.
  - Footnote on the footer count, because a naive grep disagrees: `git log --format=%b | grep -i
    'BREAKING[ -]CHANGE'` returns **4** lines, and all four are *prose about* breaking-change auditing
    inside commit bodies (this repo's own commits warn about exactly that false positive). Anchored
    footers (`^BREAKING[ -]CHANGE: `) = **0**. The 15:58 / 19:04 figure stands.

## 2. CI truth per SHA

`gh run list --repo coding-hermes/task-router --limit 30`, read 19:28–19:33Z.

| SHA | run id | attempt | status | conclusion | created → updated |
|---|---|---|---|---|---|
| `776b5474` (tip) | 48348870398 | 2 | completed | **success** | started 19:14:47 → 20:21:04 |
| `776b5474` (tip) | 48348870398 | 1 | completed | **failure** | 16:25:37 → 16:58:44 |
| `30f293ca` | 48345344072 | 1 | completed | success | 16:09:07 → 16:54:34 |
| `a13eadf3` | 48344817215 | 1 | completed | success | 16:06:37 → 17:01:33 |
| `c94c3ec4` | 48344497938 | 1 | completed | success | 16:05:09 → 16:57:04 |
| `a2ba8f84` | 48339632524 | 1 | completed | success | 15:42:04 → 16:43:53 |
| `2c5c58f8` | 48328615879 | 1 | completed | success | 14:49:39 → 15:59:21 |

Attempt 1 of the tip run, failing steps read from the jobs API (`…/attempts/1/jobs`): `Set up job`,
checkout, state plane, setup-python, install deps, seed registry **success**; **"Full test suite (pure
JSON — no duckdb needed)" failure**; the seven downstream gates (guard parity, fresh-clone smoke,
registry integrity, invariants, chain-diversity, TR-251 boundary, TR-251 replay, TR-369 probes, proxy
harness) **skipped**. Log line: `FAILED tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`
with `1 failed, 3364 passed, 13 skipped, 6 warnings in 1938.24s (0:32:18)`.

Attempt 2 of the **same commit**, same jobs API (`…/attempts/2/jobs`): every step **success** — full
suite, guard parity, fresh-clone resolve smoke, registry integrity, null-debt invariants, chain-diversity,
TR-251 boundary, TR-251 evidence replay, TR-369 probes + reference gate, proxy harness guard — job
completed 20:21:04Z (66m09s). **Same tree, opposite verdicts.**

30-run window tally (completed only, read 20:22Z): **29 success / 1 failure** — the failure is the tip's
attempt 1, now paired with the attempt-2 success on the identical commit. The 12:53 red (`48306387303`
at `2cacd8f4`) has aged out of the window; it remains the red of record on `RELEASE-2026-12-09-003`.

## 3. Attribution — the red arm's mechanism, measured (this pass)

Three independent probes, all run at the tip worktree
`/home/kara/.hermes/cache/scratch/releng-tr-1925` with the repo venv:

1. **The new product file is green.** `pytest tests/test_circuit_hardening.py -q` → **27 passed in
   7.80s**, including the five cases added by `776b5474` (gateway-auth marker matching, taxonomy
   bypass, zero pair/provider breakers, the provider-401 control, the legacy-text control).
2. **The red arm does not reproduce in one local run.** `pytest
   "tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged" -q`
   → **1 passed in 2.18s**. Non-reproduction is not exoneration: the arm's assertion compares two
   sequential `router spawn --format json` documents byte-for-byte after popping `resolved_at`.
3. **The mechanism that can break that comparison exists in shipped code — demonstrated at unit
   level.** `account_provider()` (imported from this tree, synthetic rolling-30d/window input, fixed
   `remaining_usd=25.04`, fixed `resets_at`) emits a *different* `headroom_usd_per_s` for `now` values
   one second apart **when they land in different 60-second buckets**, and an identical value when they
   share a bucket:

   ```
   t = resets-k*60-31s   headroom=1.3172985e-05
   t = resets-k*60-30s   headroom=1.3173401e-05
   t = resets-k*60-20s   headroom=1.3173401e-05   (same-bucket 1 s pair: equal)
   t = resets-k*60-19s   headroom=1.3173401e-05
   t = resets-k*60+31s   headroom=1.3173817e-05
   ```

   The denominator is `qsecs = max(60.0, round((resets-now)/60.0)*60.0)`
   (`scripts/router_quota_accounting.py`, the 2026-11-22 "quantize to whole minutes" determinism fix).
   Quantising to a minute does not make the term clock-invariant: it moves the discontinuity from
   every second to every minute. Any pair of spawns straddling a minute boundary gets different bytes.

4. **The re-run settles nondeterminism, not determinism.** The same commit `776b5474` went from
   `1 failed, 3364 passed` (attempt 1) to all-green (attempt 2) with no tree change in between. That is
   the signature of a nondeterministic arm — and it is the strongest evidence this pass has, because it
   needs no model of the cause at all. It does **not** establish a failure rate: two attempts is not a
   sample.

**What is proven vs hypothesised.** Proven: the new tests pass locally; the red arm passed locally
once; `headroom_usd_per_s` really does step at 60 s boundaries with all other inputs fixed, which is
exactly the field the CI failure diffed (the 19:04 pass captured `1.296815e-05` → `1.2967747e-05` on
three `morph` hops, every other field identical); and the arm is nondeterministic on a fixed tree
(1F then 1P on `776b5474`). **Not** proven: the failure rate, that the CI red pair actually straddled a
boundary, or that no other field can diverge — so this is an attribution *mechanism*, not a reproduced
cause. `RELEASE-2026-12-09-003` (P2, owner foreman) stays open on its own acceptance criterion: a
deterministic fix plus a fresh full-suite green. An audit event carrying the probe transcript and the
attempt-1/attempt-2 split is filed on that row this pass.

## 4. Release driver preflight — fresh at this candidate

`scripts/release_driver.py check` was the only driver verb invoked, in a clean detached worktree at the
exact tip (`git status --porcelain` = 0 lines), exit status captured without a pipe:

```
EXIT=0
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 776b54741b4c is an ancestor of origin/main (776b54741b4c)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/releng-tr-1925 (nothing was written)
```

Two limits of that PASS, restated because a green preflight invites over-reading: the driver does not
consult CI at all (green-on-SHA is a separate manual step in the runbook), and it does not compare the
tree it would build against `--base` — that is the open P1 `RELEASE-2026-12-09-001`, re-verified
structurally at this tip: `cmd_cut` resolves `--project-dir` (default cwd) and builds from it while
`git tag` names `--base`; `cmd_check`'s gate list holds no tree-vs-base comparison, so the same
preflight passes on a tree that is not the base (the shared checkout is exactly that case: 36 behind,
dirty on three data files).

## 5. GitReins

`git grep -l <sha> refs/gitreins/history` over **340** `verdict.json` entries: **0 hits** for
`776b5474`, `2c5c58f8`, `def7a9a3`, `a2ba8f84`. No candidate-bound judgment exists; owner
`RELEASE-2026-11-14-002` unchanged. Search was against the history ref, not a disk-wide sweep.

## 6. Release channel and authorization

- Tags: `git tag` → 0 local; `git ls-remote --tags origin` → 0 remote. Releases: `gh release list` →
  empty. The first-publication channel is still unused.
- `.github/workflows/` holds only `ci.yml` (`push: branches: [main]`, `pull_request`,
  `workflow_dispatch`) — a tag push starts no verification run, so post-cut CI must be dispatched by
  hand.
- `RELEASE-2026-10-22-001` (`pending`, `deferred=true`, `defer_review_by=2026-12-20`, updated
  16:08:53Z). No owner statement naming task-router + version + baseline SHA exists; silence = UNCUT
  for a first publication (standing 2026-11-15 / 2026-12-01 corrections).

## 7. Serving and deployed binary — staleness

- `127.0.0.1:9391` (read-only proxy) `/health` payload `ts 2026-12-09T19:31:01Z`: `status ok`,
  `code.loaded_commit cb40a823ea08`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`,
  `code.repo_commit 9c72a8524344`, `code.stale true`, `mode read-only`, `registry.models 2398`,
  `registry.age_days 0`, `probe.age_minutes 71.5` (29 providers: 9 OK / 16 DOWN / 1 TIMEOUT / 3 DISABLED).
  **Distance to the candidate:** `cb40a823` is **61 commits** behind `776b5474` with **16 product-path**
  differences (exclusion set `':!.coding-hermes' ':!docs' ':!reports'`). The listener serves a product
  tree 16 paths behind the release candidate. Owner `RELEASE-2026-11-08-001`, open.
- `127.0.0.1:9093` (read-only web UI) → **200**. `127.0.0.1:9092` → **000** (nothing bound on loopback);
  owner `RELEASE-2026-12-09-002`, open.

## 8. Host

`/` → **123G free, 93% used** (`/dev/nvme0n1p2`, 1.8T) at 19:31Z. Load average 9.02 at 19:29Z.
`git worktree list` → **84** trees. This verify-only pass reaped nothing and mutated no service.

## 9. Board — and one prior claim corrected

Tip board (`origin/main`): **641 rows** — 396 complete, 204 pending, 11 done, 9 superseded, 8 blocked,
6 review, 3 failed, 3 todo, 1 closed. `RELEASE-*` family: **18 ids, 15 pending / 3 complete**, no
duplicate ids.

**Correction (prior tick's unlanded mutation).** The 01:03 pass's §8 states it parked
`RELEASE-2026-12-08-001` `blocked` with a CLEARED reason. Measured at the tip: that row is still
`pending`, `updated_at 2026-12-08T15:11:07Z`, its only event is `task_created` — **the park never
landed**. The claim is withdrawn; the row is left pending rather than re-parked here, because its
acceptance (hosted-CI evidence with no gitreins run id) is the foreman's call and the underlying
observation (the runner-loss red was superseded by four greens on product-identical trees) is already
recorded in this lineage.

## 10. Stranded sibling work disclosed, not pushed

Tick `task-router-releng-2026-12-09-19-04-06` left its work **unpublished** in
`/home/kara/.hermes/cache/scratch/releng-tr-1904`: commit `6d4876a4` (its readiness artifact) is one
commit ahead of `origin/main` and unpushed, with `events.jsonl` and that artifact additionally dirty in
the worktree. Its own text names the reason: the pre-push CI gate refused a red main. I did **not**
push another tick's carrier and did not re-stamp its commit as mine. Its two substantive measurements
were re-derived independently this pass before being used: the attempt-1 red and its counters (from the
attempts API + `--log-failed`), and the `headroom_usd_per_s` mechanism (my own unit probe, §3). Its
stated `headroom` values are cited only as *its* observation and match the shape my probe produces.

## 11. Mutations (in order)

1. This artifact committed in the detached worktree at `776b5474` and pushed to `origin/main` (evidence
   carrier) — subject to the repo's pre-push CI gate; the gate's verdict is recorded at delivery.
2. Board: audit event on `RELEASE-2026-12-09-003` (attribution probe transcript); audit event on
   `RELEASE-2026-12-08-001` recording the never-landed park (§9). No new row filed — every measurement
   duplicates an open owner or is carried by this artifact.
3. DuckBrain ledger keys `/releng/ticks/task-router-releng-2026-12-09-19-25-36/pass-01` and
   `…/pass-01-delivery` (namespace `task-router`, domain `event`).
4. Delivery report to `telegram:-1003310984808:137810` (the lane's `deliver` column).

No tag, no Release, no package artifact, no service mutation, no version edit.

## 12. What was not measured

- The tip's attempt 2 was still running when the first draft of this artifact was written; it reached
  **terminal success at 20:21:04Z** before this carrier was committed, and the artifact was amended to
  state that. No verdict here is predicted.
- No artifact build (`release-build`), no dogfood battery, no GitReins run, no service restart.
- Failure probability of the red arm, and whether the CI red pair actually straddled a minute boundary:
  not established.
- `:9092` probed on loopback only; the tailnet front was not re-probed.
- GitReins search was against the history ref only.

## 13. Next actions for a cut

1. Land `RELEASE-2026-12-09-001` so the cut path cannot tag a base different from the tree it builds.
2. Get a terminal green at `776b5474` (attempt 2) — and close `RELEASE-2026-12-09-003` with a
   deterministic fix, since the same arm is the only red in the window.
3. A full-mode GitReins run graded at the cut SHA (closes `RELEASE-2026-11-14-002`).
4. An owner statement naming `task-router`, `v0.3.0` and a baseline SHA (lifts `RELEASE-2026-10-22-001`,
   deferred to 2026-12-20).
5. Then the repository's own dry-run, then `cut --execute` from a clean checkout at the base — never a
   hand-cut tag.
