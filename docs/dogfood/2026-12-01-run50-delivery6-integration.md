# Dogfood integration report — run 50 delivery 6 (2026-12-01): a new consumer at 71608737, and the AUG ask loop

Tick `task-router-dogfood-2026-12-01-03-03-09`, delivery 6 of the same label. Tested commit **`716087372d3d253b8bdc66b37d4152a7e52f472b`** (HEAD == `origin/main` at test time). This fire is not a records-only reach: the product tree changed during the tick (`fdcaaa33..71608737`), so the consumer arm was re-run from the new commit rather than inherited from run 50's `643e742a` arm.

## What changed since the last product arm

`git diff --name-status fdcaaa33..71608737 -- ':!.coding-hermes' ':!docs/dogfood' ':!skills'` names:

- `3f870d9f` merge of `wt/AUG-SURGERY-1`: `scripts/router_ask.py` (new), `scripts/router_jev.py` (generator selector), `data/classifier/ask-heuristic.jsonl`, four ask test modules, and the configuration reference.
- `71608737` `outcome-probes/memory-fabric.json` — the red-CI probe file left missing by `c2a15c05`.
- `data/state/seed_cache/manifest.json` — timestamps only (the fingerprint is the pre-AUG value; see below).

The five owner data files in the shared checkout stayed modified and **unstaged**; the seed-cache manifest was committed by `42679c00` and is clean. The consumer arm used `git archive HEAD`, never the dirty checkout.

## Fresh consumer setup (the way a new user starts)

```bash
ROOT=/home/kara/.hermes/cache/scratch/tr-dogfood6-product-20261201T0710Z
git -C /home/kara/task-router archive 71608737 | tar -x -C "$ROOT" --one-top-level=src
cd "$ROOT/src"
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e . pytest duckdb pyyaml
export HOME="$ROOT/home" TASK_ROUTER_HOME="$ROOT/home" \
       ROUTER_STATE_DIR="$ROOT/home/state" TASK_ROUTER_REPO="$ROOT/src"
.venv/bin/router seed
.venv/bin/router validate --json
```

The bare `router seed` is accepted on this tree: `math` levels 0..5 are still declared unmeasured, but the satisfiability gate reports all 918 ratings servable and the command exits 0.

## Results (measured, not inferred)

| Operation | Result | Time / size |
|---|---|---|
| `router seed` | rc 0; 2,273 models, 1,056 projects, 30 providers; 918 ratings satisfiable | **67.14 s**, 219,272 KB max RSS |
| `registry.json` | 10,823,791 bytes; sha256 `e7357ecd889b9d6519a8c268ff9cf5e7affac089477a85673825e2adecb19874` | 10,570.1 KB |
| `router validate --json` | `valid:true`, 14/14 checks; freshness against the consumer's own `data/tables` | **0.35 s** |
| `router spawn memory-fabric-foreman` ×5 | rc 0; `source: registry.json`, `fallback_used:false`, `resolved_as:project`, chain 77 | **0.43–0.73 s** (mean 0.578, min 0.43) |
| head hop | `xkiro/openai/gpt-6-luna`, `$0.116/M`, `price_basis: plan-effective (list 0.116/M)`, ctx 1,050,000 | — |
| ask-loop unit surface | `pytest` on the three new ask modules: **16 passed in 2.28 s** | 3.63 s wall |

Spawn runtime warning, verbatim: `spawn ledger NOT WIRED: ledger.jsonl has no trace rows — the 'model busy' concurrency gate cannot fire; TR-007 knobs are inactive until the scheduler calls router_ledger.py start/end around spawns (cross-repo: coding-hermes-scheduler TASK-ROUTER-002 call side)`. This is the visible-disable contract, not a new finding; the spawn still resolves.

## The AUG-SURGERY-1 surface, used as a consumer

The new module is usable without a key or a network:

```bash
ROUTER_ASK_GENERATOR=heuristic \
  python scripts/router_ask.py --text 'Implement the supervisor gate, add tests, debug the regression.'
```

Measured cold **0.46 s**, warm **0.23 s**; `scorer: heuristic`, `model: ask-heuristic-v1`, 24-category matrix, `score: 1.1667`, `band: mid`, `cost: null`. `scripts/router_jev.py --text` returns the same classification in **0.13 s** as a single JSON object; `ROUTER_ASK_CONFIG={"generator":"heuristic"}` is honored by both entry points. An unknown generator exits 1 with `ValueError: ... known generators: jev, heuristic` — a typo cannot silently pay for a JEV call.

The caches work across a process boundary and invalidate on a decision write. A two-process consumer over a real `AskStore` recorded: first ask `cached:false`, second `cached:true`, post-write ask `cached:false` (generator ran again on the new corpus hash). `RecallCache` paid one provider round-trip for the first query/version, zero for the repeat, and one for a new `corpus_version`; both processes finished in **0.04 s / 0.03 s**.

One usability fact: **there is no `router ask` subcommand.** `router --help` lists `spawn`, `validate`, `seed`, `decide`, etc., but not `ask`; a user must invoke `scripts/router_ask.py` (or `router_jev.py`) directly. The configuration reference documents the env vars, not a first-class command. This is left as a skill note rather than a product row because the module is the integration surface the surgery loop consumes.

## What did not work, and what is already owned

1. **The fresh-machine test cell is red, but not a new defect.** The `fdcaaa33` battery's `pytest -x -q` cell ended **1 failed, 942 passed, 10 skipped in 667.59 s**; the failure is `tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed` — `_peer_is_loopback("::ffff:127.0.0.1")` returned `False` on the agent's CPython 3.12.3. The controller venv (3.12.13) passes the same test. This is the open **`QA-TASKROUTER-14`** CPython patch-level defect, not a regression introduced by `71608737`.
2. **The shipped seed cache does not serve.** `router seed` printed `SEED CACHE MISS 73d6dddd0c98` and `seed cache: entry rejected — derived by different code (fingerprint 8505e3b90c90 != 4d17881d95c2)`, so the fresh consumer paid the full 67.14 s derive. Tracked by **`TR-1000976681059312`**.
3. **The head is still xkiro.** `gpt-6-luna` heads the 77-hop chain; the 22-hop `P1_CODING` claim and the unretired xkiro-2 lanes remain **`TR-1000976681059311`** / **`TR-1000976681059315`**.
4. **Cold seed remains the felt cost.** 67.14 s is inside the range already measured by **PERF-3** (93.7–96.8 s on an earlier load; the number moves with host load and data, not a new hot path). No new PERF row was filed; a win nobody can feel is not a finding.

## Install leg (ephemeral bunker)

The first battery was launched at `fdcaaa33` and is **not a silent pass**: `target-binding` named `head=fdcaaa33426c7879fefa2efb2091f1159d615488`, `fresh-install` was **OK** (`duckdb-2.0.1`, `pyyaml-6.0.4`, `task-router-0.3.0`), and `lint`/`docker_build`/`compose_config` were **N/A by trigger absence**. Its `tests` cell is the known red above.

Because the product tree changed mid-tick, a second battery was launched against the current commit:

```text
TARGET-BINDING verdict=bound head=716087372d3d253b8bdc66b37d4152a7e52f472b
agent=eee04b54 @ bunker-mvp, ttl 4h
evidence=/tmp/bunker-qa-evidence-20261201T070822Z-1950670.jsonl
```

At report-write time the current-commit battery has `target-binding OK`, `fresh-install OK` (`duckdb-2.0.1`, `pyyaml-6.0.4`, `task-router-0.3.0`), and `tests FAIL rc=1` — **1 failed, 958 passed, 10 skipped in 680.24 s**, the same `QA-TASKROUTER-14` loopback assertion. The fresh consumer arm above independently proves the current commit installs (`uv pip install -e .`) and that its 16 ask tests pass.

## Verdict

**PROMISING-BUT-ROUGH, surface-scoped.** The consumer path works end to end at `71608737`: a clean archive installs, seeds in 67 s, validates 14/14, resolves a 77-hop chain from the seeded registry in sub-second time, and the new heuristic ask loop works without a key or network, with disk-backed caches that actually invalidate. The rough edges are inherited and named: the CPython 3.12 loopback red, the never-serving seed cache, the xkiro head/lanes, and the visible but inactive spawn ledger.

No product code, board-row status, visibility, permission or credential changes. Evidence: `.coding-hermes/evidence/dogfood-20261201-run50-delivery6/` (`summary.json`, seed/validate/spawn/ask captures, two-process consumer JSON, board validate log, `battery-fdcaaa33.jsonl`). At this fire's census: 615 rows / 615 unique ids / 0 duplicate ids; a concurrent run 51 subsequently filed `TASKROUTER-DOGFOOD-1`, making the current board 616 rows. This fire filed 0 rows. Rows cited, not duplicated: `QA-TASKROUTER-14`, `TR-1000976681059312`, `TR-1000976681059311`, `TR-1000976681059315`, `PERF-3`, `PERF-5`.
