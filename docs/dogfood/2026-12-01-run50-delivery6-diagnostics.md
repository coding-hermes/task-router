# Dogfood diagnostics — run 50 delivery 6 (2026-12-01): the consumer arm, the AUG ask loop, and the traps

Tick `task-router-dogfood-2026-12-01-03-03-09`, tested commit **`71608737`**. This is the diagnostics trail for the consumer arm and the mid-tick product delta. The integration report carries the verdict; this page carries the mechanism and the mistakes that would otherwise be mistaken for product behaviour.

## Why the arm was re-run instead of inherited

At the first probe the product tree was `fdcaaa33`; while the tick ran, `origin/main` gained `3f870d9f` (merge of `wt/AUG-SURGERY-1`) and `71608737` (the missing memory-fabric outcome probe). `git diff fdcaaa33..71608737 -- ':!.coding-hermes' ':!docs/dogfood' ':!skills'` is not empty, so the old fresh-install battery and run 50's `643e742a` arm no longer grade the current code. The new arm uses `git archive 71608737`; it does not grade the shared checkout, whose five owner data files remain modified and unstaged (the seed-cache manifest is committed by `42679c00` and clean).

## The consumer arm, step by step

1. **Archive the commit, not the worktree.** `git archive` carries the committed tables and the new `scripts/router_ask.py`; a checkout would have picked up the owner's uncommitted data drop.
2. **Install into a real venv.** `uv venv --python 3.12` + `uv pip install -e . pytest duckdb pyyaml` is the same install shape a new user performs (`pyproject.toml` requires Python >=3.11). The `pytest`/`duckdb` extras are needed because seed and the ask tests use them; the battery's `pip install -e .` leg only proves the base install.
3. **Isolate all four planes.** `HOME`, `TASK_ROUTER_HOME`, `ROUTER_STATE_DIR`, and `TASK_ROUTER_REPO` are scratch paths. `TASK_ROUTER_REPO` is set so `validate`'s freshness check compares the registry against the archive's own `data/tables`, not the host checkout (the arm-1 rig error from the compacted portion of this tick).
4. **Seed, validate, spawn.** `router seed` writes `$TASK_ROUTER_HOME/registry.json`; `router validate --json` reports 14/14 and `valid:true`; `router spawn memory-fabric-foreman --format json` reports `source: registry.json`, `fallback_used:false`, 77 hops. Five separate process runs measured 0.71/0.52/0.73/0.50/0.43 s.
5. **Use the new ask surface.** `ROUTER_ASK_GENERATOR=heuristic python scripts/router_ask.py --text ...` is the offline path. `router_ask.py` is also a config inspector: it prints the effective config **then** the score when `--text` is given, so it is two JSON documents, not one. For a single machine-readable object, use `scripts/router_jev.py --text`, which honors both the env var and `ROUTER_ASK_CONFIG`.
6. **Exercise the caches as a library consumer.** A two-process driver created an `AskStore`, wrote a decision, called `ask_candidates` twice, then a second process read the same disk cache and called it again; after a second decision write the cache missed by content hash. The same driver called `recall` with a deterministic provider for two identical and one new `corpus_version`.

## Measured mechanism (the numbers behind the report)

- Seed: **67.14 s**, 219,272 KB max RSS, 2,273 model rows, 1,056 projects, 30 providers, 918 satisfiable ratings. This is one cold derive; `PERF-3` owns the cold-seed cost and its earlier 93.7–96.8 s range. The number is load-sensitive; it is not a new profile.
- Validate: **0.35 s**, 14 checks, all `ok`; `freshness.paths` names the archive's `src/data/tables`.
- Spawn: 77 hops, `source: registry.json`, `fallback_used:false`, head `xkiro/openai/gpt-6-luna` at `$0.116/M`, context 1,050,000. The `spawn ledger NOT WIRED` warning is the visible TR-007 disable, not a crash.
- Ask heuristic: `router_ask.py` 0.46 s cold / 0.23 s warm; `router_jev.py` 0.13 s; `score: 1.1667`, `band: mid`, 24 categories, `cost: null`. The three ask test modules: **16 passed in 2.28 s**.
- Cache consumer: phase one 0.04 s, phase two 0.03 s; first ask `cached:false`, second `cached:true`, post-write `cached:false`; recall round-trips `[1,0]` for the same query/version and `1` for a new version.

## Traps hit by this dogfood (not product defects)

1. **`--project`/`--json` are not `router_spawn.py` flags.** The direct script takes a positional project and `--format json`; the first five spawn attempts exited 2 and were discarded. The wrapper form is `router spawn <project> --format json`.
2. **Env does not persist between terminal calls.** The seed wrote `$ROOT/home/registry.json`, but a later shell without `TASK_ROUTER_HOME` made `router spawn` fall back to `data/tables` (`fallback_used:true`, warning `registry.json missing`). Re-running with `TASK_ROUTER_HOME`, `ROUTER_STATE_DIR`, and `TASK_ROUTER_REPO` exported produced `source: registry.json`, `fallback_used:false`.
3. **`router_ask.py` is two JSON documents.** The first object is the config (`generator`, `state_dir`), the second is the classification. A naive `jq` field selector reads nulls from the first and looks like a broken score; use `jq -s '.[-1]'` or `router_jev.py`.
4. **The seed cache is stale by derivation fingerprint.** `SEED CACHE MISS 73d6dddd0c98` then `entry rejected ... 8505e3b90c90 != 4d17881d95c2` is the known `TR-1000976681059312`; it is why the fresh arm pays 67 s. The manifest's timestamps were re-stamped by `42679c00` without changing the fingerprint after the new ask code landed.
5. **The test red is interpreter-patch-specific.** The clean agent's CPython 3.12.3 returns `False` for `ipaddress.ip_address("::ffff:127.0.0.1").is_loopback`; the controller venv 3.12.13 returns `True` and the test passes. `QA-TASKROUTER-14` owns the fix direction (unwrap `ipv4_mapped` in `scripts/router_server.py`).
6. **The board has a standing validation red.** `boardctl validate .coding-hermes/board/tasks.jsonl` is `FAIL (465 error(s), 630 warning(s))`, all descending event-id ordinals in `events.jsonl`; no error names a row or event from this fire. This is pre-existing, not a board write by this tick.

## Install batteries

- `fdcaaa33` battery, agent `b9d9dc9b`, evidence `/tmp/bunker-qa-evidence-20261201T063546Z-939376.jsonl`: `target-binding OK` at `fdcaaa33`, `fresh-install OK`, `tests FAIL` with `1 failed, 942 passed, 10 skipped in 667.59s` and the known `test_peer_is_loopback_fails_closed` assertion. The 17-row capture is in the evidence dir as `battery-fdcaaa33.jsonl`.
- `71608737` battery, agent `eee04b54`, evidence `/tmp/bunker-qa-evidence-20261201T070822Z-1950670.jsonl`: `target-binding OK` at `71608737`; `fresh-install OK` (`duckdb-2.0.1`, `pyyaml-6.0.4`, `task-router-0.3.0`); `tests FAIL rc=1` with **1 failed, 958 passed, 10 skipped in 680.24 s** at the same `QA-TASKROUTER-14` loopback assertion; `docker_build`/`compose_config` N/A by trigger absence. The current-commit install is independently proven by the consumer arm.

## How to re-run this surface

Use the exact archive + venv + four-env shape above. Check `router spawn` output's `source`/`fallback_used` before trusting a chain; read `router_ask.py` with `jq -s '.[-1]'`; and read `data/state/seed_cache/manifest.json`'s `derivation_fingerprint` against the current code before assuming a warm seed. Do not grade the shared checkout: the owner's five data files are uncommitted and belong to the owner's lifecycle, not this fire; the seed-cache manifest is committed and clean.
