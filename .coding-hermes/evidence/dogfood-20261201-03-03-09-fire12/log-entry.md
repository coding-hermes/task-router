## 2026-12-01 — 03-03-09 label fire 12: records-only provenance at HEAD 645844ce

Tick `task-router-dogfood-2026-12-01-03-03-09`, **fourteenth delivery** of the
label (log ordinal fire 12). Census re-derived from `agent.turn_context` lines
with `history=0` across `agent.log` + rotated members: 14 unique dispatch
stamps, matching fire 11's thirteen plus exactly one new stamp,
`2026-12-01 05:57:36` = this fire. All 14 stamps are the one gateway session
`9b09a2e3-…`, so there is no foreign concurrent owner. Delivery→entry map:
stamps 1–13 are covered by the label's committed entries (fires 2–11,
including re-fire ordinals 4/6/7); stamp 14 is this entry. No undocumented
dispatch. Full capture:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire12/delivery-census.txt`.

**Attribution of the tip.** Since fire 11's tested tip `0f6c151e`, two commits
landed: `77bead3d` (fire 11's records close, log + evidence paths only) and
`645844ce` (the PM lane's board-only "gate 5 harness-blocked QA rows with
12-01 live probes; clear QA-8 resolved premise", `.coding-hermes/board/tasks.jsonl`
alone, six rows changed). Neither is this fire's work. Both are PUSHED:
`git rev-parse HEAD == origin/main == 645844ce`,
`rev-list --left-right --count HEAD...origin/main` = `0 0`.

**Tested tree / parity at this close:** as above. Board census at the tip:
`tasks.jsonl` 618 rows / 618 distinct ids / 0 duplicate ids / 181 pending
(fire 11 read 186 pending; the difference is exactly the five QA rows
pending→blocked in `645844ce`); `events.jsonl` 1225 rows. `boardctl validate`
intentionally not re-run (no row appended; the standing legacy event-ordinal
baseline does not name this label and is never "fixed" green). **Rows filed by
this fire: 0**; no row status changed.

**Product surface unchanged.** `git diff --name-only 71608737..HEAD --
task_router scripts tests data README.md pyproject.toml Makefile` is EMPTY
(`product-delta.txt`). The run-50 battery at `71608737` (`fresh-install OK`
duckdb-2.0.1/pyyaml-6.0.4/task-router-0.3.0; tests `1 failed` [owned by
`QA-TASKROUTER-14`], `958 passed`, `10 skipped`) stays authoritative: install
leg covered, not silent — no battery relaunched, no SKIPPED-install-bunker row
due.

**AC pins re-derived live at `645844ce` (never inherited).**
`PERF-5` — `scripts/router_server.py:6128` still `timeout_s=10,`;
`router_classify.py:312/319` still the 60 s env defaults; README still zero
`ROUTER_CLASSIFIER_TIMEOUT_S` and zero `agent-class`; zero `PERF-5` hits in
CODE (the only hits are run-50 dogfood records in `docs/dogfood/`).
`TR-1000976681059314` — `README.md:339` still "live-tested 2026-09-21".
`TR-1000976681059311` — the COMMITTED tree still carries `xkiro plan
"$200 coding", archive=false, valid_to=null`; the owner's 2026-11-30 DROPPED
ruling lives only in the unstaged working-tree copy.
`TR-1000976681059315` — `xkiro-2` is still archived (`valid_to=2026-11-16`);
under the resolver predicate the committed tree carries **27** unretired
`xkiro` child model rows and **4** unretired `xkiro-2` child rows
(`openai/gpt-6.2-astra`, `openai/gpt-6.2-sol`, `z-ai/glm-5.3-flashx`,
`z-ai/glm-5.3-flashx-legal`). The unstaged owner sweep (same predicate, working
tree) takes both counts to 0, but none of it is committed, so the committed
tree still supports the row. `QA-TASKROUTER-14` —
`tests/test_metrics_endpoint.py:350` anchor unchanged.
`TASKROUTER-DOGFOOD-1` — `scripts/router_ask.py:586` still constructs
`RecallCache(ttl_s=ttl_s)` with ttl defaulting to 900 s; the ask-config's
`recall_ttl_s` is still parsed at `:135-143` and never threaded into the
cache; `docs/configuration.md:74` still documents the 900 s default. All
listed owner rows remain `pending` except `TR-266`/`TR-1000242751831738`
(`blocked`). Commands/outputs:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire12/ac-pins.txt`.

**Performance (remeasurement only, no new row).** A fresh `git archive HEAD`
extraction (new run-unique scratch tree), `ROUTER_CACHE=0`, repo
`.venv/bin/python scripts/router_seed.py`, measured **56.40 s / 35.39 s /
51.74 s** wall (`MAXRSS≈225 MB`, rc=0 each) at load1 20–27 on 16 cores; each
run printed `SATISFIABILITY OK: all 918 rating(s)` and wrote a 10,570.1 KB
registry. This is the same cold-seed mechanism as pending **PERF-3**
(93.7–96.8 s at loadavg 48/16c vs 0.79 s cache-warm), so it is recorded as a
lower-load audit sample and NOT filed as a duplicate. Two failed setup attempts
are classified as harness evidence, not product failures: system `python3`
lacks duckdb (the documented `make seed` uses the venv), and one validate arm
paired a real registry with a scratch data root (spurious 987 s stale); the
corrected real-tree arm passed at 0.13 s, and its future-touched arm passed via
the freshness content tiebreak at 0.29 s. Numbers:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire12/perf-seed.txt`.

**Working tree / sibling state.** ELEVEN owner-data paths stay modified and
UNSTAGED (`data/lifecycle.jsonl`, `data/state/seed_cache/manifest.json`,
`data/tables/{benchmarks,model_aliases,model_catalog,model_notes,model_perf,
model_tier,models,probe_gaps,providers}.jsonl`) — this fire never staged,
reverted or committed them. A `.gitreins/tasks.yaml` UU conflict appeared at
06:40 while three live `gitreins judge` processes were running in the shared
tree (no MERGE_HEAD/REBASE_HEAD/CHERRY_PICK_HEAD); it is in-flight sibling
state, not this fire's, and is left untouched. No product path is affected.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire12`
(record `92654b5f-017a-4552-ba63-1a23c1d8785f`, partition `event/2026-12/`),
verified by exact-key recall AND on-disk grep BEFORE this entry (key count 1,
record-id count 1 in
`~/duckbrain/namespaces/task-router/event/2026-12/current.jsonl`).

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product
rows.** No code, board-row status, visibility, permission or credential
change. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire12/` (`summary.txt`,
`delivery-census.txt`, `product-delta.txt`, `ac-pins.txt`, `perf-seed.txt`) and
this entry.
