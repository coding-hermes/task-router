# task-router release readiness sweep — 2026-12-10 06:44 UTC (tick `task-router-releng-2026-12-10-06-44-25`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 06:45Z–06:56Z.

**Decision: NO CUT — carried.** No tag, no Release, no package publication, no version edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial verify-only pass).

## 0. Lineage and fire ordinal

- Predecessor: tick `task-router-releng-2026-12-10-06-17-08` (pass-01), artifact `docs/releases/evidence/RELEASE-2026-12-10-0617-readiness.md`, carried by `2905bd6ee6d1b9f7a234077df5652641a8f770b4`; it also appended one correction event.
- Full-family enumeration of `/home/kara/duckbrain/namespaces/task-router/event/2026-12/current.jsonl` returns **17 keys** naming `task-router-releng-2026-12-10-*` and **no key for `06-44-25`** → first fire of this tick; the eleventh ledgered pass of 2026-12-10 in this family. (`02-48-17` remains the documented HTTP-403 ledger gap and is not retroactively repaired.)
- Cadence now: 00:44 → 01:02 → 01:26 → 01:49 → 03:00 → 03:43 → 04:01 → 04:12 → 04:25 → 06:17 → 06:44. Eleven fires in six hours, every one NO CUT on the same owner gate. Recorded as an audit event on `RELEASE-2026-12-10-001` (which owns this lane's fire cadence) with a concrete cadence recommendation; no new row.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main` (`git ls-remote --symref` agreement asserted in prior passes; `gh api` reports `default_branch: main` this pass).
- `git fetch --no-tags origin main` → rc=0 at 06:45Z.
- Authority tip: **`f8786f1045e26550c84e344e95b7e5c61ddcee97`** (commit time 2026-12-10T06:27:45Z). It advanced two commits since the predecessor carrier:
  - `2905bd6e` (06:25:11Z) — the predecessor's own artifact + board carrier;
  - `f8786f10` (06:27:45Z) — a board-only correction event on `RELEASE-2026-10-22-001`.
- Certified product candidate (carried): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**; `git merge-base --is-ancestor 776b5474 f8786f10` → true (via the predecessor's proven ancestry and the zero-product-path delta below).
- Shared checkout: HEAD `9c72a852` — **1 ahead, 66 behind** `origin/main`, plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Owned by `RELEASE-2026-11-26-001` / `RELEASE-2026-12-01-001`. Not reset, not fast-forwarded, not pushed. Every measurement below was taken against explicit authority refs or inside a clean detached worktree at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-0644`).
- Contention census (`coding-hermes-releng/scripts/contention-census.sh`): the only checkout-cwd processes are the repo's own two read-only services (1685976 `router_server.py`, 2166934 `router_web.py`); no guard, test binary, judge or sibling run owns the checkout. Newest wave manifest is 2026-11-26 and names no worktree.

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 f8786f10 -- . ':!docs/releases' ':!.coding-hermes' ':!docs/evidence'` → **1 path: `docs/health-plane.md`**, documentation only.
- Ship-path proof re-used and re-checked against the artifact built this fire (§5): `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`; the freshly built wheel contains exactly three modules (`__init__.py`, `cli.py`, `paths.py`). A markdown file at `docs/` cannot reach either artifact.
- Since the predecessor carrier `88b4a846`, the delta is **three paths, all bookkeeping**: `.coding-hermes/board/tasks.jsonl`, `.coding-hermes/board/events.jsonl`, `docs/releases/evidence/RELEASE-2026-12-10-0617-readiness.md`. The two new tip commits are therefore classified bookkeeping-only, and the `88b4a846` green run covers a byte-identical product tree.
- No re-census and no product-gate re-run is owed. The `minor` shape and the standing `v0.3.0` proposal carry at measured SHA `776b5474` (census measured by the 01:49 pass over `f04ac474..776b5474`: feat 160 / fix 361 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0, `bump_rule=minor`). A proposal is not an authorization.

## 3. Version hygiene — three surfaces agree at the tip

`pyproject.toml` `0.3.0` == `task_router/__init__.py` `0.3.0` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`, re-read at `f8786f10`, and confirmed mechanically by the driver's own first gate (§5). No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 06:47Z | Note |
|---|---|---|---|
| `f8786f10` (authority tip) | 48487680370 | **in_progress** (started 06:28:53Z) | exact-tip green UNVERIFIED this pass; conclusion not predicted |
| `2905bd6e` (predecessor carrier) | 48487226414 | **in_progress** (started 06:25:28Z) | bookkeeping-only carrier |
| `88b4a846` (prior authority tip) | 48467612249 | completed **success** (job `test`, 03:52:08Z→04:58:56Z) | product-identical tree → **BOUND-VIA-PRODUCT-TREE** for the candidate, not an exact-tip receipt |
| `776b5474` (product candidate) | 48348870398 | completed **success** (check-run 148587877869, `test`) | exact-SHA product gate — green |
| `2cacd8f4` | 48306387303 | failure (2026-12-09T12:53:44Z) | step `Full test suite`, `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged` — owned by `RELEASE-2026-12-09-003`; not re-filed |
| `3971ab66` | 48108808508 | failure (2026-12-08T16:40:15Z) | step `Guard test command (gitreins parity)` — owned by `RELEASE-2026-12-08-002`; no recurrence |

- 100-run window: **96 completed success, 2 failure, 2 in progress**. Both failures are the two known arms above; no new failing arm appeared in this window.
- Queue condition (`RELEASE-2026-12-09-004`): **moved from drained to 2 in flight** between the predecessor's 06:30Z read (zero) and this pass's 06:47Z read — the two in-flight runs are this lane's own carriers, `2905bd6e` and `f8786f10`. Oldest in flight 22 min, well under the 66-minute full-suite span measured for this workflow; the row's defect (every bookkeeping carrier starts a ~1h full suite, so exact-SHA green lags the tip by construction) is re-exercised and unchanged. Audit event appended on that row.

## 5. Release tooling — preflight AND build executed at the new tip

- Repository-owned path: `scripts/release_driver.py` (verbs `check` / `build` / `verify-checksums` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `.github/workflows/ci.yml` triggers on push-main / pull_request / workflow_dispatch only — **no tag-triggered workflow exists**, so the in-repo driver is the single publish path.
- Read-only preflight from the clean detached worktree at the tip, exit status captured before any filtering (no pipeline in the command):

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base f8786f1045e2 is an ancestor of origin/main (f8786f1045e2)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-0644 (nothing was written)
```

  `EXIT=0`; worktree still clean afterwards (`git status --porcelain` → 0 lines).
- **Build executed this fire at the new tip**, output dir outside the checkout:

```
BUILD OK: 2 artifacts + SHA256SUMS in /home/kara/.hermes/cache/scratch/tr-releng-0644-dist
  task_router-0.3.0.tar.gz  962853 bytes
  task_router-0.3.0-py3-none-any.whl  34097 bytes
verified: task_router-0.3.0-py3-none-any.whl, task_router-0.3.0.tar.gz — digests recompute
```

  `EXIT=0`. Interpreter `/usr/bin/python3` 3.14.4 with setuptools 78.1.1. Artifact digests: wheel `5d5329bcf61e9f076d9b7af691bc103008c60259d6d39f3e46d266be7a9bcc19`, sdist `5ded11bd40af2b715f840dc42e2f82cc3f9a54d35f423036dfa788ae5ae614e8`. The build dropped `task_router.egg-info/` and `build/` byproducts inside the worktree; they are gitignored and `git status --porcelain` stayed at 0 lines, so no residue reached the tree.
- **Provisioning gap unchanged** (`RELEASE-2026-12-09-005`): `/usr/bin/python3` provides a build backend; the project `.venv/bin/python` and the default `python3` do not. The runbook names the venv path, which is exactly the path with no setuptools. `make venv install` was not exercised (it materializes a venv; verify-only lane does not).
- **Build/tag binding defect still live at the code level** (`RELEASE-2026-12-09-001`): `cmd_cut` validates cleanliness and ancestry on `--repo`, while `build_artifacts(project_dir, …)` builds from `--project-dir`'s working tree and the tag is placed at the preflight-resolved base SHA. Nothing binds the project dir's HEAD to that base. Latent under the documented single-checkout invocation; already carries an audit event from the predecessor, so none is duplicated here.

## 6. Release channel

Local tags: 0. Remote tags (`git ls-remote --tags origin`, correct `--tags` form, output empty, rc=0): 0 — independently corroborated by the driver's own remote-tag gate. `gh release list --repo coding-hermes/task-router`: empty. First publication remains unused; no tag exists that could be force-moved.

## 7. GitReins verdicts

- `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → no hit, rc=1 (full 40-char SHA).
- `git grep -c f8786f1045e26550c84e344e95b7e5c61ddcee97 refs/gitreins/history` → no hit, rc=1.
- The candidate-bound GitReins gate remains **absent**; `RELEASE-2026-11-14-002` stays open. (Positive controls on this store were established by prior passes at rc=0.)

## 8. Dogfood / QA

- `TASKROUTER-DOGFOOD-1` remains `pending`, `updated_at` 2026-12-01T10:16:18Z — unchanged. No battery has run against this candidate. Classified **UNVERIFIED** for release purposes: not green, not red.

## 9. Deployed service staleness — unchanged, content-level binding

| Probe (06:47Z) | Result |
|---|---|
| `:9391/health` | HTTP 200, `mode=read-only`, `loaded_commit=cb40a823ea08`, `loaded_at=2026-12-07T16:07:12Z`, `stale=true`, `loaded_source_sha == live_source_sha = fa77b06ebd3566fd`, `repo_commit=9c72a8524344`, `runtime.ready=true`, `runtime.inflight=1` |
| identity | the served process's own signature equals the `9c72a852` shared-checkout tree; the tip and candidate produce a different signature (`ba6b0369560e533d`, recomputed by prior passes) |
| `:9092` | connection refused (curl rc=000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200 (`/health` 404 by design) |
| registry gate | `valid=false`, single failed check `freshness` (warning-level): `models.jsonl` 90126 s newer than `registry.json`; `registry_state=stale`, `age_h=42.5` |
| host | 154G free of 1.8T (92% used) |

- The signature equality is the receipt that the running process's loaded code is byte-identical to the `9c72a852` tree; the tip's signature differs, so the deployed control plane still serves pre-candidate code. Owned by `RELEASE-2026-11-08-001` / TR-374; re-proved, nothing mutated. Provider-status counters from that endpoint are produced by pre-fix code and must not be read as a provider-health verdict.
- The registry-freshness reading is the pre-existing finding owned by TR-374 (`Export and alert on the data-plane health the router already computes: coverage, staleness, registry age`) and TR-230; **not re-filed**, disclosed here so a reader of `/health` does not treat `gate.valid=false` as new.

## 10. Board state

Census at `origin/main` (`f8786f10`): **644 rows** — 396 complete, 206 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: **21 ids — 17 pending, 3 complete, 1 blocked**.

- Zero census delta against the predecessor's 644 rows: the two tip commits carried events and one artifact, and this pass filed no row.
- Rolling row `RELEASE-2026-10-22-001` (`pending`, `deferred: true`, `defer_review_by 2026-12-20`, `defer_reason` unchanged, `updated_at 2026-12-10T06:24:15Z`) carries the corrected title — "silence = UNCUT (first publication needs an explicit owner statement)". Its `foreman_note` was read **whole**, not its tail: every entry 2026-10-24 → 2026-12-10 records that no owner statement naming task-router, a version and a baseline SHA has been recorded. The one `owner_approval` on the row (2026-11-11, crediting chat) explicitly lacks those three fields, which is exactly what AC1 and `defer_reason` require. **Silence = UNCUT. DO NOT RE-DISPATCH the cut gate.**

## 11. Open blockers, ordered by the driver's own gate order

Read from `cmd_cut`, not inherited: (1) preflight — version pins, clean tree, tag absence, base ancestry; (2) CHANGELOG section; (3) `gh` on PATH (execute leg only); (4) build; (5) tag at base; (6) tag push; (7) Release creation.

1. **Preflight / clean tree** — PASSES in the isolated worktree at the tip; still refuses in the shared checkout on foreign runtime residue and its 1-ahead/66-behind divergence (`RELEASE-2026-11-26-001`, `RELEASE-2026-12-01-001`). Mechanical, worker-closable.
2. **CHANGELOG section** — passes (`[0.3.0]` extractable).
3. **`gh` present** — passes.
4. **Build** — passes end-to-end at the tip, but through an interpreter the runbook does not name; the documented venv path has no setuptools (`RELEASE-2026-12-09-005`). The build/tag commit binding remains unchecked in code (`RELEASE-2026-12-09-001`).
5. **Publish** — channel unused (no tag, no Release); first publication has no owner statement (`RELEASE-2026-10-22-001`, deferred to 2026-12-20).

Evidence-class and posture blockers that do not gate the driver mechanically: `RELEASE-2026-11-14-002` (no candidate-bound GitReins verdict — re-proved absent), `RELEASE-2026-11-14-001` (no tag baseline for the in-tree 0.3.0), `RELEASE-2026-11-07-001` (public posture — re-probed this fire: repository public, secret scanning / push protection / validity checks / dependabot security updates all `disabled`, unchanged), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (`:9092` dead), `RELEASE-2026-12-09-003` (nondeterministic full-suite arm), `RELEASE-2026-12-09-004` (queue lag — moved from drained to 2 in flight this pass), `RELEASE-2026-12-10-001` (fire cadence — 11 fires in 6 h).

The gate-side reading is unchanged: the driver preflight passes at this candidate, so the cut is not held by permission alone — it is held by #4, #5 and the three evidence rows. The one blocker a worker can close without owner input is #1; #4 is worker-closeable with a code change plus a provisioning fix; #5 is owner-only.

## 12. Mutations in this carrier

1. This artifact plus the board files below staged in **one** carrier commit at the authority tip — the disclosed deviation from the two-commit default, continued because each bookkeeping push re-triggers the 66-minute full suite (`RELEASE-2026-12-09-004`).
2. `RELEASE-2026-12-09-004` → one `audit` event: the queue moved from drained (0 in flight at 06:30Z) to 2 in flight at 06:47Z, both this lane's own carriers, oldest 22 min; the defect is unchanged and re-exercised.
3. `RELEASE-2026-12-10-001` → one `audit` event: cadence now 11 fires in 6 hours with an unchanged decision; recommends dropping this lane's cadence to a multi-hour interval and names the single closing input.
4. `RELEASE-2026-10-22-001` → evidence pointers rebound to this artifact (sha256 in `evidence_fingerprint`) and a sweep note appended; status, deferral, title untouched.
5. Ledger keys minted after the carrier push: `/releng/ticks/task-router-releng-2026-12-10-06-44-25/pass-01` and `…-pass-01-delivery`, namespace `task-router`, domain `event`, binding this artifact's sha256 and the carrier SHA. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file edit, no CHANGELOG heading edit, no published build artifact, no `dist/` write into the repo, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row.

## 13. Rules fired (lane doctrine)

- Product-path diff decided the pass before any re-measurement; the census is carried at its measured SHA `776b5474`, never quoted as a tip count.
- CI read per-SHA with run ids named; the exact-tip run is recorded **in_progress / UNVERIFIED**, not predicted, and the product conclusion is bound through a product-identical tree with the binding named (`BOUND-VIA-PRODUCT-TREE`), never called exact-tip green.
- The two reds in the 100-run window are attributed by **step name** and test identity to their owning rows, not by run id alone; no new arm was invented.
- Preflight and build both executed in a clean detached worktree with the exit status captured before any filtering (no piped `tail` behind the verdict); the build's byproducts were checked against `git status --porcelain` so residue could not be mistaken for a clean tree.
- Verdict absence proved twice by 40-char `git grep` against `refs/gitreins/history` with the exit status captured.
- Deploy staleness proved by the health plane's own signature equality, not inferred from a hash inequality; a `gate.valid=false` reading was attributed to its owning row instead of being filed as new.
- Ledger ordinal decided by full-family enumeration on disk (17 keys, tick id absent), which also confirms the predecessor's three ledger-only fires remain the documented gap.
- Blockers are ordered by the driver's own gate sequence, read from `cmd_cut`, so the worker-closable items are not buried behind the owner gate.
