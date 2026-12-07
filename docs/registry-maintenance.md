# Registry Maintenance (TR-005)

How the model-routing registry stays fresh: one script reprices models from
live OpenRouter data, rebuilds the derived tables, exports to both namespaces,
writes the daily chains snapshot, and commits.

## 1. The maintenance loop

One command runs the whole cadence:

```bash
cd task-router && ~/.hermes/venvs/board/bin/python3 scripts/router_maintain.py all
```

Add `--dry-run` to preview: it prints exactly what would change (price diffs,
exports, files, git commands) and writes nothing.

Step order: **reprice → seed → export → snapshot → commit**.

- **seed failure ABORTS** the run (exit non-zero) — the derived tables are the
  registry's backbone; exporting stale-but-consistent tables is fine, exporting
  broken ones is not.
- **reprice is fail-open**: any spot-check error (missing `OPENROUTER_API_KEY`,
  network down, a bug in plan collection/apply) prints a WARNING and continues.
  Reprice never blocks seed/export/snapshot/commit.
- `ROUTING_DB=<path>` env var overrides the database path for the whole loop
  (reprice, seed, export, snapshot) — used for testing against a scratch copy.

## 2. Pricing formulas

Project pricing rules, as implemented in `scripts/router_maintain.py`.

### deepseek

```
normalized_price = OpenRouter in-price of the EXACT matching OR id (deepseek/deepseek-*)
price_evidence   = 'or-spot-<date>'
```

Exact leaf match first: `deepseek-v4-pro` must price from `deepseek/deepseek-v4-pro`,
never from longer leaves like `deepseek/deepseek-v4-pro-0813` or
`deepseek/deepseek-v4-flash-vision-exp`. Longest-prefix is only a fallback when no
exact leaf exists.

### opencode-go

```
normalized_price = $12/5h ÷ req-per-5h ÷ 31,250 tok/req
budget unknown  → blended estimate: 0.96 × OR-in + 0.04 × OR-out of the matching id
```

Note: the `kimi-k2.7-code`, `kimi-k3`, and `mimo-v2.5` rows currently have NO
matching family in `SPOT_FAMILIES` (`deepseek`, `glm`, `qwen`, `gpt-5.6`) →
skipped unchanged. `glm-5.2` and `qwen3.8-*` ARE repriced from OpenRouter.

### zai-glm — STATIC, never repriced from OpenRouter

Official GLM Coding Plan points/M × $0.03 (the 3×-quota ratio; source:
model-intelligence reference 2026-08-27). The rows carry these values with
evidence `official formula`:

| model               | points/M | peak $/M | offpeak $/M |
|---------------------|----------|----------|-------------|
| glm-5.3-flash       | 2.3      | 0.069    | 0.0345      |
| glm-5.3             | 6.9      | 0.207    | 0.103       |
| glm-5-turbo         | 5.7      | 0.171    | —           |
| glm-4.7             | 4.6      | 0.138    | —           |

Off-peak rows are exactly half the peak value. NEVER overwritten from OpenRouter:
OR glm prices are USD per 1M tokens, not zai credit points — there is no live
credit source on OR.

### estimate rows on OR-backed providers

Rows whose `price_evidence` contains `estimate` are repriced to the OR in-price
of the matching id.

### Never repriced (sub-plan / non-OR providers)

`clinepass`, `ollama-cloud`, `kimi-for-coding`, `neuralwatt`, `minimax`,
`stepfun`, `synthetic`, `groq`, `grok-build`, `crof`, `openai-codex`,
`zai-glm`.

### Spot-check source

The optional spot-check helper configured by `ROUTING_SPOT_CHECK` queries public
pricing sources using a locally supplied `OPENROUTER_API_KEY`. Intraday prices
can move materially, so the daily reprice is the freshness mechanism.

## 3. Namespace export + commit

- **Base tables** (`archetypes`, `benchmarks`, `models`, `projects`,
  `providers`) are written to the routing ns `tables/` and copied to the
  task-router ns `tables/`.
- **Tier ladder** (`data/tables/tier_ladder.jsonl`) is an INPUT, not an export:
  the seed reads its absolute bands and never rewrites it. Moving it is a
  deliberate, reviewed act — `scripts/router_tier_calibrate.py` prints the band
  diff and the tier rows that would move, and `--write` is what actually moves
  it. Never "fix" a routing pin by letting evidence re-draw the ladder.
- **6 derived tables** (`category_levels`, `level_defs`, `model_perf`,
  `model_tier`, `task_profile_requirements`, `task_profiles`) are mirrored
  routing → task-router (they were previously a manual copy step).
- **Snapshot**: `chains/<date>.md` lands in the task-router ns `chains/` plus a
  dated copy in `docs/chains-<date>.md`.
- `commit` does **git add + commit in BOTH namespace repos**. No push from the
  script — the operator/foreman pushes the s3daily remotes.

## 4. Weekly snapshot operator one-liner

For weeks where running the full loop is unnecessary but the chains record must
exist:

```bash
cd task-router
~/.hermes/venvs/board/bin/python3 scripts/router_maintain.py snapshot
```

Commit or publish any optional namespace mirror through its own documented
repository workflow. The router maintenance command does not push this source
repository.

Decision (AC2): a documented operator command, not a cron, keeps snapshot
creation explicit and avoids cron-context publish complexity.

## 5. Quota policy review

State file: the deployment-configured `quota-state.json`.

GATED entries as of 2026-08-27:

| provider   | reason                                                                                     |
|------------|--------------------------------------------------------------------------------------------|
| grok-build | "pool size UNPUBLISHED (R-09) — premium-only until measured by pilot ledger"                |
| crof       | "wrapping canary pending (R-10/A10) — inflation 328x measured, mechanism open"              |

Both gates have `window_exhausted false` and `concurrency_free false`.

Policy: GATED pairs are excluded at resolve time by the breaker/resolver — the
resolver hops past them and reports the reason.

Review triggers:

- **grok-build** — re-evaluate when pilot-ledger data measures the pool size.
- **crof** — re-evaluate when the wrapping canary (A10) closes.

Review verdict 2026-08-27: both reasons current; no state change; next review
on either trigger.

## 6. Fail-open doctrine

`router_spawn.py` and `router_maintain.py` never block the scheduler or the
maintenance loop on spot-check errors: any failure → warning + continue (for
`router_spawn.py`: `{"error": ...}` + exit 0).

## 7. Health surfaces for this pipeline

The registry this document maintains is exposed for probing:

```bash
curl -s http://127.0.0.1:9092/health | jq '{registry, registry_age, gate}'
```

- `registry` — data freshness: newest `valid_from` date in `models.jsonl`.
- `registry_age` — file freshness: `mtime` of `registry.json`, the newest
  table it is compared against, `lag_s`, and the freshness verdict (the same
  predicate as `router validate`'s `freshness` check, content tiebreak
  included). A large `lag_s` with `content_match: true` is seed write
  ordering, **not** staleness.
- `gate` — the full `router validate` verdict, so a maintenance run that
  broke the profiles/requirements/state plane shows up on the same probe.

Both listeners (`:9092` fleet API, `:9391` classified proxy) serve it. Full
contract, the :9391 purpose, and the canary probe recipe:
`docs/health-plane.md`. Re-seed after a red `freshness` or
`registry.exists` and the probe clears itself — nothing is repaired silently.
(The opt-in exception is `router validate --heal`, TR-108: the caller — a
refresh-cron RESUME block, not the monitor — explicitly arms the re-seed.)

## 8. Policy-gate coverage: quota-state.json vs the registry (TR-203)

Two different planes live in `quota-state.json`, with deliberately opposite
failure semantics:

- **Plan-window gates (`quota_exhausted`, TR-060) are fail-OPEN.** A provider
  with no `quota_exhausted` entry — or an unreadable/malformed section — is
  simply not plan-gated: a PRESENT row with `status: open` passes through, and
  loader errors never raise. These gates expire by themselves (`reset_at`);
  absence of a gate means "no plan window is known to be exhausted".
- **The `providers` section is fail-CLOSED (TR-203).** A provider id from
  `data/tables/providers.jsonl` with NO row in `providers` is EXCLUDED from
  every chain with the self-explaining code
  `policy-gate-missing-row: provider not listed in quota-state.json`
  (primary chain) and skipped in the fallback-lane path. The pre-TR-203
  behavior (silent pass-through on absence, ccce1f2/443b746) routed fresh,
  typo'd, and mirror providers with no policy decision at all.
  **TR-345:** when the FILE itself is absent the exclusion (and the payload)
  say so instead — `policy-gate-no-state-file: no quota-state.json at <path>`,
  plus `quota.present=false` naming the exact path — because blaming a missing
  ROW in a file the install never received sent operators chasing a policy
  plane that did not exist. An explicitly isolated `ROUTER_STATE_DIR` now
  bootstraps its own all-OPEN starter on first run, seeded from the registry's
  provider set (which can include providers the committed table omits).

Exemptions: a provider whose silence is deliberate (archived gateway alias,
contributor tier that never routes) is listed in the file's top-level
`intentionally_ungated` array. The mark does NOT open the lane — the provider
stays excluded with the same code; the reason gains
`(marked intentionally ungated)` so the audit and the resolver tell the same
story. Gateway-alias provider ids in the registry (`gw-deepseek`,
`myrouter:zai-glm`) are historical; new gateway lanes must be onboarded as
registry-native providers with a quota-state row.

### Onboarding rule

When onboarding a new provider or a mirror/second account, you MUST add it to
`quota-state.json` with `status: open` (and a reason naming the audit that
admitted it). A registry row alone is not enough — without the quota-state
row the lane is excluded `policy-gate-missing-row` on every resolve.

### The audit + the gate

- `scripts/policy_gate_audit.py` — one row per registry provider
  (`ok` / `GATED (status)` / `policy-gate-missing-row` / `intentionally-ungated`),
  exit 0 only when no undocumented gaps remain. Read-only.
- `tests/test_policy_gate_coverage.py` — the same predicate as a test against
  `router_spawn.MR`'s file (override with `ROUTER_STATE_DIR`); fails naming
  the missing providers, and rejects `intentionally_ungated` entries that
  name ids absent from the registry.
- `tests/test_policy_gate_missing_row.py` — the resolver-side regression
  battery (both chains, the exemption wording, the TR-142 code vocabulary).

The fail-CLOSED policy plane coexists with the section-6 fail-open doctrine:
spawn ERRORS still never block the scheduler (`{"error": ...}` + exit 0);
only the presence/absence of a policy row decides routability.

## 9. Carrier-catalog refresh: presets on the daily loop (TR-167)

Every vendor catalog preset in `data/catalogs/<id>.json` is imported by the
model-router-refresh cron's pre-run script
(`scripts/router-data-quality.sh` → `scripts/router_catalog_refresh.py`),
right after the models.dev sync. Adding a carrier = dropping one preset file;
no prompt or script edit.

Per preset the sweep reports the diff against the registry (new lanes, price
moves, catalog removals) and, on `--apply` (what the cron runs), files the
PRICED new lanes into `models.jsonl` via `router_provider_import`'s rules —
plan multipliers, sticker tables, price-scale and preview-merge semantics all
live in the preset/importer, not here. A net-new lane the catalog + preset
cannot price is HELD: reported loudly by name, never appended (an unpriced
lane is invisible to every price-ordered chain and counts as unexplained null
debt, TR-201). The hold is per lane — priced siblings file normally. Once the
lane is priced (plan terms / sticker / models.dev) the next run files it
automatically; to leave it unpriced deliberately, record why in
`model_notes.jsonl`.

Manual run:

```bash
cd task-router && ~/.hermes/venvs/board/bin/python3 scripts/router_catalog_refresh.py            # dry-run
cd task-router && ~/.hermes/venvs/board/bin/python3 scripts/router_catalog_refresh.py --apply    # file lanes
```

One unreachable carrier reports `[<preset>] ERROR: …` and exits 1 (TR-024);
the pre-run script continues so the gap report and the agent's research
context still generate. Probe rows are ensured idempotently and carry
`key_env` only — never a key value.

## 10. Weekly research lane: scan-with-diff gap filing (TR-409)

The weekly research lane (board rows TR-217/218/219) owns model-catalog
freshness. Its gap step is one command per scanned family:

```bash
cd task-router && ~/.hermes/venvs/board/bin/python3 scripts/router_lane_scan.py \
  --family gpt-6.1-sol --output-json /tmp/lane-gaps.json
```

The destination flag is `--output-json` (`-` sends the JSON to stdout and the
human report to stderr, so a filer can pipe it). The payload is the machine
contract: `gap_count` plus `gaps[]` entries of `{provider, model, preset}`,
where `provider` is the registry key the `models.jsonl` rows are keyed on and
`model` is the catalog id with no registry row.

Filer duties — this is why the step is a cadence item and not a report:

1. Run the scan once per family the week cares about. The lane default is
   `gpt-6.1-sol`; any second family needs its own `--family` invocation.
2. File **one boardctl row per gap family** — never one row per model id. The
   row names the family and carries that family's `gaps[]` slice as evidence.
3. A model released after an import must never stay invisible for a full week:
   when the scan reports 0 gaps, record that (with the payload's `scanned_at`
   stamp) in the lane's evidence note instead of staying silent.

The scan writes nothing into the registry and never files rows itself.
`--models PATH` diffs against an alternate registry file, which is how the gap
arm is red-proved — drop a row from a scratch copy and the entry appears —
without mutating `data/tables`.

Host-plane remainder: the lane's cron prompt lives in `~/.hermes/cron`, not in
this repo. When that prompt is next edited it must cite this section and the
command above; until then the filer executes this section by hand.
