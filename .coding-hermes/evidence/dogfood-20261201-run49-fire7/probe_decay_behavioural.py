#!/usr/bin/env python3
"""Fire 7: PERF-4 pin re-derivation. Scratch copy of the committed fire-6 harness
(probe_nokey.py) with the evidence dir pointed at this fire, plus a text-mode
estimate probe for TR-1000976681059-1 and an act dry-run for the ci-act clause."""
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/kara/.hermes/cache/scratch/tr-df-20261201-f5")
F7 = Path("/home/kara/.hermes/cache/scratch/tr-df-f7")
EVID = F7 / "ev"
SRC = ROOT / "src"
ROUTER = ROOT / "venv" / "bin" / "router"
STATE = F7 / "state-nokey-fire7"
STATE.mkdir(mode=0o700, exist_ok=True)
REQUEST = Path("/home/kara/task-router/.coding-hermes/evidence/dogfood-20261201-run49-fire6/request.json")

env = os.environ.copy()
env["TASK_ROUTER_HOME"] = str(ROOT / "home")
env["ROUTER_STATE_DIR"] = str(STATE)
now = datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")

summary = {"fire": 7, "consumer_head": (ROOT / "ev" / "head.txt").read_text().strip()}

# --- PERF-4: un-bootstrapped refusal, same harness, three runs ---
rows = []
for i in range(1, 4):
    start = time.perf_counter()
    proc = subprocess.run(
        [str(ROUTER), "decide", "--request", str(REQUEST), "--now", now, "--format", "json"],
        cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=180,
    )
    elapsed = time.perf_counter() - start
    try:
        doc = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except Exception:
        doc = {}
    (EVID / f"f7-nokey-{i}.stdout").write_text(proc.stdout)
    (EVID / f"f7-nokey-{i}.stderr").write_text(proc.stderr)
    rows.append({
        "run": i, "rc": proc.returncode, "elapsed_s": round(elapsed, 4),
        "code": doc.get("code"),
        "key_exists": (STATE / "decision-receipt.key").exists(),
        "ledger_dir_exists": (STATE / "decision-receipts").exists(),
    })
summary["perf4_nokey"] = rows

# control: a request-shape error short-circuits fast (INVALID_REQUEST)
bad = EVID / "f7-request-unknown-field.json"
src_req = json.loads(REQUEST.read_text())
src_req["no_such_field_fire7"] = 1
bad.write_text(json.dumps(src_req))
ctrl = []
for i in range(1, 3):
    start = time.perf_counter()
    p = subprocess.run([str(ROUTER), "decide", "--request", str(bad), "--now", now, "--format", "json"],
                       cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=180)
    el = time.perf_counter() - start
    try:
        dd = json.loads(p.stdout) if p.stdout.strip() else {}
    except Exception:
        dd = {}
    ctrl.append({"run": i, "rc": p.returncode, "elapsed_s": round(el, 4), "code": dd.get("code")})
summary["perf4_control_invalid"] = ctrl

# --- TR-1000976681059-1: text-mode estimate ---
p = subprocess.run([str(ROUTER), "estimate", "P1_CODING", "--format", "text"],
                   cwd=str(SRC), env={**env, "ROUTER_STATE_DIR": str(F7 / "state")},
                   capture_output=True, text=True, timeout=180)
(EVID / "f7-estimate-text.out").write_text(p.stdout)
(EVID / "f7-estimate-text.err").write_text(p.stderr)
summary["estimate_text"] = {"rc": p.returncode, "stdout_bytes": len(p.stdout)}

# --- QA-TASKROUTER-14: is_loopback on this CPython ---
import ipaddress, socket, sys
try:
    is_loop = ipaddress.ip_address("::ffff:127.0.0.1").is_loopback
except Exception as exc:
    is_loop = f"EXC {exc}"
summary["qa14"] = {"python": sys.version.split()[0], "is_loopback_ffff_127": is_loop}

(EVID / "f7-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
print(json.dumps(summary, indent=2, sort_keys=True))
print("---- estimate text ----")
print(p.stdout[:2500])
