# Dogfood run 49 fire 6 — diagnostics

Tick `task-router-dogfood-2026-11-30-22-01-19`, tested HEAD `e89e217493def435fc17ed621ca3830158dc44e4`.

## Environment

- Consumer: `/home/kara/.hermes/cache/scratch/tr-df-20261201-f5` (git-archive of HEAD, uv venv, editable install, CPython 3.14.5, duckdb 2.0.1), seeded by fire 5.
- `TASK_ROUTER_HOME=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5/home`
- `ROUTER_STATE_DIR=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5/state`
- Host: loadavg 34.47 / 37.70 / 42.65 on 16 cores at measurement.
- Product delta `87eb41a1..HEAD`: zero after excluding `.coding-hermes/`, `docs/dogfood/`, `skills/task-router-usage/`.
- Working tree at close: the six owner `data/` files (uncommitted xkiro retirement drop), this fire's board row, evidence directory, report and log edits.

## Exact command sequence

```bash
VENV=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5/venv/bin
ROOT=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5
EV=/home/kara/task-router/.coding-hermes/evidence/dogfood-20261201-run49-fire6
export TASK_ROUTER_HOME=$ROOT/home ROUTER_STATE_DIR=$ROOT/state

$VENV/router decide --request $EV/request.json --format json          # before key: rc 1, RECEIPT_KEY_UNAVAILABLE
$VENV/router decide --init-receipt-key                                 # rc 0, 32-byte 0600 key
$VENV/router decide --request $EV/request.json --now 2026-12-01T00:45:30Z --format json
$VENV/router decide --request $EV/request.json --now 2026-12-01T00:45:30Z --format json  # byte-identical
$VENV/router decide --verify $EV/receipt-1.json \
  --expect-parent-run dogfood-fire6-run-20261201 --expect-step step-1 \
  --expect-generation 0 --format json                                  # rc 0, ok=true
$VENV/router decide --verify $EV/receipt-1-tampered.json \
  --expect-parent-run dogfood-fire6-run-20261201 --expect-step step-1  # rc 1, DIGEST_MISMATCH + signature invalid
$VENV/router decide --verify $EV/receipt-1.json \
  --expect-parent-run dogfood-wrong-run --expect-step step-1           # rc 1, RECEIPT_IDENTITY_MISMATCH
$VENV/router decide --request $EV/request-extra-field.json --now 2026-12-01T00:45:30Z --format json
$VENV/router decide --request $EV/request-unknown-previous.json --now 2026-12-01T00:45:30Z --format json
```

`request.json` declares `required_levels {reasoning:1, code_gen:1}`, `required_context_limit 100000`, a 64-hex brief digest and one context reference. `--now` makes the same-request re-issue deterministic. The receipt key is not copied anywhere and its bytes are not recorded.

## Results

- Before bootstrap: rc 1, code `RECEIPT_KEY_UNAVAILABLE`, 0 ledger rows, no key, no `decision-receipts/`.
- Bootstrap: 32 bytes, mode `0600`; second call rc 0, same mtime.
- Decision: rc 0, eligible=true, 75 candidates, head `xkiro/openai/gpt-6-luna` at hop 4, `valid_until 2026-12-01T00:50:30Z`, one ledger row.
- Same-clock re-issue: byte-identical receipt, same digest, ledger delta 0.
- Verify: genuine rc 0 / ok=true; tampered rc 1 / ok=false / `RECEIPT_SIGNATURE_INVALID`; wrong parent rc 1 / `RECEIPT_IDENTITY_MISMATCH`.
- Closed contract: extra field rc 2 / `INVALID_REQUEST`; unknown previous route rc 1 / `PREVIOUS_ROUTE_UNKNOWN`; both ledger delta 0.
- Perf: decide 1.0688 s first, 0.9337 s same-clock repeat; verify 0.1146 s. Un-bootstrapped refusal 1.0212/1.0518/1.1094 s warm, 5.4728 s first cold; other refusals ~0.10-0.12 s. Filed `PERF-4`.

## Board validation

`boardctl -C /home/kara/task-router validate` still reports the pre-existing `RESULT: FAIL (465 error(s), 629 warning(s))` on old descending event ids; the full output is `.coding-hermes/evidence/dogfood-20261201-run49-fire6/boardctl-validate.log`. No error references `PERF-4` or line 610; `boardctl show PERF-4` reads the row back, and `board_append.py` reported `APPENDED=1 PRIOR=609 TOTAL=610`.

## Install leg

Inherited from fire 2's terminal battery (agent `e4ba4967`, `bunker-mvp`, snapshot sha-256 `02692d576429606837b44a461b72cdfb7f6277fe95a128101fe2496dbd31da38`): fresh-install OK, tests FAIL only on known `QA-TASKROUTER-14`, `ci-act` UNVERIFIED. Product tree unchanged since that battery; not re-launched, not a silent pass, not a SKIPPED-install-bunker fire.
