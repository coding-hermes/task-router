# Task-router release readiness — 2026-12-09 17:21 tick

Measured 2026-12-09 17:24–17:40 UTC by tick `task-router-releng-2026-12-09-17-21-10`.
Live probes: `gh run list` / jobs API / failed-step log at 17:28–17:31Z; release-driver `check` at 17:26Z in a clean
detached worktree at the tip (`/home/kara/.hermes/cache/scratch/releng-tr-1721`, `git status --porcelain` = 0 lines);
`/health` on 9391 at payload `ts 2026-12-09T17:27:12Z`; `curl` on 9092/9093; `df` at 17:27Z and 17:33Z;
GitReins history-ref search at 17:29Z with a positive control.

Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no build artifact published, no service mutation,
no worker dispatch (WAVE_BUDGET 2 unused — this lane does not develop).

## Decision

**NO CUT.** The blocking set changed shape this fire: the release candidate's own product tree is now **RED in
hosted CI**. Ordered by what refuses a cut first:

1. **Exact-tip CI is red on the release candidate** — run `48348870398` at `776b5474`, step
   "Full test suite (pure JSON — no duckdb needed)", `1 failed, 3364 passed, 13 skipped` in 1938.24s,
   FAILED `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`
   (assert at `tests/test_execution_decision.py:686`). Owner `RELEASE-2026-12-09-003` (same arm as the
   12:53 red `48306387303`); this is a **new product-tree instance**, not a bookkeeping carrier.
2. **The release tooling can still build one tree and tag another** — open P1 `RELEASE-2026-12-09-001`,
   re-verified structurally at this tip (§3).
3. **No candidate-bound GitReins verdict** (`RELEASE-2026-11-14-002`) — the history ref holds no verdict
   newer than 2026-11-26 at all (§4).
4. **First-publication channel absent and its authorization row still deferred** (`RELEASE-2026-10-22-001`,
   `defer_review_by` 2026-12-20): 0 local tags, 0 remote tags, 0 GitHub Releases, no tag trigger in `ci.yml`.

If all four cleared, the cut would be **v0.3.0** (pins promoted, newest `CHANGELOG` heading `[0.3.0]`).

## 1. Candidate, tip movement and product delta

- Authority `coding-hermes/task-router` (origin, SSH); default branch `main`. Fetch of `main` at 17:24Z exited 0.
- `origin/main` = `776b54741b4c7eca08beba627a9dbe1bdf552486` — `fix(router): gateway caller-key 401 is not
  provider health`, committed 2026-12-09T16:25:18Z, **+162 lines over 2 files**.
- Prior certified product tree: `2c5c58f8` (exact-SHA green, run `48328615879`). Prior tip `a2ba8f84`.
- **Product-path delta `2c5c58f8`→`776b5474` = 2 paths**: `scripts/router_server.py`,
  `tests/test_circuit_hardening.py`. This is the first material product movement since the 12-07/12-08 sweeps,
  so the semver census and every gate were re-derived against it rather than carried.
- Local shared checkout `9c72a852` is **1 ahead / 36 behind** and dirty on `data/tables/model_catalog.jsonl`,
  `data/tables/models.jsonl`, `data/tables/probe_gaps.jsonl`. Read-only this pass; not fast-forwarded (owner
  `RELEASE-2026-12-01-001`). All measurements below read the fetched tip through a detached worktree, not this tree.
- Process census (contention preflight, `scripts/contention-census.sh`): the only repo-cwd processes are the
  repo's own listeners (1685976 `router_server.py --mode read-only` :9391; 2166934 `router_web.py` :9093);
  no runner, guard, judge or test battery owns the checkout. Newest wave manifest
  `.coding-hermes/waves/task-router-foreman-2026-11-26-14-08-39.json` (mtime 2026-11-26), names no worktree.

## 2. CI truth per SHA

`gh run list --repo coding-hermes/task-router --limit 25`, read 17:28–17:31Z. Product-path column = number of
paths differing from the tip under the exclusion set `':!.coding-hermes' ':!docs/releases' ':!reports' ':!releng'`.

| SHA | run | status | conclusion | product paths vs tip |
|---|---|---|---|---|
| `776b5474` (tip) | 48348870398 | completed | **failure** | 0 |
| `30f293ca` | 48345344072 | completed | success | 2 |
| `a13eadf3` | 48344817215 | completed | success | 2 |
| `c94c3ec4` | 48344497938 | completed | success | 2 |
| `a2ba8f84` | 48339632524 | completed | success | 2 |
| `544baea4` | 48339322767 | completed | success | 2 |
| `5534463f` | 48338607434 | completed | success | 2 |
| `40db1cbd` | 48338269830 | completed | success | 2 |
| `2c5c58f8` | 48328615879 | completed | success | 2 |
| `def7a9a3` | 48327954116 | completed | success | 2 |
| `16b19243` | 48327869371 | completed | success | 2 |
| `080f10a3` | 48320920883 | completed | success | 2 |
| `d6fd16d0` | 48320032317 | completed | success | 2 |
| `e8f7d140` | 48315000875 | completed | success | 2 |
| `5254e24d` | 48314851250 | completed | success | 2 |
| `adc84c31` | 48314515480 | completed | success | 2 |
| `b7070431` | 48311456725 | completed | success | 2 |
| `53ec7651` | 48309054124 | completed | success | 2 |
| `c1c3c9e5` | 48308927543 | completed | success | 2 |
| `2cacd8f4` | 48306387303 | completed | **failure** | 2 |
| `34b52e5d` | 48305883020 | completed | success | 2 |
| `83f4da0e` | 48301380713 | completed | success | 2 |
| `28e5fc59` | 48293288616 | completed | success | 2 |
| `19bf82a2` | 48292929703 | completed | success | 2 |
| `267b2594` | 48247390601 | completed | success | 2 |

**The exact-tip failure (job `148463495167`, name `test`, 19 steps).** Steps 1–6 and 32–33 succeeded; step 7
"Full test suite (pure JSON — no duckdb needed)" failed; steps 8–16 (guard parity, fresh-clone smoke, registry
integrity, null-debt invariants, chain diversity, TR-251 boundary, TR-251 replay, outcome probes, proxy harness)
were **skipped** by fail-fast and are therefore unmeasured for this SHA. Failure summary line:
`1 failed, 3364 passed, 13 skipped, 6 warnings in 1938.24s`. Single FAILED line:
`tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged`.

**What the assertion shows.** The test runs the spawn CLI twice with identical arguments and requires the two
JSON documents to be equal after popping `resolved_at` (`assert json.dumps(first, sort_keys=True) ==
json.dumps(second, sort_keys=True)`, `tests/test_execution_decision.py:686`). The observed difference is a
wall-clock-derived field inside the chain document:
`"headroom_usd_per_s": 1.296815e-05` (first call) vs `1.2967747e-05` (second call). **That field is emitted by
the product, so the byte-compatibility contract this test defends is violated by nondeterministic output.**
Whether the correct repair is to compute that field deterministically or to exclude it from the legacy contract is
the owning row's call; this pass records the observed differing field and claims no further root cause.

**FLAKY-ARM TALLY (same arm, two product trees).** `test_legacy_router_spawn_schema_and_fail_open_are_unchanged`:
- pre-fix product tree (`2` paths behind the tip, 23 completed runs in the window): **1 F / 22 P** — the failure
  is `48306387303` at `2cacd8f4` (12:53Z).
- post-fix product tree (== tip, 1 completed run): **1 F / 0 P** — `48348870398`.
Red of record moves to **`48348870398` at the release candidate tree**. The prior pass's 1F/25P line is
superseded as a product-identical tally by this two-tree split; the 23 pre-fix runs remain 1F/22P and no
product-path change separates them.

## 3. Release driver preflight — fresh at this candidate

Repository-owned publish path: `scripts/release_driver.py` (`check` / `build` / `verify-checksums` / `cut`) with
`Makefile` targets `release-check`, `release-build`, `release-dry-run`. Only the read-only `check` verb was
invoked, from the clean detached worktree at `776b5474`:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 776b54741b4c is an ancestor of origin/main (776b54741b4c)
CHECK PASSED: v0.3.0 is cuttable from <detached worktree>  (nothing was written)
```

Exit status 0, captured without a pipe. All five mechanical preconditions pass at the exact tip. No artifact
build, no dry-run cut, no publish.

**P1 `RELEASE-2026-12-09-001` re-verified as still live** (structural read of `scripts/release_driver.py` at this
tip; no invocation of `cut`): `cmd_cut` (line 353) resolves `--project-dir` (line 355) and builds from it
(`build_artifacts(project_dir, …)`, line 371) while the tag is created at `--base` (`base_sha`, lines 385 and
427). `cmd_check` (line 324) runs only `run_preflight`. The preflight's gate list (existing local tag, existing
remote tag, dirty worktree, `--base` ancestor of `--landed-ref`, version pins) contains **no comparison of the
checked-out tree against `--base`**, so the same preflight passes on a tree that is not the tagged commit. The
driver file is unchanged since the row was filed (no commit touches it in `2c5c58f8..776b5474`). The shared
checkout is dirty on three runtime data files and 36 commits behind, so a cut launched from it would still build
one tree and tag another.

## 4. GitReins

`git ls-tree -r refs/gitreins/history` → 1282 paths, of which **340** are `verdict.json`; the **newest date
directory in the ref is `2026-11-26`** (no December history exists in the store at all).
`git grep -l <sha> refs/gitreins/history -- ':(glob).gitreins/**/*.json'`:
0 hits for `776b5474`, 0 for `a2ba8f84` (prior tip), 0 for `2c5c58f8` (prior certified product tree) — exit 1 in
each case, i.e. a completed search with no match, not a probe error.
**Positive control:** the newest verdict (`2026-11-26/df0d320f`, `commit` `d02ce021…`, `passed=false`,
`pass_class=tier1-only`) returns 2 hits for its own graded SHA, so the search path resolves real verdicts.

Probe-shape correction for the record: a `'*/verdict.json'` pathspec returns **0 paths with exit 0** on this ref
(git pathspec `*` does not cross `/` without the `:(glob)` magic). The 340-file count comes from the unfiltered
tree, and every no-match claim above was made with the glob pathspec plus a positive control.

No candidate-bound judgment exists; `RELEASE-2026-11-14-002` stays open and is now **stronger**: the newest
verdict in the store predates the entire December candidate line.

## 5. Dogfood / QA coverage — bound coverage LOST this pass

Newest QA battery remains `qa-20261209T040412Z` (`bunker-qa.sh`, created 2026-12-09T04:06Z), whose index declares
head `05d52427`. Product-path delta `05d52427`→`776b5474` = **2 paths** (`scripts/router_server.py`,
`tests/test_circuit_hardening.py`). The battery is still an *ancestor* of the candidate, but the zero-product-delta
condition no longer holds, so its cells **do not cover the release candidate**: coverage for `776b5474` is
**UNVERIFIED** (previously reported bound via an unchanged tree). The battery's own cell census was already
partial — `tests`, `lint`, `fresh-install`, `ci-pass` UNVERIFIED, one `toolchain-bootstrap` FAIL leg — so no
release-grade dogfood exists for this candidate even before the tree moved. No battery was launched (verify-only).

## 6. Semver census — fresh, at the new product tree

`scripts/conventional-commit-census.py` over `f04ac474..776b5474` (root-to-tip; `f04ac474` is the never-tagged
in-tree v0.2.0 baseline). Totals: **2198 commits = 2094 non-merge + 104 merges** (reconciled with `git rev-list`).

```
feat=160  fix=361  perf=10  test=55  docs=148  ci=6
non_conventional=63  other_conventional=1014  recognized_conventional=1017
sum_check=2094 (must equal 2094)   bump_rule=minor
breaking_subjects=0   breaking_footers=0
```

Delta from the 15:58 census: `fix` 360→361 and `docs` 145→148, sum 2086→2094 — exactly the 8 non-merge commits
landed since `2c5c58f8`, one of them the `fix(router)` product commit. **Bump: minor → v0.3.0** (unchanged
proposal; the new commit is a patch-class change inside a release that has never been tagged).

## 7. Version hygiene

`pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md`
heading `[0.3.0] - 2026-11-22`, read from the tip; the driver's pin-agreement gate passes on the same reading (§3).

## 8. Release channel, serving and deployed binary

- Tags: 0 local, 0 remote (`git ls-remote --tags origin`). Releases: `gh release list` → **empty**. First
  publication channel unused; `ci.yml` triggers on push-to-main / pull_request / workflow_dispatch only, so a tag
  push starts no verification run.
- `127.0.0.1:9391` (read-only proxy, pid 1685976) `/health` → **200**, payload `ts 2026-12-09T17:27:12Z`:
  `code.loaded_commit cb40a823ea08`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`,
  `code.repo_commit 9c72a8524344`, `code.stale true`, `registry.models 2398`, `registry.age_days 0`,
  `probe age_minutes 17.7` (29 providers: 16 DOWN / 9 OK / 1 TIMEOUT / 3 DISABLED).
  Distance to the candidate: `cb40a823` is **61 commits behind** `776b5474` with **16 product-path**
  differences (exclusion set `':!.coding-hermes' ':!docs' ':!reports'`). The listener serves a product tree 16
  paths behind the release candidate. Owner `RELEASE-2026-11-08-001`, open.
- `127.0.0.1:9092` → **connection refused** (`http=000`); unchanged. Owner `RELEASE-2026-12-09-002`.
- `127.0.0.1:9093` → **200**.

## 9. Host

- `/` **87G free, 96% used** at 17:27Z and again at 17:33Z (`/dev/nvme0n1p2`, 1.8T). The 15:58 pass read **232G
  free at 87%** at 16:02Z; the 15:30 pass read 233G at 15:32Z. That is ~145G consumed within ~85 minutes
  between two of this lane's own readings, on the same device. Point-in-time observation only — this pass did not
  attribute the consumption and did not look for the writer. Owner `RELEASE-2026-11-14-004` (disk), whose
  criterion is host disk pressure; the magnitude of this move is recorded here so the owning row has the receipt.
- `git worktree list` → 82 trees (as at 15:58Z). None reaped by this verify-only pass.

## 10. Board (read from `origin/main`, not the working file)

Tip board: **641 rows, 224 nonterminal** (204 pending / 8 blocked / 6 review / 3 todo / 3 failed).
`RELEASE-*` family: **18 ids — 15 pending, 3 complete**, no duplicate ids. Pending: `10-22-001` (authorization,
deferred to 2026-12-20) · `11-07-001` (public posture) · `11-08-001` (serving stale) · `11-09-001` (stranded
driver landing) · `11-14-001` (no tag/Release baseline) · `11-14-002` (no candidate verdict) · `11-14-003`
(false red-CI premise) · `11-14-004` (disk) · `11-26-001` (driver clean-tree gate) · `12-01-001` (checkout
divergence) · `12-08-001` (CI incomplete / runner loss) · `12-08-002` (guard parity) · `12-09-001` (driver
tree/tag mismatch, P1) · `12-09-002` (9092 dead front) · `12-09-003` (full-suite failure investigation).

**No new row filed.** Every measurement either duplicates an open owner or is carried by this artifact; the one
movement (a second failure of the same arm, now on the candidate's own tree) belongs to `RELEASE-2026-12-09-003`.

## 11. Carrier status — main push held by the repository's own CI gate

The evidence commit for this artifact was created in the detached worktree at `776b5474`. Its push to `main` was
**refused by the repository's pre-push gate** (`scripts/ci_gate_check.py`, TR-240), which inherits the branch-tip
verdict for a commit CI has not judged. Verbatim:

```
CI GATE: 938390177 has no completed run (no runs found) — checking main tip 776b54741.
CI GATE: RED — coding-hermes/task-router@776b54741 (branch tip) newest completed run concluded 'failure'.
          run 48348870398: fix(router): gateway caller-key 401 is not provider health
pre-push: refused (1 of 2 push(es) to main had red CI, unbound completions, or null-debt INV4 violations).
```

The TR-251 boundary gate (`OK, 0 completion flips`) and TR-362 INV4 (`PASS, 0 routable perf-less lanes`) both
passed on the same push; only the CI-truth layer refused it. The gate's documented escape (`ALLOW_RED_PUSH`) is
reserved for a push that *is* the red fix; a docs/board carrier is not, so it was **not** used.

That refusal means **no board carrier from this fire is published**: the rolling note on `RELEASE-2026-10-22-001`
and the audit event on `RELEASE-2026-12-09-003` described in §10 are **planned writes, not completed ones**. They
exist only as this artifact's content and must be re-issued by the next fire that can push — preferably the fire
immediately after main's CI returns to green, since the two writes are also the receipt that blocker #1 moved.

Evidence preservation: this commit is published on the non-gated branch ref
`refs/heads/releng/task-router-2026-12-09-1721` (feature refs push freely by the gate's own documented scope),
verified by readback of the pushed ref. That is evidence preservation, **not** a carrier: it does not update
`main`, so no sibling lane or foreman sees this row set until a carrier lands. The cleanest statement of
blocker #1 is that this lane cannot even land its bookkeeping while the candidate is red.


Read this section as the pass's mutation record: **0 writes to `main`** (artifact, board row and event all unpushed),
plus one non-gated evidence branch ref as described above.


## 12. What was not measured

- Steps 8–16 of the failing job (guard parity, fresh-clone smoke, registry integrity, null-debt invariants,
  chain diversity, TR-251 boundary/replay, outcome probes, proxy harness) were skipped by fail-fast and are
  unmeasured at `776b5474`.
- No artifact build, no dogfood run, no service restart, no worker dispatch, no tag, no Release.
- Root cause of the `headroom_usd_per_s` divergence is not diagnosed (owned by `RELEASE-2026-12-09-003`).
- GitReins search was against the history ref only, not a disk-wide sweep of lane worktrees.
- `:9092` was probed on loopback only; the tailnet front `100.97.236.14:9092` was not re-probed.
- Disk consumption between 16:02Z and 17:27Z was observed, not attributed.

## 13. Next actions for a cut

1. Make the candidate green: close the `RELEASE-2026-12-09-003` investigation and land a repair (the byte
   contract vs the wall-clock `headroom_usd_per_s` field), then re-run the full suite at the resulting tip.
2. Land `RELEASE-2026-12-09-001` so the cut path cannot tag a base different from the tree it builds.
3. A full-mode GitReins run graded at the cut SHA (closes `RELEASE-2026-11-14-002`).
4. An owner statement naming `task-router`, `v0.3.0` and a baseline SHA (lifts `RELEASE-2026-10-22-001`).
5. Then the repository's own dry-run then cut path from a clean checkout at the base — never a hand-cut tag.

Measured candidate: `776b54741b4c7eca08beba627a9dbe1bdf552486`. No tag, no Release, no artifact published this fire.
