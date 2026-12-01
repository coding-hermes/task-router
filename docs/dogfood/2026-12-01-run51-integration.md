# Dogfood integration report — run 51 (2026-12-01): the ask loop's configured TTL is not wired

Tick `task-router-dogfood-2026-12-01-06-54-43`, first delivery of this label. Tested commit **`716087372d3d253b8bdc66b37d4152a7e52f472b`** (HEAD == `origin/main`). This run uses the AUG-SURGERY-1 ask loop as a real consumer, on the same clean commit the preceding run-50 delivery tested but with the configuration contract as the object of use.

## Promise tested

A developer can install the current commit, select the offline heuristic ask generator by config, run the candidate and recall caches, and trust the documented `recall_ttl_s` setting to bound how long an embedding-provider result is served.

## Fresh-consumer setup

```bash
git -C /home/kara/task-router worktree add --detach \
  /home/kara/.hermes/cache/scratch/taskrouter-run51 HEAD
cd /home/kara/.hermes/cache/scratch/taskrouter-run51
uv venv
uv pip install -e .
uv pip install pytest
```

The detached worktree carries the committed tree only; it does not pick up the shared checkout's owner data edits. `uv pip install -e .` built `task-router==0.3.0` in 7.76 s and installed it in 2 ms from a warm cache. The ask modules need no provider key and no network.

## Real use — offline classification

```bash
ROUTER_ASK_GENERATOR=heuristic \
  .venv/bin/python scripts/router_jev.py --text \
  'Fix the failing test in router_ask and add a regression test.'
```

Returned one JSON object with `scorer: heuristic`, `model: ask-heuristic-v1`, a 24-category matrix, `score: 0.5`, `band: low`, `cost: null`. A more complex prompt (`Implement a new caching layer ... tests and documentation ... cross-process consistency regression`) returned `score: 0.6667`, `band: mid` — an estimate, and it labels itself as one. No correctness verdict is claimed for the heuristic's judgment; the integration contract is what this run exercised.

The module's own `router_ask.py --text` prints the config object **and** the classification, so it is two JSON documents. Use `router_jev.py` when a consumer needs one object. There is still no `router ask` subcommand.

## Real use — candidate cache and recall cache

`ask-loop-probe.py` drove the public module contract from the clean install with scratch state:

| Case | Measured result |
|---|---|
| candidate cache | first call `cached:false`, second `cached:true`, generator called once, one live entry |
| decision invalidation | new corpus hash, next call `cached:false`, generator called twice, one live entry |
| recall cache | first call one provider round-trip, second call zero, `cached:true` |
| broken config | parse error returned in `problems`, generator stayed `jev` |
| unknown generator | `ValueError` names `jev, heuristic`; no silent paid fallback |
| explicit TTL | `RecallCache(ttl_s=1)` expired a 30-second-old row |
| **configured TTL** | **`recall_ttl_s=1` served a 30-second-old row; effective default remained 900 s** |

The configured-TTL case is the finding. `docs/configuration.md:117` says the recall cache has "a TTL (`recall_ttl_s`, default 900s)", but `recall()` at `scripts/router_ask.py:586` creates `RecallCache(ttl_s=None)`, which falls back to `DEFAULT_RECALL_TTL_S = 900`; it never calls `load_config`. The key is read at `scripts/router_ask.py:135-143`, then not passed to the cache. The existing TTL tests always pass an explicit `ttl_s`, so all 16 tests pass while the config path is untested:

```text
16 passed in 3.15s
```

## Performance (Step 2b)

| Operation | Time |
|---|---|
| cold CLI classify, `router_jev.py` process | **367.0 ms mean**, 329.0 ms min, 411.1 ms max (10 runs) |
| import + classify in one cold interpreter | **37.8 ms** |
| candidate-cache hit, including process start | **32.7 ms mean**, 29.3 ms min (10 runs) |

Nothing here is slow enough that a user would feel it. The cold CLI's 367 ms is Python process/import cost; the actual classify is tens of milliseconds. No PERF row is warranted, and no profile was run because the numbers do not justify one.

## Install leg (ephemeral bunker)

The current-commit battery had already been launched by the preceding fire and was collected, not relaunched:

```text
target-binding OK head=716087372d3d253b8bdc66b37d4152a7e52f472b
launch OK agent=eee04b54 server=bunker-mvp ttl=4h
fresh-install OK: duckdb-2.0.1, pyyaml-6.0.4, task-router-0.3.0
artifact: /home/bunker-eee04b54/tools/venv/bin/router
tests FAIL rc=1: 1 failed, 958 passed, 10 skipped in 680.24 s
  tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed
lint N/A (no lint trigger); docker_build/compose_config N/A (no triggers)
```

This proves the current commit installs on a fresh bunker. It does **not** claim a green battery: the single test failure is the known CPython-patch loopback assertion already owned by `QA-TASKROUTER-14`, not a new finding and not a pass. The independent clean worktree install above is the controller-side install proof.

## Verdict

**PROMISING-BUT-ROUGH, surface-scoped.** The ask loop works offline, its candidate cache invalidates by corpus hash, its recall cache avoids repeat provider round-trips, and the install is sub-10-seconds with a warm package cache. The rough edge is a documented configuration control that silently does nothing: `recall_ttl_s` is parsed but not applied, so operators get the 900-second default after asking for a shorter window. Filed as `TASKROUTER-DOGFOOD-1`.

No product code, existing board-row status, visibility, permission, or credential was changed. Evidence: `.coding-hermes/evidence/dogfood-20261201-run51/` (`ask-loop-probe.py`, `ask-loop-probe.json`, `ask-cold-import.txt`, `ask-complex-prompt.json`, two hyperfine JSON files, `ask-tests.txt`, `install-bunker.jsonl`).
