# task-router release readiness sweep — 2026-12-10 03:43 UTC (tick `task-router-releng-2026-12-10-03-43-11`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 03:44Z–03:52Z. This is a re-fire 43 minutes after the predecessor carrier (`2b3e15de`, committed 03:08:31Z). Product paths are unchanged since the certified candidate, so this pass carries the product conclusion and re-derives the live surfaces.

**Decision: NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation.

## 0. Lineage and this fire

- Predecessor: tick `task-router-releng-2026-12-10-03-00-35` (pass-01), artifact `docs/releases/evidence/RELEASE-2026-12-10-0300-readiness.md`, carried by `2b3e15de`; it minted both its ledger keys (`/releng/ticks/…-03-00-35/pass-01` and `…-pass-01-delivery`) — verified by enumerating the family on disk at `/home/kara/duckbrain/namespaces/task-router/event/2026-12/`.
- This tick has no prior commit, no artifact and no ledger key: full-family enumeration found keys for `00-44-45`, `01-02-13`, `01-26-37`, `01-49-21`, `03-00-35` and none for `03-43-11`. First fire of this tick; this is the sixth ledgered pass of 2026-12-10 in this family. (`02-48-17` remains the documented ledger gap — its write was refused HTTP 403 and is not retroactively repaired.)
- Cadence: this tick fired 43 minutes after the predecessor, which itself fired 12 minutes after its own predecessor. That is the condition owned by `RELEASE-2026-12-10-001`; this pass adds one carrier, which is a known cost of the contract, not a remedy, and files nothing new for it.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main`.
- `git fetch origin` → rc=0 at 03:48Z. Authority tip: **`2b3e15de0f39d61e4f24e280801d8dab2c335a5c`** (commit time 2026-12-10T03:08:31Z).
- Certified product candidate (carried; ancestry re-proved this fire): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**; `git merge-base --is-ancestor 776b5474 2b3e15de` → true.
- Shared checkout: HEAD `9c72a852`, behind `origin/main`, plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`) — owner row `RELEASE-2026-12-01-001`. Not reset, not fast-forwarded, not pushed. All measurements were taken against explicit authority refs and in a clean detached worktree at the tip.

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 2b3e15de -- . ':!docs/releases' ':!.coding-hermes' ':!docs/evidence'` → **1 path: `docs/health-plane.md`**.
- Ship-path proof: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]` with the in-tree comment that `scripts/` stay repo-relative runtime tools. A markdown file at `docs/` cannot reach the wheel; `scripts/`, `task_router/`, `tests/` and `data/` are untouched across `776b5474..2b3e15de`.
- No re-census and no product-gate re-run is owed; the `minor` shape and the standing `v0.3.0` proposal carry at measured SHA `776b5474` (census measured by the 01:49 pass over `f04ac474..776b5474`: feat 160 / fix 361 / perf 10, breaking subjects 0, BREAKING CHANGE footers 0, `bump_rule=minor`). A proposal is not an authorization.

## 3. Version hygiene — three surfaces agree at the tip

Measured by the repository's own driver at `2b3e15de`: `pyproject.toml` `0.3.0` == `task_router/__init__.py` `0.3.0` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22` (driver gate line quoted in §5). No drift.

## 4. CI truth (per-SHA, never "latest run on main")

| SHA | Run | State at 03:50Z | Note |
|---|---|---|---|
| `776b5474` (product candidate) | 48348870398 | **completed success** (2026-12-09T20:21:05Z), re-read this fire via `gh run view` | exact-SHA product gate — green |
| `2b3e15de` (authority tip) | 48462084062 | **in_progress** (started 03:08:56Z) | this lane's predecessor carrier; conclusion not predicted |
| `25784027` | 48460490586 | **in_progress** (started 02:56:27Z, 54 min) | predecessor correction carrier |
| `ad91d159` | 48460031188 | **in_progress** (started 02:52:58Z, 57 min) | predecessor sweep carrier |
| `be5e95a9` | 48453073614 | **completed success** (03:08:11Z) | predecessor base carrier — drained during this pass |

- 60-run window (`gh run list --limit 60`, 2026-12-09T05:46:52Z → 2026-12-10T03:08:56Z): **56 success, 1 failure, 3 in progress**.
- The single failure in that window is run **48306387303** on `2cacd8f4` (2026-12-09T12:53:44Z): step `Full test suite (pure JSON — no duckdb needed)`, summary `1 failed, 3359 passed, 13 skipped`, failing test `tests/test_execution_decision.py::test_legacy_router_spawn_schema_and_fail_open_are_unchanged` — the arm owned by `RELEASE-2026-12-09-003`. Not a new finding; not re-filed.
- 100-run window adds one more red: **48108808508** on `3971ab66` (2026-12-08T16:40:15Z), failing step `Guard test command (gitreins parity)` — a different arm, owned by `RELEASE-2026-12-08-002`. No recurrence of that arm in the 100-run window.
- Queue condition (owned by `RELEASE-2026-12-09-004`): three in-flight runs, oldest 57 minutes. Compared with the predecessor's reading (three in flight, one 65 min) exactly one drained and one new carrier started — steady state, so no tally event is appended this pass; the numbers are recorded here instead.

## 5. Release tooling and fresh driver preflight

- Repository-owned path: `scripts/release_driver.py` (`check` / `build` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `ci.yml` triggers on push-main / pull_request / workflow_dispatch only — no tag-triggered workflow exists; the in-repo driver is the single publish path and `gh release create` is not the intended channel.
- Read-only `check` executed this fire from a clean detached worktree at the tip (`/home/kara/.hermes/cache/scratch/tr-releng-0343`), exit status captured before any filtering, nothing written:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 2b3e15de0f39 is an ancestor of origin/main (2b3e15de0f39)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-0343 (nothing was written)
```

- `EXIT=0`; six printed lines, five gates; worktree still clean afterwards. The same driver's clean-tree gate still refuses in the shared checkout on foreign runtime residue (`RELEASE-2026-11-26-001`). Build provisioning caveat stays open as `RELEASE-2026-12-09-005`.

## 6. Release channel

- Local tags: 0. Remote tags (`git ls-remote --tags origin`): 0. `gh release list --repo coding-hermes/task-router`: empty. First publication remains unused; no tag exists that could be force-moved.

## 7. GitReins verdicts

- `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → **no hit, rc=1** (full 40-char SHA, 40-char match). Zero verdicts exist at the product candidate.
- Newest history dirs remain `2026-11-24`, `2026-11-25`, `2026-11-26`; the newest verdict is `2026-11-26/7caab936` — `passed: false`, `pass_class: tier1-only`, `tier2_skipped: true` (carried; ref untouched this pass). The candidate-bound GitReins gate is UNVERIFIED/absent and `RELEASE-2026-11-14-002` stays open.

## 8. Dogfood

- `TASKROUTER-DOGFOOD-1` remains `pending` (updated 2026-12-01T10:16:18Z); no dogfood battery ran against this candidate. Classified **UNVERIFIED** for release purposes — not green, not red.

## 9. Deployed service staleness — content-level, and now sharpened

| Probe | Result at 03:45Z |
|---|---|
| `:9391/health` | HTTP 200, `mode=read-only`, `loaded_commit=cb40a823ea08`, `loaded_at=2026-12-07T16:07:12Z`, `stale=true`, `loaded_source_sha == live_source_sha = fa77b06ebd3566fd`, `repo_commit=9c72a8524344` |
| signature identity | re-computed the health plane's own formula (`sha256("router_server.py:<sha256[:16]>|router_health.py:<sha256[:16]>")[:16]`) against both trees: `9c72a852` → **`fa77b06ebd3566fd`** (exact match with the loaded value); tip `2b3e15de` → **`ba6b0369560e533d`** |
| distance | loaded `cb40a823` is **88 commits behind tip**, **16 changed paths** under `{task_router,scripts,tests,data}` (`scripts/router_server.py`, three router tests, twelve `data/` tables/manifests) |
| `:9092` | connection refused (curl rc=000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200; `/health` 404 by design |

- The formula match is the receipt the earlier passes did not have: the running process's loaded code is byte-identical to the `9c72a852` tree and therefore **predates the candidate router fix `776b5474`** — the deployed control plane still classifies gateway-auth failures as provider health. This was already measured and attributed by the predecessor (`RELEASE-2026-11-08-001` / TR-374); this pass sharpens the binding and does **not** re-file and does **not** mutate the service.
- Consequence for evidence hygiene: the provider-status counters quoted from that endpoint (`DOWN 17 / OK 9 / DISABLED 3`) are produced by pre-fix code and must not be read as a provider-health verdict in this artifact.
- Host at measurement: 248G free of 1.8T (86% used), loadavg 8.42 (5m 6.86) at 03:46Z.

## 10. Board state, and the two writes this pass reconciles

Census at `origin/main` (`2b3e15de`): **644 rows** — 396 complete, 207 pending, 11 done, 9 superseded, 8 blocked, 6 review, 3 todo, 3 failed, 1 closed. RELEASE family: **21 ids — 18 pending, 3 complete, 0 blocked**. No delta against the predecessor's census.

Two writes asserted by the 01:03 pass (`task-router-releng-2026-12-09-01-03-55`) are **absent from the authority tree**; its own correction had withdrawn them and no later pass repaired them:

1. `RELEASE-2026-12-08-001` still reads `pending`, `updated_at 2026-12-08T15:11:07Z`, with no `defer_reason` and no `evidence_artifact` — the claimed CLEARED park never landed. Its subject (hosted runner lost communication on candidate CI) is resolved: run **48071991537** is `completed/success` on `1331c4aad…` at 2026-12-08T16:36:13Z, and every later tip in the 60-run window is green except the two separately-owned reds. This pass parks it `blocked` with a CLEARED reason and DO NOT RE-DISPATCH.
2. The claimed audit event on `RELEASE-2026-12-08-002` is absent — `events.jsonl` holds only its `task_created`. This pass appends it with fresh numbers: red of record `48108808508` (`3971ab66`, 2026-12-08T16:40:15Z, step `Guard test command (gitreins parity)`), no recurrence of that arm in the 100-run window, root cause unestablished, owning row stays open for the foreman.

Rolling row `RELEASE-2026-10-22-001` (`pending`, `deferred: true`, `defer_review_by 2026-12-20`) gets its evidence pointers rebound to this artifact plus the sweep note appended. Its posture is unchanged and re-read from the full `foreman_note`, not the tail: **no owner statement naming task-router, the version and a baseline SHA has ever been recorded — silence = UNCUT for a first publication. DO NOT RE-DISPATCH the cut gate.**

## 11. Open blockers, ordered by the driver's own gate order

1. `RELEASE-2026-12-09-001` — the driver can build artifacts from a different commit than the one it tags (build/tag binding).
2. `RELEASE-2026-12-09-003` — nondeterministic full-suite arm (legacy router spawn test), root cause unestablished; one red in the 60-run window.
3. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict (re-proved absent this fire).
4. Exact-tip CI `48462084062` in progress; candidate `776b5474` green.
5. `RELEASE-2026-10-22-001` — no owner statement; deferred to 2026-12-20, silence = UNCUT.

Open and publication-relevant, not code-readiness: `RELEASE-2026-11-07-001` (public posture disabled), `RELEASE-2026-11-14-001` (no tag baseline for in-tree 0.3.0), `RELEASE-2026-11-26-001` (driver clean-tree gate vs runtime residue), `RELEASE-2026-11-08-001` (serving stale, content-level), `RELEASE-2026-12-09-002` (:9092 dead front), `RELEASE-2026-12-09-004` / `RELEASE-2026-12-10-001` (queue and cadence), `RELEASE-2026-12-09-005` (build provisioning).

## 12. Mutations in this carrier

1. This artifact written at the authority tip and staged with the board files below in **one** carrier commit — the disclosed deviation from the two-commit default, inherited from the predecessor and required by `RELEASE-2026-12-09-004` (every bookkeeping carrier re-triggers the 30–64 min full suite).
2. `RELEASE-2026-12-08-001` → `blocked`, CLEARED reason, DO NOT RE-DISPATCH.
3. `RELEASE-2026-12-08-002` → one `audit` event (reconciliation + fresh tally).
4. `RELEASE-2026-10-22-001` → evidence pointers rebound to this artifact (sha256 in `evidence_fingerprint`), sweep note appended; status, deferral and title untouched.
5. Ledger keys minted after the carrier push: `/releng/ticks/task-router-releng-2026-12-10-03-43-11/pass-01` and `…-pass-01-delivery`, namespace `task-router`, domain `event`, binding this artifact's sha256 and the carrier SHA. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file, no CHANGELOG heading, no build artifact, no `dist/` write, no service restart, no shared-checkout reset/ff/push, no worker dispatch (WAVE_BUDGET 2 unused — this is a serial verify-only pass), no new RELEASE-* row.

## 13. Rules fired (lane doctrine)

- Product-path diff decided the pass before any re-measurement; the census is carried at its measured SHA, never quoted as a tip count.
- CI truth read per-SHA; three in-flight runs recorded as PENDING, never as green and never as red; the two reds in the 100-run window are attributed to their owning rows by step name, not by run id alone.
- Driver preflight executed in a clean detached worktree; exit status captured before filtering (the piped-`tail` exit trap avoided).
- Verdict absence proved by a 40-char `git grep` against `refs/gitreins/history` with its exit status captured.
- Two claimed-but-absent board writes were re-measured against the authority tree and reconciled in this carrier rather than inherited from the artifact that asserted them.
- Deploy staleness was sharpened from a hash-inequality observation to an exact formula match, so the served code's pre-fix identity is proved rather than inferred.
