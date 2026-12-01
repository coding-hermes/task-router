# Dogfood diagnostics — run 51 (2026-12-01): how a parsed TTL stayed unwired

Tick `task-router-dogfood-2026-12-01-06-54-43`, tested commit **`71608737`**. Integration report and verdict: `2026-12-01-run51-integration.md`; this page carries the mechanism, the consumer sequence, and the traps.

## Setup facts

- A detached worktree at HEAD (`/home/kara/.hermes/cache/scratch/taskrouter-run51`) was used instead of the shared checkout. `git rev-parse HEAD` there returned `716087372d3d253b8bdc66b37d4152a7e52f472b`.
- `uv venv` created CPython 3.14.5; `uv pip install -e .` built `task-router==0.3.0` in 7.76 s, installed in 2 ms. `pytest` was added for the existing ask tests.
- All probe state was under `/mnt/ssd/tmp/router-ask-real-use-*`; no owner data or repository state was used as the corpus.

## Consumer sequence

1. `ROUTER_ASK_GENERATOR=heuristic .venv/bin/python scripts/router_jev.py --text 'Fix the failing test ...'` → one JSON object, score 0.5, band low.
2. `ask-loop-probe.py` imported `router_ask` from the clean worktree, built `AskStore`/`CandidateCache`, and called `ask_candidates` twice. First call invoked the generator; second was a cache hit. A decision write changed the corpus hash and forced a miss; the cache still held one live entry.
3. The recall arm called `recall(text, provider, corpus_version='corpus-v1', cache=RecallCache(root=..., ttl_s=900))` with a deterministic fake provider. Two same-version calls produced one provider round-trip; a new version produced one more.
4. Configuration arm set `ROUTER_ASK_CONFIG` to a file containing `{"generator":"heuristic","recall_ttl_s":1}`. `load_config` reported `recall_ttl_s: 1.0`. A store write at fake `t=1000` and a read at `t=1030` still returned the row. The cache's effective TTL was 900 s.
5. Control arm constructed `RecallCache(ttl_s=1)` directly, wrote at `t=2000`, read at `t=2030`, and got a miss. This isolates the config plumbing, not the TTL algorithm.

## Why the tests did not catch it

`tests/test_ask_recall_cache.py` covers explicit construction only: `RecallCache(root=..., ttl_s=1)` plus a fake clock. `tests/test_ask_generator_pluggable.py:124-130` asserts that `load_config` *parses* `recall_ttl_s`; it does not assert that `recall()` consumes it. There is no test that joins the two paths. That is why **16 passed in 3.15 s** on the same install where a 1-second configured TTL served a 30-second-old row.

## Code trace

- `docs/configuration.md:117` — "The recall cache has a TTL (`recall_ttl_s`, default 900s)".
- `scripts/router_ask.py:135` — `load_config` reads `cfg["recall_ttl_s"]`.
- `scripts/router_ask.py:534` — `DEFAULT_RECALL_TTL_S = 900`.
- `scripts/router_ask.py:586` — `recall()` constructs `RecallCache(root=..., ttl_s=None)`; the default applies.
- `load_config` is not called on this path, so the configured value has no consumer.

The fix direction is small: call `load_config()` in `recall()` when `cache` is absent, pass its validated TTL, and keep explicit `cache=`/`ttl_s=` precedence. A regression test must exercise the config path and the explicit-override path.

## Performance interpretation

`hyperfine` measured the cold CLI at **367.0 ms mean / 329.0 ms min / 411.1 ms max** over 10 runs after 3 warmups. A single-process import plus classify took **37.8 ms**; a candidate-cache hit including process start took **32.7 ms mean / 29.3 ms min**. The cache lookup is not the cost; process and import are. None of these is user-noticeable for a CLI ask operation, so no profile and no PERF row.

## Traps (not product defects)

1. **Two JSON documents from `router_ask.py --text`.** The config object precedes the classification. Use `jq -s '.[-1]'` or `router_jev.py`.
2. **No `router ask` subcommand.** `router --help` has 27 commands, none named `ask`; use the scripts directly.
3. **Direct `recall()` signature.** `recall(text, provider, corpus_version=..., cache=...)` — passing the version positionally as the provider raises `TypeError: got multiple values for argument 'provider'`.
4. **Explicit TTL differs from configured TTL.** Any probe that constructs `RecallCache(ttl_s=...)` proves the TTL algorithm and says nothing about the config contract.
5. **The install battery was inherited and its test cell is red.** The current-commit battery had already been launched by the preceding fire at 07:08:22Z; this fire copied its final JSONL into `install-bunker.jsonl` rather than relaunching. `fresh-install` is OK; `tests` ended `1 failed, 958 passed, 10 skipped in 680.24 s` at `test_peer_is_loopback_fails_closed` (`::ffff:127.0.0.1` → False on the agent's CPython 3.12), the known `QA-TASKROUTER-14`; docker/compose/lint are N/A by trigger absence. Do not read the collected artifacts as a "green battery" or as a new regression.

## Board validation baseline

`boardctl validate` remains **FAIL (465 error(s), 630 warning(s))** from descending event-id ordinals in `events.jsonl`; this firing appended one event with the next id and introduced no named row error. The board census after filing is 616 rows, 616 unique ids, 186 pending.

## Re-run this surface

```bash
git worktree add --detach /tmp/tr-run51 716087372d3d253b8bdc66b37d4152a7e52f472b
cd /tmp/tr-run51 && uv venv && uv pip install -e . pytest
ROUTER_ASK_PROBE_REPO=$PWD .venv/bin/python \
  /home/kara/task-router/.coding-hermes/evidence/dogfood-20261201-run51/ask-loop-probe.py
```

The probe exits 0 even when a case is `ok:false`; read `ask-loop-probe.json` and check `config-recall-ttl` specifically.
