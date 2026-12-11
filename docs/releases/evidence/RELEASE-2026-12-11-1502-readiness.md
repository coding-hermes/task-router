# task-router release readiness sweep — 2026-12-11 15:02 UTC (tick `task-router-releng-2026-12-11-15-02-07`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC unless a host-local stamp is
quoted with its offset. Measurements taken 15:06Z–15:44Z.

**Decision: NO CUT — the exact-tip gate is RED, and the red is the fourth consecutive failure of
the same already-owned arm.** No tag, no Release, no package publication, no version edit, no
service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial
verify-only pass). A release on this tip would violate the never-release-on-red rule.

The pass still had real work to do: the product tree moved since the last certified candidate, so a
fresh candidate is bound, the driver preflight and build legs were re-executed at the new tip, and
the 40-vs-48 discrepancy that `QA-TASKROUTER-38` recorded as unexplained is now **mechanically
explained and reproduced to the row**.

## 0. Lineage, fire ordinal, and re-fire check

> **Correction, appended after measurement.** The first draft of this section named the 09-39
> carrier as the predecessor and reported a ~29.3 h gap "inside the daily contract". That was wrong:
> it was derived from artifact lineage alone, without enumerating the lane's ledger family first.
> The family enumeration in §10 (run afterwards) shows **16 ledgered fires on 2026-12-11 before this
> one**, the newest at 14:51Z — about eleven minutes before this tick was minted. The corrected
> lineage is below; the cadence finding is therefore EXTENDED, not idle.

- Immediate **predecessor**: tick `task-router-releng-2026-12-11-14-51-30` (record minted
  2026-12-11T14:59:12Z), a NO-CUT carry at the same tip `9098fa7e` that minted no artifact and no
  board carrier. It already recorded the red run, the 4-run streak, the three failing nodes, the
  pre-push refusal and the stranded carriers — this pass re-measured those independently and does
  not claim them as new.
- Predecessor **carrier** (newest published artifact): tick `task-router-releng-2026-12-10-09-39-28`,
  artifact `docs/releases/evidence/RELEASE-2026-12-10-0939-readiness.md`, carrier `41cf260e`, plus
  repair carriers `93ebbaa0`, `d7422f0f`, `c35d898d` and the rolling-row repair `71e7603f`.
- Predecessor certified **product candidate**: `ea54882e49f3480cd4ca7695db7fa10605989380`.
- Re-fire check for THIS tick: `git log origin/main -60` grepped for `2026-12-11-15-02`,
  `releng-2026-12-11` and `15-02-07` → no match (rc=1); and the §10 family enumeration shows no key
  naming `2026-12-11-15-02-07`. No sibling instance of this tick has delivered.
- Release-channel check: `gh release list --repo coding-hermes/task-router` → no Release objects
  exist at all, so the channel cannot order fires.
- Ordinal: **first fire of this tick; the seventeenth ledgered fire of 2026-12-11** in this family.
- Cadence: the lane row carries `cooldown_s=86400` (a daily contract) yet 16 fires were ledgered on
  2026-12-11 by 14:59Z and 21+ on 2026-12-10. `RELEASE-2026-12-10-001` owns this and the tally is
  **extended**, not idle.

## 1. Identity and tip

- Product root `/home/kara/task-router`; lane row `task-router-releng`
  (`workdir /home/kara/.hermes/stand-in/releng-lane/task-router`, `repo_url local:/home/kara/task-router`
  → the stand-in carrier is not product identity); release remote `origin`
  `git@github.com:coding-hermes/task-router.git`; forge derived from the remote
  `coding-hermes/task-router`; default branch `main`.
- `git fetch origin main` → rc=0. Authority tip **`9098fa7e82889ae748767328dfe0eae215df8ae8`**
  (`fix(probe): classify id errors by HTTP status + body, retract false renames`, committed
  2026-12-11 05:46:37Z).
- `git ls-remote --tags origin` → rc=0, **0 tags**. No numeric release tag exists anywhere.
- Shared checkout `/home/kara/task-router`: HEAD `d7b0d9a5`, **2 ahead / 83 behind** `origin/main`,
  plus four uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`,
  `probe_fixes.jsonl`, `probe_gaps.jsonl`). Not reset, not fast-forwarded, not pushed — the two
  unpushed commits are another lane's work, and the dirty tables are the known
  `INT-CI-0000000028` class.
- Contention preflight (`contention-census.sh /home/kara/task-router`): no runner matches naming
  the checkout. The two cwd owners inside it are long-running `python3` servers, i.e. the probe
  TARGET, not contention owners. Newest wave manifest `task-router-foreman-2026-11-26-14-08-39.json`
  (mtime 2026-11-26) names no worktree.
- All measurements below were taken against explicit authority refs, or inside clean detached
  worktrees at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-1202` for probing and build,
  `/home/kara/.hermes/cache/scratch/tr-releng-write-1202` for this artifact).

## 2. Product delta since the last certified candidate

`git diff --name-only ea54882e 9098fa7e` → **13 paths**:

| Class | Paths |
|---|---|
| Board / evidence bookkeeping | `.coding-hermes/board/events.jsonl`, `.coding-hermes/board/tasks.jsonl`, `docs/releases/evidence/RELEASE-2026-12-10-0939-readiness.md` |
| Research documentation | `docs/research/TR-409-lane-gap-triage-2026-12-10.md`, `docs/research/TR-409-lane-gap-triage-2026-12-10.json` |
| Runtime registry data (tracked) | `data/tables/models.jsonl`, `data/tables/model_notes.jsonl`, `data/tables/probe_fixes.jsonl`, `data/null_reasons.jsonl`, `data/probe_retractions.jsonl` |
| Repository tooling + tests | `scripts/router_probefix.py`, `scripts/probefix_retract_false_ids.py`, `tests/test_probefix_error_scope.py`, `tests/test_probefix_retraction.py` |

- **Installable-package delta: 0 paths.** `git diff --name-only ea54882e 9098fa7e --
  task_router pyproject.toml README.md setup.cfg LICENSE` → 0. The wheel's module set
  (`__init__.py`, `cli.py`, `paths.py`) and every packaging input are byte-identical to the
  candidate the 09-39 sweep certified. What moved is repo tooling, tests, research docs and the
  tracked registry tables.
- Per-commit path inspection (not inferred from the range): `cd1916fa` touches only the two
  `docs/research/TR-409-*` files; `9098fa7e` touches the five `data/` tables, the two `scripts/`
  probe-fix files and the two `tests/test_probefix_*` files. `d9f1213e` and `961d7759` are
  board/QA bookkeeping.
- Conventional census over the candidate range (packaged helper):
  `non_merge_total=10` — `docs` 4, `other_conventional` 2 (`qa`, `board`), `feat` 1, `fix` 1,
  `test` 1, `chore` 1; `sum_check 10 == 10`; `breaking_subjects 0`, `breaking_footers 0`;
  `non_conventional 0`; helper `bump_rule=minor`.
- **The `feat` is docs-only.** `cd1916fa` carries the `feat(research)` subject but its entire diff
  is the two `docs/research/TR-409-*` files — it ships no product behaviour. Judged by changed
  paths in both directions, the only shipped-behaviour commit in the range is `9098fa7e`
  (`fix(probe)`), i.e. the mechanical `minor` is produced by a documentation commit and the
  product-path class of this range is **patch**.
- Whole-history inventory (no tag exists, so this is not a since-release range): root
  `f7bdd83b4d0c24cdf45244c55f7d67780cfd3b8a` → `9098fa7e` = **2580 non-merge commits**,
  `breaking_subjects 0`, `breaking_footers 0`, `non_conventional 76`, 8 unrecognised conventional
  families (`board` 711, `data` 183, `dogfood` 48, `records` 37, `qa` 36, `ops` 23, `releng` 23,
  `evidence` 14), helper `bump_rule=minor`.
- The standing **v0.3.0** proposal carries as a proposal. A proposal is not an authorization, and
  the owner gate in §11 was not satisfied this pass.

## 3. Version hygiene — three surfaces still agree at the tip

Read from the tip tree: `pyproject.toml` `version = "0.3.0"`, `task_router/__init__.py`
`__version__ = "0.3.0"`, newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. Independently
confirmed by the driver's own pin gate (§5). No drift.

The `[0.3.0]` section is **still stale as release notes**: curated 2026-11-22, predating TR-409
(`ea54882e`, 2026-12-10) and now also the probe-fix surface (`9098fa7e`, 2026-12-11). Owned by
`RELEASE-2026-12-10-002`; a cut today would publish notes that omit both. `CHANGELOG.md` also
carries an `## [Unreleased]` section at line 138.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State | Note |
|---|---|---|---|
| `9098fa7e` (authority tip, new candidate) | 48723296143 | **failure** — 05:47:18Z → 06:20:54Z (33m36s) | exact-tip gate **RED**. Step `Full test suite (pure JSON — no duckdb needed)`: **3 failed, 3384 passed, 13 skipped, 6 warnings in 1965.65s (32m45s)** |
| `d9f1213e` | 48700771516 | failure — 02:46:38Z | same step |
| `961d7759` | 48641608337 | failure — 2026-12-10T20:34:57Z | same step; diagnosed by `INT-CI-35` |
| `cd1916fa` | 48567091913 | failure — 2026-12-10T14:23:00Z | same step |
| `71e7603f` (last green tip) | 48527642316 | success — 2026-12-10T10:41:35Z | last success before the streak |
| `ea54882e` (predecessor certified candidate) | 48508308937 | success — 08:49:33Z → 09:35:12Z | exact-SHA product gate green on the prior candidate |

- **Fail streak: 4 consecutive runs, one failing arm.** `cd1916fa`, `961d7759`, `d9f1213e`,
  `9098fa7e` all fail the same step name, `Full test suite (pure JSON — no duckdb needed)`. The
  tree that first went red (`cd1916fa`) is **docs-only relative to the last green tip**, which puts
  the origin of the red in the registry data the suite seeds, not in that commit's diff.
- The three failing tests at the tip (read from the job log's own short summary, not inferred):
  1. `tests/test_pricing_audit_classes.py::test_pending_lanes_name_why_they_are_pending` —
     `AssertionError: ('meta/muse-ember-1.1:free', 'commandcode catalog /provider/v1/models
     2026-12-10 publishes context_length and NO cost fields; … (tr-409 triage)')` — none of the four
     accepted pending-reason phrases is present in the recorded note.
  2. `tests/test_tr168_model_uniqueness.py::test_only_the_five_twin_lines_were_removed_and_survivors_edited`
     — `assert 2398 == ((1843 - 5) + 552)` — 8 more model rows than the pinned arithmetic allows.
  3. `tests/test_tr369_capability_contract.py::test_models_table_has_all_perf_columns_and_live_nulls_stamped`
     — `40 live-lane capability null(s) unstamped`, first three
     `('commandcode', 'meta/muse-ember-1.1:free', cap_image_generation/cap_embedding/cap_computer_use)`.
- The two tests added by the tip commit (`tests/test_probefix_error_scope.py`,
  `tests/test_probefix_retraction.py`) are inside the 3384 passed — the tip's own product change is
  green; the red is inherited, not introduced by `9098fa7e`.
- Bounded 50-run window: **4 failure, 46 success**, and the 4 failures are exactly the streak above.
  No other failing arm appeared.
- **Queue condition: 0 runs in flight** at 15:38Z. The 30–64 min full-suite queue pressure tracked
  by `RELEASE-2026-12-09-004` is currently clear; the finding stands as a structural property of
  every bookkeeping carrier, not as a live backlog this pass.
- Structural consequence unchanged: the matrix gate cannot be closed by a releng pass that pushes
  its own carrier, because the carrier push mints a fresh run at the new tip.

## 5. Release tooling — preflight and build re-executed at this tip

- Repository-owned publish path (inventory re-read, not inherited): `scripts/release_driver.py`
  (verbs `check`, `build`, `verify-checksums`, `cut`; fail-closed), `Makefile` targets
  `release-check`, `release-build`, `release-dry-run`, runbook
  `docs/releases/release-readiness.md`. The CI workflow triggers on push-to-main, pull_request and
  workflow_dispatch only — there is **no tag-triggered workflow**, so the in-repo driver is the
  single publish path.
- Read-only preflight from the clean detached worktree at `9098fa7e`, exit status captured before
  any filtering:

```
scripts/release_driver.py check --tag v0.3.0      -> exit 0
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 9098fa7e8288 is an ancestor of origin/main
CHECK PASSED: v0.3.0 is cuttable from <isolated worktree> (nothing was written)
```

- Build leg, in the same isolated worktree, output outside the checkout: **exit 3 first** —
  `setuptools is not importable` on **system `python3`** and again on the **project `.venv`**
  (`/home/kara/task-router/.venv` also lacks setuptools). That reproduces
  `RELEASE-2026-12-09-005` a third and fourth time; no new row is owed, the row already owns it.
- With a provisioned scratch interpreter (`python3.11` venv carrying `setuptools` 84.2.1 and
  `build`), the same build verb returned **exit 0**: `BUILD OK: 2 artifacts + SHA256SUMS`.
  `task_router-0.3.0-py3-none-any.whl` 34,104 B, `task_router-0.3.0.tar.gz` 968,895 B, and the
  driver's own `verify-checksums` verb recomputed both digests (`CHECKSUMS OK`, exit 0). The
  worktree was `git status --porcelain` → 0 lines before and after the build.
- The build leg therefore proves the tree is **mechanically cuttable from a provisioned
  interpreter** and **not cuttable from either documented host interpreter as provisioned today**.

## 6. Deployed-binary staleness

- Serving process: `python3 /home/kara/task-router/scripts/router_server.py --mode read-only
  --host 127.0.0.1 --port 9391`, PID 1685976, started **Mon 2026-12-07 11:07:10 -0500**
  (etimes 342,043 s ≈ 3.96 d at measurement).
- `scripts/router_server.py` last changed at **`776b5474` (2026-12-09 11:25:24 -0500)**,
  `fix(router): gateway caller-key 401 is not provider health`. The serving process booted **two
  days before** that commit, so the live process cannot contain that fix. **Stale confirmed by
  timestamp ordering, not by a version string** (the process exposes no build identity).
- Tailnet `:9092` and `:9391` are `socat` front-ends (PIDs 4104334/4104335) to the same local
  sockets; `:9093` is a second `python3` (PID 2166934). This is the recurring TR-255 class owned by
  `RELEASE-2026-11-08-001` and restated by `TR-1000976681059254` — carried, not re-filed.

## 7. Root cause — the 40-vs-48 split is the pre-suite seed, and it reproduces exactly

`QA-TASKROUTER-38` recorded that the hosted arm reported **40** unstamped nulls with first lane
`commandcode/meta/muse-ember-1.1:free` while a clean-machine run reported **48** with first lane
`opencode-go-2/muse-ember-1.1-free`, and left that difference unexplained. This pass resolves it.

1. The CI workflow runs a registry seed step (`python3 -m scripts.router_seed`) **before** the test
   suite (`.github/workflows/ci.yml` lines 102–113). That step is not read-only: it **rewrites the
   tracked tables in the workspace** (`synced data/tables -> <root>/data/tables`).
2. Measured in the clean worktree at `9098fa7e`: `data/tables/models.jsonl` blob
   `a17882e200370f822321b7f4a859f109` → after the seed step **`696174c6e8c851e075297f8612ff2502`**;
   `git status --porcelain` went from 0 to 2 paths. The committed bytes and the tested bytes differ.
3. Running only the three failing tests on the **unseeded** committed tree: `3 failed in 1.38s`
   with **48** unstamped pairs, first lane `opencode-go-2/muse-ember-1.1-free`.
4. Running the identical three tests **after** the seed step: `3 failed`, with **40** unstamped
   pairs and first lane `('commandcode', 'meta/muse-ember-1.1:free', 'cap_image_generation')` —
   byte-identical to the hosted message, including the `2398 == ((1843 - 5) + 552)` arithmetic and
   the pricing-audit tuple.

Conclusions this supports, and what it does not:

- **Supported:** the arm is deterministic, not a load flake (fails in 1.38 s on a quiet host); the
  hosted population is produced by the pre-suite seed; a local repro that skips the seed reads a
  *different registry* and must not be read as a faithful gate.
- **Supported:** the committed tree carries three **live** `muse-ember-1.1` rows —
  `opencode-go-2/muse-ember-1.1-free`, `openrouter/meta/muse-ember-1.1:free`,
  `commandcode/meta/muse-ember-1.1:free` — all with no `archive`/`disabled`/`valid_to` marker and
  unstamped capability nulls.
- **Not claimed:** which of the seed source or the tests' pinned arithmetic is "wrong". That is a
  design decision for the owning row, and this lane does not develop.
- **Reconciled with the predecessor fire's framing.** `task-router-releng-2026-12-11-14-51-30`
  attributed the red to data-table invariants: the tests pin the committed
  `data/tables/*.jsonl` while the model-refresh cron keeps appending arrivals. That is the *why it
  recurs* axis and this section does not contradict it. This section adds the *why local and hosted
  disagree* axis: the suite does not read the committed table at all in CI — a pre-suite seed
  rewrites it first. Both are needed: the cron appends arrivals, and the seed is what turns those
  arrivals into the specific 8-row and 40-pair deficits the assertions report.

## 8. Board state (committed tree at the tip)

- 648 rows. Status census: `complete` 396, `pending` 210, `done` 11, `blocked` 9, `superseded` 9,
  `review` 6, `todo` 3, `failed` 3, `closed` 1.
- Open-by-priority (pending + in_progress + todo + review + blocked): P0 2, P1 65, P2 76, P3 85.
- 9 blocked rows: `TR-226`, `TR-266`, `TR-1000242751831738`, `QA-TASKROUTER-7`, `-9`, `-10`, `-11`,
  `-12`, `RELEASE-2026-12-08-001`.
- Every row in the file parses as a JSON object (648/648) — no torn or non-object line at the tip.
- Defer deadlines **at or before today (2026-12-11)**, i.e. lapsed and re-examined this pass:
  - `QA-TASK-ROUTER-FOREMAN-1` and `-2` — `defer_review_by 2026-12-10`, `deferred true`,
    `owner_approval null`. Both are explicitly **owner-gated** on bunker-mvp co-tenant risk
    acceptance. The review date has now lapsed with **no owner decision recorded**, so the rows sit
    past their review date while still blocked on the same owner act. Recorded, not re-deferred by
    this lane — moving an owner-gate review date is the owner's call, and the pass must not read a
    lapsed date as a lifted gate.
  - `INT-CI-19` (`review`, `defer_review_by 2026-12-05`) — its stated unblock is a hosted green main
    run after `TR-CI-001`; hosted main is currently **red** (§4), so the unblock condition is unmet.
  - `TR-371` is `complete` with a lapsed review date — no action owed by this lane.
- Newest open defer deadline: **2026-12-20** (`RELEASE-2026-10-22-001`, `TR-382`).
- `TR-DISK-001` (`2026-12-12`) is one day from its review date; carried.

## 9. Release surface

0 local tags, 0 remote tags (`git ls-remote --tags` rc=0, empty), 0 GitHub Release objects. The
in-tree version surface (0.3.0) has no tag baseline — `RELEASE-2026-11-14-001`.

## 10. Ledger enumeration (this fire's ordinal)

The lane's ledger family is `task-router` / domain `event`, month partitions 2026-12 (and 2026-11
for continuity). The enumeration reads **both** `current.jsonl` and the numbered shards, because a
tick's key can land in a shard rather than in `current.jsonl`.

- Result: **16 distinct `task-router-releng-2026-12-11-*` tick ids** carry keys before this fire —
  07-02-05, 07-24-42, 08-04-45, 09-02-28, 09-13-05, 09-25-57, 10-52-51, 11-48-42, 12-22-16,
  12-54-34, 13-14-55, 13-32-12, 13-48-52, 14-11-34, 14-25-18, 14-51-30 — and **zero keys name
  `2026-12-11-15-02-07`** → first fire of this tick, the seventeenth fire of 2026-12-11 in the
  family.
- This enumeration was run **after** the first draft of §0 was written, which is exactly the order
  error §0's correction records. The lesson is recorded rather than hidden: enumerate the family
  BEFORE drafting lineage, not after.
- The ledger record for this pass is minted after the carriers land and its key is read back.

## 11. Cut gates — ordered by the driver's own gate order

Read from `scripts/release_driver.py`, in the order the script checks, with the mechanical
preconditions first so the next reader sees the blockers a worker can close before the one only the
owner can lift:

1. **Exact-tip CI green — FAILS.** `9098fa7e` run 48723296143 is red; 4-run streak on one arm (§4).
2. **Build interpreter provisioning — FAILS as provisioned.**
   `RELEASE-2026-12-09-005`: neither system `python3` nor the project `.venv` can import setuptools.
3. **Build/tag commit binding — OPEN.** `RELEASE-2026-12-09-001`: the driver can build from a
   different commit than the tag target.
4. **Release notes current — FAILS.** `RELEASE-2026-12-10-002`: `[0.3.0]` predates TR-409 and the
   probe-fix surface.
5. **Candidate-bound GitReins verdict — ABSENT.** `RELEASE-2026-11-14-002`.
6. **Dogfood/QA bound to the candidate — UNVERIFIED.** The newest clean-machine battery
   (`QA-TASKROUTER-37`/`-38`) is bound to `cd1916fa`, not to this tip; `TASKROUTER-DOGFOOD-1`
   pending since 2026-12-01.
7. **Serving matches the candidate — FAILS.** `RELEASE-2026-11-08-001` (§6).
8. **Version baseline for the in-tree 0.3.0 — ABSENT.** `RELEASE-2026-11-14-001` (no tag).
9. **Owner authorization — ABSENT.** `RELEASE-2026-10-22-001` is `deferred true` with
   `defer_review_by 2026-12-20`; no owner statement names project + version + baseline for a first
   publication.

Arm 1 alone holds the cut. Arms 2–9 are carried; none is newly discovered this pass except the
mechanism in §7, which explains an already-owned arm rather than adding a new blocker.

## 12. What this pass wrote, and what it deliberately did not

Planned and executed writes (referenced by path, not by invocation):

- This artifact, committed at the authority tip as `b9f79b75` and **published on the non-gated ref
  `refs/heads/releng/2026-12-11-1502`** (carrier of the board commit: `9be7c478`), because main's
  own pre-push CI-truth gate refused `origin/main`:
  `CI GATE: RED — coding-hermes/task-router@9098fa7e8 (branch tip) newest completed run concluded
  'failure'`. The override was NOT used — a docs+board carrier is not the red's fix, and spending
  the hatch there converts every future red into "the carrier landed anyway". `origin/main` remains
  frozen at `9098fa7e`; the local ref `refs/carry/releng-2026-12-11-1502` names the same tip so a
  worktree reap cannot orphan the commits.
- Two **audit events** (no status change) on the owning rows:
  `INT-CI-35` (hosted arm extended to the tip; 4-run streak; exact failing test names and counters)
  and `QA-TASKROUTER-38` (the seed-rewrite mechanism that explains the 40-vs-48 split).
- One rolling-row refresh of `RELEASE-2026-10-22-001`: candidate/tip/CI cells rebound to this tip
  and this run, evidence cells rebound to this artifact, posture and delta re-measured, note
  appended. Status, deferral and title untouched.
- **Board handoff is UNFINISHED in the sense that matters:** the rows and events live on the carrier
  ref, not on `origin/main`, so no fleet reader sees them yet. The next fire that can push owes the
  re-issue, and the harvester may sweep these lines under its own identity — a sibling commit
  carrying them is a coherent landing, not a lost write.

Deliberately not done: no tag, no Release, no build publication, no version or CHANGELOG edit, no
service restart, no shared-checkout fast-forward or reset, no driver `cut` verb, no worker
dispatch, no new blocker row (every finding above is already owned), and no use of the red-push
override.
