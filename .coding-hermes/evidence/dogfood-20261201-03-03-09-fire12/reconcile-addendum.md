### fire 12 addendum 2 — sibling product commit landed after the battery; AC pins re-derived

A sibling lane landed `7ea10444` ("data(router): 12-01 arrivals gating +
xkiro retire completion + fixture re-pins") while the battery was running.
It is a PRODUCT-allowlist commit (20 paths: `data/lifecycle.jsonl`,
`data/null_reasons.jsonl`, `data/state/seed_cache/manifest.json`, nine
`data/tables/*.jsonl`, seven tests) and is an ancestor of the receipt tip
`174d1572` (HEAD == origin/main, parity 0 0). This addendum corrects the
fire-12 entry; that entry stays unedited.

Consequences:
- The battery tested `76c21064`, not `174d1572`. The fresh-install cell is PASS
  for the install inputs (pyproject/setup unchanged) and the installed
  executable drove a real resolve, but the tests cell ran on pre-`7ea10444`
  data/tests. **Current-tip install/test surface is UNVERIFIED** — not silently
  inherited, and no second battery was launched (tick budget, host load 20–30,
  prior suite 38 min).
- AC pins re-derived at `174d1572`: `TR-1000976681059311` and
  `TR-1000976681059315` are now **SATISFIED in the committed tree** (xkiro
  archive=true valid_to=2026-11-30 with plan "DROPPED …"; xkiro-2 archive=true
  valid_to=2026-11-16; resolver predicate gives 0 unretired child rows for
  both), though both rows remain pending for their owner to close. `PERF-5`,
  `TR-1000976681059314`, `QA-TASKROUTER-14` and `TASKROUTER-DOGFOOD-1` remain
  open with their anchors unchanged.
- Board at `174d1572`: 618 rows / 618 distinct ids / 0 duplicates / 181
  pending / 1225 events. Rows filed by this fire: 0.
- Perf: the seed numbers were taken on the `645844ce` tree; `7ea10444` changed
  the data inputs, so they are not a current-tip number. No new PERF row.

Full reconciliation:
`.coding-hermes/evidence/dogfood-20261201-03-03-09-fire12/post-battery-reconciliation.txt`.
