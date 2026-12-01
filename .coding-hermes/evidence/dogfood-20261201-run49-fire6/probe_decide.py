#!/usr/bin/env python3
"""Fire-6 real-use probe for `router decide` (ACP-ROUTER-001).

Read-only against the product; writes only under the versioned evidence dir.
"""
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path("/home/kara/.hermes/cache/scratch/tr-df-20261201-f5")
EVID = Path("/home/kara/task-router/.coding-hermes/evidence/dogfood-20261201-run49-fire6")
ROUTER = ROOT / "venv" / "bin" / "router"
HOME = ROOT / "home"
STATE = ROOT / "state"
REQUEST = EVID / "request.json"

env = os.environ.copy()
env["TASK_ROUTER_HOME"] = str(HOME)
env["ROUTER_STATE_DIR"] = str(STATE)
env["PYTHONUNBUFFERED"] = "1"

now = datetime.now(timezone.utc).replace(microsecond=0)
now_s = now.strftime("%Y-%m-%dT%H:%M:%SZ")
ledger_dir = STATE / "decision-receipts"
month_file = ledger_dir / (now.strftime("%Y%m") + ".jsonl")
key_file = STATE / "decision-receipt.key"


def run(args, label):
    start = time.perf_counter()
    proc = subprocess.run(
        [str(ROUTER), "decide", *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    elapsed = time.perf_counter() - start
    (EVID / (label + ".stdout")).write_text(proc.stdout)
    (EVID / (label + ".stderr")).write_text(proc.stderr)
    return {
        "label": label,
        "argv": args,
        "rc": proc.returncode,
        "elapsed_s": round(elapsed, 4),
        "stdout_bytes": len(proc.stdout.encode()),
        "stderr_bytes": len(proc.stderr.encode()),
        "stderr_tail": proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "",
        "stdout": proc.stdout,
    }


def parse_stdout(result):
    text = result["stdout"].strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def ledger_rows():
    if not month_file.exists():
        return 0
    return sum(1 for line in month_file.read_text().splitlines() if line.strip())


summary = {
    "tick": "task-router-dogfood-2026-11-30-22-01-19",
    "fire": 6,
    "surface": "router decide / ACP-ROUTER-001",
    "tested_head": subprocess.run(
        ["git", "-C", "/home/kara/task-router", "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip(),
    "now_injected": now_s,
    "consumer_root": str(ROOT),
    "checks": {},
}

# Pre-state: the isolated state dir must have no operator key and no issuance ledger.
before_key = key_file.exists()
before_ledger = ledger_rows()
summary["checks"]["pre_state"] = {
    "key_exists": before_key,
    "ledger_rows": before_ledger,
    "receipt_dir_exists": ledger_dir.exists(),
}

# 1. A decision MUST refuse before the operator bootstrap, and write nothing.
no_key = run(["--request", str(REQUEST), "--format", "json"], "decide-before-init")
no_key_doc = parse_stdout(no_key)
summary["checks"]["decide_before_init"] = {
    "rc": no_key["rc"],
    "elapsed_s": no_key["elapsed_s"],
    "error_code": (no_key_doc or {}).get("error", {}).get("code") if isinstance((no_key_doc or {}).get("error"), dict) else (no_key_doc or {}).get("error"),
    "key_exists_after": key_file.exists(),
    "ledger_rows_after": ledger_rows(),
    "receipt_dir_exists_after": ledger_dir.exists(),
}

# 2. Operator bootstrap, twice: exactly one 32-byte 0600 key, second call non-destructive.
init1 = run(["--init-receipt-key"], "init-key-1")
st1 = key_file.stat() if key_file.exists() else None
time.sleep(1.05)
init2 = run(["--init-receipt-key"], "init-key-2")
st2 = key_file.stat() if key_file.exists() else None
summary["checks"]["key_bootstrap"] = {
    "first_rc": init1["rc"],
    "second_rc": init2["rc"],
    "first_elapsed_s": init1["elapsed_s"],
    "second_elapsed_s": init2["elapsed_s"],
    "key_exists": key_file.exists(),
    "key_bytes": st1.st_size if st1 else None,
    "key_mode": oct(st1.st_mode & 0o777) if st1 else None,
    "mtime_unchanged_by_second_call": bool(st1 and st2 and st1.st_mtime_ns == st2.st_mtime_ns),
}

# 3. First issuance, plus a same-clock re-issue to test documented idempotence.
decide1 = run(["--request", str(REQUEST), "--now", now_s, "--format", "json"], "decide-1")
doc1 = parse_stdout(decide1)
if doc1 is not None:
    (EVID / "receipt-1.json").write_text(decide1["stdout"])
receipt = (doc1 or {}).get("receipt") if isinstance(doc1, dict) and "receipt" in doc1 else doc1
summary["checks"]["decide_1"] = {
    "rc": decide1["rc"],
    "elapsed_s": decide1["elapsed_s"],
    "error": (doc1 or {}).get("error") if isinstance(doc1, dict) else None,
    "eligible": (receipt or {}).get("eligible"),
    "refusal": (receipt or {}).get("refusal"),
    "head": (receipt or {}).get("head"),
    "candidate_count": len((receipt or {}).get("candidates") or []),
    "exclusion_count": len((receipt or {}).get("exclusions") or []),
    "valid_until": (receipt or {}).get("valid_until"),
    "receipt_digest": (receipt or {}).get("receipt_digest"),
    "key_id": (receipt or {}).get("key_id"),
    "signature_alg": (receipt or {}).get("signature_alg"),
    "ledger_rows_after": ledger_rows(),
}
ledger_after_first = ledger_rows()

decide2 = run(["--request", str(REQUEST), "--now", now_s, "--format", "json"], "decide-2-same-clock")
doc2 = parse_stdout(decide2)
if doc2 is not None:
    (EVID / "receipt-2.json").write_text(decide2["stdout"])
receipt2 = (doc2 or {}).get("receipt") if isinstance(doc2, dict) and "receipt" in doc2 else doc2
summary["checks"]["decide_2_same_clock"] = {
    "rc": decide2["rc"],
    "elapsed_s": decide2["elapsed_s"],
    "byte_identical": (EVID / "receipt-1.json").read_bytes() == (EVID / "receipt-2.json").read_bytes(),
    "receipt_digest": (receipt2 or {}).get("receipt_digest"),
    "ledger_rows_after": ledger_rows(),
    "ledger_delta": ledger_rows() - ledger_after_first,
}

# 4. Verify the genuine receipt, with the mandatory binding.
verify_good = run(
    ["--verify", str(EVID / "receipt-1.json"),
     "--expect-parent-run", "dogfood-fire6-run-20261201",
     "--expect-step", "step-1",
     "--expect-generation", "0",
     "--format", "json"],
    "verify-good",
)
vg = parse_stdout(verify_good)
summary["checks"]["verify_good"] = {
    "rc": verify_good["rc"],
    "elapsed_s": verify_good["elapsed_s"],
    "ok": (vg or {}).get("ok"),
    "signature_ok": (vg or {}).get("signature_ok"),
    "code": (vg or {}).get("code"),
}

# 5. Tampered head: authentication + digest must reject.
receipt_doc = json.loads((EVID / "receipt-1.json").read_text())
if isinstance(receipt_doc, dict) and "receipt" in receipt_doc:
    receipt_doc = receipt_doc["receipt"]
receipt_doc["head"]["model"] = "openai/gpt-6-sol"
(EVID / "receipt-1-tampered.json").write_text(json.dumps(receipt_doc, sort_keys=True))
verify_tamper = run(
    ["--verify", str(EVID / "receipt-1-tampered.json"),
     "--expect-parent-run", "dogfood-fire6-run-20261201",
     "--expect-step", "step-1"],
    "verify-tampered",
)
vt = parse_stdout(verify_tamper)
summary["checks"]["verify_tampered"] = {
    "rc": verify_tamper["rc"],
    "ok": (vt or {}).get("ok"),
    "signature_ok": (vt or {}).get("signature_ok"),
    "code": (vt or {}).get("code"),
}

# 6. Wrong run binding must reject.
verify_wrong = run(
    ["--verify", str(EVID / "receipt-1.json"),
     "--expect-parent-run", "dogfood-wrong-run", "--expect-step", "step-1"],
    "verify-wrong-parent",
)
vw = parse_stdout(verify_wrong)
summary["checks"]["verify_wrong_parent"] = {
    "rc": verify_wrong["rc"],
    "ok": (vw or {}).get("ok"),
    "code": (vw or {}).get("code"),
}

# 7. Closed contract: an unknown field is refused, not ignored, and writes nothing.
extra = json.loads(REQUEST.read_text())
extra["not_a_contract_field"] = True
(EVID / "request-extra-field.json").write_text(json.dumps(extra, sort_keys=True))
ledger_before_bad = ledger_rows()
bad = run(["--request", str(EVID / "request-extra-field.json"), "--now", now_s, "--format", "json"], "decide-extra-field")
bd = parse_stdout(bad)
summary["checks"]["decide_extra_field"] = {
    "rc": bad["rc"],
    "elapsed_s": bad["elapsed_s"],
    "code": (bd or {}).get("error", {}).get("code") if isinstance((bd or {}).get("error"), dict) else None,
    "ledger_delta": ledger_rows() - ledger_before_bad,
}

# 8. Unknown previous route must refuse (chain link validation).
prev = json.loads(REQUEST.read_text())
prev["previous_route_digest"] = "d" * 64
(EVID / "request-unknown-previous.json").write_text(json.dumps(prev, sort_keys=True))
ledger_before_prev = ledger_rows()
prevr = run(["--request", str(EVID / "request-unknown-previous.json"), "--now", now_s, "--format", "json"], "decide-unknown-previous")
pr = parse_stdout(prevr)
summary["checks"]["decide_unknown_previous"] = {
    "rc": prevr["rc"],
    "elapsed_s": prevr["elapsed_s"],
    "code": (pr or {}).get("error", {}).get("code") if isinstance((pr or {}).get("error"), dict) else None,
    "ledger_delta": ledger_rows() - ledger_before_prev,
}

summary["ledger"] = {
    "path": str(month_file),
    "rows": ledger_rows(),
    "size_bytes": month_file.stat().st_size if month_file.exists() else 0,
}
summary["perf_note"] = "First successful decide and same-clock repeat timed above; process is new each call, OS cache warm."

(EVID / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
print(json.dumps(summary, indent=2, sort_keys=True))
