## 2026-12-01 — 03-03-09 label fire 11: records-only provenance at HEAD 0f6c151e

Tick `task-router-dogfood-2026-12-01-03-03-09`, **thirteenth delivery** of the
label (log ordinal fire 11). Census re-derived from `agent.turn_context`
lines with `history=0` across `agent.log` + rotated members: 13 unique
dispatch stamps, matching fire 10's twelve plus exactly one new stamp,
`2026-12-01 05:39:08,658` = this fire. (One same-session stamp at
`02:29:43` with `history=470` is fire 4's own later turn, not a dispatch.)
All 13 stamps are the one gateway session `9b09a2e3-…`, so there is no
foreign concurrent owner. Delivery→entry map: stamps 1–12 are covered by the
label's committed entries (fire 2 `956edaba`, re-fire 4 `7618af97`, fire 5
`a2ffea43`, fire 6 `cc945387`, fire 7 `269a2eb4`, fire 8 `2b6ffba3`, fire 9
`ec005923`, fire 10 `0f6c151e`); stamp 13 is this entry. No undocumented
dispatch. Full capture:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire11/delivery-census.txt`.

**Attribution of the tip.** Since fire 10's tested tip `3e1cd3e9`, one
commit landed: `0f6c151e` (fire 10's own records close, log + evidence paths
only). It is already pushed: `HEAD == origin/main == 0f6c151e`,
`rev-list --left-right --count HEAD...origin/main` = `0 0`.

**Tested tree / parity at this close:** as above. Board census at the tip
(working tree byte-matches the blob): `tasks.jsonl` 618 rows / 618 distinct
ids / 0 duplicate ids / 186 pending; `events.jsonl` 1225 rows.
`boardctl validate` intentionally not re-run (no row appended; the standing
legacy event-ordinal baseline does not name this label and is never "fixed"
green). **Rows filed by this fire: 0**; no row status changed.

**Product surface unchanged.** `git diff --name-only 71608737..HEAD --
task_router scripts tests data README.md pyproject.toml Makefile` is EMPTY
(0 product-allowlist commits). The run-50 battery at `71608737`
(`fresh-install OK` duckdb-2.0.1/pyyaml-6.0.4/task-router-0.3.0; tests
`1 failed` [owned by `QA-TASKROUTER-14`], `958 passed`, `10 skipped`) stays
authoritative: install leg covered, not silent — no battery relaunched, no
SKIPPED-install-bunker row due.

**AC pins re-derived live at `0f6c151e` (never inherited).**
`PERF-5` — `scripts/router_server.py:6128` still `timeout_s=10,`;
`router_classify.py:312/319` still the 60 s env defaults; README still zero
`ROUTER_CLASSIFIER_TIMEOUT_S` and zero `agent-class`; zero `PERF-5` hits
in source. `TR-1000976681059314` — README:339 still "live-tested
2026-09-21", zero `agent-class`. `TR-1000976681059311` — the COMMITTED tree
still carries `xkiro plan "$200 coding", archive=false, valid_to=null`; the
owner's 2026-11-30 DROPPED ruling lives only in the unstaged working-tree
copy. `TR-1000976681059315` — `xkiro-2` still archived at
`valid_to=2026-11-16`; this fire's own reading over
`data/tables/models.jsonl` (predicate `archive=false AND disabled!=true AND
valid_to null/empty/future` scoped `provider==xkiro`) finds **27** unretired
xkiro child model rows — a different-source count from fire 10's "seven",
which came from `data/catalogs/commandcode.json`; both support the row's own
claim (unretired xkiro children exist), the two figures are two source
files, not a contradiction. `QA-TASKROUTER-14` —
`tests/test_metrics_endpoint.py:350` anchor unchanged.
`TASKROUTER-DOGFOOD-1` — `scripts/router_ask.py:586` still constructs
`RecallCache(ttl_s=ttl_s)` with ttl defaulting to 900 s; the ask-config's
`recall_ttl_s` is still parsed at `:135-143` and never threaded into the
cache; `docs/configuration.md:74` still documents the 900 s default.
All listed owner rows remain `pending`; `TR-266`/`TR-1000242751831738` still
`blocked`; `TR-117`/`INT-CI-20` still `pending`. Commands/outputs:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire11/ac-pins.txt`.

**Working tree.** ELEVEN owner-data paths stay modified and UNSTAGED
(`data/lifecycle.jsonl`, `data/state/seed_cache/manifest.json`,
`data/tables/{benchmarks,model_aliases,model_catalog,model_notes,model_perf,
model_tier,models,probe_gaps,providers}.jsonl`) — grew from fire 10's six
recorded paths; this fire never staged, reverted or committed them.

**Performance.** Nothing re-measured — the product tree is byte-identical to
run 51's numbers (`router_jev.py --text` 367.0 ms mean / cold import 37.8 ms
/ cache hit 32.7 ms); no number a user could feel, no PERF row. `PERF-5`
stays the only perf work owed.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire11`
(record `45d4382b-adb4-4ff0-8993-eb0ff6b055f6`, partition
`event/2026-12/`), verified by exact-key recall AND on-disk grep BEFORE this
entry (key count 1, record-id count 1 in
`~/duckbrain/namespaces/task-router/event/2026-12/current.jsonl`).

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product
rows.** No code, board-row status, visibility, permission or credential
change. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire11/`
(`summary.txt`, `delivery-census.txt`, `product-delta.txt`, `ac-pins.txt`,
`ac-pins.sh`) and this entry.
