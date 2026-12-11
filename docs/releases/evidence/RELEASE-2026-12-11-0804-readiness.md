# task-router release readiness — tick `task-router-releng-2026-12-11-08-04-45`

Measured by tick `task-router-releng-2026-12-11-08-04-45` (verify-only releng
satellite; WAVE_BUDGET 2 unused, no worker dispatched). All times UTC.
Measurement window 08:04Z–08:25Z. Authority checkout read at
`/home/kara/.hermes/cache/scratch/releng-tr-0804` (detached worktree at the
fetched tip), never from the stale shared checkout.

Repository: `git@github.com:coding-hermes/task-router.git`, forge
`coding-hermes/task-router`, default branch `main`
(`git ls-remote --symref origin HEAD` → `refs/heads/main`).

## Decision: NO CUT — carried at an unchanged candidate

The authority tip is the exact SHA the previous fire certified 40 minutes
earlier (`task-router-releng-2026-12-11-07-24-42`, pass-01), and the
product-path delta against it is **zero by identity** (same commit). This pass
therefore carries the product conclusion and re-measured the moving surfaces
around it. Nothing was re-decided about semantics.

Two things changed since that record, and both are about evidence rather than
product: the previous fire's claim that its predecessor's carrier was landed
is **false** (see "New finding" below), and the rolling release row's
structured cells still name a 12-10 green run. Both are repaired in this
pass's carrier — which the repository's own pre-push gate then refused to land
while the suite is red, so the repair is preserved locally and reported as
unlanded rather than claimed.

### Ordered blockers (repository driver's own gate order)

`scripts/release_driver.py` runs its refusals in this order —
version pins, clean tree, local tag absent, remote tag absent, base landed —
and all five PASS at this tip (carried receipt, below). The publishing legs
after that preflight are:

1. **Build leg** — refuses: `setuptools` is not importable from the venv
   interpreter, so no wheel/sdist pair can be produced from the tagged tree.
   Owned by `RELEASE-2026-12-09-005`. This is the first blocker a worker can
   actually close, and it precedes every later publishing step.
2. **Exact-tip CI** — RED, run `48723296143` (below). Three failing nodes on
   the fourth consecutive `origin/main` SHA, arm owned by `INT-CI-35` /
   `RELEASE-2026-12-10-001` lineage.
3. **Candidate-bound GitReins verdict** — absent at the candidate
   (`RELEASE-2026-11-14-002`).
4. **Release notes currency** — `CHANGELOG.md` is stale against the product
   commits since the 0.3.0 promotion (`RELEASE-2026-12-10-002`).
5. **Owner authorization / first publication** — no owner statement naming
   project + version + baseline SHA exists; the channel (tag + Release) has
   never been exercised. `RELEASE-2026-10-22-001`, deferred to 2026-12-20.
   Silence is not consent for a first-ever publication.

Separately open and not a cut gate: build/tag commit binding
(`RELEASE-2026-12-09-001`), serving staleness (`RELEASE-2026-11-08-001`),
dead `:9092` front (`RELEASE-2026-12-09-002`), no tag baseline for the in-tree
0.3.0 (`RELEASE-2026-11-14-001`).

## Fresh measurements (this fire)

| Surface | Reading | Receipt |
|---|---|---|
| Authority tip | `9098fa7e82889ae748767328dfe0eae215df8ae8` | `git fetch --all --tags` rc=0; `git rev-parse origin/main`; unchanged from the 07-24Z fire |
| Product delta vs certified candidate | 0 paths (same commit) | `git diff --name-only 9098fa7e origin/main -- . ':!.coding-hermes' ':!docs/release-readiness' ':!reports'` → empty, exit 0 |
| Exact-tip CI | run `48723296143`, job `149774678088`, `failure`, terminal 2026-12-11T06:20:54Z, attempt 1 | step "Full test suite (pure JSON — no duckdb needed)": **3 failed / 3384 passed / 13 skipped in 1965.65s**; the 14 downstream steps `skipped` |
| Failing nodes | `tests/test_pricing_audit_classes.py::test_pending_lanes_name_why_they_are_pending`; `tests/test_tr168_model_uniqueness.py::test_only_the_five_twin_lines_were_removed_and_survivors_edited`; `tests/test_tr369_capability_contract.py::test_models_table_has_all_perf_columns_and_live_nulls_stamped` | `gh api repos/coding-hermes/task-router/actions/jobs/149774678088/logs` short-test-summary block |
| Chronic arm tally | 4 F / 0 P over the last four product-identical `origin/main` trees; **unchanged** this fire (no new run on the candidate) — red of record `48723296143` | `gh run list --commit 9098fa7e…` → exactly one run, `failure` |
| Release channel | 0 local tags, 0 remote tags, 0 GitHub Releases | `git tag` empty; `git ls-remote --tags origin` empty rc=0; `gh release list` empty rc=0 |
| Version pins | `pyproject.toml` = 0.3.0, `task_router/__init__.py` = 0.3.0, `CHANGELOG.md` newest heading `## [0.3.0] - 2026-11-22` | read from the `origin/main` tree (`git show origin/main:<path>`) |
| GitReins at the candidate | 0 verdicts carry `9098fa7e…`: `git grep -l <full sha> refs/gitreins/history` **rc=1, 0 hits**; positive control `a3e61bb` **rc=0** | both commands unpiped, exit captured |
| Deployed service `:9391` | HTTP 200, `status=ok`, `mode=read-only`, `stale=true`; loaded `cb40a823ea08` at 2026-12-07T16:07:12Z; `repo_commit=d7b0d9a564ed`; `live_source_sha == loaded_source_sha`; registry 2399 models, `age_days=1`; probe age 41.2 min (29 providers: 15 OK / 11 DOWN / 3 DISABLED) | `curl 127.0.0.1:9391/health` at 08:06:51Z |
| Dead listener `:9092` | socat forward (pid 4104334) to a front that answers nothing: **HTTP 000** | `curl -m 5 127.0.0.1:9092/health` → HTTP 000 |
| Host disk | `/` **94% used, 116G free**; scratch 39G in `~/.hermes/cache/scratch`; loadavg 9.54 | `df -h /home`, `du -sh`, `/proc/loadavg` |
| Dogfood | newest `docs/dogfood/` artifact is 2026-12-01 (run 51) — 10 days stale, no candidate-bound battery | `git ls-tree -r --name-only origin/main -- docs/dogfood` |
| Board at the tip | 648 rows; 22 `RELEASE-*` = 18 pending / 3 complete / 1 blocked; no duplicate ids among them | `git show origin/main:.coding-hermes/board/tasks.jsonl` |

## Carried evidence (measured at this same tip, not re-run)

| Gate | Receipt | Bound to |
|---|---|---|
| Driver preflight | `CHECK PASSED`, exit 0, nothing written, clean detached worktree | `9098fa7e…` (tick `…-07-24-42`) |
| Ranged census | 2141 non-merge commits from the in-tree v0.2.0 anchor `f04ac474` → tip: 162 feat / 362 fix / 10 perf, breaking 0; standing proposal = minor, `v0.3.0` | `9098fa7e…` (tick `…-07-24-42`) |
| Build leg | refuses (`setuptools` absent) | `RELEASE-2026-12-09-005` |

Both carried items are valid carry because the product tree is byte-identical
(same commit); the census must not be read as a current-tip whole-history
count — it is anchored at `f04ac474`.

## New finding: a releng pass record that never reached the remote

The `07:02:05Z` fire of this lane minted an artifact and a board carrier that
exist **only on a local branch**:

- artifact commit `5f42ba1952dbc4f6b7e1d8e5f9cec8053ccd643f`
  (`docs/releases/evidence/RELEASE-2026-12-11-0702-readiness.md`, 127 lines),
- board carrier `5c538aa8d381cce95f3a978a1d26abeb1de38126`.

Neither is reachable from `origin/main`: `git merge-base --is-ancestor` says
no, `git ls-remote origin` returns zero refs containing `5c538aa8`, and
`git ls-tree -r origin/main -- docs/releases/evidence` lists no
`2026-12-11` path at all. Both live on local branch
`releng-unpushed-20261211`. The `07:24Z` fire cited the carrier as landed
evidence and re-verified only its digest, so the durable record asserts a
delivery that did not happen.

The `07:02Z` fire's strand has one measured cause: it built in the shared
checkout, whose `main` sits on the stale base `05d52427` plus two harvest
commits — 83 commits behind `origin/main` — so any commit made there is
non-fast-forward against the authority branch.

This pass hit a **second, independent** blocker on the same class of work, and
it is the more serious one: the repository's own pre-push gate refuses *any*
commit to `main` while the branch tip's newest completed CI run is red.
`scripts/ci_gate_check.py --branch main --sha <carrier-sha>` answers
`CI GATE: RED — …@9098fa7e8 (branch tip) newest completed run concluded
'failure'` (run `48723296143`) and the push is refused. That is deliberate
TR-240 behaviour ("a commit CI has not judged inherits the branch's verdict"),
but its consequence for this lane is a deadlock the fleet should see:

> while the exact-tip suite is red, the releng lane cannot land the evidence
> that says so — the correction of the stale cells, the stranded-carrier
> finding, and this artifact all sit behind the same refusal.

Two escape hatches exist (`ALLOW_RED_PUSH=1`, `CI_GATE_BYPASS=1`) and both are
reserved for a push that *is* the red fix. This push is bookkeeping, not a fix,
so neither is authorized here and neither was used. The carrier is therefore
**local and unpushed**, preserved on branch `releng-carrier-20261211-0804`
(`git branch --contains` resolves it once the tree that carries it still
exists); the fix belongs to whoever lands the three failing nodes.

Note the ordering evidence: the `07:02Z` fire could not have been stopped by
this gate (at 07:08Z the branch tip's newest completed run was `71e7603f`,
success), so its strand is the stale base alone — the two failures are
distinct, and this pass proves both.

Two consequences this pass repairs:

1. The rolling row's cells were never refreshed by that fire even in its own
   local copy (it appended only `foreman_note` + `updated_at`), so
   `RELEASE-2026-10-22-001` on the authority board has named candidate
   `ea54882e…` with `ci_result=GREEN` / run `48508308937` since
   2026-12-10T10:38:31Z, while the tip has been red since `cd1916fa`. A
   reader would score the CI gate as met. Corrected in this carrier.
2. The shared checkout is still divergent: local `main`
   `d7b0d9a564ed` = **2 ahead / 83 behind** `origin/main`. The two ahead are
   harvest commits `d7b0d9a5` and `9c72a852` that **add** rows
   `RELEASE-2026-12-09-001` and `RELEASE-2026-12-10-001` which already exist
   on `origin/main` — stale-base duplicates. They must not be pushed.

Filed as `RELEASE-2026-12-11-001`; an audit event with this measurement was
appended to `RELEASE-2026-12-01-001`, the row that already owns shared-checkout
divergence. Both writes live in this pass's unpushed carrier.

## Mutations this pass

One carrier commit on branch `releng-carrier-20261211-0804`, **prepared and
committed locally, not landed** — the red-CI pre-push gate refused it (evidence
above). It carries, together:

- this artifact;
- `RELEASE-2026-10-22-001` — stale structured cells refreshed (candidate,
  ci_run, ci_conclusion, decision, delta, evidence pointers) plus an appended
  note; status, priority and the owner deferral are untouched;
- `RELEASE-2026-12-11-001` — new row for the stranded carrier /
  stale-base checkout class;
- audit events on `RELEASE-2026-12-01-001` (divergence) and
  `RELEASE-2026-11-14-004` (disk: 97% / 58G → 94% / 116G, scratch 88G → 39G).

A single carrier is deliberate: `RELEASE-2026-12-10-001` tracks this lane's
carrier churn, and each push re-triggers the full suite. The row's
`evidence_commit` pointer is left for the next fire to bind (a carrier cannot
name itself). **Neither the artifact, the row refresh, the new row, nor either
audit event is on `origin/main`**: they exist only at that commit, on branch
`releng-carrier-20261211-0804`, until the red-CI gate admits a push or an
owner authorizes an override. The next fire must re-derive them, not assume
they landed.

## What this pass did not do

No tag, no tag push, no Release object, no version or CHANGELOG edit, no
package build, no service restart or deploy, no shared-checkout mutation or
fast-forward, no worker dispatched (WAVE_BUDGET 2 unused), no push of the
stranded local branch (preserved as found), no override of the red-CI push
gate (`ALLOW_RED_PUSH` / `CI_GATE_BYPASS` left unset — this push is not the
red fix), and no development work of any kind. This lane verifies; the repairs
above are removals of false evidence, not product changes.
