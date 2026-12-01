# Dogfood integration report — run 50 (2026-12-01): using the classified proxy (TR-067) as a real lane

Tested commit: `643e742a990074d6e0d466801b6f7a2e5caaf5c2` (== origin/main). Tick: `task-router-dogfood-2026-12-01-03-03-09`.

## The setup that works (scratch-isolated, zero live-state writes)

```bash
SCRATCH=/home/kara/.hermes/cache/scratch/dogfood-run50
git archive HEAD | tar -x -C "$SCRATCH/consumer"        # grade the COMMITTED tree
cd "$SCRATCH/consumer"
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e . duckdb
export TASK_ROUTER_HOME="$SCRATCH/home"      # registry, circuit, ledger, metrics
export ROUTER_STATE_DIR="$SCRATCH/state"     # the gate file TASK_ROUTER_HOME does NOT redirect
export ROUTING_REGISTRY="$SCRATCH/home/registry.json"
"$SCRATCH/consumer/.venv/bin/router" seed    # rc 0, 2,273 rows / 672 active / 30 providers
```

`router status` on the fresh consumer reports `fallback_used=false` — the seeded registry is the live source, not the sample-table fallback.

## Driving the proxy the way a lane would

Start a scratch proxy instance on an ephemeral port (defaults :9092/:9093 and documented :9391 may be owned by the fleet — check `ss -tln` first; `9391` was a live `task-router/1.0` listener during this run):

```bash
export ROUTER_PROXY_AUTH=passthrough
export ROUTER_PROXY_UPSTREAM=http://127.0.0.1:8642
export ROUTER_CLASSIFIER_BASE_URL=http://127.0.0.1:8642/v1
export ROUTER_CLASSIFIER_MODEL=<an id from GET $UPSTREAM/v1/models>
export ROUTER_CLASSIFIER_KEY_ENV=API_SERVER_KEY
scripts/router_server.py --mode read-only --host 127.0.0.1 --port 19491
```

Then `POST /v1/chat/completions` with `model: "router"` and per-request headers. What the four documented knobs actually did on 2026-12-01 (full payloads in `.coding-hermes/evidence/dogfood-20261201-run50/`):

| Arm | Header/env | Result |
|---|---|---|
| JEV scorer | `x-router-scorer: jev` | 200; `complexity_source: jev` (live JEV decisions rating); 45.7 s vs 42.5 s direct — JEV adds ~1-3 s |
| Empty-matrix degrade | `ROUTER_EMPTY_MATRIX_PROFILE=P7_MOCK` + dead classifier | 200; `requirements.profile: P7_MOCK` (override honored, visible), `complexity_source: default` |
| Ladder bound | `x-router-max-hops: 1` | 200; ladder of exactly 1 attempt |
| Caller credential | `Authorization: Bearer <invalid>` | 401 forwarded upstream verbatim in 2.1 s, `_router` block still attached |
| Classifier scorer | default | 200 but `complexity_source: default` after the classify times out BOTH lane budgets — see PERF-5 |

The response carries the full honesty payload under `_router`: `ladder` (per-hop provider/model/wire_id/outcome), `skipped_hops` + `gate_reasons` (exact reason per excluded lane), `requirements` (the matrix finally used, incl. the `profile_id`), `served_by` (wire id, tokens in/out, `cost_usd`, `price_basis`), `problems` (caller attribution), `degrade_reason`/`degraded_wall_s` on the unrated path.

## Two things a new user should know (found the hard way)

1. **Pick the scorer by upstream class.** `classifier` costs one upstream round trip per call, and needs an endpoint that answers inside its budgets. On an agent-class upstream (the Hermes gateway answers chat in ~30-60 s and serves one model id `Hermes Agent`) the classify never fits: boot self-check warns `starting anyway (transient)` every restart and every call burns the two 60 s lane budgets then serves the default profile. `jev` rates live off-box in ~1-3 s — use it when the upstream is not a plain model endpoint. Filed: PERF-5.
2. **The upstream's own economics are visible in `_router.served_by`.** Every served call on this pairing reported `tokens_in: 46996` regardless of prompt size (the upstream injects its context) — the `cost_usd` figure is honest about it (`price_basis: public split (in_per_m/out_per_m)`), but a recipe following the README verbatim produces that per-call bill. Read `served_by.tokens_in` before trusting a routing cost estimate. Filed: TR-1000976681059314.

## Verdict

The proxy contract is working software: honest metadata, working scorers, bounded ladder, gates that exclude with reasons and persist across restarts. The rough edge is the README recipe pairing (`classifier` + agent-class upstream) — usable, visible, but 60-120 s slower than it needs to be with zero classification benefit.

Evidence: `.coding-hermes/evidence/dogfood-20261201-run50/` (full payloads `a1/a2/b1-*.json`, digests, server logs, `proxy-results.json`). Board rows: `PERF-5`, `TR-1000976681059314`.
