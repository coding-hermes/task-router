# Task-router dogfood log

| date | verdict | promise | top findings | install_seconds | time-to-first-success | notes |
|---|---|---|---|---|---|---|
| 2026-09-12 | SHIPPABLE | A user resolves a task to a price-ordered, gate-filtered model chain via `pip install -e .` + `router spawn --format json`, state under a configurable data home, fail-open runtime | 1) ROUTER-MISS telemetry ~1004 lines/resolve, 724 tier=None — TR-039 "down to 0" does not reproduce (TR-043). 2) 7 subcommands ignore the data home; server/CLI heads disagreed (TR-044). 3) Quickstart `router seed` fails without undocumented duckdb; ROUTING_NS not exported → scratch seed stomps live DuckBrain ns (TR-045) | 3 (control) / 5 (bunker fresh install, Python 3.13, no toolchains) | ~4 min (clone→install→first resolve; seed adds 6s once duckdb installed) | bunker=las-bunker-03 agent=b6b57895 smoke=ok; circuit loop E2E PASS; API 403/15 paths ok; web 200; 290 tests green 220s; foreman NOT woken (cooldown 21600 already active, board has live work) |
| 2026-09-16 | SHIPPABLE | Same promise, now with MCP bridge + web UI + xKiro plan-tier economics on 115 lanes | 1) ROUTER-MISS flood improved to 760 lines/479 tier=None but far from 0 (TR-055). 2) status vs spawn read different registries from the same cwd — live TR-044 repro (TR-056); seeded data-home install FAILS router validate on a fresh box (TR-057, bunker-caught). 3) wrapper coerces argparse exits to 0 for ALL subcommands incl. validate (TR-058); bare profile id dead-ends without --profile hint (TR-059) | 5 (bunker agent fde15ade, Python 3.13; +14 duckdb +8 seed ≈ 27s to first real resolve) | ~5s control host (status+resolve); ~27s fresh box | bunker=las-bunker-03 agent=fde15ade smoke=ok (spawn 18-hop chain, head==production; validate [FAIL] = TR-057); MCP 15 tools E2E via tools/call; circuit+ledger loops PASS on synthetic pairs; web /api/preview == CLI == REST == MCP head; 321 tests green 321s; correction: seed-without-duckdb DOES exit 1 (09-12 pipe-masked reading); foreman NOT woken (fleet 6h law; foreman actively committing mid-run) |
| 2026-09-20 | PROMISING-BUT-ROUGH | Same promise (deterministic chain + gates + TR-067 zero-effort proxy) | 1) TR-081 P1 proxy ladder: max_hops=2 -> ONE attempt at hop 4 ($1.52/M) while hop 1 ($0.082/M) was never tried; ladder reads as a complete walk. 2) TR-082 router seed && router validate exits 1 on a fresh clone/box (fallback_lanes 0s newer than registry.json) - twice reproduced. 3) TR-083 data-home does NOT scope state writers: router quota set wrote the LIVE ~/.hermes/model-router gate (cleared same minute, verified); TR-084 soft-gate doc's circuit invocation exits 2; TR-085 bunker-qa launch wrote no .meta and collect probed a 2-day-old agent id | 5 (bunker fresh install, Debian 13 / Python 3.13.5, no toolchains) / 2.5 control host | ~8s control host (clone->install->first 43-hop chain); seed +19s / ~15s on the fresh box | bunker=bunker-las-02 agent=f413fd0b smoke=ok (clone 4s, venv+install -e 5s, duckdb 5s, spawn/seed/validate/circuit/ledger run); VERIFIED FIXED live: TR-055 (0 ROUTER-MISS lines), TR-056, TR-058 ($? real), TR-059; TR-067 proxy end-to-end 200 (ROUTER-DOGFOOD-OK via glm-5.3); API 9 reads 200 / 404 unknown / 403 mutations; MCP 16 tools; web 200 + 403 on write; harness: bunker-qa.sh launch SIGTERMed at the tool cap, no .meta, collect hit stale agent e3d3cd28 (TR-085), agent destroyed by hand; foreman NOT woken (cooldown 21600 s, board has live TR-070/071-079 rows) |
| 2026-09-25 | SHIPPABLE | Same promise (deterministic chain + gates), probing the two untouched surfaces: versioned/tagged profiles + provider-mapping rename rules | 1) TR-131 P1: retagging to v2 shadows the v1 row's exact id, no pin syntax — README "pinned old versions still resolve by version" is unimplementable as documented. 2) TR-132 P1: provider_mappings rename rules are seed-report-only; a renamed external lane never routes (registry keeps the external id). 3) TR-133 P2: --profile near-miss hint never fires (project-slot only). Perf: spawn 76ms±25 warm / 91ms cold — no perf row warranted | 18 (bunker fresh install, Debian 13 / Python 3.13.5) | ~40s control (venv+install -e), install→first resolve 35s bunker | bunker=bunker-las-03 agent=f7dc60b9 smoke=ok (seed 11s, spawn/estimate/adhoc green); angle=new: profiles-versioning + mappings (runs 1-6 did CLI/graph, MCP/web/seed, proxy ladder); isolated TASK_ROUTER_HOME/ROUTING_NS/ROUTING_DATA_DIR scratch — zero live-state writes; foreman NOT woken (cooldown 21600, board has live TR-129/130) |
| 2026-10-01 | SHIPPABLE (drift watch) | Same promise (deterministic chain + gates); angle = deployment drift + live consumer path | 1) TR-255 P1: serving router_server.py 23 commits behind HEAD (TR-194 fix + TR-235 verdict not in process); /health stale:true honest but consumed by nothing. 2) TR-256 P1: 2 of 6 sync_runtime.sh copy-list files drifted on the LIVE side (fleet-cooldown-policy.py re-has the unbounded pagination TR-205 fixed; router_health.py lacks TR-235). 3) TR-257 P2: control-host ssh keys rejected on all bunker aliases — install leg ran via bunker CLI; infra follow-up needed | 3 (bunker-las-03 agent 95500c74, CLI-managed) | ~30s clone→first resolve (clone 5 + venv/pip 5 + seed 19); spawn 0.10-0.11s cold | bunker=bunker-las-03 agent=95500c74 smoke=ok (spawn P1_CODING exit 0 real chain; validate 14/14; clone HEAD 72206c5); agent destroyed+verified; report: docs/dogfood/2026-10-01-run31-deploy-drift-consumer.md; foreman NOT woken (fleet 6h cooldown law, board carries live audit rows) |
| 2026-10-13 | SHIPPABLE | Same promise (deterministic chain + gates); angle = the un-dogfooded surfaces: TR-298 automatic board task intake, TR-236 bus ingress, TR-223 credential-acceptance fix | 1) TR-319 P2: intake cold-start with only TASK_ROUTER_HOME set → 48/48 resolves with head None (spawn's gate plane defaults to live ~/.hermes/model-router, not the scratch home) — silently empty, looks like success. 2) TR-320 P2: ingress openai-compatible door 400s against multi-model real targets both with model:'router' (unhosted id) and model:'none' (server demands a field). 3) TR-321 P2: forward-door circuit breaker is per-process — repeated forwards never trip. TR-223 verified live: CREDENTIAL-BLOCKED openrouter:274 + reason, JSON credential_blocked_unranked, 0 openrouter lanes in --next-wave (54 lanes/9 providers) | 21.6 (spawn) + 39.5 (clone→seed→spawn inside bunker agent 299229b7 on bunker-mvp; status+seed+spawn+validate all rc=0, validate 14/14) | ~5s control (clone HEAD 93ef98f→venv→spawn real chain); ~40s fresh box | bunker=bunker-mvp agent=299229b7 destroyed+0 residue; intake idempotence verified (new=0 replay; fresh row → exactly 1 resolve); ingress refusal ladder 6/6 (unknown-endpoint, endpoint-incomplete, auth-unresolved, no-prompt, duplicate, unauthorized×2); push door → gateway → bus reply ok 3.9s; circuit 3-strikes verified under serve; spawn 161ms±15 warm / 150ms cold — no perf row; foreman NOT woken (cooldown law, dogfood lane is read-only on scheduler state) |

| 2026-10-13 (run 33, second same-day run) | PROMISING-BUT-ROUGH | Same promise; angle happened to repeat run 32's surfaces (lane prompt misseed → resolved target by lane NAME = task-router) — re-proof on fresh evidence, no duplicate rows filed | 1) TR-322 NEW P1: intake on a fresh box with no scorer credentials (no ROUTER_CLASSIFIER_BASE_URL / OR_JEV) resolves NOTHING — task text found, both scorers degrade, no profile to degrade to, spawn NO_INPUT, stderr empty (premise distinct from TR-319's gate-plane split). 2) TR-323 NEW P1: ingress forward fires a doomed no-model call on a resolver error instead of refusing per 'the doomed call is never fired'; also forward exits 1 on this failure vs 0 on all other ledgered failures. 3) TR-320 re-proved with a third arm (resolver-error → same observable as model:'none'); recorded as event, row untouched. CONFIG finding: task-router-dogfood's stored prompt is the warpfs prompt verbatim (shared with 5 sibling lanes) | 40 (bunker-mvp agent ded45cd3: install 5s + seed 28s + probes ~7s; validate 14/14; spawn 0.19s) | ~6 min control (clone→install→first webhook accept) | bunker=bunker-mvp agent=ded45cd3 destroyed+0 residue; intake idempotence + crash-claim recovery re-verified verbatim; ingress refusal ladder 5/5 named (unknown-endpoint, transport-error, endpoint-http-501/400, auth set); perf: forward 96.5ms±8.8 warm, intake drained-once 48.7ms±2.1 — nothing user-noticeable, no PERF row; foreman NOT woken (read-only lane, cooldown law) |

| 2026-10-16 (run 34) | SHIPPABLE | Same promise (deterministic chain + gates); angle = the 64-commit delta since run 33, none of it dogfooded: TR-277 runtime data cache + cache kill-switch fixes (d024cc1, bb71603, 3926d14), TR-212 quota remaining panel, TR-213 quota headroom ordering | 1) TR-324 P2: /api/ui/quota 404s on the :9093 web door — the quota panel (page + route) exists only on the :9092 server; :9093's embedded page still claims 'the command center, same page, no second UI'. 2) TR-326 P1 re-proof of QA-TR-FRESH-001 on unpatched HEAD c16714d: fresh-venv collection ERROR reproduces (module-level import duckdb); the fix sits UNCOMMITTED in the main tree's working files with .gitreins QA-TR-FRESH-001 in_progress — needs landing. 3) TR-325 re-proof of TR-277 live: rewrite->reload->read-your-write under a running server (reloads increment, 0 stale, 0 errors, stat-poll fallback), ROUTER_CACHE=0 kill-switch chain-identical, 30/30 cache+quota-panel tests green | 36 (bunker-mvp agent 69f28085: clone 2s + venv+install 9s + duckdb+seed+first resolve+validate ~25s; validate 14/14; spawn 0.25s) | ~25s fresh box (clone->seed->first real chain); ~7s control | bunker=bunker-mvp agent=69f28085 destroyed+0 residue after 90s recheck; perf: spawn 113.1ms±7.2 warm (n=20), ~137ms first-cold, quota panel 10.7ms±0.8, registry browse 9.7ms±0.5 — nothing user-noticeable, NO PERF row; live-state clean: 0 writes to ~/.hermes/model-router or ~/.local/share/task-router from this run (the 15:29 mtimes there are the fleet's own :9092 server + a sibling lane's guard run); foreman NOT woken (read-only lane, cooldown law) |

## 2026-10-16 (run 35) — TR-251 mechanical-completeness surface (first drive)

| date | verdict | promise | top findings | install_seconds | time-to-first-success | notes |
|---|---|---|---|---|---|---|
| 2026-10-16 (run 35) | PROMISING-BUT-ROUGH (surface-scoped) | Same project promise; angle = the ONE untouched surface: TR-251 boundary-gate toolkit that landed today (a0c7fc6+c16714d) after runs 32/33 | 1) TR-339 = 5 sub-findings: [01] resolve_run accepts ANY 8-12 digit id as CI run (fabricated 9-digit id passes full false-completion ladder — the exact sin TR-251 kills); [02] zero command.json across 223 real verdict runs (no store writer exists — CI replay step is first-blank then doomed); [03] replay refusal carries no skip-arg for honest unreplayable verdicts (pre-push=block-push, CI=fail-run); [04] gitreins verdict fe0601db says passed=false at d0db679, fixes landed after, TR-251 board row still pending (correct — the accepted proof is evidence-route-launched, no re-run/verdict recommitted); [05] outcome_probes check-all wired to NO boundary and all 122 probes carry the author placeholder | 20 (bunker-mvp agent 44c65b6f, all pip paths refused PEP668 until venv — README quickstart assumes venv per line 69; first resolve ~14s after venv fix) | ~per-op < 100ms (dirty state. board_commit_boundary_gate 80.8ms±22.2 warm; evidence_replay 79.7ms±31.4; hyperfine on real repo, no cgroup churn) | bunker=bunker-mvp agent=44c65b6f destroyed + keys removed; config finding re-verified: task-router-dogfood's stored prompt is STILL warpfs's verbatim (3rd confirmation: run 33 10-13, this run; sibling run 34 same day re-reviewed the lane prompt as its own angle and did not file a fix either); install leg + real-store probe + ladder re-proof all ran read-only; no source/code mutated; foreman NOT woken (self-paused + read-only lane law + cooldown); rows filed to task-router board: TR-339 (+RUN-35-TR251-INSTALL/CONFIG/HYGIENE); docs/dogfood/2026-10-16-run35-tr251-boundary-gates.md + skills/task-router-tr251-usage/SKILL.md committed |
  sibling run note: run 34 (same day, committed 200c67b) covered TR-277 cache + TR-212 quota plane real-use (TR-324/325/326) — NO surface overlap with this run 35 (TR-251 boundary gates); run number taken by the sibling, this entry renumbered 34->35 and its rows RUN-34-*->RUN-35-* per the collision recipe.

## 2026-10-19 (run 36) — TR-281 quality-artifact surface (first drive) — 🟡 PROMISING-BUT-ROUGH

| date | verdict | promise | top findings | install_seconds | time-to-first-success | notes |
|---|---|---|---|---|---|---|
| 2026-10-19 (run 36) | PROMISING-BUT-ROUGH (surface-scoped) | "one machine-readable quality artifact, one verb, one authority — gitreins, the board and the UI read the same numbers" (TR-281 AC3) | 1) TR-1000976681059241 P1: the row is closed but its CONSUMER half does not exist — zero non-test readers of data/state/quality-artifact.json (no gitreins GR-142/143 guard, no board script, no UI route, no CI step, no Makefile target); the producer works and is honest (null+reason for coverage/wiring), it is simply read by nobody. 2) TR-1000976681059242 P2: two producers of one metric name — artifact type_hint_pct 52.2556 (type_hint_score.py: scripts/ + top-level packages, 1596 fns) vs the ladder's own definition_cmd quality_score.py = 52.47 (returns only, scripts/ only), same tree 42e4e60, reproduced on the control host AND a fresh bunker box. 3) TR-1000976681059243 P3: the verb is undiscoverable — no README/docs/Makefile mention. Recurrence event 20261019235704: lane prompt still the warpfs brief verbatim (4th confirmation), target resolved by lane NAME. | documented path: clone 2s + venv install 10s + duckdb 2s (verbatim `pip install -e .` rc=1, PEP 668) | ~45s fresh box (clone->seed->first spawn); artifact verb 0.50s warm / 1s cold; spawn 0.14-0.15s warm | bunker=bunker-mvp agent=df-tr-1019b destroyed + 0 residue after 90s; perf 504.3ms±26.8 (n=20) artifact verb, 460.3ms±32.1 ladder verb, spawn 150ms — nothing user-noticeable, NO PERF row; no code/existing-row/scheduler mutation; docs/dogfood/2026-10-19-run36-quality-artifact-consumers.md + diagnostics.md run-36 section + skills/task-router-usage patch; foreman NOT woken (read-only lane) |


## 2026-10-19b (run 37, same tick 2026-10-19-23-43-04, second angle) — TR-340 circuit-class re-proof — 🟡 PROMISING-BUT-ROUGH

Run 36 (same tick, committed 387f0e8) drove the TR-281 quality-artifact surface. This second angle drives a
DIFFERENT surface: the load-bearing one under the fleet's worst open P0 — `TR-340`, "router-proxy records
gateway 503 NO-OPEN-HOP as an api_down failure on the attempted pair — self-poisoning breaker cascade"
(filed 2026-10-19T21:06Z, still pending). No code, no row and no scheduler state was touched; TR-340's row is
byte-untouched and the evidence is an event.

| date | verdict | promise | top findings | install_seconds | time-to-first-success | notes |
|---|---|---|---|---|---|---|
| 2026-10-19b (run 37) | PROMISING-BUT-ROUGH (re-proof + bisect) | "A gateway/router-generated failure must not become a provider outage" (TR-340's own contract, TR-182's comment: "A timeout is not a provider outage, so it must not be recorded as one") | 1) CLOSED HALF: the fake identity is genuinely closed — `record-failure none none "no open hop for this request"` now prints `SKIPPED none/none — not a lane (no-hop ledger row); no circuit event recorded`, rc=0, state file stays empty (server guards router_server.py:3592-3606 + `_NOT_A_LANE`). 2) LIVE HALF, sharper than the row states: `_circuit_class()` (router_server.py:3372-3390) is a SUBSTRING test whose fall-through is HARD `api_down` (30m pair open, provider-wide at 3), and the failed-hop call site (router_server.py:4222-4224) feeds it the upstream payload's own error text — so **10 of 14** realistic failure shapes land HARD, including the router's own text (`no open hop for this request`, `503 no open hop for this request`, `502 bad gateway`, `no-hops`, `unservable-rating`, `registry-missing`, empty string). Only 429-shaped → quota_window and timeout-shaped → overload get the soft pair-only cooldown. 3) Fix direction sharpened: the identity filter cannot stop the cascade; the router-generated shapes must classify as NON-PROVIDER (record nothing / soft class), else 22 pairs across 12 providers is reachable again through REAL pairs. | n/a — install premise inherited (below) | probe setup < 2 min; classification probe is instant | evidence event `20261019235706` on TR-340; installer leg explicitly inherited, see below; nothing slow enough for a PERF row (the probe is a pure-function call) |

**Discriminating probes (exact commands).**

```bash
# 1. the fake identity (the half the row names first)
ROUTER_STATE_DIR=/tmp/df-tr36b-home python3 scripts/router_circuit.py \
  record-failure none none "no open hop for this request"
#  -> SKIPPED none/none — not a lane (no-hop ledger row); no circuit event recorded   rc=0

# 2. the class table the blast radius actually hangs on (pure function, no writes)
ROUTER_STATE_DIR=/tmp/df-tr36b-home python3 /tmp/tr-leg-1019/class_probe.py
#  -> 10 of 14 realistic reasons -> api_down (HARD); only '429 …' -> quota_window, '… timed out …' -> overload

# 3. the classification, live, through the CLI on a REAL pair
ROUTER_STATE_DIR=/tmp/df-tr36b-home python3 scripts/router_circuit.py \
  record-failure deepseek deepseek-v4-flash "no open hop for this request"
#  -> OPEN deepseek/deepseek-v4-flash class=api_down — 1 consecutive failures, cooldown 1800s
```

Probe 3 is the one to read twice: the reason recorded on a real pair is the ROUTER's own 503 text, stored with
the HARD class. That is TR-340's cascade with the fake identity removed — it needs no `none` pair at all.

**Why no new row.** The finding is the same defect the pending P0 already owns; per the dogfood skill the
bisect goes onto the board's EVENTS file as evidence for that row id, never as a sibling row. TR-340's row was
left byte-untouched (`git diff --stat -- .coding-hermes/board/tasks.jsonl` = empty).

**Install leg: EXPLICIT INHERIT, not a silent pass.** `git log -1` = 387f0e8 and the only delta since run 36's
leg is that commit (board + docs, no code). Run 36's leg already cloned and installed EXACTLY this commit
inside ephemeral bunker-mvp agent `df-tr-1019b`: documented clone 2s, verbatim `pip install -e .` rc=1 (PEP
668), venv rescue 10s, duckdb 2s, `router seed` 31s, `router spawn P1_CODING` resolves — PASS, agent destroyed,
0 residue. Re-spawning for an unchanged premise adds nothing, so this angle inherits that proof and says so.


## 2026-10-19c (run 38, same tick 2026-10-19-23-43-04, third angle) — CI red re-proof (INT-CI-5) with a local control — 🟡 PROMISING-BUT-ROUGH

Third angle of this tick: run 36 drove the TR-281 quality-artifact surface, run 37 re-proved TR-340's circuit
blast radius, and this angle drives the repo's CI gate itself — the one surface every other lane's landing
depends on, because a red main makes the pre-push gate refuse landings fleet-wide.

**Verdict:** the pending P1 `INT-CI-5` is RE-PROVED, now with a same-head local control, and it is not fixed.

| date | verdict | promise | top findings | install_seconds | time-to-first-success | notes |
|---|---|---|---|---|---|---|
| 2026-10-19c (run 38) | PROMISING-BUT-ROUGH (re-proof + control) | "A green local suite on the same tree means a green CI run" — the repo's own pre-push gate reads main's CI state | 1) FIFTH INSTANCE of the INT-CI-5 hang: run 39325031921 (head 42e4e60, job 118308514821, 21:07:49Z -> 21:31:15Z ≈ 23m26s) dies at step 7 'Full test suite (pure JSON — no duckdb needed)'; the frame chain is byte-for-byte the one the row cites (test_symlink_path_resolution.py:286 -> :155 -> :141 `runpy.run_path(<scratch>/contract-links/router_seed.py)` -> `router_seed.py:1386 <module> apply_overlay()` -> `:1339 con.execute("SELECT perf, source, source_ref FROM model_perf ...")` -> importlib `find_spec`/`_path_stat` -> `+++ Timeout +++`). 2) LOCAL CONTROL ON THE SAME HEAD: the identical test passes locally in **12.08s** (board venv, `--timeout=300 --timeout-method=thread`) — 12.08s vs >300s-capped on ubuntu-latest, so the class is CI-environment-specific. 3) The step's LABEL ('pure JSON — no duckdb needed') disagrees with what the probe executes (the seed's module-level duckdb `apply_overlay()` query) — sub-evidence of the same row. | n/a — install premise inherited from run 36 (same commit, unchanged code) | ~3 min (CI log fetch + one bounded local test run) | evidence event `20261019235707` on INT-CI-5; the pytest-timeout/faulthandler mitigation (INT-CI-20261015-01) is WORKING — the hang is reaped at 300s and NAMED, not silent; the row's cited red runs (39138425455/39180457070/39180634131/39195671258) now have a fifth sibling |

**Why this matters beyond the row.** Main's tip (42e4e60) is red, and the repo's own pre-push gate reads
exactly that: run 36's push was refused with `CI GATE: RED — coding-hermes/task-router@42e4e60f2 ... run
39325031921` and needed the documented `ALLOW_RED_PUSH=1` override (disclosed in that commit). Every lane that
lands board rows on this repo pays that toll until the hang is fixed. Two further runs sat in flight when this
was written — 39345056644 (387f0e8) and 39347124128 (f185b06) — and their outcome is NOT claimed here.

**Fix direction (unchanged, now better supported).** `_module_constants_through_symlink` (tests/
test_symlink_path_resolution.py:141) executes the target module with `runpy.run_path`, which runs the seed's
module-level `apply_overlay()` and its duckdb query during an import-scan — replace the execution with a static
parse (AST) of the constants the test actually asserts, which removes both the hang surface and the duckdb
dependency the step label claims not to have.


### Run 38 addendum (same tick, same angle) — the in-flight runs concluded: recurrence #6 lands on a board-only head

The run-38 entry above deliberately did not claim the outcome of the two in-flight runs. Both have now been
read, and one is decisive:

* **39345056644 (head 387f0e8 = this lane's run 36 commit; diff = 3 board/docs files, ZERO code) -> FAILURE,
  the same INT-CI-5 hang.** Job 118375540483: seed step finished at 00:01:18Z (`model_perf rows: 3944`), then
  `+++ Timeout +++` at 00:24:17Z (≈23m) with frames `test_symlink_path_resolution.py:286 -> :155 -> :141
  runpy.run_path(link)` -> `router_seed.py apply_overlay()` -> `con.execute("UPDATE model_perf SET perf=?,
  source='bench', source_ref=? ...")` -> `importlib._bootstrap_external._path_stat`.
* New detail: this instance hangs at `apply_overlay():1352` (an **UPDATE**) while 39325031921 hung at `:1339`
  (a **SELECT**) — the pathological loop is the overlay loop's duckdb calls in general, not one statement.
* Why it matters: the head carries no code, so the red cannot be a regression from a landing. The hang is
  environmental and reproducible, and it fails the repo's pre-push CI gate for **every** lane trying to land a
  board row. `INT-CI-5` therefore has six instances, one of them on a docs-only head — the cleanest possible
  "not our code" datum for whoever fixes it (reported as event `20261019235708`).
### Run 39 — tick task-router-dogfood-2026-10-23-00-27-32 (resumed turn; run 1 harvest + judge)

Split delivery: the scheduler delivered this tick TWICE into one session (session eb4ada7b, two identical
user rows 19:27:34 and 19:37:35). Run 1 (19:27→19:37, ~140 messages) executed the legs but ZERO write-back
(its model emitted no assistant prose over 100 chars; it died in a `process_manage` poll-argument loop).
This turn harvested run 1's artifacts, judged them, and landed the write-back.

**Angle (inherited + extended).** Run 1 drove the local fresh-install leg on a scratch
(/tmp/task-router-df-20261023-002732, repo HEAD 6376b1f) and began a bunker leg on agent tr-df-1023
(bunker-mvp). This turn re-verified the local artifacts on disk, re-drove an A/B on the same scratch, and
pulled the bunker transcript from the session DB (proc_1619eeb92484 log).

**Local leg (run 1 artifacts, verified ON DISK this turn):**
- venv 2.93s · pip -e . 3.70s (task_router-0.2.0 editable wheel built OK) · duckdb install 4.34s (2.0.0)
- router seed 12.91s (3944 model_perf rows → registry.json 4640.8 KB)
- spawn cold 0.23s / warm 0.24s / status 0.32s / validate 0.19s / raw-req 0.23s / unknown-project 0.21s rc=0 fail-open error json
- router validate: all 14 checks passed
- unknown-project error: proper fail-open JSON, rc 0, `{"error": "project definitely-not-a-project not in registry"}` — TR-235 contract holds.

**Bunker leg (run 1, transcript evidence — agent TTL expired, artifacts unrecoverable):**
- tr-df-1023 spawned 19:32 on bunker-mvp (100.115.67.116); first staged leg had a quoting EOF bug
  (unterminated `''` in the heredoc — rc 2 ×2); inline retry leg (proc_1619eeb92484) ran the documented
  path end-to-end on the agent: git clone → venv → pip -e → duckdb → seed 22.61s (3954 rows) → spawn 0.26s
  → validate 0.12s → **crashed at the final jq summary** (`jq: command not found`, rc 127).
- Harvest result: transcript carries the full per-step rc/time (all product steps green; the failure is the
  HARNESS's jq dependency, not the product). The spawn.json/validate.txt artifacts are GONE (agent left the
  registry at TTL; no key file at ~/.config/bunker/keys/tr-df-1023). This is an install leg SKIPPED-row
  candidate resolved as "ran, evidence partially harvested from transcript only."
- RESIDUES: agent name was tr-df-1023; on the shared bunker-mvp host the agent is no longer listed
  (`bunker list | grep tr-df` → no matches). Registry/key residue: ~/.bunker/keys/ does NOT carry the
  agent (it was in ~/.config/bunker/keys — also absent).

**A/B judgment on the empty-chain signal (run 1's most suspicious artifact).**
Run-1's local spawn returned `chain=[]`, `gate=NO-OPEN-HOP` with 26 hop-exclusions all citing
`policy-gate-missing-row: provider not listed in quota-state.json`. A/B on the SAME scratch tree this turn:

- ARM A (README env trio: TASK_ROUTER_HOME=$DATA + ROUTER_STATE_DIR=$DATA/state) → chain EMPTY, gate NO-OPEN-HOP. [run 1's arm]
- ARM B (TASK_ROUTER_HOME only; ROUTER_STATE_DIR unset, CLI sets it to data-home) → 26-lane chain, gate=OPEN, head xkiro/gpt-5.6-terra $0.04/task plan-effective, price-sorted with PAYG fallback lanes. /tmp/tr-ab-spawn.json
- ARM C (no env at all, HOME isolated to /tmp/tr-rsdhome) → bootstrap correctly wrote quota-state.json to $HOME/.local/share/task-router/, spawn resolved a real chain (rc 0, non-empty chain) — the DOCUMENTED behavior.

Arms B and C are the product's own convention, working. Arm A is the split-convention trap: ROUTER_STATE_DIR
pointed at a subdir the first-run bootstrap does not write to (it writes the data-home ROOT,
task_router/cli.py:443 → paths.quota_state_path() = resolve_data_home() = DATA root, NOT ROUTER_STATE_DIR),
while spawn's state resolver (scripts/state_dir.py) honors ROUTER_STATE_DIR. Result on fresh install: the
exclusion code names a file the install never received → every hop excluded → NO-OPEN-HOP. README.md:81
promises "first run bootstraps a starter state file ... instead of a silent zero-chain surprise" — on this
env combo the promise is false (the file exists, in a place nobody reads, and status reports present:false).
Filed as **TR-345** (row appended; evidence list preserved in the row body).

**Perf verdict (Step 2b):** no PERF row. Every CLI operation is 0.12–0.32s wall (spawn cold 0.23s, warm 0.24s,
validate 0.19s, status 0.32s) — nothing a user would feel; seed is a 12.9s one-shot admin op. A win nobody can
feel is not a finding.

**Value verdict:** 🟡 PROMISING-BUT-ROUGH leaning SHIPPABLE. The resolve engine works (arm B/C: profile →
eligibility → price sort → gates → head hop, all correct), error contracts hold (fail-open rc 0), fresh
install succeeds on both hosts, and the teaching layer (README, docs, skills) is dense and accurate with ONE
stale/incorrect promise (the ARM-A trap). Time-to-first-success on the documented path: ~25s from clone to
chain (clone+venv+install+seed+spawn), no friction, no source-reading needed.

**Left behind:** TR-345 on the board; the A/B artifacts at /tmp/tr-ab-spawn.json + run-1 scratch
/tmp/task-router-df-20261023-002732/* (logs 01–10 + run-local.sh + bunker-leg.sh); DuckBrain run record (key
/Dogfood/2026-10-23/task-router-dogfood-2026-10-23-00-27-32, namespace task-router). The dogfood-log entry and
board row landed THIS turn (git commit below). The bunker transcript was the install-leg evidence; no agent
survives (TTL'd), no key file residue.
### 2026-10-26 — task-router-dogfood-2026-10-26-05-26-13

Verdict: PROMISING-BUT-ROUGH. Promise: a fresh user can install task-router, seed the registry, and resolve a task profile into a gated, price-ordered chain with fail-open JSON errors. Control run at f75e1bace20cdffb46ace69b5246fcf2415fc808 passed: seed 11.85s; spawn 0.17s cold / 0.12s warm; status 0.18s; validate 0.06s; unknown-project rc=0 JSON error. Isolated API on :19192 returned 200 for health, OpenAPI, profiles and profile resolve; serving commit matched HEAD. No PERF row: interactive timings were below a noticeable threshold; seed was a one-shot admin operation.

Install leg: bunker-mvp reachable, bunker-qa launched agent 2bd9809a, evidence collected and agent destroyed. Fresh-install was FAIL from the generic harness: rc=0 installed duckdb/pyyaml/task-router but the harness looked only for a `toolsd` artifact. Native CI reproduced existing open QA-TASKROUTER-6; act lacked its Docker image; resource cell reproduced the same test failure. No new product row was filed.

Evidence: /tmp/task-router-dogfood-scratch-20261026/run.log; /tmp/task-router-bunker-20261026.jsonl; docs/dogfood/2026-10-26-integration.md; docs/dogfood/2026-10-26-diagnostics.md.


### 2026-10-29 — task-router-dogfood-2026-10-29-05-59-52

Verdict: PROMISING-BUT-ROUGH. Promise: a fresh user can install task-router, run `router seed`, validate the registry, and resolve P1_CODING to a gated chain with fail-open JSON errors. Target identity: canonical /home/kara/task-router, detached clean worktree at HEAD 46c7308fc36ab73bfe15696813e56caa794b1099; product checkout had unrelated staged board edits and .gitreins residue, so no source was run from the dirty canonical tree.

Real-use evidence: isolated venv editable install succeeded in 4.69s; duckdb install succeeded in 1.76s; `router --help` exited 0. `router seed` exited 0 in 32.47s, status exited 0 in 0.30s, and validate exited 0 with all 14 checks in 0.14s. `router spawn --profile P0_FORE --format json --quiet` returned rc=0 with a 50-hop chain and `source=registry.json`, `fallback_used=false`; cold 0.30s and warm 0.26s. The raw-level request returned a 93-hop chain. Unknown-project returned the intended JSON error with rc=0. The scratch API returned 200 for health, OpenAPI, profiles, and resolve; read-only execution-decision returned 403.

No new row: the observed bunker battery truncation is already covered by existing install/harness rows; this lane is read-only. No PERF row: measured interactive CLI/API operations were 0.13–0.30s and nothing user-noticeable; seed was a one-shot administrative operation.

Install leg: bunker-mvp was reachable and capacity was 3/50 agents, CPU 5.6%, memory 2.4/15.2 GB, disk 69%, Docker 49 containers. `bunker-qa.sh launch /home/kara/task-router` started agent d28dbe43 at HEAD 46c7308fc36ab73bfe15696813e56caa794b1099 and wrote `/tmp/task-router-bunker-20261029-055952.jsonl`; the first collect returned RUNNING. A later collect completed and destroyed it, with 21 evidence rows: fresh-install OK (`duckdb-2.0.0 pyyaml-6.0.3 task-router-0.2.0`), but ci-pass FAIL after 24m31s at `tests/test_classifier_lane_failover.py::test_429_still_retries_primary_first`; chaos-disconnect UNVERIFIED and chaos-resource INFO (`1 failed, 174 passed, 6 skipped` under 3145728KB cap). Install artifact PASS, overall fresh-machine battery FAIL/PARTIAL; teardown is recorded by the collector and must be rechecked before claiming zero residue.

Left behind: `/tmp/task-router-df-20261029-055952/run-summary.json`, `/tmp/task-router-df-20261029-055952/run/`, `/tmp/task-router-findings.json`, `/tmp/task-router-bunker-20261029-055952.jsonl`, and the usage-skill correction in `skills/task-router-usage/SKILL.md` documenting the fresh-mirror failure. The canonical board was restored to its pre-run bytes; pre-existing `boardctl validate` remained FAIL with 413 errors and 469 warnings in events.jsonl, and no new board row/event was left by this lane.

| 2026-10-29 (run 40) | PROMISING-BUT-ROUGH | A user can install task-router, seed its registry, and resolve a task profile into a gated, price-ordered provider/model chain; resolution failures remain fail-open JSON errors | 1) Local CLI/API workflow works at HEAD 46c7308: seed 32.47s, validate 14/14, spawn 0.30s cold / 0.26s warm, API resolve 0.13s. 2) Bunker fresh-install package cell passed, but the standard battery stopped in CI before full suite/chaos completion; installability is not a clean full-battery pass. 3) First detached-worktree helper attempt was rejected, then primary-root bunker-las-03 sync failed on port 2223; bunker-mvp corrected run completed install setup but was truncated | bunker-mvp agent=9d5d53d3: install cell OK, battery INCOMPLETE/TRUNCATED; bunker-las-03 agent=54ebefe7: sync failed, destroyed | ~36s local setup to first resolve; local interactive operations 0.14-0.30s | evidence=/tmp/task-router-dogfood-2026-10-29-055952/out; bunker evidence=/tmp/task-router-bunker-20261029-055952-primary.jsonl and /tmp/task-router-bunker-20261029-055952-mvp.jsonl; agent 9d5d53d3 destroyed and info=not_found; no new row, existing TR/QA install-harness rows corroborated; foreman NOT woken (read-only lane) |

### 2026-11-06 — task-router-dogfood-2026-11-06-12-08-29

Verdict: PROMISING-BUT-ROUGH. Target HEAD 586dcf6b16bde9a3b722a65a805bf4e090819a52 (canonical clean, HEAD...origin/main = 0 0); probed from a `git archive origin/main` copy and a `--no-hardlinks` clone of the same SHA.

Promise: install from a fresh clone, `router seed` the registry from committed tables, resolve a profile into a gated price-ordered chain, fail-open JSON on failure, `router validate` as the one-command verdict — and `make seed && make validate` "passes with no env vars at all" (README.md:54).

Real use: venv 2.63s + `pip install -e .` 5.72s + `pip install duckdb` 7.48s on Python 3.14.9. Pre-seed contract exactly as documented (spawn resolves 11 hops from data/tables with fallback_used=true; validate exits 1 naming registry.exists). Step 4 — `router seed` — exited 1 with "SATISFIABILITY FAIL: 6 of 264 rating(s) ... math: levels 0..5 ... blocked holder ollama-cloud/qwen3.5:397b (disabled, unpriced)" and then "Seeding REFUSED". The refusal is not a refusal: the run leaves a 6.0 MB registry.json (validate → {"valid": true}, 14/14) and rewrites two tracked tables. On the clean clone, `make seed` rc=2 in 50.4s, `git status --porcelain` shows M data/tables/category_levels.jsonl and M data/tables/model_tier.jsonl (22 lines, 11 SEMANTIC tier changes e.g. MiniMax-M2.7 mock -3 -> -2), and `make validate` exits 0. With the tool's own documented opt-out (`router seed --allow-unsatisfiable`, 27.886s ± 1.037 over 3 runs) everything downstream is correct: validate 14/14, spawn source=registry.json fallback_used=false 11 hops head opencode-go/deepseek-flash 0.029538 plan-effective, ad-hoc req 90 hops / 5 exclusions, unknown project rc 0 + JSON error. The ACP-ROUTER-001 receipt path is the strongest surface and it holds: after an isolated `--init-receipt-key`, decide → eligible=true, 42 candidates, valid_until +900s; verify → ok/signature_ok/issued; a receipt with head.model edited → rc 1 DIGEST_MISMATCH + RECEIPT_SIGNATURE_INVALID. Read-only server (:19192) serves /health 200 (90ms), /openapi.json 200 (2ms, 36 paths), /metrics 200 (248KB), /resolve 200 (451ms), /api/ui/chain 200 (482ms) and refuses POST execution-decision and POST ledger/start with 403; POST /api/v1/outcomes appends in read-only mode BY DESIGN (docs/integration.md:195) — observed, documented, not filed.

Findings: filed TR-1000976681059248 (P1) — refused seed writes registry.json + 2 tracked data/tables files because _dump_registry (router_seed.py:1946) and the tables sync (:1948-1957) run before the satisfiability check (:1991-2031, sys.exit at :2031); README.md:54's make-seed claim is false at this HEAD in the direction nobody guesses (seed red, validate green). Filed QA-TASKROUTER-14 (P2) — the fresh-machine suite is red on the interpreter a supported Debian ships: tests/test_metrics_endpoint.py:350 asserts `_peer_is_loopback("::ffff:127.0.0.1") is True`, which is False on python 3.12.3 and True on 3.14.9; the function (router_server.py:5431-5444) is the TR-377 loopback gate behind /metrics, so a widened bind (TR-378) would 403 an IPv4-mapped loopback client. Re-proved without siblings: TR-1000976681059246 (flagless seed refuses; rc 1 / rc 0 with the flag), QA-TASKROUTER-13 (scripts/router_mirror_account.py --commit → NameError: name 'os' is not defined at :71, rc 1, models.jsonl unchanged; --dry-run fine), QA-TASKROUTER-8 premise (pyproject [tool.ruff] + pinned ruleset present, ruff 0.15.22 in the board venv, battery's lint cell still N/A), QA-TASKROUTER-12 (collect reported AGENT-GONE on a live agent).

Perf: no PERF row. spawn 317.2ms ± 22.0 (15), status 324.3ms ± 29.2 (8), estimate 690.0ms ± 164.4 (8), decide 627.3ms ± 77.4 (6), HTTP /resolve 451ms, /health 90ms — all under loadavg 36.8/16 cores. seed 27.886s ± 1.037 (3) is the only felt wait and it is a one-shot admin/quick-start step at unchanged input scale (models 2023->2081, model_tier 3910->3896 since 10-26), so no regression is claimed; the cProfile attribution arm was BLOCKED by the harness and did not run.

Install leg: bunker-mvp live (/health 404 = live bunkerd; bunker-qa.sh status bunkerd=active docker=yes act=no uidmap=yes; bunker 0.2.0). launch → agent 301926f4, evidence /tmp/bunker-qa-evidence-20261106T122522Z-3139047.jsonl. Cells harvested (collector could not reach the live agent — QA-TASKROUTER-12 again: `collect` said AGENT-GONE "cannot reach agent=301926f4 (ssh probe returned no state)" while `bunker info` reported Status: running and `bunker exec` answered ALIVE, so the last cells were read by hand from ~/qa-evidence.jsonl): launch OK; toolchain-bootstrap OK x5 (go 1.27.3, python venv+pytest on py3.12.3, gcc/g++, make, jq); fresh-install OK (duckdb-2.0.0 pyyaml-6.0.3 task-router-0.2.0) — installability PROVEN on a clean box; lint N/A (detector reports "no supported lint trigger" though pyproject declares [tool.ruff]); tests FAIL (py3.12.3: tests/test_metrics_endpoint.py:350 ::ffff loopback); docker_build N/A, compose_config N/A (no triggers). The act/docker ci cell also failed (31m28s, "Job test failed", no assertion named — not attributed). Agent destroyed: rc 0, local key removed, fresh `bunker list --server bunker-mvp --status all` → "No agents found", `bunker info` → not_found.

Left behind: board rows TR-1000976681059248 (P1) and QA-TASKROUTER-14 (P2) with their task_created events (committed; committed-tree jq count = 1 each, 0 dup ids, boardctl validate error count unchanged by these appends — 422, all pre-existing legacy event-id ordering); docs/dogfood/2026-11-06-integration.md + 2026-11-06-diagnostics.md; skills/task-router-usage/SKILL.md now shows `router seed --allow-unsatisfiable` and warns that a refusal still writes. No source change, no scheduler mutation, no visibility/permission change, no credentials minted (the receipt key was bootstrapped inside an isolated TASK_ROUTER_HOME under scratch).

| 2026-11-06 (run 41) | PROMISING-BUT-ROUGH | A stranger can install, seed with the documented opt-out, and resolve a gated price-ordered chain; route receipts are tamper-evident and verify; the documented flagless seed is where trust breaks | 1) Engine + receipt contract correct end-to-end at 586dcf6 (spawn 317ms, decide 627ms, verify ok, tampered receipt rejected). 2) `router seed` REFUSED yet wrote registry.json (validate 14/14 green) and rewrote 2 tracked data/tables files with 11 semantic tier changes → TR-1000976681059248; `make seed` fails while `make validate` passes. 3) Fresh-machine suite red on python 3.12.3 at tests/test_metrics_endpoint.py:350 (::ffff loopback gate) → QA-TASKROUTER-14. 4) Four pre-existing rows re-proved (TR-1000976681059246, QA-TASKROUTER-13, QA-TASKROUTER-8 premise, QA-TASKROUTER-12) | cells: fresh-install OK, toolchain-bootstrap OK x5, lint N/A, tests FAIL (::ffff loopback on py3.12.3), docker_build/compose_config N/A; collector AGENT-GONE on a live agent (QA-TASKROUTER-12) → hand-harvested; agent 301926f4 destroyed, census empty | ~16s from clone to pre-seed chain; ~44s to a seeded validate-green registry with --allow-unsatisfiable; interactive ops 0.32-0.69s, seed 27.9s | evidence=~/.hermes/cache/scratch/tr-df-20261106-1208-ev/ (logs 01-46 + hyperfine JSON); bunker evidence=/tmp/bunker-qa-evidence-20261106T122522Z-3139047.jsonl agent=301926f4 (destroyed); foreman NOT woken (no scheduler mutation from this lane) |

### 2026-11-06b — DUPLICATE FIRE task-router-dogfood-2026-11-06-12-08-29

Records-only re-verification of the run already recorded under `### 2026-11-06 — task-router-dogfood-2026-11-06-12-08-29` (line 202). Nothing was re-measured and no rows were added; this fire is a scheduler duplicate dispatch of the same tick id, delivered ~55s after the closeout commit.

Duplicate-fire decision from two independent surfaces, both hit: body count `grep -c '^#\+ .*task-router-dogfood-2026-11-06-12-08-29'` = 1, and commit history `git log --oneline --fixed-strings --grep='-12-08-29'` = `065d590`. HEAD at fire time was that closeout commit itself.

Fresh re-verification against the current tip: `git fetch origin main` then `HEAD...origin/main` = `0	0`; HEAD = `065d5905a2d9b99da32c4404512a2191fc962c7f` = `origin/main`. The measured product SHA for the prior fire was `586dcf6b16bde9a3b722a65a805bf4e090819a52`; `git diff --stat 586dcf6 HEAD` touches only lane records (board tasks/events, this log, `docs/dogfood/2026-11-06-{integration,diagnostics}.md`, `skills/task-router-usage/SKILL.md`) and ZERO lines under `task_router/ tests/ scripts/ data/ Makefile pyproject.toml README.md` — so the prior PERF numbers are reused, not re-derived.

Committed-board proof: `git show HEAD:.coding-hermes/board/tasks.jsonl` carries `QA-TASKROUTER-14` and `TR-1000976681059248` exactly once each; the committed `events.jsonl` carries exactly one `task_created` for each (ids 1000889452787247 / 1000889452787246, actor foreman); `jq -r .id | sort | uniq -d` is empty.

Validator, no-NEW-harm gate: reconstructed both arms in scratch (`tasks/events/schema/fixtures/board.jsonl` at HEAD and at parent `586dcf6`) and ran `boardctl validate -C` on each. HEAD = FAIL 422 errors / 518 warnings; parent = FAIL 422 errors / 518 warnings — identical counts and identical class breakdown (415 non-ascending event ids, 7 `superseded` status rows), zero hits for either new row id. The repo-wide red is standing board-lint debt, unchanged by these appends.

Install leg — not launched this fire; census only. `bunker status --server bunker-mvp` → ONLINE, version 0.2.1, agents 0/50, `/tmp: private`, `Net mode: shared — NOT tenant isolation`; `bunker list --server bunker-mvp --status all` → "No agents found." (the prior fire's agent `301926f4` is gone, zero run-owned residue). A launch now would grade `install-proven / isolation-UNVERIFIED` because `Net mode: shared`. Host hygiene note (pre-existing, not run-owned): 20 orphan keys / 3 registered-agent residue entries. Installability itself was PROVEN this tick by the recorded run (fresh-install cell OK, duckdb-2.0.0 / pyyaml-6.0.3 / task-router-0.2.0).

Prior evidence bundle read back and non-empty: 74 files under `~/.hermes/cache/scratch/tr-df-20261106-1208-ev/`, `/tmp/bunker-qa-evidence-20261106T122522Z-3139047.jsonl` 2508 B, both `docs/dogfood/2026-11-06-*.md` present in the HEAD tree, and `skills/task-router-usage/SKILL.md` carries the `--allow-unsatisfiable` correction.

No arm taken, deliberately: both recorded rows were walked — both `pending`, neither carries a withdrawal or contradiction note, and their subjects (refused-seed-still-writes P1; interpreter-dependent `::ffff` loopback gate P2) are fully owned by the prior fire. No un-owned half was found, so nothing was filed. Verdict carried forward: PROMISING-BUT-ROUGH.

### 2026-11-06c — DUPLICATE FIRE (2nd) task-router-dogfood-2026-11-06-12-08-29

Records-only re-verification of the run recorded under `### 2026-11-06 — …-12-08-29` (line 202) and its first duplicate line `### 2026-11-06b` (line 220). Nothing re-measured, no rows added, no install launched. This is the THIRD dispatch of one tick id inside ~4 minutes (full run 08:26:32, dup 1 08:28:46, this fire 08:29:41 local) — scheduler duplicate-dispatch evidence, not new work.

Duplicate-fire decision, two independent surfaces, both hit: body headings `grep -c '^#\+ .*2026-11-06-12-08-29'` = 2, and commit history `git log --oneline --fixed-strings --grep='-12-08-29'` = `065d590` + `3e330b2`. HEAD at this fire = `3e330b2` (dup-1's own records commit).

Fresh re-verification at the current tip (nothing carried from either prior fire): `git fetch origin main` then `git rev-list --left-right --count HEAD...origin/main` = `0\t0`; HEAD = origin/main = `3e330b2f130622a49a5a7b6b1671be56d778c060`; no REBASE_HEAD / MERGE_HEAD / CHERRY_PICK_HEAD / REVERT_HEAD / index.lock. Product surfaces have NOT moved since the measured SHA `586dcf6`: `git diff --stat 586dcf6 HEAD` = `.coding-hermes/board/{tasks,events}.jsonl`, this log, `docs/dogfood/2026-11-06-{integration,diagnostics}.md`, `skills/task-router-usage/SKILL.md` — zero lines under `task_router/ tests/ scripts/ data/ Makefile pyproject.toml README.md`, so the prior run's numbers stand and were not re-derived.

Committed-board proof (committed tree, not the working copy): `git show HEAD:.coding-hermes/board/tasks.jsonl` carries `QA-TASKROUTER-14` and `TR-1000976681059248` exactly once each, both `pending`; committed `events.jsonl` carries exactly one `task_created` for each; `jq -r .id | sort | uniq -d` empty.

Validator no-NEW-harm gate, fresh both arms: reconstructed `tasks/events/schema/fixtures/board.jsonl` at HEAD `3e330b2` and at parent `065d590` under fresh scratch `~/.hermes/cache/scratch/tr-df-20261106-1208c-249045/{head,parent}` and ran `boardctl validate -C` on each. HEAD = FAIL 422 errors / 518 warnings; parent = FAIL 422 errors / 518 warnings — identical counts and identical class breakdown (415 non-ascending event ids, 7 `superseded` status rows), zero hits for either new row id. Repo-wide red is standing board-lint debt, unchanged by these appends.

Install leg — not launched this fire; census only. `bunker status --server bunker-mvp` → ONLINE, version 0.2.1, uptime 10h08m, agents 0/50, `/tmp: private`, `Net mode: shared — NOT tenant isolation`, Disk 24%, Docker 3 containers, residue 21 orphan keys / 3 registered-agent entries (pre-existing, not run-owned). `bunker list --server bunker-mvp --status all` → "No agents found." (prior fire's agent `301926f4` gone; zero run-owned residue). A launch now would grade `install-proven / isolation-UNVERIFIED` because `Net mode: shared`; installability itself was PROVEN by the recorded run (fresh-install cell OK: duckdb-2.0.0 / pyyaml-6.0.3 / task-router-0.2.0). Not SKIPPED — a host and an install path exist.

Prior evidence bundle re-read and non-empty: 74 files under `~/.hermes/cache/scratch/tr-df-20261106-1208-ev/`, `/tmp/bunker-qa-evidence-20261106T122522Z-3139047.jsonl` 2508 B, both `docs/dogfood/2026-11-06-*.md` in the HEAD tree, usage skill carries the `--allow-unsatisfiable` correction.

No arm taken: both open rows were walked again — both `pending`, neither carries a withdrawal/contradiction note, and their subjects (refused-seed-still-writes P1; interpreter-dependent `::ffff` loopback gate P2) are fully owned by the preceding fires. No un-owned half exists and the product code is unchanged, so a new arm would be re-measurement, not evidence. Verdict carried forward: PROMISING-BUT-ROUGH.

### 2026-11-06d — DUPLICATE FIRE (3rd) task-router-dogfood-2026-11-06-12-08-29

Records-only re-verification of the run recorded under `### 2026-11-06 — …-12-08-29` (line 202) and its duplicate lines `### 2026-11-06b` (line 220) and `### 2026-11-06c` (line 238). Nothing re-measured, no rows added, no install launched. This is the FOURTH dispatch of one tick id inside ~4m40s (full run 08:26:32, dup 1 08:28:46, dup 2 08:30:25, this fire 08:31:12 local) — scheduler duplicate-dispatch evidence, not new work.

Duplicate-fire decision, two independent surfaces, both hit: body headings of any level `grep -c '^#\+ .*task-router-dogfood-2026-11-06-12-08-29'` = 3 (bold-paragraph form = 0, so the earlier fires all used headings), and commit history `git log --oneline --fixed-strings --grep='task-router-dogfood-2026-11-06-12-08-29'` = 4 messages (`065d590` closeout, `3e330b2` dup-1, `833cfab` dup-2, plus `e91330f` whose body cites the tick), suffix-form `--grep='-12-08-29'` returning the same set. HEAD at this fire = `833cfab` (dup-2's own records commit).

Fresh re-verification at the current tip, nothing carried from any prior fire: `git fetch origin main` then `git rev-list --left-right --count HEAD...origin/main` = `0\t0`; HEAD = origin/main = `833cfab3adcf28a2795a8646dcde1b8740fba69a`; no REBASE_HEAD / MERGE_HEAD / CHERRY_PICK_HEAD / REVERT_HEAD / index.lock; working tree clean (bounded `--untracked-files=no`). Remote carrying the published branch is `origin` = git@github.com:coding-hermes/task-router.git (the only remote; no mirror to disambiguate).

Product surfaces have NOT moved since the measured SHA `586dcf6`: `git diff --name-only 586dcf6 HEAD` = `.coding-hermes/board/{tasks,events}.jsonl`, this log, `docs/dogfood/2026-11-06-{integration,diagnostics}.md`, `skills/task-router-usage/SKILL.md` — and `git diff --stat 586dcf6 HEAD -- task_router tests scripts data Makefile pyproject.toml README.md` is empty, so the prior run's measurements and PERF numbers stand and were not re-derived.

Committed-board proof (committed tree, not the working copy): `git show HEAD:.coding-hermes/board/tasks.jsonl` carries `QA-TASKROUTER-14` and `TR-1000976681059248` exactly once each, both `pending`; committed `events.jsonl` carries exactly one `task_created` for each (ids `1000889452787246` / `1000889452787247`, actor foreman — the event field is `event_type`, not `type`); `jq -r 'select(.id!=null)|.id' | sort | uniq -d` is empty.

Validator no-NEW-harm gate, fresh both arms in a per-fire scratch dir `~/.hermes/cache/scratch/tr-df-20261106-1208d-275440/{head,parent}` (tasks/events/schema/fixtures/board reconstructed from `git show`): `boardctl -C <arm> validate` → HEAD `833cfab` = FAIL 422 errors / 518 warnings; parent `3e330b2` = FAIL 422 errors / 518 warnings — identical counts and identical class breakdown (415 non-ascending `events.jsonl` ids, 7 `superseded`-status rows), zero hits for either new row id. The repo-wide red is standing board-lint debt, unchanged by these appends.

Install leg — not launched this fire; census only. `bunker status --server bunker-mvp` → ONLINE, version 0.2.1, uptime 10h10m, agents 0/50, `/tmp: private`, `Net mode: shared — NOT tenant isolation`, Disk 25%, Docker 3 containers, residue 20 orphan keys / 3 registered-agent entries (pre-existing, not run-owned). `bunker list --server bunker-mvp --status all` → "No agents found." (the recorded run's agent `301926f4` is gone; zero run-owned residue). A launch now would grade `install-proven / isolation-UNVERIFIED` because `Net mode: shared`; NOT `SKIPPED-install-bunker`, since a host and an install path exist. Installability itself was PROVEN this tick by the recorded run (fresh-install cell OK: duckdb-2.0.0 / pyyaml-6.0.3 / task-router-0.2.0).

Prior evidence bundle re-read and non-empty: 74 files / 5.1M under `~/.hermes/cache/scratch/tr-df-20261106-1208-ev/`, `/tmp/bunker-qa-evidence-20261106T122522Z-3139047.jsonl` 2508 B, both `docs/dogfood/2026-11-06-*.md` in the HEAD tree, usage skill carries the `--allow-unsatisfiable` correction.

No arm taken, deliberately: both open rows were walked in full — both `pending`, neither carries a withdrawal or contradiction note (string scan for withdraw/contradict/supersede/not-reproduced = empty on both), and their subjects (refused-seed-still-writes P1; interpreter-dependent `::ffff` loopback gate P2) are fully owned by the preceding fires. With the product tree byte-identical to the measured SHA, no un-owned half can exist, so a new row would be re-measurement rather than evidence. Verdict carried forward: PROMISING-BUT-ROUGH. Escalating in chat, not on the board, because this is a scheduler duplicate-dispatch defect in another project's lane.

### 2026-11-09 — task-router-dogfood-2026-11-09-12-54-05 (run 42)

First fire of this tick id (`grep -c` on this log = 0, `git log --grep` = 0). Arm taken: a fresh
real-use walk of the CLI and both HTTP modes, because the product tree had moved since the last
measured SHA (`586dcf6` → `d9130116`) while those rows stayed `pending`.

Subject: `/home/kara/task-router` at `d9130116` (product diff `d9130116..8721ec08` over
`task_router tests scripts data Makefile pyproject.toml README.md` is empty — measurements stand
at the current tip). Binary: `~/.hermes/venvs/board/bin/router` (editable → the live tree), state
isolated with `TASK_ROUTER_HOME`/`ROUTER_STATE_DIR` under
`~/.hermes/cache/scratch/tr-df-20261109-1254-r1/`.

Walked: `seed` (refused, then forced), `validate`, `spawn` by profile / by project / unknown,
`estimate`, `decide` + `decide --verify` (good / tampered / wrong-parent), `status`, `gaps`, and
the HTTP surface in `--mode read-only` (GET matrix + decision + verify) and `--mode edit`
(auth matrix). Report `docs/dogfood/2026-11-09-integration.md`, trail
`docs/dogfood/2026-11-09-diagnostics.md`.

**New finding — filed `QA-TASKROUTER-22` (P2).** `router gaps` prints
`0 of 0 active models` + `no gaps` with rc 0 when the resolved `data/tables` does not exist, and
cwd decides which directory that is: from `~/.hermes/scripts` (the canonical install dir, which
has its own `scripts/router_spawn.py`) it reads nothing; from `/tmp` the same binary reports
`790 of 790` with gap lines. Cause: `task_router/cli.py:147-181` prefers cwd ancestors over the
package checkout (`cli.py:245` `_data_dir()`), and `scripts/router_gaps.py` treats an empty table
read as "nothing to check". The audit surface lies in the reassuring direction. Four acceptance
criteria filed, including the missing zero-data test and a cwd-independence test.

**Reproduced, not re-filed:** `QA-TASKROUTER-14` — clean box (bunker `b54d42ff`, Python 3.12.3)
`1 failed, 856 passed, 10 skipped in 731.79s`, failure `test_peer_is_loopback_fails_closed`
(`::ffff:127.0.0.1` is not `is_loopback` there). `TR-1000976681059246` — flagless `router seed`
still refuses on unsatisfiable math ratings.

**Cleared this run, so the board does not need them:** `TR-1000976681059248` is FIXED — refusal
now exits 1 and leaves a fresh `TASK_ROUTER_HOME` empty (no 7 MB `registry.json`). Receipt
verification fails closed: valid rc 0 / `signature_ok:true`, tampered rc 1 / `false`, wrong
`--expect-parent-run` rc 1 (the earlier `rc=0` reading of the tampered case was a `| jq` shell
artifact). Edit-mode HTTP auth enforces the key (`401`/`401`/`200`) with no state leak across
sequential keyed/unkeyed requests.

**Install leg — run, not skipped.** `bunker-qa.sh status` → `bunkerd=active docker=yes act=no
uidmap=yes`; agent evidence (`b54d42ff`, harvested over SSH because the collect path aborts with
`ssh probe returned no state` against a live agent — tooling defect, reported not filed here):
`toolchain-bootstrap OK`, `fresh-install OK` (`duckdb-2.0.0 pyyaml-6.0.3 task-router-0.2.0`,
artifact `~/tools/venv/bin/router`), `tests FAIL` (the one loopback test), `lint`/`docker_build`/
`compose_config` N/A. A decoy `collect --evidence` path returns `COLLECT-FAIL no-launch-record`,
which is how the live-agent-only failure mode was separated from a bad path.

**Performance (Step 2b) — nothing a user would feel, so no PERF row.** `spawn P1_CODING` 0.232 s
real, `validate` 0.124 s real, HTTP verify 2.1 ms server-side. Only observation worth a number:
the full suite costs 731.79 s on a 2-vCPU clean box (≈0.85 s/test), which is contributor friction
with no profiled hot path — stated, not filed.

**Board write verified, not asserted:** id from the minter
(`board_next_id.py … QA-TASKROUTER` → `QA-TASKROUTER-22`); `grep -c '"id": "QA-TASKROUTER-22"'`
on `tasks.jsonl` = 1 and on `events.jsonl` = 1 (`task_created`, event id
`1794082887258446142` = prior max + 1); `git diff --stat -- .coding-hermes/board/` =
`2 files changed, 2 insertions(+)`; `boardctl -C /home/kara/task-router validate` still FAILs on
standing debt (448 errors / 565 warnings) with **zero** lines mentioning the new id, so no new
lint harm.

Left behind: this entry, the two reports, a usage-skill correction (run the CLI from the repo
root or with `TASK_ROUTER_REPO`; `router gaps` is not trustworthy from the install dir until
`QA-TASKROUTER-22` lands), and the one row + one event above. Product code untouched; repo
visibility and permissions untouched.

Verdict: **WORKS-BUT-AUDIT-SURFACE-LIES** (carried-forward `PROMISING-BUT-ROUGH` upgraded — the
core promise now holds end to end and fast; the trust defect is confined to `gaps`).

### 2026-11-09b — DUPLICATE FIRE | tick=task-router-dogfood-2026-11-09-12-54-05 (run 42b)

Duplicate dispatch of a tick already worked (run 42, committed `0ddfc606`). Attribution: the log BODY
carries the run-42 heading at line 276 (`grep -c '^#\+ .*task-router-dogfood-2026-11-09-12-54-05'` = 1 on the
pre-append log); the commit-subject grep for the tick id prints 0 only because that message names the run
ordinal ("dogfood(run 42): file QA-TASKROUTER-22 …"), which is the known blind spot of that surface. Per the
duplicate-fire rule the deliverable is this fire's own read-only proof plus this line — no re-measurement, no arm.

**Re-verified this fire, fresh commands (HEAD-bound):** `git fetch origin main` then
`git rev-list --left-right --count HEAD...origin/main` = `0	0`; HEAD = origin/main = `0ddfc606`
(`0ddfc606db972685033d358ff25a1b404e28bda8`). Product diff `d9130116` (run 42's measured SHA) → `0ddfc606`
over `task_router tests scripts data Makefile pyproject.toml README.md docs/skills` is EMPTY, so no product
surface moved since that walk and no un-owned half can exist. Board: 493 rows / 996 events with the working
tree byte-equal to the committed blobs (`git status --short -- .coding-hermes/board/` silent), 0 duplicate ids,
`QA-TASKROUTER-22` present once with exactly one `task_created` event. Validator: `boardctl -C
/home/kara/task-router validate` → `RESULT: FAIL (448 error(s), 565 warning(s))`, the same standing counts as
run 42's parent reading, with **zero** lines mentioning `QA-TASKROUTER-22` — no new lint class.

**Open-row re-proof (premise liveness only, no re-filing):** `QA-TASKROUTER-22` REPRODUCED at `0ddfc606` —
`router gaps` run from `~/.hermes/scripts` (where `data/tables` does not exist) prints
`== registry data-quality gaps (0 of 0 active models) ==` / `no gaps …` with rc 0, while the resolved data dir
there has no tables. `QA-TASKROUTER-14` and `TR-1000976681059246` carried forward: their product tree is
byte-identical to the one that proved them, so re-running them here would be re-measurement, not evidence.

**Install leg — not launched this fire; census restated, not escalated.** `bunker status --server bunker-mvp`
→ ONLINE, version 0.2.1, uptime 3d10h28m, agents 5/50 (none created or destroyed by this fire), `/tmp: private`,
`Net mode: shared — NOT tenant isolation`, Disk 39%, Docker 11 containers. A launch now would grade
`install-proven / isolation-UNVERIFIED` because of the shared network namespace — NOT `SKIPPED-install-bunker`,
since host and install path both exist; installability was already proven (fresh-install cell OK:
duckdb-2.0.0 / pyyaml-6.0.3 / task-router-0.2.0).

**Judging decision:** no GitReins task and no judge ran — this is a bookkeeping-only fire with no row of its
own to bind a verdict to. Verdict unchanged: PROMISING-BUT-ROUGH. Nothing filed, nothing left dirty. The
duplicate delivery of this tick id is scheduler duplicate-dispatch evidence, reported in chat, not a board row.

### 2026-11-09c — DUPLICATE FIRE (third delivery) | tick=task-router-dogfood-2026-11-09-12-54-05 (run 42c)

Third dispatch of a tick id already worked twice (run 42 committed `0ddfc606`, run 42b committed `f2bd9981`).
Both duplicate surfaces hit before discovery: log body `grep -c '^#\+ .*task-router-dogfood-2026-11-09-12-54-05'`
= 2 (run 42 heading + run 42b heading) and commit-subject `git log --oneline --fixed-strings --grep=<tick-id>` = 1
(`f2bd9981 dogfood(run 42b) … tick -12-54-05`), as does the clock-suffix grep `--grep=12-54-05`. Per the
duplicate-fire rule the deliverable is this fire's own read-only proof plus this line: no re-measurement, no
arm, no new row. Consecutive dispatch of one tick id is scheduler duplicate-dispatch evidence, raised in chat.

**Re-verified this fire, fresh commands (HEAD-bound, `~/.hermes/cache/scratch/tr-df-20261109-1254-r3-3424404/`):**
`git fetch origin main` then `git rev-list --left-right --count HEAD...origin/main` = `0\t0`; HEAD = origin/main =
`f2bd99814cbec9a33a8051299216ac7af37d8d72`. No Git operation marker: `REBASE_HEAD`/`MERGE_HEAD`/`CHERRY_PICK_HEAD`/
`REVERT_HEAD`/`index.lock`/`rebase-merge`/`rebase-apply` all absent, `git status --short --untracked-files=no` shows
only a sibling's `.gitreins/tasks.yaml` (not this lane's file, left untouched).

**Arm decision — none earned, product surface did not move.** `git diff --name-only d9130116..f2bd9981` (run 42's
measured SHA → now) names only records: `.coding-hermes/board/{tasks,events}.jsonl`, `.coding-hermes/dogfood-log.md`,
`docs/dogfood/2026-11-09-{integration,diagnostics}.md`, `skills/task-router-usage/SKILL.md` — every one written by
run 42/42b. The product-path diff over `task_router tests scripts data Makefile pyproject.toml README.md docs/skills`
is EMPTY, so no user-visible surface moved and no un-owned half can exist; re-timing would be a re-measurement of
run 42's numbers (spawn 0.232 s, validate 0.124 s, HTTP verify 2.1 ms — all subsecond, nothing to feel).

**Board proof (working tree byte-equal to committed blobs):** 493 rows / 996 events, `git status --short --
.coding-hermes/board/` silent, `jq -r .id | sort | uniq -d` = 0 duplicate ids, `QA-TASKROUTER-22` present exactly
once in `tasks.jsonl` with exactly one `task_created` event in `events.jsonl`. Unchanged from run 42b, as expected
for a fire that wrote nothing.

**Validator (the gate that actually ran):** `boardctl -C /home/kara/task-router validate` → `RESULT: FAIL (448
error(s), 565 warning(s))` and `boardctl: validation failed`, exit 1 — byte-identical standing counts to runs 42
and 42b (whole-board non-ascending `events.jsonl` id debt, pre-existing), with ZERO lines mentioning
`QA-TASKROUTER-22`, so no new lint class and no new harm from this fire.

**Open-row premise liveness (anchor probed, not re-measured):** `QA-TASKROUTER-22` (pending, P2) cites
`task_router/cli.py:147-181`; at `f2bd9981` the anchor is LIVE at `task_router/cli.py:169`
(`candidates.extend(_parents(os.path.abspath(os.getcwd())))` still runs before the package-dir candidate at :170,
first-match on `scripts/router_spawn.py`) and `_data_dir()` still at :245 — the citation drifted a few lines, the
premise did not. Product tree is byte-identical to the tree that reproduced the defect, so the reproduction is
carried forward rather than re-run (`QA-TASKROUTER-14`, `TR-1000976681059246` likewise).

**Install leg — not launched this fire; census restated, not escalated.** `bunker status --server bunker-mvp`
→ ONLINE, version 0.2.1, uptime 3d10h32m, agents 5/50, `/tmp: private (per-session pam_namespace instance)`,
`Net mode: shared — host network namespace … NOT tenant isolation`, Disk 43%, Docker 11 containers, 20 orphan keys.
Transport checked independently of the client's exit status: `curl -s -o /dev/null -w '%{http_code}'` on
`http://100.115.67.116:19090/health` = `404` (live daemon; also `404` on the `:18080` port `~/.bunker/config.yaml`
lists — the client prints the advertised port, both answer), while the CLI's DEFAULT server `bunker-las-03`
answers `000` (connection refused) — a bare `bunker status` therefore reads OFFLINE and only `--server bunker-mvp`
is meaningful here. `BUNKER_QA_SERVER=bunker-mvp bunker-qa.sh status` → `bunkerd=active docker=yes act=no
uidmap=yes`. A launch now would grade `install-proven / isolation-UNVERIFIED` because of the shared network
namespace — NOT `SKIPPED-install-bunker`: host, credential and install path all exist, and installability was
already proven (fresh-install cell OK: duckdb-2.0.0 / pyyaml-6.0.3 / task-router-0.2.0).

**Judging decision:** no GitReins task and no judge ran — this is a bookkeeping-only fire with no row of its own to
bind a verdict to (sibling judges share this checkout and must be serialised). The gate that did run is the repo's
own pre-commit hook (`core.hooksPath=.githooks`) plus `boardctl validate` above. Verdict unchanged:
PROMISING-BUT-ROUGH. Nothing filed, nothing left dirty, product code untouched, repo visibility and permissions
untouched.

### 2026-11-09d — DUPLICATE FIRE (fourth delivery) | tick=task-router-dogfood-2026-11-09-12-54-05 (run 42d)

Fourth dispatch of a tick id already worked three times (run 42 committed `0ddfc606`, run 42b `f2bd9981`, run 42c `68ee7bf4`).
Both duplicate surfaces hit before any discovery: log body `grep -c '^#\+ .*task-router-dogfood-2026-11-09-12-54-05'` = 3 (run 42,
42b, 42c headings) and commit-subject `git log --oneline --fixed-strings --grep=<tick-id>` = 2 (`f2bd9981`, `68ee7bf4`, both naming
the clock suffix). Per the duplicate-fire rule the deliverable is this fire's own read-only proof plus this line — no re-measurement,
no arm, no new row. Four dispatches of one tick id is scheduler duplicate-dispatch evidence, raised in chat, not a board row.

**Re-verified this fire, fresh commands (HEAD-bound, scratch `tr-df-20261109-1254-r4-fire4`):** `git fetch origin main` then
`git rev-list --left-right --count HEAD...origin/main` = `0\t0`; HEAD = origin/main =
`68ee7bf4f92259b46725568a30a8f003561904a2`. No Git operation marker: `REBASE_HEAD`/`MERGE_HEAD`/`CHERRY_PICK_HEAD`/`REVERT_HEAD`/
`index.lock`/`rebase-merge`/`rebase-apply` all absent; `git status --short --untracked-files=no` shows only a sibling's
`.gitreins/tasks.yaml`, left untouched.

**Arm decision — none earned, product surface did not move.** `git diff --name-only d9130116..68ee7bf4` (run 42's measured SHA →
now) names only records — `.coding-hermes/board/{tasks,events}.jsonl`, `.coding-hermes/dogfood-log.md`,
`docs/dogfood/2026-11-09-{integration,diagnostics}.md`, `skills/task-router-usage/SKILL.md` — all written by runs 42/42b/42c.
The product-path diff over `task_router tests scripts data Makefile pyproject.toml README.md docs/skills` is EMPTY, so no
documented user-visible surface moved and no un-owned half can exist. Re-timing would only re-measure run 42's subsecond numbers
(spawn 0.232 s, validate 0.124 s, HTTP verify 2.1 ms) that a user cannot feel.

**Board proof (working tree byte-equal to committed blobs):** 493 rows / 996 events, `git status --short -- .coding-hermes/board/`
silent, `jq -r .id | sort | uniq -d` = 0 duplicate ids, `QA-TASKROUTER-22` present exactly once (`pending`) with exactly one
`task_created` event. Unchanged from run 42c, as expected for a fire that wrote nothing.

**Validator (the gate that actually ran):** `boardctl -C /home/kara/task-router validate` → `RESULT: FAIL (448 error(s), 565
warning(s))` / `boardctl: validation failed` — byte-identical standing counts to runs 42/42b/42c (whole-board non-ascending
`events.jsonl` id debt, pre-existing), with ZERO lines mentioning `QA-TASKROUTER-22`: no new lint class, no new harm.

**Open-row premise liveness (anchor probed, not re-measured):** `QA-TASKROUTER-22` (pending, P2) cites `task_router/cli.py:147-181`;
at `68ee7bf4` the anchor is LIVE at exactly the cited lines — `cli.py:169 candidates.extend(_parents(os.path.abspath(os.getcwd())))`
runs before the package-dir candidate, and `_data_dir()` at `cli.py:245`; `task_router/cli.py` sha256
`fde44383…6a67e` is byte-identical to the file that reproduced the defect. Reproduction carried forward. `QA-TASKROUTER-14` and
`TR-1000976681059246` likewise carried forward on a byte-identical product tree.

**Install leg — not launched this fire; census restated, not escalated.** `bunker status --server bunker-mvp` → ONLINE, version
0.2.1, uptime 3d10h38m, agents 5/50 (none created or destroyed by this fire), `/tmp: private (per-session pam_namespace instance)`,
`Net mode: shared — host network namespace … NOT tenant isolation`, Disk 43%, Docker 11 containers, 20 orphan keys. Transport
checked independently of the client's exit status: `curl -s -o /dev/null -w '%{http_code}'` → `404` on
`http://100.115.67.116:19090/health` and `404` on `:18080` (live daemon; `000` would be down). `BUNKER_QA_SERVER=bunker-mvp
bunker-qa.sh status` → `bunkerd=active docker=yes act=no uidmap=yes`. A launch now would grade `install-proven /
isolation-UNVERIFIED` because of the shared network namespace — NOT `SKIPPED-install-bunker`: host, credential and install path all
exist and installability was proven by run 42's fresh-install cell (duckdb-2.0.0 / pyyaml-6.0.3 / task-router-0.2.0).

**Judging decision:** no GitReins task and no judge ran — bookkeeping-only fire with no row of its own to bind a verdict to (sibling
judges share this checkout and must be serialised). The gate that did run is the repo's own pre-commit hook (`core.hooksPath=.githooks`)
plus `boardctl validate` above. Verdict unchanged: PROMISING-BUT-ROUGH. Nothing filed, product code untouched, repo visibility and
permissions untouched.

---

## run 43 — tick `task-router-dogfood-2026-11-12-13-41-25` (2026-11-12 13:41Z, executor: hand-run of skill `coding-hermes-dogfood`)

**Verdict: PROMISING-BUT-ROUGH.** The CLI is genuinely usable — `router spawn --effort <minimal|low|default|high|max>` answers in
well under a second, rejects garbage effort values, and `router status` / `GET /resolve` behave. Four findings came out of USING it,
not from reading tests: two of them are silent-wrong-answer classes a user would never see as an error.

**Filed (4 rows, ids minted by `board_next_id.py`, 515 → 519 board lines):**
- `TR-1000976681059252` (P1) two breaker planes. `router spawn` reads `~/.local/share/task-router/circuit-state.json`
  (346 B, `pairs={}`, zero `open_until`, two Sept fixtures) while `:9092` and `scripts/router_spawn.py` read
  `~/.hermes/model-router/circuit-state.json` (3.85 MB, 5 open breakers). Caught live: at 13:5xZ the CLI named
  `xkiro/openai/gpt-6-luna` while the service skipped it — that pair was `api_down` 13:32:30Z→14:02:30Z. After expiry all
  three entry points agreed again, so the divergence is intermittent and silent.
- `TR-1000976681059253` (P2) `GET /resolve` silently drops effort: `?effort=high`, `?reasoning_effort=high` and a POST body
  all return 200 with `effort={requested:null,source:absent}`, no warnings, chain identical to the no-effort call
  (`scripts/router_server.py:1003-1076` never passes `--effort`).
- `TR-1000976681059254` (P2) served plane is a day-old boot: `:9092`/`:9391` started Nov 11 14:31, the effort exporter landed
  `db40f5ba` at 02:37 -0500 today → `curl :9092/metrics | grep -c effort` = **0** vs **354** from a fresh HEAD server on `:19092`.
  `/health` says ok either way, and `/metrics` carries no build/version label, so nothing distinguishes stale from current.
- `TR-1000976681059255` (P2) install leg dies after the fresh-install cell: `COLLECT-ADOPT reason=recent tick-death-orphan
  agent=c688aa9c` / `AGENT-GONE rows=7` — tests/ui never ran and no per-cell SKIPPED rows explain the gap.

**Not filed (deliberately):** no PERF row. `hyperfine -w 2 -r 8` on `router status` and the headline `router spawn` put every
interactive operation inside tolerance and `GET /resolve` answered in tens of ms; nothing a user would feel.

**Install leg — install PROVEN, battery incomplete (not a SKIPPED row).** `bunker-qa.sh launch` on bunker-mvp gave agent
`c688aa9c`; ledger `/tmp/bunker-qa-evidence-20261112T135003Z-4101880.jsonl` records `launch OK`, `toolchain-bootstrap OK` ×5
(go 1.27.4, venv+pytest, gcc/g++, make 4.3, jq 1.8.2) and `fresh-install OK` — *Successfully installed duckdb-2.0.0
pyyaml-6.0.3 task-router-0.2.0* on a clean host. Then the agent vanished before the test leg. `collect c688aa9c` →
`COLLECT-FAIL no-launch-record` (the record is keyed by evidence path, not agent id — 10 minutes of the tick lost to that);
`collect --evidence <ledger>` → the AGENT-GONE result above. Installability is therefore proven, the rest is filed as a row.

**Write-proof:** `tasks.jsonl` 515 → 519; `boardctl validate .coding-hermes/board` → `RESULT: FAIL (458 error(s), 603 warning(s))`,
identical to the same counts on a copy of the committed HEAD board (`validate-baseline.sh`), and zero lines mention my ids —
the standing red is pre-existing `events.jsonl` id-order debt, my rows added no new lint class. Trail + bunker ledger committed
to `.coding-hermes/evidence/DOGFOOD-2026-11-12-134125{,-bunker.jsonl}`. Product code untouched; repo visibility/permissions untouched.

### 2026-11-12 (run 44 continuation) — tick `task-router-dogfood-2026-11-12-13-41-25`

Continuation of the same tick after the product tree advanced from `c98efd14` to canonical `af84c2e6`; this was not a duplicate fire. A fresh isolated clone installed with `pip install -e .` in 1.37s and DuckDB in 0.86s. `router seed --allow-unsatisfiable` completed in 12.80s, `router validate --json` returned `valid=true`, and `router spawn task-router --effort low|high|max --format json --quiet` returned non-empty heads with matching effort, `source=registry.json`, and `fallback_used=false`. Unknown `--effort bogus` remained fail-open (rc 0 plus an explicit stderr warning and effort-absent result); no row was filed for that behavior.

Performance: headline spawn cold 0.06s at loadavg `3.31 4.26 4.97`; warm `hyperfine --warmup 2 --runs 6` = 62.4ms ± 2.6ms. Nothing user-noticeable; no PERF row or profile.

The served `:9092` process still reported `stale=true` with loaded commit `6cbc6aefa573`, and `GET /resolve?project=task-router&effort=high` still returned `effort.requested=null`, re-proving existing rows `TR-1000976681059253` and `TR-1000976681059254`; no duplicate rows were filed. The earlier circuit-plane finding `TR-1000976681059252` remains owned by its pending row.

Required install leg was attempted via `PATH=/home/kara/.hermes/scripts:$PATH BUNKER_QA_SERVER=bunker-mvp bunker-qa.sh launch /home/kara/task-router`; bunker 0.3.0 refused before spawn because `~/.bunker/config.yaml` is absent and no server is configured. This is an explicit skipped harness leg, not a silent pass or a product install failure. `TR-1000976681059256` was minted by `board_next_id.py` after an exact-id zero-count preflight and records the blocker. Local compensating install evidence is in `/home/kara/.hermes/cache/scratch/tr-df-20261112-134125-r2`.

Left behind: `docs/dogfood/2026-11-12-run44-integration.md`, `docs/dogfood/2026-11-12-run44-diagnostics.md`, this log section, the usage-skill addition, and board row `TR-1000976681059256` with one task-created event. Board validator remains red at 458 errors / 603 warnings from standing mixed event-id ordering debt; the new row adds no reported error. Product code, visibility, permissions, scheduler state, and credentials were untouched.

Verdict: PROMISING-BUT-ROUGH.

## Run 45 — 2026-11-12 (tick `task-router-dogfood-2026-11-12-13-41-25`, second fire)

**Verdict: PROMISING-BUT-ROUGH.** The product works when used and cannot be trusted when read.

Feedback loop walked for real this fire: fresh `git archive` of HEAD `65fab925` → documented seed →
`router spawn` / `validate` / served `/resolve`. Bunker install leg launched (agent `8ca717de`) and
died at `collect` after the fresh-install cell (2 of 2 attempts) — recorded as failed, not skipped.

The finding that matters: at the same commit the two named CI tests **fail in CI and pass locally**.
Reproduced deterministically — unseeded tree `5 passed`; run the exact CI seed step
(`ROUTING_ALLOW_UNSATISFIABLE=1 python3 -m scripts.router_seed`, `ci.yml:110-113`) and the same tests
fail exactly as CI reports. Cause: the seed appends to the **tracked** `data/tables/model_tier.jsonl`
(844,422 → 863,968 bytes; every other table byte-identical), so CI validates rows no committed tree
contains. Hash-order and missing-registry were ruled out experimentally.

Perf (Step 2b): cold CLI spawn 0.25–0.26 s at 74 MB RSS; warm served `/resolve` 0.273–0.302 s over
six calls; warm `router validate` 0.02–0.03 s at 17 MB RSS, on a host at loadavg 6.61/16 cores.
Nothing slow enough for a user to feel → **no PERF row filed**; the 10x gap between served `/resolve`
and the CLI's registry read is recorded as an observation only, unprofiled, because a quarter second
is not discomfort.

Filed: `TR-234-R2` (golden heads vs seeded corpus, main red at `65fab925`, recur of `TR-234`),
`TR-1000976681059257` (seed mutates a tracked data file → CI/dev corpus divergence),
`TR-1000976681059255-R2` (bunker install leg died again, recur of `TR-1000976681059255`),
`TR-1000976681059258` (`boardctl validate` red on pristine `origin/main`, 458 errors / 603 warnings,
hook in warn-mode → duplicate-id guard cannot block). Plus an `audit` event on `TR-403`: its premise
guard `test_corpus_is_effort_honest_today` now fails because the seeded corpus gained measured `high`
cells, so closing `TR-403` without touching the assertion leaves main red.

Not re-filed (owned elsewhere): seed refusal without `--allow-unsatisfiable` → `TR-384`; served
`/resolve` ignoring `effort` → `TR-1000976681059254`; `--effort bogus` fail-open → accepted in run 44.

Left behind: `docs/dogfood/2026-11-12-run45-integration.md`,
`docs/dogfood/2026-11-12-run45-diagnostics.md`, this entry, a run-45 section in
`skills/task-router-usage/SKILL.md`. No product code, board semantics, visibility, permissions,
scheduler state or credentials touched.

## Run 46 — 2026-11-15 (tick `task-router-dogfood-2026-11-15-15-59-32`, executor: hand-run of skill `coding-hermes-dogfood`)

Target `/home/kara/task-router` at `326d36ec` (main, parity 0/0, clean tree), host 16 cores loadavg
`3.51 5.05 8.35`, root fs 93% used. Hermetic `git archive` of HEAD for the CLI leg; the live
read-only router on `127.0.0.1:9092` for the HTTP leg.

**Verdict: PROMISING-BUT-ROUGH.** Every modern surface works when driven — `router spawn` resolves a
priced head in 198 ms warm (190 ms cold, 49.8 MB), `router decide` mints a receipt that binds to
(parent_run, step, generation) and rejects a tampered head, and the served `/resolve` answers 200 in
~300 ms. What a consumer cannot trust is the documentation over the deployment: the module that
documents the decision surface still advertises a read-only path the server deliberately refuses.

This fire: install (venv + `pip install -e .` + duckdb), seed (refusal owned by `TR-384`, then
`--allow-unsatisfiable`), `validate`/`status`/`spawn`/`decide`/`decide --verify` (+ tamper),
`decide --init-receipt-key`, served `/health`, `/resolve` low+high, `/gaps`, `/listings/models`,
`/openapi.json`, `POST /decide` (404 with a good hint), `POST /api/v1/execution-decision` (403
read-only), `POST …/verify` (no key required, correctly `ok=false`).

**The finding that matters:** `scripts/router_decision.py:30` sells the decision POST as
"read-only mode OK", but `scripts/router_server.py:1109` + the allow-list at `1374-1377` refuse it
403 before auth because the seam appends an issuance record (`:1368`, H1-F4). A foreman building the
HTTP decision client from the module contract wires it to a read-only router and reads the refusal as
a credential problem. Filed `TR-1000976681059260`.

**Also filed — a non-reproduction that protects a worker from a false fix:** a clean export seeded
with `--allow-unsatisfiable` leaves **32/32** `data/tables/*.jsonl` byte-identical, and
`validate`→`status`→`spawn`→`decide` change none of them; a refused seed writes no registry at all.
So the premises of the pending `TR-1000976681059257` and the completed `TR-1000976681059248` no
longer hold at this HEAD. The two-table delta I did see lived only in the long-lived pass1 tree (after
a bare seed preceded the flagged one) and is **unattributed**. Filed `TR-1000976681059261` so nobody
"fixes" a clean seed; the delta is handed over as a bisect target.

**Install leg: SKIPPED, explicitly.** `bunker-mvp` (97%) and `bunker-las-02` (100%) both refuse at the
94% disk admission gate; `bunker-las-01`, `bunker-las-04`, `cube-las-00` are unreachable. Zero cells,
no agent, no evidence file — filed `TR-1000976681059255-R3` (recur of the install-leg family; distinct
from `-R2`, which died at collect after an agent existed). Fleet disk hygiene, not a product red.

Perf: cold `router spawn` 0.19 s / 49.8 MB; warm `hyperfine` **197.9 ms ± 9.4 ms**; served `/resolve`
300/299/317/296/291/300 ms; `/health` 189/125/131 ms. Nothing a user would feel → **no PERF row**.
Observation only: served `/resolve` costs ~100 ms more than the CLI's in-process resolve.

Left behind: `docs/dogfood/2026-11-15-run46-integration.md`,
`docs/dogfood/2026-11-15-run46-diagnostics.md`, a run-46 section in
`skills/task-router-usage/SKILL.md`, this entry, and rows `TR-1000976681059260`,
`TR-1000976681059255-R3`, `TR-1000976681059261` (board 527 → 530, each id free-checked and unique).
No product code, no existing row's status, no visibility, permission, scheduler state or credential
touched.

## Run 46b — 2026-11-15 (second fire of tick `task-router-dogfood-2026-11-15-15-59-32`; records-only, install leg resolved)

**Dispatch identity first.** The scheduler row for this tick reads `status=failed`,
`spawned_at=2026-11-15T10:59:32-05:00`, `completed_at=11:49:48-05:00`, error "gateway 502". Run 46's
commit `459fc391` landed at **11:56:19-05:00** — six and a half minutes *after* the tick was closed
failed. So this fire is a post-close re-dispatch of an id that already ran to completion, not a new
run. That is why everything below is a re-proof or a resolution, never a re-measurement of unchanged
bytes.

**The product did not move.** `git diff --name-only 326d36ec..HEAD` over the positive product
allowlist (`task_router scripts tests data registry.json pyproject.toml Makefile build dist
monitoring outcome-probes snapshots scripts…`) = **0 files**. What moved is records only:
`.coding-hermes` (2), `docs` (2), `skills` (1). Every run-46 number therefore stands byte-for-byte.

**Install leg: NOT skipped this fire — and it passed.** `bunker-mvp` measured **85%** (126.7/149.9 GB)
at 17:08Z, inside the 94% admission gate that refused the same host at 97% in run 46; `bunkerd=active
docker=yes uidmap=yes act=no`. `bunker-qa.sh launch /home/kara/task-router --server bunker-mvp` →
agent `c7d08d97`.

- `fresh-install` **OK** at 17:16:00Z: `Successfully installed duckdb-2.0.0 pyyaml-6.0.3
  task-router-0.2.0` from `pip install -e .[dev]`. First non-skipped install grade in five fires.
- The harness emitted `no artifact expected` for that cell, so I exercised the entrypoint myself on
  the fresh agent: `~/tools/venv/bin/router spawn task-router --format json` answers `head = xkiro /
  openai/gpt-6-luna, usd_1m 0.116 (in 0.1 / out 0.5)`. Install → usable binary, not a pip message.

**Fresh-machine test leg: RED, and already owned.** The `tests` cell FAILed `rc=1` at 17:29:37Z;
`pytest -x -q` stopped at 27% on `test_peer_is_loopback_fails_closed`:
`_peer_is_loopback("::ffff:127.0.0.1")` → `False`, expected `True`. The agent's interpreter is
**Python 3.12.3** (`~/tools/venv/bin/python -V`; direct `ipaddress` probe on that agent returns
`False`) — the exact interpreter pending row **QA-TASKROUTER-14** names as known-bad, whose AC already
requires a green `pytest -q tests/` on every README-supported interpreter and prescribes normalising
`ipv4_mapped` at `scripts/router_server.py:5431-5444`. **No row filed:** defect, interpreter and
prescribed fix are unchanged, so a `-R2` would be a bare sibling of the base id. What this fire adds
is that the red is reachable through the *documented onboarding path* on a stock box, and that with
the install leg green it is the only red left there.

**Record-keeping divergence (this lane's own, by exact id).** Run 46 appended
`TR-1000976681059260`, `TR-1000976681059255-R3`, `TR-1000976681059261` to `tasks.jsonl` with **no
`task_created` events** — `grep` of `events.jsonl` for all three is empty, while 293 ids do carry one
and the newest is `2026-11-15T06:24:43Z`. All three exist, are `pending`, and carry acceptance
criteria, so they are dispatchable. Not repaired from a detection fire; disclosed here.

**Board lint unchanged in class.** `boardctl validate` at `459fc391`: `RESULT: FAIL (455 error(s), 590
warning(s))` — the pre-existing events.jsonl descending-id and legacy-shape class (run 45 measured
458/603 on a different tree). No line names any of the three new rows: no new lint class.

**Premise re-proofs.** `git show 326d36ec:scripts/router_decision.py` still advertises
`POST /api/v1/execution-decision` in its header while `READ_ONLY_POST_PATHS` excludes it →
`TR-1000976681059260` holds. `TR-1000976681059255-R3`'s premise ("both reachable hosts refuse at
94%") is **stale as of 17:08Z** — `bunker-mvp` now admits. Not closed here (row status is a foreman's
to change); handed over for reconciliation.

**Perf: re-measured, no finding.** `hyperfine --warmup 2 --runs 8 '.venv/bin/router spawn
task-router --format json'` on the byte-identical tree = **259.0 ms ± 15.2 ms** (user 217.7, sys 40.6)
at **loadavg 14.04**, against run 46's 197.9 ms ± 9.4 ms at 3.61. The delta is host load, not the
product. Nothing a user would feel → **no PERF row**.

**Agent residue and a harness false negative.** `c7d08d97` is left **running** on `bunker-mvp`
(ttl 4h) past the install/tests cells. `bunker-qa.sh collect` wedged on
`AGENT-GONE already-recorded` with the evidence frozen at 7 rows while the agent was demonstrably
alive (`pgrep -c -f qa-run.sh` = 5, 15 evidence rows, no finish marker); worked around with
`bunker pull c7d08d97 qa-evidence.jsonl`. The 15-row set is persisted at
`.coding-hermes/evidence/DOGFOOD-2026-11-15-171454-bunker.jsonl`. That collect() probe defect belongs
to `bunker`, not to task-router, and is not cross-filed from this lane.

**Filed: 0 rows.** Nothing new escaped the surface `QA-TASKROUTER-14` already covers, and the two
residual facts (missing `task_created` events, stale `-R3` premise) are records and board-reconciliation
matters, not product rows. Left behind: this entry and the bunker evidence file. No product code, no
existing row's status, no visibility, permission, scheduler state or credential touched.

## Run 46c — 2026-11-15 (third fire of tick `task-router-dogfood-2026-11-15-15-59-32`; the install leg's ci-pass cell settled, and it settled badly)

**Dispatch identity.** Same already-closed scheduler row (`status=failed`, gateway 502 at 11:49:48-05:00),
third dispatch. HEAD was still `0be54aa7`, tree clean, board 530 rows at fire start. What made this one
different from fire 3: the battery launched in run 46b (agent `c7d08d97` on `bunker-mvp`) was still
executing its act leg when the run-46b record was written, so this fire harvested the cells that had
not yet spoken — and they do speak.

**Install leg, deciding cells (agent `c7d08d97`, 2.0-core CPUQuota, 4 GiB, 14.9 GB disk at 85%).**
`fresh-install` **OK**, `toolchain-bootstrap` **OK**, `lint`/`upgrade`/`docker-deploy` **N/A**,
`tests` **FAIL**, `ci-pass` **FAIL**. Both failures are real, and they are different defects:

- `tests` FAIL `rc=1`, 17:29:37Z: `pytest -x -q` stopped on
  `test_metrics_endpoint.py::test_peer_is_loopback_fails_closed` — **856 passed, 10 skipped, 1 failed
  in 816.16s**. Agent interpreter Python 3.12.3; `ipaddress.ip_address("::ffff:127.0.0.1").is_loopback`
  returns `False` there. Owned by pending `QA-TASKROUTER-14` (and its `-R2`). No third row.
- `ci-pass` FAIL 18:22:38Z on **both legs**, and the act leg is the new information.

**The act leg is arithmetically unpassable on this agent, not unlucky.** `ci.log`: act starts
17:29:44Z, six steps green — `actions/checkout@v4` 1.18s, *Router state plane at the default path
(ci-mirror)* 0.12s, `actions/setup-python@v5` 9.31s (3.11.18), *Install test deps* 4.63s, *Seed
registry* 35.24s — then **`Full test suite (pure JSON — no duckdb needed)` ran 38m3.34s** and was cut
by the driver budget: `ci_rc=124`, `BUNKER_QA_ACT_TIMEOUT=2400`, "context canceled", "Job failed".
38m3s of a 40m budget spent inside one step that had not finished.

The budget is short by arithmetic, measurable on this same box:

| measurement (same agent, same tree) | tests | wall | rate |
|---|---|---|---|
| `tests` cell `pytest -x -q` | 866 | 816.16s | 1.061 /s |
| `native.log` fallback suite | 866 | 773.12s | 1.120 /s |
| repo, `.venv/bin/python -m pytest --collect-only -q` | **3150 collected** | — | — |

3150 / 1.061 = **2969s ≈ 49.5 min**; 3150 / 1.120 = **2813s ≈ 46.9 min**. Needed: ~47–49.5 min.
Applied: 40 min. Hosted CI at this SHA takes 28m51s (`QA-TASKROUTER-20`). Every run of this leg loses
7–9.5 minutes it never had. That is a harness-budget defect, and it is now a number rather than a hunch.

**Filed: 1 row.** `QA-TASKROUTER-20-R2` (recurrence of pending `QA-TASKROUTER-20`, minted with
`board_next_id.py … --recur`, not hand-chosen; free-checked `grep -c` = 1 line; priority P3, status
pending) carrying the kill at 38m3s/rc=124, the two throughput samples, the 3150-test collection, and
AC that requires either a settled verdict or the printed arithmetic in the cell detail. Board 530 → 531.
No existing row's status touched; no product code touched.

**Board lint: unchanged class, one more error than run 46b.** `boardctl validate` after the append:
`RESULT: FAIL (455 error(s), 591 warning(s))`. The same files exported from `HEAD` validate to
**455 error(s)** in an isolated directory, so **the append added 0 errors**, and no error line names the
new row. This is the pre-existing events.jsonl descending-id class already owned by pending
`TR-1000976681059249` (filed when it stood at 415). Not re-filed; recorded here.

**Residue closed instead of inherited.** `c7d08d97` was **destroyed** after harvesting (daemon archived
the 8.8 GB home before delete, archive verified by the daemon). Left in flight and disclosed: the chaos
cell had not started when the deciding cells had already graded the battery `FAIL`, so the archived
battery is 19 evidence rows, not a full-cell set.

**Left behind:** this entry; `.coding-hermes/evidence/DOGFOOD-2026-11-15-1822-bunker-battery.jsonl`
(19 rows) plus the three verbatim cell logs `…-ci.log`, `…-native.log`, `…-tests.log`; row
`QA-TASKROUTER-20-R2`. No product code, no existing row's status, no visibility, permission, scheduler
state or credential touched. `bunker-qa.sh collect` remains wedged (`AGENT-GONE already-recorded` while
the driver was alive) — worked around with `bunker exec`/`bunker pull`; that probe defect belongs to
`bunker`, not to task-router, and is not cross-filed from this lane.

## Run 46d — 2026-11-15 (fourth fire of tick `task-router-dogfood-2026-11-15-15-59-32`; records-only — every leg already closed, verified rather than re-walked)

Target `/home/kara/task-router`. `git fetch origin main` then
`rev-list --left-right --count HEAD...origin/main` = **0 0**; HEAD `a5f17e64`, clean tree. The log already
carries run 46, 46b and 46c as fires of **this same tick id** (`grep -c` = 3 before this entry), so this is
a fourth delivery of an id worked to completion three times. Per the skill, a duplicate fire owns
provenance repair, residue teardown and the report — not a product re-walk — and the gate for that is
whether product bytes moved.

**The product did not move.** `git diff --name-only 0be54aa7..HEAD` (run 46's measured SHA → HEAD) is
7 files, all under `.coding-hermes` (4 evidence, 2 board, 1 dir record). Zero files in
`task_router scripts tests data registry.json pyproject.toml Makefile`. No arm earned, no unchanged bytes
re-timed.

**The earlier fires' prose was checked against its own evidence, not inherited.** Their artifacts exist
and are git-tracked: five evidence files under `.coding-hermes/evidence/`
(`DOGFOOD-2026-11-15-171454-bunker.jsonl`, `…-1822-bunker-battery.jsonl`, `…-1822-ci.log`,
`…-1822-native.log`, `…-1822-tests.log`), `docs/dogfood/2026-11-15-run46-integration.md`,
`docs/dogfood/2026-11-15-run46-diagnostics.md`, `skills/task-router-usage/SKILL.md`. Reading them:

- `…-1822-tests.log`: `1 failed, 856 passed, 10 skipped, 7 warnings in 816.16s` — the quoted rate.
- `…-1822-native.log`: `773.12s` for the same count — the second throughput sample.
- `…-1822-ci.log`: `❌ Failure - Main Full test suite (pure JSON — no duckdb needed) [38m3.337653725s]`
  then `context canceled` — the kill, verbatim.

The one number in `QA-TASKROUTER-20-R2` that did **not** come from the agent is the collected-test count,
so it is the one worth re-deriving: `.venv/bin/python -m pytest --collect-only -q` on this host reports
**3150 tests collected in 1.57s**. 3150 / 1.061 tests/s = 2969 s ≈ **49.5 min** against
`BUNKER_QA_ACT_TIMEOUT=2400`. **The row's arithmetic holds.** Nothing in it needed correcting.

**Row pairing — one repaired chain, one known-open class, neither touched.** `QA-TASKROUTER-20-R2` has
exactly **1** row in `tasks.jsonl` and **1** `task_created` event in `events.jsonl`: 46c's append is a
complete pair. The three run-46 rows (`TR-1000976681059260`, `TR-1000976681059261`,
`TR-1000976681059255-R3`) still carry **no** creation event — re-verified by subtraction over the whole
board: **531 unique row ids, 264 with a `task_created` event, 267 without**, and all three are in the
missing set. Not repaired here: this lane's brief forbids board-state changes beyond filing, and the
class (validator red / warn-only hook) is already owned by pending `TR-1000976681059249` and
`TR-1000976681059258`. Disclosed again rather than silently re-filed.

**Residue: closed by 46c, confirmed by me — and one proxy trap avoided.** `bunker audit list --server
bunker-mvp` shows `DestroyAgent c7d08d97 ok` at `18:31:14Z`, and `bunker info c7d08d97 --server
bunker-mvp` now answers `not_found`. Trap worth recording: `bunker info c7d08d97` **without** `--server`
resolves against `bunker-las-03` and prints the identical `not_found` — a not-found on the wrong host is
not evidence the agent is gone, only that the CLI has a default server.

**Observed, unowned, deliberately not touched:** agent `6c831765` on `bunker-mvp` (4.0 cores / 4.0 GB,
created `2026-11-15T16:57:09Z`, TTL to `20:57:09Z`) holds `qa-run.finished`, `qa-run.log`,
`qa-evidence.jsonl` and `qa-logs-2287223` with `pgrep -fc '[q]a-run.sh'` = **0** — an idle, finished
battery. No record in this repo claims it (it predates run 46b's `17:08Z` launch, and run 46 launched no
agent at all), so it is not this lane's residue; destroying another lane's agent would be a destructive
act on evidence I cannot attribute. Left for TTL expiry and named here so the next fire does not
re-diagnose it. Host state at the same moment: `bunker status --server bunker-mvp` ONLINE, disk
**83% (125.1/149.9 GB)**, 3/50 agents, 20 orphan keys.

**Install leg: settled three fires ago, and not re-run — never silently passed.** fresh-install OK,
tests FAIL on the `::ffff:127.0.0.1` interpreter case (`QA-TASKROUTER-14`), ci-pass FAIL killed by
budget (`QA-TASKROUTER-20-R2`). `bunker-mvp` measures 83% tonight, still inside the 94% admission gate,
so `TR-1000976681059255-R3`'s premise ("both reachable hosts refuse at 94%") is **stale for the second
time** — a handoff for reconciliation, its status untouched.

**Board lint: error count identical, warning count is not a usable delta.** `boardctl validate` at
`a5f17e64`: `RESULT: FAIL (455 error(s), 590 warning(s))`. Error count matches 46b (455) and 46c (455);
the warn count has now printed 590 / 591 / 590 across three reads of the same tree, so only the error
count survives as a delta. `grep -c` of error lines naming `QA-TASKROUTER-20-R2`, any 2026-11-15 row or
`duplicate` = **0**. Class unchanged, owned by `TR-1000976681059249` / `TR-1000976681059258`.

**Perf: no finding, and no new number.** Product bytes are identical to the last measurement on this
tree; re-timing them at loadavg `12.44` would measure the host, which 46b already isolated (259.0 ms
± 15.2 at load 14.04 vs 197.9 ms ± 9.4 at 3.61). Subsecond operations nobody would feel — no `PERF-`
row, because filing one would devalue the real ones.

**Verdict: unchanged — PROMISING-BUT-ROUGH** (run 46's standing verdict; this fire produced no product
evidence to move it). Time-to-first-success **not measured this fire** — records-only by construction,
and a number carried from an earlier fire would be exactly the kind of inherited figure the skill
forbids.

**Filed: 0 rows. Left behind: this entry only.** No product code, no existing row's status, no
visibility, permission, scheduler state or credential touched.

---

## run 46e — 2026-11-15T18:59Z — skill-driven EXECUTOR fire: real use on a fresh clone

Fire 6 of tick `task-router-dogfood-2026-11-15-15-59-32`. Fires 3–5 were records/arithmetic work on run 46's
numbers; this fire used the product, from a machine-state that had never held it.

**Fresh-machine leg, and it produced two findings.** `git clone` of `origin/main` (**5ce46384**) into scratch:
**4 s**. `uv venv` + `UV_LINK_MODE=copy uv pip install -e '.[dev]'`: **5 s**. `router --help`: rc 0. Then I ran
`README.md:34-46` verbatim against a clean `TASK_ROUTER_HOME`:

- `router seed` → **rc 1**, `Seeding REFUSED: … add a routable lane for the categories above, or re-run with
  --allow-unsatisfiable` (blocked capability **math levels 0..5**; its only holder `ollama-cloud/qwen3.5:397b`
  tier 5 is disabled and unpriced). `registry.json` is therefore never written, and `router validate` → **rc 1**
  on `registry.exists`.
- **README:42-45 never says the bare command can refuse**, and `--allow-unsatisfiable` appears only in
  `skills/task-router-usage/SKILL.md:43`. The first documented command of the quickstart fails on a clean
  checkout and the recovery path lives outside the README → **filed `TR-1000976681059263`** (P2).
- With the flag: `router seed --allow-unsatisfiable` rc 0 in **17 s** (registry.json **7.97 MB**, 100,905
  `metrics.jsonl` lines), `validate` rc 0, `spawn` rc 0. **Time-to-first-success on a fresh clone = ~27 s**
  (4 + 5 + 17 + <1 + <1) — and **blocked at step 1** for a user who does not know the flag. That is the first
  hard TTFS number this lane has measured end to end; earlier fires explicitly refused to inherit one.

**The text renderer lies by omission, and this is the surface a human reads.** Same tree, isolated home:
`router spawn my-project --format json --quiet` reports `chain` length **71** and **14** exclusions
(68,926 bytes / 2,568 lines). `router spawn my-project --format text` prints HEAD, exactly **5** hop lines, all
**14** `EXCLUDED` lines, and stops at **21** lines / 3,236 bytes — no ellipsis, no "of 71", no way to ask for the
rest (`router spawn --help` exposes no `--all` / `--full` / `--limit`). Cause is a literal slice:
`scripts/router_spawn.py:5643` `for c in r.get('chain', [])[1:6]:`, while exclusions at `:5646` print in full.
A user reading the compact view concludes `my-project` has five fallbacks; it has seventy-one → **filed
`TR-1000976681059262`** (P2). This is the render-layer twin of the silent-omission class the board already
tracks (TR-081), and it was invisible to every previous fire because nobody ran the text format and counted.

**Perf: measured, not user-noticeable, no PERF row.** `router spawn my-project --format json --quiet`, repo
venv, isolated home: cold **0.49 s**, warm **0.43 / 0.41 / 0.39 s**, maxrss **75,336 kB** — while re-reading a
**7.97 MB** `registry.json` and emitting **68,926 bytes**. Nothing here is slow enough that a user would notice,
so filing a `PERF-` row would devalue the real ones; recorded as a number only. The payload asymmetry is the
finding above, not a latency finding.

**Install leg: settled, cited, not re-run — never silently passed.** `bunker status --server bunker-mvp`:
ONLINE, disk **83 % (125.1/149.9 GB)**, **3/50** agents — still inside the 94 % admission gate, so
`TR-1000976681059255-R3`'s "both hosts refuse" premise is stale for the third read and its status is untouched.
Today's cells in `.coding-hermes/evidence/`: `DOGFOOD-2026-11-15-171454-bunker.jsonl` and
`DOGFOOD-2026-11-15-1822-bunker-battery.jsonl` — fresh-install **OK** (duckdb 2.0.0, pyyaml 6.0.3,
task-router 0.2.0), tests **FAIL** (already owned by `QA-TASKROUTER-14`), act ci-pass killed by budget
(`QA-TASKROUTER-20-R2`). No `.logs` directory was collected for the 18:22 battery, so the tests cell cannot be
attributed past its verdict — noted, not re-filed; the recurrence chain already runs to `-R4`, a fifth sibling
would be noise.

**Board writes verified, not asserted.** `boardctl create` appended both rows; `grep -c` of each id in
`tasks.jsonl` = **1**; their events are `…052 → …053 → …054`, ascending and paired (the run-46 trio's
missing-event defect does not repeat here). `boardctl validate` on **HEAD** and on the working tree both report
`RESULT: FAIL (455 error(s), 590 warning(s))` — **identical**, so my two rows added zero errors; `0` error lines
name either new row. The class is owned by `TR-1000976681059249` (415 → 455 errors since it was filed) and
`TR-1000976681059258`; disclosed, not re-filed.

**Verdict: PROMISING-BUT-ROUGH**, now with specifics instead of impressions — a stranger can install it in
4 + 5 seconds and reach a routable answer in ~27 s, but the documented first command fails and the human-readable
spawn view under-reports the chain by 66 hops without saying so.

**Filed: 2 rows (`TR-1000976681059262`, `TR-1000976681059263`). Left behind: this entry,
`.coding-hermes/evidence/DOGFOOD-2026-11-15-1859-taskrouter-46e.jsonl`, and
`docs/dogfood/2026-11-15-run46e-{diagnostics,integration}.md`.** No product code, no existing row's status, no
visibility, permission, scheduler state or credential touched.

## run 46f — 2026-11-15T20:15Z — skill-driven EXECUTOR fire: first real use of `router chain-run`

Fire 46f of tick `task-router-dogfood-2026-11-15-15-59-32`, measured at HEAD `b6731033` (product tree identical
to 46e's `5ce46384` — the diff is records and docs only). Fires 46/46b–46e covered install, seed and `spawn`; this
one used the command a user actually wires into their own loop, chosen because it had **0** mentions in this log
and **0** use rows on the board.

**The happy path is real.** A caller that fails only on hop 13 walked 13 → 14 and stopped on the first success:
`xkiro/openai/gpt-6-luna` rc 1 → `transport-failure`, `xkiro-2/openai/gpt-6-luna` rc 0 → `success=true
final=xkiro-2`, with `ROUTER_HOP`/`ROUTER_PROVIDER`/`ROUTER_MODEL` correct per attempt. `attempts[]` carries rc,
latency and error — an earlier suspicion that it did not was checked and dropped rather than filed.

**The failures are all contract failures, and each was reproduced twice.** (1) Five hops failing and
`--max-hops 1` failing both return **rc 0** with `success=false final=null` — `if router chain-run …; then`
deploys on total failure. (2) `scripts/router_chain_run.py:104-106` classifies *every* non-zero caller exit as
`transport-failure`, so a deterministic `exit 3` is replayed across the 71-hop chain — 25,028 ms for 5 hops, ~5-6
min for the full walk — with no `--stop-on-rc`. (3) `README.md:632` says `` `router <cmd>` everywhere` `` while
`chain-run` returns rc 2 outside a checkout and its own message says the `scripts/` tools ship with the checkout,
not the wheel; `spawn`/`status`/`estimate` all returned rc 0 from the same scratch cwd. (4) `outcomes.jsonl` has
2 torn lines (436576, 436577 — line 436577 is a truncated router-proxy prefix spliced onto a hermes row) from
interleaved appends; verified with `jq` per line rather than trusting the stderr notice.

**Perf: this one a user can feel, so it got a row.** Same command, same dir: 1 hop **6,336 ms**, warm
**6,882 / 6,438 ms**, 2 hops **14,050 ms**, 5 hops **25,028 ms**, against a caller command that takes **0.019 s**;
control `--dry-run --max-hops 1` is **413 ms**. cProfile (2 failing attempts, 9.897 s): **954,560** `json.loads`
calls costing **6.091 s** — ≈475k per attempt, the line count of the 413 MB ledger — via
`router_data_cache.py:471-477` from `router_spawn.py:1851(load_outcome_stats)`, even though every resolved hop
already carries an `outcomes` block. The `time.sleep` 2.484 s in the profile is the background `_poll_loop`
thread and is *not* counted in the per-hop number.

**Install leg: settled, cited, not re-run.** Fresh-clone install was measured by 46e on this same product tree
(4 s + 5 s, `router --help` rc 0) and the tree has not changed since; `bunker status --server bunker-mvp`:
ONLINE, 3/50 agents, 0 orphan users/homes, 20 orphan keys, disk 83 % (125.0/149.9 GB) inside the 94 % gate.
Recorded in the evidence artifact — neither a silent pass nor a SKIPPED row.

**Board writes verified, not asserted.** Five rows appended with a run id and the evidence sha256; `grep -c` of
each id in `tasks.jsonl` = **1**; `boardctl validate` on the working tree `FAIL (455 error(s), 590 warning(s))`
against the `origin/main` baseline's `(455 error(s), 591 warning(s))` — same error count, no error line naming
any new id, so the 455 are the board's own pre-existing `events.jsonl` debt.

**Verdict: PROMISING-BUT-UNSAFE-TO-AUTOMATE** — good design and unusually good diagnostics, missing the contract
layer: an exit status a shell can trust, a way to say "do not retry this", and a per-hop cost that does not grow
with operator history.

**Filed: 5 rows (`TR-1000976681059264` P1, `TR-1000976681059265` P2, `PERF-1` P2, `TR-1000976681059266` P3,
`DOC-19` P3). Left behind: this entry, `.coding-hermes/evidence/DOGFOOD-2026-11-15-2015-taskrouter-46f.jsonl`
(8 records: 1 run header + 7 steps), `docs/dogfood/2026-11-15-run46f-diagnostics.md` and `docs/dogfood/2026-11-15-run46f-integration.md`.**
No product code, no existing row's status, no visibility, permission, scheduler state or credential touched.
## run 47 — 2026-11-24 — skill-driven EXECUTOR fire: CLI school re-walk at tip 3231e966 (358-commit delta), dispatch identity + outcomes-store perf

Fire 1 of tick `task-router-dogfood-2026-11-24-19-47-57` (gateway dispatch
2026-11-24 14:48:52 host-local, count 1 incl. this fire). Angles: the 361-commit
product delta since run 46f (seed SAT fix 95896e60, eligibility gate 7b985d91,
TR-366 outcome loops), and `router chain-run`-free CLI paths (spawn/status/
validate/estimate) — chain-run itself was 46f's ground and was NOT re-walked.

**The documented workflow holds at this tip.** Fresh scratch consumer (clone +
uv venv + editable install 1.17 s + duckdb 0.59 s, clean `TASK_ROUTER_HOME` +
`ROUTING_NS`): pre-seed `validate` exits 1 naming `registry.exists` exactly as
README promises; seed now PASSES (79.95 s, rc 0 — run 42's refused-yet-wrote
defect is gone at this tip; clone stayed clean but the seed-cache manifest);
post-seed validate 14/14; `spawn P1_CODING` 20 hops from `registry.json`
(`fallback_used=false`), head xkiro/openai/gpt-6-luna $0.003867/M
plan-effective, eligibility gate naming 526 eligible / 18 unpriced / 131
no-evidence lanes; `status` 0.66 s rc 0; unknown project rc 0 with JSON
`error` (fail-open contract intact).

**Two findings are fresh mechanisms, one is a skipped leg.**
(1) TR-1000976681059308 (P1, reproduced 2x + probe): running the installed
`router` from a cwd whose walk-up reaches `~/.hermes` resolves
`REPO=/home/kara/.hermes` (task_router/cli.py:165-178 — any tree owning
scripts/router_spawn.py wins) and dispatches the Hermes MIRROR's scripts; the
mirror has drifted (36 vs 79 scripts, lifecycle_gate.py missing), so
`router validate` there dies `router: dispatch failed: No module named
'lifecycle_gate'` rc 1 while the identical CLI from `/home/kara` runs 14/14.
Fleet cron cwd is `~/.hermes` — every cron-fired `router` verb grades the
wrong tree. (2) PERF-2 (P2): every CLI `spawn`/`estimate` re-parses
`data/state/outcomes.jsonl` per invocation — warm n=5 5.14–5.75 s, steady
n=3 6.77/5.40/6.95 s and `estimate` 6.18 s at 461,863 rows / 232 MB (store
self-imports on spawn entry via router_store_sync TR-116), vs `ROUTING_
OUTCOMES_FILE`→empty 0.34–0.39 s and fresh-clone-no-store 0.29–0.30 s;
cProfile 464,766 json.loads = 4.76 s, callers router_outcomes.py:849
load_outcome_rows ← router_spawn.py:2516 (quota headroom) + :1851 (outcome
stats). PERF-1's chain-run pathology is now on the mainline one-shot verb,
and the live store is 534.8 MB and growing. (3) TR-1000976681059309 (P3):
fresh-install bootstrap quota-state.json ("all providers OPEN", 30 providers)
omits deepseek-duckbrain-sync, so hop 2 is excluded
`policy-gate-missing-row` on every fresh install. (4) QA-TASKROUTER-27 (P3):
SKIPPED-install-bunker — `bunker-qa.sh launch /home/kara/task-router --keep`
PREFLIGHT FAIL disk 96% > 94% rc 2 (0.88 s; `bunker metrics` read 137.7/149.9
GB = 91.9% at the same time; host ONLINE 10d, 3/50 agents, net-mode shared).
The local documented-install leg itself was re-proven this fire (see above).

**Perf leg summary (skill coding-hermes/coding-hermes-perf):** headline op =
warm `router spawn` with the synced store: **5.4–6.95 s** (n=8 across two
passes) vs **0.29–0.39 s** without the store — a finding users feel, filed as
PERF-2 with the exact commands, both arms' numbers, cProfile pstats
(pprof.out/pcallers.out), and file:line hot path. `status` (0.66 s) and a
no-store spawn (0.3 s) are NOT slow enough to notice; no rows filed for them.

**Install: SKIPPED (explicit row QA-TASKROUTER-27).** No silent pass, no
agent created, nothing to collect or destroy.

Left behind: `.coding-hermes/evidence/dogfood-20261124t1947/` (25 artifacts:
timings, spawn captures, cProfile, wrong-tree A/B + probe, store-sync stamp,
rowcount), `docs/dogfood/2026-11-24-run47-integration.md` +
`2026-11-24-run47-diagnostics.md`, and a "Dogfood run 47" section in
`skills/task-router-usage/SKILL.md`. Rows filed: 4 (2 TR-bug, 1 PERF, 1
QA-TASKROUTER skipped-install). Foreman NOT woken (dogfood lane is read-only
on scheduler state; the project's foreman runs on its own cadence).
No product code, no existing row's status, no visibility, permission,
scheduler state or credential touched.
## 2026-11-24 no-op provenance — delivery 2 (run 47 re-fire; install leg walked) | tick in body

Delivery 2 of tick task-router-dogfood-2026-11-24-19-47-57 — Fire 1's entry is
directly below (gateway dispatches of this tick id:
2026-11-24 14:48:52 host-local fire 1, 2026-11-24 15:39:19 host-local this
fire — raw distinct-timestamp count 2, attributed count 2; no burst, two real
delivery slots ~50 min apart). A repeat dispatch of one label at a zero product
delta is a scheduler duplicate-dispatch event, not a product finding: owning
surface = the coding-hermes scheduler/gateway (repeat dispatch counted in chat
report), deliberately NOT filed to this product board.

**Product delta since the record commit: zero.** Fire 1 landed b77f8b3f (found
unpushed by this delivery — rev-list HEAD...origin/main read `1 0`); the only
files differing b77f8b3f..3231e966 were the record commit's own artifacts
(board, dogfood log, evidence/, docs/dogfood x2, usage skill). This delivery
pushed the stranded record commit (3231e966..b77f8b3f main -> main, repo gates
green: CI gate, board_commit_boundary_gate OK, inv4 PASS; parity now 0 0).
No product file was touched by either delivery.

**Board health at this delivery (mtime-checked):** 593 rows, 0 duplicate ids,
whole-stream jq parse clean; Fire 1's four rows all present + pending
(TR-1000976681059308, PERF-2, TR-1000976681059309, QA-TASKROUTER-27);
`grep -c` on the tick id in the log = 1 before this entry. Scratch evidence
dir from Fire 1 still on disk: .coding-hermes/evidence/dogfood-20261124t1947/
(26 files).

**Residue scan:** no dogfood-residue processes on this host. The two read-only
router servers (127.0.0.1:9092, :9093) + one on :9391, plus the socat tailnet
bridge on 100.97.236.14:9092, are all children of systemd --user (ppid tree
confirmed), started Nov 23 — BEFORE this tick's first dispatch (Nov 24 14:48).
Deployed services, named and left running.

**Install leg: walked this delivery (Fire 1's SKIPPED premise was stale-now).**
`bunker metrics bunker-las-03` reads 173.7/220.6 GB = 78.7% vs Fire 1's
preflight refusal at 91.9% (94% threshold). Per the skill this tick's later
delivery ran the walkable arm: `bunker-qa.sh launch /home/kara/task-router
--keep`, BUNKER_QA_SERVER=bunker-las-03, detached — agent=90365977, evidence
/tmp/bunker-qa-evidence-20261124T204139Z-1517344.jsonl, launched 20:44Z, ttl 4h
agent / 6h orphan. Synced rows (adopted after the launch wrapper died at +4 min
— COLLECT-ADOPT each poll): fresh-install OK ("Successfully installed duckdb-
2.0.1 pyyaml-6.0.4 task-router-0.3.0 [pip install -e .]"), toolchain-bootstrap
9x OK (go 1.27.4, venv+pytest, gcc/g++ wrappers, make, jq, compose plugin,
buildx, node v22.23.4), lint N/A (no linter trigger), tests FAIL rc=1 =
tests/test_tr168_model_uniqueness.py — the QA-TASKROUTER-7 carrier (1 failed, 2547
passed, 17 skipped in 28:25; the failure is subprocess.CalledProcessError
'git show 1fcd9aa:data/tables/models.jsonl' rc=128 on the battery's single-
commit sync tree — harness sync defect owned by pending row QA-TASKROUTER-7,
verified verbatim on the agent log /home/bunker-90365977/qa-logs-2116256/
tests.log; no new row filed for it, no product red).

**Grade: PARTIAL.** At +66 min the battery was still running in its compose
leg (compose.log present, remaining cells ungraded); collect was polled
incrementally (every ~4 min) rather than graded as failed. The agent is left
intact (--keep) for the collector: poll with `bunker-qa.sh collect --evidence
/tmp/bunker-qa-evidence-20261124T204139Z-1517344.jsonl` (adoption works from a
fresh shell — proven 7x this delivery); terminal `COLLECTED`/`EVIDENCE-DIR=`
line completes it; the agent's own 4h TTL reaps it otherwise. Harvest rule for
the next fire: this leg was HARVESTED, not re-launched, and QA-TASKROUTER-27
upgrade (its SKIPPED premise) is what this entry records — status still pending
for the foreman to close ON THE COMPLETED BATTERY, not on this partial.

Perf leg: NOT re-measured — unchanged tree re-driven measures the host (skill
law); PERF-2's numbers stand at the tested tip.

No product code, no existing row's status, no visibility, permission, scheduler
state or credential touched. The one write this delivery owns is this entry
(plus the push of Fire 1's already-committed record above).
## 2026-11-24 no-op provenance — delivery 3 (run 47 re-fire; install battery still PARTIAL — harvested, not relaunched) | tick in body

Delivery 3 of tick task-router-dogfood-2026-11-24-19-47-57. Gateway dispatches
of this tick id (distinct `inbound message` timestamps; gateway.log and
agent.log carry the SAME lines, counted once): 2026-11-24 14:48:52 fire 1,
15:39:19 fire 2, 16:59:44 this fire — all host-local (-05 confirmed by `date`),
~50 min apart, no burst. Raw distinct-timestamp count 3 = attributed count 3;
the count includes this fire, so this is delivery 3.

**Product delta since the record commit: zero.** `git fetch --quiet origin`,
`rev-list --left-right --count HEAD...origin/main` = `0 0` at tip 4baeda19
(delivery 2's record commit, already pushed there); `git diff --name-only
4baeda19..origin/main` empty. Working tree carries only pre-existing untracked
evidence/backup files owned by other lanes (listed, not touched). No product
code changed → the dogfood loop is NOT re-driven (unchanged tree re-driven
measures the host).

**Attribution:** three deliveries of one label at a zero product delta is a
scheduler/gateway duplicate-dispatch event, NOT a product finding — owning
surface = the coding-hermes scheduler/gateway (count stated in the chat
report), deliberately NOT filed to this product board (same ruling as
delivery 2).

**Board health at this delivery (read from disk through the stand-in's
.coding-hermes/board symlink → the board mtime is 2026-11-24 15:09:49, inside
delivery 2's window, i.e. untouched since):** 593 rows, 0 duplicate ids,
whole-stream jq parse clean; statuses 385 complete / 172 pending / 9
superseded / 11 done / 8 blocked / 6 review / 1 closed / 1 in_progress. Fire
1's rows TR-1000976681059308, PERF-2, TR-1000976681059309 and QA-TASKROUTER-27
plus QA-TASKROUTER-7 (the known tests-FAIL carrier) are all still pending for
the foreman.

**Residue scan:** same posture as delivery 2 — no dogfood-residue process from
any delivery of this tick. Running matches are all pre-tick deployed services:
router_server.py read-only listeners 127.0.0.1:9092 (pid 1146547) and :9391
(pid 1775016), started Nov 23, children under the systemd-user tree; socat
tailnet bridges on 100.97.236.14:9090/:9092/:9391/:9095 (pids 1775xxx/3118393,
Nov 23); older standalone python listeners :9099 (pid 2956) and :9095 (pid
3030). Named and left running.

**Install leg: HARVESTED per delivery 2's rule, not relaunched.** Polls of
`bunker-qa.sh collect --evidence /tmp/bunker-qa-evidence-20261124T204139Z-1517344.jsonl`
this delivery sync the row count 15 → 17 → 18; terminal cell statuses are
stable (launch OK agent=90365977, target-binding OK, fresh-install OK, 10
toolchain-bootstrap OK, lint/compose_config/docker_build N/A by trigger
absence, tests FAIL rc=1 = the QA-TASKROUTER-7 harness sync defect, no fresh
product red). The battery is STILL RUNNING at ~+80 min in its compose leg; the
latest synced row is a new `collect INFO` — COLLECT-RETRY attempt=1 stage=probe
reason="state probe returned no state from agent=90365977" — so the collector
probes are retried, no `COLLECTED` terminal line yet. Grade stays **PARTIAL**
with 18 synced rows. Agent 90365977 left intact (--keep), TTL 4h from launch
20:44Z Nov 24 (reaps ~00:44Z Nov 25 unless collected). Next fire: harvest
again, never relaunch; QA-TASKROUTER-27 stays pending for the foreman to close
on a COMPLETED battery.

Perf leg: NOT re-measured — unchanged tree re-driven measures the host (skill
law); PERF-2's numbers stand at the tested tip.

## 2026-11-24 no-op provenance — delivery 4 (records-only re-fire; battery still PARTIAL, probe-dead agent) | tick in body

Delivery 4 of tick task-router-dogfood-2026-11-24-19-47-57. Gateway dispatches
of this tick id (distinct `inbound message` timestamps; gateway.log and
agent.log carry the SAME lines, counted once): 2026-11-24 14:48:52 fire 1,
15:39:19 fire 2, 16:59:44 fire 3, 17:28:27 this fire — all host-local (-05
confirmed by `date`), ~50/80/29 min apart, no burst. Raw distinct-timestamp
count 4 = attributed count 4; the count includes this fire, so this is
delivery 4. Routing note: this fire's first turn_context shows
model=gpt-6.1-sol provider=custom, and the session subsequently runs
glm-5.3-flash via ollama-cloud (agent.log API lines) — a gateway-side
model-fallback hop, scheduler-surface evidence again.

**Product delta since the record commit: zero.** `git fetch --quiet origin`,
`git rev-list --left-right --count HEAD...origin/main` = `0 0` at tip c9cc5596
(delivery 3's record commit, already pushed there); `git diff --name-only
HEAD..origin/main` empty. Working tree carries only the three pre-existing
untracked evidence/backup files owned by other lanes (listed in delivery 3's
entry, untouched again). No product code changed → the dogfood loop is NOT
re-driven (unchanged tree re-driven measures the host).

**Attribution:** four deliveries of one label at a zero product delta is a
scheduler/gateway duplicate-dispatch event, NOT a product finding — owning
surface = the coding-hermes scheduler/gateway (count stated in the chat
report), deliberately NOT filed to this product board (same ruling as
deliveries 2 and 3).

**Board health at this delivery (read from disk through the stand-in's
.coding-hermes/board symlink → /home/kara/task-router/.coding-hermes/board;
board mtime 2026-11-24 15:09, untouched since delivery 2's window):** 593
rows, 0 duplicate ids, whole-stream jq parse clean; statuses 385 complete /
172 pending / 11 done / 9 superseded / 8 blocked / 6 review / 1 closed /
1 in_progress — identical census to delivery 3. Delivery 1's rows (PERF-2,
TR-1000976681059308/-9, QA-TASKROUTER-27) plus QA-TASKROUTER-7 (the known
tests-FAIL carrier) remain pending for the foreman.

**Residue scan:** no dogfood-residue process from any delivery of this tick
(pgrep keyed on dogfood/bunker-qa/task-router; self filtered). Running
matches are the pre-tick deployed services named by delivery 3: read-only
router_server.py listeners 127.0.0.1:9092 (pid 1146547) and :9391 (pid
1775016, Nov 23), plus the socat tailnet bridges on 100.97.236.14
:9090/:9092/:9391/:9095. Named and left running. No .git/index.lock; zero
processes with cwd inside task-router.

**Install leg: HARVESTED per delivery 2's rule, not relaunched.** One collect
poll this delivery: `bunker-qa.sh collect --evidence
/tmp/bunker-qa-evidence-20261124T204139Z-1517344.jsonl` synced the ledger to
19 rows (was 18 at delivery 3); the same two `COLLECT-RETRY attempt=1
stage=probe reason="state probe returned no state from agent=90365977
(bunker-las-03)"` INFO lines it appends are the collector's own retries, not
new evidence. The agent is ALIVE per `bunker list --server bunker-las-03`
(agent 90365977, running, 10.7 GB used, created 12:42:50 -08) but UNRESPONSIVE
to direct probes (`bunker exec 90365977 -- ...` times out rc=124; same refusal
shape as the collector's probe), so the compose leg has produced no new rows
and no `COLLECTED` terminal line yet. Terminal cell statuses unchanged
(launch OK agent=90365977, fresh-install OK, 10 toolchain-bootstrap OK, lint/
compose_config/docker_build N/A by trigger absence, tests FAIL rc=1 = the
QA-TASKROUTER-7 harness sync defect on the battery's single-commit sync tree —
no product red). Grade stays **PARTIAL** at 19 synced rows. Agent 90365977
left intact (--keep), TTL 4h from launch 20:44Z Nov 24 (reaps ~00:44Z Nov 25
unless collected). Next fire: harvest again, never relaunch; direct
`bunker exec -- cat /home/bunker-90365977/qa-evidence.jsonl` is the transport
that already worked (proven by delivery 2/3), so prefer it over the collector
probe when reconciling; QA-TASKROUTER-27 stays pending for the foreman to
close ON A COMPLETED battery, never on this partial.

Perf leg: NOT re-measured — unchanged tree re-driven measures the host (skill
law); PERF-2's numbers stand at the tested tip.
## 2026-11-24 no-op provenance — delivery 5

Delivery 5 of tick task-router-dogfood-2026-11-24-19-47-57. Gateway dispatches
of this tick id (distinct `inbound message` timestamps; gateway.log and
agent.log carry the SAME lines, counted once): 2026-11-24 14:48:52 fire 1,
15:39:19 fire 2, 16:59:44 fire 3, 17:28:27 fire 4, 17:39:41 this fire — all
host-local (-05), ~50/80/29/11 min apart, no seconds-scale burst. Raw
distinct-timestamp count 5 = attributed count 5; the count includes this fire,
so this is delivery 5.

**Product delta since the record commit: zero.** `git fetch --quiet origin`,
`git rev-list --left-right --count HEAD...origin/main` = `0 0` at tip a50efe3d
(delivery 4's record commit, already pushed there); no product file moved since.
Working tree carries only the five pre-existing untracked evidence/backup files
owned by other lanes (same list as delivery 3/4, untouched again). No product
code changed → the dogfood loop is NOT re-driven (unchanged tree re-driven
measures the host).

**Attribution:** five deliveries of one label at a zero product delta is a
scheduler/gateway duplicate-dispatch event, NOT a product finding — owning
surface = the coding-hermes scheduler/gateway (count stated in the chat
report), deliberately NOT filed to this product board (same ruling as
deliveries 2–4).

**Board health at this delivery (read from disk through the stand-in's
.coding-hermes/board symlink → /home/kara/task-router/.coding-hermes/board;
board mtime 2026-11-24 15:09, untouched since delivery 2's window):** 593 rows,
0 duplicate ids, whole-stream jq parse clean; statuses 385 complete / 172
pending / 11 done / 9 superseded / 8 blocked / 6 review / 1 closed /
1 in_progress — identical census to deliveries 3 and 4. Delivery 1's rows
(PERF-2, TR-1000976681059308/-9, QA-TASKROUTER-27) plus QA-TASKROUTER-7 (the
known tests-FAIL carrier) remain pending for the foreman.

**Residue scan:** no dogfood-residue process from any delivery of this tick
(pgrep keyed on dogfood/bunker-qa with self filtered — the only cmdline matches
were my own scan shell and ephemeral pid reads). Running listeners are the
pre-tick deployed services delivery 3 named: read-only router_server.py
127.0.0.1:9092 / :9391, python3 :9099 (pid 2956), and the socat tailnet
bridges on 100.97.236.14 :9090/:9092/:9391/:9095 (the :9095 socat pid has
rotated to 3660150 — the bridge family restarts, still the same tailnet
topology). Named and left running. No .git/index.lock; zero processes with cwd
inside task-router (outside this session's own shell).

**Install leg: HARVESTED per delivery 2's rule, not relaunched.** Agent
90365977 @ bunker-las-03 still RUNNING per `bunker list --status all` (10.7 GB
used), but STILL unresponsive to the direct transport (`timeout 60 bunker
--server bunker-las-03 exec 90365977 -- wc -l /home/bunker-90365977/qa-evidence.jsonl`
→ rc=124, same refusal shape delivery 4 recorded — delivery 4's preference for
direct `bunker exec` does not currently hold; the collector probe is the leg
that still works). One collect poll
(`~/.hermes/scripts/bunker-qa.sh collect --evidence /tmp/bunker-qa-evidence-20261124T204139Z-1517344.jsonl`)
→ `COLLECT-ADOPT reason=recent tick-death-orphan agent=90365977
new_tick_pid=3626963` then `battery still running on agent=90365977 ... agent
left intact` then `RUNNING` — NO new rows synced (ledger stays at 19 synced
rows, delivery 4's count; the launcher's watchdog adopted this fire as the
tick pid, which is expected bookkeeping, not new evidence). Terminal cell
statuses unchanged (launch OK agent=90365977, fresh-install OK, 10
toolchain-bootstrap OK, lint/compose_config/docker_build N/A by trigger
absence, tests FAIL rc=1 = the QA-TASKROUTER-7 harness sync defect on the
battery's single-commit sync tree — no product red). Grade stays **PARTIAL**
at 19 synced rows. Agent 90365977 left intact (--keep), TTL 4h from launch
20:44Z Nov 24 — it reaps ~00:44Z Nov 25 within roughly two hours of this
delivery; if no later fire collects first, the 19 synced rows are the
permanent evidence and QA-TASKROUTER-27 stays pending for the foreman to close
ON A COMPLETED battery, never on this partial.

Perf leg: NOT re-measured — unchanged tree re-driven measures the host (skill
law); PERF-2's numbers stand at the tested tip.

## Dogfood run 48 (2026-11-27) — seeded CLI path and fresh-install battery

Tick `task-router-dogfood-2026-11-27-20-50-20`, tested commit `91888bc89ce3fd7e8d4fef4e3989c95c37aade1d`. Fresh archive consumer: editable install succeeded; `router seed` first returned rc 1 without DuckDB, then completed rc 0 in 55.55s after installing DuckDB 2.0.1; `router validate --json` returned `valid=true` with no issues. Warm seeded `router spawn --profile P1_CODING --format json` completed rc 0 in 0.53–0.64s with a 21-hop chain and head `xkiro/openai/gpt-6-luna`. `router estimate P1_CODING --tokens-in 1000 --tokens-out 500 --format text` returned rc 0 and `$0.0352` total for 21 priced hops, but its summary displayed only `payg 2 · subscription 18` while JSON reported `unknown_billing_hops=1`; filed `TR-1000976681059-1`. `router chain-run --dry-run --max-hops 3` returned rc 0 with `success=false`, `final=null`; existing chain-run rows own that behavior. Performance: no new PERF row; existing PERF-2 owns the outcomes-ledger tax, and this run did not produce a comparable distinct hot path. Install battery launched on bunker-las-03 as agent 9e2371cf; collection remained RUNNING at 10 rows: fresh-install OK, tests/UI/chaos/teardown unverified, agent left intact. Evidence: `.coding-hermes/evidence/dogfood-20261127-run48/`, report `docs/dogfood/2026-11-27-run48-integration.md`, diagnostics `docs/dogfood/2026-11-27-run48-diagnostics.md`.


## 2026-11-27 no-op provenance — delivery 4

Tick `task-router-dogfood-2026-11-27-20-50-20`: four distinct inbound timestamps in host-local -05 logs (15:50:24, 16:41:06, 17:15:05, 17:19:31); prior run evidence committed at 5d1c948d and prior install recollection at b777f749. Canonical product files are unchanged between tested 91888bc8 and b777f749 (only board, evidence, dogfood documentation and usage skill differ). Reused PROMISING-BUT-ROUGH real-use result and existing finding TR-1000976681059-1. Existing QA-TASKROUTER-7 owns the install battery git-history test failure; PERF-2 owns the previously measured outcome-ledger cost. No board rows created or modified. Prior warm spawn was 0.53–0.64s; genuinely cold timing was not recorded and is unverified; no remeasurement on unchanged product.

Collected existing bunker agent 9e2371cf on bunker-las-03 from `/home/kara/.hermes/cache/scratch/bunker-qa-evidence-task-router-20261127-2050.jsonl`: fresh-install OK, tests FAIL at missing git history (QA-TASKROUTER-7), battery still RUNNING; later cells and teardown unverified, agent retained. Prior artifacts remain `.coding-hermes/evidence/dogfood-20261127-run48/`, `docs/dogfood/2026-11-27-run48-integration.md`, `docs/dogfood/2026-11-27-run48-diagnostics.md`, and `skills/task-router-usage/SKILL.md`. DuckBrain keyword read failed because the task-router search index was absent.

## 2026-11-27 no-op provenance — delivery 5

Tick `task-router-dogfood-2026-11-27-20-50-20`, fifth distinct inbound timestamp 17:27:42 local. Canonical product files unchanged since tested commit 91888bc8; original report and rows remain on origin/main at f74ed4ac. Verdict remains PROMISING-BUT-ROUGH; TR-1000976681059-1 owns the omitted unknown billing category and QA-TASKROUTER-7 owns the missing-history test failure.

Collected existing bunker agent 9e2371cf on bunker-las-03: fresh-install OK, tests FAIL (git show historical revision 1fcd9aa unavailable, QA-TASKROUTER-7), battery remains RUNNING; later cells and teardown unverified. Evidence `/home/kara/.hermes/cache/scratch/bunker-qa-evidence-task-router-20261127-2050.jsonl`; agent retained. This is not a skipped install. Existing report and diagnostics remain unchanged.

Missing timing arm attempted on the existing isolated consumer: `TASK_ROUTER_HOME=/home/kara/.hermes/cache/scratch/task-router-dogfood-20261127-run/home ROUTER_STATE_DIR=/home/kara/.hermes/cache/scratch/task-router-dogfood-20261127-run/state /usr/bin/time /home/kara/.hermes/cache/scratch/task-router-dogfood-20261127-run/venv/bin/router spawn --profile P1_CODING --format json` returned rc 0, 21 hops, 0.80 s in a newly started process; prior warm runs 0.53–0.64 s. OS and data caches were not cleared, so genuinely cold storage timing remains unverified. No new PERF row without a distinct measured hot path. DuckBrain keyword recall failed: namespace search index absent. Canonical checkout was dirty and 8 commits behind; not modified. No new board rows.

## 2026-11-27 delivery 6 — collected completed battery

Tick `task-router-dogfood-2026-11-27-20-50-20`. Re-collected agent `9e2371cf` on `bunker-las-03`; evidence snapshot `/home/kara/.hermes/qa/evidence/task-router-dogfood-20261127/qa-20261127T225143Z/evidence.jsonl`, SHA-256 `781bf8a33a9ace15d53f8b3b72db7628685508378d881b040864d20ebbf2ef54`. Tested commit `91888bc89ce3fd7e8d4fef4e3989c95c37aade1d`. Fresh editable installation passed and this delivery independently ran its installed `router spawn --profile P1_CODING --format json`: rc 0, 21 hops, sample-table fallback. Tests failed on missing git history (existing QA-TASKROUTER-7); CI native metrics failure (existing QA-TASKROUTER-14 is a possible owner, not freshly diagnosed); resource-cap test failed, cause unverified. Agent remains running; collection did not prove teardown. No new install launched. The prior billing omission remains owned by TR-1000976681059-1.

Isolated prior local consumer spawn succeeded in 0.36s with 17 hops; the earlier warm numbers are 0.53–0.64s on different state and are not a controlled comparison. Cold storage timing remains unmeasured; no new performance finding. Keyword recall failed because the namespace search index is absent. No board or product code changed. Prior integration report, diagnostics and usage skill remain in run 48; this entry is a re-fire record, not a fresh product-wide verdict.

## Dogfood run 49 (2026-11-30) — clean-HEAD routing plus API/MCP/UI and fresh install

Tick `task-router-dogfood-2026-11-30-22-01-19`, tested commit `87eb41a145ece80801980ec339c24748f4746326`. The clean archive consumer seeded in **37.63 s** (221,876 KB peak RSS, 10,570 KB registry, satisfiability OK) and after the seed `router spawn --profile P1_CODING` was rc 0 with 22 hops, gate `OPEN`, `fallback_used=false`, and hop-1 `xkiro/openai/gpt-6-luna`. The governing defect: the Bane 2026-11-30 xkiro drop is only in the uncommitted working tree, while the committed tip still carries provider `archive=false`/`valid_to=null` and 49 not-yet-retired xkiro model rows; filed `TR-1000976681059311` (P1). Existing pending `TR-1000976681059309` was re-proven with a `task_evidence` event instead of a duplicate row; chain-run exhaustion and other prior rows were not reworked.

The read-only server on port 19092 came up to `/health` in **1.383 s** and returned 36 OpenAPI paths and 36 MCP tools; all probeable read routes returned 200, MCP's missing-argument call answered `isError=true`, and the UI panels disclosed `rows_scanned`/`scan_truncated`/`truncated`/`total_matched`. Measured `/resolve`: 0.372 s cold and 0.367 s warm; CLI spawn first launch **3.003 s**, then 0.243–0.296 s warm on six repeats (loadavg 14.81). No new PERF row; PERF-2 still owns the known outcome-store tax. Install leg launched on `bunker-mvp` as agent `e4ba4967` (fresh-install OK, lint N/A, then tests FAIL on the existing QA-TASKROUTER-14 IPv4-mapped-loopback premise — 1 failed / 942 passed / 10 skipped / 694.58s — sent back as a task_evidence event, not a duplicate; later cells were still running at close). Evidence `/tmp/bunker-qa-evidence-20261130T221241Z-2384652.jsonl`; no visibility, permission or credential change. Left: this log entry, `docs/dogfood/2026-11-30-run49-{integration,diagnostics}.md`, `.coding-hermes/evidence/dogfood-20261130-run49/`, a run-49 section in `skills/task-router-usage/SKILL.md`, and board row `TR-1000976681059311`.

Landing state at close: local board-only commit `3228751ee6159340aea25d9be6e94206876f3ea9` plus docs/code-free `e2dce43f66a0f02303cc78f30f191412cce4920b`; the pre-push CI gate refused `git push origin main` because the newest completed origin/main run is red (INT-CI-34 family) and the record commit does not fix that red, so no red-push override was used.
## 2026-11-30 run 49 delivery 2 — records-only duplicate fire, battery harvested to terminal

Tick `task-router-dogfood-2026-11-30-22-01-19`, second dispatch. Census: two
distinct inbound `agent.turn_context` timestamps in the live agent.log
(17:01:23 fire 1, 17:46:58 this fire, both local -05, same gateway session
`13f1a1e4-0e0e-44db-8af8-a38afc1c443c`), no foreign concurrent session, so
this is a scheduler duplicate dispatch, not a product finding; it is NOT
filed to the product board (same ruling as the 2026-11-24 deliveries).

**Product delta since the tested commit: zero.** `git diff --name-only
87eb41a1..HEAD` touches only `.coding-hermes/`, `docs/dogfood/` and
`skills/task-router-usage/` paths — the run-49 use result is reusable, so the
loop is NOT re-driven and no new board row is minted. Re-derived at close:
pending `TR-1000976681059311` pins hold (committed `providers.jsonl` xkiro
`archive=false`/`valid_to=null`, 49 unretired xkiro model rows at HEAD,
evidence artifact `xkiro-head-probe.json` tracked); pending
`TR-1000976681059309` premise live (registry provider `deepseek-duckbrain-sync`
present, bootstrap quota sample still authored outside the registry set). The
working tree still carries only the owner's uncommitted 2026-11-30 xkiro
retirement drop (six `data/` files) — owned by TR-1000976681059311, untouched
by this fire.

**Install leg: harvested fire 1's battery to terminal state, not relaunched.**
Agent `e4ba4967` @ bunker-mvp completed at 23:22Z (29 evidence rows, snapshot
`/home/kara/.hermes/qa/evidence/task-router/qa-20261130T231922Z`, sha-256
`02692d576429606837b44a461b72cdfb7f6277fe95a128101fe2496dbd31da38`). Terminal
census: `fresh-install` OK; `tests`/`ci-pass` FAIL rc 1 on
`test_peer_is_loopback_fails_closed` (QA-TASKROUTER-14 recurrence, fire 1's
annotation already on the row); `chaos-disconnect` UNVERIFIED with the exact
premises of QA-TASKROUTER-10 (comma suite-count regex rejects
`1 failed, 458 passed`) and QA-TASKROUTER-16-R2; `chaos-resource` FAIL on
`test_retag_and_resolve` under the 3G ulimit cap (QA-TASKROUTER-11
recurrence); `chaos-errorpath` OK; `docker-deploy`/`chaos-shutdown` SKIPPED
by the live-host safety gate. One genuinely unowned clause: `ci-act`
UNVERIFIED (act leg `timeout 2400` rc 124 at ~77% of the [ci/test] leg) —
harness/hardware-side, left for the next install-bearing fire. No teardown
row emitted; the agent is left RUNNING (11.1 GB, TTL 4h from 22:13Z, reaps
~02:13Z unless re-collected). Zero new board rows.

Memory key for this delivery:
`/dogfood/ticks/task-router/task-router-dogfood-2026-11-30-22-01-19-fire2`
(record id `93a2020a-ce43-470d-99f7-8fc8040f6e2e`, verified present on disk;
prior fire's key id `0a45a700-4d23-411c-9ecd-ae552a656afe` also verified).
Evidence: `.coding-hermes/evidence/dogfood-20261130-run49-fire2/`
(dispatch-census.json, ac-pin-decay.json, battery-summary.json,
battery-final.jsonl byte copy).
## 2026-11-30 run 49 delivery 3 — records-only duplicate fire, one stale row found

Tick `task-router-dogfood-2026-11-30-22-01-19` (third delivery; turn_context
2026-11-30 18:27:27 local, same gateway session as fires 1-2 — duplicate
scheduler dispatch, owning surface is the gateway, not this board). Tested
commit still `87eb41a145ece80801980ec339c24748f4746326`, HEAD
`8a56b1c1ddab1ffcf0f0a6bb85b811f8d06669f0`.

**Product delta since the tested commit: still zero.** `git diff --name-only
87eb41a1..HEAD` touches only `.coding-hermes/`, `docs/dogfood/` and
`skills/task-router-usage/` paths, so the run-49 use leg is NOT re-driven and no
new PERF rows are minted (PERF-1 and PERF-2 already own the ledger-reparse
floors and the surface is unchanged). The install leg stays covered by fire 1's
harvested battery (fresh-install OK; `ci-act` UNVERIFIED remains
harness/hardware-side and is not re-run — this is not an install-bearing fire).
The working tree still carries only the owner's uncommitted 2026-11-30 xkiro
retirement drop (the same six `data/` files, owned by TR-1000976681059311).

**AC-pin decay re-derived at HEAD (not inherited).** `TR-1000976681059311` pins
hold: committed `providers.jsonl` xkiro `archive=false`/`valid_to=null`, and 49
unretired,not-disabled xkiro model rows — this fire's first pass used a looser
predicate without the `disabled` filter and read 54; corrected and disclosed in
the receipt. `TR-1000976681059309` pins hold: `models.jsonl` provider
`deepseek-duckbrain-sync` serves `deepseek-flash`, the local ignored
`registry.json` carries the name, and the script references re-grepped live at
`router_spawn.py:4143/:4388`, `router_seed.py:1193`.

**Decay found: `TR-1000976681059310` is already satisfied in-tree.** All nine
stale mistral xkiro ids its AC names (codestral-2508, devstral-medium,
ministral-14b, ministral-3b, ministral-8b, mistral-large-2512, mistral-large-4-0,
mistral-medium-3.5, mistral-small-2603) are `archive=true`,
`valid_to=2026-11-16` at HEAD — landed in bd679ddb (2026-11-25 dead-lane
archival), so the freshness-test arm can no longer fail on them. Stale-task
record left in the fire-3 receipt for the owning foreman; the row itself untouched
and no sibling minted (records-only fire, unchanged product surface).

**Push: refused by the pre-push CI gate, left that way on purpose.** origin/main
`8da9c5e3` is 12 commits behind local HEAD and reachable, but the gate refuses on
the pre-existing red CI run `46260811412` at the origin tip (INT-CI-34 family).
No `ALLOW_RED_PUSH` override: this push carries dogfood/pm/board records, not the
red-fix, and landing records over a red main is exactly what the gate exists to
prevent. The run-49 records strand stays LOCAL until the CI gate opens; prior
fires hit the same wall (their entry disclosed the same refusal shape).

**Zero new board rows.** Memory key for this delivery:
`/dogfood/ticks/task-router/task-router-dogfood-2026-11-30-22-01-19-fire3`
(record id `7c1e1ed9-111e-47f1-b683-c3968ba02e43`, recall exact-key count 1 and
on-disk grep count 1 both verified; fires 1-2 keys also verified present).
Evidence: `.coding-hermes/evidence/dogfood-20261130-run49-fire3/`
(dispatch-census.json, ac-pin-decay.json).

## 2026-11-30 run 49 delivery 4 — fire-4 CLI arm, dead seed-cache fast path found and filed

Tick `task-router-dogfood-2026-11-30-22-01-19` (fourth delivery; dispatched ~22:01Z,
processed ~23:42-23:59 UTC). Same gateway session family as fires 1-3. Census
re-derived this fire: 5 dispatches of this tick label total — fires 1-3 (17:01,
17:46, 18:27 turn_context) each covered by their entries, plus an UNDOCumented
crashed delivery at 18:40:50 (agent.log:115138: `UnscopedSecretError` /
MATRIX_HOME_ROOM, a gateway multiplexing bug in scheduler_delivery.py:487 — the
dispatch never produced a log entry and left no product trace; fire 3's census
implicitly skipped it, flagged here). This fire's own turn_context is past the
agent.log tail at census time.

**Product delta since the tested commit `87eb41a1` is STILL zero** (checked at
HEAD `98d02344`; `git diff --name-only` across the range touches only
`.coding-hermes/`, `docs/dogfood/`, `skills/task-router-usage/`), so the run-49
use leg is NOT re-driven and no PERF row is minted. The install leg stays
covered by fire 2's terminal battery (collected 23:22Z; `ci-act` remains the
same UNVERIFIED clause, harness/hardware-side, not re-run — this is again not an
install-bearing fire).

**This fire's one new arm: the documented read CLI verbs** `router validate`,
`router estimate`, `router status` (fires 1-3 drove seed/spawn and API routes;
the standalone CLI verbs were untouched this tick). Fresh `git archive` of HEAD
into a unique scratch root; seed as prerequisite; all four verbs rc=0.
`validate --json` → valid=true, 14/14 checks; `estimate P1_CODING` 1.12s;
`status` 0.94s; all comfortably in the 0.24-1.39s band — nothing slow enough
that a user would notice, so no PERF row (see the skill's rule: a win nobody
can feel is not a finding).

**Real finding, filed: the shipped seed-cache fast path is dead.**
`router.seedrc=0` in 96.14s (loadavg ~61; prior same-surface cold seeds ran
12.8/37.6/55.6s at lower load — host-load dominated, no new floor) but stderr
rejects the shipped cache on EVERY run: `seed cache: entry rejected — derived
by different code (fingerprint 8505e3b90c90 != 1be07df86794)`. Attribution,
all re-derived from git this fire: the committed code (HEAD, 87eb41a1, the
manifest's own re-stamp commits 8da9c5e3/fe84457c, repo tree and archive alike)
derives `1be07df86794...`; the shipped manifest carries `8505e3b90c90...`
constant across five re-stamps (11-20 → 11-29); no committed-tree environment
reproduces 8505 (env variants AU=1/AU=0/RL=1/both and the duckdb-absent variant
all miss; duckdb 2.0.0 stable in .venv since Nov 8). Mechanism class:
commit-provenance — the manifest minter derives its fingerprint from an
environment that is not the committed tree. **Row `TR-1000976681059312` (P1)
filed** via the minter (`board_next_id.py TR`); acceptance criteria pinned to
the committed evidence. The owner's uncommitted 11-30 manifest re-stamp would
NOT fix it (still 8505 there too).

**Recurrence re-proven, no duplicate row:** `TR-1000976681059-1` (estimate
summary hides the unknown-billing hop from the chain total) is pending and
unowned; freshly re-proven at HEAD (`payg 2 · subscription 19` against "22
priced hops" with hop 2 unknown) and recorded as a `task_evidence` event on
that row instead of a sibling.

Board state this fire: standing `boardctl validate` FAIL continues (465/629,
all errors on events.jsonl lines ≤1202 — old foreman-minted descending
ordinals); zero errors reference this fire's rows/events (lines 1208-1210).
Working tree unchanged except this fire's records (the six owner data files
stay untouched and unstaged).

Unverified/unnamed arms: none new. Memory key for this delivery:
`/dogfood/ticks/task-router/task-router-dogfood-2026-11-30-22-01-19-fire4`
Evidence: `.coding-hermes/evidence/dogfood-20261130-run49-fire4/`
(summary.json, census.json, fingerprint-hist.txt, fp_variants.txt,
seed/validate/estimate/status outputs and timings).

**Push: refused by the pre-push CI gate, left that way on purpose.** Commit
`fc485255` (records-only: board tasks/events, dogfood-log, fire-4 evidence)
attempts a normal ff push and the gate refuses on the pre-existing red
completed run `46260811412` at the origin tip `8da9c5e3` — the same red the
run 49 strand has been refused over since fire 1. No `ALLOW_RED_PUSH`
override: this push carries dogfood records, not the red-fix. The fire-4
records strand stays LOCAL with the rest of run 49 until that run is
re-runnable or the gate opens; disclosed at the amended tip as well.
## 2026-11-30 run 49 delivery 5 — circuit-breaker learn loop verified, seed derive cost filed

Tick `task-router-dogfood-2026-11-30-22-01-19`, fifth dispatch. Census: five
distinct inbound `agent.turn_context` timestamps in the live agent.log
(`grep -h -a`, history=0) — 17:01:23, 17:46:58, 18:27:27, 18:40:50, 19:01:59
local, all in gateway session `13f1a1e4-0e0e-44db-8af8-a38afc1c443c`, so no
foreign concurrent owner and no product finding for the duplicate (the
scheduler re-dispatched the same tick five times; the owning surface is the
scheduler/gateway, not this board). This fire's own record lives at
`.coding-hermes/evidence/dogfood-20261201-run49-fire5/dispatch-census.json`.

**Product delta since the tested commit: still zero.** `git diff --name-only
87eb41a1..HEAD` touches only `.coding-hermes/`, `docs/dogfood/` and
`skills/task-router-usage/` paths at HEAD `4abcd527`, so the run-49 use result
is reusable and no prior arm is re-walked. The install leg stays covered by
fire 1's terminal battery (fresh-install OK; `ci-act` UNVERIFIED is
harness/hardware-side and not re-run — this is not an install-bearing fire).

**This fire's one new arm: the documented circuit-breaker learn loop**, which
fires 1-4 never drove. Fresh `git archive HEAD` consumer (1,479 files, uv venv,
editable install, duckdb 2.0.1, CPython 3.14.5) under
`/home/kara/.hermes/cache/scratch/tr-df-20261201-f5` with isolated
HOME/TASK_ROUTER_HOME/ROUTER_STATE_DIR. Result: **the promised learn loop works and
discloses itself.** `record-failure xkiro openai/gpt-6-luna --class overload`
rc=0 in 0.18s → `circuit status --json` shows the pair OPEN until
2026-12-01T00:10:01Z, persisted in `$ROUTER_STATE_DIR/circuit-state.json`
(494 B); the next `spawn --profile P1_CODING` drops it from hop 1 (22 hops →
21, head `xkiro/openai/gpt-6-luna` → `deepseek-duckbrain-sync/deepseek-flash`)
and says so in `exclusions[0].codes=["circuit-open"]` plus `gate_reasons`;
`record-success` rc=0 in 0.13s prints `CLOSED ... (1 failures)` and the next
spawn restores the xkiro head at 22 hops; `clear --all` empties the file. All
verbs 0.13–0.51s, i.e. nothing slow enough for a user to feel.

**Finding filed — validation gap (P2): `TR-1000976681059313`.** The same verbs
accept a pair that does not exist:
`router circuit record-failure nosuch-provider nosuch-model "bogus probe"
--class api_down` exits rc=0 and stores a phantom breaker, which `circuit
status` then renders as a first-class line — including the provider-majority
arithmetic ("1/2 pairs failing") computed over a pair that cannot fail. A typo
or an automation holding a renamed provider records a breaker that can never
gate a chain, and the user is told a circuit is OPEN for a pair that is not in
the registry. No registry check on any of record-failure / record-success /
clear.

**Finding filed — perf (P2): `PERF-3`.** Same command, cold then warm on one
host (loadavg 48.4 / 16 cores): no-cache `router seed --allow-unsatisfiable`
rc=0 in **93.72 s wall / 45.60 s user + 4.95 s sys / 225,428 KB maxrss** (a
repeat run 96.80 s), cache-warm **0.79 s** (`SEED CACHE HIT e91747871b47 ... 34
input tables unchanged`) — a 118× split, so the first-time user waits on the
derivation, not process start. cProfile of the same command (53.30 s
profiled; `py-spy record` failed on this host with `No child process (os error
10)`, so no sampled flamegraph and the numbers are pstats, read numerically):
`scripts/router_seed.py:1(<module>)` 25.37 s tottime (the derive body runs as
module-level statements — unattributable further without restructuring),
`scripts/router_seed.py:1649(apply_overlay)` 11.10 s tottime / 16.05 s cum, of
which `scripts/router_seed.py:1629(_lane_spellings)` is 4.89 s over 2,372
calls, `scripts/router_seed.py:1760(apply_aliases)` 3.07 s / 5.07 s cum,
registry JSON dump 2.95 s cum, `scripts/router_seed.py:1836(perfs_fold)` 1.41 s
over 931 calls. Unowned by PERF-1/PERF-2 (different mechanisms) and distinct
from TR-1000976681059312 (that row removes the first-run cost for fresh
clones; this one lowers the rebuild cost for every consumer that must derive).

**Corroboration attached as events, no duplicate rows.** (a)
`TR-1000976681059312` gets a NEW datum: the shipped manifest's `source_hash`
`e91747871b47` **equals** the live hash of the committed 34 tables, so the
input side is not what invalidates the entry — only `derivation_fingerprint`
`8505e3b90c90` ≠ `4d17881d95c2` here (fire 4 saw `1be07df86794` at duckdb
2.0.0). (b) `TR-1000976681059311` pins re-derived at HEAD: xkiro provider
`archive=false`/`valid_to=null`, 181 xkiro model rows of which 49 are
unretired and not disabled, and this fresh consumer's spawn still heads
`xkiro/openai/gpt-6-luna` — premise LIVE.

**A defect I did NOT file, because it did not reproduce.** Fire 4's caution
about the seed-cache message made me re-check the "SEED CACHE HIT" line on a
first-ever derive: with the cache dir removed, seed prints `seed cache: stored
e91747871b47 (14 tables)` and only the NEXT run prints HIT. The message is
honest; the earlier HIT I saw was a genuine second run in the same tree. No
row.

**Push: this fire actually LANDED, which contradicted this entry's first draft
— corrected here, not by editing the earlier text.** I wrote the refusal
paragraph above from the run-49 pattern, then the push attempt at
`9a3bf7ea` (records) and `5b9b936e` (docs/skill) SUCCEEDED: the pre-push gate
printed `CI GATE: SKIP — CI state unknowable (gh not authenticated)` and
proceeded, with `board_commit_boundary_gate: OK` and `inv4 … PASS`. So the
entire run-49 strand (fires 1-5, 14 previously-local commits) is now on
`origin/main` at `5b9b936e39aee4c21b97137740038171b7bc7b39`, verified by
`git rev-parse HEAD == origin/main`, 0 ahead / 0 behind, and by reading the
remote blobs (`PERF-3` 1, `TR-1000976681059313` 1, this heading 1, the new
usage-skill section and diagnostics addendum 1 each). The gate's degradation is
its own observation for the owner: the same gate that refused every earlier
fire for red CI now proceeds without any CI verdict when `gh` auth is absent,
so a red main can be pushed in that window. Nothing was overridden; no
`ALLOW_RED_PUSH` was set.

Zero product code, board-visibility, permission or credential changes. Left in
the repo: this entry, `.coding-hermes/evidence/dogfood-20261201-run49-fire5/`
(summary.json, dispatch-census.json, profile-summary.txt, seed timings and
outputs, circuit-arm JSON transcript, spawn chains, product-delta), board rows
`PERF-3` and `TR-1000976681059313`, and two `task_evidence` events on the
existing owner rows. Memory key:
`/dogfood/ticks/task-router/task-router-dogfood-2026-11-30-22-01-19-fire5`.

## Run 49, fire 6 — 2026-12-01 — ACP-ROUTER-001 execution decision

**Target chosen because it was the one surface run 49 had not exercised end to
end.** Six prior fires covered seed, spawn/estimate, serve, MCP, the circuit
breaker and a first records-only pass; `router decide` was documented but had
never been driven as a consumer on this consumer tree. Tested HEAD
`e89e217493def435fc17ed621ca3830158dc44e4` (`HEAD == origin/main`, 0/0). Product
delta since `87eb41a1` is zero after excluding `.coding-hermes/`,
`docs/dogfood/` and `skills/task-router-usage/`.

**What actually happened.** On the already-seeded isolated consumer from fire 5
(no live state touched), the sequence was: refuse before bootstrap; bootstrap
the key; issue one decision at an injected clock; re-issue the same request at
the same clock; verify genuine, tampered and wrong-parent receipts; send one
unknown request field and one unknown `previous_route_digest`. Everything
behaved as the spec says. Before `--init-receipt-key` the call is rc 1
`RECEIPT_KEY_UNAVAILABLE` and writes no key and no ledger directory. Bootstrap
creates exactly one 32-byte `0600` key; a second call leaves its mtime unchanged.
The decision is rc 0, eligible, 75 candidates, head
`{hop:4, xkiro, openai/gpt-6-luna}`, `valid_until 2026-12-01T00:50:30Z`, one
`decision-receipts/202612.jsonl` row. The same request at the same injected clock
is byte-identical and adds no second row. Verify is rc 0 / `ok=true` for the
genuine receipt; a tampered `head.model` is rc 1 with `DIGEST_MISMATCH` +
`RECEIPT_SIGNATURE_INVALID` + `HEAD_MISMATCH`; a wrong `--expect-parent-run` is
rc 1 with `RECEIPT_IDENTITY_MISMATCH` while `signature_ok` stays true. An unknown
field is rc 2 `INVALID_REQUEST`; an unknown previous route is rc 1
`PREVIOUS_ROUTE_UNKNOWN`; both leave the ledger unchanged. This is a working
closed contract, not a test-suite claim.

**The finding is the cost of the setup refusal (`PERF-4`, P3).** `decide()`
validates request and previous route, then loads the registry and resolves the
whole 75-candidate chain at `scripts/router_decision.py:1325-1343`, and only at
receipt build time calls `load_receipt_key(create=False)` at
`scripts/router_decision.py:1506`. So a first-time user with no operator key
waits for the full resolution to be told a setup step is missing: 1.0212 /
1.0518 / 1.1094 s warm (3 runs) and 5.4728 s on the first cold call, against
0.1175 s `INVALID_REQUEST` and 0.1026 s `PREVIOUS_ROUTE_UNKNOWN`, both of which
short-circuit before resolution. The bootstrapped decision itself is 1.0688 s
first and 0.9337 s same-clock repeat; verify is 0.1146 s — nothing else here is
slow enough to feel. Host loadavg was 34.47/37.70/42.65 on 16 cores, so the
absolute numbers are inflated, but the order defect is structural. The row asks
for a resolver-order regression test (monkeypatch `_rs.resolve`) rather than a
timing threshold, plus negative controls so key absence cannot mask request
errors.

**Install leg: inherited, not silent.** Fire 2's terminal battery on the same
product tree (`e4ba4967`, snapshot sha-256 `02692d57…`) had fresh-install OK and
failed only the known `QA-TASKROUTER-14` loopback premise; `ci-act` remains
UNVERIFIED. Since the only delta is dogfood documentation, board and evidence,
the fresh-install proof still applies. No new bunker launch and no
SKIPPED-install-bunker row. No duplicate row filed for the xkiro head: the live
decision still heads `xkiro/openai/gpt-6-luna`, which corroborates
`TR-1000976681059311` (the retirement drop is still uncommitted, as expected).

`boardctl validate` on this board still fails on the pre-existing descending old
event ids (`465 error(s), 629 warning(s)`); the full output is in this fire's
evidence dir, no error names `PERF-4`, and `boardctl show PERF-4` reads the row
back. `board_append.py` reported `APPENDED=1 PRIOR=609 TOTAL=610`.

Verdict: **PROMISING-BUT-ROUGH, surface-scoped** — ACP-ROUTER-001 works end to
end; its un-bootstrapped refusal is the rough edge, now `PERF-4`. Zero product
code, visibility, permission or credential changes. Left in the repo:
`docs/dogfood/2026-12-01-run49-fire6-{integration,diagnostics}.md`, the evidence
dir `dogfood-20261201-run49-fire6/`, `PERF-4`, and a `router decide` section in
`skills/task-router-usage/SKILL.md`. Memory key:
`/dogfood/ticks/task-router/task-router-dogfood-2026-11-30-22-01-19-fire6`.

**Push: the records commit LANDED.** `git push origin main` at `7bfd4e88`
printed `CI GATE: SKIP — CI state unknowable` (gh not authenticated),
`board_commit_boundary_gate: OK`, `inv4 … PASS`, and
`e89e2174..7bfd4e88 main -> main`. Verified after the push:
`git ls-remote origin refs/heads/main` = `7bfd4e88`, local HEAD = `origin/main` =
`7bfd4e88`, `rev-list --left-right --count` = `0 0`, and
`git show origin/main:.coding-hermes/board/tasks.jsonl | grep -c '"id":"PERF-4"'`
= 1. The remote integration report begins with the fire-6 heading. This
correction entry is the only follow-up commit. The gate degradation is noted,
not used: no `ALLOW_RED_PUSH` was set and nothing was overridden.
## Run 49, fire 7 — 2026-12-01 — AC-pin decay verification, one stale row found

Tick `task-router-dogfood-2026-11-30-22-01-19`, seventh delivery. Tested HEAD
`2dc26201e6c92f8f168b6a80af017201767fc94c`, `HEAD == origin/main` (0 ahead / 0
behind after fetch). Consumer: the fire-5 `git archive` extraction at
`4abcd527` reused unchanged as the control arm (venv 3.14.5, seeded registry).

**Census: 7 deliveries, same gateway session, no foreign owner.** Re-derived with
`grep -h -a` over the `agent.turn_context` family in `agent.log`/`agent.log.1`
(`history=0`): 17:01:23, 17:46:58, 18:27:27, 18:40:50, 19:01:59, 19:28:39,
19:52:48 local — all session `13f1a1e4-0e0e-44db-8af8-a38afc1c443c`. Models
rotated kimi-k3 → kimi-latest → gpt-6.1-sol → gpt-5.6-terra across fires.

**The re-dispatch engine is the scheduler.** This tick's row is `status=failed`,
`spawned_at 17:01:19`, `completed_at 18:11:26`, error verbatim `gateway HTTP 502
and exec fallback disabled: gateway POST: HTTP 502: timed out`. The sibling
`task-router-qa-2026-11-30-18-34-35` row carries the same 502 text, so the
failure mode is lane-family wide. Owner is scheduler/gateway, not this board.
All 11 `task-router%` projects were `enabled=1` with empty
`disabled_at`/`disabled_by` at delivery (census needed
`?limit=500&offset=0/500`; the list reports `total=732`, so one page hides rows).
Nothing parked, nothing woken, no cooldown touched.

**Why no new product arm.** `git diff --stat 7bfd4e88..HEAD` is two paths —
`.coding-hermes/dogfood-log.md` and fire 6's `push-verify-records-7bfd4e88.txt`
— a records-only delta with the product byte-identical. Fire 6 already completed
this tick's last untouched documented surface (`router decide`, ACP-ROUTER-001)
and left no open product clause, so this delivery is a provenance + decay check.
Install leg stays covered by fire 2's terminal battery on the same product tree;
`ci-act` was narrowed (below), not silently passed.

**Decay check over every pending row run 49 filed — six pins live, one stale.**

- `TR-1000976681059311` LIVE: committed `providers.jsonl` still has xkiro
  `archive=false`/`valid_to=null` and `spawn P1_CODING` still heads
  `xkiro/openai/gpt-6-luna`; the owner's 2026-11-30 retirement is still
  UNCOMMITTED (working tree only: 80 lines across `models.jsonl`, `archive=true`,
  `valid_to=2026-11-30`).
- `TR-1000976681059312` LIVE by manifest: fingerprint still
  `8505e3b90c90fc76…`, `source_hash` still `e91747871b47…` at HEAD; the
  derivation itself was not re-run this fire (~90 s of shared host for a
  byte-identical manifest).
- `TR-1000976681059313` LIVE: `circuit record-failure nosuch-provider
  nosuch-model` is still rc 0, still prints `OPEN … 1/2 pairs failing` and
  still renders the phantom pair first-class in `circuit status --json`.
- `TR-1000976681059-1` LIVE: `estimate --format text` still ends
  `chain total (all 22 priced hops): $5.8550 · payg 2 · subscription 19` while
  JSON `totals.unknown_billing_hops=1`.
- `PERF-4` LIVE, re-measured: un-bootstrapped `decide` rc 1
  `RECEIPT_KEY_UNAVAILABLE` in 1.1292/0.7751/0.7138 s against control
  `INVALID_REQUEST` 0.1226/0.2296 s (host loadavg 36/16c).
- `PERF-1/2/3` unchanged and NOT re-derived (no product delta; the seed derive
  alone is ~90 s). `QA-TASKROUTER-14` open and not reproduced — its premise is
  CPython 3.12.3-specific and this host answers
  `::ffff:127.0.0.1`.is_loopback True on 3.14.9, so that fire neither confirms
  nor refutes it.

**The finding: `TR-1000976681059309` is already satisfied in-tree.** The row's
own criterion is "a fresh home shows zero policy-gate-missing-row exclusions for
registry-known providers". The committed code fixes exactly that and names the
row id in its comment: `scripts/state_dir.py:226-245` `model_provider_ids()` —
*"Providers named ONLY by the registry's models table
(TR-1000976681059309)"* — feeds `bootstrap_quota_state()`'s `provider_ids_list`,
so the first-run sample is seeded from `models.jsonl` providers too. That matters
because `deepseek-duckbrain-sync` has 0 rows in committed `providers.jsonl` and 1
in `models.jsonl`: table-only seeding could never include it. Fresh repro (state
dir file count 0, empty HOME): `spawn P1_CODING` rc 0,
`policy-gate-missing-row` count **0**, hop 2
`deepseek-duckbrain-sync/deepseek-flash` present and routable, bootstrap note
still `first-run bootstrap: all providers OPEN`. So the row is a stale record —
recorded as an `audit` event on it, not rewritten, not duplicated. Residual
(lane still bills `unknown`/`plan: null` for want of a providers.jsonl lifecycle
row) was deliberately NOT filed: the billing-count reconciliation is already
`TR-1000976681059-1`, `unknown_billing_hops` is a first-class JSON field, and the
per-hop text line honestly prints `unknown`, so there is no user-visible lie.

**`ci-act`: narrowed, still UNVERIFIED at execution.** `act --list` rc 0 (one
job `test`, `ci.yml`, events push/pull_request/workflow_dispatch) and
`act -n push --pull=false` rc 0 binding all 18 stage entries through
`🏁 Job succeeded`; runner image `catthehacker/ubuntu:act-latest` is present
locally so no pull is needed. Execution was NOT run: the job runs the full
pytest suite and then `scripts/gitreins-guard-tests.sh` re-runs it (~917 s per
suite by the file's own header, 75-min cap) and the host sat at loadavg
36.06/35.51/38.99 on 16 cores. The blocker is runtime budget on this host, not
workflow structure. `gh` is unauthenticated here, which is why the pre-push gate
degrades to `CI GATE: SKIP — CI state unknowable`.

**Rig disclosures (my probes, not the product).** (1) `decide --request-json` is
not a flag — my invention; rc 2 usage dump, corrected to the documented
`--request PATH` before any conclusion. (2) My first census called 4 ids
duplicates by counting `.id` across `tasks.jsonl` and `events.jsonl` in one pass;
per-file recount: `tasks.jsonl` 610 rows / 610 distinct / **0 duplicate ids**,
`events.jsonl` 1190 distinct / 0 — the hits were task ids carried in event rows.
(3) `QA-TASKROUTER-14`'s probe ran on system 3.14.9, not the consumer venv or the
row's 3.12.3.

**Verdict: PROVENANCE-CLEAN, zero new rows filed.** Zero product code, board-row
status, visibility, permission or credential changes. Left in the repo:
`docs/dogfood/2026-12-01-run49-fire7-decay-verification.md`, the evidence dir
`.coding-hermes/evidence/dogfood-20261201-run49-fire7/` (probe scripts and every
captured output; `f7-summary.json` machine-readable), and five `audit` events
(ids 1794115000000000160-164) on `TR-1000976681059309`,
`TR-1000976681059311`, `TR-1000976681059313`, `TR-1000976681059-1`, `PERF-4`.
Memory key: `/dogfood/ticks/task-router/task-router-dogfood-2026-11-30-22-01-19-fire7`.
## Run 49, fire 7 — push outcome

The records commit **LANDED** on the first attempt. `git push origin main` at
`0cdcea822e4dc112cd02f49a70bec71794bc58e3` printed, verbatim:

```
CI GATE: SKIP — CI state unknowable (To get started with GitHub CLI, please run:  gh auth login
Alternatively, populate the GH_TOKEN environment variable with a GitHub API authentication token.). Proceeding.
board_commit_boundary_gate: OK (0 completion flip(s) in the diff, all evidence-bound; 0 off-vocabulary priority emission(s))
=== inv4 (TR-362): diff gate 2dc26201e6c9..0cdcea822e4d ===
  PASS (0 routable perf-less lanes added/changed)
To github.com:coding-hermes/task-router.git
   2dc26201..0cdcea82  main -> main
```

Verified after the push: `git ls-remote origin refs/heads/main` = `0cdcea82`,
local `HEAD` = `origin/main` = `0cdcea82`, `rev-list --left-right --count` =
`0 0`, `git show origin/main:.coding-hermes/dogfood-log.md | grep -c '## Run 49, fire 7'`
= 1, and `git show origin/main:.coding-hermes/board/events.jsonl | grep -c
'179411500000000016'` = 5. Nothing was overridden: no `ALLOW_RED_PUSH`, no
`--no-verify`, no force.

The gate's degradation is the durable risk, not a defect of this fire: the same
pre-push hook that refused earlier run-49 commits over red CI now prints
`SKIP — CI state unknowable` whenever `gh` is unauthenticated and lets the push
through, so a genuinely red main can land in that window. That is an
operator-facing decision; it is disclosed here rather than worked around.

`boardctl validate` on this board still reports the standing pre-existing
FAIL — `RESULT: FAIL (465 error(s), 629 warning(s))`, all on old descending
event-id ordinals — and no error line names any of this fire's five events
(ids `1794115000000000160`-`164`) or the target rows; the full log is in the
evidence dir as `validate.log`. The six owner data files
(`data/lifecycle.jsonl`, `data/state/seed_cache/manifest.json`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) remain modified and
UNSTAGED — this fire neither read them into a staged commit nor reverted them.

## Dogfood run 50 (2026-12-01) — classified proxy (TR-067): jev scorer live, empty-matrix degrade honored, recipe rot found

Tick `task-router-dogfood-2026-12-01-03-03-09`, tested commit `643e742a990074d6e0d466801b6f7a2e5caaf5c2` (HEAD == origin/main, product delta zero since run 49's tested `87eb41a1` after excluding `.coding-hermes/`, `docs/dogfood/`, `skills/`). Consumer: fresh `git archive HEAD` into the scratch root with a real `uv venv` install (`pip install -e .` + duckdb 2.0.1), `router seed` rc 0 (registry 10,570 KB, 2,273 rows / 672 active / 654 priced / 30 providers, `fallback_used=false`), all state under scratch `TASK_ROUTER_HOME`/`ROUTER_STATE_DIR`/`ROUTING_REGISTRY`. **Install leg: inherited, not silent — covered by run 49 fire 1/2's terminal battery (agent `e4ba4967`, fresh-install OK; snapshot sha-256 `02692d57…`) because the product tree is byte-identical since its tested commit; no new bunker launch and no SKIPPED-install-bunker row.** Surface chosen because run 49 never drove it: the classified proxy (TR-067) on port 19491/19492 (9391 is owned by a live fleet listener, pid 3183405, disclosed, untouched).

**What worked live (all arms 200 with additive `_router` metadata).** (1) `x-router-scorer: jev` — the fresh surface — rated the prompt via the JEV decisions endpoint with `complexity_source=jev`, 45.654 s total vs 42.496 s for a direct upstream call, so JEV adds ~1-3 s. (2) `ROUTER_EMPTY_MATRIX_PROFILE=P7_MOCK` on a second instance with a dead classifier: the override APPLIED visibly (`requirements.profile=P7_MOCK`, its own chain shape) and the call degraded to the default profile with `complexity_source=default` — the documented TR-139 visibility holds. (3) `x-router-max-hops: 1` was honored (ladder_len 1; TR-081 fix holds). (4) `passthrough` auth forwarded an invalid caller credential to the upstream and returned its 401 verbatim in 2.072 s with the `_router` block still attached — the gate is not weakened silently. (5) Gate honesty: `_router.exclusions`/`gate_reasons`/`skipped_hops` name every lane kept out of the served chain, by mechanism — outcome-floor gate (`gpt-6-luna completion 0.25 < 0.35 floor`, `deepseek-v4-pro 0.00 over 37,646 outcomes`) and a circuit `OPEN until 2026-12-01T03:52:30 (2 failures)` on `xkiro/nvidia/nemotron-3-nano-omni` opened by this dogfood's own earlier 401 hop failure — and the breaker/outcome state persisted across server restarts (trustworthy durability).

**The defect (PERF-5, P2): on the README's documented upstream the classifier scorer can never classify.** The gateway's `/v1/models` serves exactly one id (`Hermes Agent`) and answers classify calls in ~40 s (agent-class pipeline); the boot self-check pings with a hardcoded `timeout_s=10` (`scripts/router_server.py:6128`) and times out on every start ("starting anyway (transient)"), and the per-request classify at `scripts/router_server.py:3655` runs two unlabeled default lanes of 60 s each (`scripts/router_classify.py:312/319`) before degrading: measured classifier arm 125.066 s (fresh server) / 86.9-121.2 s (repeats), every one ending `complexity_source=default` with `_router.degraded_wall_s=120.0`. The `ROUTER_CLASSIFIER_TIMEOUT_S` knob exists but the recipe never sets it. Filed `TR-1000976681059314` (P2, docs) for the recipe itself: the 2026-09-21 verified recipe's upstream is now agent-class, so every routed call bills ~47k injected input tokens regardless of prompt size (measured `$0.0024-$0.0075`/call) and takes 26.9-125.1 s — the `_router` cost figure is honest (`price_basis: public split`), the pairing is what should be disclosed. Neither finding is owned by an existing row (checked PERF-2/PERF-4/TR-320-323: different surfaces/mechanisms).

**Verdict: PROMISING-BUT-ROUGH, surface-scoped.** The proxy contract is genuinely working software — honest metadata, working scorers, bounded ladders, real gates — and jev is the latency-safe scorer on any agent-class upstream; the rough edge is that the README's own recipe routes new users into the one scorer combination that cannot succeed on it. Zero product code, board-row status (beyond the two new pending rows), visibility, permission or credential changes; the six owner data files stayed modified and UNSTAGED. Left in the repo: `docs/dogfood/2026-12-01-run50-integration.md`, `docs/dogfood/2026-12-01-run50-diagnostics.md`, `.coding-hermes/evidence/dogfood-20261201-run50/` (full payloads, digests, server logs, validate.log, proxy-results.json fingerprint `adf5b058…`), a proxy/scorer section in `skills/task-router-usage/SKILL.md`, board rows `PERF-5` + `TR-1000976681059314` (appender: `APPENDED=2 PRIOR=610 TOTAL=612`; duplicate-id census 0; `boardctl validate` still FAIL 465/629 on pre-existing descending event ordinals, none naming the new rows). Memory key `/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09` (record id `2d747eb0-46e9-41e2-b36c-aa03e320e2eb`, verified present on disk before this entry was written).

## Dogfood run 50, delivery 2 (2026-12-01) — provenance closeout, AC-pin decay, prior records pushed

Scheduler tick `task-router-dogfood-2026-12-01-03-03-09`, second delivery of
the same label. This is the records-only provenance closeout: delivery 1
already completed a fresh documented product surface (the TR-067 classified
proxy, above) and left no open product clause, so no product arm was re-run.

**Census: 2 deliveries, one gateway session, no foreign owner.** Counted from
the `agent.turn_context` family in `~/.hermes/logs/agent.log`/`.1` with
`history=0` and the tick label: `2026-11-30 22:03:22,758` (seat glm-5.3-flash,
delivery 1) and `2026-11-30 22:54:55,344` (seat deepseek-flash, delivery 2) —
both in session `9b09a2e3-0929-499e-a398-8043ca1e30f7`. The shipped census
script (`scripts/re-fire-census.py --repo /home/kara/task-router --tick
<tick> --track PERF-5,TR-1000976681059314`, named flags) agrees: turn_context
count 2, inbound family 0, larger family 2. The scheduler tick row is still
`status=running` with `spawned_at 2026-11-30T22:03:09-05:00` and an empty
`completed_at`; the re-dispatch engine is the close path, not this board.

**Why no product arm.** `git diff 643e742a..a68f2be` (delivery 1's tree) names
only `.coding-hermes/board/*`, `.coding-hermes/dogfood-log.md`,
`.coding-hermes/evidence/*`, `docs/dogfood/*`, `skills/*` — a records-only
delta over the tested commit; the product byte-tree is unchanged. Install leg
stays inherited-covered by run 49 fire 1/2's terminal battery (agent
`e4ba4967`, fresh-install OK): same reasoning delivery 1's entry already
states, quoted rather than re-launched.

**Sibling landed mid-fire; the prior records commit was re-bound, not forced.**
The first push attempt of delivery 1's records commit `a68f2be` was rejected
non-fast-forward: origin gained two QA-lane commits
(`5a1c61b9 qa(task-router-qa): full clean-machine battery; file
QA-TASKROUTER-28, annotate QA-TASKROUTER-7 + INT-CI-34` and `8b339bab fix(ci):
ratchet usability baseline 164 -> 158 defects (INT-CI-34 red-fix)`, the latter
touching only `.coding-hermes/board/*` + `data/state/usability-baseline.json`).
The local records commit was rebased onto `origin/main` with
`git rebase origin/main --autostash` (board merge driver: `613 rows (611 ours
+ 612 theirs, base 610)`; local main stayed 1 ahead / 0 behind). The re-bound
records commit is `ea2eff4c27d6a9e293870d0ed4e292963d23cde0`, and its normal
ff push printed verbatim:

```
CI GATE: ea2eff4c2 has no completed run (no runs found) — checking main tip 8b339bab2.
CI GATE: 8b339bab2 has no completed run (1 run(s) in flight) — proceeding.
board_commit_boundary_gate: OK (0 completion flip(s) in the diff, all evidence-bound; 0 off-vocabulary priority emission(s))
=== inv4 (TR-362): diff gate 8b339bab2af3..ea2eff4c27d6 ===
  PASS (0 routable perf-less lanes added/changed)
To github.com:coding-hermes/task-router.git
   8b339bab..ea2eff4c  main -> main
```

Post-push: local `HEAD` = `origin/main` = `ea2eff4c27d6a9e293870d0ed4e292963d23cde0`,
`rev-list --left-right --count HEAD...origin/main` = `0 0`. No
`ALLOW_RED_PUSH`, no `--no-verify`, no force; and the gate's own wording is
quoted as printed — a gate that *proceeds while a run is still in flight*
remains an operator-facing risk, not a green CI claim.

**AC-pin decay: every pin intact, zero new rows.**
- `PERF-5` (pending P2): `scripts/router_server.py` boot self-check still
  passes the literal `timeout_s=10` at `:6128`; `scripts/router_classify.py`
  still defaults both primary and fallback lanes to 60 s at `:312`/`:319`;
  README still has no `ROUTER_CLASSIFIER_TIMEOUT_S` mention (grep exit 1);
  evidence fingerprint `adf5b058…` byte-matches `proxy-results.json`. LIVE.
- `TR-1000976681059314` (pending P2): README line 339 still reads
  `### Verified recipe (live-tested 2026-09-21 on :9391, real requests)` and
  still discloses neither the agent-class upstream nor the token/latency cost.
  LIVE.
- `ci-act` remains UNVERIFIED at execution (runtime budget, unchanged by any
  product delta); `QA-TASKROUTER-14` remains open and unreproduced here.

Board stays healthy after the merged rebase: `tasks.jsonl` now 613 rows, 613
distinct ids, 0 duplicate ids; `PERF-5` and `TR-1000976681059314` both still
`pending`. Zero product code, board-row status, visibility, permission or
credential changes; the six owner data files (`data/lifecycle.jsonl`,
`data/state/seed_cache/manifest.json`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stayed modified
and UNSTAGED. This delivery leaves:
`.coding-hermes/evidence/dogfood-20261201-run50-fire2/` (`summary.json`,
`decay-notes.txt`), `decay-notes.txt` anchored to the AC rows, and the child
memory key `/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire2`
(record id `08997dbb-7ce0-4188-a783-786b5460640e`, verified on disk
(`event/2026-11/current.jsonl`) before this entry was written). The delivery's
own records commit follows this entry and is pushed with the same gate
evidence in its own push note.

## 2026-12-01 — Run 50 fire 3 (third delivery): fresh-head lifecycle consistency

Tick `task-router-dogfood-2026-12-01-03-03-09`, third delivery of the same label,
tested commit `d10918531291e99ab2ef8ec89afe5a7522739ae7` (fresh `git clone --no-local`;
the shared checkout's six owner data files stayed modified and unstaged). The
dispatch-plane fact comes first: the scheduler tick row is still
`status=running`, `spawned_at=2026-11-30T22:03:09-05:00`, `completed_at` empty
after ~95 minutes, `exit_code=0`, zero commits/board commits; this is a re-fire
of a never-closed tick, not a new run identity.

**Promise tested:** a fresh clone can install, seed, validate and resolve a
real model ladder from the committed data. **Verdict: PROMISING-BUT-ROUGH,
trust-scoped.** The CLI worked (seed rc 0, 10,570 KB registry; `validate
--json` valid=true 14 checks; `spawn P1_CODING` 22 hops, head
xkiro/openai/gpt-6-luna; estimate 22 hops/$5.855 chain), but a dead provider
still contributed premium fallback lanes.

**Top findings:**
1. `TR-1000976681059315` — committed `providers.jsonl` says xkiro-2 is
   `archive=true, valid_to=2026-11-16` and "routing must not serve premium on
   it", yet four child rows remain unretired (`gpt-6.2-astra` $9.28/M,
   `gpt-6.2-sol` $2.32/M, `glm-5.3-flashx` and `glm-5.3-flashx-legal`
   $0.4052/M). `router spawn P0_FORE` ranks three at hops 5/7/14. The
   eligibility code checks only model lifecycle (`router_seed.py:2260`,
   `router_spawn.py:3588-3600`), never the provider archive. Distinct from
   `TR-1000976681059311` (xkiro primary only).
2. The install leg was explicit, not inherited: `bunker-mvp` agent `96af9a35`
   fresh install OK; `tests FAIL` is the known `QA-TASKROUTER-14` CPython 3.12
   `::ffff:127.0.0.1` loopback assertion at `tests/test_metrics_endpoint.py:350`
   (1 failed, 942 passed, 10 skipped in 626.87 s). The battery's final collect
   also graded `ci-pass FAIL` / `ci-act UNVERIFIED` on the same native failure
   plus a 1800 s act timeout (`QA-TASKROUTER-20-R2`), and
   `chaos-disconnect UNVERIFIED` on the known `QA-TASKROUTER-10` / `-16-R2`
   surface; no new battery row was filed (final `install-bunker.jsonl` sha
   `6c814ac8…`).
3. No new perf row: cold seed 50.52 s at loadavg 32.8–45.1 (same mechanism as
   PERF-3 at 93.7–96.8 s/load 48); warm `spawn P1_CODING` 433.9 ms ± 65.9 ms
   on an **empty outcomes store**, so explicitly not a PERF-2 re-measurement.

**Time-to-first-success:** fresh clone to seeded `router spawn` in ~55 s
(50.52 s seed + 1.48 s cold spawn), zero source reads on the happy path.
**Friction:** provider lifecycle is not transitive; bunker toolchain bootstrap
takes ~15 min before the suite; `bunker-qa.sh` is bash, not Python.

Left in the repo: `docs/dogfood/2026-12-01-run50-fire3-integration.md`,
`docs/dogfood/2026-12-01-run50-fire3-diagnostics.md`, the provider-archive
audit section in `skills/task-router-usage/SKILL.md`, evidence under
`.coding-hermes/evidence/dogfood-20261201-run50-fire3/`, and board row
`TR-1000976681059315`. No product code, existing-row status, visibility,
permission or credential changes.

Memory key `/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire3`
(record id `98e4de94-eee8-44fb-89fc-740a135dc896`, verified present on disk
(`event/2026-11/current.jsonl` line 383) before this entry was committed.

## 2026-12-01 — Run 50 fire 4 (fourth delivery): records-only provenance; all AC pins live

Tick `task-router-dogfood-2026-12-01-03-03-09`, fourth delivery of the same
label. This is the records-only provenance closeout: delivery 3 completed the
fresh documented product arm and left no open product clause, so no product arm
was re-run and zero rows were filed.

**Census: 4 deliveries, one gateway session, no foreign owner.** Counted from
the `agent.turn_context` family over `~/.hermes/logs/agent.log*` with
`history=0`: `2026-11-30 22:03:22,758` (glm-5.3-flash), `22:54:55,344`
(deepseek-flash), `23:08:31,950` (cline-pass/kimi-k3) and
`2026-12-01 00:31:48,022` (kimi-k3), all in session
`9b09a2e3-0929-499e-a398-8043ca1e30f7`. The scheduler tick row is still
`status=running`, `spawned_at=2026-11-30T22:03:09-05:00`, `completed_at` empty,
`code_commits=0`, `board_commits=0` after ~2h40m. The re-dispatch engine is the
close path, not this board.

**Why no product arm.** Delivery 3 tested product commit
`d10918531291e99ab2ef8ec89afe5a7522739ae7` (fresh clone → seed → validate →
spawn P1_CODING/P0_FORE → xkiro-2 provider-archive audit) and filed
`TR-1000976681059315`. From that commit to the current `origin/main` tip
`3e15ed1b93af1c9eaad4d1a3f0958202d0611ed1` the product tree is byte-identical:
`git diff --stat d1091853..origin/main -- ':!.coding-hermes' ':!docs/dogfood'
':!skills'` is empty. Only board, log, delivery-3 evidence, delivery-3 docs and
the usage skill changed. The completed workflow remains reusable.

**Install leg: covered by the delivery-3 terminal battery, not a silent pass.**
The committed 25-row ledger
`.coding-hermes/evidence/dogfood-20261201-run50-fire3/install-bunker.jsonl`
(agent `96af9a35`, bunker-mvp) records `fresh-install OK` (duckdb-2.0.1,
pyyaml-6.0.4, task-router-0.3.0) and `tests FAIL` only on the known
`QA-TASKROUTER-14` CPython 3.12 `::ffff:127.0.0.1` assertion at
`tests/test_metrics_endpoint.py:350` (1 failed, 942 passed, 10 skipped in
626.87 s). `ci-pass FAIL` carries the same native failure plus an act-leg
timeout; `ci-act UNVERIFIED` (rc=124, `QA-TASKROUTER-20-R2` owns the act budget)
and `chaos-disconnect UNVERIFIED` (known `QA-TASKROUTER-10`/`-16-R2` surface).
No install cell is uncovered; no new bunker launch and no SKIPPED-install row.

**AC-pin decay: every pin live, zero new rows.**
- `PERF-5` (pending P2): `scripts/router_server.py:6128` still passes the literal
  `timeout_s=10`; `scripts/router_classify.py:312/319` still defaults the primary
  and fallback lanes to 60 s; README has 0 occurrences of
  `ROUTER_CLASSIFIER_TIMEOUT_S`; `proxy-results.json` sha256 is still
  `adf5b058c1ba22d72f51b280c70daed088c355034d445e0e5633c48023297985`.
- `TR-1000976681059314` (pending P2): README line 339 still reads
  `### Verified recipe (live-tested 2026-09-21 on :9391, real requests)`; the
  README still has 0 occurrences of `agent-class`, `46996` or `~47k`.
- `TR-1000976681059315` (pending P2): committed `providers.jsonl` still has
  xkiro-2 `archive=true`, `valid_to=2026-11-16`, while four child rows remain
  unretired (`openai/gpt-6.2-astra`, `openai/gpt-6.2-sol`,
  `z-ai/glm-5.3-flashx`, `z-ai/glm-5.3-flashx-legal`); delivery-3
  `spawn-p0-fore.json` still ranks xkiro-2 at hops 5/7/14.
- `TR-1000976681059311` (pending P1) remains live and is still the dependency
  named by `TR-1000976681059315`'s acceptance.

**Board:** 615 rows, 615 distinct ids, 0 duplicate ids; the four tracked rows
above remain `pending`. Nothing filed, no existing row status changed.

**Records defects disclosed, not rewritten.** (1) Fire-3 memory record
`98e4de94-eee8-44fb-89fc-740a135dc896` says the suite and act were "still
running at collection"; the committed 25-row ledger and the final log entry show
terminal cells, and those are authoritative. (2) Fire-3 `summary.json` spells
the failing path `tests/test_metrics_endpoint.py.py`; the actual cell path is
`tests/test_metrics_endpoint.py:350`.

**Verdict: PROVENANCE-CLEAN, surface-scoped.** Zero product code, board-row
status, visibility, permission or credential changes; the six owner data files
stayed modified and UNSTAGED. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-run50-fire4/` (`summary.json`,
`decay-notes.txt`) and the child memory key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire4`
(record id `faa58bcd-0ea1-4da6-853e-baaf100a3a35`, verified by exact-key recall
and on disk at `event/2026-12/current.jsonl` before this entry was written).
The delivery's records commit follows this entry and is pushed with the same
gate evidence in its own push note.

## 2026-12-01 — Run 50 fire 4 push outcome: records landed at 44fc1f6b

The records commit rebased from `26df1387` onto the new origin tip
`c2a15c050e91` (registry seed for memory-fabric-foreman) and was pushed as
`44fc1f6b98c707e235868fcfca4f3fd0e202ae63`. No `--force`, no `--no-verify`,
no `ALLOW_RED_PUSH`. The pre-push gate printed:

```
CI GATE: 44fc1f6b9 has no completed run (no runs found) — checking main tip c2a15c050.
CI GATE: c2a15c050 has no completed run (1 run(s) in flight) — proceeding.
board_commit_boundary_gate: OK (0 completion flip(s) in the diff, all evidence-bound; 0 off-vocabulary priority emission(s))
=== inv4 (TR-362): diff gate c2a15c050e91..44fc1f6b98c7 ===
  PASS (0 routable perf-less lanes added/changed)
To github.com:coding-hermes/task-router.git
   c2a15c05..44fc1f6b  main -> main
```

Remote parity was verified, not assumed: `git ls-remote origin refs/heads/main`
returns `44fc1f6b98c707e235868fcfca4f3fd0e202ae63`, equal to local `HEAD` and
`origin/main`; the pushed tree carries the fire-4 summary whose verdict reads
`PROVENANCE-CLEAN, surface-scoped; zero new product rows`, and carries exactly
one `Run 50 fire 4` occurrence at the time of that commit. To keep the rebase
clean, the six owner data files were copied out, the tree was reset to
`c2a15c05`, the records commit replayed, and the six files restored; their
sha256 values match the pre-rebase snapshots exactly and they remain modified
and UNSTAGED. This note is itself committed and pushed in a follow-up; the gate
text above belongs to the records commit, not to the note's own push.

## 2026-12-01 — Run 50 delivery 6: fresh consumer at 71608737 and the AUG ask loop

Tick `task-router-dogfood-2026-12-01-03-03-09`, **sixth delivery** of the label. The
`agent.turn_context` census finds five prior arrivals (`22:03:22`, `22:54:55`,
`23:08:31`, `00:31:48`, `01:17:02`); the `01:17:02` arrival has no separate log
section, so this entry records the sixth delivery and does not pretend the fifth was
closed by prose. Tested commit **`716087372d3d253b8bdc66b37d4152a7e52f472b`** (HEAD ==
`origin/main` at test time). The product tree changed during the tick: `3f870d9f`
merged `wt/AUG-SURGERY-1` (new `scripts/router_ask.py`, `router_jev.py` selector,
four ask test modules, heuristic data) and `71608737` added the memory-fabric outcome
probe. The arm was therefore re-run from the new commit; it is not inherited from run
50's `643e742a`.

**Promise tested:** a new consumer can install the current commit, seed, validate,
resolve a real ladder, and use the new ask generator without a key or a network.
**Verdict: PROMISING-BUT-ROUGH, surface-scoped.** The consumer path works end to
end. A `git archive 71608737` + `uv venv --python 3.12` + `uv pip install -e .
pytest duckdb pyyaml` arm, with `HOME`/`TASK_ROUTER_HOME`/`ROUTER_STATE_DIR`/
`TASK_ROUTER_REPO` all in scratch, measured: `router seed` rc 0 in **67.14 s**
(219,272 KB max RSS; 2,273 models, 1,056 projects, 30 providers; 918 satisfiable
ratings), registry 10,823,791 bytes sha256 `e7357ecd…`; `router validate --json`
**0.35 s**, `valid:true`, 14/14 checks, freshness against the archive's own
`data/tables`; five `router spawn memory-fabric-foreman` runs **0.43–0.73 s**
(mean 0.578), `source: registry.json`, `fallback_used:false`, chain 77, head
`xkiro/openai/gpt-6-luna` at `$0.116/M`, context 1,050,000.

**The AUG surface works offline.** `ROUTER_ASK_GENERATOR=heuristic python
scripts/router_ask.py --text ...` measured **0.46 s cold / 0.23 s warm**;
`router_jev.py --text` returned the same `scorer: heuristic`, `model:
ask-heuristic-v1`, 24-category matrix, `score: 1.1667`, `band: mid`, `cost: null`
in **0.13 s**. `ROUTER_ASK_CONFIG={"generator":"heuristic"}` is honored by both
entry points; an unknown generator exits 1 with `ValueError` naming `jev,
heuristic`, not a silent paid fallback. The three new ask modules ran **16 passed
in 2.28 s**. A two-process consumer proved the caches: first ask `cached:false`,
second `cached:true`, post-decision-write `cached:false`; recall round-trips
`[1,0]` for one query/version and `1` for a new `corpus_version` (phase times
0.04 s / 0.03 s). One usability fact is now in the usage skill: there is no
`router ask` subcommand; invoke `scripts/router_ask.py` or `router_jev.py`
directly, and use the latter when you need a single JSON object because
`router_ask.py --text` prints config **and** score.

**The reds are owned, not refiled.** The `fdcaaa33` battery (agent `b9d9dc9b`)
was not silent: `target-binding OK` at `fdcaaa33426c7879fefa2efb2091f1159d615488`,
`fresh-install OK` (`duckdb-2.0.1`, `pyyaml-6.0.4`, `task-router-0.3.0`), `lint`/
`docker_build`/`compose_config` `N/A` by trigger absence, and `tests FAIL rc=1`
with **1 failed, 942 passed, 10 skipped in 667.59 s** at
`tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`
(`::ffff:127.0.0.1` → False on agent CPython 3.12.3). That is open
`QA-TASKROUTER-14`; the controller venv 3.12.13 passes the same node. The fresh
seed's `SEED CACHE MISS 73d6dddd0c98` + `entry rejected ... 8505e3b90c90 !=
4d17881d95c2` is open `TR-1000976681059312`; the xkiro head/lanes are open
`TR-1000976681059311` / `TR-1000976681059315`; the cold seed is `PERF-3`; the
classifier-budget recipe is `PERF-5`. **Board rows filed: 0** — every observation
is already owned, so a sibling row would be a duplicate. At this fire's census the
board was 615 rows / 615 unique ids / 0 duplicate ids; a concurrent run 51
subsequently filed `TASKROUTER-DOGFOOD-1`, so the current board is 616 rows. This
fire filed 0 rows. `boardctl validate` remains the pre-existing `FAIL (465
error(s), 630 warning(s))`, all descending `events.jsonl` ordinals and none naming
this fire.

**Install leg at the changed commit is terminal and not silent.** Because
`fdcaaa33` no longer matched the tree, a second battery was launched at
`71608737`: `TARGET-BINDING verdict=bound`, `fresh-install OK` (`duckdb-2.0.1`,
`pyyaml-6.0.4`, `task-router-0.3.0`), agent `eee04b54` @ bunker-mvp, ttl 4h,
evidence `/tmp/bunker-qa-evidence-20261201T070822Z-1950670.jsonl`. Its `tests`
cell ended `FAIL rc=1` — **1 failed, 958 passed, 10 skipped in 680.24 s** — at the
same known `tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`
(`::ffff:127.0.0.1` False, CPython 3.12.3) owned by `QA-TASKROUTER-14`.
`docker_build` / `compose_config` are N/A by trigger absence. The install cell ran,
so no SKIPPED-install row is needed; the red is not refiled. The fresh consumer
arm above independently proves the current commit installs and its 16 ask tests
pass.

**Left in the repo:** `docs/dogfood/2026-12-01-run50-delivery6-integration.md`,
`docs/dogfood/2026-12-01-run50-delivery6-diagnostics.md`, the ask-loop section in
`skills/task-router-usage/SKILL.md`, and
`.coding-hermes/evidence/dogfood-20261201-run50-delivery6/` (`summary.json`, seed/
validate/spawn/ask captures, two-process consumer outputs, `board-validate.log`,
`battery-fdcaaa33.jsonl`). No product code, board-row status, visibility,
permission or credential changes. The five owner data files
(`data/lifecycle.jsonl`, `data/tables/{model_perf,model_tier,models,providers}.jsonl`)
remain modified and UNSTAGED; the seed-cache manifest is committed by `42679c00`.
## 2026-12-01 — Run 51: the ask loop's configured TTL is parsed but not applied

Tick `task-router-dogfood-2026-12-01-06-54-43`, first delivery of this label. Tested
commit **`716087372d3d253b8bdc66b37d4152a7e52f472b`** (HEAD == `origin/main`). The
surface is the AUG-SURGERY-1 ask loop used as a consumer: install it clean, select
the offline heuristic generator, drive the candidate and recall caches, then honour
the documented configuration.

**Promise tested:** a developer can install the current commit, run the ask loop
without a key or network, and trust `recall_ttl_s` to bound how long an embedding
result is served.
**Verdict: PROMISING-BUT-ROUGH, surface-scoped.** A detached worktree at HEAD plus
`uv venv` + `uv pip install -e .` built `task-router==0.3.0` in 7.76 s and installed
it in 2 ms. `router_jev.py --text` returned one JSON classification in **367.0 ms
mean / 329.0 ms min** over 10 hyperfine runs; import + classify in one cold
interpreter took **37.8 ms**; a candidate-cache hit including process start took
**32.7 ms mean / 29.3 ms min**. Nothing is user-noticeable, so no PERF row and no
profile were warranted. The ask modules passed **16 tests in 3.15 s**.

**One real defect, one row.** `docs/configuration.md:117` says the recall cache TTL
is controlled by `recall_ttl_s` (default 900 s), and `load_config` parses it at
`scripts/router_ask.py:135-143`. But `recall()` at `scripts/router_ask.py:586`
constructs `RecallCache(ttl_s=None)` (default 900 at line 534) and never consults
the config. The probe configured **1 second**, wrote at fake `t=1000`, read at
`t=1030`, and **still received the row**; an explicit `RecallCache(ttl_s=1)` expired
the same row. The existing tests pass an explicit TTL, so the gap is invisible to
all 16. Filed as **`TASKROUTER-DOGFOOD-1`** (bug, P2), with the probe and code
lines in its acceptance. Board census after filing: **616 rows / 616 unique ids /
186 pending**; `boardctl validate` remains the pre-existing `FAIL (465 errors, 630
warnings)` from descending event ids, with no error naming this row or event.

**Install leg is not silent.** The current-commit battery had already been launched
by the preceding fire at 07:08:22Z (`target-binding OK` at `71608737`, agent
`eee04b54` @ bunker-mvp, ttl 4h). This fire collected its JSONL rather than
relaunching: `fresh-install OK` (`duckdb-2.0.1`, `pyyaml-6.0.4`,
`task-router-0.3.0`; artifact `/home/bunker-eee04b54/tools/venv/bin/router`), `lint
N/A`. Its test cell is **not green**: `1 failed, 958 passed, 10 skipped in 680.24 s`
at the known CPython loopback assertion
(`tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`), already owned
by `QA-TASKROUTER-14`; docker/compose are N/A by trigger absence. The install cell
ran, so no SKIPPED-install row is needed, and the test red is not refiled.

**Left in the repo:** `docs/dogfood/2026-12-01-run51-integration.md`,
`docs/dogfood/2026-12-01-run51-diagnostics.md`, the known-bug warning in
`skills/task-router-usage/SKILL.md`, and
`.coding-hermes/evidence/dogfood-20261201-run51/` (`summary.json`, probe rig and
JSON, hyperfine captures, cold-import timing, ask test output, `install-bunker.jsonl`).
No product code, existing board-row status, visibility, permission or credential
changes. The owner data files remain modified and UNSTAGED.

## 2026-12-01 — Run 50 delivery 7 (seventh delivery): records-only provenance; product byte-identical at 71608737

Tick `task-router-dogfood-2026-12-01-03-03-09`, **seventh delivery** of the
label. The `agent.turn_context` census over `~/.hermes/logs/agent.log*` finds
seven distinct arrivals, all in one gateway session
(`9b09a2e3-0929-499e-a398-8043ca1e30f7`, no foreign owner): `2026-11-30
22:03:22` (glm-5.3-flash), `22:54:55` (deepseek-flash), `23:08:31`
(cline-pass/kimi-k3), `2026-12-01 00:31:48` (kimi-k3), `01:17:02`
(~moonshotai/kimi-latest), `02:29:43` (cline-pass/kimi-k3) and `03:00:35`
(kimi-k3, this fire). The scheduler row for this label is `failed` at
`2026-12-01T01:03:23-05:00` with `gateway HTTP 502 and exec fallback disabled`;
this delivery is a re-dispatch of that label, not a new run identity.

**Why no product arm.** Delivery 6 and Run 51 both completed product arms at
the same tested commit `716087372d3d253b8bdc66b37d4152a7e52f472b`. At fire start
`HEAD` was `34701f79a167c3814f43c2106351ef3732f561ef`, equal to `origin/main`.
Mid-fire the `task-router-qa` lane landed
`e215846ff7fbec8ca77ae111f012aeb1f05245f5` (board-only annotations, no product
path), and a sibling `Run 51 fire 2` provenance commit then landed
`956edaba6c2d17010fae97a3eb51ec5d62284ba4` (records only); this fire
fast-forwarded onto both. Measurement-time `HEAD` is `956edaba`, equal to
`origin/main` (`git rev-list --left-right --count HEAD...origin/main` =
`0 0`), and this delivery's records commit is built on top. The product tree
remains byte-identical to the tested commit:
`git diff --stat 71608737..HEAD -- ':!.coding-hermes' ':!docs/dogfood'
':!skills'` is empty. The only delta is records: the board row/event for Run
51's `TASKROUTER-DOGFOOD-1`, the QA lane's board-only `e215846f`, the sibling
`Run 51 fire 2` records commit `956edaba`,
`.coding-hermes/dogfood-log.md`, the run-50 delivery-6 and run-51 evidence
directories, their two docs pairs, and `skills/task-router-usage/SKILL.md`. A
duplicate delivery is a provenance check, so no use leg was re-run and no new
timing was taken; a records-only fire carries no measurement by definition.

**Install leg: inherited-covered, explicit.** The committed
`.coding-hermes/evidence/dogfood-20261201-run51/install-bunker.jsonl`
(sha256 `34e544f017be689dbd38e20c23dbbe0773dc3652a188616817685d21f77dca14`,
17 rows) records `target-binding OK` at
`716087372d3d253b8bdc66b37d4152a7e52f472b`, `fresh-install OK`
(`duckdb-2.0.1`, `pyyaml-6.0.4`, `task-router-0.3.0`; artifact
`/home/bunker-eee04b54/tools/venv/bin/router`, agent `eee04b54` @
bunker-mvp). Its test cell is **not green** — `1 failed, 958 passed, 10
skipped in 680.24 s` at the known CPython loopback assertion
(`tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`),
already owned by `QA-TASKROUTER-14`; docker/compose are N/A by trigger
absence. The install cell ran and is terminal, so no
SKIPPED-install-bunker row is needed and the red is not refiled.

**AC-pin decay: every owned pin live, zero new rows.**
- `PERF-5` (pending P2): HEAD `scripts/router_server.py:6128` still passes the
  literal `timeout_s=10`; `scripts/router_classify.py:312/319` still defaults
  the primary and fallback lanes to 60 s; HEAD `README.md` has zero
  `ROUTER_CLASSIFIER_TIMEOUT_S` occurrences; `proxy-results.json` sha256 is
  still `adf5b058c1ba22d72f51b280c70daed088c355034d445e0e5633c48023297985`.
- `TR-1000976681059314` (pending P2): HEAD README line 339 still reads
  `### Verified recipe (live-tested 2026-09-21 on :9391, real requests)` and
  still has no `agent-class` occurrence.
- `TR-1000976681059315` (pending P2): HEAD `data/tables/providers.jsonl` still
  has `xkiro-2` `archive=true`, `valid_to=2026-11-16`, while the four named
  children remain unretired at HEAD (`openai/gpt-6.2-astra`,
  `openai/gpt-6.2-sol`, `z-ai/glm-5.3-flashx`,
  `z-ai/glm-5.3-flashx-legal`; `archive=false`, `valid_to=null`,
  `disabled=null`). Their `P0_FORE` ranking evidence is the committed
  delivery-3 `spawn-p0-fore.json`.
- `TR-1000976681059311` (pending P1): HEAD `providers.jsonl` still has `xkiro`
  `archive=false`, `valid_to=null`, plan `$200 coding`; 49 xkiro model rows
  remain unarchived/undisabled at HEAD, 27 of them with `valid_to=null`. The
  owner retirement is present only in the dirty working tree, exactly as the
  row states.

**Board and validation.** `tasks.jsonl` is 616 rows / 616 distinct ids / 0
duplicate ids / 186 pending; Run 51's `TASKROUTER-DOGFOOD-1` and its
`task_created` event are both in the committed tree. `boardctl validate`
remains the pre-existing `FAIL (465 error(s), 630 warning(s))`, all descending
`events.jsonl` ordinals and none naming this fire. This delivery filed zero
rows and changed no existing row status.

**Verdict: PROVENANCE-CLEAN, surface-scoped; zero new product rows.** Zero
product code, board-row status, visibility, permission or credential changes;
the five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stayed modified
and UNSTAGED. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-run50-delivery7/` (`summary.json`,
`delivery-census.txt`, `decay-notes.txt`, `receipt.txt`) and this entry. Memory
key `/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-delivery7`
(record id `9cac8e13-00ee-45c5-ad59-955615348894`, verified by exact-key recall
and on disk at `event/2026-12/current.jsonl` before this entry was written).

## 2026-12-01 — Run 51 fire 2: provenance close, all AC pins live, install leg covered

Tick `task-router-dogfood-2026-12-01-06-54-43`, third fire of the label and a
**records-only provenance close**: fires 1–2 of this label each completed a fresh
product arm (fresh consumer at `71608737`; the ask-loop TTL contract) and neither left
an open clause, so this delivery does not re-walk a walked surface and files no new
product row.

**Dispatch plane first.** At the first read the tick row
`task-router-dogfood-2026-12-01-06-54-43` was `status=running`, `spawned_at`
`2026-12-01T01:54:43-05:00`, `completed_at` empty, `session_id` `""`, `tokens_in` 0,
`tokens_out` 0, `worker_count` 0, `cost_usd` 0; it closed `failed` at
`2026-12-01T03:04:52-05:00` while this fire was still running. The label's delivery
lines are `01:54:50,984` (history=0, cline-pass/kimi-k3), `02:28:42,447` (history=125,
continuation turn in the same session) and `02:51:57,379` (history=0, gpt-6.1-sol) — two
history=0 dispatches, so this is the third fire. All three task-router dogfood tick rows
in the window are `failed` (`06-54-43`, `03-03-09`, `11-30-22-01-19`): the re-dispatch
engine is the tick-close path marking a session that did run and did push records as
failed, not a product fault, and it is reported here rather than filed against
task-router.

**Tested tree and product delta.** Tested commit
`716087372d3d253b8bdc66b37d4152a7e52f472b` (HEAD at fire start
`34701f79a167c3814f43c2106351ef3732f561ef`). Mid-fire the `task-router-qa` lane landed
`e215846ff7fbec8ca77ae111f012aeb1f05245f5` (`qa(task-router-qa): full clean-machine
battery on tip fdcaaa33; annotate 9 QA owners + INT-CI-19`, 10 board row rewrites, no
product path), and this fire fast-forwarded onto it before writing. The product delta
`71608737..e215846f` is **empty** under the quoted allowlist — every path except
`.coding-hermes/**`, `docs/dogfood/**` and `skills/task-router-usage/**` — so the walked
surface is byte-identical to the tested commit (55 changed paths in the range, all
records, evidence or docs). Command and empty stdout:
`.coding-hermes/evidence/dogfood-20261201-run51-fire2/product-delta.txt`.

**AC-pin decay check, all live.** `TASKROUTER-DOGFOOD-1` is still `pending`, unclaimed
(`worktree` and `branch` null). Its anchors still hold at HEAD:
`docs/configuration.md:117` documents the 900 s default, `scripts/router_ask.py:135-143`
parses `recall_ttl_s`, `scripts/router_ask.py:586` still reads
`cache = cache if cache is not None else RecallCache(ttl_s=ttl_s)`, and
`grep load_config scripts/router_ask.py` has no hit inside `recall()` — the config value
is still never consulted, so a correct fix will not grade FAIL on a drifted pin. The
row's cited evidence (`ask-loop-probe.json`, `ask-loop-probe.py`) resolves in the
committed tree. Full capture:
`.coding-hermes/evidence/dogfood-20261201-run51-fire2/ac-pin-check.txt`.

**Install leg is covered, not silent.** The inherited battery at `71608737`
(agent `eee04b54` @ bunker-mvp) is terminal: `fresh-install OK` (`duckdb-2.0.1`,
`pyyaml-6.0.4`, `task-router-0.3.0`), tests `1 failed, 958 passed, 10 skipped in
680.24 s` at `tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`
(owned by `QA-TASKROUTER-14`). The product surface is unchanged since that commit, so no
battery was relaunched and no SKIPPED-install row is due.

**Performance: nothing a user would feel.** No re-measurement (identical tree); the
stored run-51 numbers are re-read from the committed evidence by field query, not from
memory: `router_jev.py --text` 367.0 ms mean / 329.0 ms min / 411.1 ms max over 10
hyperfine runs, import+classify cold 37.8 ms, candidate-cache hit 32.7 ms mean / 29.3 ms
min. No PERF row.

**Board census (committed tree at the new tip).** `tasks.jsonl` 616 rows / 616 ids /
0 duplicate id classes; `events.jsonl` 1223 rows / 1199 ids / 0 duplicate id classes /
24 id-less rows counted separately; `fixtures.jsonl` 3 / 3 / 0. `TASKROUTER-DOGFOOD-1`
carries exactly one `task_created` event (`1794115000000000168`). `boardctl validate`
remains the pre-existing `FAIL (465 error(s), 630 warning(s))` from descending event
ordinals, with no error naming this row. **Rows filed by this fire: 0.**

**Records defects disclosed, prior entries left unedited.** (1) Run 51's entry calls
itself "first delivery of this label", but the label's first dispatch was `01:54:50`,
which recorded itself under the older label `03-03-09` as run 50 delivery 6 — run 51 is
the label's second dispatch and this fire the third. (2) The fire at `02:51:57` wrote no
DuckBrain key of its own (it only amended run 50's terminal-battery records in
`34701f79`); the `-close`/`-final` keys belong to the run-51 fire. (3) Run 51's "16
tests in 3.15 s" is `summary.json` `tests.wall_s`; pytest printed `16 passed in 0.47s`
(`ask-tests.txt`) — same run, two measures.

**Run record:** DuckBrain `task-router` namespace
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-06-54-43-fire2`
(record `513a9651-514d-4564-bd02-785112b0f760`, partition `event/2026-12/`, verified by
grep on the partition file).

**Left in the repo:** `.coding-hermes/evidence/dogfood-20261201-run51-fire2/`
(`summary.json`, `product-delta.txt`, `product-delta-paths.txt`, `ac-pin-check.txt`,
`board-census.txt`, `board-validate.log`, `dispatch-plane.txt`, `delivery-census.txt`,
`head-state.txt`) and this entry. No product code, board-row status, visibility,
permission or credential change. The five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) remain modified and
UNSTAGED.
## 2026-12-01 — Re-fire 4: provenance clean, records already landed, zero product delta

Tick `task-router-dogfood-2026-12-01-06-54-43`, **dispatch 4** of the label. The
label's walk was completed by the earlier dispatches (run 50 delivery 6/7, run 51,
run 51 fire 2), so this delivery is a provenance check — no product walk was
repeated, no timing re-taken, no row minted.

**Dispatch-plane fact first.** The tick row is terminal-**failed**:
`status=failed`, `outcome=failed`, `spawned_at 2026-12-01T01:54:43-05:00`,
`completed_at 2026-12-01T03:04:52-05:00`, error
`gateway HTTP 502 and exec fallback disabled: gateway POST: HTTP 502: timed out`
— yet the label was re-delivered three more times and every delivery did real
records work. The session works and the row cannot say so; that mismatch is the
one thing here a human can act on. `task-router-dogfood` is `enabled=1`,
`cooldown_pin_s=259200` (`fleet-toml-import`), `worker_model=gpt-6-luna`,
`worker_provider=opencode-go-2`, `dogfood_output_count=4`,
`dogfood_zero_output_streak=0`.

**Delivery census (agent.log `agent.turn_context`, the authoritative per-dispatch
line).** Four matches, all in ONE session `cdc9de9d-e2e9-4d18-ae07-298f5748ab57`:
`01:54:50` (history=0), `02:28:42` (history=125, a continuation, not a dispatch),
`02:51:57` (history=0), `03:23:55` (history=0) — three dispatches before this one.
One session id throughout means no foreign concurrent worker owned the lane; the
product deltas another process committed mid-fire were records-only (below).

**Product surface unchanged.** The install battery graded `71608737`;
`git diff --name-only 71608737..HEAD -- . ':!.coding-hermes'` returns exactly five
paths — `docs/dogfood/2026-12-01-run50-delivery{6-integration,6-diagnostics}.md`,
`docs/dogfood/2026-12-01-run51-{integration,diagnostics}.md`,
`skills/task-router-usage/SKILL.md` — and **no** path under `task_router/`,
`scripts/`, `tests/`, `pyproject.toml` or `Makefile`. Records and docs only, so
the install leg stays covered: no battery relaunched, no SKIPPED-install row due.

**Records that were stranded are now landed — by a concurrent writer, not by me.**
At this fire's first read the tree carried an uncommitted 82-line delivery-7 entry
plus an untracked evidence dir. Both were committed as `ad173d1c` (03:29:16) and
re-committed with the boundary separator as `ff7efea6` (03:31:10), which is now
`HEAD == origin/main`. `git diff --stat ad173d1c ff7efea6` is one inserted line.
This fire pushed nothing of its own product-wise; it verified the pushed state and
left the stray working-tree separator out of the record.

**AC pins re-verified live at `ff7efea6` (commands in the evidence dir).**
- `PERF-5` (pending P2): `scripts/router_server.py:6128` still `timeout_s=10`;
  `scripts/router_classify.py:312/319` still default primary and fallback to 60 s;
  `README.md` still has zero `ROUTER_CLASSIFIER_TIMEOUT_S`.
- `TR-1000976681059314` (pending P2): `README.md:339` still reads
  `### Verified recipe (live-tested 2026-09-21 on :9391, real requests)`; zero
  `agent-class` occurrences.
- `TR-1000976681059311` (pending P1): `git show HEAD:data/tables/providers.jsonl`
  still carries `"id": "xkiro", "plan": "$200 coding"`; the owner's
  `DROPPED 2026-11-30 (Bane ruling …)` text exists only in the dirty, unstaged
  `data/tables/providers.jsonl`.
- `TR-1000976681059315` (pending P2): HEAD `xkiro-2` still reads
  `"plan": "DEAD 2026-11-16: plan coverage lapsed, wallet empty …"` while the
  named children remain routable in the delivery-3 `spawn-p0-fore.json` evidence.

**Board.** `tasks.jsonl` 616 rows / 616 distinct ids (`jq -r .id`), 186 pending,
`TASKROUTER-DOGFOOD-1` present once; `events.jsonl` 1223 rows. `boardctl validate`
is the unchanged pre-existing `FAIL (465 error(s), 630 warning(s))` on descending
event ordinals, nothing naming this fire. **Rows filed: 0**; no row status changed.

**Performance.** Nothing re-measured, because the tree is byte-identical to the one
run 51 measured (`router_jev.py --text` 367.0 ms mean over 10 hyperfine runs,
cold import 37.8 ms, cache hit 32.7 ms). Re-timing a tree nobody changed manufactures
noise, not a finding — no PERF row, and the outstanding `PERF-5` timeout pin above is
the only perf work this project owes.

**Verdict: PROVENANCE-CLEAN (duplicate delivery); zero product rows.** No code, no
board-row status, no visibility, permission or credential change. The five owner
data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified and
UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-refire4/` (`delivery-census.txt`,
`ac-pins.txt`) and this entry.
## 2026-12-01 — Re-fire 6: dispatch-plane failure, zero product delta, records landed

Tick `task-router-dogfood-2026-12-01-06-54-43`, **dispatch 6** of the label. The
committed walk was completed by the earlier deliveries; this is a provenance-only
close. No product walk was repeated, no timing re-taken, and no row was minted.

**Dispatch-plane fact first.** The tick row is terminal-**failed**: `status=failed`,
`outcome=failed`, `spawned_at 2026-12-01T01:54:43-05:00`,
`completed_at 2026-12-01T03:04:52-05:00`, error
`gateway HTTP 502 and exec fallback disabled: gateway POST: HTTP 502: timed out`,
`session_id` empty. The label nevertheless kept arriving and every delivery did real
records work. `task-router-dogfood` is enabled (`cooldown 259200 s`, no
`disabled_at`/`disabled_by`); all nine `task-router*` project rows are enabled with no
disabled marker. Only the tick row is failed; the lane is not parked.

**Delivery census and the missing receipt.** `agent.turn_context` lines carrying this
label show `history=0` at `01:54:50` (dispatch 1), `02:51:57` (2), `03:23:55` (3),
`03:37:44` (5) and `03:41:31` (6), plus one `history=125` continuation at `02:28:42`;
all are in one session `cdc9de9d-e2e9-4d18-ae07-298f5748ab57`, so no foreign
concurrent worker owned the lane. The committed “Re-fire 4” entry records itself as
dispatch 4 but its own census listed dispatches 1–3 and said its `turn_context` line
was absent at census time. The `03:37:44` turn is therefore dispatch 5 and left **no
receipt**; this entry discloses that gap instead of inheriting a clean numbering.
Full capture: `.coding-hermes/evidence/dogfood-20261201-refire6/delivery-census.txt`.

**Product surface unchanged.** HEAD and `origin/main` are both
`7618af9713fe55c93738f29b5afe0b2f9e863b79`; `git rev-list --left-right --count
HEAD...origin/main` is `0 0`. Since the install battery graded `71608737`, the only
changes are five records/docs paths: four `docs/dogfood/2026-12-01-run{50,51}-*.md`
files and `skills/task-router-usage/SKILL.md`. No path under `task_router/`,
`scripts/`, `tests/`, `pyproject.toml` or `Makefile` changed, so the install leg
remains covered and no fresh battery was relaunched.

**Install leg: inherited-covered, explicitly.** The committed run-51 evidence records
a terminal battery at `71608737` (agent `eee04b54` @ bunker-mvp):
`fresh-install OK` (`duckdb-2.0.1`, `pyyaml-6.0.4`, `task-router-0.3.0`), tests
`1 failed, 958 passed, 10 skipped in 680.24 s` at
`tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`, owned by
`QA-TASKROUTER-14`. This fire ran that exact test locally at HEAD as a sanity check:
`1 passed in 0.19 s` (board venv), confirming the failure is environment-specific and
not a fresh regression. No SKIPPED-install-bunker row is due.

**AC pins re-verified live at HEAD.** `PERF-5`: `scripts/router_server.py:6128` still
passes `timeout_s=10`, and `scripts/router_classify.py` still defaults both classifier
lanes to 60 s; `README.md` still has zero `ROUTER_CLASSIFIER_TIMEOUT_S`. The README
still calls its recipe “live-tested 2026-09-21” and has zero `agent-class` mentions
(`TR-1000976681059314`). HEAD `providers.jsonl` still advertises `xkiro` with plan
`$200 coding` while the owner DROPPED ruling exists only in the unstaged file
(`TR-1000976681059311`), and `xkiro-2` remains archived at `valid_to=2026-11-16`
(`TR-1000976681059315`). `TASKROUTER-DOGFOOD-1` is still `pending`, unclaimed
(`worktree`/`branch` null); `scripts/router_ask.py` still reads `recall_ttl_s` from
config but `recall()` constructs `RecallCache(ttl_s=ttl_s)` without consulting it, so
its AC pin is live. Full commands and outputs:
`.coding-hermes/evidence/dogfood-20261201-refire6/ac-pins.txt`.

**Performance: nothing a user would feel, nothing re-measured.** The tree is
byte-identical to the one run 51 measured, so re-timing would manufacture noise. The
stored run-51 numbers are re-read from committed evidence: `router_jev.py --text`
367.0 ms mean / 329.0 ms min / 411.1 ms max over 10 hyperfine runs, import+classify
cold 37.8 ms, candidate-cache hit 32.7 ms mean. No PERF row; the outstanding `PERF-5`
timeout pin is the only perf work this project owes.

**Board.** `tasks.jsonl` 616 rows / 616 distinct ids / 0 duplicate id classes / 186
pending; `events.jsonl` 1223 rows; `TASKROUTER-DOGFOOD-1` carries exactly one
`task_created` event. `boardctl validate` remains the pre-existing
`FAIL (465 error(s), 630 warning(s))` from descending event ordinals, with no error
naming this fire. **Rows filed by this fire: 0.** No row status changed.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-06-54-43-fire6`
(record `5ea0e675-e215-4bb5-9803-20bbaf605544`, partition `event/2026-12/`),
read back by exact key and returning namespace `task-router`.

**Verdict: PROVENANCE-CLEAN (duplicate delivery); zero product rows.** No code,
board-row status, visibility, permission or credential change. The five owner data
files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified and
UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-refire6/` (`delivery-census.txt`,
`ac-pins.txt`, `summary.json`) and this entry.
## 2026-12-01 — Older-tick-label fire 5: records-only provenance at the re-fire-6 tip

Tick label `task-router-dogfood-2026-12-01-03-03-09`, this lane's OLDER dispatch
label (tick stamp 03:03 UTC; the sibling label `…-06-54-43` began 5.8 h later and
owns the `Re-fire N` numbering). The label's walk was completed by earlier
dispatches; this delivery is a provenance check.

**Dispatch-plane fact first.** `/api/v1/ticks` (50-row page) carries exactly one
`task-router-dogfood` tick row — the `06-54-43` row, status `failed` with error
`gateway HTTP 502 and exec fallback disabled: gateway POST: HTTP 502: timed out`
(spawned `01:54:43`, completed `03:04:52`, both `-05`), tokens 0 — while the label
was re-delivered six-plus times with real records work (prior entries). The
`03-03-09` label has no row on the current page at all, so the delivery census
below is the only dispatch evidence for it. The lane itself is healthy:
`enabled=1`, `disabled_at/disabled_by` empty across all 11 `task-router*`
scheduler rows, `worker_model=gpt-6-luna @ opencode-go-2`, pin 259200 s.

**Delivery census (this label).** `agent.turn_context`, history=0 lines only —
seven dispatches before this one, ALL in session `9b09a2e3-…`, one session
throughout so no foreign concurrent worker raced it: `22:03:22`, `22:54:55`,
`23:08:31` (2026-11-30; in rotated log members) and `00:31:48`, `01:17:02`,
`03:00:35`, `03:34:49` (2026-12-01); plus one `history=470` continuation at
`02:29:43` (not a dispatch). This fire = the label's 8th delivery, recorded
per-delivery as fire5 (the label already carries `-fire3` and `-fire4` keys;
`-fire5` was free). Full capture:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire5/delivery-census.txt`.

**Sibling attribution disclosed.** While this fire surveyed, the sibling label's
delivery committed `94423e3a` ("re-fire 6 provenance close", 03:50:26) with
staged rows in the shared index. This fire POLLED rather than committing over
it, then re-derived state at the NEW tip. `HEAD == origin/main == 94423e3a`
(`rev-list --left-right --count` `0 0`); `7618af97..94423e3a` touches only
`.coding-hermes/dogfood-log.md` + three evidence files — records-only.

**Product surface unchanged.** From the install battery's graded tree
`71608737`, the range to HEAD still changes exactly five records/docs paths
(four `docs/dogfood/2026-12-01-run{50,51}-*.md` + `skills/task-router-usage/SKILL.md`);
no path under `task_router/`, `scripts/`, `tests/`, `pyproject.toml` or `Makefile`.
Install leg stays covered — no battery relaunched, no SKIPPED-install-bunker row.

**AC pins re-derived live at tip `94423e3a`** (never inherited): `PERF-5` —
`scripts/router_server.py:6128` still `timeout_s=10,`, `router_classify.py:346`
still defaults 60 s, README zero `ROUTER_CLASSIFIER_TIMEOUT_S`;
`TR-1000976681059314` — README:339 still "live-tested 2026-09-21", zero
`agent-class`; `TR-1000976681059311` — HEAD `providers.jsonl` still carries
`"id": "xkiro", "plan": "$200 coding"` with the owner DROPPED ruling only in the
unstaged working tree; `TR-1000976681059315` — `xkiro-2` still `valid_to
2026-11-16, archive: true`. Owner rows all still `pending` (PERF-5,
TR-…311/314/315, QA-TASKROUTER-14); `TASKROUTER-DOGFOOD-1` still pending with
worktree/branch null. Commands: `.coding-hermes/evidence/…/ac-pins.txt`.

**Board.** `tasks.jsonl` 616 rows / 616 distinct ids / 0 idless; statuses:
389 complete, 186 pending, 11 done, 9 superseded, 8 blocked, 6 review, 5
failed/closed/todo remainder; `events.jsonl` 1223; `TASKROUTER-DOGFOOD-1`
present once. **Rows filed by this fire: 0**; no row status changed.

**Performance.** Nothing re-measured — the product tree is byte-identical to
what run 51 measured (`router_jev.py --text` 367.0 ms mean / 329.0 min / 411.1
max over 10 hyperfine runs, cold import 37.8 ms, cache hit 32.7 ms); a number a
user could feel does not exist here. No PERF row; `PERF-5` stays the only perf
work owed.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire5`
(record `f527cfb8-d51b-4672-b9fb-695de8010b33`, partition `event/2026-12/`),
verified by on-disk grep before this entry (count 1, id match). Key written
BEFORE the log append so the entry cites a landed record.

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product
rows.** No code, board-row status, visibility, permission or credential change.
The five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified and
UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire5/`
(`delivery-census.txt`, `ac-pins.txt`, `summary.json`) and this entry.

## 2026-12-01 — 03-03-09 label fire 6 (eighth delivery-line): records-only provenance at the fire5 tip

Tick label `task-router-dogfood-2026-12-01-03-03-09`, delivered at
`04:07:06,560` (session `9b09a2e3-…`, `history=0`). **Dispatch census:** 8
`history=0` `agent.turn_context` lines across `agent.log*` —
`22:03:22`, `22:54:55`, `23:08:31` (2026-11-30) and `00:31:48`, `01:17:02`,
`03:00:35`, `03:34:49` (2026-12-01) before this delivery, so mine is the 8th
dispatch line; one session throughout, no foreign concurrent worker. Flag:
the fire5 entry claims "seven dispatches before this one" + "8th delivery"
while listing 7 stamps that INCLUDE its own `03:34:49` line — its own
dispatch is the 7th line, not an 8th prior one, and the retained log members
carry no undocumented 8th dispatch between `03:34:49` and this fire's
`04:07:06`. Prior entries are left unedited; this entry records the
arithmetic defect. Full capture:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire6/delivery-census.txt`.

**Stand-down state at delivery time.** The product tree is byte-identical to
the last graded product commit `71608737`: `git diff
71608737..HEAD -- task_router scripts tests pyproject.toml Makefile` prints
nothing; the full 76-path range delta touches only
`.coding-hermes/**`, `docs/dogfood/**`, `skills/task-router-usage/**`
records-only
paths. Earlier fires on this identical tree completed fresh product arms
(run 50 classified proxy — first delivery of this label; run 50 delivery 6
fresh consumer + AUG ask loop; the sibling-label run 51 ask-loop TTL
contract graded the same `71608737` tree) and left no
open clause, so per the duplicate-delivery doctrine this delivery is a
provenance check — it did not re-walk a walked surface and did not invent a
surface to avoid a records-only close. **Rows filed by this fire: 0.**
Dispatch plane: scheduler `/api/v1/projects` answered `total` 732 with the
page clamp `500`, so the census read page two (232 rows) before concluding;
`task-router-dogfood` is `enabled=true`, no `disabled_at`/`disabled_by` — not
parked.

**Tested tree / parity:** HEAD == `origin/main` ==
`a2ffea43` at fire start. Board equality is blob-exact:
`git hash-object .coding-hermes/board/tasks.jsonl` ==
`5fefa0ae…` == `git rev-parse origin/main:.coding-hermes/board/tasks.jsonl`,
events blob `f29e6e25…` likewise.

**Install leg: covered, not silent.** The terminal battery at `71608737`
(run 50's; `fresh-install OK` duckdb-2.0.1/pyyaml-6.0.4/task-router-0.3.0;
tests `1 failed, 958 passed, 10 skipped` with the failure owned by
`QA-TASKROUTER-14`) remains authoritative because the product tree is
unchanged; no battery relaunched, no SKIPPED-install-bunker row due.

**AC pins re-derived live at tip `a2ffea43` (never inherited):**
`PERF-5` — `scripts/router_server.py:6128` still `timeout_s=10,`,
`router_classify.py:346` still `default_llm(… timeout: int=60 …)`, README
zero `ROUTER_CLASSIFIER_TIMEOUT_S` and zero `agent-class`;
`TR-1000976681059314` — README:339 still "live-tested 2026-09-21", zero
`agent-class`; `TR-1000976681059311` — tip `providers.jsonl` still carries
`"id": "xkiro", "plan": "$200 coding"` (owner DROPPED ruling only in the
unstaged tree); `TR-1000976681059315` — xkiro-2 still `valid_to 2026-11-16,
archive: true`. Owner rows all still `pending` (PERF-5, TR-…311/314/315,
QA-TASKROUTER-14); `TASKROUTER-DOGFOOD-1` still pending, unclaimed
(worktree/branch null), `docs/configuration.md` 900 s default doc and
`scripts/router_ask.py:586` `RecallCache(ttl_s=ttl_s)` anchors unchanged.
Commands: `.coding-hermes/evidence/dogfood-20261201-03-03-09-fire6/ac-pins.txt`.

**Board census (tip blob).** `tasks.jsonl` 616 rows / 616 distinct ids / 0
duplicates; `events.jsonl` 1223 rows / 1200 distinct ids / 23 id-less counted
separately; `TASKROUTER-DOGFOOD-1` has exactly one paired `task_created`
event (`1794115000000000168`, `event_type` present). No row status changed.

**Performance.** Nothing re-measured — identical tree to run 51's numbers
(`router_jev.py --text` 367.0 ms mean / 329.0 min / 411.1 max, cold import
37.8 ms, cache hit 32.7 ms): no number a user could feel, no PERF row.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire6`
(record `c7b52bc0-1725-4459-bdd4-949f07098a05`, partition `event/2026-12/`),
verified by on-disk grep before this entry (key count 1, record-id count 1
in `~/duckbrain/namespaces/task-router/event/2026-12/current.jsonl`). Key
written BEFORE this log append.

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product
rows.** No code, board-row status, visibility, permission or credential
change. The five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified
and UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire6/`
(`summary.txt`, `delivery-census.txt`, `product-delta.txt`, `ac-pins.txt`)
and this entry.

## 2026-12-01 — Re-fire 7 (dispatch 7): DOCS-STALE — the usage skill contradicts the code it ships with; two rows

Tick `task-router-dogfood-2026-12-01-06-54-43`, **dispatch 7** of the label. The probes
below ran on the tree `git rev-parse HEAD` named at launch,
**`94423e3a`**; the tip advanced during closeout by record-only commits (see
"Sibling commits" below) to **`a44c46a15dbf3a4b0554c1c27816bef6836754a5`** (HEAD ==
`origin/main`, `git rev-list --left-right --count HEAD...origin/main` = `0 0`), and the
product allowlist diff was re-derived at that new tip: still empty. Fire 1 completed the
fresh product arm (run 51); fires 2-6 were records-only. This delivery is a provenance
check plus **one documented surface no prior fire of this tick had walked**: the shipped
usage skill, read as an integrator and adjudicated against itself, the README and the
shipped source. That walk found two live contradictions, so the fire is not another
zero-row receipt.

**Delivery census.** `agent.turn_context` lines carrying the label: `01:54:50` (1, the
product arm), `02:28:42` (history=125 continuation), `02:51:57` (2), `03:23:55` (3),
`03:37:44` (5, no receipt — disclosed by re-fire 6), `03:41:31` (6, commit `94423e3a`
@ `03:50:26`) and `03:52:36` (7, this fire). All seven are one gateway session
`cdc9de9d-e2e9-4d18-ae07-298f5748ab57`; no foreign owner. Tick row remains terminal
`failed` (gateway HTTP 502); the lane is enabled and not parked.
Capture: `.coding-hermes/evidence/dogfood-20261201-refire7/delivery-census.txt`.

**Product delta empty.** Allowlist diff `git diff --stat 71608737..HEAD --
':!.coding-hermes' ':!docs/dogfood' ':!skills'` prints nothing: no path under
`task_router/`, `scripts/`, `tests/`, `pyproject.toml` or `Makefile` changed since the
install battery graded `71608737`.

**Finding 1 — `DOC-47` (P3, bug): the seed guidance describes a refusal that no longer
happens.** `skills/task-router-usage/SKILL.md:44-48`, the primary "Run commands" block,
says flagless `router seed` "EXITS 1 on the committed tree", "STILL writes registry.json
and rewrites 2 tracked data/tables files before it refuses" (citing
`TR-1000976681059248`, now **complete**) and that "`make seed` (Makefile:60) passes no
flag and fails". Measured on a `git archive` of HEAD with the repo venv
(duckdb 2.0.0): flagless seed **rc=0**, `SATISFIABILITY OK: all 918 rating(s) in the emit
domain are servable by at least one routable lane`, `registry.json` 10570.1 KB written;
`make seed` **rc=0**. The math hole is handled by **withdrawing** the ratings — seed
output: `math levels 0..5 WITHDRAWN from the emit domain` / `DECLARED UNMEASURED` — so
the gate finds nothing unsatisfiable and publishes. The write-before-check half is also
already fixed in source: `scripts/router_seed.py:2328-2337` stages every output outside
the repo ("A refused run publishes nothing") and the REFUSE `sys.exit(1)` at `:2562`
precedes `_publish_run`. `README.md:52-53` says "A checkout's `make seed && make
validate` passes with no env vars at all" — the skill contradicts the README, the source
and its own run-42/run-46 sections. Evidence:
`.coding-hermes/evidence/dogfood-20261201-refire7/seed-docs-probe.txt`.

**Finding 2 — `DOC-48` (P3, bug): the ingress section documents the pre-TR-323 contract
as current.** `SKILL.md:225-230` says a resolver error "does NOT refuse — forward still
fires the HTTP call with no model field and the target may 400", that "`forward` exits 1
on a resolver-error failure but 0 on every other ledgered failure", and labels it "fix
pending". HEAD says the opposite on all three: `scripts/router_ingress.py:456-458` — "a
null choice ... is now a named refusal (`model-unresolved`, TR-323) and the hop is never
fired"; `:1433` `return finish("refused", "model-unresolved: %s" % model_reason)`;
`:1913` `return 0 if out.get("ledger") is not None else 1`. Board `TR-323` is
**complete**. Evidence:
`.coding-hermes/evidence/dogfood-20261201-refire7/ingress-docs-check.txt`.

**Stale-row note (no row minted).** `TR-1000976681059246` ("router_seed.py refuses
flaglessly") is still pending P1, but its premise no longer reproduces at HEAD: flagless
seed exits 0 on a clean archive. The underlying measurement gap stays tracked by
`TR-384`. Recorded for that row's owner; the row was not edited.

**Install leg: inherited-covered, explicitly.** Committed run-51 evidence records the
terminal battery at `71608737` (agent `eee04b54` @ bunker-mvp): `fresh-install OK`
(`duckdb-2.0.1`, `pyyaml-6.0.4`, `task-router-0.3.0`); tests
`1 failed, 958 passed, 10 skipped in 680.24 s` at
`tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`, owned by
`QA-TASKROUTER-14`. The product tree is byte-identical to that commit, so no battery was
relaunched and no SKIPPED-install row is due.

**Performance: measured, nothing a user would feel, no PERF row.** 16 cores, loadavg
14.66: cold derivation seed **48.71 s** wall / 43.08 user / 224 MB RSS (PERF-3's
93.7-96.8 s baseline was at loadavg 48 — a load-confounded comparison, not a proven 2x);
warm cache-hit seed **0.36 s**; `router validate --json` **0.19 s**, `valid=true`; warm
`router spawn P1_CODING --format json` **0.39 / 0.35 / 0.34 s**, 14 hops,
`source: registry.json`. The fresh archive read LIVE gates (hop-1 xkiro excluded
`health-down`; stderr warned `quota-state paths diverge`) — documented behaviour, not a
defect. Numbers: `.coding-hermes/evidence/dogfood-20261201-refire7/perf-quickstart.txt`.

**AC pins re-verified live at HEAD.** `PERF-5`: `scripts/router_server.py:6128`
`timeout_s=10`; `scripts/router_classify.py:312/319` both default 60 s; `README.md` zero
`ROUTER_CLASSIFIER_TIMEOUT_S`. `TR-1000976681059314`: `README.md:339` still
"live-tested 2026-09-21", zero `agent-class`. `TR-1000976681059311`: HEAD
`providers.jsonl` `xkiro` `archive=false`, `valid_to=null`, plan `$200 coding`; the
owner DROPPED ruling exists only in the unstaged tree. `TR-1000976681059315`:
`xkiro-2` archived at `valid_to=2026-11-16` while all four premium children
(`openai/gpt-6.2-astra`, `openai/gpt-6.2-sol`, `z-ai/glm-5.3-flashx`,
`z-ai/glm-5.3-flashx-legal`) remain `archive=false`, `valid_to=null`,
`disabled=null`. `TASKROUTER-DOGFOOD-1`: `scripts/router_ask.py:586` still builds
`RecallCache(ttl_s=ttl_s)` and no script reads `cfg['recall_ttl_s']`. Commands and
outputs: `.coding-hermes/evidence/dogfood-20261201-refire7/ac-pins.txt`.

**Sibling commits landed mid-fire (attributed, not mine).** Between this fire's first fetch
and its closeout, a second dogfood lane on the same board — tick label
`task-router-dogfood-2026-12-01-03-03-09` — landed two records commits (`cc945387`
"03-03-09 label fire 6", `a2ffea43` fire 5), and the board harvester then landed
`a44c46a1` "chore(board): harvest stranded board rows from tick
task-router-foreman-2026-12-01-08-20-20 (SCHED-GAP-17041)". Every path in
`94423e3a..a44c46a1` is a record path (board JSONL, log, evidence dirs). The product
allowlist diff was re-derived at the NEW tip and is still empty. **Disclosure:** the
harvest commit `a44c46a1` is what put `DOC-47` and `DOC-48` (and their `task_created`
events) into the committed board — this fire's own closeout commit therefore carries only
the log entry and the evidence directory, and it does not re-add board rows.

**Board.** At HEAD `a44c46a1`: `tasks.jsonl` **618 rows / 618 distinct ids / 0 duplicate
ids / 188 pending**; `events.jsonl` 1225 rows; `DOC-47` and `DOC-48` each carry exactly
one `task_created` event. `boardctl validate` remains the pre-existing **`FAIL (465
error(s), 630 warning(s))`** from descending event ordinals — no error names either new
row. **Rows filed by this fire: 2 (`DOC-47`, `DOC-48`).** No row status changed.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-06-54-43-fire7`
(record `5b3df447-d954-417a-b1a1-ecee16696f70`, partition `event/2026-12/`), read back
on disk: exactly one occurrence of the record id in
`event/2026-12/current.jsonl`.

**Verdict: DOCS-STALE — the shipped usage skill contradicts the code it ships with; two
rows filed.** No code, board-row status, visibility, permission or credential change.
The five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified and
UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-refire7/` (`delivery-census.txt`,
`ac-pins.txt`, `seed-docs-probe.txt`, `ingress-docs-check.txt`,
`perf-quickstart.txt`, `summary.json`) and this entry.

## 2026-12-01 — 03-03-09 label fire 7 (ninth delivery): records-only provenance at the fire6 tip

Tick `task-router-dogfood-2026-12-01-03-03-09`, **dispatch 9 of 9 stamps**
(04:36:31 -0500, session `9b09a2e3…`). Census re-derived from `agent.turn_context`
lines across `agent.log` + rotated members: stamps 22:03:22 (prev. day) through
04:07:06 match fire 6's census; the only stamp new since then is 04:36:31 = this
fire. Delivery→entry map: stamps 1–8 are covered by the label's committed entries
(fire2 `956edaba`, re-fire4 `7618af97`, fire5 `a2ffea43`, fire6 `cc945387`); stamp 9
is this entry. No undocumented dispatch. One session (`9b09a2e3…`) throughout ⇒ no
foreign live owner for this label.

**Attribution of the tip advance.** Since fire 6's tip `a2ffea43`, two commits
landed: `a44c46a1` (board harvester from tick task-router-foreman-…-08-20-20,
SCHED-GAP-17041 — board rows + events only) and `f74428e4` (the older tick label
`…06-54-43` fire 7 closeout, committed 04:40:06 -0500 — log + evidence only). Neither
is this fire's work; every path in `a2ffea43..f74428e4` is a record path (board
JSONL, dogfood log, docs/dogfood reports, skills/task-router-usage, evidence dirs).
The older-label lane's session (`cdc9de9d…`) wrapped before this close
(background review complete 04:50:20) — no live sibling.

**Tested tree / parity:** HEAD == `origin/main` == `f74428e4` at this close. Board
census at the tip blob: `tasks.jsonl` **618 rows / 618 distinct ids / 0 duplicate
ids / 188 pending**, `events.jsonl` 1225 rows; `DOC-47` and `DOC-48` each carry
exactly one `task_created` event (`1794115000000000169`/`…170`), and
`TASKROUTER-DOGFOOD-1`'s event `…168` is present. No row status changed.

**Install leg: covered, not silent.** The run-50 battery at `71608737`
(`fresh-install OK` duckdb-2.0.1/pyyaml-6.0.4/task-router-0.3.0; tests `1 failed`
[owned by `QA-TASKROUTER-14`], `958 passed, 10 skipped`) remains authoritative:
the product allowlist diff `71608737..f74428e4` is only `docs/dogfood/*.md`
reports + `skills/task-router-usage/SKILL.md` (record paths). Zero product
source/data/packaging changes; no battery relaunched, no SKIPPED-install-bunker row due.

**AC pins re-derived live at tip `f74428e4` (never inherited).**
`PERF-5` — `scripts/router_server.py:6128` still `timeout_s=10,`,
`router_classify.py:312/319` both 60 s lane defaults (line numbers drifted from
the fire6 `:346` anchor, content intent identical), README zero
`ROUTER_CLASSIFIER_TIMEOUT_S` and zero `agent-class`, and a grep of the product
source cites no in-source fix (only docs/dogfood mentions) — PERF-5 is live,
not already-satisfied. `TR-1000976681059314` — README:339 still "live-tested
2026-09-21", zero `agent-class`. `TR-1000976681059311` — checked against the
**committed** tree (`git show`): `providers.jsonl` `xkiro` still
`plan "$200 coding", archive=false, valid_to null`; the DROPPED 2026-11-30
ruling lives only in the unstaged working-tree copy (owner-file discipline
respected, not inherited as fact). `TR-1000976681059315` — `xkiro-2`
`archive=true, valid_to 2026-11-16`, premium children live, unchanged from the
refire7 reading. `TASKROUTER-DOGFOOD-1` — `scripts/router_ask.py:586` still
`RecallCache(ttl_s=ttl_s)`, `recall_ttl_s` still only read at `:135` and never
applied to the cache; `docs/configuration.md` 900 s default doc unchanged.
Owner rows `PERF-5`, `TR-…311/314/315`, `QA-TASKROUTER-14`,
`TASKROUTER-DOGFOOD-1` all still `pending`. Commands/outputs:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire7/ac-pins.txt`.

**Performance.** Nothing re-measured — product tree identical to run 51's
numbers (`router_jev.py --text` 367.0 ms mean, cold import 37.8 ms, cache hit
32.7 ms). No number a user could feel, no PERF row.

**Rows filed by this fire: 0.** Dispatch plane: `/api/v1/projects` page-two
read; `task-router-dogfood` `enabled=true`, no `disabled_at`/`disabled_by` — not
parked.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire7`
(record `1a187c4c-7ef3-43b8-b153-2747753faa8b`, partition `raw_note/2026-12/`),
disk-verified by grep BEFORE this append (key count 1, record-id count 1 in
`~/duckbrain/namespaces/task-router/raw_note/2026-12/current.jsonl`).

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product
rows.** No code, board-row status, visibility, permission or credential change.
The five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified and
UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire7/`
(`summary.txt`, `delivery-census.txt`, `product-delta.txt`, `ac-pins.txt`) and
this entry.
## 2026-12-01 — 03-03-09 label fire 8: records-only provenance at tip 269a2eb4

Tick `task-router-dogfood-2026-12-01-03-03-09`, **tenth delivery** of the
label (log ordinal fire 8). The census re-derived from
`agent.turn_context` history=0 lines matches fire 7's nine stamps plus
exactly one new stamp, `04:55:02,375` = this fire; all ten are the one
gateway session `9b09a2e3-…`, so there is no foreign concurrent owner.
Full capture:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire8/delivery-census.txt`.
Dispatch plane: the tick row is terminal `failed` (gateway HTTP 502,
`gateway POST: HTTP 502: timed out`, spawned 2026-11-30T22:03:09-05:00,
completed 2026-12-01T01:03:23-05:00, 0 tokens) while the label kept being
delivered; `/api/v1/projects` was read across BOTH clamped pages (total
732; page 1 = 500, page 2 = 232) and `task-router-dogfood` is
`enabled=true` with no `disabled_at`/`disabled_by` — not parked.

**Stand-down state.** Earlier deliveries of this label completed fresh
product arms (run 50 classified proxy; run 50 delivery 6 fresh consumer +
AUG ask loop; run 51's ask-loop TTL contract at the same tree) and left no
open clause, so per the duplicate-delivery doctrine this delivery is a
provenance check. Nothing was re-walked and no surface was invented.
Tested tree `HEAD == origin/main == 269a2eb4f3334c619dc7a10f42be479fce6ce97f`
(`rev-list --left-right --count` `0 0`); the product allowlist diff from
the graded install tree `71608737` is empty (see `product-delta.txt`),
and board blobs are unchanged at the tip and byte-equal local/remote
(`tasks.jsonl` `4998cf41…`, `events.jsonl` `d2418590…`).

**Install leg: covered, not silent.** The run-50 battery at `71608737`
(`fresh-install OK`; tests `1 failed` owned by `QA-TASKROUTER-14`,
`958 passed, 10 skipped`) remains authoritative because the product
source/data/packaging diff is empty; no battery was relaunched and no
SKIPPED-install-bunker row is due.

**AC pins re-derived live at tip `269a2eb4` (never inherited).**
`PERF-5` — `scripts/router_server.py:6128` still `timeout_s=10,`;
`router_classify.py:312/319` still the 60 s lane defaults; README still
zero `ROUTER_CLASSIFIER_TIMEOUT_S` and zero `agent-class`; `git grep
PERF-5 HEAD -- task_router scripts tests` finds no in-source reference.
`TR-1000976681059314` — README:339 still "live-tested 2026-09-21", zero
`agent-class`. `TR-1000976681059311` — the COMMITTED tree still carries
`xkiro plan "$200 coding", archive=false, valid_to=null`; the owner
DROPPED ruling lives only in the five unstaged owner files.
`TR-1000976681059315` — `xkiro-2` archived 2026-11-16 while its four
premium children remain unretired. `QA-TASKROUTER-14` —
`tests/test_metrics_endpoint.py:350` anchor unchanged.
`TASKROUTER-DOGFOOD-1` — `scripts/router_ask.py:586` still constructs
`RecallCache(ttl_s=ttl_s)` without the config, and
`docs/configuration.md` still documents the 900 s default. All six owner
rows are still `pending`, none claimed; `DOC-47`/`DOC-48` (the sibling
label's rows) are also pending. Commands/outputs:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire8/ac-pins.txt`.

**Board census (tip blob).** `tasks.jsonl` 618 rows / 618 distinct ids /
0 duplicate ids / 188 pending; `events.jsonl` 1225 rows / 1201 with id /
24 id-less counted separately; `DOC-47`/`DOC-48`/`TASKROUTER-DOGFOOD-1`
each carry exactly one `task_created` event. `boardctl validate` on the
tip board remains the pre-existing **`FAIL (465 error(s), 630
warning(s))`** from descending historical event ordinals; no error names
this fire. **Rows filed by this fire: 0**; no row status changed.

**Performance.** Nothing re-measured — the product tree is byte-identical
to run 51's numbers (`router_jev.py --text` 367.0 ms mean / cold import
37.8 ms / cache hit 32.7 ms); no number a user could feel, no PERF row.
`PERF-5` stays the only perf work owed.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire8`
(record `c5f50bfd-338c-42a3-be58-8cbf7f72202e`, partition
`raw_note/2026-12/`), verified by exact-key recall AND on-disk grep BEFORE
this entry (key count 1, record-id count 1 in
`~/duckbrain/namespaces/task-router/raw_note/2026-12/current.jsonl`).

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero
product rows.** No code, board-row status, visibility, permission or
credential change. The five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay
modified and UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire8/`
(`summary.txt`, `delivery-census.txt`, `product-delta.txt`, `ac-pins.txt`)
and this entry.
## 2026-12-01 — 03-03-09 label fire 9: records-only provenance at HEAD af83a28e

Tick `task-router-dogfood-2026-12-01-03-03-09`, **eleventh delivery** of the
label (log ordinal fire 9). Census re-derived from `agent.turn_context`
history=0 lines across `agent.log` + rotated members: 11 unique stamps,
matching fire 8's ten plus exactly one new stamp, `2026-12-01 05:13:22,375` =
this fire. (One same-session stamp at `02:29:43` with `history=470` is fire 4's
own later turn in the same session, not a new dispatch.) All 11 stamps are the
one gateway session `9b09a2e3-…`, so there is no foreign concurrent owner.
Delivery→entry map: stamps 1–10 are covered by the label's committed entries
(fire2 `956edaba`, re-fire4 `7618af97`, fire5 `a2ffea43`, fire6 `cc945387`,
fire7 `f74428e4`, fire8 `2b6ffba3`); stamp 11 is this entry. No undocumented
dispatch. Full capture:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire9/delivery-census.txt`.

**Attribution of the tip advance.** Since fire 8's tested tip `269a2eb4`, two
commits landed: `2b6ffba3` (this label's fire 8 records close, log + evidence
only) and `af83a28e` (the PM lane's board-only commit
`pm(task-router): concretize 8 unpickable acceptance arms (dispatchability)` —
`.coding-hermes/board/tasks.jsonl`, 8 rows' acceptance arms: PERF-3, PERF-4,
PERF-5, TR-1000976681059312, TR-1000976681059314, TR-TAG-001,
QA-TASKROUTER-29, TASKROUTER-DOGFOOD-1). Neither is this fire's work; every
path in `269a2eb4..af83a28e` is a record path. `af83a28e` is an
MID-FIRE landing, not a pre-fire commit: it carries commit time
`2026-12-01 05:17:46 -0500`, four minutes after this fire's own delivery
stamp `05:13:22` (it was already HEAD when this close measured `HEAD ==
af83a28e` at 05:18). The commit is UNPUSHED:
`HEAD == af83a28e`, `origin/main == 2b6ffba3`, `rev-list --left-right --count`
`1 0` — this fire does not push the PM commit; it belongs to the PM lane's own
closeout (`pm(task-router): concretize 8 unpickable acceptance arms
(dispatchability)`, author `totalwindupflightsystems
<totalwindupflightsystems@gmail.com>`).

**Tested tree / parity at this close:** `HEAD == af83a28e` (unpushed),
`origin/main == 2b6ffba3`, local/remote parity `1 0`. Board census at the
`af83a28e` blob: `tasks.jsonl` 618 rows / 618 distinct ids / 0 duplicate ids /
188 pending; `events.jsonl` 1225 rows. The only row-text change since fire 8
is `af83a28e`'s acceptance-concretization; all eight touched rows are still
`pending`. Product allowlist diff `269a2eb4..HEAD -- task_router scripts
tests data docs/README.md pyproject.toml` is EMPTY (see `product-delta.txt`);
the graded install tree `71608737` stays authoritative.

**Install leg: covered, not silent.** The run-50 battery at `71608737`
(`fresh-install OK` duckdb-2.0.1/pyyaml-6.0.4/task-router-0.3.0; tests
`1 failed` [owned by `QA-TASKROUTER-14`], `958 passed, 10 skipped`) remains
authoritative because the product source/data/packaging diff is empty; no
battery relaunched, no SKIPPED-install-bunker row due.

**AC pins re-derived live at `af83a28e` (never inherited).**
`PERF-5` — `scripts/router_server.py:6128` still `timeout_s=10,`;
`router_classify.py:312/319` still the 60 s lane defaults; README still zero
`ROUTER_CLASSIFIER_TIMEOUT_S` and zero `agent-class`; `git grep -c PERF-5
HEAD -- task_router scripts tests` still 0 (no in-source fix).
`TR-1000976681059314` — README:339 still "live-tested 2026-09-21", zero
`agent-class`. `TR-1000976681059311` — the COMMITTED tree still carries
`xkiro plan "$200 coding", archive=false, valid_to=null`; the owner's
2026-11-30 DROPPED ruling lives only in the unstaged working-tree copy of
`data/tables/providers.jsonl` (owner-file discipline respected, not inherited
as fact). `TR-1000976681059315` — `xkiro-2` archived 2026-11-16 with its four
premium children unretired, unchanged. `QA-TASKROUTER-14` —
`tests/test_metrics_endpoint.py:350` anchor unchanged
(`assert _peer_is_loopback("::ffff:127.0.0.1") is True`).
`TASKROUTER-DOGFOOD-1` — `scripts/router_ask.py:586` still constructs
`RecallCache(ttl_s=ttl_s)` without the config in the COMMITTED tree, and
`docs/configuration.md` still documents the 900 s default. All listed owner
rows remain `pending`; not this fire's work (the PM commit concretized their
arms but did no fix work). Commands/outputs:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire9/ac-pins.txt`.

**Performance.** Nothing re-measured — the product tree is byte-identical to
run 51's numbers (`router_jev.py --text` 367.0 ms mean / cold import 37.8 ms /
cache hit 32.7 ms); no number a user could feel, no PERF row. `PERF-5` stays
the only perf work owed.

**Rows filed by this fire: 0**; no row status changed. Board arm reports the
pre-existing validate FAIL count (465 errors / 630 warnings from descending
historical event ordinals), no error names this fire.

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire9`
(record `1907bfeb-2e7d-4b8f-a11b-ec955f837842`, partition
`raw_note/2026-12/`), verified by exact-key recall AND on-disk grep BEFORE
this entry (key count 1, record-id count 1 in
`~/duckbrain/namespaces/task-router/raw_note/2026-12/current.jsonl`).

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product
rows.** No code, board-row status, visibility, permission or credential
change. The five owner data files (`data/lifecycle.jsonl`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified
and UNSTAGED, as their owner rulings require. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire9/` (`summary.txt`,
`delivery-census.txt`, `product-delta.txt`, `ac-pins.txt`) and this entry.
## 2026-12-01 — 03-03-09 label fire 10: records-only provenance at HEAD 3e1cd3e9

Tick `task-router-dogfood-2026-12-01-03-03-09`, **twelfth delivery** of the
label (log ordinal fire 10). Census re-derived from `agent.turn_context`
history=0 lines across `agent.log` + rotated members: 12 unique stamps,
matching fire 9's eleven plus exactly one new stamp,
`2026-12-01 05:25:05,162` = this fire. (One same-session stamp at `02:29:43`
with `history=470` is fire 4's own later turn, not a new dispatch.) All 12
stamps are the one gateway session `9b09a2e3-…`, so there is no foreign
concurrent owner. Delivery→entry map: stamps 1–11 are covered by the label's
committed entries (fire 2 `956edaba`, re-fire 4 `7618af97`, fire 5
`a2ffea43`, fire 6 `cc945387`, fire 7 `2b6ffba3`, fire 8 `269a2eb4`, fire 9
`ec005923`); stamp 12 is this entry. No undocumented dispatch. Full capture:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire10/delivery-census.txt`.

**Millis correction (records defect in the fire 9 entry, which stays
unedited).** Fire 9's entry and its evidence file quote its own stamp as
`05:13:22,375`; the census lines carry `05:13:22,000`, and the `,375`
belongs to `04:55:02,375` — two stamps' millisecond digits were transposed.
The second-level census is identical either way, so fire 9's delivery count
(11) and map stand.

**Attribution of the tip.** Since fire 9's tested tip `af83a28e`, two commits
landed: `ec005923` (this label's fire 9 records close; log + evidence paths
only, 233 insertions) and `3e1cd3e9` (the PM lane's board-only commit
"reconcile pending-with-blocker rows; gate 2 with live probes",
`.coding-hermes/board/tasks.jsonl` alone, 4 rows net-status-changed:
TR-266 pending→blocked (OTHER_REPO reconfirmed by live grep probe across the
gateway repos), TR-1000242751831738 pending→blocked (with a load-gate
re-probe note), INT-CI-20 restored to pending with the phantom
`blocked_on=pm-tick` field cleared after INT-CI-21 went terminal, TR-117
phantom `blocked_on=pm-tick` re-cleared). Neither commit is this fire's work;
commits 05:23:18/05:23:34 predate this fire's delivery stamp 05:25:05. Both
are PUSHED: `git rev-parse HEAD == origin/main == 3e1cd3e9`,
`rev-list --left-right --count HEAD...origin/main` = `0 0`.

**Tested tree / parity at this close:** as above. Board census at the
`3e1cd3e9` blob: `tasks.jsonl` 618 rows / 618 distinct ids / 0 duplicate ids /
186 pending (fire 9 read 188 pending; the difference is exactly the two
pending→blocked reconciliations in `3e1cd3e9`); `events.jsonl` 1225 rows
(34 event rows carry no `event_type` — historical legacy rows, unchanged
since fire 9). Product allowlist diff
`af83a28e..HEAD -- task_router scripts tests data README.md pyproject.toml`
is EMPTY (`product-delta.txt`); the graded install tree `71608737` stays
authoritative.

**Owner files untouched.** The six owner-ruling paths
(`data/lifecycle.jsonl`, `data/state/seed_cache/manifest.json`,
`data/tables/{model_perf,model_tier,models,providers}.jsonl`) stay modified
and UNSTAGED, exactly as fire 9 left them — this fire never staged,
reverted or committed them.

**Install leg: covered, not silent.** Covered by the run-50 battery at
`71608737` (fresh-install OK duckdb-2.0.1/pyyaml-6.0.4/task-router-0.3.0;
tests `1 failed` [owned by `QA-TASKROUTER-14`], 958 passed, 10 skipped) on
the empty product diff; no battery relaunched, no SKIPPED-install-bunker row.

**AC pins re-derived live at `3e1cd3e9` (never inherited)** — all still open:
`PERF-5` — `scripts/router_server.py:6128` still `timeout_s=10,`;
`router_classify.py:312/319` still the 60 s env defaults; README still zero
`ROUTER_CLASSIFIER_TIMEOUT_S` and zero `agent-class`; zero `PERF-5` hits in
source. `TR-1000976681059314` — `README.md:339` still "live-tested
2026-09-21". `TR-1000976681059311` — the COMMITTED tree still carries
`xkiro plan "$200 coding", archive=false, valid_to=null` (the DROPPED ruling
lives only in the working-tree copy; this fire's own first read took the
ruling as landed from the working tree and was corrected before recording).
`TR-1000976681059315` — `xkiro-2` archived 2026-11-16 with SEVEN
unretired+unexpired child lanes by the resolver predicate
(ling-3.1-flash/-1019, muse-spark-1.2/1.3/1.3-contributor/open, hy4) —
larger than fire 9's "four premium children" figure; the predicate is named
in the evidence so the difference is countable rather than a dispute.
`QA-TASKROUTER-14` — `tests/test_metrics_endpoint.py:350` anchor unchanged.
`TASKROUTER-DOGFOOD-1` — `scripts/router_ask.py:586` still constructs
`RecallCache(ttl_s=ttl_s)` with ttl defaulting to 900 s, and the ask-config's
`recall_ttl_s` is still parsed at `:135-143` and never threaded into the
cache; `docs/configuration.md` still documents the 900 s default.
Commands/outputs:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire10/ac-pins.txt`.

**Performance.** Nothing re-measured — the product tree is byte-identical to
run 51's numbers (`router_jev.py --text` 367.0 ms mean / cold import 37.8 ms /
cache hit 32.7 ms); no number a user could feel, no PERF row. `PERF-5` stays
the only perf work owed.

**Rows filed by this fire: 0**; no row status changed by this fire.
`boardctl validate` intentionally not re-run (no row appended; the standing
legacy event-ordinal error baseline does not name this label and is never
"fixed" to turn it green).

**Run record:** DuckBrain namespace `task-router`, key
`/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire10`
(record `cec87d6e-cb81-4ffa-9501-fae6b5491bfa`, partition
`event/2026-12/`), verified by exact-key recall AND on-disk grep BEFORE
this entry (key count 1, record-id count 1 in
`~/duckbrain/namespaces/task-router/event/2026-12/current.jsonl`).

**Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product
rows.** No code, board-row status, visibility, permission or credential
change. Left in the repo:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire10/` (`summary.txt`,
`delivery-census.txt`, `product-delta.txt`, `ac-pins.txt`) and this entry.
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
### fire 12 addendum 2 — sibling product commit landed after the battery; AC pins re-derived

A sibling lane landed `7ea10444` ("data(router): 12-01 arrivals gating +
xkiro retire completion + fixture re-pins") while the battery was running.
It is a PRODUCT-allowlist commit (20 paths: `data/lifecycle.jsonl`,
`data/null_reasons.jsonl`, `data/state/seed_cache/manifest.json`, nine
`data/tables/*.jsonl`, seven tests) and is an ancestor of the receipt tip
`174d1572` (HEAD == origin/main, parity 0 0). This addendum corrects the
fire-12 entry; that entry stays unedited.

Consequences:
- The battery tested `76c21064`, not `174d1572`. The fresh-install cell is PASS
  for the install inputs (pyproject/setup unchanged) and the installed
  executable drove a real resolve, but the tests cell ran on pre-`7ea10444`
  data/tests. **Current-tip install/test surface is UNVERIFIED** — not silently
  inherited, and no second battery was launched (tick budget, host load 20–30,
  prior suite 38 min).
- AC pins re-derived at `174d1572`: `TR-1000976681059311` and
  `TR-1000976681059315` are now **SATISFIED in the committed tree** (xkiro
  archive=true valid_to=2026-11-30 with plan "DROPPED …"; xkiro-2 archive=true
  valid_to=2026-11-16; resolver predicate gives 0 unretired child rows for
  both), though both rows remain pending for their owner to close. `PERF-5`,
  `TR-1000976681059314`, `QA-TASKROUTER-14` and `TASKROUTER-DOGFOOD-1` remain
  open with their anchors unchanged.
- Board at `174d1572`: 618 rows / 618 distinct ids / 0 duplicates / 181
  pending / 1225 events. Rows filed by this fire: 0.
- Perf: the seed numbers were taken on the `645844ce` tree; `7ea10444` changed
  the data inputs, so they are not a current-tip number. No new PERF row.

Full reconciliation:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire12/post-battery-reconciliation.txt`.
### fire 12 addendum 3 — receipt-tip working tree is clean

Correction to the fire-12 entry's "ELEVEN owner-data paths stay modified and
UNSTAGED" paragraph: that was true when this fire wrote its records, but the
sibling `7ea10444` committed the `data/lifecycle.jsonl` + `data/tables/*.jsonl`
sweep, and the `.gitreins/tasks.yaml` conflict was resolved by sibling work.
At the receipt tip `95e529ab` (HEAD == origin/main, parity 0 0)
`git status --porcelain` is EMPTY. This fire still staged, reverted and
committed none of those owner paths; the clean state is the sibling's, not
this fire's.
## 2026-12-01 — fire 13: carried install clause answered, fresh install + archive-bound test pinned, one P5 row

tick task-router-dogfood-2026-12-01-03-03-09

Fire 13 of the tick (16 turn_context deliveries counted across agent.log*, this one
2026-12-01 08:28:42,664; prior fires 1-12 logged below). Receipt tip at start:
479a29de == origin/main, parity clean, working tree clean; product content = 7ea10444
(fire-12 addendum 2 had left "current-tip install/test surface UNVERIFIED" because the
fire-12 battery graded 76c21064, pre-7ea10444).

Arms walked (one named carried clause + real use):
- Clause answer, fresh install at HEAD: `git archive HEAD` -> scratch tree; uv venv
  (CPython 3.14.5) + editable install -> task-router 0.3.0 installs clean (pyproject/setup
  unchanged by 7ea10444, as fire-12 addendum 2 predicted). The 7 test files 7ea10444
  changed: 1 failed, 123 passed in 87.6s. The failure
  (tests/test_tr168_model_uniqueness.py::test_only_the_five_twin_lines_were_removed_and_survivors_edited,
  `git show 1fcd9aa:...` exit 128) reproduces ONLY in the archive transport: the same file
  passes 11/11 in a full-history clone (101.2s). Not a product defect — corroborates
  QA-TASKROUTER-7 (blocked); audit event 1794115000000000172 appended to that row, no
  sibling filed. Clause closes with a bound reading: fresh-install cell PASS at HEAD;
  tests surface = suite is archive-incompatible at exactly one new test, owned by
  QA-TASKROUTER-7.
- Real use on scratch TASK_ROUTER_HOME (real data home untouched): `router seed` ->
  registry.json 10.6 MB, 918/918 ratings servable, honest DECLARED UNMEASURED disclosure
  for math tiers 0..5; `router spawn P1_CODING` -> resolved_as=profile, head=deepseek-flash,
  21-hop chain, rc 0. `router --list-profiles` and --help passthrough work.
- Perf (Step 2b, per coding-hermes-perf): warm resolve 0.30s wall / 60.6 MB maxrss; cold
  bare-home bootstrap 0.37s / 77.4 MB; second run 0.34s. Nothing a user notices — no PERF
  row filed; the numbers live in the entry on purpose (a win nobody can feel is not a
  finding).

Findings filed:
- CI-1 (P1, new): CI red on main since 479a29de — GH run 46655602801 'Full test suite'
  X at tests/test_tr403_backfill_plan.py::test_committed_baseline_is_not_stale: 'usability
  baseline allows 158 defects but only 152 exist'. 7ea10444 fixed 6 usability defects
  without re-ratcheting the committed baseline, so scripts/ci_gate_check.py refuses every
  push to main — including this fire's own records push (attempted once, refused, left
  stranded per the records-on-red-main rule). Acceptance pins the mechanical --ratchet
  fix and the monotone-decrease property.
- TR-1000976681059316 (P5, new): `'--profile X --prompt y'` silently drops the profile —
  scripts/router_spawn.py:5898 promotes prompt-scored adhoc requirements over the passed
  --profile, and the warning branch (5896-5898) fires only when --profile-req was also
  passed, so the --profile case degrades with zero signal. The demotion itself is designed
  (owner TR-1000518706784133); this row asks only for warning parity + one doc sentence.
- Observation, NOT filed (verified deliberate): usage errors of fail-open subcommands exit 0
  by design — cli.py:271 USAGE_ERROR_PROPAGATES excludes spawn (TR-058 AC2 pins
  `router spawn --bogus` at 0). Recorded here so the next fire does not re-derive or re-file it.

Board: validate rc=1 with 465 pre-existing [error] lines (legacy 'superseded' statuses +
one legacy event-id ordering); none name this fire's row; this fire's row emitted one title/priority warning at creation,
fixed by aligning priority to P5 — then the PM lanes took the row live before this entry
was committed: sibling commits b6ada984 (cycle-11 rewrote the acceptance arms from prose
into runnable commands after my create tripped acceptance_gate FAIL on a prose arm) and
1af64f9e (priority canonicalization P5 -> P3; landed priority is P3, not P5 as this
fire's own update had set).

Evidence: `.coding-hermes/evidence/dogfood-20261201-03-03-09-fire13/` (summary.md with the
full trail, fresh-tree pytest result, spawn transcripts, warm/cold timings; secret scan clean).
Row status recheck at pre-commit: TR-1000976681059316 pending, unclaimed, no worktree/branch.
## 2026-12-01 — fire 14: records-only provenance at HEAD 9e079b61, zero rows

tick task-router-dogfood-2026-12-01-03-03-09

Fire 14 of the tick (this delivery = 17th turn_context stamp, 2026-12-01 09:09:06, in the
same session that ran fire 13 at 08:28:42; full census 17 distinct stamps across agent.log*
from 2026-11-30 22:03 to 2026-12-01 09:09 — none missed by fire 13's count of 16, which named
itself the 16th). Delivery→entry map is clean: fire 13's receipt covers stamp 16, this entry
covers stamp 17). Receipt tip at start: HEAD 9e079b61 == fire 13's closeout tip; working tree
clean; origin/main 479a29de, 4 local records commits ahead / 0 behind (fire 13's own records
commits stranded behind the CI-1 red-main push gate).

Provenance re-derivation (records-only arm — fire 13 completed this tick's product arm, so no
fresh surface is owed):

- Product delta 7ea10444..HEAD is EMPTY outside the allowlist (.coding-hermes, .gitreins,
  AGENTS.md): the product surface fire 13's battery graded (7ea10444) is still the tip
  content. Install leg stays COVERED by fire 13's fresh-install PASS — no new bunker battery
  launched and no SKIPPED row filed.
- Carried pending rows re-derived from the committed tree, both PENDING/unclaimed with LIVE
  pins:
  - CI-1 (P1): GH Actions 'main ci' latest run 46655602801 on 479a29d concluded failure
    2026-12-01T13:22Z — the usability-ratchet fix has NOT landed; every push to main still
    refused by scripts/ci_gate_check.py. Anchor test still red (CI is the authority).
  - TR-1000976681059316 (P3): scripts/router_spawn.py:5894-5898 re-read at HEAD — the
    `_err('WARNING: --profile-req ignored ...')` branch still fires only when args.adhoc is
    also set; a bare `--profile X --prompt y` still demotes with zero signal. Mechanism
    unchanged; row premise intact.
- DuckBrain run record: namespace `task-router`, key
  `/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire14`
  (record `eaa70853-ee8f-4775-a146-e0f8655793c7`, partition `event/2026-12/`), verified by
  exact-key read-back 200 with matching id, default-ns control 404, and one on-disk grep hit.
  keys.json index lags (still shows only through fire9 — same lag prior fires' disks already
  showed). Writer note: MCP `remember` rejected FOUR correctly-built payloads with the
  transport-fault signature (`Extra data` ~30 chars before payload end); switched to the
  file-backed HTTP POST (foreman-status token, read-gate → POST → read-back pair) per
  duckbrain-http-write.
- Board census at tip: tasks.jsonl 620 rows / 620 distinct ids / 0 duplicate ids; statuses
  blocked=15 closed=1 complete=389 done=11 failed=3 pending=183 review=6 superseded=9 todo=3.
  events.jsonl 1228 rows, no duplicate event ids (the single "null" uniq-d hit is rows keyed
  on event_type, not id — not a fault).
- Perf (Step 2b): nothing re-measured — no product delta, fire 13's warm/cold resolve numbers
  (0.30s/0.37s wall, nothing a user notices, no PERF row) still grade the identical tree.

Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product rows. No code,
board-row status, visibility, permission or credential change. The records commit lands locally;
push remains blocked by CI-1's red main run (owner row CI-1) — records-on-red-main law, left
stranded and disclosed.
## 2026-12-01 — fire 15: records-only provenance at HEAD 5f5cd21a, zero rows

tick task-router-dogfood-2026-12-01-03-03-09

Fire 15 of the tick (this delivery = 18th turn_context stamp, 2026-12-01 09:33:45, in the same
session 9b09a2e3 that ran fires 13-14; full census 18 distinct stamps across agent.log* from
2026-11-30 22:03 to 2026-12-01 09:33 — one more than fire 14's count of 17, and the 09:33:45
stamp is exactly the gap). Delivery→entry map stays clean: fire 13 covers stamp 16, fire 14
covers stamp 17, this entry covers stamp 18. Receipt tip at start: HEAD 5f5cd21a (fire 14's
close) with one sibling PM commit f1204abc (CI-1 acceptance-arm placeholder repair) landed
between fire 14's entry and this delivery; working tree clean; origin/main 479a29de, now 6
local records/PM commits ahead / 0 behind, all stranded behind the CI-1 push gate.

Provenance re-derivation (records-only arm — fire 13 completed this tick's product arm, no
fresh surface owed):

- Product delta 7ea10444..HEAD re-derived at the new tip: EMPTY outside the allowlist
  (.coding-hermes board/log/evidence only — 18 files, 5357 insertions, all records paths, no
  product path touched since fire 12's product commit). Install leg stays COVERED by fire 13's
  fresh-install PASS — no bunker battery launched, no SKIPPED row.
- Carried pending rows re-derived from the committed tree at f1204abc:
  - CI-1 (P1): pending, unclaimed, no worktree/branch. Pin still LIVE with no newer run:
    `gh run list --repo coding-hermes/task-router --branch main` newest is still 46655602801
    (failure, commit 479a29d, concluded 2026-12-01T13:22Z) — the usability-ratchet fix has not
    landed, main ci is red, and every push to main is refused by scripts/ci_gate_check.py
    (--branch main --require-green; acceptance arm repaired by f1204abc).
  - TR-1000976681059316 (P3): pending, unclaimed, no worktree/branch — premise unchanged at
    the tip (fire 14's read: scripts/router_spawn.py --profile-req demotes a bare
    `--profile X --prompt y` with zero warning signal).
- Board census at tip: tasks.jsonl 620 rows / 620 distinct ids / 0 duplicate ids; statuses
  blocked=15 closed=1 complete=389 done=11 failed=3 pending=183 review=6 superseded=9 todo=3 —
  byte-for-byte the fire 14 distribution, no row moved.
- DuckBrain run record: namespace `task-router`, key
  `/dogfood/ticks/task-router/task-router-dogfood-2026-12-01-03-03-09-fire15`
  (record `42da03aa-a147-4ecf-9cad-e1338d5d6b10`, partition event/2026-12/), verified by
  exact-key read-back 200 with matching id, default-ns control 404, and one on-disk grep hit;
  foreman-status token via the staged HTTP poster (MCP channel still expected to trip the
  transport fault documented by fire 14).
- Perf (Step 2b): nothing re-measured — no product delta since fire 13's timings, and its
  warm/cold resolve numbers (0.30s/0.37s wall) sit under anything a user notices; no PERF row
  filed for a win nobody can feel.

Verdict: PROVENANCE-CLEAN (records-only duplicate delivery); zero product rows filed. No code,
board-row status, visibility, permission or credential change. This records commit lands
locally; the push was attempted per-fire and refused by the CI-1 red-main gate
(records-on-red-main law, stranded deliberately — owner row CI-1). Note: a stale sibling
scratch draft named dogfood-fire15-entry.md belonged to coding-hermes-scheduler's 11-30 fire;
this fire's entry file is tick-unique to avoid inheriting that name.
