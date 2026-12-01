# Dogfood fire 13 — tick task-router-dogfood-2026-12-01-03-03-09, delivered 2026-12-01 08:28:42

Arms walked this fire (fire 13; 16 turn_context deliveries of this tick counted, timestamp 2026-12-01 08:28:42,664):

1. Fresh-install/test surface at HEAD 479a29de (product content = 7ea10444) — answers the
   clause fire-12 addendum 2 left UNVERIFIED (battery graded 76c21064, pre-7ea10444).
   - Fresh `git archive HEAD` tree at scratch /home/kara/.hermes/cache/scratch/dogfood-f13
   - `uv venv .venv` (CPython 3.14.5) + `UV_LINK_MODE=copy uv pip install -e '.[dev]'`
     -> task-router==0.3.0 installs clean (pyproject unchanged by 7ea10444).
   - The 7 test files changed by 7ea10444: 1 failed, 123 passed in 87.6s.
     Failure = tests/test_tr168_model_uniqueness.py::test_only_the_five_twin_lines_were_removed_and_survivors_edited,
     CalledProcessError `git show 1fcd9aa:data/tables/models.jsonl` exit 128 in the archive tree.
   - Same test file in a FULL-HISTORY clone: 11/11 passed in 101.2s -> assertion logic sound;
     only the archive transport breaks it. NOT a product defect; corroborates QA-TASKROUTER-7
     (audit event 1794115000000000172 appended to that row).
   - Real use: `router seed` on scratch TASK_ROUTER_HOME -> registry.json 10.6 MB, 918/918
     ratings servable, honest DECLARED UNMEASURED block for math tiers 0..5.
   - Real use: `router spawn P1_CODING --format json` -> resolved_as=profile, profile=P1_CODING,
     head=deepseek-flash, 21-hop chain, rc 0.
   - Perf: warm resolve 0.30s wall / 60.6 MB maxrss; cold bare-home bootstrap 0.37s / 77.4 MB;
     second run 0.34s / 77.2 MB. Nothing a user notices -> no PERF row (deliberate).

2. Rows/events filed by this fire:
   - TR-1000976681059316 (new; filed at P5, later canonically re-prioritized to P3 by the
     PM lane in sibling commits b6ada984/1af64f9e which also rewrote the acceptance arms
     into runnable commands): '--profile X --prompt y' silently drops the profile;
     the --profile-req analogue warns. Owner of the designed demotion: TR-1000518706784133.
   - Audit event 1794115000000000172 on QA-TASKROUTER-7 (corroboration, no sibling).

3. Board baseline: validate rc=1 with 465 [error] lines, ALL pre-existing (legacy 'superseded'
   statuses, one legacy event-id ordering at events.jsonl:213); none name this fire's row.

4. Explicitly unowned observations (NOT filed, deliberately):
   - argparse usage error of a fail-open subcommand: `router spawn --task x` (unknown flag)
     exits 0 with the 'fail-open (coerced to 0)' line. VERIFIED DELIBERATE: cli.py:271
     USAGE_ERROR_PROPAGATES excludes spawn by design (TR-058 AC2 pins `router spawn --bogus`
     at 0; AGENTS.md documents the absolute spawn fail-open contract).
   - TR-059's positional auto-resolve (bare profile name) works as designed.

Data home used: TASK_ROUTER_HOME scratch only; real ~/.local/share/task-router untouched.
Repo working tree: pre-probe clean at 479a29de (== origin/main); scratch tree outside repo.
