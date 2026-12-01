# Ops re-verification — RELEASE-2026-11-14-004 (fire 2 of tick task-router-ops-2026-12-01-16-58-42)

Date: 2026-12-01T18:00Z–18:10Z (host local -05). Lane: task-router-ops. Read-only probes except the
documented prune routine invocation the row's own acceptance criterion requires. No service restarted.

## Re-entry state

- Published tip at fire 1: b9703db028a0fa3e18f2d7fae0a234d773f10497; tip re-fetched this fire:
  `git -C ~/task-router rev-parse origin/main` = b9703db028a0fa3e18f2d7fae0a234d773f10497 (unmoved).
- The slug `task-router-ops-2026-12-01-16-58-42` is published in the row's foreman_note at that tip
  (tasks.jsonl line 526 of `git show origin/main:.coding-hermes/board/tasks.jsonl`). Events count for
  the slug in origin/main's events.jsonl = 0 (note-only publication). This fire is verification-only:
  no second event, no duplicate row.

## Finding: fire 1's prune-arm grade was FALSE at publication time

Fire 1 (2026-12-01T17:19-17:35Z) published "PRUNE ARM — CANNOT BE MADE TO WORK ... still dead".
The canonical prune log shows passes deleting entries continuously, including a pass ~5h BEFORE
fire 1's probes:

    ~/.hermes/logs/scratch-prune.log (local timestamps, -05):
    2026-12-01 07:15:16,436 scratch prune: removed '~/.hermes/cache/scratch/fire4-msg.txt' (453 bytes)
    ... 60+ removals in that pass, incl. 517,846,546 / 229,956,052 / 150,766,546-byte entries
    (passes with deletions resume 2026-11-16 13:48:38 after the 2026-11-15 gap fire 2-of-old-slug measured)
    `grep -c failed` over the log = 16, all 16 are filenames containing the word "failed" — zero
    pass-failure lines. `grep -c process-check-failed` = 0.

Root cause of the earlier dead passes was FIXED IN RUNTIME CODE, not by installing psutil into the
bundled toolchain. Current source:

- `~/.hermes/installs/b0e47ae07995f891/environments/4d5838d51232471d8bccf1b65ced94cc/workspace/hermes_constants_scratch_detach.py`
  lines 20-24, 34-39: the child is still launched with `sys.executable -I` BUT it receives the
  LAUNCHER's `sys.path` and applies `sys.path[:] = sys.argv[3:]`, so it imports from "repo root,
  PM/venv site-packages".
- The launcher's runtime venv supplies psutil:
  `~/.hermes/installs/b0e47ae07995f891/environments/c560b7e5dfd04ffdbd618f993b7c84dc/venv/lib/python3.14/site-packages/psutil-7.2.2.dist-info`
  present (venv list quoted in this fire's transcript).
- The bundle's OWN site-packages is still bare —
  `ls ~/.hermes/tools/python-3.14.9*/lib/python3.14/site-packages` = README.txt, pip, pip-26.2.2.dist-info.
  That surface is what fires 11-15 and 2026-12-01-fire1 probed with `grep -c psutil` = 0; after the fix
  it is the WRONG surface and its absence proves nothing about the pass.

Note the pass-abort path is still what a missing psutil WOULD cause (hermes_constants_scratch.py:456-461
"process check failed (...), nothing deleted this pass") — the fix simply guarantees psutil is on the
child's effective path.

## Synthetic 24h-idle demonstration (row acceptance arm 3)

Before state (`stat`):

    2026-11-28 12:59:28.310489515 -0500 0 /home/kara/.hermes/cache/scratch/prune-demo-tr-ops-20261201T1758Z

Command (runtime-venv python, documented routine; SCRATCH_MAX_IDLE_HOURS = 24 at hermes_constants.py:889,
prune_scratch_dir at :1117):

    ~/.hermes/installs/b0e47ae07995f891/environments/c560b7e5dfd04ffdbd618f993b7c84dc/venv/bin/python \
      ~/.hermes/cache/scratch/prune-demo-tr-ops-20261201T1758Z-runner.py

Output:

    demo_before_exists=True
    removed_count=114
    demo_after_exists=False

Log witness written by the same documented routine into the canonical log:

    ~/.hermes/logs/scratch-prune.log:25831
    2026-12-01 13:06:40,416 scratch prune: removed '~/.hermes/cache/scratch/prune-demo-tr-ops-20261201T1758Z' (0 bytes)

The same pass reclaimed 114 idle entries (stuck root-owned entries are skip-tracked by
hermes_constants_scratch_stuck and were kept — `hermes doctor` lists each one it skips). Scratch tree
reads ~18G afterwards (`du -xhd0`, with the known unreadable root-owned pgdata excluded), top-level
entries 1860 before the pass.

## Disk arm (arm 1) — holds

`df -h /` now = `/dev/nvme0n1p2 1.8T 1.5T 283G 84% /` (fire 1: 263G/85% → 235G/87%; baseline 58G/97%).
Above the ~100G re-measure trigger fire 1 set; the +30G arm remains settled.

## data/state arm (arm 2) — unchanged, owner-gated

`du -sh ~/task-router/data/state` reads 1.8G (fire 1 measurement; the 130G literal in the row's
acceptance is superseded by measured reality or unsatisfiable as written).
TR-1000976681059259 re-read at the frozen published tip: status pending, P1, updated_at
2026-11-13T20:14:57Z — no owner go-ahead, no backup pruner landed; nothing landed to cite.
The row's only remaining blocker is the owner ruling on the 130G literal (supersede vs retire).

## Cross-project note (no write here)

SCHED-GAP-17013 on the coding-hermes-scheduler board is still published
(`git -C ~/coding-hermes-scheduler/coding-herms-scheduler show origin/main:.coding-hermes/board/tasks.jsonl | grep -c SCHED-GAP-17013` = 1),
but its premise ("every prune pass aborts" / "the 24h idle scratch prune never runs") is REFUTED by
this evidence: passes delete entries and the synthetic demonstration is MET. That board belongs to
another project and this lane does not push it — the scheduler lane should re-measure and
close/retract the row against this artifact.
