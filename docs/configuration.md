# Configuration Reference

Complete reference for all `ROUTER_*` environment variables used by task-router.

This document supplements the Configuration table in [README.md](../README.md#configuration) with detailed entries for the remaining environment variables used in code.

## Table of Contents

- [Core paths and state](#core-paths-and-state)
- [Classifier](#classifier)
  - [Primary classifier](#primary-classifier)
  - [Classifier fallback](#classifier-fallback)
  - [Classifier cache](#classifier-cache)
  - [Classifier response shaping](#classifier-response-shaping)
- [Proxy](#proxy)
  - [Proxy endpoints](#proxy-endpoints)
  - [Proxy client authentication (TR-238)](#proxy-client-authentication-tr-238)
  - [Proxy timeouts](#proxy-timeouts)
  - [Proxy concurrency](#proxy-concurrency)
  - [Proxy stats](#proxy-stats)
- [Spawn and sorting](#spawn-and-sorting)
- [Health and verification](#health-and-verification)
- [Hermes integration](#hermes-integration)
- [Ingress (TR-236)](#ingress-tr-236)
- [Miscellaneous](#miscellaneous)

---

## Core paths and state

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_ENV_FILE` | `router_probefix.py` | Path to the router environment file (`.env`) containing provider credentials | `~/.hermes/.env` |
| `ROUTER_OUTCOMES` | `router_tier_coverage.py` | Path to the outcomes ledger (JSONL) recording spawn outcomes | `data/state/outcomes.jsonl` (repo-relative) |
| `ROUTER_STORE_SYNC_TTL_S` | `router_store_sync.py` | Freshness budget, in seconds, for the outcome-store sync (import every source + recompute the rolling averages). `sync_if_due()` returns immediately while the last COMPLETED sync is younger than this; `0` syncs on every call; used through the fail-open hooks in `router_spawn.py` and the `POST /api/v1/outcomes` handler | `1800` (30 minutes) |
| `ROUTER_STORE_SYNC_GAP_S` | `router_store_sync.py` | Minimum seconds between background sync LAUNCHES, so a burst of resolves or outcome POSTs spawns at most one detached sync child. Independent of the TTL: this throttles the request, `ROUTER_STORE_SYNC_TTL_S` decides whether the work is needed at all | `60` |
| `ROUTER_MODELSDEV_CACHE` | `router_lifecycle.py` | Path to the models.dev cache file | `data/modelsdev_cache.json` (repo-relative) |
| `ROUTERMODEL_ROUTER_DIR` | (unused) | Legacy variable, not referenced in current code | — |

---

## Classifier

### Primary classifier

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_CLASSIFIER_BASE_URL` | `router_classify.py`, `router_server.py` | Base URL for the primary classifier endpoint (OpenAI-compatible `/v1/chat/completions`) | `http://127.0.0.1:8642/v1` |
| `ROUTER_CLASSIFIER_MODEL` | `router_classify.py`, `router_server.py` | Model ID to use for classification requests | `deepseek-v4.1-flash` |
| `ROUTER_CLASSIFIER_KEY_ENV` | `router_classify.py` | Name of the environment variable holding the classifier API key | `API_SERVER_KEY` |
| `ROUTER_CLASSIFIER_KEY_VALUE` | `router_classify.py` | Literal API key value (overrides `ROUTER_CLASSIFIER_KEY_ENV` if set) | — |
| `ROUTER_CLASSIFIER_TIMEOUT_S` | `router_classify.py` | Timeout in seconds for primary classifier requests | `60.0` |
| `ROUTER_CLASSIFIER_RETRIES` | `router_classify.py` | Number of retry attempts for the primary classifier lane | `0` |

### Classifier fallback

When the primary classifier fails or is unavailable, the router can fall back to a secondary classifier endpoint.

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_CLASSIFIER_FALLBACK_BASE_URL` | `router_classify.py` | Base URL for the fallback classifier endpoint | — (disabled if unset) |
| `ROUTER_CLASSIFIER_FALLBACK_MODEL` | `router_classify.py` | Model ID for the fallback classifier | — (empty string) |
| `ROUTER_CLASSIFIER_FALLBACK_KEY_ENV` | `router_classify.py` | Name of the environment variable holding the fallback classifier API key | — (empty string) |
| `ROUTER_CLASSIFIER_FALLBACK_KEY_VALUE` | `router_classify.py` | Literal API key value for the fallback classifier (overrides `ROUTER_CLASSIFIER_FALLBACK_KEY_ENV` if set) | — |
| `ROUTER_CLASSIFIER_FALLBACK_TIMEOUT_S` | `router_classify.py` | Timeout in seconds for fallback classifier requests | `60.0` |

### Classifier cache

The server caches classification results to reduce redundant API calls.

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_CLASSIFY_CACHE_MAX` | `router_server.py` | Maximum number of classification results to cache | `512` |
| `ROUTER_CLASSIFY_CACHE_TTL_S` | `router_server.py` | Time-to-live in seconds for cached classification results | `900` (15 minutes) |

### Classifier response shaping

These options control the prompt version, output budget, structured JSON
response format, and reasoning mode for each classification call.

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_CLASSIFY_PROMPT_VERSION` | `router_classify.py` | Selects the classifier prompt file (`v1`, `v2`, or `v3`); `v1`/`v2` remain available for rollback | `v3` |
| `ROUTER_CLASSIFY_MAX_TOKENS` | `router_classify.py` | Positive integer completion-token budget; invalid/nonpositive values fall back to the code default | `16384` |
| `ROUTER_CLASSIFY_STRUCTURED` | `router_classify.py` | `auto` (default) uses the configured structured-response rung and steps down if rejected; `json_schema`/`json_object` force a rung; `off`/`none`/`false`/`0` disables structured output | `auto` |
| `ROUTER_CLASSIFY_STRUCTURED_MODE` | `router_classify.py` | Preferred structured-response rung used by `auto`; supported values are `json_schema` and `json_object`, with rejection remembered per process | `json_schema` |
| `ROUTER_CLASSIFY_THINKING` | `router_classify.py` | `off` (default) and `false`/`0`/`no`/`disabled` try reasoning-off parameters; `on`/`auto`/`default`/`true`/`1` sends no override and uses model defaults | `off` |
| `ROUTER_CLASSIFY_THINKING_MODE` | `router_classify.py` | Forces the reasoning-off rung: `none` sends `reasoning_effort=none`; `disabled` sends `thinking.type=disabled`; any other value uses `none` | unset (default ladder prefers `none`) |

With the default `off` setting, the classifier tries `reasoning_effort=none`
first, then `thinking.type=disabled` if rejected, then no override. The selected
structured/thinking rung is recorded in classifier call metadata when available.

---

## Ask loop (AUG-SURGERY-1)

The CHD surgery loop asks the router "how hard is this?" before every ask. JEV
is the DEFAULT generator; the generator is selected by **config**, so the loop
still answers when JEV is unavailable or unwanted (no key, no HTTP round-trip).
With none of these keys set, behavior is unchanged. All three are optional.

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_ASK_GENERATOR` | `router_ask.py`, `router_jev.py` | Which generator answers: `jev` (default) or `heuristic` (deterministic, no network, no key). Outranks the config file. An unknown value raises `ValueError` — a typo never falls back silently to paying JEV. | `jev` |
| `ROUTER_ASK_CONFIG` | `router_ask.py` | Path to the optional JSON ask config (`{"generator": "heuristic", "recall_ttl_s": 900}`). A file that exists but cannot be parsed is reported in the result's `problems`, never silently treated as unset. | `data/classifier/ask-config.json` (absent by default) |
| `ROUTER_ASK_STATE_DIR` | `router_ask.py` | Root for the ask-loop corpus and both caches. Falls back to `ROUTER_STATE_DIR`, then `~/.hermes/model-router`. | `$ROUTER_STATE_DIR/ask` |

Caches (append-only JSONL under that root, torn lines skipped):

* `candidates.jsonl` — generated candidates keyed
  `(namespace, project, corpus state hash)`. The hash is content-addressed over
  the project's ask corpus, so an unchanged corpus is a cache hit and a decision
  write invalidates by construction. One live entry per `(namespace, project)`;
  stale-hash entries are evicted.
* `recall-cache.jsonl` — embedding-provider results keyed
  `(query, corpus version)` with a TTL (`recall_ttl_s`, default 900s). The ~20s
  round-trip is paid once per distinct query, not once per ask or per process.

The heuristic's per-category keyword pressure is DATA
(`data/classifier/ask-heuristic.jsonl`) and its severity bands are the same
`data/classifier/jev-bands.jsonl` file JEV uses — retune the data, not the code.
The heuristic labels itself `scorer: heuristic` and reports `cost: null`: it is
an estimate, not a model read of the task.

---

## Proxy

### Proxy endpoints

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_PROXY_URL` | `proxy_e2e.py`, `proxy_acceptance.py` | Base URL for the classified proxy (Path B) | `http://127.0.0.1:9391` |
| `ROUTER_API_URL` | `proxy_e2e.py` | Base URL for the router API server | `http://127.0.0.1:9092` |
| `ROUTER_PROXY_KEY` | `drivers/deepseek_harness.py`, `drivers/hermes.py`, `drivers/openclaw.py` | Name of the environment variable holding the proxy API key | — (drivers reference this as the key env name) |

### Proxy client authentication (TR-238)

Remote clients reach the classified proxy (Path B, `POST /v1/chat/completions`
and `POST /v1/responses`) through the router API server. How a **remote**
client authenticates is governed by two facts of the code:

* the server binds **loopback by default** (`--host` defaults to `127.0.0.1`,
  `--port` to `9092`; the classified-proxy deployment recipe uses `:9391`),
  so off-box clients must arrive over an SSH tunnel, the bus, or a facade —
  never by re-binding the server to `0.0.0.0`;
* `ROUTER_PROXY_AUTH=passthrough` is an **explicit opt-in** that removes the
  router key check **only on the proxy paths** (`/v1/chat/completions`,
  `/v1/responses`) and only when the caller's own upstream credential is the
  real gate (the upstream gateway still authenticates the forwarded hop).
  It defaults to OFF — the gate is never weakened silently.

Passthrough does **not** disable authentication anywhere else. Normal router
API mutations (`POST /circuit/record`, `/api/ui/registry/edit`, …) still
require edit authorization — the `x-api-key` header compared against
`ROUTER_EDIT_API_KEY` — and read-only mode still refuses every mutation with
`403 read-only mode`, passthrough or not. When a lane must remain a hard
boundary (mixed callers on one server), run edit mode with the key check in
place and do not set passthrough.

`ROUTER_PROXY_AUTH` is the router-side switch for this contract; the
**client-side** credential delivery — `api_key_env` (a variable name resolved
in the client's own process environment) vs literal `api_key` in the client's
`config.yaml` — and its recorded trap are documented in
[docs/router-in-bunker-shortcut.md § 4.2](router-in-bunker-shortcut.md#42-the-proxy-client-path-literal-key-vs-api_key_env-the-trap).

### Proxy timeouts

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_PROXY_HOP_TIMEOUT_S` | `router_server.py` | Timeout in seconds for each individual hop in the proxy fallback ladder | `180` |
| `ROUTER_PROXY_HOP_WALL_S` | `router_server.py` | Wall-clock timeout in seconds for the entire proxy request (all hops combined) | `3600` (1 hour) |
| `ROUTER_DEGRADED_WALL_S` | `router_server.py` | Maximum wall-clock budget for a fallback hop marked `requirements_unmet`; only shortens the normal hop budget | `120` seconds |
| `ROUTER_PROXY_IDLE_TIMEOUT_S` | `router_server.py` | Idle timeout in seconds for proxy connections | `1800` (30 minutes) |
| `ROUTER_DEGRADED_WALL_S` | `router_server.py` | TR-355: wall-clock budget for a DEGRADED fallback hop (a hop whose requirements are unmet). Only ever shortens the hop budget (min with the normal budget), never lengthens it. Prevents a guaranteed-failure hop from burning the full 600s hop wall | `120` |
| `ROUTER_PROXY_STREAM_HOPS` | `router_server.py` | Comma-separated list of hop indices that should stream responses (empty = none) | — (empty) |
| `ROUTER_PROXY_DEADLINE_HEADER_ALIASES` | `router_server.py` | Case-insensitive request-header aliases the TR-264 deadline contract reads (`X-Caller-Name`, `X-Caller-Budget-S`, `X-Caller-Deadline-Mode`, `X-Caller-Idle-Budget-S`, `X-Caller-Max-Hops`, `X-Caller-Margin-S`) | — (fixed map) |
| `ROUTER_PROXY_HOP_ELAPSED_HEADER` | `router_server.py` | Internal bookkeeping header (`x-router-hop-elapsed-s`) carrying the seconds already charged to a declared budget before a hop leaves; stripped on forward | — (internal) |
| `ROUTER_DRAIN_TIMEOUT_S` | `router_server.py` | Bounded graceful-drain window on SIGTERM: how long the server keeps serving in-flight requests before closing (clamped hard at 80s). See `docs/graceful-restart.md` | `60` |
| `ROUTER_QUOTA_ORDER_GUARD` | `router_spawn.py` | TR-213 quota-ordering demote guard: a lane whose window headroom is KNOWN and below this many USD/s sorts behind otherwise-comparable lanes; `0` disables demotion. NULL headroom never demotes. See `docs/quota-layers-spec.md` §5.2 | `0.01` |

### Proxy concurrency

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_PROXY_MAX_INFLIGHT` | `router_server.py` | Maximum number of concurrently executing proxy requests | `8` |
| `ROUTER_PROXY_QUEUE_MAX` | `router_server.py` | Maximum number of requests allowed to wait in the queue | `32` |
| `ROUTER_PROXY_QUEUE_WAIT_S` | `router_server.py` | Maximum time in seconds a request may wait in the queue before refusal | `20` |
| `ROUTER_SERVING_MODE` | `router_server.py` | TR-274 serving path for accepted connections: `thread` (legacy, one handler thread per connection) or `async` (bounded pool). The `--serving` CLI flag (same choices) wins over this env var; an unknown value fails closed to `thread` with the problem printed | `thread` |
| `ROUTER_POOL_SIZE` | `router_server.py` | TR-274 `async` serving path: explicit worker count of the bounded pool | proxy admission ceiling + 4 |
| `ROUTER_POOL_QUEUE_MAX` | `router_server.py` | TR-274 `async` serving path: enforced queue bound — a connection beyond pool+queue is closed at accept, never queued forever | pool + 50% |

### Proxy stats

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_PROXY_STATS_TTL_S` | `router_proxy_stats.py` | Time-to-live in seconds for proxy statistics cache | `60.0` |
| `ROUTER_STATS_WINDOWS` | `router_proxy_stats.py` | Comma-separated list of time windows (in seconds) for proxy stats rollup | — (empty, uses built-in defaults) |

---

## Spawn and sorting

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_SPAWN_QUIET` | `router_spawn.py` | Suppress stderr telemetry output when set to a truthy value (equivalent to `--quiet` flag) | — (disabled) |
| `ROUTER_EFFORT` | `router_spawn.py` | TR-401: default reasoning effort for a resolve when `--effort` is not passed — a level (`default`/`off`/`low`/`medium`/`high`/`x-high`/`max`, provider aliases like `xhigh`/`minimal` accepted) or `auto` to infer from the task text. Unset = the effort-agnostic chain | — (unset) |
| `ROUTER_EFFORT_PROXY_ORDER` | `router_spawn.py` | TR-401: ordering of lanes at a requested effort when no measurement exists at that effort. `demote` (default) sorts measured-at-effort lanes ahead of `default-proxy` lanes; `keep` restores the plain price/sort order (the auditable rollback) | `demote` |
| `ROUTER_MISS_VERBOSE` | `router_spawn.py` | Enable verbose telemetry for classification misses when set (overrides `ROUTER_SPAWN_QUIET`) | — (disabled) |
| `ROUTER_RETIRE_WARN_DAYS` | `router_spawn.py` | Warn when a provider/model has not been seen in the registry for this many days | `14` |
| `ROUTER_SORT_MIN_COVERAGE` | `router_spawn.py` | Minimum fraction of measured prices required before sorting by effective price (prevents sorting on sparse data) | `0.5` |
| `ROUTER_SORT_MIN_SAMPLES` | `router_spawn.py` | Minimum number of price samples required before sorting by effective price | `3` |
| `ROUTER_SORT_BLEND_CEIL` | `router_spawn.py` | TR-174 blend ceiling: lanes with fewer samples than this rank on the blended value (shrunk toward list price) instead of the raw mean | `9` |
| `ROUTER_SORT_BLEND_WEIGHT` | `router_spawn.py` | TR-174 blend weight W: the list-price pseudo-count in `(n*measured + W*list)/(n+W)` (0 restores raw means) | `5` |
| `ROUTER_SORT_COMPLETION_FLOOR` | `router_spawn.py` | TR-174 floor for the completion divisor: measured cost is divided by `max(success_rate, floor)` so cheap-but-failing lanes lose value | `0.1` |
| `ROUTER_SORT_EXPLORE_SHARE` | `router_spawn.py` | TR-174 exploration share of resolves that probe the stalest low-traffic lane (deterministic crc32 gate on the task key; `0` disables — the fleet default) | `0.0` |
| `ROUTER_SORT_EXPLORE_MIN_AGE_H` | `router_spawn.py` | TR-174 aging window: a lane whose last outcome is older than this may be selected for exploration | `24` |
| `ROUTER_OUTCOME_FLOOR_MIN_KNOWN` | `router_spawn.py` | TR-354 outcome floor, known side: a lane is judged on its own outcomes (or, absent, its model-family aggregate) only once it carries at least this many known ones; `0` disables the gate | `8` |
| `ROUTER_OUTCOME_FLOOR_RATE` | `router_spawn.py` | TR-354 outcome floor, rate side: a well-known lane whose completion rate is at or below this is excluded with code `outcome-floor` while an alternative clears the same profile | `0.35` |
| `ROUTER_OUTCOME_FLOOR` | `router_spawn.py` | TR-354 kill switch: `0` disables the outcome-floor gate entirely (spec positions win over env, env over defaults) | `(enabled)` |
| `ROUTER_HOP0_MAX_DRY` | `router_spawn.py` | TR-357 hop-0 eligibility rule, rate side: a lane whose observed dry rate (failures / known outcomes, the verdicts the tick pass stamps) exceeds this over `ROUTER_HOP0_MIN_KNOWN`+ known outcomes may not hold chain position 0 regardless of price. Displacement only — the lane stays in the chain, marked `hop0_ineligible` with the reason, and the resolve payload carries the `hop0_eligibility` audit block. Re-read per resolve | `0.65` |
| `ROUTER_HOP0_MIN_KNOWN` | `router_spawn.py` | TR-357 hop-0 eligibility rule, evidence side: a lane is judged only once it carries at least this many known (concluded) outcomes — thin evidence never displaces; `0` (or `ROUTER_HOP0=0`) disables the rule entirely | `8` |
| `ROUTER_HOP0` | `router_spawn.py` | TR-357 kill switch: `0` disables the hop-0 eligibility rule entirely (mirrors `ROUTER_OUTCOME_FLOOR`) | `(enabled)` |
| `ROUTER_ELIGIBILITY` | `router_spawn.py` | ELIGIBILITY GATE (owner ruling 2026-11-11, "no model appears on a list it cannot act on"): a live lane is on a resolver chain only if it carries a `normalized_price` AND at least one measured capability row (`model_perf.perf` or `benchmarks.score`, alias-expanded so a renamed variant inherits its base's rows). Lanes that cannot act leave the chain with a NAMED verdict — `ineligible:unpriced` / `ineligible:no-evidence` — instead of being ranked on the blank tier default; the resolve payload carries the `eligibility` audit block (rule, state, live-lane counts per verdict, the named gaps) and `/health` plus `scripts/router_usability_gate.py` publish the same census. `0`/`false`/`off` restores the legacy resolve byte-for-byte; a malformed value keeps the documented default (ON). Fail-open: a census that cannot be computed leaves the gate inert with the reason on the payload, never a blocked resolve. Re-read per resolve | `(enabled)` |
| `ROUTER_DEMOTE_AFTER_FAILURES` | `router_demotions.py` | TR-357 outcome demotion: this many CONSECUTIVE observed task failures (success=false tick verdicts — exactly what the M1 verdict pass stamps; transport-class failures and unobserved rows never count) for one lane append a `demote` record to the demotions log `data/state/demotions.jsonl` (override `ROUTING_DEMOTIONS_FILE`). While demoted the lane may not hold chain position 0: resolve() displaces a demoted head to the first survivor that is neither demoted nor hop-0-ineligible (one swap, hop numbers unchanged, never an exclusion), every affected entry carries `outcome_demoted` with the recorded evidence, and the resolve payload carries the `outcome_demotions` audit block (judged/state/threshold/displaced — its rule string is the `ROUTER_DEMOTE_RULE` constant). The first observed success (success=true tick verdict) appends a `clear` record and the lane is head-eligible again — clear-on-first-success, not a decay. Transitions only, so re-running the pass never duplicates a record; `0` disables the evaluator entirely. Run the pass explicitly (`python3 scripts/router_demotions.py evaluate`; `show` prints the health view) or wire it after an outcome import — resolve never writes demotion state. Re-read per pass | `3` |
| `ROUTER_INFER_PROFILE` | `router_server.py` | Profile plane an INFERRED (scorer-produced) complexity matrix is clamped against. A category the resolved profile never declares **and** no live lane can express is dropped from the rating (with a note in the request's `problems` list); a DECLARED category keeps its inferred level even when that level is a ladder cliff, because asking the top cluster for a hard category is intent, not a rating artifact. An unknown profile disables the rule; an empty string disables the clamp entirely. A caller's explicit `--profile-req` is always honoured verbatim. See `docs/complexity-model.md` | `P0_FORE` |

---

## Execution decision (ACP-ROUTER-001)

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_DECISION_NOW` | `router_decision.py`, `router_server.py` | Inject the decision clock (RFC3339, explicit offset) for deterministic replay and tests: `resolved_at`/`valid_until`/`receipt_id` derive from it. Unparseable values are ignored (system clock wins). Never accepted from an HTTP request body. Issuance only: **verification ignores it** | — (system clock) |
| `ROUTER_DECISION_TEST_CLOCK` | `router_decision.py` | **Test-only.** The string `1` collapses receipt verification to the injected clock instead of checking the host wall clock as well (the hermetic suite pins a 2026 clock). Any other value, or unset, leaves the safe dual-clock check in force. Never set it in production: it removes the only clock a caller cannot supply | unset |

No environment variable configures the receipt signing key — it is an operator
bootstrap step, not a knob: run `python3 scripts/router_decision.py
--init-receipt-key` once, as the operator, before the first decision. It
creates `<ROUTER_STATE_DIR>/decision-receipt.key` (32 bytes, mode 0600),
idempotently and without overwriting. A request never creates it: an unkeyed
install answers 503 `RECEIPT_KEY_UNAVAILABLE` and writes nothing.

Key lifecycle is enforced, not documented only (H1-F6): every load re-checks
the file mode (group/other-readable → `RECEIPT_KEY_INSECURE_MODE`, repair with
`chmod 600`) and the file mtime against `RECEIPT_KEY_MAX_AGE_S` (90 days →
`RECEIPT_KEY_EXPIRED`, rotate). Receipts carry `key_id` = `sha256(key)[:32]`,
so after a rotation an old receipt refuses as `RECEIPT_KEY_ID_MISMATCH`
instead of a generic invalid signature. To rotate: stop issuing, archive the
old key file, delete it, re-run `--init-receipt-key`; every receipt signed with
the old key stops verifying — that is the intended consequence, and it is now
named.

---

## Health and verification

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_HEALTH_URL` | `router_health_probe.py` | Base URL for the health probe canary | `http://127.0.0.1:9092` |
| `ROUTER_VERIFY_GATEWAY` | `verify_proxy_deployment.py` | Base URL for the gateway to verify against | `http://127.0.0.1:8642` |
| `ROUTER_VERIFY_PROXY` | `verify_proxy_deployment.py` | Base URL for the proxy to verify against | `http://127.0.0.1:9391` |
| `ROUTER_VERIFY_KEY` | `verify_proxy_deployment.py` | API key for verification requests (overrides `API_SERVER_KEY` if set) | — |

---

## Hermes integration

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_HERMES_CONFIG` | `router_probefix.py` | Path to the Hermes configuration file (`config.yaml`) | `~/.hermes/config.yaml` |
| `ROUTER_HERMES_STATE_DB` | `router_server.py` | Path to the Hermes `state.db` SQLite database (for session tracking) | — (disabled if unset) |
| `ROUTER_HERMES_IDLE_TIMEOUT_S` | `router_server.py` | Idle timeout in seconds for Hermes session tracking | — (disabled if unset) |

---

## Chain execution

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_PROVIDER` | `router_chain_run.py`, `drivers/pi.py` | Provider name for the current chain hop (set by chain runner) | — |
| `ROUTER_MODEL` | `router_chain_run.py` | Model ID for the current chain hop (set by chain runner) | — |
| `ROUTER_KEY_ENV` | `router_chain_run.py` | Name of the environment variable holding the API key for the current hop | — |
| `ROUTER_HOP` | `router_chain_run.py` | Hop index (1-based) in the fallback chain | — |

---

## Ingress (TR-236)

The bus→router door: `scripts/router_ingress.py`. Contract and evidence in
[docs/tr236-ingress.md](tr236-ingress.md).

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_INGRESS_ENDPOINTS` | `router_ingress.py` | Path to the endpoint registry (JSONL; declarations are data) | `data/endpoints.jsonl` (repo-relative) |
| `ROUTER_INGRESS_LEDGER` | `router_ingress.py` | Path to the ingress ledger (one row per ingress-forward attempt) | `$ROUTER_STATE_DIR/ingress-ledger.jsonl` |
| `ROUTER_INGRESS_LANE_MAX_INFLIGHT` | `router_ingress.py` | Concurrent forwards allowed **per lane** (one lane's budget, not a shared pool) | `2` |
| `ROUTER_INGRESS_LANE_QUEUE_MAX` | `router_ingress.py` | How many may wait **per lane** before `lane-busy` (the per-lane amplification bound). When unset it is **derived** from the enabled-lane count (TR-239, `_derived_lane_queue_max`), floored at `8` and capped at `64` | derived from the lane count (floor `8`) |
| `ROUTER_INGRESS_LANE_QUEUE_WAIT_S` | `router_ingress.py` | How long a per-lane waiter may wait for its lane's slot | `20` |
| `ROUTER_INGRESS_CIRCUIT_FAILURES` | `router_ingress.py` | Consecutive lane failures before that lane's circuit opens (`endpoint-circuit-open`) | `3` |
| `ROUTER_INGRESS_CIRCUIT_OPEN_S` | `router_ingress.py` | Cooldown before a half-open probe; a failed probe doubles it (cap 1 h) | `30` |
| `ROUTER_INGRESS_GLOBAL_MAX_INFLIGHT` | `router_ingress.py` | Optional global backstop across all lanes; `0` = off (never the first bound) | `0` |
| `ROUTER_INGRESS_LANE_COUNT` | `router_ingress.py` | How many enabled lanes the fleet runs — the input the admission bounds are **derived** from (TR-239). Pinning it beats discovery; discovery order is the routing registry's `projects` table, then the usable endpoint registry, then `64` | discovered (`registry.json` → endpoints → `64`) |
| `ROUTER_INGRESS_MAX_INFLIGHT` | `router_ingress.py` | Legacy **shared** pool (`Admission` class) only: concurrent forwards. When unset it is **derived** (one slot per 4 lanes, floor `4`, cap `128`) | derived from the lane count (floor `4`) |
| `ROUTER_INGRESS_QUEUE_MAX` | `router_ingress.py` | Legacy shared pool: how many may wait for a slot before the refusal. When unset it is **derived** (`lanes × 6`, floor `16`, cap `2048`) | derived from the lane count (floor `16`) |
| `ROUTER_INGRESS_QUEUE_WAIT_S` | `router_ingress.py` | Legacy shared pool: how long a waiter may wait for a slot | `20` |
| `ROUTER_INGRESS_TOKEN` | `router_ingress.py serve` | Bearer token required by the push door (alternative to `--token-file`) | — (refuses to serve unauthenticated without it) |
| `ROUTER_INGRESS_BUS_IDS` | `router_ingress.py poll/serve` | Comma-separated bus inbox identities this ingress drains / replies as | `task-router` |
| `ROUTER_INGRESS_BUS_URL` | `router_ingress.py` | Bus base URL (`CRIER_URL` is read as a fallback) | `http://100.97.236.14:8767` |
| `ROUTER_INGRESS_BUS_TOKEN_FILE` | `router_ingress.py` | File holding the bus bearer token (`CR_AUTH_TOKEN` wins when set) | `~/.hermes/secrets/crier-fleet.token` |
| `ROUTER_INGRESS_KEY_DIR` | `router_ingress.py` | Directory holding `<identity>.key` PKCS#8 ed25519 keys | `~/crier-fleet/keys` |
| `ROUTER_INGRESS_RESOLVE` | `router_ingress.py` | The model resolver the ingress asks for the provider+model pair | `scripts/router_spawn.py` |
| `ROUTER_INGRESS_RESOLVE_TIMEOUT_S` | `router_ingress.py` | Subprocess bound for one resolver call | `30.0` |
| `ROUTER_INGRESS_MAX_TOKENS` | `router_ingress.py` | `max_tokens` placed in an anthropic-messages request body | `4096` |

---

## Miscellaneous

| Variable | Used by | Effect | Default |
|---|---|---|---|
| `ROUTER_WEB_URL` | `proxy_acceptance.py` | Base URL for the router web UI | `http://127.0.0.1:9093` |
| `ROUTER_SPAWN_SORT` | `router_spawn.py` | Default sort key for spawn results (can be overridden with `--sort`) | `price` |
| `ROUTER_CATALOG_DIR` | `router_catalog_refresh.py` | TR-167: directory scanned for carrier-catalog presets (`<id>.json`) — glob discovery, adding a carrier = dropping one file | `<repo>/data/catalogs` |
| `ROUTER_CATALOG_FETCH_DIR` | `router_catalog_refresh.py` | TR-167 test seam: read catalogs from this directory as `<preset-id>.json` instead of fetching live URLs (hermetic suite; unset on any real run) | unset (live fetch) |
| `ROUTER_MODEL_ROUTER_DIR` | `router_health.py` | Directory containing the model router configuration | `~/.hermes/model-router` |
| `ROUTER_QUOTA_POLL_INTERVAL_S` | `router_quota_poller.py` | TR-208: cache freshness for the usage/balance poller — a cached observation younger than this is served WITHOUT a network call (the poller never runs per-request); overridable per call with `--interval` | `900` |
| `ROUTER_QUOTA_LIMITS_FILE` | `router_quota_accounting.py` | TR-209: path to the L2 limit config JSON (per-provider `{window, limit_usd}`), read at query time by `router quota accounting`; never stored state. `--limits` wins over this env var. Also feeds the TR-213 chain-ordering headroom term in `router_spawn.py` | `data/quota_limits.json` |
| `ROUTER_PROVIDER_QUOTA_FILE` | `router_quota_accounting.py` | TR-216: path to the L0 research table whose uniform per-provider `account` declarations tell the accounting WHICH ledger provider id is WHICH account (seat ids like `xkiro-2` fold into their family provider, one entry per account), and whose `alias_of` declarations tell it which gateway alias (`gw-deepseek`, `myrouter:zai-glm`) inherits which parent's windows (alias rows fold into the PARENT's block, so a window is never drawn down twice; `--provider <alias>` resolves to the parent); read at query time, never stored state | `data/tables/provider_quota.jsonl` |
| `ROUTER_QUOTA_ORDER_GUARD` | `router_spawn.py` | TR-213: headroom guard for the chain ordering — a lane whose window headroom is KNOWN and below this many USD/s demotes behind otherwise-comparable lanes (same PAYG bucket, plan tier, price); unknown headroom never demotes. `0` disables the demotion (pre-TR-213 ordering) | `0.01` |
| `ROUTER_QUOTA_ROLLUP` | `router_quota_rollup.py` (via `router_spawn.py`) | TR-415: kill switch for the persisted per-provider window rollup — the fast leg of the TR-213 headroom inputs. When on (default), the sidecar `<outcomes ledger>.quota-rollup.json` answers "spend per provider per configured window as of now" from a keyed incremental aggregate (append → delta, rewrite/price-table change/wider window → rebuild) instead of walking the multi-hundred-MB ledger on every resolve. `0` (`false`/`no`/`off`) disables it and restores the TR-414 bounded-scan leg. Absent/corrupt/stale sidecar falls back to the scan on its own; the leg can never fail or block a resolve, and both legs produce identical decisions. The sidecar is derived state (gitignored), rebuilt from the ledger | `1` (on) |
| `ROUTER_PROFILE_REGISTRY` | `router_outcomes.py` | TR-115: path to the registry backing the project->profile attribution map read by `import-hermes` / `--backfill-profiles` (the same declaration `router_spawn.py` resolves from) | `<repo>/registry.json` |
| `HERMES_SCHEDULER_DB` | `router_outcomes.py` | TR-115: path to the coding-hermes scheduler DB whose `ticks` table attributes hermes sessions to projects (tick `session_id` = the hermes gateway session key; the project's registry profile declares the lane). Read-only; unreadable/missing DB => sessions stay unattributed (honest null) | `~/.hermes/coding-hermes/scheduler.db` |
| `ROUTER_NOHOPS_THRESHOLD` | `router_nohops.py` | Absolute no-hops-rate alert threshold (overrides the baseline-derived value; a malformed value falls through to the baseline ladder) | baseline `threshold`, else baseline `rate` + headroom, else 0.10 |
| `ROUTER_NOHOPS_HEADROOM` | `router_nohops.py` | Margin added to the baseline rate when no explicit threshold exists | `0.05` |
| `ROUTER_NOHOPS_MIN_N` | `router_nohops.py` | Minimum resolve sample in the window before an alarm may fire (below it the verdict names the shortfall instead of alerting) | `10` |
| `ROUTER_NOHOPS_BURST_MIN` | `router_nohops.py` | TR-344 absolute-volume arm: no-hop resolves inside the burst window that make the alarm fire regardless of the rate (a burst is its own evidence, so it is not gated by `MIN_N`) | `50` |
| `ROUTER_NOHOPS_BURST_WINDOW_H` | `router_nohops.py` | TR-344 burst window in hours, clamped to the window being evaluated | `1.0` |
| `ROUTER_UNSERVABLE_FILE` | `router_spawn.py`, `router_nohops.py`, `router_server.py` | TR-344 append-only per-unservable-rating census (one row: ts, matrix_hash, lane_class, required_categories); backs `GET /api/ui/unservable` | `data/state/unservable-counters.jsonl` |
| `ROUTER_METRICS_MAX_BYTES` | `router_spawn.py`, `router_metrics_store.py`, `router_metrics.py` | TR-372: size cap for `data/metrics.jsonl` — when the current file is at/over this at append time it rotates to `metrics.jsonl.1` (shift `.N-1→.N`, drop the oldest) before the hop rows are written; readers resolve the whole retained family. Enforce on demand with `router_metrics.py --rotate-now` (replaces the spec §8 finding 1 "no rotation" state) | `536870912` (512 MiB) |
| `ROUTER_METRICS_GENERATIONS` | `router_spawn.py`, `router_metrics_store.py`, `router_metrics.py` | TR-372: how many closed `metrics.jsonl.N` generations are retained alongside the current file; lowering it prunes the stale numbered files at the next rotation (so `--rotate-now` is a complete retention enforcement). Retained footprint is exported as `router_metrics_jsonl_family_bytes` | `3` |
| `ROUTER_NOHOPS_BASELINE` | `router_nohops.py` | Path to the recorded baseline JSON | `data/nohops-baseline.json` |
| `ROUTER_NOHOPS_EVENTS_FILE` | `router_nohops.py` | Events log a delivered alert is always appended to | `data/state/router-events.jsonl` |
| `ROUTER_NOHOPS_WEBHOOK_URL` | `router_nohops.py` | Deliver-thread webhook the alert payload is POSTed to (unset = events log only; dry-run never contacts it) | — (unset) |
| `ROUTER_CACHE` | `router_spawn.py`, `router_server.py`, `router_seed.py` | TR-277: `0`/`false` disables the runtime data cache and restores read-per-call behaviour (hermetic tests, debugging). Any other value keeps the cache on. The seed honours the same key for its CONTENT-HASH derivation cache (`t_seed_cache_hash_gate`): `0` means neither read a cached registry nor store one | `1` (on) |
| `ROUTING_SEED_CACHE` | `router_seed.py` (via `seed_cache.py`) | `off`/`0`/`false`/`no` turns the seed derivation cache off entirely (read + store), the same effect as `ROUTER_CACHE=0`. `1`/`on`/`true`/`yes` turns it ON even when `ROUTER_CACHE=0` — the SPECIFIC switch beats the general one, so a surface that disables the runtime spawn cache (the pytest suite does, for an import-lock deadlock) does not also pay a full derivation per seed spawn | on |
| `ROUTING_SEED_CACHE_DIR` | `seed_cache.py` | Where cache entries live. Default `<data home>/state/seed_cache` (never inside `data/tables`, which is a seed INPUT). Set it to share ONE store across surfaces that seed into throwaway data dirs (the pytest session copy) — safe because an entry only validates against its exact input hash AND its derivation fingerprint | `<data home>/state/seed_cache` |
| `ROUTING_SEED_CACHE_REBUILD` | `router_seed.py` (via `seed_cache.py`) | `1` ignores a valid cache entry and forces a full derivation (still refreshes the entry). The refusal/atomicity tests use this so they always exercise the fatal path | — (unset) |
| `ROUTING_SEED_CACHE_MAX_AGE_S` | `seed_cache.py` | Freshness bound: an entry whose `derived_at` is older than this is treated as absent (a stale artifact must never be served silently) | `2592000` (30 days) |
| `ROUTER_CACHE_POLL_S` | `router_data_cache.py` | TR-277: stat-poll fallback interval — how often the poller re-stats watched files for changes the watcher missed. The poller is the SAFETY NET; the watcher (inotify) is the primary invalidation | `1.0` |
| `ROUTER_CACHE_MAX_WORKERS` | `router_data_cache.py` | TR-277: ceiling on concurrent background reload workers (AC3 bounded) | `2` |
| `ROUTER_CACHE_FIRST_LOAD_WAIT_S` | `router_data_cache.py` | TR-277: how long a caller waits on another caller's in-flight first load before falling through to its own (fail-open) parse | `10.0` |
| `ROUTER_CACHE_COPY_MODE` | `router_spawn.py` | TR-277: `deepcopy` hands every caller a private deep copy of cached tables (defensive mode; default `share` serves one parsed object graph — consumers treat rows as read-only) | `share` |
| `ROUTER_BG_POLL_S` | `router_background_jobs.py` | TR-366: poll interval of the in-process outcome loops (how often due-ness is re-checked). The loops are mtime-driven, so this bounds only reaction latency, never correctness | `30.0` |
| `ROUTER_IMPORT_PERIOD_S` | `router_background_jobs.py` | TR-366: the TR-116 outcome-import due period — the sweep fires when the outcome store (or, after the first successful sweep, the `.imported` marker) is older than this | `3600.0` |
| `ROUTER_AVERAGES_PERIOD_S` | `router_background_jobs.py` | TR-366: the TR-065 averages-refresh due period — the refresh fires when `outcomes-averages.jsonl` is missing, older than this, or older than the outcome store (make rule) | `3600.0` |
| `ROUTER_IMPORT_RERUN_FLOOR_S` | `router_background_jobs.py` | TR-366: minimum spacing between import sweeps that add no rows (a sweep that leaves the store mtime unmoved cannot pin the loop); mtime still decides catch-up across restarts | `900.0` |
| `ROUTER_BG_ENABLED` | `router_background_jobs.py` | TR-366: set to `0` to boot the server without the in-process loops (hermetic tests, debugging); any other value keeps them on. Fail-open: a failed start is logged and the server still serves | `1` (on) |

---

## Internal constants (not env vars)

These `ROUTER_*` module-level constants are part of shipped contracts but are not
environment-tunable; they exist so the behaviour names its parts (TR-241), and the
doc-parity gate (`tests/test_doc_parity.py`) reads them like any other `ROUTER_*` key.

| Constant | File | Role |
|---|---|---|
| `ROUTER_CALLER_PATIENCE_S` | `scripts/router_server.py` | `1800.0` — the caller's per-turn tolerance (scheduler's 30m default); every inner wall budget must stay strictly below it |
| `ROUTER_HOP_LADDER_MARGIN_S` | `scripts/router_server.py` | `60.0` — headroom below the caller patience that a clamped buffered hop budget must keep (not tunable) |
| `ROUTER_SIDE_FAILURE_REASONS` | `scripts/router_outcomes.py` | `frozenset({'hop-wall-timeout', 'no-hops', 'unservable-rating', 'gateway-draining'})` — failure reasons the ROUTER itself produced. A row carrying one is a statement about the proxy's own decision, never about model quality, so it is excluded from the completion rate that the TR-354 outcome floor reads. Any other reason — including no reason at all — stays in the denominator |

---

## See also

- [README.md § Configuration](../README.md#configuration) — core configuration variables
- [docs/health-plane.md](health-plane.md) — health canary contract
- [docs/integration.md](integration.md) — scheduler integration
- [SECURITY.md](../SECURITY.md) — credential handling policy
