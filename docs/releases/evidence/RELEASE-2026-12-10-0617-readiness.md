# task-router release readiness sweep — 2026-12-10 06:17 UTC (tick `task-router-releng-2026-12-10-06-17-08`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 06:18Z–06:40Z. The authority tip has not moved since the predecessor carrier (`88b4a846`, committed 03:51:53Z) and product paths are unchanged since the certified candidate, so this pass carries the product conclusion and re-derives the live surfaces, the release driver, and the artifact build.

**Decision: NO CUT.** No tag, no Release, no package artifact published, no version edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused — serial verify-only pass).

## 0. Lineage, and three fires that left no carrier

- Predecessor: tick `task-router-releng-2026-12-10-03-43-11` (pass-01), artifact `docs/releases/evidence/RELEASE-2026-12-10-0343-readiness.md`, carried by `88b4a846`; it minted its pass and delivery ledger keys.
- Full-family enumeration of `/home/kara/duckbrain/namespaces/task-router/event/2026-12/current.jsonl` finds 15 records naming `task-router-releng-2026-12-10-*` and **no key for `06-17-08`** → first fire of this tick; the tenth ledgered pass of 2026-12-10 in this family. (`02-48-17` remains the documented HTTP-403 ledger gap and is not retroactively repaired.)
- **Three intervening fires minted ledger records but landed nothing durable.** `04-01-38` (`/readiness`), `04-12-13` (`/readiness`) and `04-25-10` (`/pass-01`) each wrote a NO-CUT readiness record; `origin/main` has **no** corresponding artifact, board carrier, or delivery key, and their worktrees (`tr-releng-0401`, `tr-releng-0412`) are clean detacheds at `88b4a846` with no commits and no evidence files. Their readings (exact-tip CI *in progress*, 57 success / 1 failure / 2 in flight) are superseded by this pass's terminal green and are not carried. Recorded as an audit event on `RELEASE-2026-12-10-001`, which owns this lane's fire cadence; no new row.
- Cadence: 00:44 → 01:02 → 01:26 → 01:49 → 03:00 → 03:43 → 04:01 → 04:12 → 04:25 → 06:17. Nine fires in ten hours; the four that produced no carrier cost no CI re-run but also left no durable evidence.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main`.
- `git fetch origin` → rc=0 at 06:19Z. Authority tip: **`88b4a846450716db8ed657c1dbe11e56ba9d0918`** (commit time 2026-12-10T03:51:53Z) — unchanged for 2h48m, zero commits since the predecessor carrier.
- Certified product candidate (carried): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**; `git merge-base --is-ancestor 776b5474 88b4a846` → true.
- Shared checkout: HEAD `9c72a852` (behind `origin/main`) plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`) — owner row `RELEASE-2026-12-01-001`. Not reset, not fast-forwarded, not pushed; every measurement below was taken against explicit authority refs or in a clean detached worktree at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-0617`).
- Contention census (`scripts/contention-census.sh`): the only repo-cwd processes are the repo's own two read-only services (1685976 `router_server.py` :9391, 2166934 `router_web.py` :9093) plus this session's own helpers. No guard, test binary, judge, or sibling run owns the checkout. Newest wave manifest is 2026-11-26 and names no worktree.

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 88b4a846 -- . ':!docs/releases' ':!.coding-hermes' ':!docs/evidence'` → **1 path: `docs/health-plane.md`**. Re-derived exclusions this fire: `docs/releases` covers the lane's evidence tree (`docs/releases/evidence/*`), `.coding-hermes` the board, and `docs/evidence` a repo-relative evidence dir; all three are structural.
- Ship-path proof, sharpened this fire by an actual build (§5): `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]` with the in-tree comment that `scripts/` stay repo-relative runtime tools. One embed grep over the build roots finds no consumer of `health-plane` outside a comment in `scripts/router_stale_watchdog.py`, and the built wheel contains exactly three modules (`__init__.py`, `cli.py`, `paths.py`). A markdown file at `docs/` cannot reach either artifact.
- No re-census and no product-gate re-run is owed. The `minor` shape and the standing `v0.3.0` proposal carry at measured SHA `776b5474` (census measured by the 01:49 pass over `f04ac474..776b5474`: feat 160 / fix 361 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0, `bump_rule=minor`). A proposal is not an authorization.

## 3. Version hygiene — three surfaces agree at the tip

`pyproject.toml` `0.3.0` == `task_router/__init__.py` `0.3.0` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`, re-read at `88b4a846`, and confirmed mechanically by the driver's own first gate (§5). No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 06:30Z | Note |
|---|---|---|---|
| `88b4a846` (authority tip) | 48467612249 | **completed success** — job `test`, 03:52:08Z→04:58:56Z (1h6m52s) | exact-tip GREEN, terminal; carried nothing from the predecessor's in-flight reading |
| `2b3e15de` | 48462084062 | completed success (green) | predecessor carrier — in flight at the predecessor's clock, terminal now |
| `25784027` | 48460490586 | completed success | correction carrier |
| `ad91d159` | 48460031188 | completed success | sweep carrier |
| `776b5474` (product candidate) | 48348870398 | completed success | exact-SHA product gate — green |
| `2cacd8f4` | 48306387303 | **failure** | step `Full test suite`, 1 failed / 3359 passed / 13 skipped, `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged` — the arm owned by `RELEASE-2026-12-09-003`; not re-filed |
| `3971ab66` | 48108808508 | failure (100-run window only) | step `Guard test command (gitreins parity)` — the arm owned by `RELEASE-2026-12-08-002`; no recurrence in the 100-run window |

- 60-run window: **59 success, 1 failure, 0 in flight**. 100-run window adds exactly the one guard-parity red above. No new failing arm appeared.
- Queue condition (`RELEASE-2026-12-09-004`): **drained** — zero in-flight runs at 06:30Z, against three in flight (oldest 57 min) at 03:50Z. Exact-SHA green now follows a push in ~66 min; the lag this row describes is real but currently unexercised. No tally event appended: the numbers are recorded here.

## 5. Release tooling — preflight AND build executed at the tip

- Repository-owned path: `scripts/release_driver.py` (verbs `check` / `build` / `verify-checksums` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `.github/workflows/ci.yml` triggers on push-main / pull_request / workflow_dispatch only — **no tag-triggered workflow exists**, so the in-repo driver is the single publish path and `gh release create` is not the intended channel.
- Read-only preflight from the clean detached worktree at the tip, exit status captured before any filtering:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 88b4a8464507 is an ancestor of origin/main (88b4a8464507)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-0617 (nothing was written)
```

  `EXIT=0`; worktree still clean afterwards (`git status --porcelain` → 0 lines).
- **Build executed this fire** (first pass since 12-09 to run the artifact leg end-to-end at the tip), `--out-dir` outside the checkout:

```
BUILD OK: 2 artifacts + SHA256SUMS in /home/kara/.hermes/cache/scratch/tr-releng-0617-dist
  task_router-0.3.0.tar.gz  962858 bytes
  task_router-0.3.0-py3-none-any.whl  34097 bytes
verified: task_router-0.3.0-py3-none-any.whl, task_router-0.3.0.tar.gz — digests recompute
```

  `EXIT=0`. Interpreter: `/usr/bin/python3` (3.14.4, setuptools 78.1.1). The build produced `task_router.egg-info/` and `build/` byproducts inside the worktree; they are gitignored, so the tree stayed clean (0 lines) — no artifact residue reached the checkout.
- **Provisioning gap re-measured, and it is the project venv, not the host:** `/usr/bin/python3` imports setuptools 78.1.1 and builds; the project `.venv/bin/python` and the default `python3` (3.14.9) both fail with `ModuleNotFoundError: No module named 'setuptools'`. The runbook tells the operator to run the driver *inside the venv*, which is exactly the path that has no build backend — `RELEASE-2026-12-09-005` stands, narrowed to venv provisioning, and the `make venv install` path itself was **not** exercised this pass (it materializes a venv; verify-only lane does not).
- **Build/tag binding defect re-verified at the code level** (`RELEASE-2026-12-09-001`, still live): in `cmd_cut`, `run_preflight` validates cleanliness and ancestry on `--repo`, while `build_artifacts(project_dir, …)` builds from `--project-dir`'s **working tree** and the annotated tag is placed at the preflight-resolved base SHA. Nothing binds `--project-dir`'s HEAD to that base, and the clean-tree gate inspects `--repo` only — a dirty or differently-checked-out project dir yields artifacts that do not correspond to the tagged commit. Under the documented single-checkout invocation the two coincide, so this is a latent binding gap, not a live mismatch.

## 6. Release channel

Local tags: 0. Remote tags (`git ls-remote --tags origin`): 0. `gh release list --repo coding-hermes/task-router`: empty. First publication remains unused; no tag exists that could be force-moved.

## 7. GitReins verdicts

- `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → no hit, rc=1 (full 40-char SHA).
- `git grep -c 88b4a846450716db8ed657c1dbe11e56ba9d0918 refs/gitreins/history` → no hit, rc=1.
- Newest history dirs remain `…/2026-11-18`, `…/2026-11-21`, `…/2026-11-22`, `…/2026-11-25`, `…/2026-11-26`. The candidate-bound GitReins gate is **absent**; `RELEASE-2026-11-14-002` stays open.

## 8. Dogfood / QA

- `TASKROUTER-DOGFOOD-1` remains `pending` (unchanged since 2026-12-01T10:16:18Z); no dogfood battery has run against this candidate. Classified **UNVERIFIED** for release purposes — not green, not red.

## 9. Deployed service staleness — content-level binding re-proved

| Probe | Result at 06:19Z–06:20Z |
|---|---|
| `:9391/health` | HTTP 200, `mode=read-only`, `loaded_commit=cb40a823ea08`, `loaded_at=2026-12-07T16:07:12Z`, `stale=true`, `loaded_source_sha == live_source_sha = fa77b06ebd3566fd`, `repo_commit=9c72a8524344` |
| signature identity | recomputed the health plane's own formula over both trees: `9c72a852` → **`fa77b06ebd3566fd`** (exact match with the loaded value); tip `88b4a846` and candidate `776b5474` → **`ba6b0369560e533d`** |
| distance | loaded `cb40a823` is well behind the tip; signature inequality proves the served code predates the candidate router fix |
| `:9092` | connection refused (curl rc=000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200 (`/health` 404 by design) |

- The formula match is the receipt that the running process's loaded code is byte-identical to the `9c72a852` tree; the tip's signature differs, so the deployed control plane still runs pre-candidate code. Already owned and attributed by `RELEASE-2026-11-08-001` / TR-374; this pass re-proves the binding and mutates nothing. Provider-status counters from that endpoint are produced by pre-fix code and must not be read as a provider-health verdict.
- Host at measurement: 1.6T used of 1.8T (91%), **159G free**, loadavg 6.48 (5m 6.98). Scratch is now **35G / 3298 entries** against the 88G recorded when `RELEASE-2026-11-14-004` was filed, and free space has recovered from 58G → 159G; that row's disk-emergency premise is stale while its actual defect (stale lane workdirs from 2026-11-03/11-17/11-22 surviving the 24h idle prune) persists. Four audit events already carry the free-space series, so this pass adds none — the row stays open for the prune fix.

## 10. Board state

Census at `origin/main` (`88b4a846`): **644 rows** — 396 complete, 206 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 failed, 3 todo, 1 closed. RELEASE family: **21 ids — 17 pending, 3 complete, 1 blocked**.

- Delta against the predecessor's census (`2b3e15de`: 644 rows, 207 pending, 8 blocked) is exactly the predecessor's own `RELEASE-2026-12-08-001` park (pending → blocked) — that write **did** land, unlike the 01:03 pass's claimed park that the predecessor had to repair.
- The predecessor's second reconciliation (audit event on `RELEASE-2026-12-08-002`) also landed: `events.jsonl` now carries `1794115000000000248` from actor `task-router-releng` beside its `task_created`.
- Rolling row `RELEASE-2026-10-22-001` (`pending`, `deferred: true`, `defer_review_by 2026-12-20`) carries the corrected title — "silence = UNCUT (first publication needs an explicit owner statement)" — not the old silence-default phrasing. Its full `foreman_note` was read whole, not its tail: every audit event 2026-10-24 → 2026-12-10 records that no owner statement naming task-router, the version and a baseline SHA has ever been recorded. **Silence = UNCUT. DO NOT RE-DISPATCH the cut gate.**

## 11. Open blockers, ordered by the driver's own gate order

Read from `cmd_cut`, not inherited from the previous list: (1) preflight — version pins, clean tree, tag absence, base ancestry; (2) CHANGELOG section non-empty; (3) `gh` on PATH (execute leg only); (4) build; (5) tag at base; (6) tag push; (7) Release creation.

1. **Preflight / clean tree** — PASSES in an isolated worktree; still refuses in the shared checkout on foreign runtime residue and its divergence (`RELEASE-2026-11-26-001`, `RELEASE-2026-12-01-001`). Mechanical, worker-closable.
2. **CHANGELOG section** — passes (`[0.3.0]` extractable).
3. **`gh` present** — passes.
4. **Build** — the build itself now passes at the tip, but through an interpreter the runbook does not name; the documented venv path has no setuptools (`RELEASE-2026-12-09-005`). The build/tag commit binding is unchecked in code (`RELEASE-2026-12-09-001`).
5. **Publish** — channel unused (no tag, no Release), and the first publication has no owner statement (`RELEASE-2026-10-22-001`, deferred to 2026-12-20).

Evidence-class and posture blockers that do not gate the driver mechanically: `RELEASE-2026-11-14-002` (no candidate-bound GitReins verdict — re-proved absent), `RELEASE-2026-11-14-001` (no tag baseline for the in-tree 0.3.0), `RELEASE-2026-11-07-001` (public posture), `RELEASE-2026-11-08-001` (serving stale, content-level), `RELEASE-2026-12-09-002` (`:9092` dead), `RELEASE-2026-12-09-003` (nondeterministic full-suite arm), `RELEASE-2026-12-09-004` (queue lag, currently drained), `RELEASE-2026-12-10-001` (fire cadence).

The one blocker a worker can close without owner input is #1; #4 is closeable by a worker too (it needs a code change plus a provisioning fix). #5 is owner-only.

## 12. Mutations in this carrier

1. This artifact plus the board files below staged in **one** carrier commit at the authority tip — the disclosed deviation from the two-commit default, continued because each bookkeeping push re-triggers the 66-minute full suite (`RELEASE-2026-12-09-004`); one carrier instead of two is the cheaper shape this lane can choose.
2. `RELEASE-2026-12-09-001` → one `audit` event: code-level receipt that the build/tag binding gap is still live at the tip.
3. `RELEASE-2026-12-09-005` → one `audit` event: build succeeds end-to-end at the tip with a setuptools-bearing interpreter; the project venv and default interpreter still cannot import the backend; documented venv provisioning not exercised.
4. `RELEASE-2026-12-10-001` → one `audit` event: three ledger-only fires (04:01:38, 04:12:13, 04:25:10) with no artifact, carrier or delivery; their readings superseded by this pass; no new row.
5. `RELEASE-2026-10-22-001` → evidence pointers rebound to this artifact (sha256 in `evidence_fingerprint`), sweep note appended; status, deferral and title untouched.
6. Ledger keys minted after the carrier push: `/releng/ticks/task-router-releng-2026-12-10-06-17-08/pass-01` and `…-pass-01-delivery`, namespace `task-router`, domain `event`, binding this artifact's sha256 and the carrier SHA. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file edit, no CHANGELOG heading edit, no published build artifact, no `dist/` write, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row.

## 13. Rules fired (lane doctrine)

- Product-path diff decided the pass before any re-measurement; the census is carried at its measured SHA, never quoted as a tip count.
- CI read per-SHA with the run id named; a predecessor's PENDING run resolved to green rather than predicted. The two reds in the 100-run window are attributed by **step name** and test identity to their owning rows, not by run id alone.
- Preflight and build both executed in a clean detached worktree with the exit status captured before any filtering (the piped-`tail` exit trap avoided); the build's byproducts were checked against `git status --porcelain` so residue could not be mistaken for a clean tree.
- Verdict absence proved twice by 40-char `git grep` against `refs/gitreins/history` with exit status captured.
- Deploy staleness proved by recomputing the health plane's own signature formula on both trees, not inferred from a hash inequality.
- Ledger ordinal decided by full-family enumeration on disk, which also exposed three fired-but-unlanded passes; their absence was verified against `origin/main` and their worktrees, not assumed.
- Blockers are ordered by the driver's own gate sequence, read from `cmd_cut`, so the worker-closable blockers are not buried behind the owner gate.
