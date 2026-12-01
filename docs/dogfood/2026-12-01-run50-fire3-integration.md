# Dogfood integration report — run 50 fire 3 (2026-12-01): fresh-head lifecycle consistency

Tested tip: `d10918531291e99ab2ef8ec89afe5a7522739ae7` (== `origin/main` at the time of the run; no product-code delta since run 50's tested `643e742a` after excluding `.coding-hermes/`, `docs/dogfood/` and `skills/`).

Tick label: `task-router-dogfood-2026-12-01-03-03-09` (third delivery). This report covers the third delivery only; it does not replace the proxy findings in `2026-12-01-run50-integration.md`.

## What a real user did

A fresh `git clone --no-local` was made outside the shared checkout (the checkout carries the owner's uncommitted xkiro data drop, which is not shipped behavior). The clone was installed with `uv venv --python 3.11` and `uv pip install -e . duckdb` (task-router 0.3.0, duckdb 2.0.1), then all state was isolated:

```bash
export TASK_ROUTER_HOME=$SCRATCH/state
export ROUTER_STATE_DIR=$SCRATCH/state
export ROUTING_REGISTRY=$SCRATCH/state/registry.json
$SCRATCH/venv/bin/router seed
```

The run then used the documented CLI the way a caller would: `status`, `validate`, `estimate`, `spawn P1_CODING`, `spawn P0_FORE`, `circuit status` and `diff`.

## What worked

- `router seed` exited 0 and produced a 10,570.0 KB registry with 2,273 model rows, 672 active, 654 priced and 30 providers. Cold derive measured **50.52 s** at host loadavg 32.8–45.1; the documented cache-warm path remained sub-second. This is the same mechanism as PERF-3, re-measured on a faster/less-loaded host; it is not a new finding.
- `router validate --json` returned `valid: true`, 14 checks and an empty `issues` list.
- `router spawn P1_CODING --format json` returned a 22-hop chain with `head = xkiro/openai/gpt-6-luna`, `gate = OPEN`, `fallback_used = false`; **1.48 s cold**. A 10-run warm hyperfine on the same scratch state averaged **433.9 ms ± 65.9 ms** (range 313.4–528.7 ms). This scratch state has an empty outcomes store, so the warm number does **not** re-measure PERF-2's 461k-row tax; PERF-2 remains owned by its own evidence.
- `router estimate P1_CODING --tokens-in 100000 --tokens-out 100000 --format json` returned 22 hops, chain cost $5.854998, head cost $0.06, and exposed the unknown-billing hop honestly (`subscription_hops: 19`, `payg_hops: 2`, `unknown_billing_hops: 1`).
- `router circuit status --json` returned the expected empty pair list with a clean shape.

## The finding: a dead provider still has four routable premium children

`data/tables/providers.jsonl` at the tested tip says:

```json
{"id":"xkiro-2","archive":true,"valid_to":"2026-11-16","plan":"DEAD 2026-11-16: plan coverage lapsed, wallet empty — every premium model 403s (\"requires real deposited balance\"); cheap non-premium models still 200. Owner confirmed the subscription is dead; lane kept as history, routing must not serve premium on it."}
```

Four child rows for that provider are still unretired (`archive=false`, `valid_to=null`, `disabled=null`):

| model | public price / M | appears in P0_FORE? |
|---|---:|---|
| `openai/gpt-6.2-astra` | $9.28 | hop 14 |
| `openai/gpt-6.2-sol` | $2.32 | yes (broader/custom ladders) |
| `z-ai/glm-5.3-flashx` | $0.4052 | hop 5 |
| `z-ai/glm-5.3-flashx-legal` | $0.4052 | hop 7 |

`router spawn --profile P0_FORE --format json` therefore returns **three xkiro-2 premium hops** at 5, 7 and 14. A user whose plan-class lanes fail can be routed to a carrier whose own row says premium calls 403. The resolver's eligibility test reads only the model row (`scripts/router_seed.py:2260`; `scripts/router_spawn.py:3588-3600`) and never consults the provider archive. The provider row was already dead on 2026-11-16; the 2026-11-30 uncommitted owner data drop retires all of them, but the committed tip still ships the old state.

This is not a duplicate of `TR-1000976681059311` (xkiro primary only) or the completed XK-404 residue row. Filed as **`TR-1000976681059315`**.

## Install leg — explicit, not inherited

The ephemeral bunker leg ran on `bunker-mvp` with agent `96af9a35` (2 CPU / 4 GB, TTL 4 h), bound to repository identity `task-router` from the `origin` remote. Fresh install completed: `Successfully installed duckdb-2.0.1 pyyaml-6.0.4 task-router-0.3.0`; toolchain bootstrap installed Go 1.27.4, Python 3.12 + pytest, gcc/g++, jq 1.8.2, node 22.15.0, buildx and compose.

The clean-machine test cell is **FAIL**, but it is the known `QA-TASKROUTER-14`:

```text
tests/test_metrics_endpoint.py:350: AssertionError:
assert _peer_is_loopback("::ffff:127.0.0.1") is False
1 failed, 942 passed, 10 skipped in 626.87s
```

That is the CPython 3.12 patch-level loopback classification already on the board, not a new install defect. The full battery also graded `ci-pass FAIL` (same native failure plus an `act` timeout at 1800 s) and `ci-act UNVERIFIED` — both owned by `QA-TASKROUTER-20-R2` (3150 tests at the observed rate cannot fit the 2-core act budget) — while `chaos-disconnect UNVERIFIED` is the known `QA-TASKROUTER-10` / `-16-R2` surface. No new battery row was filed.

## Friction a new user would hit

1. **Provider lifecycle is not transitive.** A user inspecting the dead xkiro-2 provider row would reasonably expect its premium children to be gone; they are not, and nothing in the CLI warns. The usage skill now carries the audit command.
2. **The install leg is slow to start.** The bunker battery spends ~15 minutes bootstrapping a generic toolchain (Go, node, zig, compose, act) for a Python-only project before the real suite. This is harness friction, not a task-router defect, but it makes a fresh-install proof feel like a hang.
3. **`bunker-qa.sh` is a bash script.** Invoking it with `python3` fails with `SyntaxError`; use `bash`.

## Verdict

**PROMISING-BUT-ROUGH, trust-scoped.** The CLI, seed, validate and chain surfaces genuinely work on a fresh head; the routing ladder is rich and debuggable. The rough edge is lifecycle trust: one dead carrier still contributes four routable premium lanes because the provider-level lifecycle is not enforced. Fix that and the fresh-install path is shippable for this surface.

Evidence: `.coding-hermes/evidence/dogfood-20261201-run50-fire3/` (`xkiro2-provider.json`, `xkiro2-unretired-models.json`, `spawn-p0-fore.json`, `spawn-cold.json`, `estimate.json`, `validate.json`, `status.json`, `install-bunker.jsonl`).
