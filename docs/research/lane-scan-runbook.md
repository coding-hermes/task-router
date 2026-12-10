# Weekly research lane — lane-scan runbook (TR-409)

The weekly research lanes (board rows `TR-217` / `TR-218` / `TR-219`, filed
weekly as `TR-414` / `TR-415` / `TR-416`) are the only recurring surface that
notices a model a provider already serves but our registry has never imported.
Before TR-409 that check was a hand-run script whose output lived in prose; the
runbook below makes it a two-command procedure with a machine-readable record.

## What the filer runs (model-data lane, TR-217 / TR-414)

```bash
# 1. scan every carrier preset for registry gaps in the scanned family(ies)
python3 scripts/router_lane_scan.py --family gpt-6.1-sol \
    --output-json data/state/lane_scan/latest.json

# 2. cheap CI/inspection leg — the count only
python3 scripts/router_lane_scan.py --family gpt-6.1-sol --gap-count-only
```

Exit code is 0 whether or not gaps exist: the scan REPORTS, it never enforces
and never files. Filing is the lane's job.

## What the filer files

Read `data/state/lane_scan/latest.json`, not stdout:

- `gaps[]` — one entry per `(provider, model)` the live catalog serves and
  `data/tables/models.jsonl` does not carry
  (`kind="missing_from_registry"`, plus a `row_candidate` object).
- `failed_presets[]` — presets whose catalog did not answer. **A failed preset
  is a missing measurement, never a clean diff.** Re-run that preset alone
  (`--preset <id>`) or record the outage on the lane row; do not report "no
  gaps" for a family whose catalog never answered.
- `presets[]` — per-preset `added` / `removed` id sets for the audit trail.

File **one boardctl row per gap family** (e.g. one row for `gpt-6.1-sol` on
`xkiro` + `xkiro-2`, not one row per id), quoting:

- the provider/model pair(s) and `generated_at` from the payload,
- the preset's catalog answer (id count) as the serving evidence,
- the registry check that the id is absent (`grep -c '<model>' data/tables/models.jsonl`).

Row shape: `type=task`, `priority` P1 when the model is on an enabled lane,
`complexity` 1–2, acceptance naming the import + a price-with-provenance-or-
explicit-NULL requirement (the TR-246 standard: no silent blank).

## Red-proof of the gap arm (how to re-verify the detector fires)

```bash
cp data/tables/models.jsonl /tmp/scratch-models.jsonl
# drop one row for the family under test, then:
python3 scripts/router_lane_scan.py --family gpt-6.1-sol \
    --registry /tmp/scratch-models.jsonl --output-json /tmp/gap.json
jq '.gap_count, .gaps[0]' /tmp/gap.json     # must be 1 and name that model
```

The committed test `tests/test_router_lane_scan.py` pins the same property
offline (no network): a row dropped from a scratch registry produces exactly
one structured gap entry, and a catalog that raises is reported as a failed
preset with an empty diff.

## Not automated (declared, not hidden)

Nothing schedules this scan yet: it runs when the weekly research lane runs.
`derive_projects_seed.py` / `router_seed.py` have no cron reference, and the
same is true here — wiring `--gap-count-only` into a scheduled leg is a
fleet-plane change (scheduler lane config), not a repo change, and is tracked
separately on the board (TR-409 AC2 remains the fleet-plane half).
