# Dogfood run 49 diagnostics — 2026-11-30

Tick `task-router-dogfood-2026-11-30-22-01-19`; commit `87eb41a145ece80801980ec339c24748f4746326`; scratch tree `/home/kara/.hermes/cache/scratch/task-router-dogfood-20261130-run/`.

## Pre-seed / clean archive

The clean product tree arrived via `git archive HEAD`, so the run measured the committed product while leaving the shared checkout's data edits untouched:

```bash
ROOT=/home/kara/.hermes/cache/scratch/task-router-dogfood-20261130-run
git -C /home/kara/task-router archive HEAD --format=tar -o "$ROOT/head.tar"
mkdir -p "$ROOT/extract" && tar -C "$ROOT/extract" -xf "$ROOT/head.tar"
```

Then, under isolated control state (no production routing files touched):

```bash
TASK_ROUTER_HOME=$ROOT/home ROUTER_STATE_DIR=$ROOT/state ROUTING_DATA_DIR=$ROOT/extract/data/tables \
  .venv/bin/router seed
TASK_ROUTER_HOME=$ROOT/home ROUTER_STATE_DIR=$ROOT/state \
  ROUTING_DATA_DIR=$ROOT/extract/data/tables \
  .venv/bin/router spawn --profile P1_CODING --format json
```

Seed facts copied to the repo in `dogfood-evidence.json`; the one-time seed took **37.63 s** and peaked at **221,876 KB** RSS, wrote a **10,570.0 KB** registry, and printed the visible `GAP: lane provider 'deepseek-duckbrain-sync' not in providers.jsonl ...` plus the loud `seed cache: entry rejected — derived by different code` cache miss. Post-seed validate returned all-green freshness (all 34 tables at or newer).

Before seeding, `validate --json` correctly reported no registry; the shipped pre-seed `registry.json` was stale relative to its committed tables by 13,710 s. That is not treated as a defect here — the README's documented first action after install is the seed — so this is a run observation, not a filed finding.

## Clean HEAD vs working tree (the xkiro governing split)

At the archived tip:

```bash
git show HEAD:data/tables/providers.jsonl | grep -E '"id": ?"(xkiro|xkiro-2)"'
git show HEAD:data/tables/models.jsonl | jq -s '[.[]|select(.provider=="xkiro")]|{total:length,retirement_active:(map(select((.archive//false)==false and .disabled!=true))|length),disabled:(map(select(.disabled==true))|length)}'
```

Result: provider `xkiro` still live at HEAD, 49/181 xkiro model rows not yet retired, `openai/gpt-6-luna` xkiro row unretired. The uncommitted working tree contains the retirement (`archive=true`/`valid_to=2026-11-30`, 134/188 disabled), i.e. the tree the board's existing foreman edits are staged from. The clean tree still resolves `P1_CODING` with xkiro at hop 1 (chain length 22). That is the filed finding `TR-1000976681059311`.

## API/MCP probe metadata

Full raw JSON lives in scratch (1.2 MB); it is deliberately NOT committed to the repo. The repo-side `api-surface-summary.json` carries the values used in the report. Probe script: `/home/kara/.hermes/cache/scratch/task-router-dogfood-20261130-run/api_probe.py`; second pass for post-only/less-common routes: `api_probe2.py`.

Notable negative/negative-adjacent results that are NOT findings:

- `/api/ui/registry/edit` and `/listings/{provider,model,profile}` return 404 on plain GET — they are documented POST-write routes (README `Writes (edit mode + X-API-Key header only)`).
- `/api/ui/flow?profile=...` returns `id=<session_id> is required` rather than pretending to infer a session id (TR-151 honesty, not a broken endpoint).
- Unknown non-route `/definitely-not-a-route` 404s with a JSON error body.
- `/v1/capabilities` correctly reports the upstream gateway capability contract from the local serving process, not invented.

Read-only server was launched at a fresh port 19092 (not the fleet's 9090/9092) and torn down via `SIGTERM`/`SIGKILL` before the run closed; no leftover task-router service ports were observed.

## Timing

`evidence/spawn-timing.json` (committed in `dogfood-evidence.json`):

- first new-process `router spawn --profile P1_CODING --format json` after the seed: **3.003 s**
- six warm repeats (same command, fresh process per call): **0.243, 0.254, 0.271, 0.277, 0.284, 0.296 s**
- loadavg 14.81 on 16 cores at measurement time.

Served `/resolve` measured 0.372 s first / 0.367 s warm in the API probe. No new PERF row: the observed values are in line with the prior runs' 0.29–0.39 s control and PERF-2's known outcome-store tax, and the fresh install never showed the multi-second regression.

## Board leg

- `boardctl validate` before the row append: `FAIL (465 error(s), 629 warning(s))` from pre-existing merge-id descents.
- After `boardctl create TR-1000976681059311`: **same counts 465 / 629**; the row landed with its paired `task_created` event and the nested evidence binding (`detail.evidence[]`).
- The `TR-1000976681059309` re-proof was appended as an event (`task_evidence`) with `--no-tick-write` and no duplicate row.

## Landing / push state

Two local commits exist on `main`: board-only `3228751ee6159340aea25d9be6e94206876f3ea9` and docs/skills/log `e2dce43f66a0f02303cc78f30f191412cce4920b`. `git push origin main` was refused by the pre-push CI gate because the latest completed run on `origin/main` (`46260811412`, red, INT-CI-34 family) is red and the commit does not fix that red, so the push was deliberately not bypassed. The commits are local (8 ahead / 0 behind fetched `origin/main`).

## Install leg (fresh machine)

- `bunker-qa.sh launch /home/kara/task-router --keep` ran and spawned agent `e4ba4967` on `bunker-mvp`.
- Evidence path `/tmp/bunker-qa-evidence-20261130T221241Z-2384652.jsonl`; digest at launch SHA256 `21604ae0ea157773b0fc5c30b8d87f68aae3231c659374d9cfdfa0641e554b32` (15 rows at close).
- Fresh-install itself is OK; the tests cell then failed on the existing `QA-TASKROUTER-14` premise (`tests/test_metrics_endpoint.py::test_peer_is_loopback_fails_closed`, `::ffff:127.0.0.1` on CPython 3.12: 1 failed / 942 passed / 10 skipped / 694.58 s), recorded as a task_evidence re-proof and not a new row. The docker/compose toolchain bootstrap was still completing at run close; agent left intact for a later collection (this is not a SKIPPED-install-bunker run).
