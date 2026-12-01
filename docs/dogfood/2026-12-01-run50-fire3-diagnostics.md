# Dogfood diagnostics — run 50 fire 3 (2026-12-01): why a dead provider still routes

Tick `task-router-dogfood-2026-12-01-03-03-09`, third delivery, tested commit `d10918531291e99ab2ef8ec89afe5a7522739ae7` (fresh local clone; the shared checkout's six modified data files were deliberately not used).

## The code path

The resolver has two representations of the same eligibility rule:

1. **SQL view** — `scripts/router_seed.py:2250-2261` builds `v_task_eligible` from `models m` and filters only:
   - `m.valid_to IS NULL OR m.valid_to > CURRENT_DATE`
   - `m.archive = false`
   - `m.disabled IS NULL OR NOT m.disabled`
2. **Pure-Python chain builder** — `scripts/router_spawn.py:3525` / `3584-3600` loops the model rows and checks the same model fields (`m.archive`, `row_is_retired(m)`, `m.disabled`). The provider table is loaded for plan/PAYG classification (`_stamp_payg_providers`, `router_spawn.py:1563`) but is not joined for lifecycle.

A provider can therefore have `archive=true` and a past `valid_to` while its children remain fully eligible. The provider row is data, not a gate. This is how xkiro-2's four children survived its 2026-11-16 death:

```bash
git show HEAD:data/tables/providers.jsonl |
  jq -c 'select(.id=="xkiro-2") | {archive,valid_to,plan}'
# {"archive":true,"valid_to":"2026-11-16","plan":"DEAD ... routing must not serve premium on it"}

git show HEAD:data/tables/models.jsonl |
  jq -r 'select(.provider=="xkiro-2"
                and (.archive//false)==false
                and .disabled!=true
                and (.valid_to==null or .valid_to>"2026-12-01")) | .model'
# openai/gpt-6.2-astra
# openai/gpt-6.2-sol
# z-ai/glm-5.3-flashx
# z-ai/glm-5.3-flashx-legal
```

The same live lanes appear in the seeded chain:

```bash
$SCRATCH/venv/bin/router spawn P0_FORE --format json |
  jq -r '.chain[] | select(.provider=="xkiro-2") | [.hop,.model] | @tsv'
# 5   z-ai/glm-5.3-flashx
# 7   z-ai/glm-5.3-flashx-legal
# 14  openai/gpt-6.2-astra
```

`data/state/seed_cache/manifest.json` also rejected the first seed this run with `entry rejected — derived by different code fingerprint 8505e3b90c90 != 4d17881d95c2`, which is already tracked by `TR-1000976681059312`; it did not affect the seeded table. The cold derive re-ran and completed rc 0.

## Why it matters

The provider's own plain text says premium calls 403; the four model rows are priced and carry `plan_tier: 0`, so they are not merely present — they rank. The public price makes `glm-5.3-flashx` the cheapest hop in the middle of a broad ladder, and `gpt-6.2-astra` is an expensive late fallback. A real allocation that reaches hops 5/7/14 would spend time on a dead carrier and fail at the upstream, then fall through. The user sees retries and fallback behavior with no explanation from the router that the provider was retired 15 days earlier.

The fix is two-part: retire the four child rows in the same data drop that retires xkiro (the owner's uncommitted 2026-11-30 edits do exactly that), and add a lifecycle consistency guard/test so a future provider archive cannot leave routable premium children. The row does not require the resolver to treat every archived provider as a blanket ban — the provider's own plan text says cheap non-premium lanes may still work, which is why the acceptance criterion is stated as "no unretired child rows for this dead provider", not "filter the whole provider".

## Performance observations

- Cold `router seed`: **50.52 s wall / 225,196 KB maxrss** at loadavg 32.8–45.1 on the 16-core host, no cache hit. This is the same mechanism as `PERF-3` (93.7–96.8 s at loadavg 48); the faster number is host headroom, not a new hotspot.
- `router spawn P1_CODING --format json` cold: **1.48 s wall / 61,780 KB maxrss**.
- Warm `router spawn P1_CODING --format json`, 10 hyperfine runs: **433.9 ms mean ± 65.9 ms** (median 463.6 ms, min 313.4 ms, max 528.7 ms). The scratch state has an **empty outcomes store**, so this is not a re-measurement of `PERF-2` (461,863-row store, 5.4–6.95 s); do not cite it against PERF-2.
- `router estimate P1_CODING --tokens-in 100000 --tokens-out 100000 --format json`: 22 hops, `chain_cost_usd: 5.854998`, `head_cost_usd: 0.06`, `payg_hops: 2`, `subscription_hops: 19`, `unknown_billing_hops: 1`.

No new PERF row was filed: no measured wait was user-feelable in a way not already owned by PERF-2/PERF-3, and the warm number is explicitly not comparable because of the empty outcomes store.

## Install leg — explicit evidence

`bunker-qa.sh launch` bound target identity `task-router` from the clone's `origin` remote and launched agent `96af9a35` on `bunker-mvp` (2 CPU / 4 GB, 4 h TTL). Collected rows recorded:

- `fresh-install OK` — `Successfully installed duckdb-2.0.1 pyyaml-6.0.4 task-router-0.3.0`
- toolchain bootstrap OK — Go 1.27.4, Python 3.12 venv + pytest, gcc/g++, jq 1.8.2, node 22.15.0, compose/buildx
- `tests FAIL` — `pytest -x -q` stopped at `tests/test_metrics_endpoint.py:350`, the known CPython 3.12 `::ffff:127.0.0.1` loopback bug (`QA-TASKROUTER-14`): 1 failed, 942 passed, 10 skipped in 626.87 s
- `ci-pass FAIL` / `ci-act UNVERIFIED` — the same native failure, plus the act leg timing out at 1800 s; the 3150-test/2-core budget is `QA-TASKROUTER-20-R2`
- `chaos-disconnect UNVERIFIED` — the known `QA-TASKROUTER-10` / `QA-TASKROUTER-16-R2` probe/verify surface

This is an explicit, not silent, install outcome: the fresh install itself passed; all non-OK cells are previously filed battery owners, and the row cites each rather than creating a duplicate. The battery's final digest row `summary.json` and `install-bunker.jsonl` sha `6c814ac8…` are in this evidence directory.

## Errors hit by this dogfood (not product defects)

1. `python3 bunker-qa.sh` → SyntaxError; it is a bash script. Use `bash`.
2. The shared checkout has the owner's six uncommitted xkiro data files; a fresh `git clone --no-local` was used instead so the run grades the committed tree. This is why the finding is a commit-lag/lifecycle row, not a claim about the dirty checkout.
3. `boardctl create --evidence-artifact` requires `--evidence-fingerprint`; omit the artifact flags and cite paths in the acceptance text when a composite fingerprint is not meaningful.
4. `boardctl validate` on this board remains FAIL 465 errors / 630 warnings from pre-existing descending `events.jsonl` ordinals (`TR-1000976681059249`); the new row is unique and adds no error naming it.

## The right way to re-run this surface

```bash
git clone --no-local /home/kara/task-router $SCRATCH/product
cd $SCRATCH/product
uv venv --python 3.11 $SCRATCH/venv
uv pip install --python $SCRATCH/venv/bin/python -e . duckdb
export TASK_ROUTER_HOME=$SCRATCH/state ROUTER_STATE_DIR=$SCRATCH/state
export ROUTING_REGISTRY=$SCRATCH/state/registry.json
$SCRATCH/venv/bin/router seed
$SCRATCH/venv/bin/router spawn P0_FORE --format json
```

Then run the two `jq` lifecycle checks above; both must return nothing for xkiro-2. Check the install leg with `bash bunker-qa.sh launch` + `collect`, and treat the known Python 3.12 `test_metrics_endpoint.py:350` failure as `QA-TASKROUTER-14`, not a new finding.

## Relationship to prior records

- `2026-12-01-run50-integration.md` and `...-diagnostics.md` cover fire 1/2's proxy surface; this fire did not repeat that work.
- `TR-1000976681059311` is the xkiro **primary** carrier retirement row; this row is the xkiro-2 child-lane lifecycle gap and is distinct.
- `TR-1000976681059312` is the seed-cache fingerprint rejection seen again this run.
- `PERF-2` (outcome-store tax), `PERF-3` (cold seed), `PERF-4` (decide refusal order) and `PERF-5` (classifier budget) remain the perf owners; this run only re-measured PERF-3's mechanism at lower load and did not create a duplicate.
