# Task-router release readiness — 2026-12-09 13:12 tick

Measured 2026-12-09 13:12–13:19 UTC by tick `task-router-releng-2026-12-09-13-12-26`.
Verify-only lane: **NO CUT**. No tag, no Release, no version edit, no service mutation, no worker dispatch this fire.

## Decision

**NO CUT — three independent blockers; release driver preflight PASSED at the candidate.**

1. **Exact-tip CI not terminal.** Origin tip `53ec7651` run `48309054124` is `in_progress` (started 2026-12-09T13:08:47Z). Four of the last five tip-adjacent runs are in_progress; one (2cacd8f4) is failure. No cut binds to an unfinished run. Last green is `83f4da0e` run `48301380713` (success) — 4 commits behind the candidate. Candidate `-dirty`-free but not green at HEAD.
2. **No candidate-bound GitReins verdict.** 2127 local history entries; newest verdict `7caab936` grades commit `d02ce021`, not the candidate `53ec7651`. Search for candidate SHA in `.gitreins/history` returns zero hits — binding absent. `RELEASE-2026-11-14-002` remains open.
3. **Owner authorization for first publication remains pending.** `RELEASE-2026-10-22-001` is `pending`, `deferred: true` until 2026-12-20. The quoted Bane blessing (2026-11-11) is generic and does not name version + baseline per the skill's first-publication rule. Classification: UNVERIFIED. This lane does not cut on generic blessing.

If these cleared, the cut would be **v0.3.0** (minor, pins already promoted).

## 1. Candidate, delta, and what carries

- Authority: `coding-hermes/task-router`, `origin/main` = `53ec76513efbb484986cb9a50a01849c332a19f5` (fetched live; local checkout `9c72a852` is 1 ahead / 19 behind — not used for measurement).
- Prior certified green: `83f4da0e0d44e15bae5c8ab8c3a2e41a3ecccd7f` (run 48301380713 success). Product-path delta between that green tip and current candidate: `git diff --name-only 83f4da0e origin/main -- . ':!.coding-hermes' ':!docs/releases' ':!reports'` → 0 product paths (only `docs/releases/evidence` + `.coding-hermes/board` moved) — product tree byte-identical.
- Whole-history census carried: 2499 non-merge commits; prefix histogram top: board 429, chore(board) 234, data(registry) 122, feat(registry) 67, feat 30, fix 27. No `BREAKING CHANGE` footer or `!` subject in recent scope — minor stands, proposal `v0.3.0`.
- Version surface at candidate (live read): `pyproject.toml` 0.3.0 == `task_router/__init__.py` `__version__` 0.3.0 == newest `CHANGELOG.md` heading `[0.3.0]` — pins agree, CHANGELOG already promoted (empty `[Unreleased]` above).

## 2. Release tooling and driver preflight (fresh, at candidate)

Repository-owned tooling is the only publish path: `scripts/release_driver.py` (check / build / verify-checksums / cut), `Makefile` targets release-check / release-build / release-dry-run. No tag-triggered workflow — `.github/workflows/ci.yml` fires on push-to-main / pull_request / workflow_dispatch only.

Preflight from detached worktree at origin/main:

```
$ python3 scripts/release_driver.py check --tag v0.3.0 --base origin/main
ok: version pins agree (pyproject=0.3.0 __init__=0.3.0 CHANGELOG newest=[0.3.0] tag=v0.3.0)
ok: worktree clean
ok: local tag absent (v0.3.0)
ok: remote tag absent (v0.3.0 on origin; read-only ls-remote)
ok: base 53ec76513efb is an ancestor of origin/main (53ec76513efb)
CHECK PASSED: v0.3.0 is cuttable
EXIT=0
```

Build probe (system python, setuptools 78.1.1; repo .venv lacks setuptools — known):

```
$ /usr/bin/python3 scripts/release_driver.py build
BUILD OK: 2 artifacts + SHA256SUMS in dist/
  task_router-0.3.0.tar.gz  944K
  task_router-0.3.0-py3-none-any.whl  34K
  SHA256SUMS verified (recompute)
EXIT=0
```

Artifacts are exact-SHA builds (sdist + wheel + SHA256SUMS). No tag or Release created — dry-run path proven. Local checkout is dirty (M data/tables/*.jsonl) and diverged — runtime residue, not candidate state.

## 3. CI truth per SHA

`gh api repos/coding-hermes/task-router/commits/<sha>/check-runs` + `gh run list --commit <sha>`:

| SHA | subject | run id | status | conclusion |
|---|---|---|---|---|
| 53ec7651 | docs(releng): correct premature readiness claims | 48309054124 | in_progress | — |
| c1c3c9e5 | docs(releng): 12-09 12-58 sweep | 48308927543 | in_progress | — |
| 2cacd8f4 | docs(releng): correct premature claims | 48306387303 | completed | failure |
| 34b52e5d | docs(releng): 12-09 12-44 sweep | 48305883020 | in_progress | — |
| 83f4da0e | docs(releng): 12-09 12-14 sweep | 48301380713 | completed | success |

No SHA has a passing check-run at the candidate tip. Red at 2cacd8f4, green at 83f4da0 (ancestor, product-identical per §1). No cut binds to in_progress.

Tags/Releases: `git ls-remote --tags origin` → 0 tags; `gh release list --repo coding-hermes/task-router` → 0 releases.

## 4. Deployed binary and serving

- `:9092` /health: commit `cb40a823ea08`, loaded_source_sha `fa77b06ebd3566fd` == live_source_sha `fa77b06ebd3566fd` (source file matches disk), stale=true (commit-id drift only). Measured 2026-12-09T13:18:22Z.
- Serving is 33 commits behind origin tip per loaded_commit, but product-path delta between loaded source and disk is zero — flag-only stale, not materially stale.
- Eligibility: 205/213 lanes eligible (8 ineligible:unpriced). Coverage 0.074 < floor 0.5 (price-first) — expected.

No restart attempted (verify-only lane).

## 5. Board and blockers

13 pending RELEASE rows: RELEASE-2026-10-22-001 (auth, deferred to 2026-12-20), RELEASE-2026-11-07-001 (posture), RELEASE-2026-11-08-001 (serving stale, narrowed to flag-only), RELEASE-2026-11-14-001/002/003/004, RELEASE-2026-11-26-001, RELEASE-2026-12-01-001, RELEASE-2026-12-08-001/002, RELEASE-2026-12-09-001. No new RELEASE row filed — blockers already owned.

## 6. What was not measured

- Candidate-bound GitReins verdict requires 35-60min full-suite run — not produced inside a releng verify tick. Hosted CI run 48301380713 proves the suite passes on a product-identical tree, but exact-SHA binding is absent until a foreman grades 53ec7651.
- :9391 /health not re-probed this fire (carried as flag-only stale).

## 7. Next actions for a cut

1. Wait for run 48309054124 to complete — need `conclusion: success` at 53ec7651.
2. Foreman grades 53ec7651 with `gitreins judge` (full mode) — satisfies RELEASE-2026-11-14-002.
3. Owner posts explicit authorization naming `task-router v0.3.0 @ 53ec7651` (or lifts the defer) — satisfies RELEASE-2026-10-22-001.
4. Then `make release-dry-run TAG=v0.3.0 BASE=53ec7651` and `scripts/release_driver.py cut --execute --tag v0.3.0 --base 53ec7651` via the driver.

Evidence SHA: `53ec76513efbb484986cb9a50a01849c332a19f5`. No tag, no Release, no artifact published this fire.
