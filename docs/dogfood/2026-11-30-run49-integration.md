# Dogfood run 49 — 2026-11-30 — clean-HEAD routing + read-only API/MCP/UI surface

Tick: `task-router-dogfood-2026-11-30-22-01-19`. Tested commit: `87eb41a145ece80801980ec339c24748f4746326` (local `main`, 6 ahead of `origin/main` at run start). Executor: hand-run `coding-hermes-dogfood`; no product code changed.

## Promise

Task-router claims that a user can install the stdlib-first `router` CLI, seed and validate a registry, resolve a profile into a gated chain, read per-lane status and pricing through the JSON API, and use the same operations over MCP. The fresh-install leg claims a fresh machine installs and runs the same surface.

## Real use

The clean product tree was exercised from outside the shared checkout with `git archive HEAD`, so the result describes what a fresh clone actually ships; the pre-existing dirty retirement edits under `data/tables/*` were not part of it. Isolated `TASK_ROUTER_HOME`, `ROUTER_STATE_DIR` and `ROUTING_DATA_DIR` paths were used. No production routing state, repo visibility, permission, or credential changed.

| Leg | Result | Evidence |
|---|---|---|
| `router seed` from clean HEAD | rc 0 in **37.63 s** (221,876 KB peak RSS); wrote `registry.json` 10,570 KB; `SATISFIABILITY OK`; visible seed `GAP` for `deepseek-duckbrain-sync` | command transcript in diagnostics + `xkiro-head-probe.json` |
| `router validate --json` against the shipped pre-seed registry | rc 1, `valid=false`: stale committed registry (models 13,710 s newer). Expected pre-seed user state; post-seed run is `valid=true` | diagnostics |
| `router spawn --profile P1_CODING --format json` | rc 0; 22 hops; `fallback_used=false`; gate `OPEN`; head **`xkiro/openai/gpt-6-luna`** (the filed finding below) | `xkiro-head-probe.json` |
| Read-only JSON API on `127.0.0.1:19092` | `/health` 200 after **1.383 s** startup; 36 OpenAPI paths; all probeable read routes returned 200 (post-only routes correctly 404 on GET; unknown route 404); `/metrics` 131,116 B; `/ui` 48,511 B | `evidence/api-probe.json` |
| `/resolve` (headline API op) | rc 200; same 22-hop chain as CLI; **0.372 s** first, **0.367 s** warm repeat | `evidence/api-probe.json` |
| MCP | real handshake `initialize`/`tools/list`; **36 tools**; one successful `tools/call` returned the full resolve JSON; the same call without `project` returned `isError=true` with `project query parameter is required` | `evidence/api-probe.json` |
| Remaining UI/interop routes | covered in a second read-only pass on port 19093; only the four documented **write** paths (`/api/ui/registry/edit`, `/listings/{provider,model,profile}`) 404 on GET, as documented | `evidence/api-probe2.json` |
| UI data plane | `/ui` and seven `/api/ui/*` panels answered 200 with honesty counters (`rows_scanned`, `scan_truncated`, `truncated`, `total_matched`); board census 605 rows / 0 duplicate ids | `evidence/api-probe.json` |

Performance of the headline operation is not a user-level regression on this fresh install: first new-process resolve after the seed was **3.003 s**; the six following process launches were **0.243–0.296 s** (loadavg 14.81 on 16 cores). The API process answered `/resolve` at 0.372s/0.367s. No new PERF row: this is consistent with the existing PERF-2 outcome-store tax (which this fresh install has not yet grown) and no new hot path was observed.

## Verdict

PROMISING-BUT-ROUGH. The documented CLI and read-only API/MCP/UI paths work and are honest; the seed/validate/install path is repeatable and measured. The run's main finding is a governance bug in the shipped data: the owner-ruled xkiro retirement exists only as uncommitted working-tree edits, so a fresh HEAD clone still sends P1_CODING to xkiro.

## Findings

- **`TR-1000976681059311` (P1)** — Fresh clean-HEAD seed still ranks `xkiro/openai/gpt-6-luna` as hop 1 of a 22-hop P1_CODING chain. At HEAD `providers.jsonl` has `xkiro` live (`archive=false`, `valid_to=null`, `$200 coding`), 49 of 181 xkiro rows are not archived/disabled, and the working tree carries the Bane 2026-11-30 drop (`archive=true`, `valid_to=2026-11-30`, `DROPPED 2026-11-30`) uncommitted. Fix is to land that retirement data, not new code. Evidence: `.coding-hermes/evidence/dogfood-20261130-run49/xkiro-head-probe.json`.
- **`TR-1000976681059309` re-proof (no new row)** — a clean HEAD seed again printed the visible gap with `deepseek-duckbrain-sync` absent from `providers.jsonl`; event appended to the pending row instead of filing a duplicate.
- Not duplicated from this run: chain-run exhaustion row, outcome-store latency (PERF-2), estimate unknown-billing row, stale-bootstrap TR-082, and the catalog-freshness XK-404 series. Their exact observed values from the prior runs were not re-proven.

## Landing

- Board row + re-proof event: `3228751ee6159340aea25d9be6e94206876f3ea9` (board-only commit).
- Docs / skills / log: `e2dce43f66a0f02303cc78f30f191412cce4920b`.
- `git push origin main` was **refused by the repo's pre-push CI gate**: the newest completed run at `origin/main` tip `8da9c5e34` is red (`46260811412`, the INT-CI-34 family already filed). The push is a docs/board record, not an attempt to fix that red, so it was **not** overridden with `ALLOW_RED_PUSH=1`; the commits stay local on `main` (8 ahead / 0 behind the fetched `origin/main`) for whoever re-drives the red CI. The board row and evidence were verified in the committed blob, not only in the working tree.

## Fresh-machine install leg

`bunker-qa.sh launch /home/kara/task-router --keep` ran and launched agent **`e4ba4967`** on `bunker-mvp` (TTL 4h). Evidence: `/tmp/bunker-qa-evidence-20261130T221241Z-2384652.jsonl`, digest at launch SHA-256 `21604ae0ea157773b0fc5c30b8d87f68aae3231c659374d9cfdfa0641e554b32`. This is **not** a SKIPPED-install-bunker tick. Fresh-install itself is OK (`task-router-0.3.0`, duckdb 2.0.1, pyyaml 6.0.4, installed `router`): target-binding OK, launch OK, five toolchain-bootstrap OK, fresh-install OK, lint N/A, then **tests FAIL** at the known `QA-TASKROUTER-14` premise (`::ffff:127.0.0.1` loopback check on CPython 3.12.3; 1 failed / 942 passed / 10 skipped / 694.58 s). That recurred premise was sent to the pending row as a `task_evidence` event, not a duplicate. docker/compose toolchain bootstrap was in progress when the run closed, so later cells remain unverified; the agent was left intact for collection, not relaunched.

## Left behind

- This integration report.
- `docs/dogfood/2026-11-30-run49-diagnostics.md`.
- `.coding-hermes/evidence/dogfood-20261130-run49/` (xkiro evidence, TR-9309 re-proof event, API probe metadata, seed/spawn outputs, timing).
- A run-49 section in `skills/task-router-usage/SKILL.md`.
- The `.coding-hermes/dogfood-log.md` run record and board row `TR-1000976681059311`.

No code, board-visibility, permission, or existing-row status was changed.
