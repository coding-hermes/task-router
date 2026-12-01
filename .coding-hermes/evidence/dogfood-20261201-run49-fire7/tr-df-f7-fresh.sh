#!/usr/bin/env bash
# Fire 7: decisive fresh-home repro for TR-1000976681059309 (row claims the
# bootstrap omits registry-only provider deepseek-duckbrain-sync).
# Empty state dir + empty data home => first-run bootstrap path.
set -u
ROOT=/home/kara/.hermes/cache/scratch/tr-df-20261201-f5
F7=/home/kara/.hermes/cache/scratch/tr-df-f7
EV="$F7/ev"
FRESH="$F7/fresh-home"
rm -rf "$FRESH"
mkdir -p "$FRESH/home" "$FRESH/state"
R="$ROOT/venv/bin/router"
export HOME="$FRESH/home"
export TASK_ROUTER_HOME="$FRESH/home"
export ROUTER_STATE_DIR="$FRESH/state"
cd "$ROOT/src" || exit 90

echo "=== state dir before (must be empty) ==="
ls -A "$FRESH/state" | wc -l

echo
echo "=== router spawn P1_CODING --format json (first-run bootstrap) ==="
"$R" spawn --profile P1_CODING --format json > "$EV/f7-fresh-spawn.json" 2> "$EV/f7-fresh-spawn.err"
echo "spawn_rc=$?"
echo "--- head / gate ---"
grep -E '"head"|"gate"|"provider"|"model"|"note"' "$EV/f7-fresh-spawn.json" | head -8

echo
echo "=== exclusions naming policy-gate-missing-row ==="
grep -c 'policy-gate-missing-row' "$EV/f7-fresh-spawn.json"
echo "--- any deepseek-duckbrain-sync exclusion? ---"
grep -c 'deepseek-duckbrain-sync' "$EV/f7-fresh-spawn.json"

echo
echo "=== bootstrap note + provider count in the fresh quota-state ==="
grep -o '"note": "[^"]*"' "$FRESH/state/quota-state.json" | head -2
grep -c 'deepseek-duckbrain-sync' "$FRESH/state/quota-state.json"
echo "keys:"
grep -o '"id": "[^"]*"' "$FRESH/state/quota-state.json" | wc -l
grep -o 'deepseek-duckbrain-sync[^,]*' "$FRESH/state/quota-state.json" | head -2
echo DONE-FRESH
