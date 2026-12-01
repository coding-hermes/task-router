#!/usr/bin/env python3
"""File PERF-4 for fire 6. Append-only via the canonical board writer."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BOARD = Path("/home/kara/task-router/.coding-hermes/board/tasks.jsonl")
EVID = Path("/home/kara/task-router/.coding-hermes/evidence/dogfood-20261201-run49-fire6")
APPENDER = Path("/home/kara/.hermes/scripts/board_append.py")
ROW_ID = "PERF-4"

existing = [json.loads(line)["id"] for line in BOARD.read_text().splitlines() if line.strip()]
if ROW_ID in existing:
    raise SystemExit("REFUSING: %s already on board" % ROW_ID)

reasoning = (
    "Dogfood fire 6 of tick task-router-dogfood-2026-11-30-22-01-19 drove ACP-ROUTER-001 "
    "(`router decide`) end to end on the already-seeded isolated consumer at "
    "/home/kara/.hermes/cache/scratch/tr-df-20261201-f5 (HEAD e89e2174). The functional contract "
    "passes: before bootstrap the decision exits 1 with RECEIPT_KEY_UNAVAILABLE and writes no key "
    "and no ledger directory; --init-receipt-key creates exactly one 32-byte 0600 key and a second "
    "call leaves its mtime unchanged; the eligible receipt (75 candidates, head "
    "xkiro/openai/gpt-6-luna) is byte-identical on a same-clock re-issue and adds no second ledger "
    "row; verify is ok=true for the genuine receipt, ok=false with DIGEST_MISMATCH + "
    "RECEIPT_SIGNATURE_INVALID + HEAD_MISMATCH when head.model is tampered, and ok=false with "
    "RECEIPT_IDENTITY_MISMATCH under a wrong parent_run_id; an unknown request field returns "
    "INVALID_REQUEST rc 2 and an unknown previous_route_digest returns PREVIOUS_ROUTE_UNKNOWN rc 1, "
    "both writing no ledger row.\n\n"
    "The defect is the COST of the un-bootstrapped refusal. `decide()` validates the request and "
    "the previous route, then loads the registry and resolves the whole chain at "
    "scripts/router_decision.py:1325-1343, and only at receipt build time calls "
    "`load_receipt_key(create=False)` at scripts/router_decision.py:1506. A state dir with no "
    "operator key therefore pays the full 75-candidate resolution before being told to run the "
    "bootstrap. Measured on one host, same command: no-key refusal 1.0212 / 1.0518 / 1.1094 s warm "
    "(3 consecutive runs) and 5.4728 s on the first cold call at loadavg 34.47/37.70/42.65 on 16 "
    "cores; refusals that short-circuit before resolution cost 0.1175 s (INVALID_REQUEST) and "
    "0.1026 s (PREVIOUS_ROUTE_UNKNOWN). A bootstrapped decision costs 1.0688 s first, 0.9337 s on "
    "the same-clock repeat, and verify costs 0.1146 s — so the headline operation is acceptable; "
    "what a first-time user feels is a multi-second wait to be told a setup step is missing. The "
    "refusal itself is correct and writes nothing (verified), so this is a latency/order defect, "
    "not an authority defect.\n\n"
    "Fix direction: after request validation and previous-route validation but BEFORE "
    "`_load_registry_with_meta()` / `_rs.resolve()`, call `load_receipt_key(create=False)` and "
    "return the existing named RECEIPT_KEY_UNAVAILABLE error doc if it raises. This preserves the "
    "documented precedence (INVALID_REQUEST and PREVIOUS_ROUTE_UNKNOWN still win over key "
    "absence) and preserves the rule that a request never mints signing material. A test should "
    "pin the ORDER, not a wall-clock threshold: monkeypatch the resolver to record whether it was "
    "called while the key is absent and assert it was not."
)
acceptance = (
    "1. With no `<state>/decision-receipt.key`, a valid `router decide --request ...` exits 1 with "
    "code RECEIPT_KEY_UNAVAILABLE, writes no key file and no decision-receipts directory, and does "
    "NOT call the chain resolver (a regression test monkeypatches `_rs.resolve` to fail if invoked "
    "in this state and asserts the refusal comes first). 2. Negative control: an invalid request "
    "and an unknown previous_route_digest still return INVALID_REQUEST / PREVIOUS_ROUTE_UNKNOWN "
    "respectively, so key absence does not mask request errors. 3. After `--init-receipt-key`, the "
    "same request still returns an eligible receipt with the same body as before the change "
    "(except receipt_id/digest/signature), verify returns ok=true, and a same-clock re-issue adds "
    "no second ledger row. 4. Warm no-key refusal on the same seeded consumer drops from the "
    "measured 1.02-1.11 s to the sub-0.2 s class of the other short-circuit refusals (timing is "
    "corroboration; the resolver-order test in 1 is the gate). Evidence: "
    ".coding-hermes/evidence/dogfood-20261201-run49-fire6/ (summary.json, nokey-refusal-summary.json, "
    "nokey-{1,2,3}.stdout, decide-before-init.stdout)."
)
now = datetime.now(timezone.utc).isoformat()
row = {
    "id": ROW_ID,
    "title": "Un-bootstrapped `router decide` resolves the full chain before checking for the receipt key — first-run setup error costs 5.47s cold / 1.02-1.11s warm vs ~0.10-0.12s for other refusals",
    "status": "pending",
    "priority": "P3",
    "complexity": 2,
    "type": "bug",
    "source": "dogfood:task-router-dogfood-2026-11-30-22-01-19",
    "created_at": now,
    "updated_at": now,
    "worker_status": "pending",
    "depends_on": [],
    "blocks": [],
    "capability_tags": ["perf", "dogfood", "evidence-led", "execution-decision"],
    "reasoning": reasoning,
    "acceptance_criteria": acceptance,
    "detail": {
        "evidence": [{
            "run_id": "task-router-dogfood-2026-11-30-22-01-19",
            "ts": now,
            "artifacts": [
                ".coding-hermes/evidence/dogfood-20261201-run49-fire6/summary.json",
                ".coding-hermes/evidence/dogfood-20261201-run49-fire6/nokey-refusal-summary.json",
            ],
        }],
        "fingerprint": hashlib.sha256(reasoning.encode()).hexdigest(),
    },
}
payload = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
proc = subprocess.run(
    ["python3", str(APPENDER), str(BOARD), payload],
    capture_output=True, text=True, timeout=120,
)
(EVID / "board-append-perf4.out").write_text(proc.stdout)
(EVID / "board-append-perf4.err").write_text(proc.stderr)
print(json.dumps({"rc": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}, indent=2))
if proc.returncode != 0:
    raise SystemExit(proc.returncode)
