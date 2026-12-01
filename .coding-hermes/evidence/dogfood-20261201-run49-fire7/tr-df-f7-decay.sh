#!/usr/bin/env bash
# Fire 7 decay battery: re-derive the AC pins of every pending row run 49 filed.
# Reuses the fire-5 git-archive consumer (same product tree, same-tick) with fresh state.
set -u
ROOT=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5
F7=/home/kara/.hermes/cache/scratch/tr-df-f7
EV="$F7/ev"
mkdir -p "$EV"
rm -rf "$F7/state" "$F7/state-nokey"
cp -a "$ROOT/state" "$F7/state"
rm -rf "$F7/state-decision-receipts-copy"
R="$ROOT/venv/bin/router"
export HOME="$ROOT/home"
export TASK_ROUTER_HOME="$ROOT/home"
export ROUTER_STATE_DIR="$F7/state"
cd "$ROOT/src" || exit 90

echo "=== consumer identity ==="
cat "$ROOT/ev/head.txt" 2>/dev/null | head -1
ls -la registry.json 2>/dev/null | awk '{print "registry.json", $5, $6, $7, $8}'

echo
echo "=== PIN TR-1000976681059313: unknown (provider,model) pair accepted? ==="
"$R" circuit record-failure nosuch-provider nosuch-model "bogus probe fire7" --class api_down > "$EV/p313-record-failure.out" 2>&1
echo "record_failure_rc=$?"
cat "$EV/p313-record-failure.out"
"$R" circuit status --json > "$EV/p313-status.json" 2>&1
echo "status_rc=$?"
head -c 600 "$EV/p313-status.json"
echo
cp "$F7/state/circuit-state.json" "$EV/p313-circuit-state.json" 2>/dev/null
echo "--- phantom pairs in persisted state ---"
grep -o 'nosuch[^"]*' "$EV/p313-circuit-state.json" 2>/dev/null | sort -u | head

echo
echo "=== PIN TR-1000976681059-1: estimate hides unknown-billing hop? ==="
"$R" estimate P1_CODING > "$EV/p59-1-estimate.out" 2>&1
echo "estimate_rc=$?"
cat "$EV/p59-1-estimate.out"

echo
echo "=== PIN TR-1000976681059311: committed tree still heads xkiro? ==="
"$R" spawn --profile P1_CODING --format json > "$EV/p311-spawn.json" 2>&1
echo "spawn_rc=$?"
head -c 300 "$EV/p311-spawn.json"
echo

echo
echo "=== PIN PERF-4: un-bootstrapped decide refusal still after resolution? ==="
export ROUTER_STATE_DIR="$F7/state-nokey"
mkdir -p "$F7/state-nokey"
"$R" decide --request-json '{"profile":"P1_CODING","task_class":"coding"}' > "$EV/p4-decide-nokey.out" 2>&1
echo "decide_nokey_rc=$?"
head -c 300 "$EV/p4-decide-nokey.out"
echo
export ROUTER_STATE_DIR="$F7/state"

echo
echo "=== PIN QA-TASKROUTER-14: local CPython patch level ==="
"$ROOT/venv/bin/python" -V
echo "DONE-F7"
