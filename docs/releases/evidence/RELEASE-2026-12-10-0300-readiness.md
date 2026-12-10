# task-router release readiness sweep — 2026-12-10 03:00 UTC (tick `task-router-releng-2026-12-10-03-00-35`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements were taken 03:01Z–03:07Z. This is a re-fire 12 minutes after the predecessor carrier (`25784027`, committed 02:56:18Z): product paths are unchanged, so this pass carries the product conclusion and re-derives the live surfaces.

**Decision: NO CUT.** No tag, no Release, no package artifact, no version edit, no service mutation, no shared-checkout mutation. Product tree is byte-identical to the certified candidate; the only shipped-path delta since certification is a non-shipped documentation file.

## 0. Lineage and predecessor reconciliation

- Predecessor: `task-router-releng-2026-12-10-02-48-17` (pass-01), whose artifact is `docs/releases/evidence/RELEASE-2026-12-10-0248-readiness.md`, carried by `ad91d159` and corrected by `25784027` (`docs(releng): correct premature readiness claims`).
- That fire recorded its DuckBrain ledger write as refused (HTTP 403 with the available scoped token). Verified this fire: the ledger family lives in DuckBrain namespace `task-router`, domain `event`, key shape `/releng/ticks/<tick>/pass-01` (+ `-delivery`); keys exist for `00-44-45`, `01-02-13`, `01-26-37` and `01-49-21`, and **no key exists for `02-48-17`** — the predecessor's 403 is real and its record is missing, not misfiled under another namespace.
- This fire mints its own record under the same family after its carrier push (see §14). Ordinal: this is the fifth ledgered pass of 2026-12-10 in this family; first-fire and global-ordinal claims are not made.

## 1. Identity and tip

- Product root `/home/kara/task-router`; release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote, not the folder name; default branch `main`.
- `git fetch --no-tags origin main` → rc=0 at 03:01Z. Authority tip: **`25784027ee5d0fbba007c841900383d3ff0bd558`** (commit time 2026-12-10T02:56:18Z), unchanged through the pre-push recheck.
- Certified product candidate (carried, ancestry re-proved this fire): **`776b54741b4c7eca08beba627a9dbe1bdf552486`**; `git merge-base --is-ancestor 776b5474 25784027` → true.
- Local shared checkout: HEAD `9c72a852`, behind `origin/main`, plus three uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_gaps.jsonl`). Not reset, not pushed, not fast-forwarded — owner row `RELEASE-2026-12-01-001`. All Git and driver measurements were taken against explicit authority refs and in a clean detached worktree at the tip, never in the shared checkout.

## 2. Product delta — zero shipped paths since the certified candidate

- `git diff --name-only 776b5474 25784027 -- . ':!docs/releases' ':!.coding-hermes' ':!docs/evidence'` → **1 path: `docs/health-plane.md`** (documentation only).
- Ship-path proof: `pyproject.toml` declares `[tool.setuptools] packages = ["task_router"]`; a doc outside that package cannot reach the wheel.
- Predecessor-tip delta `be5e95a9..25784027` → 2 commits / 3 paths, all bookkeeping: `.coding-hermes/board/tasks.jsonl`, `.coding-hermes/board/events.jsonl`, `docs/releases/evidence/RELEASE-2026-12-10-0248-readiness.md`.
- Everything under `task_router/`, `scripts/`, `tests/`, `data/` is unchanged since `776b5474`; no re-census and no product-gate re-run is owed.

## 3. Commit census — CARRIED (measured at the certified candidate, not re-run)

The 01:49 pass measured `conventional-commit-census.py` over `f04ac474..776b5474`: feat 160, fix 361, perf 10, docs 148, test 55, ci 6, chore 277, other_conventional 1014, non_conventional 63, sum_check 2094, breaking subjects 0 / BREAKING CHANGE footers 0, `bump_rule=minor`. Product paths unchanged since that measurement, so the census and its `minor` shape are **carried at measured SHA `776b5474`** — not a current-tip count. With no tag baseline this remains a whole-history inventory whose standing proposal is **v0.3.0**; a proposal is not an authorization.

## 4. Version hygiene — three surfaces agree at the tip

Read from `25784027`: `pyproject.toml` `version = "0.3.0"` == `task_router/__init__.py` `__version__ = "0.3.0"` == newest `CHANGELOG.md` heading `## [0.3.0] - 2026-11-22`. No drift; the driver's own pin-agreement gate agrees (§6).

## 5. CI truth (per-SHA, never "latest run on main")

| SHA | Run / check-run | State at 03:05Z | Note |
|---|---|---|---|
| `776b5474` (product candidate) | run 48348870398 · check-run 148587877869 | **completed success** (2026-12-09T20:21:04Z) | exact-SHA product gate — green, re-read this fire via `commits/<sha>/check-runs` |
| `25784027` (authority tip) | run 48460490586 · check-run 148859317895 | **in_progress**, started 02:56:30Z | bookkeeping carrier; no conclusion predicted, green UNVERIFIED |
| `ad91d159` | run 48460031188 · check-run (same commit) | **in_progress**, started 02:52:58Z | predecessor sweep carrier |
| `be5e95a9` | run 48453073614 · check-run 148833944727 | **in_progress**, started 02:01:03Z — **65 minutes** | predecessor base carrier; not draining |

20-run window (`gh run list --limit 20`): **17 completed success, 0 failure, 3 in progress**. No red in the window; the nondeterministic arm owned by `RELEASE-2026-12-09-003` did not fire. Three concurrent in-flight runs — one of them 65 minutes old — is a measured worsening of the queue condition owned by `RELEASE-2026-12-09-004`; an audit event carries the tally on that row (§10).

## 6. Release channel and repository-owned tooling

- Tags and releases: `git tag` empty, `git ls-remote --tags origin` empty (rc=0), `gh release list` empty. No tag exists that could be force-moved; first publication still unused.
- Repository-owned path at the tip: `scripts/release_driver.py` (fail-closed `check` / `build` / `cut`), `Makefile` targets `release-check`, `release-build`, `release-dry-run`, runbook `docs/releases/release-readiness.md`. `ci.yml` triggers on push-main / pull_request / workflow_dispatch only, so no tag-triggered workflow exists; the in-repo driver is the single publish path and `gh release create` is not used.
- **Driver preflight executed this fire** (read-only `check`, nothing written), from a clean detached worktree at `25784027`, exit status captured before any filtering:

```
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 25784027ee5d is an ancestor of origin/main (25784027ee5d)
CHECK PASSED: v0.3.0 is cuttable from …/tr-releng-1210c (nothing was written)
```

exit 0, six printed lines, five gates. The driver's clean-tree gate passes in a clean detached worktree and still refuses in the shared checkout on foreign runtime residue (`RELEASE-2026-11-26-001`). Build provisioning caveat remains open as `RELEASE-2026-12-09-005`.

## 7. GitReins verdicts

- Newest history directories: `2026-11-25/d314eba8`, `2026-11-26/7caab936`, `2026-11-26/df0d320f`; newest verdict `2026-11-26/7caab936/verdict.json` — `commit d02ce021d825fd6507f7123d391e1d29f0200950`, `passed: false`, `pass_class: tier1-only`, `tier2_skipped: true`, evaluated 2026-11-26T17:50:15Z.
- Candidate binding probe: `git grep -c 776b54741b4c7eca08beba627a9dbe1bdf552486 refs/gitreins/history` → **no hit (rc=1)**. Zero verdicts exist at the product candidate; the candidate-bound GitReins gate is UNVERIFIED/absent and `RELEASE-2026-11-14-002` stays open.

## 8. Dogfood

- `TASKROUTER-DOGFOOD-1` remains `pending`; no dogfood battery ran against this candidate. Classified **UNVERIFIED** for release purposes — not green, not red.

## 9. Deployed service staleness

| Probe | Result at 03:03Z |
|---|---|
| `:9391/health` | HTTP 200, `mode=read-only`, `loaded_commit=cb40a823ea08`, `loaded_at=2026-12-07T16:07:12Z`, `stale=true`, `loaded_source_sha == live_source_sha = fa77b06ebd3566fd`, `repo_commit=9c72a8524344` |
| distance | loaded `cb40a823` is **87 commits behind tip `25784027`**, of which **16 changed paths under `{task_router,scripts,tests,data}`** (incl. `scripts/router_server.py`, three router tests, twelve `data/` tables/manifests) |
| `:9092` | connection refused (curl rc=000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | root HTTP 200 (console HTML); `/health` HTTP 404 by design — probe the root, not `/health` |

The served tree predates the candidate router fix and is owned by `RELEASE-2026-11-08-001` / TR-374. Not re-filed; no service mutation performed.

## 10. Board state and the one refresh this fire writes

Row `RELEASE-2026-10-22-001` at the authority tip: status `pending`, `deferred: true`, `defer_review_by 2026-12-20`, title `… silence = UNCUT (first publication needs an explicit owner statement)`, `updated_at 2026-12-10T02:56:10Z` (predecessor's correction). Its top-level `evidence_artifact`/`evidence_run_id`/`evidence_fingerprint` already name the 02:48 artifact and candidate run `48348870398`, so this fire rebinds them to this artifact and appends the sweep note plus one audit event. Top-level `evidence_commit` still carries the legacy 2026-11-15 commit `49bc0746`; it is not load-bearing for this pass (the artifact-carrying commit is named in the ledger record after the push) and is left unchanged rather than overwritten with a guess.

Census at `origin/main` (`25784027`): **644 rows** — 396 complete, 207 pending, 11 done, 9 superseded, 8 blocked, 6 review, 3 todo, 3 failed, 1 closed; 227 non-terminal. RELEASE family: **21 ids — 18 pending, 3 complete**. No delta against the predecessor's census.

One audit event is appended on `RELEASE-2026-12-09-004` (carrier/full-suite queue) because that condition MOVED this pass: three in-flight runs with one 65 minutes old, against 1–2 in the recent fire history.

## 11. Open blockers — ordered by the driver's own gate order

1. `RELEASE-2026-12-09-001` — the driver can build artifacts from a different commit than the one it tags (build/tag binding).
2. `RELEASE-2026-12-09-003` — nondeterministic full-suite arm, root cause unestablished; no new failure this window.
3. `RELEASE-2026-11-14-002` — no candidate-bound GitReins verdict (re-proved absent this fire).
4. Exact-tip CI `48460490586` in progress (`25784027` green UNVERIFIED; candidate `776b5474` green).
5. `RELEASE-2026-10-22-001` — no owner statement; deferred to 2026-12-20, **silence = UNCUT**.

Open and publication-relevant, not code-readiness: `RELEASE-2026-11-07-001` (public posture disabled), `RELEASE-2026-11-14-001` (no tag baseline for in-tree 0.3.0), `RELEASE-2026-11-26-001` (driver clean-tree gate vs runtime residue), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (:9092 dead front), `RELEASE-2026-12-09-005` (build provisioning), `RELEASE-2026-12-09-004` / `RELEASE-2026-12-10-001` (every bookkeeping carrier re-triggers the 30–64 min full suite; cadence ~48 fires/day against a daily contract). This fire adds one more carrier, which is a known cost of the contract, not a remedy for it.

Host at measurement: 253G free of 1.8T (86% used), loadavg 6.46 (5.40 in the predecessor pass).

## 12. What was not mutated

No tag, no tag push, no GitHub Release, no version file, no CHANGELOG heading, no build artifact, no `dist/` write, no service restart, no shared-checkout reset/ff/push, no worker dispatch, no new RELEASE-* row. The only board rows touched are the existing authorization row (`RELEASE-2026-10-22-001`) and one audit event on the existing queue row (`RELEASE-2026-12-09-004`).

## 13. Rules fired (lane doctrine, this pass)

- Product-path diff decided the pass before any re-measurement; the census is carried at its measured SHA, never quoted as a tip count.
- CI truth read per-SHA via `commits/<sha>/check-runs`; three in-flight runs recorded as PENDING, never as green and never as red; the oldest one is named as the red-of-record-absent, not as a failure.
- Driver preflight executed in a clean detached worktree; exit status captured before filtering (the piped-`tail` exit trap avoided).
- Verdict absence proved by a 40-char `git grep` against `refs/gitreins/history` with its exit status captured.
- Predecessor ledger absence established by enumerating the family on disk, not by recalling its note; the missing key is reported as a historical gap, not repaired retroactively.

## 14. Evidence and carrier fields

- Artifact: `docs/releases/evidence/RELEASE-2026-12-10-0300-readiness.md` (this file).
- Carrier: this artifact plus the board readback (`tasks.jsonl` row `RELEASE-2026-10-22-001`, `events.jsonl` audit event on `RELEASE-2026-12-09-004`) in ONE commit — the disclosed deviation from the two-commit default used by every predecessor since the 30–64 min full-suite cost was filed (`RELEASE-2026-12-09-004`, `RELEASE-2026-12-10-001`).
- Ledger: minted after the carrier push into namespace `task-router`, domain `event`, keys `/releng/ticks/task-router-releng-2026-12-10-03-00-35/pass-01` and `…-pass-01-delivery`, binding this artifact's sha256 and the carrier SHA. If that write is refused, the refusal is disclosed in the delivery report and the record is classified UNWRITTEN — it is not claimed as landed.
