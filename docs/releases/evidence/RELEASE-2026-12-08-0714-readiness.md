# task-router Release Readiness Sweep — 2026-12-08 (pass-01, tick task-router-releng-2026-12-08-07-13-57)

Measured by tick task-router-releng-2026-12-08-07-13-57. Releng verification lane — VERIFY, do not develop.

## Decision

NO CUT — standing posture unchanged: first-publication owner-gated, silence = UNCUT (authoritative corrections in the
rolling row RELEASE-2026-10-22-001 note history: 2026-11-15 aa12c4b2 and 2026-12-01 restatement supersede the
superseded 11-26/11-29 silence-default and BREW annotations; no owner statement naming task-router v0.3.0 + baseline
has ever been recorded; agent-authored board text is not consent). All MECHANICAL gates GREEN at the current tip —
the only blockers remain (1) explicit owner authorization for first publication v0.3.0 and (2) the candidate-bound
GitReins verdict gap (carried, RELEASE-2026-11-14-002).

## Tip movement and product delta

- Prior candidate (12-07 pass-01): b34fe247e334e09d3ace8ff3c455e58c39cd6b73 (origin/main tip at that measurement).
- Current tip 5ce4710b0f767a552f4096ded5a8aaa8415a5863; local main == origin/main == remote refs/heads/main (fetched at tick start; 0/0).
- `git diff --name-only b34fe247e334..5ce4710b0f76` = 6 paths, ALL bookkeeping: .coding-hermes/board/{events,tasks}.jsonl,
  .coding-hermes/evidence/OPS-WORKTREE-CENSUS-*, docs/releases/evidence/RELEASE-2026-12-07-1542-readiness.md.
  Product paths changed: ZERO → unchanged product tree since the 12-07 candidate; b34fe247 is an ancestor of 5ce4710b.
- Census and bump rule CARRY from 12-07 pass-01 without re-counting: 2031 non-merge commits f04ac474..b34fe247,
  breaking 0/0, bump_rule minor → standing proposal v0.3.0 matches the promoted version surface.

## Gate table (all re-proven live this pass unless marked CARRY)

| Gate | Result | Receipt |
|---|---|---|
| Product delta vs candidate | ZERO product paths, bookkeeping-only tip advance | diff b34fe247e334..5ce4710b0f76: 6 bookkeeping paths |
| Version pins | AGREE | pyproject=0.3.0, task_router/__init__.py __version__=0.3.0, CHANGELOG newest heading [0.3.0] (2026-11-22 promotion holds) |
| Driver preflight | CHECK PASSED, nothing written | .venv/bin/python scripts/release_driver.py check --tag v0.3.0 --base 5ce4710b0f76 → 5 ok lines + 'CHECK PASSED: v0.3.0 is cuttable' |
| Exact-SHA CI (tip) | GREEN | run 47998579604 'ci' success at 5ce4710b0f76 (2026-12-08T05:59:52Z); also 47838456178 success at b34fe247e334 |
| CI history | last 8 runs all success across tips b34fe247..5ce4710b | gh run list -R coding-hermes/task-router --limit 8 |
| Tags | 0 local, 0 remote | local tag list empty; git ls-remote --tags origin → only refs/heads/main |
| GitHub Releases | 0 | gh release list -R coding-hermes/task-router (empty) |
| GitReins verdict binding | GAP open (CARRY) | git grep -c b34fe247e334 refs/gitreins/history → no hits; no verdict binds the candidate tree (partial credit carried: QA battery qa-20261207T140508Z binds d40a4de621d3 — ancestor, zero product-path delta b34fe247..5ce4710b) |
| Live service posture | IMPROVED (regression cleared) | 2026-12-07 pass-01 read :9092/:9391/:9093 all refused, no router_server; this pass: router_server python3 pid 1685976 LISTEN 127.0.0.1:9391 (the 12-07 TR-417 recovery restart), HTTP-answering (404 on /healthz = live listener), 127.0.0.1:9093 python3 pid 2166934 → HTTP 200, :9092 socat forward (pid 4104334) listening |

## Release tooling inventory (Bane doctrine: projects ship release script + docs)

Repository-owned path is CITED and USED as verify-only gate probe: scripts/release_driver.py (check/build/cut verbs,
fail-closed preflight), Makefile targets release-check/release-build/release-dry-run, docs/releases/release-readiness.md
(the release runbook). The cut path on authorization runs the driver's own owner-gated publish path — not an ad-hoc
`gh release create` fallback. Publish steps on the documented path (recorded from repository tooling, run only on
authorization): tag v0.3.0, push the ref, `gh release create v0.3.0 --verify-tag` with driver-built wheels/sdist + SHA256SUMS
and the CHANGELOG [0.3.0] section as notes.

## New observations this pass (findings, not new rows)

1. DELIVERY GAP: five releng fires minted DuckBrain ledger keys after the 12-07 15:42 pass-01 —
   ticks 2026-12-07-19-53-55, -20-15-57, -21-06-43, -22-24-17, and 2026-12-08-02-19-46 (all pass-01 shapes) —
   but committed no evidence artifact to origin/main (last artifact commit remains 39d90d30), appended no
   events.jsonl entry (grep 2026-12-07-19-53-55 → 0), and did not update the rolling row (updated_at still
   2026-12-07T15:55:06Z). Five consecutive fires with no delivered carrier is a lane hygiene defect; this artifact
   closes that streak for its own tick.
2. RELEASE-2026-12-01-001 (shared-checkout divergence) premise is RESOLVED but the row is still pending:
   local main == origin/main at 5ce4710b (push is fast-forward again); the row's seven pushless commits
   (e1862d66e38d + 9a08a26a/9e079b61/5f5cd21a/f1204abc/1af64f9e/b6ada984) exist in git objects but are
   contained by NO branch (git branch --contains e1862d66e38d → empty), i.e. the rebase/cherry-pick reconcile
   discarded them. Audit event appended on the row with a stale-close recommendation for its owner; status left
   to that owner. Not double-filed as a new row.
3. Live posture regression reported last pass is gone; no new posture defect measured.

## Mutations-in-order (this pass)

evidence artifact committed in detached worktree at 5ce4710b (this file) → pushed → shared checkout restored/ff →
board carrier (rolling-row note append + RELEASE-2026-12-01-001 audit event) → DuckBrain ledger key
task-router ns, domain event, key /releng/ticks/task-router-releng-2026-12-08-07-13-57/pass-01 → delivery report.
Ledger lineage: family keys per-tick pass-01 shapes; newest prior key
/releng/ticks/task-router-releng-2026-12-08-02-19-46/pass-01 (that fire minted NO delivered carrier, see observation 1).
