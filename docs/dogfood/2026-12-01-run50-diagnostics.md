# Dogfood diagnostics — run 50 (2026-12-01): the classified proxy, how it is wired and why it behaved the way it did

Tick `task-router-dogfood-2026-12-01-03-03-09`, tested commit `643e742a` (committed tree, scratch consumer: `git archive HEAD` + real venv install, NOT the dirty checkout — the working tree carries the owner's uncommitted xkiro data drop and grading it would have mislabeled that drop as shipped behavior).

## How the thing is built (what run 50 learned by using it)

- **One server, two planes.** `scripts/router_server.py --mode read-only` serves the API/MCP/UI plane and (when `ROUTER_PROXY_*` env is set) the TR-067 mirror paths `POST /v1/chat/completions` and `POST /v1/responses`. `--mode` selects AUTH (read-only refuses mutations with an explainer: "restart with --mode edit and ROUTER_EDIT_API_KEY"), not surface.
- **The classify ladder is a two-lane subprocess budget.** `router_classify.py` defines a primary lane (`ROUTER_CLASSIFIER_TIMEOUT_S`, default 60 s) and a fallback lane (60 s); a call that supplies no `timeout_s` gets 60+60 (site: `router_server.py:3655` calls `router_classify.classify(text)` with no override). The boot self-check is separate and hardcoded at 10 s (`router_server.py:6128`). This split is why a slow-but-eventually-working classifier passes calls (both lanes time out, degrade) while the self-check merely warns: the check's job is to catch a DEPLOYMENT error (config set but endpoint unreachable → refusing to serve), and a transient timeout falls back to visible degrade. On an endpoint that can never answer in 10 s the check degrades from "deployment gate" to per-boot noise — the mechanism PERF-5 asks to bound by configuration.
- **State is the sixth gate.** Between run 50's two probe waves the served hop moved from hop 1 to hop 14 with no config change: the first wave's recorded outcomes (including one deliberate 401 hop failure) opened the breaker on `nemotron-3-nano-omni` (`OPEN until 03:52:30 (2 failures)`) and the outcome-floor gate excluded lanes at 0.00-0.33 completion. That is gates reading real accumulated state and rerouting with named reasons — and it survived a full server teardown/restart because TASK_ROUTER_HOME state outlives processes.
- **`_router` is the debugging surface.** When a routed call looks slow or serves an unexpected model, read `_router.gate_reasons` / `degrade_reason` / `degraded_wall_s` / `served_by` before reading code — run 50's whole findings came from those four fields plus two server-log lines.

## Errors hit (by this dogfood, not the product)

1. **Rig: model-picker against a single-id gateway.** The probe picked the classifier model from `GET /v1/models` and got `Hermes Agent` — which is the ONLY id this upstream serves, so the call was correct even though the picker's substring logic looked broken. Lesson: probe the models list before assuming a picker failed.
2. **Rig: backgrounded probe by timeout cap.** The second probe exceeded the 600 s foreground cap and ran as a tracked background process — poll to completion, don't re-launch (a second instance would have raced the same scratch state and minted disagreeing numbers).
3. **Tooling: `board_append.py` splits argv words on newlines.** Rows must be passed as COMPACT single-line JSON (`jq -c . row.json`), not pretty-printed file contents or file paths — the appender treats each physical line as a row and refuses multi-line blobs.
4. **Log shape: mixed separator conventions.** This dogfood log has historical entries with no blank line before the heading and recent entries with one; the new entry follows the most recent convention (one blank line), proven by the insertions-only diff and the byte equation `after − before == entry_bytes + 1`.

## The right way to re-run this surface (next fire)

- Copy the committed harness patterns, not a new rig: arms, ports (19491/19492 or any free high port), scratch-env set, and the per-arm digest summary are all in `.coding-hermes/evidence/dogfood-20261201-run50/` + the probe commands quoted in `2026-12-01-run50-integration.md`. Credentials are read from `~/.hermes/.env` at runtime inside the probe process — never pasted, never persisted.
- Compare against the committed payload digests, not full payloads: the served MODEL is state-dependent (gates move the hop), so a re-fire should compare `complexity_source`, `requirements.profile`, ladder length, budget behavior and status codes — not byte equality.

## Relationship to prior records

- Run 49 (tick 2026-11-30-22-01-19) drove seed/spawn/serve/MCP/UI/decide — this run's proxy leg is its complement; the install leg is inherited from run 49's battery because the product tree is byte-identical (delta 0, product paths excluded, since `87eb41a1`).
- PERF-5 (mechanism: classify budget vs upstream latency) is distinct from PERF-4 (decide refusal ORDER) and PERF-2 (outcome-store tax); TR-1000976681059314 (recipe honesty) is distinct from TR-320-323 (ingress door defects, complete).
