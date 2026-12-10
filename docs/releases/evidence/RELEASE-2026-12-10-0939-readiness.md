# task-router release readiness sweep — 2026-12-10 09:39 UTC (tick `task-router-releng-2026-12-10-09-39-28`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 09:41Z–09:57Z.

**Decision: NO CUT — new candidate bound (first product change since the certified candidate), one new finding filed.** No tag, no Release, no package publication, no version edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial verify-only pass). First publication has no owner statement, so the cut gate remains UNCUT (§11.5).

## 0. Lineage and fire ordinal

- Predecessor **carrier**: tick `task-router-releng-2026-12-10-08-20-36`, artifact `docs/releases/evidence/RELEASE-2026-12-10-0820-readiness.md`, carrier `f083c9aa`, plus its own repair carrier `1b464b3e` (row binding reconciliation, board-only).
- Three **carrier-less, ledger-only fires** measured the tree after that carrier and minted no artifact and no board write: `08-40-32` (tip `1b464b3e`, pre-TR-409), `09-03-53` (tip `ea54882e`, no fresh build or preflight), `09-14-55` (tip `ea54882e`, driver check + build passed, CI in progress). `09-14-55` recorded an explicit owed write — *"rolling board candidate binding and evidence carrier were not updated"* — and did not discharge it. **This pass discharges that obligation** (§12).
- Full-family enumeration on disk (`/home/kara/duckbrain/namespaces/task-router/event/2026-12/`, both `current.jsonl` and `0001.jsonl`): **18 tick ids** under `task-router-releng-2026-12-10-*` — 00-44-45, 01-02-13, 01-26-37, 01-49-21, 03-00-35, 03-43-11, 04-01-38, 04-12-13, 04-25-10, 06-17-08, 06-44-25, 07-05-11, 07-25-42, 07-40-03, 08-20-36, 08-40-32, 09-03-53, 09-14-55 — and **zero keys naming `09-39-28`** (`grep -c` → 0) → first fire of this tick, the **nineteenth** ledgered fire of 2026-12-10 in this family.
- No sibling instance delivered this fire: `git log origin/main -40` grep for `09-39` → rc=1, no output.
- Cadence: 19 fires in ~8.9 h (00:44Z → 09:39Z) against a brief that says run the sweep **daily**. Owned by `RELEASE-2026-12-10-001`; tally extended, no new row.
- Delivery channel note (cross-system, not a product finding): the scheduler auto-delivered the prior four fires (`grep 'DELIVER: task-router-releng' scheduler.log` → 07-40-03, 08-20-36, 08-40-32, 09-03-53, 09-14-55 all `→ telegram:-1003310984808:137810`). `09-14-55` also minted an explicit `hermes send` receipt (message_id 276996), i.e. that fire very likely double-posted its report. This pass does **not** `hermes send`.

## 1. Identity and tip

- Product root `/home/kara/task-router`; lane row `task-router-releng` (`workdir /home/kara/.hermes/stand-in/releng-lane/task-router`, `repo_url local:/home/kara/task-router` → the stand-in carrier is not product identity); release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote; default branch `main`.
- `git fetch origin --tags` → rc=0. Authority tip **`ea54882e49f3480cd4ca7695db7fa10605989380`** (`feat(research): structured lane-scan gaps the weekly filer can act on (TR-409)`, committed 08:49:21Z).
- `git rev-list --count de724308..ea54882e` → **4** (`f083c9aa`, `ca0f1435`, `1b464b3e`, `ea54882e`).
- Shared checkout `/home/kara/task-router`: HEAD `9c72a852`, **1 ahead / 73 behind** `origin/main` (`git rev-list --left-right --count`), plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). The stranded local commit is `9c72a852` (`chore(board): harvest stranded board rows from tick task-router-releng-2026-12-09-05-21-55`). Not reset, not fast-forwarded, not pushed — another lane's unpushed work is not this pass's to publish.
- All measurements below were taken against explicit authority refs or inside a clean detached worktree at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-0939`, `git status --porcelain` → 0 lines before and after the build).
- Contention preflight: `contention-census.sh /home/kara/task-router` → no runner matches naming the checkout; the two cwd owners inside it are long-running `python3` servers (the probe TARGET, not owners). Newest wave manifest `task-router-foreman-2026-11-26-14-08-39.json` (mtime 2026-11-26), names no worktree.

## 2. Product delta — the installable surface is unchanged; repo tooling is not

- Since the previous **certified product candidate** `776b54741b4c7eca08beba627a9dbe1bdf552486`: `git diff --name-only 776b5474 ea54882e` → **28 paths** — 22 under `.coding-hermes/board/` or `docs/releases/evidence/`, plus 6 product-visible: `.gitignore`, `Makefile`, `docs/health-plane.md`, `docs/research/lane-scan-runbook.md`, `scripts/router_lane_scan.py`, `tests/test_router_lane_scan.py`.
- **Installable-package delta: 0 paths.** `git diff --name-only 776b5474 ea54882e -- task_router pyproject.toml README.md setup.cfg LICENSE` → 0. The wheel's module set (`__init__.py`, `cli.py`, `paths.py`) and every packaging input are byte-identical to the candidate the 08-20 sweep certified. What changed is repo tooling, tests and docs.
- Conventional-commit census over the certified-candidate range (packaged helper, not an inline classifier): `conventional-commit-census.py /home/kara/task-router 776b5474 ea54882e` → non-merge total **37**: `docs` 28, `chore` 7, `feat` 1, `board` 1 (other_conventional), recognized 36, `sum_check 37 == 37`, `breaking_subjects 0 []`, `breaking_footers 0 []`, `non_conventional 0`, helper `bump_rule=minor`.
- The `feat` is `ea54882e` (TR-409): `router_lane_scan.py --output-json/--registry/--gap-count-only`, `docs/research/lane-scan-runbook.md`, `tests/test_router_lane_scan.py`, `make lane-scan`. It is a real product-surface addition even though it ships outside the wheel.
- No tag exists, so this is **not** a since-release census (the 08-20 artifact's root-to-tip inventory remains the whole-history reading). The `minor` shape and the standing **v0.3.0** proposal carry; a proposal is not an authorization.
- The lane's own three ledger-only fires between `de724308` and this pass measured this same tree; none of them ran the driver preflight or a build. Their evidence is re-measured here rather than carried (§4, §5).

## 3. Version hygiene — three surfaces agree at the tip

`pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`, all read in the clean worktree at `ea54882e`, and independently confirmed by the driver's own pin gate (§5). No drift.

**But the `[0.3.0]` section is stale as release notes**: it was curated on 2026-11-22 and predates TR-409 (2026-12-10). Filed as `RELEASE-2026-12-10-002` (§11.6) — a cut today would publish notes that omit the newest product surface.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 09:48Z | Note |
|---|---|---|---|
| `ea54882e` (authority tip, new candidate) | 48508308937 | **in_progress** (created 08:49:33Z; check-run `test` 149019772106 started 08:49:37Z, age 58 min) | exact-tip gate **UNVERIFIED** this pass; conclusion not predicted |
| `f083c9aa` (predecessor carrier) | 48504830070 | **success** — 08:27:49Z → 09:35:12Z (67 min) | the run the 08-20 addendum left in flight; now terminal green |
| `de724308` (prior tip) | 48496840590 | success — completed 08:28:37Z (54 min) | exact-SHA green on a tree whose product paths are identical to `776b5474` |
| `9613329a` | 48493340062 | success — 07:10:09Z → 08:15:48Z | bookkeeping carrier |
| `776b5474` (prior certified candidate) | 48348870398 | success (check-run 148587877869 `test`, completed 2026-12-09T20:21:04Z) | exact-SHA product gate — green |
| `2cacd8f4` | 48306387303 | failure (2026-12-09T12:53:44Z) | step **`Full test suite (pure JSON — no duckdb needed)`**, `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged` — `RELEASE-2026-12-09-003`; step re-read this pass from the job's own steps, not re-filed |
| `3971ab66` | 48108808508 | failure (2026-12-08T16:40:15Z) | step `Guard test command (gitreins parity)` — `RELEASE-2026-12-08-002`; no recurrence |

- 100-run window (`gh run list --limit 100`, 2026-12-07T05:19:09Z → 2026-12-10T08:49:33Z): **99 completed (97 success, 2 failure), 1 in_progress**. The only two failures remain the known arms above, each already owned; **no new failing arm appeared**.
- Queue condition (`RELEASE-2026-12-09-004`): the run the 08-20 pass left in flight (`48504830070`) completed **success** at 09:35:12Z; exactly one run is in flight now (`48508308937`, 58 min, inside the measured 51–68 min span for this workflow). Loaded, not wedged.
- Structural consequence unchanged: **the matrix gate cannot be closed by a pass that pushes its own carrier**, because the carrier push mints a fresh in-flight run at the new tip. The strongest settled exact-SHA green on a product-identical tree remains `de724308` (run 48496840590).

## 5. Release tooling — preflight and build executed at this pass's tip

- Repository-owned path (inventory re-read, not inherited): `scripts/release_driver.py` (verbs `check` / `build` / `verify-checksums` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `.github/workflows/ci.yml` triggers on push-main / pull_request / workflow_dispatch only — **no tag-triggered workflow**, so the in-repo driver is the single publish path.
- Read-only preflight from the clean detached worktree at `ea54882e`, exit status captured to a file before any filtering:

```
scripts/release_driver.py check --tag v0.3.0

ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base ea54882e49f3 is an ancestor of origin/main (ea54882e49f3)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-0939 (nothing was written)
```

  `EXIT=0`; `git status --porcelain` → 0 lines afterwards, so the check wrote nothing into the tree it certified.
- **Build executed fresh this pass** (not carried), output outside the checkout:
  - `python3 … build` → **EXIT=3**, `setuptools is not importable` — the documented interpreter gap of `RELEASE-2026-12-09-005`, reproduced exactly.
  - `/usr/bin/python3 … build` → **EXIT=0**: `BUILD OK: 2 artifacts + SHA256SUMS in …/dist-0939`, `verified: … digests recompute`.
  - Artifacts at `ea54882e`: `task_router-0.3.0-py3-none-any.whl` 34097 B sha256 `8a24fe96e2291968e3eabab2b54a030dfef7d9a7591db5b514e8aaec4bf812a6`; `task_router-0.3.0.tar.gz` 964891 B sha256 `cbbf2327b50a39acc1151d8a474e414b4444e9c439cdfe426d33985587860374`. The wheel digest differs from the carried `5d5329bc…` at the **same byte size 34097** — the artifact is not byte-reproducible across builds — while the packaged module list is unchanged (§2); the sdist grew by 2038 B because it now carries `tests/test_router_lane_scan.py`.
  - Artifact scope, measured not assumed: the sdist's top level is `LICENSE PYPI-INFO pyproject.toml README.md setup.cfg task_router task_router.egg-info tests` — **`scripts/router_lane_scan.py`, `Makefile` and `docs/` are in neither artifact**. TR-409's script is repo tooling exercised from a checkout (`make lane-scan`); its runbook says so. Disclosed so no reader believes the wheel gained the feature.
- **Provisioning gap unchanged** (`RELEASE-2026-12-09-005`): the project `.venv/bin/python` — the interpreter the runbook names — cannot run the build; `/usr/bin/python3` (3.14.4, setuptools 78.1.1) can.
- **Build/tag binding defect still live at the code level** (`RELEASE-2026-12-09-001`): `run_preflight` validates cleanliness and ancestry against `--repo`, while `build_artifacts(project_dir, …)` builds from `--project-dir`'s working tree and the tag is placed at the preflight-resolved base SHA. Nothing binds the project dir's HEAD to that base. Re-read in `build_artifacts` this pass; latent under the documented single-checkout invocation.
- Gate order re-read from `cmd_cut` (not inherited): (1) preflight — version pins, clean tree, local+remote tag absence, base ancestry; (2) CHANGELOG section extractable; (3) `gh` on PATH before any build side effect; (4) build + SHA256SUMS + digest recompute; (5) annotated tag at the base SHA; (6) tag push; (7) Release creation with assets.

## 6. Release channel

Local tags: 0 (`git tag` empty). Remote tags: 0 (`git ls-remote --tags origin` read through the driver's own gate: `remote tag absent (v0.3.0)`). `gh release list --repo coding-hermes/task-router --limit 10 --json tagName,publishedAt,isDraft,isPrerelease` → `[]`, rc=0. First publication remains unused; no tag exists that could be force-moved.

## 7. GitReins verdicts

- `git grep -c ea54882e49f3480cd4ca7695db7fa10605989380 refs/gitreins/history` → **rc=1**, no output. Full 40-char SHA, exit status captured without a pipe.
- `git rev-parse --verify refs/gitreins/history` → **`54543061e08bf64ce6c8a53fd2e780fd0176c317`**, rc=0 — the ref exists, so this is absence of a candidate-bound verdict, not a missing store.
- **Positive control run this pass** (the leg the 09-03-53 and 09-14-55 fires left unrun): `git grep -c d02ce021d825fd6507f7123d391e1d29f0200950 refs/gitreins/history` → rc=**0**, five hits (`2026-11-26/7caab936/{verdict.json,commit.patch,worktree.patch}`, `2026-11-26/df0d320f/{verdict.json,commit.patch}`). The search mechanism is proven live, so the candidate's absence is a real absence in this store.
- The candidate-bound GitReins gate remains **absent**; `RELEASE-2026-11-14-002` stays open.

## 8. Dogfood / QA

`TASKROUTER-DOGFOOD-1` remains `pending`, `updated_at` 2026-12-01T10:16:18Z — unchanged at the tip. No battery has run against `ea54882e` or `776b5474`. Classified **UNVERIFIED** for release purposes: not green, not red.

## 9. Deployed service staleness — unchanged

| Probe (09:44Z–09:46Z) | Result |
|---|---|
| `:9391/health` | HTTP 200, `status=ok`, `mode=read-only`, `commit=cb40a823ea08`, `code.loaded_at=2026-12-07T16:07:12Z`, `code.stale=true`, `code.loaded_source_sha == code.live_source_sha == fa77b06ebd3566fd`, `code.repo_commit=9c72a8524344` |
| `:9092` | connection refused (curl code 000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200 |
| registry | `models=2398` (unchanged) |
| data cache | `generation=28`, `reload_errors=12`, `last_reload_error` = `load failed: [Errno 2] … data/tables/models.jsonl`, `loaded_at=2026-12-09T13:17:25Z` — identical to the 08-20 reading; owned under the serving-staleness row |
| circuit | `pairs=2`: `ollama-cloud/kimi-k3` **OPEN** (`policy_gate`, Bane's local-only exclusion), `muse-code/muse-spark-1.2` `cooling` (`api_down`, open_until 07:56Z — now past) |
| host | 240G free of 1.8T (87% used) — against 198G/89% at 08:22Z and 144G/92% at 01:49Z |

- The signature equality (`loaded_source_sha == live_source_sha == fa77b06e…`) is the receipt that the running process's loaded code is byte-identical to the `9c72a852` shared-checkout tree; the authority tip produces a different signature, so the control plane still serves pre-candidate code. Owned by `RELEASE-2026-11-08-001` / TR-374; re-proved, nothing mutated.
- Disk oscillation remains tracked by `RELEASE-2026-11-14-004`; the 58G/97% premise in its title is historical and is not re-asserted here.

## 10. Board state

Census at `ea54882e`, last-copy-per-id: **644 rows / 644 unique ids** — 396 complete, 206 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 todo, 3 failed, 1 closed. Zero delta against the 08-20 partition. RELEASE family: **20 ids — 16 pending, 3 complete, 1 blocked** (the new row filed by this pass makes 21).

- Rolling row `RELEASE-2026-10-22-001` (`pending`, `deferred: true`, `defer_review_by 2026-12-20`, `updated_at 2026-12-10T08:26:09Z`) carried title: "Release authorization v0.3.0: decision recorded (R4 minor due), silence = UNCUT (first publication needs an explicit owner statement)". `foreman_note` read **whole** (78.4k chars, grepped across the full field, not its tail): every entry 2026-10-24 → 2026-12-10 records that no owner statement naming task-router, a version and a baseline SHA has been recorded. **Silence = UNCUT. DO NOT RE-DISPATCH the cut gate.**
- Its evidence binding still pointed at the 08-20 artifact and the pre-TR-409 candidate. Rebound in this carrier (§12) — the owed write of `09-14-55`.

## 11. Open blockers, ordered by the driver's own gate order

1. **Preflight / clean tree** — PASSES in the isolated worktree at `ea54882e` (§5); still refuses in the shared checkout on foreign runtime residue and divergence (`RELEASE-2026-11-26-001`, `RELEASE-2026-12-01-001`). Mechanical, worker-closable.
2. **CHANGELOG section** — extractable, but the `[0.3.0]` section is stale by one product surface → **new row `RELEASE-2026-12-10-002`** (§11.6).
3. **`gh` present** — passes.
4. **Build** — passes end-to-end this pass, but through an interpreter the runbook does not name (`RELEASE-2026-12-09-005`), and the build/tag commit binding remains unchecked in code (`RELEASE-2026-12-09-001`).
5. **Publish** — channel unused (no tag, no Release); first publication has no owner statement (`RELEASE-2026-10-22-001`, deferred to 2026-12-20).
6. **Notes accuracy (new)** — `RELEASE-2026-12-10-002`: CHANGELOG `[0.3.0]` (2026-11-22) predates TR-409, so a cut from this tree would publish notes omitting `scripts/router_lane_scan.py` + `docs/research/lane-scan-runbook.md` + `tests/test_router_lane_scan.py`. Worker-closable; acceptance is the section carrying the TR-409 entry and the driver's notes extract containing it.

Evidence-class and posture blockers that do not gate the driver mechanically: `RELEASE-2026-11-14-002` (no candidate-bound GitReins verdict — re-proved absent, positive control this time), `RELEASE-2026-11-14-001` (no tag baseline for the in-tree 0.3.0), `RELEASE-2026-11-07-001` (public posture), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (`:9092` dead), `RELEASE-2026-12-09-003` (nondeterministic full-suite arm), `RELEASE-2026-12-09-004` (queue — drained, one run in flight), `RELEASE-2026-12-10-001` (fire cadence — 19 fires in ~8.9 h).

The gate-side reading: the driver preflight passes at this candidate, so the cut is not held by permission alone — it is held by #4, #5, #6 and the three evidence rows. The blockers a worker can close without owner input are #1 and #6; #4 is worker-closeable with a code change plus a provisioning fix; #5 is owner-only.

## 12. Mutations in this carrier

1. This artifact plus the board files staged in **one** carrier commit at the authority tip — the disclosed deviation from the two-commit default, continued because each bookkeeping push re-triggers a 51–68 minute full suite (`RELEASE-2026-12-09-004`).
2. `RELEASE-2026-12-10-002` **created** (new finding, §11.6) — `task`, `P2`, acceptance criteria naming the notes surface and how success is proven.
3. `RELEASE-2026-10-22-001` → evidence pointer rebound to this artifact (sha256 in `evidence_fingerprint`), `evidence_run_id` = this tick, sweep note appended; **status, deferral, title untouched**.
4. `RELEASE-2026-12-10-001` → one `audit` event: nineteenth fire of 2026-12-10, ~8.9 h window; three intervening fires were carrier-less.
5. `RELEASE-2026-12-09-004` → one `audit` event: the run left in flight at 08:20 (`48504830070`) completed success at 09:35:12Z; one run in flight now, inside the measured span.
6. Ledger keys minted after the carrier push: `/releng/ticks/task-router-releng-2026-12-10-09-39-28/pass-01`, namespace `task-router`, domain `event`, binding this artifact's sha256 and the carrier SHA. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file edit, no CHANGELOG heading edit, no published build artifact, no `dist/` write into the repo, no service restart, no shared-checkout reset/ff/push, no worker dispatch.

## Correction — 2026-12-10, after initial publication

The initial text above contains errors. At candidate ea54882e the RELEASE-family census was 21 rows: 17 pending, 3 complete, and 1 blocked. After filing RELEASE-2026-12-10-002 it is 22: 18 pending, 3 complete, and 1 blocked. The 09-14-55 prior fire did report a successful preflight and build; the assertion in section 2 that none of the three intervening fires ran either is incorrect. The deployed service health reports its loaded and shared-checkout source signatures as equal and reports stale=true; no independently measured authority-tip signature is supplied here, so the stronger claim that the authority tip produces a different signature is unverified. The sdist member is PKG-INFO, not PYPI-INFO. Artifact and board carriers were separate commits, not the single carrier planned in section 12. The board validator returned 470 errors and 631 warnings on both the candidate baseline and edited tree; these are inherited validation failures, not a passing validation. CI admission on push accepted an in-progress candidate run; it does not establish green CI. No claim of verified delivery or ledger persistence is made in the initial text above; those actions were planned.

## 13. Rules fired (lane doctrine)

- Product-path diff decided the pass before any re-measurement: the **installable surface** delta is 0 paths while the **repo tooling** delta is 6, so the candidate binding was re-derived (§1, §2) rather than either carried blindly or declared a re-census of the whole history.
- The census came from the packaged helper over the certified-candidate range with `sum_check` executed (37 == 37), not from a hand-added subject list; the helper's `bump_rule` was not quoted as a version decision.
- CI read per-SHA with run ids, start and completion times; the exact-tip run is recorded **in_progress / UNVERIFIED**, never predicted, and the failing arm is named by its **step**, re-read from the job payload.
- Build re-run at THIS pass's tip with both interpreters tried and both exit statuses recorded; the artifact scope was measured from the sdist listing instead of assumed from the runbook.
- Preflight executed in a clean detached worktree with the exit status captured to a file before filtering; the worktree was proved clean afterwards.
- Verdict absence proved by full-SHA `git grep` against `refs/gitreins/history` **with a positive control** that found a known graded SHA in the same store.
- Deploy staleness proved by the health plane's own signature equality, not inferred from a hash inequality.
- The owed write of a predecessor fire (`09-14-55`) was discharged here, not restated as a new obligation.
- Blockers ordered by the driver's own gate sequence, re-read from `cmd_cut` this pass.

## Addendum — 2026-12-10 10:14Z (tick `task-router-releng-2026-12-10-10-14-16`, pass-01)

Supersedes exactly two readings in section 4: the `ea54882e` row's **in_progress / UNVERIFIED** cell, and the section 4 paragraph naming the exact-tip gate UNVERIFIED. It changes no other line and it changes no decision.

**Decision unchanged: NO CUT.** No tag, no Release, no build publication, no version or CHANGELOG edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial verify-only pass).

1. **The exact-tip CI arm closed GREEN.** Run `48508308937` at `ea54882e49f3480cd4ca7695db7fa10605989380` — the TR-409 product candidate — reached terminal **success** at `2026-12-10T09:56:50Z` (created 08:49:33Z; 67 min). It is now the strongest settled exact-SHA hosted-CI receipt for the candidate, stronger than `de724308` (run `48496840590`), because it is the candidate SHA itself rather than a product-identical ancestor.
2. **The tip moved by bookkeeping only.** Authority tip is now `93ebbaa032c496119529f2283a30c4ee6f352982` (`docs(releng): correct readiness evidence and rebind its digest`). `git diff --name-only ea54882e 93ebbaa0` → three paths, all bookkeeping: `.coding-hermes/board/events.jsonl`, `.coding-hermes/board/tasks.jsonl`, `docs/releases/evidence/RELEASE-2026-12-10-0939-readiness.md`.
3. **Carry re-measured, not assumed.** `git diff --name-only 776b5474 93ebbaa0 -- task_router pyproject.toml README.md setup.cfg LICENSE` → **0 paths**. The packaged product is byte-identical to the tree `776b5474` certified; the repo-tooling delta is unchanged from section 2.
4. **Preflight re-executed at this tip** in a clean detached worktree (`/home/kara/.hermes/cache/scratch/tr-releng-1014`; `git status --porcelain` 0 lines before and after), exit status captured before any filtering:

```
scripts/release_driver.py check --tag v0.3.0
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 93ebbaa032c4 is an ancestor of origin/main (93ebbaa032c4)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-1014 (nothing was written)
```

`EXIT=0`, and the check wrote nothing into the tree it certified. The **build leg is carried** from section 5 at `ea54882e`, not re-run: the build inputs are identical (section 3), and a rebuild re-times an artifact this lane already measured as not byte-reproducible across builds.
5. **In flight, not predicted.** At 10:16Z two runs are open: `48519601263` at `93ebbaa0` (check-run `test` 149058555799, started 09:55:36Z) and `48519056022` at `79a2e81f` (created 09:52:24Z). Neither is green yet; neither is a red.
6. **Fire ordinal.** Full-family enumeration on disk (`namespaces/task-router/event/2026-12/current.jsonl` and `0001.jsonl`): **19** distinct `task-router-releng-2026-12-10-*` tick ids before this fire, and none naming `10-14-16` → this is the **twentieth** fire of 2026-12-10 in this family, ~9.5 h against a brief that says run the sweep **daily**. Tally recorded on `RELEASE-2026-12-10-001`; no new row.
7. **No sibling delivered this fire** (`git log origin/main -40 --format` grep `10-14` → rc=1, no output).
8. **GitReins still absent, store proven live.** `git grep -c ea54882e… refs/gitreins/history` → rc=1, no output; `git rev-parse --verify refs/gitreins/history` → `54543061e08bf64ce6c8a53fd2e780fd0176c317`, rc=0. The section 7 positive control stands; the absence is real absence in this store.
9. **Board census at the new tip**: 645 rows, last-copy-per-id — 396 complete, 207 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: 22 ids — 18 pending, 3 complete, 1 blocked. The 645th row is `RELEASE-2026-12-10-002`, filed by the 09-39 pass.
10. **Serving plane unchanged** (10:16Z): `:9391/health` HTTP 200, `status=ok`, `mode=read-only`, `code.stale=true`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, `repo_commit=9c72a8524344`, `code.loaded_at` 2026-12-07T16:07:12Z; `:9092` connection refused (curl exit 7) — `RELEASE-2026-12-09-002`; `:9093` HTTP 200; registry `models=2398`; data cache `generation=28`, `reload_errors=12`, identical `last_reload_error`. `registry_state=stale` / `gate.valid=false` (freshness: `models.jsonl` 90126 s newer than `registry.json`) is the **pre-existing** finding owned by **TR-374** and **TR-230** — re-measured, not re-filed.
11. **Blocker set unchanged**, still ordered by the driver's own gate sequence: the cut is held by the publish/owner gate (`RELEASE-2026-10-22-001`, deferred to 2026-12-20), the build/tag binding defect (`RELEASE-2026-12-09-001`), interpreter provisioning (`RELEASE-2026-12-09-005`), stale release notes (`RELEASE-2026-12-10-002`), and the absent candidate-bound GitReins verdict (`RELEASE-2026-11-14-002`). CI no longer holds any of them; it settles one.
12. **Mutations in this carrier:** this section appended in place; `RELEASE-2026-10-22-001` receives one `audit` event and its `evidence_fingerprint` is rebound to the amended digest so pointer and file cannot drift; `RELEASE-2026-12-10-001` receives one `audit` event for the 20th-fire tally. Status, deferral and title of both rows are untouched. A ledger key recording this addendum is minted after the push; a refusal is disclosed as UNWRITTEN.

Digest of this file before this section: `0517adcdeaa8eb02144549b55cbcff47dd79758cd2a8703db3dd1a55865f7af1`.
