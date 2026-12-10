# task-router release readiness sweep — 2026-12-10 07:05 UTC (tick `task-router-releng-2026-12-10-07-05-11`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 07:06Z–07:14Z.

**Decision: NO CUT — carried, and the tip did not move.** No tag, no Release, no package publication, no version edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial verify-only pass).

## 0. Lineage and fire ordinal

- Predecessor: tick `task-router-releng-2026-12-10-06-44-25` (pass-01), artifact `docs/releases/evidence/RELEASE-2026-12-10-0644-readiness.md`, carried by `45ef4c18a6499c98d01d3c593a1a8aa6c3642bd3` — which is still the authority tip (§1), i.e. the predecessor committed 14 minutes before this tick was minted.
- Full-family enumeration of `/home/kara/duckbrain/namespaces/task-router/event/2026-12/current.jsonl` returns **20 keys** under `/releng/ticks/task-router-releng-2026-12-10-*` and **no key for `07-05-11`** → first fire of this tick; the **twelfth** ledgered fire of 2026-12-10 in this family (00:44, 01:02, 01:26, 01:49, 03:00, 03:43, 04:01, 04:12, 04:25, 06:17, 06:44, and this one; `02-48-17` remains the documented HTTP-403 ledger gap, not retroactively repaired; `04-01`/`04-12` minted under the `readiness` suffix rather than `pass-01`).
- `git log --format='%h %s%n%b' -12 origin/main | grep -i 07-05` → no carrier for this tick (rc=1). No sibling instance delivered this fire.
- Cadence: now 12 fires in ~6.5 h against a brief that says run the sweep **daily**. Recorded as an audit event on `RELEASE-2026-12-10-001` (the row that owns this lane's firing side). No new row.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main` (`git ls-remote --symref origin HEAD` → `ref: refs/heads/main`).
- `git fetch --no-tags origin main` → rc=0 at 07:06Z. Authority tip: **`45ef4c18a6499c98d01d3c593a1a8aa6c3642bd3`** (commit time 2026-12-10T06:51:04Z). **Zero commits arrived between the predecessor carrier and this pass** — the first fire in this sequence where the tip is unchanged.
- Certified product candidate (carried): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**; `git merge-base --is-ancestor 776b5474 45ef4c18` → true.
- Shared checkout `/home/kara/task-router`: HEAD `9c72a852` — 1 ahead, 67 behind `origin/main` — plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Owned by `RELEASE-2026-11-26-001` / `RELEASE-2026-12-01-001`. Not reset, not fast-forwarded, not pushed. Every measurement below was taken against explicit authority refs or inside a clean detached worktree at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-0705`).
- Contention census (`coding-hermes-releng/scripts/contention-census.sh /home/kara/task-router`): the only checkout-cwd processes are the repo's own two read-only services (1685976 `router_server.py`, 2166934 `router_web.py`). No guard, test binary, build or judge owns the checkout. Newest wave manifest `task-router-foreman-2026-11-26-14-08-39.json` (mtime 2026-11-26 09:10:44) names no worktree.

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 45ef4c18 -- . ':!docs/releases' ':!.coding-hermes' ':!docs/evidence'` → **1 path: `docs/health-plane.md`** — documentation only, unchanged from the predecessor's reading.
- Ship-path proof unchanged and owed to the package layout, not re-derived by assumption: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`; the wheel built at the predecessor's tip contains exactly three modules (`__init__.py`, `cli.py`, `paths.py`). A markdown file under `docs/` cannot reach the wheel or the sdist's importable content.
- Delta since the predecessor carrier (`45ef4c18` → `45ef4c18`): **zero paths**. The tip is byte-identical to the tree the predecessor carried, so no re-census and no product-gate re-run is owed.
- The `minor` shape and the standing `v0.3.0` proposal carry at measured SHA `776b5474` (census measured by the 01:49 pass over `f04ac474..776b5474`: feat 160 / fix 361 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0, `bump_rule=minor`). A proposal is not an authorization.

## 3. Version hygiene — three surfaces agree at the tip

`pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`, all re-read at `45ef4c18`, and independently confirmed by the driver's own pin gate in §5 (which also asserts `tag=v0.3.0`). No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 07:10Z | Note |
|---|---|---|---|
| `45ef4c18` (authority tip) | 48490735013 | **in_progress** (created 06:51:20Z, age 19 min) | exact-tip green UNVERIFIED this pass; conclusion not predicted |
| `f8786f10` (prior tip) | 48487680370 | **in_progress** (created 06:28:53Z, age 42 min) | bookkeeping-only carrier |
| `2905bd6e` (prior tip) | 48487226414 | **in_progress** (created 06:25:28Z, age 45 min) | bookkeeping-only carrier |
| `88b4a846` | 48467612249 | completed **success** (03:52:04Z→04:58:56Z, 66 min) | product-identical tree → **BOUND-VIA-PRODUCT-TREE** for the candidate, not an exact-tip receipt |
| `776b5474` (product candidate) | 48348870398 | completed **success** (check-run 148587877869, `test`) | exact-SHA product gate — green |
| `2cacd8f4` | 48306387303 | failure (2026-12-09T12:53:44Z) | step `Full test suite`, `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged` — owned by `RELEASE-2026-12-09-003`; not re-filed |
| `3971ab66` | 48108808508 | failure (2026-12-08T16:40:15Z) | step `Guard test command (gitreins parity)` — owned by `RELEASE-2026-12-08-002`; no recurrence |

- 100-run window (`gh run list --limit 100`): **95 completed success, 2 failure, 3 in_progress**. The only two failures in the window are the two known arms above, each still owned by its row; no new failing arm appeared.
- Queue condition (`RELEASE-2026-12-09-004`): **deepened 2 → 3 in flight** since the predecessor's 06:47Z read. All three are this lane's own bookkeeping carriers. Oldest in flight 45 min, inside the 66-minute full-suite span measured for this workflow, so the queue is saturated but not wedged. The row's defect (every bookkeeping carrier starts a ~1 h full suite, so exact-tip green lags the tip by construction) is re-exercised at a higher depth. Audit event appended.
- Consequence recorded plainly: **the exact-tip gate cannot be closed by this pass and will not be closed by any pass that pushes its own carrier**, because the carrier push itself appends a new in-flight run at the new tip. The gate can only be observed on a tree the lane stops pushing to.

## 5. Release tooling — preflight executed at this pass's tip

- Repository-owned path: `scripts/release_driver.py` (verbs `check` / `build` / `verify-checksums` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `.github/workflows/ci.yml` triggers on push-main / pull_request / workflow_dispatch only — **no tag-triggered workflow exists**, so the in-repo driver is the single publish path.
- Read-only preflight from the clean detached worktree at `45ef4c18`, exit status captured before any filtering (no pipeline behind the verdict):

```
scripts/release_driver.py check --tag v0.3.0

ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 45ef4c18a649 is an ancestor of origin/main (45ef4c18a649)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-0705 (nothing was written)
```

  `EXIT=0`; worktree still clean afterwards (`git status --porcelain` → 0 lines), so the check wrote nothing into the tree it certified.
- **Build leg carried, not re-run**, and the reason is stated rather than implied: the build was executed end-to-end by the predecessor at `f8786f10`, the product tree is byte-identical at `45ef4c18` (§2), and re-running a build mutates the tree under certification for no new information. Carried receipt at `f8786f10`: `BUILD OK: 2 artifacts + SHA256SUMS`; wheel `task_router-0.3.0-py3-none-any.whl` 34097 bytes sha256 `5d5329bcf61e9f076d9b7af691bc103008c60259d6d39f3e46d266be7a9bcc19`, sdist `task_router-0.3.0.tar.gz` 962853 bytes sha256 `5ded11bd40af2b715f840dc42e2f82cc3f9a54d35f423036dfa788ae5ae614e8`.
- **Provisioning gap unchanged** (`RELEASE-2026-12-09-005`): `/usr/bin/python3` (3.14.4, setuptools 78.1.1) provides a build backend; the project `.venv/bin/python` — the interpreter the runbook names — does not.
- **Build/tag binding defect still live at the code level** (`RELEASE-2026-12-09-001`), re-read in `cmd_cut` this pass: `run_preflight` validates cleanliness and ancestry against `--repo`, while `build_artifacts(project_dir, …)` builds from `--project-dir`'s working tree and the tag is placed at the preflight-resolved `base_sha`. Nothing binds the project dir's HEAD to that base. Latent under the documented single-checkout invocation; the predecessor already carries an audit event, so none is duplicated here.
- Gate order read from `cmd_cut` (not inherited): (1) preflight — version pins, clean tree, local+remote tag absence, base ancestry; (2) CHANGELOG section extractable; (3) `gh` on PATH (execute-only, checked before any build side effect); (4) build + SHA256SUMS + digest recompute; (5) annotated tag at `base_sha`; (6) tag push; (7) Release creation with assets.

## 6. Release channel

Local tags: 0 (`git tag`, empty). Remote tags: 0 (`git ls-remote --tags origin`, empty, rc=0). `gh release list --repo coding-hermes/task-router`: empty, rc=0. First publication remains unused; no tag exists that could be force-moved.

## 7. GitReins verdicts

- `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → rc=**1**, no output (full 40-char SHA, exit status captured without a pipe).
- `git grep -c 45ef4c18a6499c98d01d3c593a1a8aa6c3642bd3 refs/gitreins/history` → rc=**1**, no output.
- `git rev-parse --verify refs/gitreins/history` → rc=**0**, so the ref exists and the readings are absence of a candidate-bound verdict, not a missing store.
- The candidate-bound GitReins gate remains **absent**; `RELEASE-2026-11-14-002` stays open. Positive controls on this store were established by prior passes at rc=0.

## 8. Dogfood / QA

`TASKROUTER-DOGFOOD-1` remains `pending`, `updated_at` 2026-12-01T10:16:18Z — unchanged. No battery has run against this candidate. Classified **UNVERIFIED** for release purposes: not green, not red.

## 9. Deployed service staleness — unchanged, content-level binding

| Probe (07:07Z) | Result |
|---|---|
| `:9391/health` | HTTP 200, `status=ok`, `mode=read-only`, `commit=cb40a823ea08`, `code.loaded_at=2026-12-07T16:07:12Z`, `code.stale=true`, `code.loaded_source_sha == code.live_source_sha == fa77b06ebd3566fd`, `code.repo_commit=9c72a8524344`, `runtime.ready=true`, `runtime.inflight=1`, pid 1685976 |
| identity | the served process's own signature equals the `9c72a852` shared-checkout tree; the tip and candidate produce a different signature (`ba6b0369560e533d`, recomputed by prior passes) |
| `:9092` | connection refused (curl rc=000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200 (`/health` 404 by design) |
| registry gate | `valid=false`, single failed check `freshness` (warning-level): `models.jsonl` 90126 s newer than `registry.json`; `registry_state=stale`, `age_h=42.858` |
| host | 150G free of 1.8T (92% used) |

- The signature equality is the receipt that the running process's loaded code is byte-identical to the `9c72a852` tree; the tip's signature differs, so the deployed control plane still serves pre-candidate code. Owned by `RELEASE-2026-11-08-001` / TR-374; re-proved, nothing mutated. Provider-status counters from that endpoint are produced by pre-fix code and must not be read as a provider-health verdict.
- The registry-freshness reading is the pre-existing finding owned by TR-374 and TR-230; **not re-filed**, disclosed here so a reader of `/health` does not treat `gate.valid=false` as new. Disk headroom noted, not filed (previous passes carry it).

## 10. Board state

Census at `origin/main` (`45ef4c18`): **644 rows** — 396 complete, 206 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: **21 ids — 17 pending, 3 complete, 1 blocked**. Zero delta against the predecessor's 644 rows.

- Rolling row `RELEASE-2026-10-22-001` (`pending`, `deferred: true`, `defer_review_by 2026-12-20`, `updated_at 2026-12-10T06:48:45Z`) keeps its corrected title: "silence = UNCUT (first publication needs an explicit owner statement)". Its `foreman_note` was read **whole**, not its tail: every entry 2026-10-24 → 2026-12-10 records that no owner statement naming task-router, a version and a baseline SHA has been recorded. The one `owner_approval` on the row (2026-11-11, crediting chat) explicitly lacks those three fields, which is exactly what AC1 and `defer_reason` require. **Silence = UNCUT. DO NOT RE-DISPATCH the cut gate.**
- No new RELEASE-* row: this pass measured nothing that an existing row does not already own (§11).

## 11. Open blockers, ordered by the driver's own gate order

1. **Preflight / clean tree** — PASSES in the isolated worktree at the tip (§5); still refuses in the shared checkout on foreign runtime residue and its 1-ahead/67-behind divergence (`RELEASE-2026-11-26-001`, `RELEASE-2026-12-01-001`). Mechanical, worker-closable.
2. **CHANGELOG section** — passes (`[0.3.0]` extractable).
3. **`gh` present** — passes.
4. **Build** — passes end-to-end (carried receipt at the product-identical `f8786f10`), but through an interpreter the runbook does not name; the documented venv path has no setuptools (`RELEASE-2026-12-09-005`). The build/tag commit binding remains unchecked in code (`RELEASE-2026-12-09-001`).
5. **Publish** — channel unused (no tag, no Release); first publication has no owner statement (`RELEASE-2026-10-22-001`, deferred to 2026-12-20).

Evidence-class and posture blockers that do not gate the driver mechanically: `RELEASE-2026-11-14-002` (no candidate-bound GitReins verdict — re-proved absent), `RELEASE-2026-11-14-001` (no tag baseline for the in-tree 0.3.0), `RELEASE-2026-11-07-001` (public posture), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (`:9092` dead), `RELEASE-2026-12-09-003` (nondeterministic full-suite arm), `RELEASE-2026-12-09-004` (queue lag — deepened to 3 in flight this pass), `RELEASE-2026-12-10-001` (fire cadence — 12 fires in ~6.5 h).

The gate-side reading is unchanged: the driver preflight passes at this candidate, so the cut is not held by permission alone — it is held by #4, #5 and the three evidence rows. The one blocker a worker can close without owner input is #1; #4 is worker-closeable with a code change plus a provisioning fix; #5 is owner-only.

## 12. Mutations in this carrier

1. This artifact plus the board files below staged in **one** carrier commit at the authority tip — the disclosed deviation from the two-commit default, continued because each bookkeeping push re-triggers the 66-minute full suite (`RELEASE-2026-12-09-004`).
2. `RELEASE-2026-12-09-004` → one `audit` event: queue deepened 2 → 3 in flight, all this lane's carriers, oldest 45 min; defect re-exercised, not re-filed.
3. `RELEASE-2026-12-10-001` → one `audit` event: twelfth fire of 2026-12-10, minted 14 minutes after the predecessor carrier, measuring an **unchanged** tip — the sharpest datum yet for the cadence row.
4. `RELEASE-2026-10-22-001` → evidence pointer rebound to this artifact (sha256 in `evidence_fingerprint`) and a sweep note appended; status, deferral and title untouched.
5. Ledger keys minted after the carrier push: `/releng/ticks/task-router-releng-2026-12-10-07-05-11/pass-01` and `…-pass-01-delivery`, namespace `task-router`, domain `event`, binding this artifact's sha256 and the carrier SHA. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file edit, no CHANGELOG heading edit, no published build artifact, no `dist/` write into the repo, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row.

## 13. Rules fired (lane doctrine)

- Product-path diff decided the pass before any re-measurement; the census is carried at its measured SHA `776b5474`, never quoted as a tip count.
- CI read per-SHA with run ids and ages named; the exact-tip run is recorded **in_progress / UNVERIFIED**, never predicted, and the product conclusion is bound through a product-identical tree with the binding named (`BOUND-VIA-PRODUCT-TREE`).
- The two reds in the 100-run window are attributed by **step name** and test identity to their owning rows; no new arm was invented.
- Preflight executed in a clean detached worktree at THIS pass's tip with the exit status captured before any filtering; the worktree was proved clean afterwards, so the check left no residue in the tree it certified.
- The build leg was **carried with its measured SHA and a stated reason**, not re-run to manufacture a fresh-looking receipt on an identical tree.
- Verdict absence proved twice by 40-char `git grep` against `refs/gitreins/history` with the exit status captured without a pipe, plus a `rev-parse --verify` control that the ref exists.
- Deploy staleness proved by the health plane's own signature equality, not inferred from a hash inequality; a `gate.valid=false` reading was attributed to its owning row instead of being filed as new.
- Ledger ordinal decided by full-family enumeration on disk (20 keys, tick id absent), which also re-confirms the predecessor's ledger-only fires.
- Blockers are ordered by the driver's own gate sequence, re-read from `cmd_cut` this pass, so the worker-closable items are not buried behind the owner gate.
