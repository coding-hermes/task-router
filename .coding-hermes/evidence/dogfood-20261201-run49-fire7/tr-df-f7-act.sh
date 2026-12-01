#!/usr/bin/env bash
# Fire 7: ci-act clause probe. Non-interactive actrc in a scratch HOME, then
# act -n (dry run) to bind the workflow graph. No image pull, no containers.
set -u
F7=/home/kara/.hermes/cache/scratch/tr-df-f7
EV="$F7/ev"
ACTHOME="$F7/acthome"
mkdir -p "$ACTHOME/.config/act" "$EV"
printf -- '-P ubuntu-latest=catthehacker/ubuntu:act-latest\n--pull=false\n' > "$ACTHOME/.config/act/actrc"
export HOME="$ACTHOME"
cd /home/kara/task-router || exit 90

echo "=== act --list (workflow parse) ==="
act --list > "$EV/f7-act-list.txt" 2>&1
echo "list_rc=$?"
grep -E 'Job ID|test ' "$EV/f7-act-list.txt" | head -5

echo
echo "=== act -n push (dry run, binds every step; no image pull) ==="
timeout 180 act -n push > "$EV/f7-act-dryrun-push.txt" 2>&1
echo "dryrun_rc=$?"
grep -E '^\*\*\*|^\[' "$EV/f7-act-dryrun-push.txt" | head -40

echo
echo "=== docker image inventory (is any act runner image present?) ==="
docker images --format '{{.Repository}}:{{.Tag}}' 2>/dev/null | grep -iE 'catthehacker|act-|node:' | head -5
echo "(empty above = no local runner image)"
echo "DONE-ACT"
