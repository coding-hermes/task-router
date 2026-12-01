### fire 12 addendum — fresh install actually executed on bunker-las-03

The fire-12 entry above was committed while the fresh-install battery was still
launching, so its "covered by inheritance" paragraph is superseded by this
addendum (the earlier entry is left unedited). The lane prompt requires the
install leg this delivery; the harness default `bunker-mvp` is UNREACHABLE, so
the documented alternate was probed and used — this is not a SKIPPED leg.

`BUNKER_QA_SERVER=bunker-las-03` (bunkerd=active, docker=yes, act=yes,
uidmap=yes), clean `git clone --no-hardlinks` of the canonical repo at
`76c21064`, `TARGET-BINDING verdict=bound`, agent `23b11337`. Cells:
`fresh-install OK` (duckdb-2.0.1, pyyaml-6.0.4, task-router-0.3.0; artifact
`/home/bunker-23b11337/tools/venv/bin/router`); `lint N/A`; `docker_build` /
`compose_config N/A`; `tests FAIL rc=1` — **1 failed, 2591 passed, 17 skipped
in 2289.06 s**. That single failure is harness evidence, not product:
`tests/test_tr168_model_uniqueness.py:761` runs
`git show 1fcd9aa:data/tables/models.jsonl` from the synced tree, which exits
128 because the QA sync strips `.git` (exactly the defect owned by
`QA-TASKROUTER-7`, status blocked, blocked_on=other-repo; the commit exists in
the clean clone and in canonical HEAD). No row re-filed.

The installed executable was exercised before teardown: `router --version` is
not a command (undocumented, recorded as a usability note only), while
`router spawn P6_DEFAULT --format json --quiet` resolved
`xkiro/openai/gpt-6-luna` from `data/tables` with `fallback_used=true` and the
expected warnings. That xkiro head on the COMMITTED tree corroborates
`TR-1000976681059311` (the DROPPED owner ruling is still unstaged); no duplicate
row. The `act` local-CI cell was still running a second pytest when the agent
was destroyed, so it is **UNVERIFIED**, not passed.

Teardown: `bunker destroy --server bunker-las-03 23b11337 --force` →
"Agent 23b11337 destroyed"; a fresh `bunker list` reads "No agents found" and
the local SSH key is gone. Raw cells:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire12/install-bunker.jsonl`
(15 rows) and `install-leg.txt`.
