#!/bin/bash
# AC pins probe — tick task-router-dogfood-2026-12-01-03-03-09 fire 11 (13th delivery)
# Re-derives every pin live at this tip; nothing inherited from earlier fires.
section() { printf '\n===== %s =====\n' "$1"; }
REPO=/home/kara/task-router
OUT=/home/kara/task-router/.coding-hermes/evidence/dogfood-20261201-03-03-09-fire11

section "TIP"
echo "HEAD      = $(git -C "$REPO" rev-parse HEAD)"
echo "origin    = $(git -C "$REPO" rev-parse origin/main)"
echo "parity    = $(git -C "$REPO" rev-list --left-right --count HEAD...origin/main)"
echo "loadavg   = $(cat /proc/loadavg)  cores=$(nproc)"

section "PRODUCT DELTA vs graded install tree 71608737"
delta=$(git -C "$REPO" diff --name-only 71608737..HEAD -- task_router scripts tests data README.md pyproject.toml Makefile)
if [ -z "$delta" ]; then echo "EMPTY (no product path changed since 71608737)"; else echo "$delta"; fi
echo "product-allowlist commits 71608737..HEAD = $(git -C "$REPO" log --oneline 71608737..HEAD -- task_router scripts tests data README.md pyproject.toml Makefile | wc -l)"

section "WORKING TREE (unstaged owner files, never staged by this fire)"
git -C "$REPO" status --porcelain | grep -v '^??' | cut -c1-160

section "BOARD"
p="$REPO/.coding-hermes/board/tasks.jsonl"
echo "tasks rows      : $(jq -s 'length' "$p")"
echo "distinct ids    : $(jq -r '.id // "NO-ID"' "$p" | sort -u | wc -l)"
echo "duplicate ids   : $(jq -r '.id // "NO-ID"' "$p" | sort | uniq -d | wc -l)"
echo "pending rows    : $(jq -s '[.[] | select(.status=="pending")] | length' "$p")"
echo "events rows     : $(wc -l < "$REPO/.coding-hermes/board/events.jsonl")"

section "PERF-5 pin"
echo "router_server.py:6128     = $(sed -n '6128p' "$REPO/scripts/router_server.py" | sed 's/^ *//' | cut -c1-90)"
echo "router_classify.py:312    = $(sed -n '312p' "$REPO/scripts/router_classify.py" | sed 's/^ *//' | cut -c1-90)"
echo "router_classify.py:319    = $(sed -n '319p' "$REPO/scripts/router_classify.py" | sed 's/^ *//' | cut -c1-90)"
echo "README ROUTER_CLASSIFIER_TIMEOUT_S = $(grep -c 'ROUTER_CLASSIFIER_TIMEOUT_S' "$REPO/README.md")"
echo "README agent-class                  = $(grep -c 'agent-class' "$REPO/README.md")"
echo "PERF-5 in-source hits               = $(git -C "$REPO" grep -c 'PERF-5' HEAD -- task_router scripts tests | wc -l)"

section "TR-1000976681059314 pin"
echo "README:339 = $(sed -n '339p' "$REPO/README.md" | sed 's/^ *//' | cut -c1-120)"

section "TR-1000976681059311 pin (committed tree)"
echo "committed xkiro row:"
git -C "$REPO" show HEAD:data/tables/providers.jsonl | jq -c 'select(.id=="xkiro") | {id,plan,archive,valid_to}'
echo "working-tree copy (unstaged owner ruling):"
jq -c 'select(.id=="xkiro") | {id,plan,archive,valid_to}' "$REPO/data/tables/providers.jsonl"

section "TR-1000976681059315 pin (committed tree)"
echo "xkiro-2 committed row:"
git -C "$REPO" show HEAD:data/tables/providers.jsonl | jq -c 'select(.id=="xkiro-2") | {id,archive,valid_to}'
echo "source A — data/tables/models.jsonl (provider==xkiro), predicate:"
echo "  archive=false AND disabled!=true AND (valid_to null/empty OR > 2026-12-01)"
A=$(git -C "$REPO" show HEAD:data/tables/models.jsonl | jq -c 'select(.provider=="xkiro" and (.archive//false)==false and (.disabled!=true) and ((.valid_to==null or .valid_to=="") or .valid_to > "2026-12-01"))')
echo "count by predicate A = $(echo "$A" | wc -l)"
echo "sample of rows:"
echo "$A" | jq -r 'if type=="object" then .model else . end'

section "QA-TASKROUTER-14 pin"
echo "tests/test_metrics_endpoint.py:350 = $(sed -n '350p' "$REPO/tests/test_metrics_endpoint.py" | sed 's/^ *//' | cut -c1-110)"

section "TASKROUTER-DOGFOOD-1 pin"
echo "router_ask.py:586 = $(sed -n '586p' "$REPO/scripts/router_ask.py" | sed 's/^ *//' | cut -c1-110)"
echo "recall_ttl_s cfg reads:"
grep -n 'recall_ttl_s' "$REPO/scripts/router_ask.py" | cut -c1-110
echo "docs/configuration.md ttl line = $(grep -n '15 minutes' "$REPO/docs/configuration.md" | head -1 | cut -c1-130)"

section "OWNER ROWS statuses"
jq -r 'select(.id=="PERF-5" or .id=="TR-1000976681059311" or .id=="TR-1000976681059314" or .id=="TR-1000976681059315" or .id=="QA-TASKROUTER-14" or .id=="TASKROUTER-DOGFOOD-1" or .id=="TR-117" or .id=="TR-266" or .id=="TR-1000242751831738" or .id=="INT-CI-20") | "\(.id) = \(.status)"' "$p"
