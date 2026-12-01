---
name: task-router-usage
description: Use the task-router CLI to resolve model chains, gates, and pricing
version: 1.1.0
category: software-development
---

# Task-Router Usage Skill

How to actually use `task-router` (deterministic model router: task profile →
eligible provider/model pairs → price-sorted chain → runtime gates). This
skill is what an agent should read before driving the router for real.

## What it does

Resolves "which model should run this task" deterministically: a task profile
declares signed capability requirements per category (−5..+5, e.g.
`reasoning=5 debug=3`); every registry (provider, model) pair that clears ALL
requirements is sorted by plan tier then effective price; runtime gates
(quota, health, circuit breaker, diversity) then filter the chain, and you
get the first open pair plus explicit exclusion reasons. Resolve is
**fail-open**: errors come back as `{"error": ...}` with exit 0 — treat a
missing head as "use your own fallback", never as a crash.

## Entry points

- CLI: `router <subcommand>` (installed by `pip install -e .`; dispatches
  `scripts/router_<name>.py` via runpy, so the installed CLI tracks the repo).
- HTTP: `router server --mode read-only` (:9092; `ROUTER_EDIT_API_KEY=...`
  for edit mode; `POST /mcp` speaks JSON-RPC 2.0 with tools derived from
  `/openapi.json`).
- Web UI: `router web` (:9093, resolve preview + settings editor).
- Scheduler integration: `~/.hermes/scripts/router_spawn.py <project>`
  (subprocess consumer; fail-open contract).

## Run commands (the right way)

```bash
# One-time setup (fresh clone)
python3 -m venv .venv && . .venv/bin/activate
pip install -e . && pip install duckdb      # duckdb is REQUIRED for seed
export TASK_ROUTER_HOME=/tmp/tr-home        # isolate state (or leave default)
router seed --allow-unsatisfiable           # build registry.json from data/tables
# ^ flagless `router seed` EXITS 1 on the committed tree (math has no routable
#   lane; TR-1000976681059246) but STILL writes registry.json and rewrites
#   2 tracked data/tables files before it refuses (TR-1000976681059248) —
#   so `git status` after any seed on a checkout, and never assume a refusal
#   left the tree alone. `make seed` (Makefile:60) passes no flag and fails.

# Daily use
router spawn my-project --format json --quiet    # head + chain + exclusions
router spawn --profile-req 'reasoning=5 debug=3 min_context=100000' --format json
router spawn --list-profiles                     # P0_FORE, P1_CODING, ...
router status --format json                      # overview (see pitfalls!)
router validate                                  # integrity; exit 1 + issues
router estimate --project my-project --tokens-in 100000 --tokens-out 100000
router circuit status --json                     # breaker state

## Pass RAW levels of THIS task — never an assigned profile (TR-292, R6.3)

The caller's job is to pass the raw per-category levels of the task at hand
(`{category: level}`, int −5..+5, the router's canonical vocabulary), NOT to
pick a profile that was assigned for some other task:

```bash
# the levels of THIS task, on the command line
router spawn --profile-req 'code_gen=4 debug=3 reasoning=2' --format json

# the levels live on the board row: required_categories is a raw-level map.
# Write it with the board tooling, never by hand-editing the JSONL:
python3 scripts/board_row_levels.py validate --board <board>
# router spawn --profile-from-board TR-NNN reads those levels as
# complexity_source=declared-raw — no classifier call, replayable.
```

Profiles (`--profile P1_CODING`) are a POLICY handle (floor/ceiling, gates),
not the routing input. The scalar `complexity` on a board row is an int 0..5
used for ordering only (R6.2). Do not pass a profile as "the complexity of"
a task; do not write a word ("moderate") into `complexity` — the validator
(`board_row_levels.py validate`) rejects it.

# After real spawns: record outcomes so breakers learn
router circuit record-failure <provider> <model> --class overload   # or api_down|out_of_credit|quota_window
router circuit record-success <provider> <model>
```

## Reading the spawn output

- `head` — the pair to use now (`provider`, `model`, `usd_1m` effective).
- `chain` — ordered fallback hops.
- `exclusions` — why everything else lost (price rank, circuit OPEN until,
  training-terms opt-out, quota). This is the audit trail; trust it over the
  stderr noise.
- `source` + `fallback_used` + `warnings` — which registry actually loaded.
  If `fallback_used: true`, registry.json was missing and committed
  `data/tables` were used (works, but stale vs your latest seed).

## Common pitfalls

- **`No module named duckdb`** — `router seed` needs duckdb; `pip install
  duckdb`. Not declared anywhere; see TR-045.
- **Hundreds of `ROUTER-MISS` stderr lines** — per-lane exclusion telemetry;
  `tier=None` means the lane has no model_tier rows (TR-043). Not an error;
  use `--quiet` and read `exclusions` in the JSON.
- **Two router surfaces disagree** — **FIXED (TR-056; re-verified 2026-09-20).**
  `status` / `validate` / `estimate` / `diff` / `metrics` / `server` / `web` now
  receive the same `ROUTING_*` / `ROUTER_STATE_DIR` exports that `spawn` gets, so
  one invocation reads one registry (`router status` and `router spawn` both
  resolve under `$TASK_ROUTER_HOME`). Keep checking `fallback_used` /
  `bootstrap` / `warnings` before trusting gates: with no seeded
  `registry.json` the resolver serves the committed `data/tables` sample and
  says so.
- **Exit codes ARE meaningful for the `router` wrapper** — **FIXED (TR-058;
  re-verified 2026-09-20):** `validate` → 1, unknown subcommand → 2, bad
  `circuit` flags → 2, bad `ledger end --outcome` → 2. Automation can trust
  `$?` (parsing the JSON payload still works and is more precise).
- **`quota` writes FLEET state, not the data home.** **Confirmed 2026-09-20:**
  with `TASK_ROUTER_HOME` set, `router quota set zai-glm "reason" <reset_at>`
  reported `state: ~/.hermes/model-router/quota-state.json` — a real gate on the
  live fleet, while the scratch home's `quota-state.json` has no
  `quota_exhausted` key at all. Deliberate (TR-060: the fleet spawn path reads
  the script default), so pass `--state-file <path>` when you must gate inside a
  scratch sandbox. Same class: `router probe` / `probefix` / `plan-sweep` read
  and write fleet locations.
- **`circuit record-failure` takes POSITIONALS.** The invocation printed in
  `docs/soft-gate-integration.md` (`--provider/--model/--reason`) exits 2.
  Correct: `router circuit record-failure <provider> <model> "<reason>" --class
  overload|quota_window|api_down|out_of_credit` (TR-084).
- **The proxy ladder does NOT advance on a successful call** — **measured
  2026-09-20 (TR-081):** a request with `x-router-max-hops: 2` returned a
  `_router.ladder` with a SINGLE entry at `hop 4` (the served pair) while the
  chain's hop 1 was never attempted, and the ladder still reads as a complete
  walk. Compare `served_by` against the chain; never treat `ladder` as the list
  of attempts.
- **The classifier key name in the docs does not exist in the fleet env.**
  `docs/integration.md` says `ROUTER_CLASSIFIER_KEY_ENV=ZAI_GLM_API_KEY`; the
  fleet `~/.hermes/.env` has `ZAI_API_KEY` / `ZAI_DEFAULT_API_KEY`. Wrong name =
  silent `complexity_source: "default"` (visible in `degrade_reason`, so check it).
- **"Seed then validate is green" is not true on a fresh install** —
  **reproduced 2026-09-20 on two boxes** (control host Python 3.11, fresh Debian
  13 / Python 3.13.5): immediately after `router seed`, `router validate` exits 1
  with `[FAIL] freshness: stale registry (warning-level): fallback_lanes.jsonl is
  0s newer than registry.json`. Second re-run in a row is green. Do not treat
  that single FAIL as a broken install (TR-082).
- **Bare profile ids dead-end in `spawn`/`/resolve`.** **FIXED (TR-059;
  re-verified 2026-09-20):** `router spawn P1_CODING --format json` now resolves
  that profile and reports `resolved_as: "profile"` with
  `hint: "use --profile P1_CODING"`.
- **`ledger end --outcome` vocab is `success|failure|error`** — `ok` is
  rejected (argparse tells you immediately; no need to guess twice).
- **Scratch seeds stay out of the live DuckBrain mirror** — the `router` CLI
  exports `ROUTING_NS` under the data home for the seed subprocess, and
  `router_maintain.py` setdefaults its seed child the same way (setdefault
  semantics: an explicit `ROUTING_NS` wins; TR-045). The exported namespace
  must already contain the mirrored `tables/` files; on a fresh clone with no
  namespace mirror, `router seed` currently fails with `No such file or
  directory: <data-home>/ns/routing/tables/providers.jsonl` before creating
  `registry.json` (dogfood HEAD 46c7308, 2026-10-29). Until fixed, use the
  repository's `data/tables` as the seed source without pointing `ROUTING_NS`
  at an empty directory, and do not treat fallback `status` as a seeded
  registry. Only direct
  `scripts/router_seed.py` runs need care: with `ROUTING_NS` unset they
  resolve under the data home's scratch ns, never the fleet mirror (TR-048)
  — set `ROUTING_NS` explicitly to place them elsewhere.
- **`quota-state.json` bootstrapped all-OPEN is sample policy** — first-run
  bootstrap writes every provider `open`; gate for real before trusting
  gates.
- **Profile version pinning DOES NOT EXIST — retagging shadows the old id.**
  **Measured 2026-09-25 (TR-131):** with `P3_DOCS` (v1) and `P3_DOCS_V2`
  (v2, both `tag: P3_DOCS`) seeded, `--profile P3_DOCS` resolves to V2 (tag
  first), `--profile P3_DOCS:1` / `@1` → `PROFILE_NOT_FOUND`, and the v1
  row's exact id is unreachable. The README's "pinned old versions still
  resolve by version" is a false promise. Safe pattern: unique tag per
  version (`P3_DOCS_V1`, `P3_DOCS_V2`), callers reference explicit tags —
  never let two rows share a tag while you need both reachable.
- **A provider_mappings rule is a report, not routing.** **Measured
  2026-09-25 (TR-132):** a models lane under external provider `eu-openai`
  + a literal `eu-openai -> <canonical>` rule seeds with a clean
  reconciliation line, but the registry row KEEPS the external id and the
  lane appears in zero chains. A renamed lane routes only if a real
  `providers.jsonl` row also carries the external id. The seed docstring's
  "keeps resolving to its canonical registry provider" describes the report,
  not the resolver.
- **Never hand-edit `data/tables/*.jsonl`** — generated files; edits are
  clobbered by the next seed. Rebuild via `router seed` and commit.
- **Fail-open means silent degradation** — always check `fallback_used` and
  `warnings` before believing a chain reflects current policy.

## Verification

```bash
router validate            # expect: all [ok], exit 0
router spawn my-project --format json --quiet | python3 -c \
  'import json,sys; d=json.load(sys.stdin); print(d["head"])'
```

A healthy resolve: exit 0, non-empty `chain`, `fallback_used: false` after a
seed, and `source: registry.json`.

## Verify what code is SERVING, not what is on disk (run 31, 2026-10-01)

Before trusting any live behavior of the API/MCP/health plane, curl
`http://127.0.0.1:9092/health` and check `code.stale` and
`loaded_commit` against `git rev-parse HEAD`. The server reports this
honestly (TR-141) but nothing restarts it — a stale serving instance
silently misses fixes that are already in the repo (seen: 23 commits,
TR-194 fix absent from the process).

For the CLI/runtime scripts the live installs are SYMLINKS into the repo
(so always current), but six files are BYTE COPIES under `~/.hermes/scripts/`
(see sync_runtime.sh) and can drift both directions — byte-compare before
blaming "repo fixed, live broken" or vice versa.

## Bus ingress (TR-236) — the inbound door

`scripts/router_ingress.py` has four verbs: `endpoints` (validate
declarations), `translate` (preview one message, no forward), `forward`
(one message, no bus), `poll`/`serve` (bus doors). Endpoints are DATA in
`data/endpoints.jsonl` — a new target needs no code. The refusal ladder is
the product: unknown endpoint, auth-unresolved, transport-error, and
endpoint-http-NNN are all NAMED in the ledger row with `null_reasons`
explaining every NULL. Use `translate` first when debugging a profile or
endpoint; it shows `model_reason` honestly.

Pitfalls (run 33): a resolver error (profile not in registry) does NOT
refuse — forward still fires the HTTP call with no model field and the
target may 400; the real cause is only in `null_reasons.model_chosen`
(TR-323). And `forward` exits 1 on a resolver-error failure but 0 on every
other ledgered failure — check the ledger row, not the exit code, to judge
outcome (fix pending, see row).

## Board task intake (TR-298)

`scripts/board_task_intake.py --board <tasks.jsonl> --state-dir <dir>
[--once]` resolves each NEW pending id exactly once (claim-before-spawn
seen state; a replay or daemon restart re-resolves nothing — a dangling
claim is recovered with an explicit error row, verified). Malformed board
lines are skipped non-fatally.

Pitfalls (runs 32-33): (1) isolate BOTH planes — TASK_ROUTER_HOME redirects
the registry but the spawn subprocess reads its gate plane from
ROUTER_STATE_DIR default ~/.hermes/model-router (TR-319); (2) a fresh box
without scorer credentials (ROUTER_CLASSIFIER_BASE_URL / OR_JEV) resolves
NOTHING: spawn answers NO_INPUT with an empty stderr and the intake ledger
error names neither cause (TR-322). On the control host both scorers exist,
which is why the daemon looks healthy there. Test intake on a scratch board
file, never the live one.

## Quota plane + UI doors (run 34)

- The L2/L3 quota plane is CLI-complete even with an empty limit config:
  `router quota accounting|pacing|burn --limits <json>` over a synthesized
  outcomes ledger behaves exactly as docs/quota-layers-spec.md promises
  (explicit refusals, NULL-with-reason, never a fake remainder). The limit
  config is a simple `{"providers": {<id>: {"window", "limit_usd"}}}` JSON.
- **Two UI doors are NOT the same surface.** `router server` (:9092) serves
  `/ui` (the Data Command Center) AND all `/api/ui/*` routes including
  `/api/ui/quota` (TR-212). `router web` (:9093) serves the settings +
  preview page and only `/api/ui/{ledger,series,flow,board}` — its
  `/api/ui/quota` is 404 and it has no quota panel (TR-324). For anything
  quota-related, drive :9092, not :9093.
- **TR-277 cache from the outside:** a table edit under a running server
  shows up on the next read (stat-poll fallback within ~1s even without
  inotify); `/health` `data_cache.reloads/reload_errors/served_stale` is
  the trust signal. `ROUTER_CACHE=0` must not change resolve results —
  if a chain differs with the kill switch set, that is a cache bug, not
  a gate change.


## Quality numbers (run 36) — two verbs, two scopes, one artifact

The project publishes quality in a machine-readable artifact; know which number you are reading.

- **The artifact (TR-281, single writer):** `python3 scripts/quality_artifact.py [--output PATH]`
  → `data/state/quality-artifact.json`, `schema_version 1`, one entry per metric with
  value/unit/stage/target/priority/blocking/definition_cmd/breakdown. An unmeasurable metric is
  `value: null` **plus a reason string** — never 0. Exits non-zero only when the artifact cannot
  be produced (e.g. unwritable output path); a low value never blocks.
- **The ladder verb (TR-267):** `python3 scripts/quality_score.py --json [--metric M]` — the
  ladder's own `definition_cmd`, from `data/tables/quality_ladder.jsonl`; prints stage +
  next_target, exits 3 with `METRIC-UNMEASURABLE` for a metric with no runner.
- **They disagree today, by design of their scopes.** `type_hint_pct` is 52.2556 in the artifact
  (`type_hint_score.py`: `scripts/` + every top-level package dir, 1596 functions) and 52.47 from
  the ladder verb (returns only, `scripts/` only). Neither is wrong; read the ladder verb when you
  care about a stage/target, quote the artifact when you care about the published file — and
  before wiring any new consumer, check `TR-1000976681059242`.
- **There are no consumers yet.** A tracked-file grep finds no gitreins guard, board script, UI
  route, CI step or Makefile target that reads the artifact (`TR-1000976681059241`). If you are
  the agent asked to "make the numbers visible", that row is the wiring job; nothing regenerates
  the artifact on a schedule either, so state what refreshes it.
- Cost: ~0.5s warm (full AST scan), ~1s cold on a fresh box. Needs no duckdb; it is stdlib-only.

## Dogfood 2026-10-26 additions

- Fresh isolated install: `uv venv`, `uv pip install -e .`, `uv pip install duckdb`, then `router seed`; verify `router validate` rc=0 and resolve JSON has `source=registry.json` and `fallback_used=false`.
- The package entry point is `router`, not `toolsd`; a generic harness that checks only `toolsd` can falsely report install failure.
- For isolated CLI runs export HOME, TASK_ROUTER_HOME, ROUTER_STATE_DIR, and ROUTING_DATA_DIR deliberately. Unknown-project resolution is fail-open: JSON error plus rc=0.
- For API evidence start `router server --mode read-only --host 127.0.0.1 --port <port>` and compare `/health` loaded commit with checkout HEAD; the shared default server may be stale.

## Dogfood run 40 (2026-10-29)

Use an isolated HOME together with TASK_ROUTER_HOME and ROUTER_STATE_DIR, then run `router seed` before trusting status or spawn. On task-router HEAD 46c7308, the local path was verified with `router validate` (14/14 checks), `router spawn --profile P0_FORE --format json --quiet` (50-hop chain), and the raw-level request `--profile-req 'reasoning=5 debug=3 min_context=100000'` (93-hop chain). Unknown-project resolution remains fail-open: rc=0 plus a JSON `error` and no head.

For API use, start `router server --mode read-only --host 127.0.0.1 --port <scratch-port>` and verify `/health`, `/openapi.json`, `/profiles`, and `/resolve`. Compare `/health`'s `code.loaded_commit` with the checkout HEAD; the scratch run reported equal commits and `stale=false`. A read-only execution-decision POST is expected to return HTTP 403.

The generic `bunker-qa.sh` install leg must be run against the primary git checkout, not a detached worktree that the helper rejects as non-repository. A completed package install does not prove the whole battery: inspect per-cell evidence and the agent logs. If the battery is truncated before the full suite/chaos cells, classify it incomplete even when the fresh-install cell says rc=0. Teardown is not proven by destroy output alone: retry after stopping owned operator processes, then require `bunker info <agent>` to return `not_found`.

### Dogfood run 44 (2026-11-12)

At `af84c2e6`, a fresh isolated clone installed with `pip install -e .` and `pip install duckdb`, then `router seed --allow-unsatisfiable` completed in 12.80s and `router validate --json` returned `valid=true`. Effort-aware CLI resolves returned the requested `reasoning_effort` for `low`, `high`, and `max`, with `source=registry.json` and `fallback_used=false`. An unknown `--effort bogus` is fail-open: exit 0, a stderr warning says the value was ignored, and the result is effort-absent; callers that need strict input rejection must validate before invoking the router. The prescribed bunker leg was not run because bunker 0.3.0 had no configured server; see board row `TR-1000976681059256` and `docs/dogfood/2026-11-12-run44-diagnostics.md`. Warm `router spawn --effort high` measured 62.4ms ± 2.6ms (n=6) after a 0.06s cold process; no PERF row was warranted.

## Dogfood run 42 (2026-11-09)

**Run the CLI from the repo root, or pin `TASK_ROUTER_REPO`.** `task_router/cli.py:147-181`
resolves the repo root from cwd ancestors first, taking the first directory that contains
`scripts/router_spawn.py`. The canonical install dir `~/.hermes` has exactly that shape, so a
`router` invocation from `~/.hermes/scripts` silently points at `~/.hermes/data/tables` (absent)
instead of the checkout. Symptoms are quiet, not loud: `router gaps` prints
`0 of 0 active models — no gaps` and exits 0 there, while the same binary from any other cwd
reports the real `790 of 790` with gap lines. Until `QA-TASKROUTER-22` lands, treat a
`0 of 0` gaps census as "wrong directory", never as "clean registry": run from the repo root or
export `TASK_ROUTER_REPO=/home/kara/task-router` and re-check the count.

**Receipt verification fails closed — judge it by exit status, not by the printed JSON.**
`router decide --verify receipt.json --expect-parent-run <id> --expect-step <id>` returns rc 0
with `signature_ok: true` for an untampered receipt, and **rc 1** with `signature_ok: false` when
any signed field is edited (e.g. `head.model`), and rc 1 for a mismatched `--expect-parent-run`.
Piping the verify into `jq` masks rc, which is how a tampered receipt can look like a pass in a
sweep — capture `$?` before any pipe.

**A refused seed now leaves nothing behind.** `router seed` on unsatisfiable ratings exits 1 with
`Seeding REFUSED` and writes no `registry.json` (verify with an empty `TASK_ROUTER_HOME`); the
flagless refusal itself is still open as `TR-1000976681059246`, so a quick start needs
`router seed --allow-unsatisfiable` (registry.json ≈ 6.99 MB) before `validate`/`spawn` mean
anything.

**Edit mode really requires the key.** `router server --mode edit` answers
`401 {"receipt_id":null,"error":"unauthorized"}` without `X-API-Key` and `200` with
`ROUTER_EDIT_API_KEY`; the key does not leak across sequential keyed/unkeyed requests.
Read-only mode needs no key for GETs and answers `POST /api/v1/execution-decision` fine on
loopback.

**Harvest the install leg over SSH when `bunker-qa.sh collect` aborts.** A live agent can be
unreachable to `collect` (`ssh probe returned no state`) while
`ssh -i ~/.config/bunker/keys/<agent> bunker-<agent>@<ip>` works; the cell evidence and logs are
in `~/qa-evidence.jsonl` and `~/qa-logs-*/` on the agent. On a clean Python 3.12.3 box the suite
is `1 failed, 856 passed, 10 skipped in ~732 s`, the failure being
`test_peer_is_loopback_fails_closed`.

### Dogfood run 45 (2026-11-12) — the seed decides what CI sees

**Never trust a local green run of `test_golden_fixed_point_heads` at this repo's HEAD.** At
`65fab925` the fore and agentic golden tests fail in CI and pass locally. The difference is the seed:
CI runs `ROUTING_ALLOW_UNSATISFIABLE=1 python3 -m scripts.router_seed` (`ci.yml:110-113`) before the
suite, and that step **appends measured rows to the tracked `data/tables/model_tier.jsonl`**
(844,422 → 863,968 bytes; all other tables byte-identical). Reproduce CI exactly:

```
git archive HEAD | tar -x -C /tmp/h && cd /tmp/h
ROUTING_ALLOW_UNSATISFIABLE=1 python3 -m scripts.router_seed
pytest -q tests/test_regression.py -k golden_fixed_point_heads
```

Plain `router_seed` (no flag) refuses on the `math` domain — `ollama-cloud/qwen3.5:397b` is disabled
and unpriced (`SATISFIABILITY FAIL`). That refusal is `TR-384`, not a broken checkout.

**Judge `boardctl validate` by the error COUNT, not by pass/fail.** On pristine `origin/main` it
already reports `FAIL (458 error(s), 603 warning(s))` — `events.jsonl` id descents left by merges —
and `.githooks/pre-commit` runs it in `warn` mode. Record `458 → 458` as a clean append; a bare
"validate failed" tells you nothing.

**Keep profile ids out of task titles.** A title containing `P0_FORE` / `P2_AGENTIC` trips the
priority-token warning (it matches the `P0`/`P2` prefix), so a clean row starts producing lint noise
the moment it is filed. Put profile ids in `detail` instead.

**Perf baseline for the headline operations** (16 cores, loadavg 6.6): cold `router spawn` 0.25–0.26 s
at ~74 MB RSS; warm served `GET /resolve` 0.273–0.302 s; warm `router validate --json` 0.02–0.03 s at
~17 MB RSS. Anything far above those numbers on a similar box is worth a profile; the quarter-second
`/resolve` is not.

## Dogfood run 46 (2026-11-15) — the decision seam is a write, and the seed is not the writer

Two things a consumer needs that cost a run to learn:

1. **`POST /api/v1/execution-decision` is a write.** On a read-only instance (`--mode read-only`,
   which is how the fleet runs it) it answers **403 `read-only mode` before any routing happens** —
   the decision seam appends an issuance record, so it needs `--mode edit` plus the edit key
   (`router_server.py:1109`, allow-list `1374-1377`). Only `/api/v1/execution-decision/verify`
   answers read-only, and it will return `ok=false` when the instance has no receipt key or when the
   receipt carries no binding expectation. Do not read `router_decision.py:30` ("read-only mode OK")
   as a statement about the decision POST — it is wrong there (`TR-1000976681059260`).
   If you need a decision without editing the instance, run the CLI in the same tree: `router decide
   --request req.json --format json`.
2. **A fresh checkout seeds cleanly; the refusal is safe.** `router seed` without a flag exits 1 on
   the `math` domain (`TR-384`) and writes **nothing** — no `registry.json`, no table mutation. With
   `--allow-unsatisfiable` it writes `registry.json` (~8 MB) and leaves all 32 tracked
   `data/tables/*.jsonl` byte-identical (`TR-1000976681059261`). If you see a seeded tree whose
   `model_tier.jsonl` or `category_levels.jsonl` differs, the writer is something else — bisect it,
   do not patch the seed.

Reading a receipt: mint with `router decide --init-receipt-key` once per state dir; verify with the
binding you expect (`--expect-parent-run/--expect-step/--expect-generation`) — a bare `--verify`
cannot prove the receipt belongs to your run. `POST /decide` does not exist; the 404 names the real
surface and `/openapi.json` is the contract of record.

Cost, measured (16 cores, loadavg 3.6): `router spawn` 198 ms warm / 190 ms cold / 49.8 MB RSS;
served `/resolve` ~300 ms per call; `/health` 125–190 ms. Nothing here is slow enough to feel.

## Dogfood run 48 (2026-11-27) — seeded CLI and cost summary

At commit `91888bc89ce3fd7e8d4fef4e3989c95c37aade1d`, a fresh archive consumer installed with `pip install -e .`; seed requires DuckDB. With isolated `TASK_ROUTER_HOME` and `ROUTER_STATE_DIR`, `router seed` completed in 55.55s and `router validate --json` returned `valid=true` with no issues. Seeded `router spawn --profile P1_CODING --format json` returned a 21-hop chain in 0.53–0.64s warm.

`router estimate P1_CODING --tokens-in 1000 --tokens-out 500 --format text` returned a correct `$0.0352` chain total, but the human summary showed only `payg 2 · subscription 18` while the JSON carried `unknown_billing_hops=1` for the 21-hop chain. The calculation is complete; the human summary is not reconcilable without inspecting JSON. This is tracked as `TR-1000976681059-1`.

The detached install battery was launched with `bunker-qa.sh` on `bunker-las-03`, agent `9e2371cf`. At close, collection was still running with fresh-install OK and later cells unverified. Do not interpret a running battery as a full pass or relaunch it; collect the same evidence path on the next fire.

**Know which tree you are grading.** `_resolve_repo_root()` (task_router/cli.py:165-178)
walk-up accepts ANY ancestor tree owning `scripts/router_spawn.py` — and `~/.hermes`
ships one (an agent-maintained mirror). Run the installed `router` from any cwd under
`~/.hermes` and you dispatch the MIRROR's scripts, not the checkout's: the mirror has
drifted (missing `lifecycle_gate.py` at tip 3231e966), so `router validate` there dies
`router: dispatch failed: No module named 'lifecycle_gate'` rc 1 while the same CLI from
`/home/kara` works (14/14). Fleet cron cwd IS `~/.hermes`. When in doubt:
`TASK_ROUTER_REPO=<checkout>` (outranks the walk-up) — row TR-1000976681059308.

**The outcomes store is a per-invocation tax (row PERF-2).** `router_store_sync`
(TR-116) imports the live outcome store into `<repo>/data/state/outcomes.jsonl` on
spawn entry — on a fleet box that is 232 MB–535 MB — and every CLI `spawn`/`estimate`
then re-parses the whole file per process (`router_outcomes.py:849`, called from
`router_spawn.py:2516` quota headroom + `:1851` outcome stats): warm spawn 5.4–6.95 s
at 461,863 rows vs **0.29–0.39 s** with `ROUTING_OUTCOMES_FILE` pointed at an empty
file, or 0.3 s on a fresh clone before the first sync. The TR-277 data cache covers
`data/tables` only. For honest numbers: measure both arms (`ROUTING_OUTCOMES_FILE` is
the control), and do not read a plain wall-clock as "router is slow — check what it
is parsing". The live :9092/:9093 server loads in-process (TR-366) and does NOT pay
the per-call parse; the CLI school does.

**First-run bootstrap quirk (row TR-1000976681059309):** the bootstrap
`quota-state.json` sample does not enumerate every registry provider (misses
`deepseek-duckbrain-sync` at this tip), so hop 2 of a fresh install's chain is excluded
`policy-gate-missing-row: provider not listed in quota-state.json` — named honestly in
`exclusions`/`gate_reasons`, but it is gate-out-by-omission; the note claiming "all
providers OPEN" is the tell that the sample is lying by omission.

**Seed is clean at this tip (95896e60):** SAT-satisfiable trees pass; a refused seed
writes nothing. Still budget ~80 s for `router seed` — it derives all 34 tables.

## Dogfood run 49 (2026-11-30) — clean-HEAD vs the checkout, and the POST-only API tails

**Grade the clean committed tree, not the shared checkout.** The 2026-11-30 xkiro
drop lives only as uncommitted `data/tables/*` edits, so a `git archive HEAD` clone
still seeds and resolves `P1_CODING` with `xkiro/openai/gpt-6-luna` at hop 1
(TR-1000976681059311). Run the fresh consumer outside the working tree whenever a
data change is in flight; otherwise you measure a retire-and-rank that the public
tree does not have yet. The first after-seed launch was 3.003 s and the six
following launches were 0.243–0.296 s (fresh install, no outcome store yet, 16
cores, loadavg 14.81).

**The API tails are write-routed even in the read-only build.**
`/api/ui/registry/edit` and `/listings/{provider,model,profile}` 404 on plain GET;
they are the documented POST/edit-key writes. `/api/ui/flow` requires
`id=<session_id>` and answers the refusal rather than inventing one. `/resolve`
still answers at ~0.37 s warm with the same chain the CLI prints. The fresh-install
battery's tests cell keeps failing on the pre-existing `QA-TASKROUTER-14`
IPv4-mapped-loopback premise (`::ffff:127.0.0.1` on CPython 3.12), so a battery red
there is not a new product red.

## Circuit-breaker loop — the right way (run 49 fire 5, verified live)

The breaker is a per-(provider, model) file at `$ROUTER_STATE_DIR/circuit-state.json`
(`task_router/paths.py:64`); every `router` process reads it, so a record made by one
CLI invocation gates the next one. The documented loop works end to end and the
exclusion is self-explaining — this is the sequence to copy:

```bash
router circuit status --json                     # baseline: pairs [], class_counts {}
router circuit record-failure xkiro openai/gpt-6-luna "why" --class overload
#   -> OPEN ... 1 consecutive failures, cooldown 1800s, open until <ts>
router circuit status --json                      # pair state OPEN + open_until + class
router spawn --profile P1_CODING --format json    # hop 1 now drops it:
#   exclusions[0] = {hop:1, provider:xkiro, model:openai/gpt-6-luna,
#                    codes:["circuit-open"], why:["circuit OPEN until ..."]}
#   gate_reasons names the same pair; head falls to the next hop, hops 22 -> 21
router circuit record-success xkiro openai/gpt-6-luna   # CLOSED ... (N failures)
router spawn --profile P1_CODING --format json    # head restored, hops back to 22
router circuit clear --all                        # "cleared all circuits"
```

Each verb is cheap (0.13–0.51 s). Read `exclusions[].codes` and `gate_reasons` instead
of guessing why a chain lost its head — `circuit-open` is the tell.

**Pitfall: the record verbs do not validate the pair (TR-1000976681059313).**
`router circuit record-failure nosuch-provider nosuch-model x --class api_down` exits
**0** and stores a phantom breaker that `circuit status` then renders as a real line
(it is also counted in the "1/2 pairs failing" provider-majority arithmetic). A typo,
or a provider renamed by a retirement drop, silently records a circuit that can never
gate anything. Check the pair against the registry (`jq 'select(.provider=="X" and
.model=="Y")' data/tables/models.jsonl` on the seeded tree) before recording, and
`router circuit clear --all` after a probe run so the next measurement starts clean.

**Seed cost is the derivation, not process start (PERF-3).** On a fresh consumer the
first `router seed --allow-unsatisfiable` is 93.7–96.8 s wall (45.6 s user + 5.0 s sys
at loadavg 48/16c, ~225 MB RSS); the second run is 0.79 s (`SEED CACHE HIT ...`).
Budget ~95 s for any seed that actually derives, and never treat a 0.8 s seed as a
timing baseline — it is the cache, and the shipped manifest rarely matches a fresh
consumer's derivation fingerprint (TR-1000976681059312).

## `router decide` — one real decision, end to end (run 49 fire 6, verified live)

Bootstrap the state dir once with `router decide --init-receipt-key`: it creates a
32-byte `decision-receipt.key` at mode `0600` and a second call is idempotent (same
mtime). Never copy, print or commit the key; every state dir that issues receipts
needs its own.

```bash
# request.json is the CLOSED v1 shape: parent_run_id, step_id, generation,
# brief_digest (64 hex), required_levels, required_context_limit, budgets, requester
router decide --request request.json --now 2026-12-01T00:45:30Z --format json > receipt.json
router decide --verify receipt.json \
  --expect-parent-run dogfood-fire6-run-20261201 \
  --expect-step step-1 --expect-generation 0 --format json
```

What the live run proved: an eligible decision returns the ordered chain with its
head and exclusions (75 candidates, head `xkiro/openai/gpt-6-luna` at hop 4) and
appends exactly one row to `$ROUTER_STATE_DIR/decision-receipts/<YYYYMM>.jsonl`.
Re-issuing the SAME request at the SAME injected clock is byte-identical and adds no
second row, so a retry is safe. Verify is rc 0 / `ok=true` only when the receipt is
genuine AND the expected parent/step/generation match; a tampered head returns rc 1
with `DIGEST_MISMATCH` + `RECEIPT_SIGNATURE_INVALID` + `HEAD_MISMATCH`, and a wrong
parent returns rc 1 with `RECEIPT_IDENTITY_MISMATCH` while `signature_ok` stays true
— identity and integrity are separate verdicts. The request is closed: one unknown
field is rc 2 `INVALID_REQUEST`, and an unknown `previous_route_digest` is rc 1
`PREVIOUS_ROUTE_UNKNOWN`; neither writes a ledger row.

**Expect the no-key refusal to be slow (PERF-4).** Before `--init-receipt-key`, a
valid decision exits 1 `RECEIPT_KEY_UNAVAILABLE` and writes nothing, but it resolves
the full chain before checking the key: 1.02–1.11 s warm and 5.47 s on the first cold
call, against ~0.10–0.12 s for request refusals that short-circuit. That wait is the
known order defect, not a hang; do not retry it in a loop. A bootstrapped decision is
~1 s warm and verify ~0.11 s.


## Classified proxy (TR-067) — drive it like a lane (run 50, verified live 2026-12-01)

Scratch-instance recipe (never bind :9092/:9093/:9391 — check `ss -tln`; 9391 carries a live fleet listener):

```bash
TASK_ROUTER_HOME=$SCRATCH/home ROUTER_STATE_DIR=$SCRATCH/state \
ROUTING_REGISTRY=$SCRATCH/home/registry.json \
ROUTER_PROXY_AUTH=passthrough ROUTER_PROXY_UPSTREAM=http://127.0.0.1:8642 \
ROUTER_CLASSIFIER_BASE_URL=http://127.0.0.1:8642/v1 \
ROUTER_CLASSIFIER_MODEL=$(_pick_from_models_list) ROUTER_CLASSIFIER_KEY_ENV=API_SERVER_KEY \
scripts/router_server.py --mode read-only --host 127.0.0.1 --port 19491
```

POST /v1/chat/completions with `model: "router"`. Live-verified on 643e742a: `x-router-scorer: jev` rates off-box in ~1-3 s (`complexity_source: jev`, 45.7 s vs 42.5 s direct); `ROUTER_EMPTY_MATRIX_PROFILE=P7_MOCK` applies visibly (`requirements.profile` names it) when rating fails; `x-router-max-hops: 1` bounds the ladder; invalid passthrough credentials return the upstream's 401 verbatim in ~2 s. Debug from `_router` FIRST: `gate_reasons`/`skipped_hops` say why each lane lost, `degrade_reason`+`degraded_wall_s` size an unrated call, `served_by.tokens_in` exposes upstream context injection (47k tokens measured on the agent-class gateway — read it before trusting `cost_usd`). Do NOT use the `classifier` scorer against a slow/agent-class upstream on the documented defaults: boot self-check (hard 10 s) warns every start and each call burns the 60+60 s lane budgets then serves default (PERF-5); set `ROUTER_CLASSIFIER_TIMEOUT_S` or use jev. Gates read persisted state — breaker/outcome state from earlier probes reroutes later calls (hop 1 → hop 14 without config change); that is correct behavior, not flakiness.

## Provider archive is NOT transitive (run 50 fire 3, 2026-12-01)

The resolver gates each MODEL row's `archive`/`valid_to`/`disabled`, not the provider row
(`scripts/router_seed.py:2260`, `scripts/router_spawn.py:3588-3600`). A provider can say it is
dead while premium children still rank. Before trusting a seeded ladder, audit the pair:

```bash
jq -r 'select(.id=="xkiro-2") | {archive,valid_to,plan}' data/tables/providers.jsonl
TODAY=$(date -u +%F)
jq --arg today "$TODAY" -r 'select(.provider=="xkiro-2"
              and (.archive//false)==false
              and .disabled!=true
              and (.valid_to==null or .valid_to>$today)) | .model' \
  data/tables/models.jsonl
```

The second command must print nothing for a dead provider. On the 2026-12-01 head it printed
four xkiro-2 premium lanes (gpt-6.2-astra, gpt-6.2-sol, glm-5.3-flashx, glm-5.3-flashx-legal)
and `router spawn P0_FORE` ranked three at hops 5/7/14; tracked as `TR-1000976681059315`.
Do not assume a provider's `archive=true` protects you — retire the child rows too, or add a
lifecycle join/lint before calling the chain trustworthy.

## Ask loop (AUG-SURGERY-1) — offline heuristic and its caches (run 50 delivery 6, verified live 2026-12-01)

The CHD surgery loop's "how hard is this?" generator is selected by config. There is no
`router ask` subcommand yet — invoke the module directly; `scripts/router_jev.py` is the
single-JSON classifier entry point.

```bash
# deterministic, no key, no network
ROUTER_ASK_GENERATOR=heuristic \
  python scripts/router_ask.py --text 'Implement the supervisor gate, add tests, debug the regression.'

# same scorer through the JEV entry point; ROUTER_ASK_CONFIG is honored here too
ROUTER_ASK_CONFIG=/tmp/ask.json ROUTER_ASK_STATE_DIR=/tmp/ask-state \
  python scripts/router_jev.py --text 'Implement the supervisor gate, add tests, debug the regression.'
```

Measured on the fresh consumer at `71608737`: `router_ask.py` 0.46 s cold / 0.23 s warm,
`router_jev.py` 0.13 s; both emit `scorer: heuristic`, `model: ask-heuristic-v1`, the
24-category matrix, `score: 1.1667`, `band: mid`, `cost: null`. An unknown
`ROUTER_ASK_GENERATOR` exits 1 with `ValueError` and names `jev, heuristic` — a typo never
falls back silently to a paid JEV call.

Caches live under `ROUTER_ASK_STATE_DIR` (fallback `ROUTER_STATE_DIR`, then
`~/.hermes/model-router/ask`). A decision write invalidates candidates by content hash; a new
process still hits disk. A recall cache pays one embedding round-trip per
`(query, corpus_version)` inside the TTL. A two-process consumer verified both: the first ask
was `cached:false`, the second `cached:true`, and the post-write ask `cached:false`; recall
round-trips were `[1, 0]` for one query/version and `1` for a new corpus version.

**Known bug (run 51, verified live 2026-12-01):** `recall_ttl_s` in `ROUTER_ASK_CONFIG` is
parsed but **not applied by `recall()`**. A configured 1-second TTL still served a
30-second-old entry; the effective TTL was the 900-second default
(`scripts/router_ask.py:586` constructs `RecallCache(ttl_s=None)` without calling
`load_config`). Until `TASKROUTER-DOGFOOD-1` lands, construct the cache explicitly when a
short TTL matters:

```python
cache = router_ask.RecallCache(root=ask_root, ttl_s=60)  # explicit value IS honored
router_ask.recall(text, provider, corpus_version=v, cache=cache)
```

Pitfalls:
- `router_ask.py --text` prints the config object AND the score object to stdout — it is not a
  single JSON document. Use `router_jev.py` for machine output, or `jq -s '.[-1]'`.
- The heuristic is an estimate, not a model read (`cost:null`). Use JEV when the decision
  needs a model; use the heuristic when the loop must keep working without a key or network.
