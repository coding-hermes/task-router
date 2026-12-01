# Run 49, fire 7 — pin decay verification (no new product arm)

Tick `task-router-dogfood-2026-11-30-22-01-19`, seventh delivery. Tested HEAD
`2dc26201e6c92f8f168b6a80af017201767fc94c` (`HEAD == origin/main`, 0 ahead /
0 behind after `git fetch`). Consumer tree: the fire-5 `git archive` extraction
at `4abcd527c9981cb3cbf11de4a20f68519f11cf41` under
`/home/kara/.hermes/cache/scratch/tr-df-20261201-f5` (venv `3.14.5`, editable
install, seeded registry), reused unchanged as the control arm.

## Why this fire does not re-walk the product

`git diff --stat 7bfd4e88..HEAD` touches exactly two paths,
`.coding-hermes/dogfood-log.md` and
`.coding-hermes/evidence/dogfood-20261201-run49-fire6/push-verify-records-7bfd4e88.txt`
— a records-only delta, product byte-identical. Fire 6 already completed the
last untouched documented surface for this tick (`router decide`, ACP-ROUTER-001)
and left no open product clause, so this delivery is a provenance + decay check,
not another use leg. No install battery was relaunched: fire 2's terminal
battery covers this exact product tree, and a covered leg earns neither a new
battery nor a duplicate skip row.

Dispatch census (re-derived from `agent.log*` with `grep -h -a`, family
`agent.turn_context`, `history=0`): **7** deliveries of this tick label —
17:01:23, 17:46:58, 18:27:27, 18:40:50, 19:01:59, 19:28:39, 19:52:48 local —
all in gateway session `13f1a1e4-0e0e-44db-8af8-a38afc1c443c`, so no foreign
concurrent owner. Model rotation across fires was
`cline-pass/kimi-k3` → `kimi-k3` → `~moonshotai/kimi-latest` → `cline-pass/kimi-k3`
→ `kimi-k3` → `gpt-6.1-sol` → `openai/gpt-5.6-terra`.

**The re-dispatch engine is the scheduler, not the product.** The tick row for
this label is `status=failed`, `spawned_at 2026-11-30T17:01:19-05:00`,
`completed_at 2026-11-30T18:11:26-05:00`, error text verbatim:
`gateway HTTP 502 and exec fallback disabled: gateway POST: HTTP 502: timed out`.
A tick row recorded failed while the session itself runs to completion is what
keeps re-delivering the same label. Owner: scheduler/gateway. The sibling
`task-router-qa-2026-11-30-18-34-35` tick carries the same 502 error text, so
the failure mode is at least lane-family wide, not dogfood-specific.

Lane status at delivery time: all **11** `task-router%` projects present and
`enabled=1` with empty `disabled_at`/`disabled_by` (census had to page
`?limit=500&offset=0/500` — `total=732`, so a single page would have hidden
rows). `task-router-dogfood` cooldown is 259200s. Nothing was parked, nothing
was woken.

## AC-pin decay check — every pending row run 49 filed

| Row | Pin re-derived at this tree | Verdict |
|---|---|---|
| `TR-1000976681059311` (P1) | committed `data/tables/providers.jsonl` still carries `xkiro` with `archive=false`, `valid_to=null`; `spawn --profile P1_CODING` still heads `xkiro/openai/gpt-6-luna`; the owner's 2026-11-30 retirement is STILL uncommitted (`git status` shows `data/tables/providers.jsonl` + `models.jsonl` modified, `archive=true`, `valid_to=2026-11-30` only in the working tree) | **LIVE** |
| `TR-1000976681059312` (P1) | shipped manifest `derivation_fingerprint` is still `8505e3b90c90fc76…`, `source_hash` still `e91747871b47…` at HEAD | **LIVE** (not re-derived end-to-end this fire — the derivation itself costs ~90 s; the row's own fire-4/5 measurement stands and the manifest is byte-identical) |
| `TR-1000976681059313` (P2) | `circuit record-failure nosuch-provider nosuch-model "bogus probe fire7" --class api_down` → **rc 0**, prints `OPEN nosuch-provider/nosuch-model … 1 consecutive failures, cooldown 1800s, open until 2026-12-01T01:35:45+00:00; provider breaker withheld: 1/2 pairs failing — majority not met`; `circuit status --json` renders the phantom pair first-class and the provider-majority block computes `"provider": "nosuch-provider", "failing_pairs": 1, "total_pairs": 2`; the pair is persisted in `circuit-state.json` | **LIVE** |
| `TR-1000976681059-1` (P2) | `router estimate P1_CODING --format text` rc 0 ends `chain total (all 22 priced hops): $5.8550 · payg 2 · subscription 19` — the breakdown accounts for 21 of the 22 hops it calls "all", and hop 2 (`deepseek-duckbrain-sync/deepseek-flash`, billed `unknown`) is one of the omitted; JSON `totals` carries `unknown_billing_hops: 1` | **LIVE** |
| `PERF-4` (P3) | un-bootstrapped `decide` (committed probe_nokey harness, scratch copy, fresh empty state dir): rc 1 `RECEIPT_KEY_UNAVAILABLE` in **1.1292 / 0.7751 / 0.7138 s**; control `INVALID_REQUEST` short-circuit in **0.1226 / 0.2296 s**; never created a key or a `decision-receipts/` dir | **LIVE** (same order defect: the refusal pays for full chain resolution first) |
| `PERF-1` / `PERF-2` / `PERF-3` | mechanism rows (per-hop ledger re-parse; whole-ledger re-parse; cold seed derive) — cited anchors unchanged this fire; **not re-measured** (no product delta, and re-measuring the seed derive costs ~90 s of shared host) | **unchanged, not re-derived** |
| `QA-TASKROUTER-14` (P2) | the row's premise is CPython **3.12.3**-specific (`::ffff:127.0.0.1`.is_loopback is False there). This host's interpreter answers **True** on 3.14.9, so the defect is not reproducible here and the row's population claim is untested by this fire | **open, not reproduced here** |
| `TR-1000976681059309` (P3) | see below | **ALREADY SATISFIED IN-TREE** |

## The finding: `TR-1000976681059309` is already fixed in-tree

The row asks that a fresh home stop excluding `deepseek-duckbrain-sync` with
`policy-gate-missing-row`, and states its own fix criterion: *"Fix when a fresh
home shows zero policy-gate-missing-row exclusions for registry-known
providers."*

The committed code already implements exactly that, and names the row id in the
comment: `scripts/state_dir.py:226-245` defines `model_provider_ids()` —
*"Providers named ONLY by the registry's models table (TR-1000976681059309)"* —
and `bootstrap_quota_state()` (`scripts/state_dir.py:248+`) unions that set via
its `provider_ids_list` argument, so the first-run sample is seeded from
`models.jsonl` providers as well as `providers.jsonl` rows. Note
`deepseek-duckbrain-sync` has **0** rows in the committed `providers.jsonl` and
**1** row in `models.jsonl`, so the table-only seeding the row describes could
never have included it.

Behavioural repro on a genuinely empty state dir (`$FRESH/state` file count 0,
empty `HOME`/`TASK_ROUTER_HOME`):

- `router spawn --profile P1_CODING --format json` → **rc 0**
- `policy-gate-missing-row` occurrences: **0**
- hop 2 is present and routable: `deepseek-duckbrain-sync/deepseek-flash`
- the bootstrap file's own note is still `first-run bootstrap: all providers OPEN; edit to gate`
  and now contains a `deepseek-duckbrain-sync` entry

So the row's acceptance criterion is met at this tree and the row is a stale
record, not dispatchable work. Evidence:
`f7-fresh-spawn.json`, `tr-df-f7-fresh.sh`.

**Residual, deliberately NOT filed as a row.** The same lane still prices as
`"billing": "unknown"` with `plan: null` because it has no `providers.jsonl`
lifecycle row (0 rows at HEAD vs 1 `models.jsonl` row), and the estimate text
shows `(all 22 priced hops) … payg 2 · subscription 19`. That billing-count
reconciliation is already owned by `TR-1000976681059-1`; the lifecycle-metadata
gap is a different mechanism but the product models `unknown` billing as a
legitimate state (`unknown_billing_hops` is a first-class JSON field, and the
per-hop text line does print `unknown`). No user-visible lie, no new row.

## The ci-act clause: narrowed, still UNVERIFIED (and why)

Prior fires carried "`ci-act` remains UNVERIFIED" without evidence. This fire
attempted the cheap end of it:

- `act --list` → rc 0: one job `test` / workflow `ci` / `ci.yml`, events
  `push,pull_request,workflow_dispatch`
- `act -n push --pull=false` → **rc 0**, binds all 18 stage entries end to end
  (Set up job → `actions/checkout@v4` → state plane → `setup-python@v5` →
  install deps → seed registry → full test suite → guard parity → fresh-clone
  smoke → registry integrity → null-debt invariants → chain-diversity gate →
  TR-251 boundary gate → TR-251 evidence replay → outcome_probes → proxy
  harness guard → Post → Complete job), `*DRYRUN* … 🏁 Job succeeded`
- runner image `catthehacker/ubuntu:act-latest` **is present locally**, so no
  multi-GB pull is required

What was NOT done: executing the job. `ci.yml`'s `test` job runs the full pytest
suite and then `scripts/gitreins-guard-tests.sh` **re-runs pytest** (the file's
own header measures ~917 s per suite, ≈32-40 min for both, 75-min job timeout),
and the host was at **loadavg 36.06/35.51/38.99 on 16 cores** at probe time. A
2× full-suite execution there is neither cheap nor safe (it competes with every
sibling lane, and CI has been cancelled at the 75-min cap twice). So the clause
stays UNVERIFIED at EXECUTION, with the failure surface now bounded: the
workflow parses, every step binds, the image exists, and the blocker is runtime
budget on this host, not structure. `gh` is unauthenticated on this box, which
is also why the repo's pre-push gate prints `CI GATE: SKIP — CI state unknowable`.

## Rig disclosures (defects in this fire's own probes, not the product)

1. `router decide --request-json '…'` → rc 2 usage dump: **my** invented flag.
   The documented flag is `--request PATH` (`decide --help`); re-run with the
   committed `request.json` gave the real measurement above. Not a product
   finding.
2. My first board census reported "4 duplicate ids" by counting the `.id` field
   across `tasks.jsonl` **and** `events.jsonl` in one pass. Per-file recount:
   `tasks.jsonl` 610 rows / 610 distinct ids / **0 duplicate ids**;
   `events.jsonl` 1190 ids / 0 duplicates. The 4 hits were task ids carried in
   event rows. No board-lint duplicate exists.
3. `QA-TASKROUTER-14`'s `ipaddress` probe ran on the system interpreter
   (3.14.9), not the consumer venv (3.14.5) and not the row's 3.12.3 — so it
   neither confirms nor refutes that row.

## Verdict

**PROVENANCE-CLEAN, zero new rows.** The product surface is unchanged since
fire 6's arm; all live pins still hold; one pending P3 row
(`TR-1000976681059309`) is already satisfied in-tree and should be closed rather
than dispatched. No product code, board-row status, visibility, permission or
credential change was made by this fire.

Evidence: `.coding-hermes/evidence/dogfood-20261201-run49-fire7/`
(probe scripts plus every captured output; `f7-summary.json` carries the
machine-readable timings).
