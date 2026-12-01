#!/usr/bin/env python3
"""Measure the un-bootstrapped refusal path: how long does it take to be told
that no signing key exists? Read-only; separate empty state dir, no key created."""
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/kara/.hermes/cache/scratch/tr-df-20261201-f5")
EVID = Path("/home/kara/task-router/.coding-hermes/evidence/dogfood-20261201-run49-fire6")
ROUTER = ROOT / "venv" / "bin" / "router"
STATE = ROOT / "state-nokey-fire6"
STATE.mkdir(mode=0o700, exist_ok=True)
env = os.environ.copy()
env["TASK_ROUTER_HOME"] = str(ROOT / "home")
env["ROUTER_STATE_DIR"] = str(STATE)
now = datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
rows = []
for i in range(1, 4):
    start = time.perf_counter()
    proc = subprocess.run(
        [str(ROUTER), "decide", "--request", str(EVID / "request.json"),
         "--now", now, "--format", "json"],
        cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=180,
    )
    elapsed = time.perf_counter() - start
    doc = json.loads(proc.stdout) if proc.stdout.strip() else {}
    (EVID / ("nokey-%d.stdout" % i)).write_text(proc.stdout)
    (EVID / ("nokey-%d.stderr" % i)).write_text(proc.stderr)
    rows.append({
        "run": i,
        "rc": proc.returncode,
        "elapsed_s": round(elapsed, 4),
        "code": doc.get("code"),
        "key_exists": (STATE / "decision-receipt.key").exists(),
        "ledger_dir_exists": (STATE / "decision-receipts").exists(),
    })
out = {
    "surface": "router decide un-bootstrapped refusal",
    "state_dir": str(STATE),
    "now_injected": now,
    "runs": rows,
}
(EVID / "nokey-refusal-summary.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
print(json.dumps(out, indent=2, sort_keys=True))
