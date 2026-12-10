# task-router release readiness sweep — 2026-12-10 08:20 UTC (tick `task-router-releng-2026-12-10-08-20-36`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 08:22Z–08:30Z.

**Decision: NO CUT — carried, with one previously-UNVERIFIED arm now closed.** No tag, no Release, no package publication, no version edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial verify-only pass).

This pass is an **addendum pass**: the product tree is unchanged since the certified candidate, so no finding is withdrawn and no census is re-decided. What changed is the **CI arm** — the exact-tip run the 07:25 pass left `in_progress / UNVERIFIED` reached terminal **success** at 08:15:48Z, and that closure is recorded here rather than rewritten into the artifact whose digest it was not cited from.

## 0. Lineage and fire ordinal

- Predecessor **carrier**: tick `task-router-releng-2026-12-10-07-25-42` (pass-01), artifact `docs/releases/evidence/RELEASE-2026-12-10-0725-readiness.md`, carrier `de72430812ce5225bec3be0b5a7804ef063daebb`, committed **07:34:36Z**.
- Predecessor **fire**: tick `task-router-releng-2026-12-10-07-40-03` (pass-01) was a **carrier-less, ledger-only** pass — two records under `/releng/ticks/task-router-releng-2026-12-10-07-40-03/pass-01` (07:42:45.624Z and a 07:44:07.697Z self-correction), **zero commits** in the repository (`grep -c '07-40-03'` over `git log -20 --format='%h %s%n%b'` → 0, rc=1). It measured the same tip and minted no artifact, no board write and no carrier. It is a fire, not a predecessor carrier.
- Full-family enumeration on disk (`/home/kara/duckbrain/namespaces/task-router/event/2026-12/`): **14 tick ids** under `task-router-releng-2026-12-10-*` — 00-44-45, 01-02-13, 01-26-37, 01-49-21, 03-00-35, 03-43-11, 04-01-38, 04-12-13, 04-25-10, 06-17-08, 06-44-25, 07-05-11, 07-25-42, 07-40-03 — and **zero keys naming `08-20-36`** → first fire of this tick; the **fifteenth** ledgered fire of 2026-12-10 in this family. `02-48-17` remains the documented HTTP-403 ledger gap, not retroactively repaired.
- No sibling instance delivered this fire: `08-20-36` absent from a 20-commit log capture (rc=1).
- Cadence: 15 fires in ~8.4 h against a brief that says run the sweep **daily**. Owned by `RELEASE-2026-12-10-001`; tally extended, no new row.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main`.
- `git fetch origin --tags --prune` at 08:22Z → rc=0. Authority tip **`de72430812ce5225bec3be0b5a7804ef063daebb`**; `git rev-list --count de724308..origin/main` → **0** (zero commits after the predecessor carrier).
- Certified product candidate (carried): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**, ancestor of the tip.
- Shared checkout `/home/kara/task-router`: HEAD `9c72a852`, behind `origin/main`, plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Owned by `RELEASE-2026-11-26-001` / `RELEASE-2026-12-01-001`. Not reset, not fast-forwarded, not pushed.
- Every measurement below was taken against explicit authority refs or inside a clean detached worktree at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-0820`).

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 de724308` → **22 paths**: 21 under `.coding-hermes/board/` or `docs/releases/evidence/`, plus **`docs/health-plane.md`** — documentation only, identical to the two predecessor readings.
- Ship-path proof: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`, `readme = "README.md"`, no `MANIFEST.in`, no `setup.cfg`, no `setuptools_scm`, no package-data or include directives in the worktree at the tip. A markdown file under `docs/` is not declared into the wheel, and no sdist include rule names `docs/`.
- `git diff --name-only f8786f10 de724308` → **5 paths, all bookkeeping**: the two board JSONL files and three `docs/releases/evidence/*.md` carriers. This is the receipt that the **carried build is tree-equivalent to the tip on every shipped input**, including whatever the sdist carries.
- Delta since the predecessor carrier: `0` — the only commit after it does not exist.
- The `minor` shape and the standing `v0.3.0` proposal carry at measured SHA `776b5474`. A proposal is not an authorization.

## 3. Version hygiene — three surfaces agree at the tip

`pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`, all read at `de724308`, and independently confirmed by the driver's own pin gate in §5 (which also asserts `tag=v0.3.0`). No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 08:23Z | Note |
|---|---|---|---|
| `de724308` (authority tip) | 48496840590 | **in_progress** (created 07:34:47Z; check-run 148981112890 `test` started 07:34:50Z, age 48 min) | exact-tip gate UNVERIFIED this pass; conclusion not predicted |
| `9613329a` (prior tip) | 48493340062 | **success** — created 07:10:09Z, completed **08:15:48Z** (check-run 148969411678, 65 min) | **NEW: the arm the 07:25 pass left `in_progress` is now terminal green** |
| `45ef4c18` | 48490735013 | success — 06:51:20Z → 07:59:48Z (68 min) | bookkeeping carrier; product-identical tree |
| `f8786f10` | 48487680370 | success — 06:28:53Z → 07:24:47Z (56 min) | bookkeeping carrier; carries the build leg |
| `2905bd6e` | 48487226414 | success — 06:25:28Z → 07:16:17Z (51 min) | bookkeeping carrier |
| `776b5474` (product candidate) | 48348870398 | success (check-run 148587877869 `test`, completed 2026-12-09T20:21:04Z) | exact-SHA product gate — green |
| `2cacd8f4` | 48306387303 | failure (2026-12-09T12:53:44Z) | step `Full test suite`, `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged` — `RELEASE-2026-12-09-003`; not re-filed |
| `3971ab66` | 48108808508 | failure (2026-12-08T16:40:15Z) | step `Guard test command (gitreins parity)` — `RELEASE-2026-12-08-002`; no recurrence |

- 100-run window: **99 completed (97 success, 2 failure), 1 in_progress**. The only two failures remain the known arms above, each still owned; **no new failing arm appeared**.
- Queue condition (`RELEASE-2026-12-09-004`): **drained 3 → 2 → 1** in flight across the last two passes. Both departures since 07:10Z were **success**. Oldest remaining in flight 48 min — inside the 51–68 min span measured for this workflow (three of the four most recent completed runs took 51, 56, 65 and 68 min) — so the queue is loaded, not wedged.
- Structural consequence unchanged: **the matrix gate cannot be closed by any pass that pushes its own carrier**, because the carrier push mints a fresh in-flight run at the new tip. The last fully observed exact-tip green on a settled tree is `9613329a` (run 48493340062).

## 5. Release tooling — preflight executed at this pass's tip

- Repository-owned path: `scripts/release_driver.py` (verbs `check` / `build` / `verify-checksums` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `.github/workflows/ci.yml` triggers on push-main / pull_request / workflow_dispatch only — **no tag-triggered workflow exists**, so the in-repo driver is the single publish path.
- Read-only preflight from the clean detached worktree at `de724308`, exit status captured before any filtering:

```
scripts/release_driver.py check --tag v0.3.0

ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base de72430812ce is an ancestor of origin/main (de72430812ce)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-0820 (nothing was written)
```

  `EXIT=0`; worktree still clean afterwards (`git status --porcelain` → 0 lines), so the check wrote nothing into the tree it certified.
- **Build leg carried, not re-run**, with the reason stated rather than implied: the build was executed end-to-end by the 06:44 pass at `f8786f10`, and `git diff --name-only f8786f10 de724308` is bookkeeping-only (§2), so the shipped inputs are byte-identical. Carried receipt at `f8786f10`: `BUILD OK: 2 artifacts + SHA256SUMS`; wheel `task_router-0.3.0-py3-none-any.whl` 34097 bytes sha256 `5d5329bcf61e9f076d9b7af691bc103008c60259d6d39f3e46d266be7a9bcc19`, sdist `task_router-0.3.0.tar.gz` 962853 bytes sha256 `5ded11bd40af2b715f840dc42e2f82cc3f9a54d35f423036dfa788ae5ae614e8`.
- **Provisioning gap unchanged** (`RELEASE-2026-12-09-005`): `/usr/bin/python3` (3.14.4, setuptools 78.1.1) provides a build backend; the project `.venv/bin/python` — the interpreter the runbook names — does not.
- **Build/tag binding defect still live at the code level** (`RELEASE-2026-12-09-001`): `run_preflight` validates cleanliness and ancestry against `--repo`, while `build_artifacts(project_dir, …)` builds from `--project-dir`'s working tree and the tag is placed at the preflight-resolved `base_sha`. Nothing binds the project dir's HEAD to that base. Latent under the documented single-checkout invocation.
- Gate order read from `cmd_cut` (not inherited): (1) preflight — version pins, clean tree, local+remote tag absence, base ancestry; (2) CHANGELOG section extractable; (3) `gh` on PATH before any build side effect; (4) build + SHA256SUMS + digest recompute; (5) annotated tag at `base_sha`; (6) tag push; (7) Release creation with assets.

## 6. Release channel

Local tags: 0 (`git tag`, empty). Remote tags: 0 (`git ls-remote --tags origin`, empty, rc=0). `gh release list --repo coding-hermes/task-router`: empty, rc=0. First publication remains unused; no tag exists that could be force-moved.

## 7. GitReins verdicts

- `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → rc=**1**, no output (full 40-char SHA, exit captured without a pipe).
- `git grep -c 9613329ac6c4cc6f4fc100fe63326b20f2593b4a refs/gitreins/history` → rc=**1**, no output.
- `git rev-parse --verify refs/gitreins/history` → **`54543061e08bf64ce6c8a53fd2e780fd0176c317`**, rc=0 — the ref exists, so the readings are absence of a candidate-bound verdict, not a missing store. No positive control was re-run this pass; the store's existence is the only control measured.
- The candidate-bound GitReins gate remains **absent**; `RELEASE-2026-11-14-002` stays open.

## 8. Dogfood / QA

`TASKROUTER-DOGFOOD-1` remains `pending`, `updated_at` 2026-12-01T10:16:18Z — unchanged. No battery has run against this candidate. Classified **UNVERIFIED** for release purposes: not green, not red.

## 9. Deployed service staleness — unchanged

| Probe (08:22Z) | Result |
|---|---|
| `:9391/health` | HTTP 200, `status=ok`, `mode=read-only`, `commit=cb40a823ea08`, `code.loaded_at=2026-12-07T16:07:12Z`, `code.stale=true`, `code.loaded_source_sha == code.live_source_sha == fa77b06ebd3566fd`, `code.repo_commit=9c72a8524344` |
| `:9092` | connection refused (curl rc=7, code 000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200 |
| provider probe | `updated 2026-12-10T07:43:26Z`, age 39.2 min: DOWN 17 / OK 8 / SLOW 1 / DISABLED 3 of 29 — produced by pre-fix served code, not a provider-health verdict |
| registry | `models=2398`, `newest_valid_from=2026-12-09`, `age_days=1`; `gate.valid=false` with exactly one issue, the freshness warning (`models.jsonl` 90126s newer than `registry.json`) |
| data cache | `reload_errors=12`, `last_reload_error` = `load failed: [Errno 2] ... data/tables/models.jsonl`; `models.jsonl` cached at generation 28 from 2026-12-09T13:17:25Z. A served-code cache-path fault, filed under the serving-staleness row, not as a new release blocker |
| circuit | `pairs=2`, `open=1` (`ollama-cloud/kimi-k3`), classes `policy_gate` 1 / `api_down` 1 |
| host | 198G free of 1.8T (89% used) |

- The signature equality is the receipt that the running process's loaded code is byte-identical to the `9c72a852` tree; the tip produces a different signature, so the deployed control plane still serves pre-candidate code. Owned by `RELEASE-2026-11-08-001` / TR-374; re-proved, nothing mutated.
- The `gate.valid=false` freshness reading is the pre-existing finding owned by TR-374 and TR-230; **not re-filed**, disclosed so a reader of `/health` does not treat it as new.
- Disk reads 89% / 198G free, against 92% / 144G at the predecessor's 07:31Z probe and 83% / 313G at the 12-01 re-measure. The row `RELEASE-2026-11-14-004` tracks this oscillation; the 58G/97% premise in its title is historical and is not re-asserted here.

## 10. Board state

Census at `de724308`: **644 rows** — 396 complete, 206 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: **21 ids — 17 pending, 3 complete, 1 blocked**. Zero delta against the predecessor's 644 rows.

- Rolling row `RELEASE-2026-10-22-001` (`pending`, `deferred: true`, `defer_review_by 2026-12-20`, `updated_at 2026-12-10T07:33:08Z`) keeps its corrected title: "silence = UNCUT (first publication needs an explicit owner statement)". Its `foreman_note` was read **whole** (78,410 chars, grepped for the posture keyword across the full field, not its tail): every entry 2026-10-24 → 2026-12-10 records that no owner statement naming task-router, a version and a baseline SHA has been recorded. **Silence = UNCUT. DO NOT RE-DISPATCH the cut gate.**
- No new RELEASE-* row: this pass measured nothing that an existing row does not already own.

## 11. Open blockers, ordered by the driver's own gate order

1. **Preflight / clean tree** — PASSES in the isolated worktree at the tip (§5); still refuses in the shared checkout on foreign runtime residue and its divergence (`RELEASE-2026-11-26-001`, `RELEASE-2026-12-01-001`). Mechanical, worker-closable.
2. **CHANGELOG section** — passes (`[0.3.0]` extractable).
3. **`gh` present** — passes.
4. **Build** — passes end-to-end (carried receipt on a tree bookkeeping-different from the tip), but through an interpreter the runbook does not name; the documented venv path has no setuptools (`RELEASE-2026-12-09-005`). The build/tag commit binding remains unchecked in code (`RELEASE-2026-12-09-001`).
5. **Publish** — channel unused (no tag, no Release); first publication has no owner statement (`RELEASE-2026-10-22-001`, deferred to 2026-12-20).

Evidence-class and posture blockers that do not gate the driver mechanically: `RELEASE-2026-11-14-002` (no candidate-bound GitReins verdict — re-proved absent), `RELEASE-2026-11-14-001` (no tag baseline for the in-tree 0.3.0), `RELEASE-2026-11-07-001` (public posture), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (`:9092` dead), `RELEASE-2026-12-09-003` (nondeterministic full-suite arm), `RELEASE-2026-12-09-004` (queue lag — drained to 1 in flight this pass), `RELEASE-2026-12-10-001` (fire cadence — 15 fires in ~8.4 h).

The gate-side reading is unchanged: the driver preflight passes at this candidate, so the cut is not held by permission alone — it is held by #4, #5 and the three evidence rows. The one blocker a worker can close without owner input is #1; #4 is worker-closeable with a code change plus a provisioning fix; #5 is owner-only.

## 12. Mutations in this carrier

1. This artifact plus the board files below staged in **one** carrier commit at the authority tip — the disclosed deviation from the two-commit default, continued because each bookkeeping push re-triggers the 51–68 minute full suite (`RELEASE-2026-12-09-004`).
2. `RELEASE-2026-12-09-004` → one `audit` event: queue drained 2 → 1 in flight; both departures since 07:10Z were success; oldest remaining 48 min, inside the measured span; defect re-exercised, not re-filed.
3. `RELEASE-2026-12-10-001` → one `audit` event: fifteenth fire of 2026-12-10, ~8.4 h window, and the predecessor `07-40-03` was a carrier-less ledger-only pass.
4. `RELEASE-2026-10-22-001` → evidence pointer rebound to this artifact (sha256 in `evidence_fingerprint`) and a sweep note appended; status, deferral and title untouched.
5. Ledger keys minted after the carrier push: `/releng/ticks/task-router-releng-2026-12-10-08-20-36/pass-01` and `…-pass-01-delivery`, namespace `task-router`, domain `event`, binding this artifact's sha256 and the carrier SHA. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file edit, no CHANGELOG heading edit, no published build artifact, no `dist/` write into the repo, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row.

## 13. Rules fired (lane doctrine)

- Product-path diff decided the pass before any re-measurement; the census is carried at its measured SHA `776b5474`, never quoted as a tip count.
- A previously-pending CI arm that closed after the fact is recorded in a **sibling addendum plus audit events**, never rewritten into the artifact whose digest it was not cited from.
- CI read per-SHA with run ids, start and completion times named; the exact-tip run is recorded **in_progress / UNVERIFIED**, never predicted.
- The two reds in the 100-run window are attributed by **step name** and test identity to their owning rows; no new arm was invented.
- Preflight executed in a clean detached worktree at THIS pass's tip with the exit status captured before any filtering; the worktree was proved clean afterwards.
- The build leg was **carried with its measured SHA and a mechanical tree-equivalence proof** (`f8786f10..de724308` = 5 bookkeeping paths), not re-run to manufacture a fresh receipt.
- Verdict absence proved twice by 40-char `git grep` against `refs/gitreins/history` with the exit status captured without a pipe, plus a `rev-parse --verify` control that the ref exists.
- Deploy staleness proved by the health plane's own signature equality, not inferred from a hash inequality.
- Ledger ordinal decided by full-family enumeration on disk (tick id absent) and by a both-directions lineage reconciliation that classified `07-40-03` as a carrier-less fire rather than a missing carrier.
- Blockers are ordered by the driver's own gate sequence, re-read from `cmd_cut` this pass.

## 14. Addendum (dated correction, measured interval 08:23Z → 08:28:37Z) — the exact-tip arm closed GREEN

This section supersedes exactly two readings taken earlier in this pass: the `de724308` row in §4 (`in_progress`) and the §11 postamble line that reads "the exact-tip gate UNVERIFIED". Everything else in §1–§13 stands as measured.

- Run **48496840590** at `head_sha de72430812ce5225bec3be0b5a7804ef063daebb` reached terminal **success** at **2026-12-10T08:28:37Z** (created 07:34:47Z, 54 min; check-run 148981112890 `test`). Read from `gh api repos/coding-hermes/task-router/actions/runs/48496840590`.
- Timing, stated precisely because it decides what this pass could have carried: the closure is **65 seconds after this carrier's commit was created** (`f083c9aa`, 08:27:32Z) and before the delivery push (~08:33Z). The `in_progress` reading in §4 was correct when measured and could not have been corrected inside the committed artifact.
- Consequence for the release gate: the strongest exact-SHA hosted-CI receipt for this candidate is now **`de724308` — success, run 48496840590**, a tree that differs from the certified candidate `776b5474` only in 22 paths of which 21 are board/evidence and the remaining one is `docs/health-plane.md` (§2). The candidate's shipped paths therefore have a green hosted run bound to a product-identical tree, in addition to the direct candidate run 48348870398.
- This does **not** change the decision. The cut is still held by the owner gate (§11.5), the build/tag binding defect (§11.4) and the absent candidate-bound GitReins verdict (§7). It changes only the CI arm's standing: from UNVERIFIED to GREEN.
- The new tip `f083c9aa` carries run 48504830070, in flight at the time of this addendum — the structural point of §4 stands: a pass that pushes its own carrier cannot observe its own tip's run.
- Artifact digest changed by this append: the digest recorded at first landing was `72680e580bc02333fce23eccef14563bb56d3699cb675aa23448cd81aa5b35d4`; the digest of this amended file is recorded on the row's `evidence_fingerprint` and in the ledger correction record `pass-01-addendum`, which names both values so neither reading is orphaned.
