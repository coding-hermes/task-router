# task-router release readiness sweep — 2026-12-10 07:25 UTC (tick `task-router-releng-2026-12-10-07-25-42`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 07:28Z–07:40Z.

**Decision: NO CUT — carried. The tip did not move; the predecessor carrier IS the tip.** No tag, no Release, no package publication, no version edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial verify-only pass).

## 0. Lineage and fire ordinal

- Predecessor: tick `task-router-releng-2026-12-10-07-05-11` (pass-01), artifact `docs/releases/evidence/RELEASE-2026-12-10-0705-readiness.md`, carrier `9613329ac6c4cc6f4fc100fe63326b20f2593b4a` (commit time 07:09:56Z) — which is still the authority tip (§1), i.e. the predecessor committed **15 minutes 46 seconds** before this tick was minted.
- Full-family enumeration on disk (`/home/kara/duckbrain/namespaces/task-router/event/2026-12/`, both `current.jsonl` and the `0001.jsonl` shard): **12 tick ids** under `task-router-releng-2026-12-10-*` (00-44-45, 01-02-13, 01-26-37, 01-49-21, 03-00-35, 03-43-11, 04-01-38, 04-12-13, 04-25-10, 06-17-08, 06-44-25, 07-05-11) and **zero keys naming `07-25-42`** (`grep -c` rc=1 on both files) → first fire of this tick; the **thirteenth** ledgered fire of 2026-12-10 in this family (the 12 listed plus this one; `02-48-17` remains the documented HTTP-403 ledger gap, not retroactively repaired).
- `git log --format='%h %s%n%b' -16 origin/main` piped to a file, then `grep -ci '07-25-42'` → **0** (rc=1, exit of the grep itself captured from a file, not a pipe). No sibling instance delivered this fire.
- Cadence: 13 fires in ~6.7 h against a brief that says run the sweep **daily**. Audit event on `RELEASE-2026-12-10-001` (the row that owns this lane's firing side). No new row.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main`.
- `git fetch -q origin` at 07:28Z → rc=0. Authority tip: **`9613329ac6c4cc6f4fc100fe63326b20f2593b4a`** — **zero commits arrived between the predecessor carrier and this pass** (`git rev-list --count 45ef4c18..9613329a` → 1, that commit BEING the predecessor carrier).
- Certified product candidate (carried): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**; `git merge-base --is-ancestor 776b5474 9613329a` → true.
- Shared checkout `/home/kara/task-router`: HEAD `9c72a852` — 68 behind `origin/main` — plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Owned by `RELEASE-2026-11-26-001` / `RELEASE-2026-12-01-001`. Not reset, not fast-forwarded, not pushed. Every measurement below was taken against explicit authority refs or inside a clean detached worktree at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-0725`, `git status --porcelain` → 0 lines).

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 9613329a -- . ':!docs/releases' ':!.coding-hermes' ':!docs/evidence'` → **1 path: `docs/health-plane.md`** — documentation only, identical to the predecessor's reading.
- Ship-path proof unchanged and owed to the package layout: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`; the built wheel carries three modules (`__init__.py`, `cli.py`, `paths.py`). A markdown file under `docs/` cannot reach the wheel or the sdist's importable content.
- Delta since the predecessor carrier (`9613329a` → `9613329a`): **zero paths** — the only commit in the window is the predecessor's own carrier.
- The `minor` shape and the standing `v0.3.0` proposal carry at measured SHA `776b5474` (census measured by the 01:49 pass over `f04ac474..776b5474`: feat 160 / fix 361 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0, `bump_rule=minor`). A proposal is not an authorization.

## 3. Version hygiene — three surfaces agree at the tip

`pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`, all re-read at `9613329a`, and independently confirmed by the driver's own pin gate in §5 (which also asserts `tag=v0.3.0`). No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 07:36Z | Note |
|---|---|---|---|
| `9613329a` (authority tip) | 48493340062 | **in_progress** (created 07:10:09Z, age 26 min; check-run 148969411678 `test` started 07:10:12Z) | exact-tip green UNVERIFIED this pass; conclusion not predicted |
| `45ef4c18` (prior tip) | 48490735013 | **in_progress** (created 06:51:20Z, age 45 min) | bookkeeping-only carrier |
| `f8786f10` | 48487680370 | completed **success** 06:28:53Z→07:24:47Z (56 min) | bookkeeping carrier; product-identical tree |
| `2905bd6e` | 48487226414 | completed **success** 06:25:28Z→07:16:17Z (51 min) | bookkeeping carrier; product-identical tree |
| `776b5474` (product candidate) | 48348870398 | **success** (check-run 148587877869 `test`, completed 2026-12-09T20:21:04Z) | exact-SHA product gate — green |
| `2cacd8f4` | 48306387303 | failure (2026-12-09T12:53:44Z) | step `Full test suite`, `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged` — owned by `RELEASE-2026-12-09-003`; not re-filed |
| `3971ab66` | 48108808508 | failure (2026-12-08T16:40:15Z) | step `Guard test command (gitreins parity)` — owned by `RELEASE-2026-12-08-002`; no recurrence |

- 100-run window: **98 completed (96 success, 2 failure), 2 in_progress**. The only two failures are the known arms above, each still owned; no new failing arm appeared.
- Queue condition (`RELEASE-2026-12-09-004`): **drained 3 → 2 in flight** since the predecessor's 07:10Z read. Both departures were **success** (`f8786f10` at 07:24:47Z, `2905bd6e` at 07:16:17Z), neither a red. Oldest remaining in flight 45 min — under the 51–66 min span measured for this workflow — so the queue is loaded, not wedged.
- Consequence unchanged: **the exact-tip gate cannot be closed by this pass and will not be closed by any pass that pushes its own carrier**, because the carrier push appends a new in-flight run at the new tip. It can only be observed on a tree the lane stops pushing to.

## 5. Release tooling — preflight executed at this pass's tip

- Repository-owned path: `scripts/release_driver.py` (verbs `check` / `build` / `verify-checksums` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `.github/workflows/ci.yml` triggers on push-main / pull_request / workflow_dispatch only — **no tag-triggered workflow exists**, so the in-repo driver is the single publish path.
- Read-only preflight from the clean detached worktree at `9613329a`, exit status captured before any filtering:

```
scripts/release_driver.py check --tag v0.3.0

ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 9613329ac6c4 is an ancestor of origin/main (9613329ac6c4)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-0725 (nothing was written)
```

  `EXIT=0`; worktree still clean afterwards (`git status --porcelain` → 0 lines), so the check wrote nothing into the tree it certified.
- **Build leg carried, not re-run**, with the reason stated rather than implied: the build was executed end-to-end by the 06:44 predecessor at `f8786f10`, the product tree is byte-identical at `9613329a` (§2), and re-running a build mutates the tree under certification for no new information. Carried receipt at `f8786f10`: `BUILD OK: 2 artifacts + SHA256SUMS`; wheel `task_router-0.3.0-py3-none-any.whl` 34097 bytes sha256 `5d5329bcf61e9f076d9b7af691bc103008c60259d6d39f3e46d266be7a9bcc19`, sdist `task_router-0.3.0.tar.gz` 962853 bytes sha256 `5ded11bd40af2b715f840dc42e2f82cc3f9a54d35f423036dfa788ae5ae614e8`.
- **Provisioning gap unchanged** (`RELEASE-2026-12-09-005`): `/usr/bin/python3` (3.14.4, setuptools 78.1.1) provides a build backend; the project `.venv/bin/python` — the interpreter the runbook names — does not.
- **Build/tag binding defect still live at the code level** (`RELEASE-2026-12-09-001`): `run_preflight` validates cleanliness and ancestry against `--repo`, while `build_artifacts(project_dir, …)` builds from `--project-dir`'s working tree and the tag is placed at the preflight-resolved `base_sha`. Nothing binds the project dir's HEAD to that base. Latent under the documented single-checkout invocation; predecessor passes already carry an audit event, so none is duplicated here.
- Gate order read from `cmd_cut` (not inherited): (1) preflight — version pins, clean tree, local+remote tag absence, base ancestry; (2) CHANGELOG section extractable; (3) `gh` on PATH (checked before any build side effect); (4) build + SHA256SUMS + digest recompute; (5) annotated tag at `base_sha`; (6) tag push; (7) Release creation with assets.

## 6. Release channel

Local tags: 0 (`git tag`, empty). Remote tags: 0 (`git ls-remote --tags origin`, empty, rc=0). `gh release list --repo coding-hermes/task-router`: empty, rc=0. First publication remains unused; no tag exists that could be force-moved.

## 7. GitReins verdicts

- `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → rc=**1**, no output (full 40-char SHA, exit captured without a pipe).
- `git grep -c 9613329ac6c4cc6f4fc100fe63326b20f2593b4a refs/gitreins/history` → rc=**1**, no output.
- `git rev-parse --verify refs/gitreins/history` → rc=**0**, so the ref exists and the readings are absence of a candidate-bound verdict, not a missing store.
- The candidate-bound GitReins gate remains **absent**; `RELEASE-2026-11-14-002` stays open. Positive controls on this store were established by prior passes at rc=0.

## 8. Dogfood / QA

`TASKROUTER-DOGFOOD-1` remains `pending`, `updated_at` 2026-12-01T10:16:18Z — unchanged. No battery has run against this candidate. Classified **UNVERIFIED** for release purposes: not green, not red.

## 9. Deployed service staleness — unchanged, content-level binding

| Probe (07:31Z) | Result |
|---|---|
| `:9391/health` | HTTP 200, `status=ok`, `mode=read-only`, `commit=cb40a823ea08`, `code.loaded_at=2026-12-07T16:07:12Z`, `code.stale=true`, `code.loaded_source_sha == code.live_source_sha == fa77b06ebd3566fd`, `code.repo_commit=9c72a8524344` |
| identity | the served process's own signature equals the `9c72a852` shared-checkout tree; the tip and candidate produce a different signature (`ba6b0369560e533d`, recomputed by prior passes) |
| `:9092` | connection refused (curl rc=000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200 (`/health` 404 by design) |
| provider probe | `updated 2026-12-10T06:35:23Z`, age 55.9 min: DOWN 17 / OK 8 / SLOW 1 / DISABLED 3 of 29 — produced by pre-fix code (see below), not a provider-health verdict |
| host | 144G free of 1.8T (92% used) |

- The signature equality is the receipt that the running process's loaded code is byte-identical to the `9c72a852` tree; the tip's signature differs, so the deployed control plane still serves pre-candidate code. Owned by `RELEASE-2026-11-08-001` / TR-374; re-proved, nothing mutated.
- The registry-freshness reading (`registry_state=stale`, `age_h≈42.9` at the predecessor; `models.jsonl` newest `valid_from` 2026-12-09) is the pre-existing finding owned by TR-374 and TR-230; **not re-filed**, disclosed here so a reader of `/health` does not treat `gate.valid=false` as new.

## 10. Board state

Census at `9613329a`: **644 rows** — 396 complete, 206 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: **21 ids — 17 pending, 3 complete, 1 blocked**. Zero delta against the predecessor's 644 rows.

- Rolling row `RELEASE-2026-10-22-001` (`pending`, `deferred: true`, `defer_review_by 2026-12-20`, `updated_at 2026-12-10T07:09:40Z`) keeps its corrected title: "silence = UNCUT (first publication needs an explicit owner statement)". Its `foreman_note` was read **whole** (76,909 chars), never its tail: every entry 2026-10-24 → 2026-12-10 records that no owner statement naming task-router, a version and a baseline SHA has been recorded. The one `owner_approval` on the row (2026-11-11, crediting chat) explicitly lacks those three fields, which is exactly what AC1 and `defer_reason` require. **Silence = UNCUT. DO NOT RE-DISPATCH the cut gate.**
- No new RELEASE-* row: this pass measured nothing that an existing row does not already own (§11).

## 11. Open blockers, ordered by the driver's own gate order

1. **Preflight / clean tree** — PASSES in the isolated worktree at the tip (§5); still refuses in the shared checkout on foreign runtime residue and its 68-behind divergence (`RELEASE-2026-11-26-001`, `RELEASE-2026-12-01-001`). Mechanical, worker-closable.
2. **CHANGELOG section** — passes (`[0.3.0]` extractable).
3. **`gh` present** — passes.
4. **Build** — passes end-to-end (carried receipt at the product-identical `f8786f10`), but through an interpreter the runbook does not name; the documented venv path has no setuptools (`RELEASE-2026-12-09-005`). The build/tag commit binding remains unchecked in code (`RELEASE-2026-12-09-001`).
5. **Publish** — channel unused (no tag, no Release); first publication has no owner statement (`RELEASE-2026-10-22-001`, deferred to 2026-12-20).

Evidence-class and posture blockers that do not gate the driver mechanically: `RELEASE-2026-11-14-002` (no candidate-bound GitReins verdict — re-proved absent), `RELEASE-2026-11-14-001` (no tag baseline for the in-tree 0.3.0), `RELEASE-2026-11-07-001` (public posture), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (`:9092` dead), `RELEASE-2026-12-09-003` (nondeterministic full-suite arm), `RELEASE-2026-12-09-004` (queue lag — drained 3 → 2 this pass), `RELEASE-2026-12-10-001` (fire cadence — 13 fires in ~6.7 h).

The gate-side reading is unchanged: the driver preflight passes at this candidate, so the cut is not held by permission alone — it is held by #4, #5 and the three evidence rows. The one blocker a worker can close without owner input is #1; #4 is worker-closeable with a code change plus a provisioning fix; #5 is owner-only.

## 12. Mutations in this carrier

1. This artifact plus the board files below staged in **one** carrier commit at the authority tip — the disclosed deviation from the two-commit default, continued because each bookkeeping push re-triggers the 51–66 minute full suite (`RELEASE-2026-12-09-004`).
2. `RELEASE-2026-12-09-004` → one `audit` event: queue drained 3 → 2 in flight, both departures success, oldest remaining 45 min; defect re-exercised, not re-filed.
3. `RELEASE-2026-12-10-001` → one `audit` event: thirteenth fire of 2026-12-10, minted 15m46s after the predecessor carrier, measuring a **zero-move** tip.
4. `RELEASE-2026-10-22-001` → evidence pointer rebound to this artifact (sha256 in `evidence_fingerprint`) and a sweep note appended; status, deferral and title untouched.
5. Ledger keys minted after the carrier push: `/releng/ticks/task-router-releng-2026-12-10-07-25-42/pass-01` and `…-pass-01-delivery`, namespace `task-router`, domain `event`, binding this artifact's sha256 and the carrier SHA. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file edit, no CHANGELOG heading edit, no published build artifact, no `dist/` write into the repo, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row.

## 13. Rules fired (lane doctrine)

- Product-path diff decided the pass before any re-measurement; the census is carried at its measured SHA `776b5474`, never quoted as a tip count.
- CI read per-SHA with run ids and ages named; the exact-tip run is recorded **in_progress / UNVERIFIED**, never predicted.
- The two reds in the 100-run window are attributed by **step name** and test identity to their owning rows; no new arm was invented.
- Preflight executed in a clean detached worktree at THIS pass's tip with the exit status captured before any filtering; the worktree was proved clean afterwards.
- The build leg was **carried with its measured SHA and a stated reason**, not re-run to manufacture a fresh-looking receipt on an identical tree.
- Verdict absence proved twice by 40-char `git grep` against `refs/gitreins/history` with the exit status captured without a pipe, plus a `rev-parse --verify` control that the ref exists.
- Deploy staleness proved by the health plane's own signature equality, not inferred from a hash inequality; a `gate.valid=false`-class reading was attributed to its owning row instead of being filed as new.
- Ledger ordinal decided by full-family enumeration on disk across both the `current.jsonl` and `0001.jsonl` shard files (tick id absent), which also re-confirms the predecessor's ledger key.
- Blockers are ordered by the driver's own gate sequence, re-read from `cmd_cut` this pass, so the worker-closable items are not buried behind the owner gate.
