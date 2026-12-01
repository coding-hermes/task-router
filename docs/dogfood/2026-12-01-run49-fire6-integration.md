# Dogfood run 49 fire 6 — 2026-12-01 — ACP-ROUTER-001 execution decision

Tick `task-router-dogfood-2026-11-30-22-01-19` (fire 6). Tested commit `e89e217493def435fc17ed621ca3830158dc44e4` (`HEAD == origin/main`, 0 ahead / 0 behind). Product delta since the run-49 tested commit `87eb41a1` is zero: `git diff --name-only 87eb41a1..HEAD -- ':!.coding-hermes' ':!docs/dogfood' ':!skills/task-router-usage'` is empty. Executor: hand-run `coding-hermes-dogfood`; no product code changed.

## Promise

A foreman can mint a canonical, expiring, signed route receipt immediately before execution; the receipt carries the exact ordered chain, exclusions and gate evidence; verification proves both integrity and authentication and binds the receipt to the step in hand; an un-bootstrapped router refuses by name and writes nothing.

## Real use

The already-seeded isolated consumer from fire 5 was used unchanged:

```
TASK_ROUTER_HOME=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5/home
ROUTER_STATE_DIR=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5/state
/home/kara/.hermes/cache/scratch/tr-df-20261201-f5/venv/bin/router decide ...
```

No live routing state, repo visibility, permission, or credential was touched. The receipt key and issue ledger live only in the scratch state dir.

| Step | Result | Evidence |
|---|---|---|
| decide before operator bootstrap | rc 1, code `RECEIPT_KEY_UNAVAILABLE`; no key file and no `decision-receipts/` directory created | `decide-before-init.stdout`, `summary.json` |
| `decide --init-receipt-key` | rc 0; exactly one 32-byte key, mode `0600`; second call rc 0 and leaves the mtime unchanged | `init-key-{1,2}.stdout`, `summary.json` |
| first decision `--now 2026-12-01T00:45:30Z` | rc 0; eligible; 75 candidates; head `{hop:4, provider:xkiro, model:openai/gpt-6-luna}`; `valid_until 2026-12-01T00:50:30Z`; one issuance row | `receipt-1.json`, `summary.json` |
| same request, same injected clock | byte-identical receipt; same `receipt_digest`; zero additional ledger rows | `receipt-2.json`, `summary.json` |
| `decide --verify` with parent+step+generation | rc 0; `ok=true`, `signature_ok=true` | `verify-good.stdout` |
| tampered `head.model` | rc 1; `ok=false`, `signature_ok=false`; problems `DIGEST_MISMATCH`, `RECEIPT_SIGNATURE_INVALID`, `HEAD_MISMATCH` | `receipt-1-tampered.json`, `verify-tampered.stdout` |
| wrong `--expect-parent-run` | rc 1; `RECEIPT_IDENTITY_MISMATCH`, `signature_ok=true` (identity, not integrity, failed) | `verify-wrong-parent.stdout` |
| unknown request field | rc 2; `INVALID_REQUEST`; no ledger row | `decide-extra-field.stdout` |
| unknown `previous_route_digest` | rc 1; `PREVIOUS_ROUTE_UNKNOWN`; no ledger row | `decide-unknown-previous.stdout` |

The decision correctly reports the current xkiro head (`xkiro/openai/gpt-6-luna`), which is consistent with the pending `TR-1000976681059311` (the 2026-11-30 xkiro retirement is still uncommitted). This is corroboration only; the row was not duplicated.

## Performance (Step 2b)

Host loadavg at measurement: **34.47 / 37.70 / 42.65 on 16 cores**, so absolute numbers are inflated.

| Operation | Time | Note |
|---|---|---|
| first successful `decide` | 1.0688 s | new process, registry not in page cache |
| same-clock repeat | 0.9337 s | new process |
| `verify` | 0.1146 s | new process |
| un-bootstrapped refusal, warm | 1.0212 / 1.0518 / 1.1094 s | 3 runs; full chain resolved before key check |
| un-bootstrapped refusal, first cold call | 5.4728 s | same command, no key |
| other request refusals | 0.1175 s `INVALID_REQUEST`, 0.1026 s `PREVIOUS_ROUTE_UNKNOWN` | short-circuit before resolution |

The headline decision is ~1 s warm and is not a finding. The un-bootstrapped refusal is: it pays the full 75-candidate resolution before discovering there is no signing key, so the first setup error costs 5.47 s cold. That is user-feelable and avoidable; filed as `PERF-4` (P3). `scripts/router_decision.py:1325-1343` resolves, `:1506` is the first key load.

## Finding

- **`PERF-4` (P3)** — un-bootstrapped `router decide` resolves the full chain before checking for the receipt key; 5.47 s cold / 1.02-1.11 s warm vs ~0.10-0.12 s for other refusals. Fix: load the key after request/previous-route validation but before registry load/resolve; pin the order with a resolver monkeypatch, not a timing test. Evidence: `.coding-hermes/evidence/dogfood-20261201-run49-fire6/`.

No duplicate row was filed for the xkiro head (`TR-1000976681059311`) or for the receipt-key bootstrap contract, which worked as specified.

## Install leg

Inherited, explicitly: fire 2 harvested the ephemeral battery on the same product tree (agent `e4ba4967` @ `bunker-mvp`, 29 evidence rows, snapshot `/home/kara/.hermes/qa/evidence/task-router/qa-20261130T231922Z`, sha-256 `02692d576429606837b44a461b72cdfb7f6277fe95a128101fe2496dbd31da38`). `fresh-install` was **OK**; `tests` and `ci-pass` failed only on the known `QA-TASKROUTER-14` IPv4-mapped-loopback premise; `ci-act` remains UNVERIFIED (harness-side timeout). This fire is not install-bearing: the only delta since that battery is dogfood documentation, board and evidence. No new bunker launch and no SKIPPED-install-bunker row.

## Verdict

**PROMISING-BUT-ROUGH (surface-scoped).** ACP-ROUTER-001 works end to end: named refusal before bootstrap, a real signed receipt, deterministic same-clock re-issue with no duplicate ledger row, verified authentication, tamper rejection, mandatory step binding, and a closed request contract that refuses unknown fields. The rough edge is the cost and order of the un-bootstrapped refusal (`PERF-4`).

## Left behind

- `PERF-4` on `.coding-hermes/board/tasks.jsonl`.
- `.coding-hermes/evidence/dogfood-20261201-run49-fire6/` (request, receipts, verify outputs, no-key summary, timings, probe scripts, board-append receipt).
- This report, a dogfood-log entry, and a run-49 fire-6 section in `skills/task-router-usage/SKILL.md`.

No code, board-visibility, permission, credential or existing-row status was changed. The six pre-existing dirty `data/` files are the owner's uncommitted xkiro retirement drop and were not touched.
