#!/usr/bin/env python3
"""probefix_retract_false_ids.py — remove auto "id fixes" whose evidence was not
an id error (2026-12-11).

WHY
---
Before the scope fix in router_probefix.py, the scanner classified failures with
a bare substring regex (r'404|400|...'). Bodies of capacity/billing/auth
failures carry digits that match it — request-id uuids, `team_id=1400185462058...`,
'Plan quota exhausted (1400 USD)' — so those rows entered the resolution path
and the version-rename rule wrote "fixes" out of billing outages:

    meta-model  muse-spark-1.2-contributor -> muse-spark-1.3-contributor   (HTTP 402)
    meta-model  muse-spark-1.3-contributor -> muse-spark-1.2-contributor   (HTTP 402)
    xkiro       openai/gpt-5.6-terra       -> openai/gpt-6.1-terra         (HTTP 429)
    ollama-cloud deepseek-v4.1-flash:1017  -> deepseek-v4-pro:0813         (HTTP 429)
    commandcode-2/… muse-spark-1.2 <-> 1.3, Qwen3.8 <-> 3.7                (HTTP 400 credits)

probe_fixes.jsonl is not a report — router_wire_ids.py rewrites the id sent
upstream from it (last row wins), so a false row changes dispatch. The fix in
the scanner stops NEW false rows; this verb retracts the ones already written.

WHAT IT DOES
------------
For every probe_fixes.jsonl row with source == 'auto' whose recorded error is
classified NOT-an-id-error by router_probefix.classify_id_error():
  * the row is removed (all other lines are preserved byte-for-byte — the table
    is an append-only ledger written by the hourly probe; never reformat it),
  * one audit row is appended to <data>/probe_retractions.jsonl — NEXT TO the
    tables dir, never inside it (data/tables/*.jsonl is the registry sidecar
    inventory) — carrying (provider, model,
    retracted fix_to, the evidence, the classification reason, ts) so the
    removal is greppable forever — the table itself stays append-only for the
    probe, and its git history keeps the original rows.

Rows from a verified source ('cron ...', 'live ...', battery verdicts) are NOT
touched: a human/agent measured those, and a false one needs a human correction.

Default is a dry run. `--apply` writes. Idempotent: re-running finds nothing.

Exit codes: 0 always (pipeline step). Use --apply to write.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from router_probefix import classify_id_error  # noqa: E402

DATA_DIR = os.environ.get('ROUTING_DATA_DIR',
                          os.path.dirname(os.path.dirname(os.path.realpath(__file__))) + '/data/tables')
FIXES = 'probe_fixes.jsonl'
# Audit ledger lives NEXT TO the tables dir, not inside it: every *.jsonl under
# data/tables/ is a registry sidecar (seed inputs + the table-inventory contract
# in tests/test_regression.py), and a retraction log is neither.
AUDIT = os.path.join(os.path.dirname(DATA_DIR), 'probe_retractions.jsonl')


def _error_of(reason: str) -> str:
    """'auto-fixed on <error> — <to> matched in <via>' -> <error>."""
    prefix = 'auto-fixed on '
    body = reason[len(prefix):] if reason.startswith(prefix) else reason
    return body.rsplit(' — ', 2)[0] if ' — ' in body else body


def select(lines, data_dir=DATA_DIR):
    """-> (keep_lines, retracted: list[dict]) preserving original line text."""
    keep, retracted = [], []
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            keep.append(raw)
            continue
        try:
            row = json.loads(stripped)
        except Exception:
            keep.append(raw)
            continue
        if row.get('source') != 'auto' or not row.get('fix_to'):
            keep.append(raw)
            continue
        err = _error_of(str(row.get('reason') or ''))
        is_id, why = classify_id_error(err)
        if is_id:
            keep.append(raw)
            continue
        retracted.append({'provider': row.get('provider'), 'model': row.get('model'),
                          'retracted_fix_to': row.get('fix_to'), 'error': err,
                          'reason': f'retracted {why}: the evidence was not a model-id '
                                    'error, so the rename it produced was never observed',
                          'original_ts': row.get('ts'),
                          'ts': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                          'source': 'retraction-2026-12-11 (scope fix: status+body classifier)'})
    return keep, retracted


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--apply', action='store_true', help='write the retraction (default: dry run)')
    args = ap.parse_args(argv)

    path = os.path.join(DATA_DIR, FIXES)
    if not os.path.exists(path):
        print(f'retract: no {path} — nothing to do')
        return 0
    with open(path) as f:
        lines = f.readlines()
    keep, retracted = select(lines)
    if not retracted:
        print(f'retract: {len(lines)} probe_fixes row(s), none to retract '
              '(every auto fix is backed by an id-shaped error)')
        return 0
    for r in retracted:
        print(f"  RETRACT {r['provider']} {r['model']} -> {r['retracted_fix_to']}: "
              f"{r['reason'].split(':')[0]}")
    if not args.apply:
        print(f'retract: DRY RUN — {len(retracted)} row(s) would be removed from {FIXES} '
              f'and recorded in {AUDIT} (rerun with --apply)')
        return 0

    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        f.writelines(keep)
    os.replace(tmp, path)
    with open(AUDIT, 'a') as f:
        for r in retracted:
            f.write(json.dumps(r) + '\n')
    print(f'retract: removed {len(retracted)} false auto-fix row(s) from {FIXES}; '
          f'audit appended to {AUDIT}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
