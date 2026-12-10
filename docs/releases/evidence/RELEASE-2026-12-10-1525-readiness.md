# task-router release readiness sweep — 2026-12-10 15:25 UTC (tick `task-router-releng-2026-12-10-15-25-42`, pass-01)

Releng verification lane — VERIFY, do not develop. All times UTC. Measurements taken 15:26Z–15:47Z.

**Decision: NO CUT — the authority tip is now RED on exact-SHA hosted CI, for the first time since 2026-12-09.** No tag, no Release, no package publication, no version edit, no service mutation, no shared-checkout mutation, no worker dispatch (WAVE_BUDGET 2 unused; serial verify-only pass). The cut was already owner-gated; it is now additionally held by a deterministic product red that a worker can close.

## 0. Lineage and fire ordinal

- Predecessor **ledgered fire**: tick `task-router-releng-2026-12-10-13-55-41` (31st of 2026-12-10), artifact-less ledger record only.
- Predecessor **carrier**: tick `task-router-releng-2026-12-10-09-39-28` artifact `docs/releases/evidence/RELEASE-2026-12-10-0939-readiness.md`, plus its 10-14-16 addendum.
- Full-family enumeration on disk (`/home/kara/duckbrain/namespaces/task-router/event/2026-12/`, both `current.jsonl` and `0001.jsonl`, 49 records matched): newest tick id is `task-router-releng-2026-12-10-13-55-41`; **zero keys name `15-25-42`** → first fire of this tick, the **32nd** ledgered fire of 2026-12-10 in this family.
- **Carrier-less window disclosed:** no ledger key exists for any fire between 13-55-41 (record 14:04Z) and this one, yet the tip advanced at ~14:22Z with a product commit. The 14:10Z–15:25Z window is therefore either unfired or fired without a ledger record; I cannot distinguish those from the store, so the ordinal above is a LOWER BOUND on fires and exact on ledgered fires.
- Cadence: 32 ledgered fires in ~14.7 h against a brief that says run the sweep **daily**. Owned by `RELEASE-2026-12-10-001`; tally extended, no new row.
- Delivery: the lane's scheduler `deliver` target (`telegram:-1003310984808:137810`) carries this report; no manual `hermes send` was minted (the 09-14-55 fire double-posted that way).

## 1. Identity and tip

- Product root `/home/kara/task-router`; lane workdir `/home/kara/.hermes/stand-in/releng-lane/task-router` (stand-in; `.coding-hermes/board` → the project board, not product identity).
- Release remote `origin` = `git@github.com:coding-hermes/task-router.git`; forge `coding-hermes/task-router` derived from the remote; default branch `main`.
- `git fetch --no-tags origin main` → rc=0. Authority tip **`cd1916fae749cb71dfa78b3fa239c3dbc85f2593`** (`feat(research): triage the 48 lane-scan gaps — 8 imports, 40 dated no-rows (TR-409)`).
- Shared checkout `/home/kara/task-router`: **1 ahead / 80 behind** `origin/main`, plus four uncommitted runtime table writes (`data/tables/model_catalog.jsonl`, `models.jsonl`, `probe_fixes.jsonl`, `probe_gaps.jsonl`). Not reset, not fast-forwarded, not pushed.
- Every measurement below was taken against explicit authority refs (`origin/main:<path>`) or inside a clean detached worktree at the tip: `/home/kara/.hermes/cache/scratch/tr-releng-1525` (`git worktree add --detach` at the tip).
- Contention preflight (`contention-census.sh /home/kara/task-router`): no runner matches naming the checkout. The two cwd owners are long-running `python3` servers (the probe TARGET, not owners). Newest wave manifest `task-router-foreman-2026-11-26-14-08-39.json` (mtime 2026-11-26), names no worktree.

## 2. THE FINDING — exact-tip CI is RED, deterministically

Run **`48567091913`** at `cd1916fae749cb71dfa78b3fa239c3dbc85f2593`: created `2026-12-10T14:23:00Z`, terminal **failure** `14:49:45Z` (26:45). Job `test` id `149224743225`.

Step census read from the job payload (not from the conclusion alone):

| # | step | conclusion |
|---|---|---|
| 1–6 | setup, checkout, state plane, setup-python, install deps, seed registry | success |
| **7** | **Full test suite (pure JSON — no duckdb needed)** | **failure** |
| 8 | Guard test command (gitreins parity) | **skipped** |
| 9 | Fresh-clone resolve smoke (stdlib, hermetic state) | **skipped** |
| 10 | Registry integrity | **skipped** |
| 11 | Null-debt invariants (TR-201) | **skipped** |
| 12 | Chain-diversity gate (TR-368) | **skipped** |
| 13 | TR-251 boundary gate | **skipped** |
| 14 | TR-251 evidence replay | **skipped** |
| 15 | outcome_probes check-all + reference-gate (TR-339-05) | **skipped** |
| 16 | Proxy harness guard (compile + no-live-harness tripwire) | **skipped** |

Nine downstream gates never ran. They are **UNVERIFIED at this tip**, not green — a fail-fast skip is not a pass.

Suite result: **3 failed, 3368 passed, 13 skipped, 6 warnings in 1565.80s (26:05)**.

1. `tests/test_pricing_audit_classes.py::test_pending_lanes_name_why_they_are_pending`
   → `('meta/muse-ember-1.1:free', 'commandcode catalog /provider/v1/models 2026-12-10 publishes context_length and NO cost fi')`
   A `window-cost-pending` lane must name *why*: one of "no paid sibling" / "no exact paid sibling" / "reseller catalog listings" / "no priced sibling". The new rows name none of them.
2. `tests/test_tr168_model_uniqueness.py::test_only_the_five_twin_lines_were_removed_and_survivors_edited`
   → `expected exactly 5 twins removed + the 552 pinned additions, 1843 -> 2398` / `assert 2398 == ((1843 - 5) + 552)` → expected 2390, actual 2398, **+8**.
3. `tests/test_tr369_capability_contract.py::test_models_table_has_all_perf_columns_and_live_nulls_stamped`
   → `40 live-lane capability null(s) unstamped, e.g. [('commandcode', 'meta/muse-ember-1.1:free', 'cap_image_generation'), ...]`

Root cause, measured not inferred: the single product commit `cd1916fa` appends **8 rows** to `data/tables/models.jsonl` (`data/tables/models.jsonl | +8`) — 3 providers × the TR-409 "8 imports" (opencode-go-2 `muse-ember-1.1-free` / `subq-savant-1.4-free`, openrouter `meta/muse-ember-1.1:free`, commandcode `meta/muse-ember-1.1:free` / `recursive/flint-v1.1:free` / `reflection/beam-contributor:free` / `stealth/crux-alpha:free` / `subquadratic/subq-savant-1.4:free`). Those 8 rows were appended without the two store-contract obligations the file is pinned to:

- they are not named in the test's `POST_DEDUPE_ADDITIONS` map (552 entries), so the line-count pin reads +8;
- their six `cap_*` family columns are null and `data/null_reasons.jsonl` carries stamps for their `perf_*` (24), `normalized_price` and `public_*` fields — but **no `cap_*` stamps at all**;
- their `price_evidence` carries the literal `window-cost-pending` marker without any of the four accepted reasons.

### 2.1 Local reproduction at the same SHA (this pass)

Not carried, not inferred — executed in the clean detached worktree at the tip with the repo venv interpreter:

```
/home/kara/task-router/.venv/bin/python -m pytest \
  tests/test_tr369_capability_contract.py::test_models_table_has_all_perf_columns_and_live_nulls_stamped \
  tests/test_pricing_audit_classes.py::test_pending_lanes_name_why_they_are_pending \
  tests/test_tr168_model_uniqueness.py::test_only_the_five_twin_lines_were_removed_and_survivors_edited \
  -q -p no:cacheprovider
→ 3 failed in 0.81s (exit 1)
```

Identical three arms, identical assertion text. This is a **deterministic** data-contract red, not a flake and not load-sensitive: it reads committed JSONL and settles in under a second.

### 2.2 Store census, and one bounded discrepancy

Census of the committed tip tree (jq join of `models.jsonl` live rows against `null_reasons.jsonl` stamps, all 24 `perf_*` + 6 `cap_*` columns):

- **48** unstamped live-lane capability nulls = 8 imported rows × 6 `cap_*` families, uniformly.
- CI's own run reported **40** on the same SHA.

The 8-null delta equals 8 rows × 1 family. The CI job runs a `seed registry` step before pytest, and the seed derives capability columns from catalog modality, so one family per row resolves non-null there. **That reconciliation is an inference from the step order and the arithmetic, not a measurement** — I did not run the seed to prove which family. Both readings are the same defect class, and the gate receipt is the CI number (40).

## 3. Product delta

- Since the previous **certified product candidate** `776b54741b4c7eca08beba627a9dbe1bdf552486`: `git diff --name-only 776b5474 cd1916fa` → **34 paths**.
- **Installable-package delta: 0 paths.** `git diff --name-only 776b5474 cd1916fa -- task_router pyproject.toml README.md setup.cfg LICENSE` → empty. The wheel's module set and every packaging input are byte-identical to the candidate the 08-20 sweep certified; the sdist top level carries no `data/` tree, so these table rows do not enter either artifact.
- Since the prior measured tip `93ebbaa032c496119529f2283a30c4ee6f352982`: **8 paths** — `.coding-hermes/board/events.jsonl`, `.coding-hermes/board/tasks.jsonl`, `docs/releases/evidence/RELEASE-2026-12-10-0939-readiness.md`, `data/null_reasons.jsonl` (+224), `data/tables/model_notes.jsonl` (+48), `data/tables/models.jsonl` (+8), `docs/research/TR-409-lane-gap-triage-2026-12-10.{md,json}` (+603).
- So the delta is **zero on the installable package and non-zero on the operational data store** — and the data store is what CI grades. The prior carry ("installable surface unchanged, therefore carry") is now insufficient: the tests that hold the store's contracts are release-gating and they are red at the tip.
- A tag-cut conventional census is not re-run this pass: the commit range is unchanged on product code and the range endpoint already carries the 09-39 census (`776b5474..ea54882e` = 37 non-merge: docs 28, chore 7, feat 1, board 1, breaking 0, sum_check 37 == 37). The 34-path range above adds one `feat` whose shipped paths are repo data plus research docs. The **v0.3.0** proposal stands as a proposal, not an authorization.

## 4. Version hygiene

`pyproject.toml 0.3.0` == `task_router/__init__.py 0.3.0` == `CHANGELOG.md` newest heading `[0.3.0]`, independently re-confirmed by the driver's own pin gate at this tip (§5). No drift. The `[0.3.0]` section remains stale as release notes — owned by `RELEASE-2026-12-10-002`, unchanged.

## 5. Release tooling — preflight executed at THIS tip

Repository-owned path (re-inventoried, not inherited): `scripts/release_driver.py` (verbs `check` / `build` / `verify-checksums` / `cut`, fail-closed), `Makefile` targets `release-check` / `release-build` / `release-dry-run`, runbook `docs/releases/release-readiness.md`. `.github/workflows/ci.yml` triggers on push-main / pull_request / workflow_dispatch only — no tag-triggered workflow, so the in-repo driver is the single publish path and `gh release create` is not a fallback here.

Read-only preflight from the clean detached worktree at `cd1916fa`, exit status captured before any filtering:

```
scripts/release_driver.py check --tag v0.3.0

ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean (git status --porcelain empty)
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base cd1916fae749 is an ancestor of origin/main (cd1916fae749)
CHECK PASSED: v0.3.0 is cuttable from /home/kara/.hermes/cache/scratch/tr-releng-1525 (nothing was written)
```

`exit 0`, and `git status --porcelain` was empty before and after — the check wrote nothing into the tree it certified.

**The mechanical preflight passes at a RED tip.** That is exactly the shape this lane exists to catch: the driver's gates are version/tag/ancestry gates, not CI gates, so `CHECK PASSED` here must never be read as release-approval. The hosted exact-SHA gate is the red one (§2).

- Build leg **carried** from the 09-39 pass at `ea54882e` (wheel 34097 B sha256 `8a24fe96…`, sdist 964891 B sha256 `cbbf2327…`): the installable inputs are identical (§3) and the artifacts are documented as not byte-reproducible across builds, so a rebuild would re-time a known-nondeterministic artifact rather than add evidence.
- Provisioning gap unchanged (`RELEASE-2026-12-09-005`): the project `.venv/bin/python` cannot run the build (`setuptools is not importable`, exit 3); `/usr/bin/python3` can.
- Build/tag commit binding defect unchanged (`RELEASE-2026-12-09-001`).

## 6. CI truth, per SHA

| SHA | Run | State | Note |
|---|---|---|---|
| `cd1916fa` (authority tip) | 48567091913 | **failure** 14:23:00Z → 14:49:45Z | step 7 `Full test suite`; 3 named arms, 9 later steps skipped — §2 |
| `71e7603f` | 48527642316 | success 10:41:35Z → 11:47:14Z | last green tip before the product commit |
| `c35d898d` | 48523951427 | success 10:20:24Z → 11:16:33Z | bookkeeping |
| `d7422f0f` | 48523754246 | success 10:19:17Z → 11:11:09Z | bookkeeping |
| `93ebbaa0` | 48519601263 | success 09:55:33Z → 10:38:13Z | bookkeeping |
| `79a2e81f` | 48519056022 | success 09:52:24Z → 11:00:28Z | bookkeeping |
| `ea54882e` (TR-409 candidate) | 48508308937 | success 08:49:33Z → 09:56:50Z | strongest settled green on the TR-409 *code* surface |
| `2cacd8f4` | 48306387303 | failure 2026-12-09T12:53:44Z | `RELEASE-2026-12-09-003` (nondeterministic `test_execution_decision` arm) — no recurrence |
| `3971ab66` | 48108808508 | failure 2026-12-08T16:40:15Z | `RELEASE-2026-12-08-002` (guard parity) — no recurrence |

- 100-run window: **97 success, 3 failure, 0 in progress**. The three failures are the two known owned arms plus today's new one; **no other new failing arm appeared**.
- Queue (`RELEASE-2026-12-09-004`): **zero runs in flight** at record time — the first time today the queue has been empty. Loaded, not wedged.
- Structural note now inverted: prior passes could say "the matrix gate cannot be closed by a pass that pushes its own carrier". That remains true, but it is now secondary — the tip itself is red, so no carrier trick reaches a green exact-tip gate until the store contracts are repaired.

## 7. Release channel

- Local tags: **0** (`git tag` → empty).
- Remote tags: **0** (`git ls-remote --tags origin` → empty output, rc=0, run with the `--tags` flag — the sanctioned form, not a trailing-slash ref pattern).
- Releases: **0** (`gh release list --repo coding-hermes/task-router --limit 20` → empty, rc=0).
- First publication remains unused. No tag exists that could be force-moved; nothing was mutated.

## 8. GitReins verdicts

- `git grep -l cd1916fae749cb71dfa78b3fa239c3dbc85f2593 refs/gitreins/history` → **rc=1, no output** (full 40-char SHA, exit status captured without a pipe).
- Positive control, run this pass: `git grep -c d02ce021d825fd6507f7123d391e1d29f0200950 refs/gitreins/history` → **rc=0, five hits** (`2026-11-26/7caab936/{verdict.json,commit.patch,worktree.patch}`, `2026-11-26/df0d320f/{verdict.json,commit.patch}`). The search mechanism is live, so the candidate's absence is a real absence in this store, not a broken probe.
- `RELEASE-2026-11-14-002` stays open: no candidate-bound verdict exists.

## 9. Dogfood / QA

`TASKROUTER-DOGFOOD-1` is `pending`, `updated_at` `2026-12-01T10:16:18Z` — unchanged. No battery has run against `cd1916fa` or `776b5474`. Classified **UNVERIFIED** for release purposes: not green, not red.

## 10. Deployed service staleness — unchanged

| Probe (15:32Z–15:46Z) | Result |
|---|---|
| `:9391/health` | HTTP 200, `status=ok`, `mode=read-only`, `commit=cb40a823ea08`, `code.loaded_at=2026-12-07T16:07:12Z`, `code.stale=true`, `loaded_source_sha == live_source_sha == fa77b06ebd3566fd`, `code.repo_commit=9c72a8524344` |
| `:9092` | connection refused (curl exit 7, http 000) — `RELEASE-2026-12-09-002` still live |
| `:9093` | HTTP 200 |
| registry | `models=2399` (served from the shared checkout's working tree, not the committed tip's 2398) |
| registry gate | `registry_state=stale`, `gate.valid=false`, `lag_s=166624`, `freshness: probe_fixes.jsonl is 166624s newer than registry.json` |
| data cache | `generation=39`, `reload_errors=12`, `last_reload_error` = `load failed: [Errno 2] … data/tables/models.jsonl`, `loaded_at=2026-12-10T10:32:06Z` — same pre-existing finding (TR-374 / TR-230) |
| coverage | `0.0694` (69 of 994 measured, floor 0.5) |
| circuit | `pairs=1`, `open=1`: `ollama-cloud/kimi-k3` (`policy_gate`) |

The signature equality (`loaded_source_sha == live_source_sha == fa77b06e…`) is the receipt that the running process's loaded code is byte-identical to the `9c72a852` shared-checkout tree; it says nothing about the authority tip. Owned by `RELEASE-2026-11-08-001` / TR-374; re-proved, nothing mutated.

## 11. Board state

Census on the fetched authority board (`origin/main:.coding-hermes/board/tasks.jsonl`): **645 rows** — 396 complete, 207 pending, 11 done, 9 superseded, 9 blocked, 6 review, 3 todo, 3 failed, 1 closed.

- Rolling row `RELEASE-2026-10-22-001`: `pending`, `deferred: true`, `defer_review_by 2026-12-20`, `updated_at 2026-12-10T10:38:31Z`. No owner statement naming task-router + a version + a baseline SHA has ever been recorded. **Silence = UNCUT. DO NOT RE-DISPATCH the cut gate.**
- RELEASE family before this pass: **22 ids — 18 pending, 3 complete, 1 blocked**. This pass files one new row (`RELEASE-2026-12-10-003`), making 23.
- No existing row owned the new red: a board-wide search for `tr369|pricing_audit|tr168|TR-409` in title and detail returned only `QA-TASKROUTER-7` (blocked; a different, history-stripping QA-battery defect at `ab2bf12f`) and `RELEASE-2026-12-10-002` (notes staleness). The three failing arms were unowned.

## 12. Open blockers, ordered by the driver's own gate order

1. **Exact-SHA hosted CI — RED (new, and it now leads the list).** `48567091913` at `cd1916fa`, 3 deterministic data-contract failures, 9 downstream gates skipped. Filed as **`RELEASE-2026-12-10-003`**. Worker-closable: it is a data-store repair, not a code change (the three tests are contracts over `data/tables/models.jsonl` + `data/null_reasons.jsonl`). **It also now blocks landing its own dispatch** — the pre-push gate refused this pass's carrier for inheriting the red (§13), so the repair must arrive on a branch/PR rather than stacking onto red `main`.
2. **Preflight / clean tree** — PASSES in the isolated worktree at this tip (§5); still refuses in the shared checkout on foreign runtime residue and divergence (`RELEASE-2026-11-26-001`, `RELEASE-2026-12-01-001`).
3. **CHANGELOG section** — extractable, but `[0.3.0]` predates TR-409 → `RELEASE-2026-12-10-002`.
4. **`gh` on PATH** — passes.
5. **Build** — passes end-to-end at `ea54882e` through an interpreter the runbook does not name (`RELEASE-2026-12-09-005`); build/tag commit binding unchecked in code (`RELEASE-2026-12-09-001`).
6. **Publish** — channel unused; first publication has no owner statement (`RELEASE-2026-10-22-001`, deferred to 2026-12-20). Owner-only.

Evidence-class and posture blockers that do not gate the driver mechanically: `RELEASE-2026-11-14-002` (no candidate-bound GitReins verdict), `RELEASE-2026-11-14-001` (no tag baseline), `RELEASE-2026-11-07-001` (public posture), `RELEASE-2026-11-08-001` (serving stale), `RELEASE-2026-12-09-002` (`:9092` dead), `RELEASE-2026-12-09-003` (nondeterministic full-suite arm), `RELEASE-2026-12-09-004` (queue — drained), `RELEASE-2026-12-10-001` (fire cadence).

Gate-side reading: the cut is held by #1 (a worker can close it) together with #3, #5 and #6. #6 is owner-only; #1 and #3 are the two a foreman can actually move today.

## 13. Mutations in this pass

**Carrier landing was refused — read this before treating anything above as recorded on `main`.** The in-repo pre-push gate (`.githooks/pre-push` → `scripts/ci_gate_check.py`, TR-407) evaluates the *pushed* sha and, when that sha has no completed run of its own, inherits the branch tip's verdict (TR-240: an unjudged sha must never read as green on a red main). My carrier `f4e19a83` is docs/board only and unjudged, so it inherited the red at `cd1916fa` and the push to `refs/heads/main` was refused:

```
PASS (0 routable perf-less lanes added/changed)
pre-push: refused (1 of 2 push(es) to main had red CI, unbound completions, or null-debt INV4 violations).
pre-push: fix main's CI / bind evidence runs / stamp or disable the new perf-less lanes, or re-run with
          ALLOW_RED_PUSH=1 (CI), ALLOW_UNBOUND_COMPLETION=1 (TR-251) or ALLOW_NULL_DEBT=1 (TR-362 INV4) to override loudly.
error: failed to push some refs to 'github.com:coding-hermes/task-router.git'
```

**I did not override.** `ALLOW_RED_PUSH=1` is reserved for a push that *is* the red fix; this carrier is not, and the skill forbids sidestepping a blocking guard with another transport to reach the same blocked effect. Instead the carrier was preserved on its own branch, which the hook's scope explicitly leaves free ("Feature branches and throwaway worktrees push freely"):

- Branch `releng/task-router-2026-12-10-1525` @ **`f4e19a83`**, pushed to `origin`. It contains this artifact, `RELEASE-2026-12-10-003`, and the rolling-row note.
- **`RELEASE-2026-12-10-003` therefore exists on that branch only, not on `main`.** A foreman reading `origin/main`'s board will not see it until the red is fixed or the carrier is re-landed. This is disclosed, not worked around.

That refusal is itself the pass's most important structural finding, recorded here and in the ledger:

> **The red tip now blocks landing its own dispatch.** Every evidence carrier and every new `RELEASE-*` row is a local push to `main`, so while the exact tip is red, the lane cannot file the row that would dispatch the repair. Breaking it does not require an override: a fix branch merged through a GitHub PR never passes through this local hook, and the fix push itself is an authorized `ALLOW_RED_PUSH=1` case.

Mutations attempted, by outcome:

1. This artifact — carried on `releng/task-router-2026-12-10-1525` @ `f4e19a83`; **not on `main`** (refused, above).
2. `RELEASE-2026-12-10-003` **created** on that branch — the red at `cd1916fa`, with acceptance criteria naming the three test ids and how success is proven. **Not on `main`.**
3. `RELEASE-2026-10-22-001` — evidence pointer rebound to this artifact (sha256 in `evidence_fingerprint`), candidate/CI fields refreshed, sweep note appended; **status, deferral and title untouched**; on the branch, not on `main`.
4. `RELEASE-2026-12-10-001` — one `audit` event: 32nd ledgered fire of 2026-12-10, ~14.7 h window, carrier-less gap disclosed.
5. Ledger key `/releng/ticks/task-router-releng-2026-12-10-15-25-42/pass-01`, namespace `task-router`, domain `event`. A refusal is disclosed as UNWRITTEN, never claimed.

No tag, no tag push, no GitHub Release, no version file edit, no CHANGELOG heading edit, no published build artifact, no `dist/` write into the repo, no service restart, no shared-checkout reset/ff/push, no worker dispatch.


## 14. Rules fired

- The pass was decided by **readiness, not by the carry rule**: installable-path delta is still 0, but CI at the tip is red, so the unchanged-package reading was not allowed to short-circuit the sweep.
- CI was read **per SHA and per step**, not from `conclusion` alone; the nine fail-fast skipped gates are reported UNVERIFIED rather than folded into green.
- The failing arms are named by **test id and assertion text**, and the red was **reproduced locally in 0.81s** at the same SHA instead of being quoted from the log.
- The store census was computed by joining the committed table against `null_reasons.jsonl` over the exact column vocabulary (`capability_vocab.py`: 24 `perf_*` + 6 `cap_*`), so the 40-vs-48 difference is reported with its arithmetic rather than smoothed over, and labeled inference where it is inference.
- The driver preflight was executed at THIS tip in an isolated clean worktree with the exit status captured, and its `CHECK PASSED` is explicitly **not** treated as release approval.
- Verdict absence was proved by full-SHA `git grep` against `refs/gitreins/history` **with a positive control** that found a known graded SHA in the same store.
- Fire ordinal came from the on-disk partition enumeration; the un-ledgered window is disclosed rather than back-filled.
