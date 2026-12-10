# TR-409 lane-gap triage — 2026-12-10 (card `t_b8a04bbe`)

Triage of the 48 catalog-vs-registry gaps the structured lane scan files
(`scripts/router_lane_scan.py --family "" --output-json`,
payload `lane-scan-gaps-20261210T0900Z.json`, commit `ea54882e`).

Governing surface: `docs/research/lane-scan-runbook.md` — the scan REPORTS, the
filer files. Machine-readable result: `TR-409-lane-gap-triage-2026-12-10.json`
(same directory).

## Result

| verdict | count | treatment |
|---|---|---|
| `imported` | 8 | live chat probe 200 + price with provenance → new `models.jsonl` rows |
| `carrier-down` | 24 | xkiro / xkiro-2 origin 521 on the id AND the live control → no-row, re-probe |
| `seat-quota` | 5 | HTTP 429 on the id AND the live control (opencode-go monthly, commandcode credits) → no-row |
| `tee_rail` | 5 | probed 200; TEE rail of an already-carried id → alias/arrivals-gating precedent |
| `embedding` | 3 | no `/embeddings` endpoint on the lane (404) → not a chat lane |
| `image` | 1 | image-output SKU (catalog `output_modalities` includes image) → TR-035 |
| `meta-route` | 1 | `openrouter/auto-code`: pricing `-1`, no published rate → HELD-lane rule |
| `privacy-gate` | 1 | `beam-contributor`: HTTP 400 "every provider serving this model trains on request data" |

Re-scan after the imports: **gap_count 48 → 40**, 0 failed presets, and every
one of the 40 residue ids carries a dated `model_notes.jsonl` no-row entry, so
the next weekly scan re-reports nothing as news.

```
python3 scripts/router_lane_scan.py --family "" --output-json /tmp/after.json
# gap count: 40 (failed presets: 0)
```

## The control experiment (why 29 of the 48 are NOT model verdicts)

A refusal on one id is only a model verdict if the carrier answers something
else at the same moment. Each refusing class was probed together with a model
the registry carries as LIVE for that provider:

| provider | control id | result | therefore |
|---|---|---|---|
| xkiro | `openai/gpt-6.1-terra`, `openai/gpt-6-luna` | HTTP 521 `error code: 521` | carrier origin down → all 24 xkiro/xkiro-2 gaps are a MISSING MEASUREMENT |
| opencode-go-2 | `glm-5.3-flash`, `mimo-v2.6-flash` | 429 `GoUsageLimitError` "usage limit reached (monthly, resets in 4d 22h)" | seat exhausted → the 3 classifier 429s are the seat, not the models |
| commandcode | `deepseek/deepseek-v4-flash` | 429 `insufficient_quota` | paid entitlement gone → the 2 paid 429s are the seat |
| openrouter | `deepseek/deepseek-v4-flash` | 200 | carrier healthy → the 6 openrouter answers are real |

The scan's own xkiro catalog fetch still succeeded (public `/models` answers
while the chat origin is down) — a fresh instance of the TR-035 lesson the card
opens with: the catalog LISTS ids, it does not prove a chat call answers.

## The 8 imports

Price provenance, not a guess (TR-246):

- `opencode-go-2` / `muse-ember-1.1-free`, `subq-savant-1.4-free` — the carrier
  catalog publishes `cost.text.input.price=0` / `output.price=0` and
  `go.training=false`, `go.zdr=false`; context 1,048,576 / 4,194,304; canonical
  ids `meta/muse-ember-1.1` and `subquadratic/subq-savant-1.4` recorded.
- `openrouter` / `meta/muse-ember-1.1:free` — live `/api/v1/models` carries
  `pricing.prompt=0`, `completion=0`, context 1,048,576.
- `commandcode` / 5 `:free` ids (`meta/muse-ember-1.1:free`,
  `recursive/flint-v1.1:free`, `reflection/beam-contributor:free`,
  `stealth/crux-alpha:free`, `subquadratic/subq-savant-1.4:free`) — the carrier
  catalog publishes `context_length` but **no cost fields at all**.

All eight carry `normalized_price = NULL` on purpose, with the rate recorded in
`price_evidence` and a `window-cost-pending` (TR-070) stamp in
`null_reasons.jsonl` on each of the four price columns. Two reasons, both
enforced by tooling rather than taste: the carriers publish no billable window
rate for a free promo rail, and `router_usability_gate.classify()` scores a
live **priced** lane with no category tier as a `never_measured` TR-369 defect —
promoting a $0 to `normalized_price` before any tier measurement exists would
have raised the defect count, which `scripts/model_data_commit_gate.py` refuses
(the ratchet went 3 → 0 once the three $0 values were moved back to NULL). A
NULL price also keeps these rails out of chain ordering, which is the correct
state for a lane nobody has measured.

Each of the eight also carries a `model_notes.jsonl` **lane exception** row: the
commit gate refuses a new live lane with neither a measurement nor a stated
reason, and that row is the stated reason (probe evidence + the pending tier
measurement + why the price is NULL).

The commit gate was the check that caught this: the first draft priced three
rails at $0.0 from the carrier catalog and the gate answered
`COMMIT BLOCKED — usability ratchet: defects would rise to 3 (ceiling 0)`. The
lesson is in the gate's own text — "evidence is not tradeable against new lanes".


Every new row is stamped `archive=false` so the NULL census AC4 metric stays at
0 (`python3 scripts/data_null_census.py --fail-on-unexplained` → exit 0).

## Why the `:tee` rails were not registered as model rows

They answer 200 and the catalog is priced, so the temptation is to import them.
The 2026-12-06 TEE-rail precedent (`model_aliases.jsonl`:
`deepseek-v4.1-flash-1017:tee`, `glm-5.3-flash:tee`) registers a TEE rail as an
ALIAS of the base id, arrivals-gated, because it is the same weights on a
confidential-compute rail. That is an owner-ruling question ("should TEE rails
be chain-selectable?"), not a filer decision — the four qwen/ergo/gemma TEE ids
are documented as a no-row with that exact citation, ready to become alias rows.

## Declared, not hidden

- **xkiro registry state is internally inconsistent.** 22 `xkiro` rows are LIVE
  while the anthropic family carries a 2026-11-30 "carrier dropped" lifecycle
  note, and `xkiro-2` carries a 2026-11-16 carrier-death archival plus 12 legacy
  LIVE rows. Today's 521 makes the disagreement un-resolvable by measurement:
  nothing was imported for either seat. Whoever next owns xkiro should reconcile
  "carrier retired" against "22 live rows" in one pass.
- The 5 `:free` commandcode ids prove the seat's *free* entitlement answers while
  its paid entitlement is `insufficient_quota` — a split worth watching, since
  the 2026-11-15 note recorded 401 on every shape, so the key has been fixed
  since then.
- Nothing schedules this triage. Scheduling the scan remains the fleet-plane
  half of TR-409 AC2 (`derive_projects_seed.py` / `router_seed.py` carry no cron
  reference either).
