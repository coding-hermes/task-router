#!/usr/bin/env python3
"""Task Router JSON API and minimal OpenAPI-to-MCP bridge (TR-018).

The server is intentionally stdlib-only. Read-only mode is the default. Edit
mode fails closed unless ROUTER_EDIT_API_KEY is configured; mutating HTTP and
MCP tool calls then require the same value in X-API-Key.
"""
from __future__ import annotations

import argparse
import datetime
import errno
import fcntl
import hmac
import ipaddress
import json
import math
import os
import re
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
DATA_DIR = Path(os.environ.get("ROUTING_DATA_DIR", REPO / "data" / "tables"))
DOCS_DIR = Path(os.environ.get("ROUTING_DOCS_DIR", REPO / "docs"))
MAX_BODY_BYTES = 1024 * 1024

# TR-049: the outcome store lives in scripts/router_outcomes.py (the same
# module the averages CLI and the seed consume) — imported rather than
# re-implemented so the store path/env resolution cannot drift between the
# HTTP ingest and the batch tools.
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
from typing import Any

import lifecycle_gate
import router_data_cache
import router_decision
import router_drain
import router_background_jobs
import router_health
import router_hop_taxonomy
import router_models_browser
import router_outcomes
import router_prometheus
import router_ui_page
import router_wire_ids
# TR-369: the one capability vocabulary — /v1/models capabilities blocks are
# keyed by these exact names (same tokens as the store columns and the
# --profile-req requirement names).
import capability_vocab as _cvocab

JSON_RESPONSE = {
    "description": "JSON response",
    "content": {"application/json": {"schema": {"type": "object"}}},
}
ERROR_RESPONSES = {
    "400": {"description": "Invalid request", "content": JSON_RESPONSE["content"]},
    "401": {
        "description": "Invalid or missing API key",
        "content": JSON_RESPONSE["content"],
    },
    "403": {"description": "Server is read-only", "content": JSON_RESPONSE["content"]},
    "500": {"description": "Fail-open JSON error", "content": JSON_RESPONSE["content"]},
}


def _body_schema(properties: Any, required: Any) -> dict:
    return {
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                    "additionalProperties": True,
                }
            }
        },
    }


def _post_operation(operation_id: Any, summary: Any, properties: Any, required: Any) -> dict:
    return {
        "operationId": operation_id,
        "summary": summary,
        "security": [{"EditApiKey": []}],
        "requestBody": _body_schema(properties, required),
        "responses": {"200": JSON_RESPONSE, **ERROR_RESPONSES},
    }


def build_openapi() -> dict:
    """Return the static OpenAPI 3.1 contract used by HTTP and MCP."""
    string = {"type": "string"}
    integer = {"type": "integer"}
    number = {"type": "number"}
    outcome = {"type": "string", "enum": ["failure", "success"]}
    ledger_outcome = {"type": "string", "enum": ["success", "failure", "error"]}
    get_paths = {
        "/openapi.json": ("getOpenAPI", "Get the OpenAPI 3.1 schema", []),
        "/": ("getRoot", "Health + status surface (TR-087)", []),
        "/v1/capabilities": ("getCapabilities", "Discover the upstream gateway's capabilities through the proxy (TR-140): live probe, else the startup probe marked stale, else an honest error", []),
        "/health": ("getHealth", "Control-plane health: identity, registry age (mtime) + freshness, router_validate gate verdict, gate states (TR-087, TR-REVIEW-001)", []),
        "/model_status": ("getModelStatus", "Per-model/provider status lookup: registry + probe + circuit joined per lane (TR-087)", [
            {
                "name": "provider",
                "in": "query",
                "required": False,
                "schema": string,
                "description": "Filter to one provider id (e.g. zai-glm)",
            },
        ]),
        "/status": ("getStatus", "Server and registry status", []),
        "/proxy/stats": ("getProxyStats", "Rolling per-model and per-complexity-band averages over the proxy's own traffic (TR-144): samples, success rate, cost/task, steps, wall time, cache ratio + failure reason mix. `windows` = hours (csv), `grouping` = model|band|model_band", []),
        "/ui": ("getUi", "TR-150: the Data Command Center page, served by this service (one self-contained document, no CDN, read-only)", []),
        "/api/ui/registry": ("getUiRegistry", "TR-155: browse the registry (search + filters) with a lane detail joined across models/model_tier/category_levels/quality_estimates/providers; each part names its file.", [
            {"name": "q", "in": "query", "required": False, "schema": string, "description": "Free text over provider/model and price evidence"},
            {"name": "provider", "in": "query", "required": False, "schema": string, "description": "Exact provider id"},
            {"name": "category", "in": "query", "required": False, "schema": string, "description": "Filter to lanes with a level in this category (unknown categories are refused, not ignored)"},
            {"name": "min_level", "in": "query", "required": False, "schema": integer, "description": "With category: minimum tier"},
            {"name": "lifecycle", "in": "query", "required": False, "schema": string, "description": "dated | undated | retired"},
        ]),
        "/api/ui/chain": ("getUiChain", "TR-154: the eligible chain in effective-price order with each lane's price basis, plus EVERY excluded lane grouped by machine-readable exclusion code. Answers 'why this lane and not that one'.", [
            {"name": "project", "in": "query", "required": False, "schema": string, "description": "Project id (default coding-hermes-scheduler)"},
            {"name": "profile", "in": "query", "required": False, "schema": string, "description": "Profile id, e.g. P1_CODING"},
            {"name": "sort", "in": "query", "required": False, "schema": string, "description": "Ordering passthrough (default price)"},
        ]),
        "/api/ui/flow": ("getUiFlow", "TR-153: the whole story of ONE request (session id): rating -> requirements -> chain considered -> hops attempted -> served lane -> cost + basis, reconciled with the gateway session when it is reachable. Names which of the three artefacts it could read.", [
            {"name": "id", "in": "query", "required": True, "schema": string, "description": "session_id (the router proxy's own, or the caller's)"},
            {"name": "scan_limit", "in": "query", "required": False, "schema": integer, "description": "Store rows to tail-scan (default 200000)"},
        ]),
        "/api/ui/series": ("getUiSeries", "TR-152: traffic + cost over time, bucketed hourly or daily, by lane / band / total. Every bucket carries its sample count and how many samples were priced.", [
            {"name": "bucket", "in": "query", "required": False, "schema": string, "description": "hour (default) | day"},
            {"name": "window_h", "in": "query", "required": False, "schema": number, "description": "How far back to read (default 24)"},
            {"name": "group", "in": "query", "required": False, "schema": string, "description": "total (default) | lane | band"},
            {"name": "scan_limit", "in": "query", "required": False, "schema": integer, "description": "Store rows to tail-scan (default 200000)"},
        ]),
        "/api/ui/nohops": ("getUiNohops", "TR-195: the no-hops rate over the window with its sample size, hourly buckets each with their own n, the recorded baseline + threshold verdict, and the top blocking category (TR-185). The SAME computation the alerter posts — the UI and the alert can never disagree. ROUTER_NOHOPS_* envs and data/nohops-baseline.json; alerting itself is scripts/router_nohops.py.", [
            {"name": "window_h", "in": "query", "required": False, "schema": number, "description": "How far back to read (default 24)"},
            {"name": "scan_limit", "in": "query", "required": False, "schema": integer, "description": "Store rows to tail-scan (default 200000)"},
        ]),
        "/api/ui/unservable": ("getUiUnservable", "TR-344: the unservable-rating census — every rating the resolver dead-ended (no eligible model, no fallback lane) counted once, keyed by (required_categories fingerprint, lane_class). Hourly buckets + the top-n, read from the append-only data/state/unservable-counters.jsonl (ROUTER_UNSERVABLE_FILE). Answers 'which rating, on which lane family, how often' without grepping logs; the same document scripts/router_nohops.py unservable prints.", [
            {"name": "window_h", "in": "query", "required": False, "schema": number, "description": "How far back to read (default 24)"},
            {"name": "top_n", "in": "query", "required": False, "schema": integer, "description": "How many (matrix, lane_class) groups to rank (default 10)"},
            {"name": "scan_limit", "in": "query", "required": False, "schema": integer, "description": "Counter rows to tail-scan (default 200000)"},
        ]),
        "/api/ui/quota": ("getUiQuota", "TR-212: the quota remaining panel — one row per declared (provider, window) from the L0 quota table with remaining + confidence + reset time + the SOURCE RUNG of every number (rung-2 usage endpoint = observed; rung-4 derivation from the L2 ledger = estimated, basis derived-from-ledger; an estimate can never render as a reading). NULL limits render unknown (<reason>) verbatim from the L0 table — never 0, never blank. Burn-surplus candidates carry their reset countdown (from the same L2 view, delegated to router_quota_burn). Ledger read is tail-bounded and reports rows_scanned / scan_limit / scan_truncated.", [
            {"name": "provider", "in": "query", "required": False, "schema": string, "description": "Exact provider id to filter to"},
            {"name": "scan_limit", "in": "query", "required": False, "schema": integer, "description": "Ledger rows to tail-scan (default 200000); reported back as rows_scanned"},
        ]),
        "/api/ui/board": ("getUiBoard", "TR-150/156: search the board JSONL for the UI. Reports total_rows/total_matched like the ledger search.", [
            {"name": "q", "in": "query", "required": False, "schema": string, "description": "Free text over id, title, status, reasoning, notes"},
            {"name": "status", "in": "query", "required": False, "schema": string, "description": "Exact board status"},
            {"name": "limit", "in": "query", "required": False, "schema": integer, "description": "Page size (default 25, max 200)"},
            {"name": "offset", "in": "query", "required": False, "schema": integer, "description": "Matches to skip"},
        ]),
        "/api/ui/ledger": ("getUiLedger", "TR-151: search the outcome ledger (free text q + outcome/complexity_source/provider/model/band/since/until filters). Every response reports rows_scanned, scan_limit and truncation so a search can never look complete when it was cut short.", [
            {"name": "q", "in": "query", "required": False, "schema": string, "description": "Free text over provider, model, session, label, failure reason, band"},
            {"name": "provider", "in": "query", "required": False, "schema": string, "description": "Exact provider id"},
            {"name": "model", "in": "query", "required": False, "schema": string, "description": "Exact model id"},
            {"name": "band", "in": "query", "required": False, "schema": string, "description": "complexity_sig to match"},
            {"name": "outcome", "in": "query", "required": False, "schema": string, "description": "success | failed | a route_outcome value"},
            {"name": "since", "in": "query", "required": False, "schema": number, "description": "Epoch seconds lower bound (inclusive)"},
            {"name": "until", "in": "query", "required": False, "schema": number, "description": "Epoch seconds upper bound (inclusive)"},
            {"name": "limit", "in": "query", "required": False, "schema": integer, "description": "Page size (default 50, max 500)"},
            {"name": "offset", "in": "query", "required": False, "schema": integer, "description": "Matches to skip"},
            {"name": "scan_limit", "in": "query", "required": False, "schema": integer, "description": "Rows to read before stopping (default 200000); reported back as rows_scanned"},
        ]),
        "/api/models": ("getApiModels", "TR-258: the models browser - EVERY registry lane joined with the health probe and the rolling averages: provider, model, status (up/down/unknown), latency_ms with its SOURCE LEVEL (model vs provider), sampled tokens/sample count/avg wall time in the 168h window, and the public price. Every missing value carries its reason (no sample in window / not priced / health unknown); local files only, no provider request at render.", []),
        "/api/provider-rollups": ("getApiProviderRollups", "TR-258: per-provider rollups (lanes, up/down/unknown counts, mean latency over lanes that carry a measurement, summed 168h tokens + samples) derived from the SAME lane list as /api/models, with the totals reconciliation proven in the response (totals.reconciles).", []),
        "/profiles": ("listProfiles", "List task profiles", []),
        "/providers": ("listProviders", "List providers", []),
        "/circuit/status": ("getCircuitStatus", "List circuit breaker state", []),
        "/gaps": ("getGaps", "Get registry quality gaps", []),
        "/pricing": ("getPricing", "Get normalized pricing dry-run", []),
        "/chains": ("getChains", "Get the latest chain snapshot", []),
        "/resolve": (
            "resolve",
            "Resolve a project to a routed model chain",
            [
                {
                    "name": "project",
                    "in": "query",
                    "required": True,
                    "schema": string,
                    "description": "Registry project id",
                },
                {
                    "name": "sort",
                    "in": "query",
                    "required": False,
                    "schema": string,
                    "description": "Chain ordering: price (default) | "
                                   "predicted_cost_per_task | wall_time | turns | "
                                   "ratio:<w>*<cost>+<w>*<time>",
                },
                {
                    "name": "backend",
                    "in": "query",
                    "required": False,
                    "schema": string,
                    "description": "Use only this source_system's outcome stats",
                },
                {
                    "name": "merge_backends",
                    "in": "query",
                    "required": False,
                    "schema": string,
                    "description": "Aggregate outcome stats across all backends",
                },
                {
                    "name": "window_h",
                    "in": "query",
                    "required": False,
                    "schema": integer,
                    "description": "Average window (half-life, hours) for stats-based sorts",
                },
            ],
        ),
    }
    paths = {}
    for path, (operation_id, summary, parameters) in get_paths.items():
        paths[path] = {
            "get": {
                "operationId": operation_id,
                "summary": summary,
                "parameters": parameters,
                "responses": {
                    "200": JSON_RESPONSE,
                    "400": ERROR_RESPONSES["400"],
                    "500": ERROR_RESPONSES["500"],
                },
            }
        }

    paths["/circuit/record"] = {
        "post": _post_operation(
            "recordCircuit",
            "Record circuit failure or success",
            {"provider": string, "model": string, "outcome": outcome, "reason": string},
            ["provider", "model", "outcome"],
        )
    }
    paths["/api/ui/registry/edit"] = {
        "post": _post_operation(
            "postUiRegistryEdit",
            "TR-155: guarded registry edit - needs the edit key, validates (unknown category / level "
            "outside the ladder / a price an order of magnitude off / a non-date / missing provenance "
            "all refuse), appends to the OVERLAY channel and never a generated table, and audits every "
            "attempt including refusals. Read-only mode refuses before this handler is reached.",
            {
                "provider": string,
                "model": string,
                "public_price": number,
                "normalized_price": number,
                "valid_from": string,
                "valid_to": string,
                "lifecycle_source": string,
                "category": string,
                "level": integer,
                "revert_of": number,
            },
            ["provider", "model"],
        )
    }
    paths["/ledger/start"] = {
        "post": _post_operation(
            "startLedger",
            "Start a routed-call ledger trace",
            {
                "provider": string,
                "model": string,
                "project": string,
                "profile": string,
                "hop": integer,
                "requested_pair": string,
                "reason": string,
                "trace_id": string,
            },
            ["provider", "model"],
        )
    }
    paths["/ledger/end"] = {
        "post": _post_operation(
            "endLedger",
            "End a routed-call ledger trace",
            {
                "trace_id": string,
                "outcome": ledger_outcome,
                "latency_ms": integer,
                "error_class": string,
                "tokens_in": integer,
                "tokens_out": integer,
                "reason": string,
            },
            ["trace_id", "outcome"],
        )
    }
    # TR-049 component 1: outcome ingest. One row per completed task; the
    # response carries the normalized row so a reporter can verify the write.
    paths["/api/v1/outcomes"] = {
        "post": _post_operation(
            "ingestOutcome",
            "Ingest one completed-task outcome (cost-per-task engine)",
            {
                "source_system": string,
                "session_id": string,
                "task_label": string,
                "complexity": {
                    "type": ["object", "string", "null"],
                    "description": "per-category required levels "
                                   "{category: level} or a profile id — the "
                                   "task's complexity reference",
                },
                "profile_id": string,
                "required_categories": {"type": ["object", "array", "null"]},
                "provider": string,
                "model": string,
                "turns": {"type": ["integer", "null"]},
                "tokens_in": {"type": ["integer", "null"]},
                "tokens_out": {"type": ["integer", "null"]},
                "tokens_reasoning": {"type": ["integer", "null"]},
                "cost": {"type": ["number", "null"],
                         "description": "task cost in USD (alias: cost_usd)"},
                "cost_usd": {"type": ["number", "null"]},
                "wall_time": {"type": ["number", "null"],
                              "description": "wall seconds (alias: wall_time_s)"},
                "wall_time_s": {"type": ["number", "null"]},
                "success": {"type": ["boolean", "null"]},
                "ts": {"type": ["number", "null"],
                       "description": "epoch seconds (default: server now)"},
            },
            ["source_system", "session_id", "provider", "model"],
        )
    }
    # ACP-ROUTER-001: the just-in-time execution decision contract (v1,
    # closed). It computes a route receipt AND appends one durable issuance
    # record per issued receipt, so it is a WRITE, not a read (H1-F4: the
    # `security: []` "read-only" label was the defect — the auth exemption
    # rested on a false premise). It therefore sits behind the edit key, like
    # every other mutation. It never creates signing material: the key is an
    # operator bootstrap step and an unkeyed install answers 503
    # RECEIPT_KEY_UNAVAILABLE without writing anything. Unknown request fields
    # are rejected (the schema is closed: additionalProperties false). The
    # receipt never names a harness, connector, tool or workspace and never a
    # requirements-unmet fallback.
    execution_decision_schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "version": {"type": "integer", "enum": [1]},
            "parent_run_id": string,
            "step_id": string,
            "generation": {"type": "integer", "minimum": 0},
            "brief_digest": string,
            "context_refs": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {"name": string, "digest": string},
                    "required": ["name", "digest"],
                },
            },
            "required_levels": {"type": "object"},
            "required_context_limit": {"type": "integer"},
            "required_data_class": {"type": "string"},
            "policy_labels": {"type": "array", "items": string},
            "required_connector_capabilities": {
                "type": "array", "items": string,
                "description": "informational constraints echoed to the "
                               "foreman — never used to choose anything here",
            },
            "budget_ceiling_usd": {"type": "number"},
            "budget_remaining_usd": {"type": "number"},
            "attempt_deadline": {"type": "string"},
            "valid_for_s": {"type": "integer"},
            "previous_route_digest": {"type": "string"},
            "requester": string,
        },
        "required": ["version", "parent_run_id", "step_id", "generation",
                     "brief_digest", "required_levels", "requester"],
    }
    paths["/api/v1/execution-decision"] = {
        "post": {
            "operationId": "postExecutionDecision",
            "summary": "ACP-ROUTER-001: just-in-time execution decision — a closed v1 "
                       "request (parent/step/generation, brief digest, context "
                       "reference digests, raw per-category levels, context limit, "
                       "data class, policy labels, connector capabilities, budget, "
                       "deadline, requester, optional previous route digest) returns "
                       "a canonical SHA-256-digestable route receipt: the exact "
                       "ordered model/provider candidates with price basis and "
                       "eligibility evidence, the exact exclusions and gate evidence, "
                       "the policy-bound valid_until, and the chosen head ONLY when "
                       "the route is eligible and OPEN. No eligible route yields "
                       "eligible=false + a machine-readable refusal — never a "
                       "requirements-unmet fallback. Model/provider only: no harness, "
                       "connector, tool, workspace or dispatch decision exists here. "
                       "A durable write: one append-only issuance record per issued "
                       "receipt, so it requires the edit key (H1-F4). It never "
                       "creates signing material — an unkeyed install answers 503 "
                       "RECEIPT_KEY_UNAVAILABLE until the operator runs "
                       "`router_decision.py --init-receipt-key`.",
            "security": [{"EditApiKey": []}],
            "requestBody": {
                "required": True,
                "content": {"application/json": {"schema": execution_decision_schema}},
            },
            "responses": {"200": JSON_RESPONSE, "400": ERROR_RESPONSES["400"],
                          "401": {"description": "missing or wrong edit key"},
                          "403": {"description": "read-only mode: this endpoint "
                                                 "appends a durable issuance record"},
                          "503": {"description": "no operator-bootstrapped signing "
                                                 "key (RECEIPT_KEY_UNAVAILABLE)"},
                          "500": ERROR_RESPONSES["500"]},
        }
    }
    paths["/api/v1/execution-decision/verify"] = {
        "post": {
            "operationId": "postExecutionDecisionVerify",
            "summary": "ACP-ROUTER-001: verify a route receipt — binds the receipt to "
                       "the step being executed (expected parent_run_id + step_id, "
                       "optional generation/head), recomputes the canonical digest "
                       "(covering every authority-bearing field including expiry), "
                       "checks the server signature and the durable issuance record, "
                       "and refuses an expired receipt explicitly against BOTH the "
                       "supplied clock and the host wall clock. Body is the envelope "
                       "{\"receipt\": {...}, \"expect\": {\"parent_run_id\": ..., "
                       "\"step_id\": ...}}; a bare receipt is refused as "
                       "RECEIPT_UNBOUND_EXPECTATION. 200 only when ok=true; a refusal "
                       "is 409. Read-only.",
            "security": [],
            "requestBody": {
                "required": True,
                "content": {"application/json": {"schema": {"type": "object"}}},
            },
            "responses": {"200": JSON_RESPONSE, "400": ERROR_RESPONSES["400"],
                          "409": {"description": "verification refused (ok=false) — "
                                                 "expired, not issued here, bound to a "
                                                 "different step, or unbound call"},
                          "500": ERROR_RESPONSES["500"]},
        }
    }
    nullable_string = {"type": ["string", "null"]}
    nullable_number = {"type": ["number", "null"]}
    listing_operations = (
        (
            "provider",
            "updateProviderListing",
            ["id"],
            {
                "id": string,
                "plan": string,
                "quota_unit": string,
                "windows": string,
                "concurrency": {"type": ["integer", "null"]},
                "tos_class": string,
                "data_class": string,
                "valid_from": nullable_string,
                # TR-200: providers.valid_to removed with the column (0/29 set).
                "archive": {"type": "boolean"},
            },
        ),
        (
            "model",
            "updateModelListing",
            ["provider", "model"],
            {
                "provider": string,
                "model": string,
                "normalized_price": nullable_number,
                "price_evidence": string,
                "public_price": nullable_number,
                "public_in_per_m": nullable_number,
                "public_out_per_m": nullable_number,
                "data_class": string,
                "plan_tier": {"type": ["integer", "null"]},
                "valid_from": nullable_string,
                "valid_to": nullable_string,
                "archive": {"type": "boolean"},
                "token_factor": {"type": "number"},
                "disabled": {"type": "boolean"},
                "disabled_reason": string,
            },
        ),
        (
            "profile",
            "updateProfileListing",
            ["id"],
            {
                "id": string,
                "title": string,
                "created_at": nullable_string,
                # TR-200: the max_*_per_provider columns were removed (0/11 set;
                # diversity caps live in quota-state.json globals).
            },
        ),
    )
    for kind, operation_id, required, properties in listing_operations:
        paths[f"/listings/{kind}"] = {
            "post": _post_operation(
                operation_id,
                f"Append a validated {kind} listing update",
                properties,
                required,
            )
        }

    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Task Router API",
            "version": "1.0.0",
            "description": "Fail-open routing reads with API-key-gated listing and state edits.",
        },
        "servers": [{"url": "http://127.0.0.1:9092"}],
        "paths": paths,
        "components": {
            "securitySchemes": {
                "EditApiKey": {
                    "type": "apiKey",
                    "in": "header",
                    "name": "X-API-Key",
                    "description": "Required for mutations when launched in edit mode.",
                }
            }
        },
    }


OPENAPI = build_openapi()


def _read_jsonl(name: Any):
    """TR-277: routed through the runtime data cache (read once, invalidate on
    file change). The raw path read stays as the fallback if the cache cannot
    load (fail-open)."""
    path = DATA_DIR / f"{name}.jsonl"
    try:
        rows, _meta = router_data_cache.cached_read_jsonl(path)
        return rows
    except Exception:  # noqa: BLE001 — cache failure falls back to a direct read
        rows = []
    try:
        with path.open() as handle:
            for number, line in enumerate(handle, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path.name} line {number}: {exc}") from exc
                if isinstance(row, dict):
                    rows.append(row)
        return rows
    except FileNotFoundError:
        return []


def _ui_registry_edit(body: Any, headers: Any, edit_key: Any) -> tuple:
    """TR-155: guarded edit - see router_ui_page.registry_edit for the guarantees."""
    status, payload, _check = router_ui_page.registry_edit(
        body,
        headers.get("x-edit-key") or headers.get("x-api-key"),
        edit_key,
        {
            "models": _read_jsonl("models"),
            "model_tier": _read_jsonl("model_tier"),
            "category_levels": _read_jsonl("category_levels"),
            "quality_estimates": _read_jsonl("quality_estimates"),
            "providers": _read_jsonl("providers"),
        },
        os.path.join(REPO, "data", "lifecycle.jsonl"),
        os.path.join(REPO, "data", "registry-edits.jsonl"),
        actor="ui",
    )
    return status, payload


def _subprocess_json(script: Any, args: Any, timeout: int=60):
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *[str(arg) for arg in args]],
        check=False, cwd=REPO,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"exit {proc.returncode}"
        raise RuntimeError(f"{script}: {detail}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"{script} returned invalid JSON: {proc.stdout[:200]}"
        ) from exc


def _subprocess_text(script: Any, args: Any, timeout: int=60):
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *[str(arg) for arg in args]],
        check=False, cwd=REPO,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"exit {proc.returncode}"
        raise RuntimeError(f"{script}: {detail}")
    return proc.stdout.strip()


def _require_object(body: Any):
    if not isinstance(body, dict):
        raise ValueError("JSON body must be an object")  # noqa: TRY004 — ValueError maps to HTTP 400
    return body


def _required_strings(body: Any, *names: Any) -> None:
    for name in names:
        if not isinstance(body.get(name), str) or not body[name].strip():
            raise ValueError(f"{name} must be a non-empty string")


def _listing_spec(kind: Any):
    return {
        "provider": ("providers", ("id",)),
        "model": ("models", ("provider", "model")),
        "profile": ("task_profiles", ("id",)),
    }[kind]


def _append_listing(kind: Any, body: Any) -> dict:
    """Validate against the table shape and append one crash-visible JSONL row."""
    table, required = _listing_spec(kind)
    body = dict(_require_object(body))
    _required_strings(body, *required)
    # TR-199 (spec R4): no anonymous dates — an appended model/provider row
    # carrying a lifecycle date must name its evidence.
    if table in lifecycle_gate.TABLE_KEYS:
        lifecycle_gate.gate_rows(table, [body])
    existing = _read_jsonl(table)
    known = set().union(*(row.keys() for row in existing)) if existing else set(body)
    unknown = sorted(set(body) - known)
    if unknown:
        raise ValueError(f"unknown {kind} fields: {', '.join(unknown)}")
    path = DATA_DIR / f"{table}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    state_dir = Path(
        os.environ.get("ROUTER_STATE_DIR", Path.home() / ".hermes" / "model-router")
    )
    state_dir.mkdir(parents=True, exist_ok=True)
    lock_path = state_dir / "listing-updates.lock"
    with lock_path.open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with path.open("a") as handle:
            handle.write(json.dumps(body) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    return {"appended": True, "listing": kind, "row": body}


def _latest_chains() -> dict:
    snapshots = sorted(DOCS_DIR.glob("chains-*.md"), reverse=True)
    if snapshots:
        latest = snapshots[0]
        return {"source": str(latest), "snapshot": latest.read_text()}
    registry = Path(os.environ.get("ROUTING_REGISTRY", REPO / "registry.json"))
    try:
        doc = json.loads(registry.read_text())
        return {
            "source": str(registry),
            "generated_at": doc.get("generated_at"),
            "tables": sorted((doc.get("tables") or {}).keys()),
        }
    except Exception as exc:  # noqa: BLE001 — fail-open contract
        return {"error": f"no chain snapshot available: {exc}"}


class RouterApplication:
    def __init__(self, mode: Any, edit_key: Any, surface: Any=None) -> None:
        self.mode = mode
        self.edit_key = edit_key
        # TR-276: which surface this process serves (api|proxy|ui|all). The
        # instance carries it so an in-process app is truthful without main()
        # having run; the process-wide _SURFACE_MODE stays the boot record.
        self.surface = set_surface_mode(surface)
        self.lifecycle = router_drain.DrainController()
        self.runtime_identity = router_drain.runtime_identity()
        self.openapi = OPENAPI
        self.operations = self._operation_map()
        # TR-129: populated by main() from the upstream's /v1/capabilities at
        # startup (advisory metadata; empty dict when the probe has not run).
        self.hermes_capabilities = {}

    def _operation_map(self):
        result = {}
        for path, path_item in self.openapi["paths"].items():
            for method, operation in path_item.items():
                if method.lower() in {"get", "post", "put", "patch", "delete"}:
                    result[operation["operationId"]] = (method.upper(), path, operation)
        return result

    def _authorize(self, headers: Any) -> tuple | None:
        if self.mode == "read-only":
            # TR-276: the body keeps its pinned shape ("read-only mode" — the
            # muster battery greps it) and gains the reason the brief asks
            # for: which auth mode refused, and where a write is accepted.
            return 403, {
                "error": "read-only mode",
                "reason": "the process runs --mode read-only; restart with "
                          "--mode edit and ROUTER_EDIT_API_KEY to accept "
                          "authenticated mutations",
            }
        supplied = headers.get("x-api-key", "")
        if not supplied or not hmac.compare_digest(supplied, self.edit_key):
            return 401, {"error": "unauthorized"}
        return None

    def dispatch(self, method: Any, path: Any, query: Any=None, body: Any=None, headers: Any=None):
        query = query or {}
        headers = headers or {}
        # TR-276: the surface gate runs FIRST — before routing, before auth,
        # before the 405 — so a read-only instance answers every mutation with
        # the same named refusal and never leaks a 500 from a handler the
        # surface was never meant to serve.
        surface = getattr(self, "surface", None) or surface_mode_name()
        if method in ("POST", "PUT", "PATCH", "DELETE"):
            if surface == "ui":
                return 403, _read_only_body(surface)
            if surface == "api" and not _is_listing_path(path):
                return 403, _read_only_body(surface)
            if surface == "proxy" and path not in PROXY_PATHS \
                    and not _is_listing_path(path):
                return 403, _read_only_body(surface)
        if method == "GET":
            if path == "/openapi.json":
                return 200, self.openapi
            if path == "/":
                payload = router_health.health(mode=self.mode)
                # TR-129: what the upstream /v1/capabilities probe learned at
                # startup (additive; empty when the probe has not run).
                if self.hermes_capabilities:
                    payload["hermes_upstream"] = self.hermes_capabilities
                payload["_links"] = {
                    "health": "/health",
                    "model_status": "/model_status?provider=<id>",
                    "status": "/status",
                    "openapi": "/openapi.json",
                }
                return 200, payload
            if path == "/v1/capabilities":
                # TR-140: callers must be able to discover the upstream's surface
                # through the proxy instead of guessing at it. Live probe first
                # (so a restarted gateway is not misrepresented), then the
                # startup probe, then an honest error — never an invented
                # capability.
                live = _hermes_capabilities_metadata(_hermes_upstream_base())
                cached = getattr(self, 'hermes_capabilities', {}) or {}
                if not live.get('error'):
                    return 200, {'proxy': 'task-router', 'upstream': live, 'source': 'live'}
                if cached:
                    return 200, {'proxy': 'task-router', 'upstream': cached, 'source': 'startup-probe',
                                 'stale': True, 'live_error': live.get('error')}
                return 200, {'proxy': 'task-router', 'upstream': None, 'source': 'unavailable',
                             'error': live.get('error') or 'capabilities unavailable'}
            if path == "/api/ui/registry":
                # TR-155 (read half): browse the registry with the lane detail as a JOIN across the
                # tables, so every number on screen names the file it came from.
                return 200, router_ui_page.registry_browse(query, {
                    "models": _read_jsonl("models"),
                    "model_tier": _read_jsonl("model_tier"),
                    "category_levels": _read_jsonl("category_levels"),
                    "quality_estimates": _read_jsonl("quality_estimates"),
                    "providers": _read_jsonl("providers"),
                })
            if path == "/api/ui/chain":
                # TR-154: why this lane and not that one - the chain in order + every exclusion.
                project = query.get("project")
                if isinstance(project, list):
                    project = project[0] if project else None
                project = project or "coding-hermes-scheduler"
                argv = [project, "--format", "json"]
                prof = query.get("profile")
                if isinstance(prof, list):
                    prof = prof[0] if prof else None
                if prof:
                    argv += ["--profile", prof]
                for key, flag in (("sort", "--sort"), ("window_h", "--window-h")):
                    value = query.get(key)
                    if isinstance(value, list):
                        value = value[0] if value else None
                    if isinstance(value, str) and value.strip():
                        argv += [flag, value.strip()]
                try:
                    resolved = _subprocess_json("router_spawn.py", argv, timeout=90)
                except Exception as exc:  # noqa: BLE001 - a failed resolve is a reported error
                    return 200, {"error": f"resolve failed: {exc}", "chain": [], "exclusions": []}
                return 200, router_ui_page.chain_view(query, resolved)
            if path == "/api/ui/flow":
                # TR-153: one request end to end — envelope + ledger row + gateway session.
                return 200, router_ui_page.flow(query, router_outcomes.outcomes_path())
            if path == "/api/ui/series":
                # TR-152: traffic and cost over time, bucketed, with per-bucket sample counts.
                return 200, router_ui_page.series(
                    query, router_outcomes.outcomes_path())
            if path == "/api/ui/nohops":
                # TR-195: the no-hops rate + hourly buckets + threshold verdict.
                # The SAME hourly_nohops_rate() the alerter reads — the UI and
                # the alert can never disagree about the number.
                import router_nohops
                rows, meta = router_nohops.load_store_rows(
                    router_outcomes.outcomes_path(),
                    scan_limit=int(router_ui_page._series_float(
                        query, "scan_limit", 200000) or 200000))
                if meta.get("error"):
                    return 200, {"error": meta["error"], "rows_scanned": 0,
                                 "hours": []}
                window_h = router_ui_page._series_float(query, "window_h", 24.0)
                result = router_nohops.evaluate(
                    rows, window_h=window_h, baseline=None)
                res = dict(result["series"])
                res.update({"store": meta["store"],
                            "rows_scanned": meta["rows_scanned"],
                            "parse_failed": meta["parse_failed"],
                            "baseline_source": result["baseline_source"],
                            "threshold": result["payload"]["threshold"],
                            "threshold_source":
                                result["payload"]["threshold_source"],
                            "breached": result["payload"]["alert"],
                            # TR-344: WHICH arm fired (rate | burst | rate+burst)
                            # + the burst numbers, so the panel can never show
                            # 'not breached' while a volume alarm is live.
                            "breach_kind": result["payload"].get("breach_kind"),
                            "burst": result["payload"].get("burst"),
                            "breach_reason":
                                result["payload"]["breach_reason"]})
                return 200, res
            if path == "/api/ui/unservable":
                # TR-344: the unservable-rating census (see route-table entry).
                # One function (router_nohops.unservable_view) backs the CLI and
                # this route, so they can never disagree about a count. Fail-open:
                # an unreadable counter store is a reported error document with
                # empty buckets, never a 500 that kills the page.
                try:
                    import router_nohops as _nohops_view
                    return 200, _nohops_view.unservable_view(
                        window_h=router_ui_page._series_float(
                            query, "window_h", 24.0),
                        top_n=int(router_ui_page._series_float(
                            query, "top_n", 10) or 10),
                        scan_limit=int(router_ui_page._series_float(
                            query, "scan_limit", 200000) or 200000))
                except Exception as exc:  # noqa: BLE001
                    return 200, {"error": f"unservable census failed: {exc}",
                                 "window_h": 24.0, "buckets": [], "top_n": 10,
                                 "top": [], "total": 0}
            if path == "/api/ui/quota":
                # TR-212: the quota remaining panel (see route-table entry).
                # Fail-open like every diagnostic: a broken quota plane is a
                # reported error document, never a 500 that kills the page.
                try:
                    import router_quota_panel as quota_panel
                    return 200, quota_panel.panel_view(
                        query,
                        scan_limit=int(router_ui_page._series_float(
                            query, "scan_limit", 200000) or 200000))
                except Exception as exc:  # noqa: BLE001
                    return 200, {"error": f"quota panel failed: {exc}",
                                 "windows": [], "windows_total": 0,
                                 "burn": {"candidates": [], "summary": {},
                                          "note": "unavailable"},
                                 "generated_from": {"error": str(exc)[:200]}}
            if path == "/api/ui/board":
                # TR-150/156: the board panel's search over the repo's JSONL board.
                # TR-202: realpath — the live router_web-managed server execs this
                # file through the ~/.hermes/scripts symlink, so __file__ is the
                # link path and abspath landed _repo on ~/.hermes (no board there).
                _repo = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
                return 200, router_ui_page.board_search(
                    query, os.path.join(_repo, '.coding-hermes', 'board', 'tasks.jsonl'),
                    repo_root=_repo)
            if path == "/api/ui/ledger":
                # TR-151: the raw-data search. Reports how much of the store it read.
                return 200, ui_ledger(query)
            if path == "/api/models":
                # TR-258: every registry lane joined with the health probe and the
                # rolling averages — provider, model, status, latency (source level
                # tagged), sampled usage in the 168h window, sample count, price.
                # Local files only: a render triggers zero provider requests.
                return 200, router_models_browser.served_models_view(
                    _read_jsonl("models"))
            if path == "/api/provider-rollups":
                # TR-258: per-provider rollups derived from the SAME lane list,
                # with the totals reconciliation proven in the response.
                return 200, router_models_browser.served_provider_rollups(
                    _read_jsonl("models"))
            if path == "/health":
                payload = router_health.health(mode=self.mode)
                # ELIGIBILITY GATE (owner ruling 2026-11-11): the published
                # census — how many live lanes can act, how many cannot and
                # under which NAME. Read from the same registry tables the
                # resolver uses; a failure here never breaks /health (the
                # block reports itself unavailable instead of vanishing).
                if isinstance(payload, dict):
                    try:
                        import router_spawn as _rs
                        _tables, _src, _fb, _warn = _rs._load_registry_with_meta()
                        _census = _rs.eligibility_census(_tables)
                        payload['eligibility'] = dict(
                            _rs._eligibility_cfg(),
                            live_lanes=_census.get('live_lanes'),
                            counts=_census.get('counts'),
                            share_eligible=_census.get('share_eligible'),
                            evidence_models=_census.get('evidence_models'),
                            named=_census.get('named'),
                        )
                    except Exception as _exc:  # noqa: BLE001 — /health never 500s on this
                        payload['eligibility'] = {
                            'rule': 'unavailable',
                            'enabled': None,
                            'reason': f'census-error: {_exc}',
                        }
                # TR-172: expose this process's admission and rating-cache state.
                if isinstance(payload, dict):
                    payload['admission'] = _admission_stats()
                    # TR-276: the headroom shape the row asks for — a caller
                    # must not have to know which of the three counters above
                    # is the ceiling and which the live gauge.
                    payload['admission']['max_in_flight'] = \
                        payload['admission']['max_inflight']
                    payload['admission']['current_in_flight'] = \
                        payload['admission']['inflight']
                    # TR-274: WHICH serving path this process is running. The
                    # field names the path ('thread' | 'async') and the pool's
                    # explicit bounds when the bounded path is active, so an
                    # operator can see the serving mode and its ceiling from
                    # the same place the admission ceiling is visible.
                    payload['serving'] = serving_stats()
                    payload['classify_cache'] = classify_cache_stats()
                    payload['data_cache'] = router_data_cache.get_cache().stats()  # TR-277
                    # TR-276: the surface + identity + cache generation in one
                    # typed payload. `commit`/`code.loaded_*` stay as the load
                    # identity; `source_sha` is the brief's field name for the
                    # same value (the tree the server loaded).
                    payload['surface_mode'] = surface_mode_name()
                    try:
                        payload['cache_generation'] = int(
                            router_data_cache.get_cache().stats().get('generation', 0))
                    except Exception:  # noqa: BLE001 — the field is typed even when the cache cannot answer
                        payload['cache_generation'] = 0
                    payload['source_sha'] = payload.get('code', {}).get(
                        'loaded_source_sha', 'unknown')
                    payload['runtime'] = {
                        **self.runtime_identity,
                        **self.lifecycle.snapshot(),
                    }
                return 200, payload
            if path == "/readyz":
                state = self.lifecycle.snapshot()
                return (200 if state['ready'] else 503), state
            if path == "/model_status":
                provider = query.get("provider")
                if isinstance(provider, list):
                    provider = provider[0] if provider else None
                return 200, router_health.model_status(provider=provider)
            if path == "/status":
                return 200, {
                    "status": "ok",
                    "mode": self.mode,
                    "data_dir": str(DATA_DIR),
                    "runtime_cache": router_data_cache.get_cache().stats(),  # TR-277 stats surface
                    "profiles": len(_read_jsonl("task_profiles")),
                    "providers": len(_read_jsonl("providers")),
                    "models": len(_read_jsonl("models")),
                }
            if path == "/proxy/stats":
                # TR-144: the rolling averages the whole proxy exists to learn
                # from, per model AND per complexity band. `windows` is the one
                # knob (hours, comma separated); `grouping` collapses the keys.
                # Every window discloses how much of the ledger it scanned and
                # the cache AGE, so a stale number is visible as a stale number.
                raw_windows = query.get("windows")
                windows = None
                if isinstance(raw_windows, list):
                    raw_windows = raw_windows[0] if raw_windows else None
                if raw_windows:
                    windows = []
                    for part in str(raw_windows).split(","):
                        try:
                            h = float(part)
                        except ValueError:
                            continue
                        if h > 0:
                            windows.append(h)
                    windows = tuple(windows) or None
                grouping = query.get("grouping")
                if isinstance(grouping, list):
                    grouping = grouping[0] if grouping else None
                if grouping not in (None, "model", "band", "model_band"):
                    return 400, {"error": "grouping must be model, band or model_band"}
                try:
                    import router_outcomes as _ro
                    import router_proxy_stats as rps
                    return 200, rps.get_rollup_cached(_ro.outcomes_path(), windows=windows,
                                                      grouping=grouping or "model_band")
                except Exception as exc:  # noqa: BLE001 — fail-open, like every read
                    return 200, {"error": f"stats unavailable: {exc}"[:200], "windows": {}}
            if path == "/resolve":
                project = query.get("project")
                if isinstance(project, list):
                    project = project[0] if project else None
                profile_q = query.get("profile")
                if isinstance(profile_q, list):
                    profile_q = profile_q[0] if profile_q else None
                if not project and not profile_q:
                    return 400, {"error": "project query parameter is required"}
                if profile_q and not project:
                    # TR-REV-20261005-1: the README documents profile-only
                    # resolution on the CLI (`router spawn --profile P`); the
                    # HTTP surface dropped the ?profile= param entirely, so the
                    # documented call 400'd. Mirror the CLI: no project + a
                    # profile -> the --profile arm of router_spawn.py.
                    argv = ["--profile", str(profile_q), "--format", "json"]
                else:
                    argv = [str(project), "--format", "json"]
                    if profile_q:
                        # Same flag the CLI takes when both are given.
                        argv += ["--profile", str(profile_q)]
                # Training-data opt-in (Bane 2026-09-01): default OFF. Pass
                # ?allow_training=1 to include lanes whose terms train on
                # prompts/completions (e.g. muse-spark-1.2-contributor).
                at = query.get("allow_training")
                if at and (isinstance(at, str) and at not in ("0", "false", "no")):
                    argv.append("--allow-training")
                # TR-054: latency-tolerant resolve. ?allow_slow=1 includes lanes
                # the probe marked SLOW (worker batches on free lanes). DOWN /
                # quota / circuit gates still apply.
                aslow = query.get("allow_slow")
                if aslow and (isinstance(aslow, str) and aslow not in ("0", "false", "no")):
                    argv.append("--allow-slow")
                # TR-049: outcomes-driven ordering passthrough (same flags as
                # the CLI, so the HTTP surface can never drift from it).
                for key, flag in (("sort", "--sort"), ("backend", "--backend"),
                                  ("window_h", "--window-h")):
                    value = query.get(key)
                    if isinstance(value, list):
                        value = value[0] if value else None
                    if value:
                        argv.extend([flag, str(value)])
                merge = query.get("merge_backends")
                if isinstance(merge, list):
                    merge = merge[0] if merge else None
                if merge and str(merge) not in ("0", "false", "no"):
                    argv.append("--merge-backends")
                # TR-REV-20261005-2: an unknown project returns 400, not
                # 200-with-error-body — status-based clients must not silently
                # swallow a failed resolve (they cannot distinguish it from
                # success the way an error-inspecting client can).
                # TR-377: the resolve operation is instrumented AT the call
                # site — outcome counters/histograms move for every finish,
                # error or not (the failure arm records {'error': ...} and
                # re-raises unchanged). Exclusion codes come from the
                # resolver's own payload, so the reason vocabulary cannot
                # drift from EXCLUSION_REASON_CODES.
                _t0 = time.monotonic()
                try:
                    resolved = _subprocess_json("router_spawn.py", argv)
                except Exception as exc:  # noqa: BLE001 - failed resolve is still a resolve
                    router_prometheus.record_resolve(
                        {"error": str(exc)},
                        duration_s=time.monotonic() - _t0,
                        profile=profile_q if isinstance(profile_q, str) else None)
                    raise
                router_prometheus.record_resolve(
                    resolved,
                    duration_s=time.monotonic() - _t0,
                    profile=profile_q if isinstance(profile_q, str) else None)
                if isinstance(resolved, dict) and resolved.get("error") \
                        and "not in registry" in str(resolved.get("error")):
                    return 400, resolved
                return 200, resolved
            if path == "/profiles":
                return 200, {"profiles": _read_jsonl("task_profiles")}
            if path == "/providers":
                return 200, {"providers": _read_jsonl("providers")}
            if path == "/circuit/status":
                return 200, _subprocess_json("router_circuit.py", ["status", "--json"])
            if path == "/gaps":
                return 200, _subprocess_json("router_gaps.py", ["--json"])
            if path == "/pricing":
                return 200, _subprocess_json(
                    "router_pricing.py", ["--json", "--dry-run"]
                )
            if path == "/chains":
                return 200, _latest_chains()
            return 404, {"error": "not found"}

        if method != "POST":
            return 405, {"error": "method not allowed"}
        # TR-067: the mirror can opt out of the ROUTER key when the caller's own
        # upstream credential is the real gate (default: OFF — the gate is never
        # weakened silently). Set ROUTER_PROXY_AUTH=passthrough to enable.
        proxy_passthrough = (path in PROXY_PATHS
                             and os.environ.get('ROUTER_PROXY_AUTH') == 'passthrough')
        if not proxy_passthrough:
            # TR-140: a typo must read as a typo. The auth gate used to run
            # first, so POSTing to an unknown path in read-only mode answered
            # "read-only mode" — a wrong answer that hides the real problem and
            # hides the surface the caller can use.
            if not _is_known_post_path(path):
                return 404, {"error": "not found", "path": path,
                             "hint": "this is not a POST endpoint; GET /openapi.json lists the contract",
                             "surface": known_post_paths()}
            if path not in READ_ONLY_POST_PATHS:
                # ACP-ROUTER-001: the execution-decision seam is a durable
                # WRITE (one issuance record per receipt), so it keeps the auth
                # gate like every other mutation (H1-F4). Receipt VERIFICATION
                # is a read and answers in read-only mode without the key.
                auth_error = self._authorize(headers)
                if auth_error:
                    return auth_error

        # ACP-ROUTER-001: closed v1 decision / receipt verification.
        # Fail-closed on the route: an unserviceable request is an explicit
        # machine-readable refusal — never a fabricated or fallback route. A
        # decision appends exactly one issuance record and NEVER creates
        # signing material (the key is an operator bootstrap step); a
        # verification reads only the receipt's own month file. A non-object
        # body is a named INVALID_REQUEST, not a 500.
        if path == "/api/v1/execution-decision":
            doc = router_decision.decide(body)
            return router_decision.http_status_for(doc), doc
        if path == "/api/v1/execution-decision/verify":
            # H1-F1: verification is only meaningful against an EXPECTATION, so
            # the body is either the envelope {"receipt": {...}, "expect":
            # {...}} (the normal form) or a bare receipt, which is refused as
            # RECEIPT_UNBOUND_EXPECTATION. H1-F3: a refusal is a 409, not a 200.
            if isinstance(body, dict) and isinstance(body.get("receipt"), dict):
                expect = body.get("expect", body.get("expected"))
                doc = router_decision.verify_receipt(body["receipt"], expect=expect)
            else:
                doc = router_decision.verify_receipt(body)
            return router_decision.http_status_for(doc), doc
        body = _require_object(body)

        if path == "/circuit/record":
            _required_strings(body, "provider", "model", "outcome")
            outcome = body["outcome"]
            if outcome not in {"failure", "success"}:
                return 400, {"error": "outcome must be failure or success"}
            args = [f"record-{outcome}", body["provider"], body["model"]]
            if outcome == "failure" and body.get("reason"):
                args.append(body["reason"])
            output = _subprocess_text("router_circuit.py", args)
            return 200, {
                "ok": True,
                "provider": body["provider"],
                "model": body["model"],
                "outcome": outcome,
                "output": output,
            }
        if path == "/api/ui/registry/edit":
            # TR-155 (write half). Read-only mode never reaches here: the auth gate above answers
            # 403 "read-only mode" for every mutating request. In edit mode this enforces the edit
            # key, validates (unknown category / level outside the ladder / a price an order of
            # magnitude off / a non-date / missing provenance all refuse), appends to the OVERLAY
            # channel - never a generated table - and audits every attempt including refusals.
            return router_ui_page.registry_edit(
                body,
                headers.get("x-edit-key") or headers.get("x-api-key"),
                self.edit_key or "",
                {
                    "models": _read_jsonl("models"),
                    "model_tier": _read_jsonl("model_tier"),
                    "category_levels": _read_jsonl("category_levels"),
                    "quality_estimates": _read_jsonl("quality_estimates"),
                    "providers": _read_jsonl("providers"),
                },
                os.path.join(REPO, "data", "lifecycle.jsonl"),
                os.path.join(REPO, "data", "registry-edits.jsonl"),
                actor="ui",
            )[1] if False else _ui_registry_edit(body, headers, self.edit_key or "")
        if path == "/ledger/start":
            _required_strings(body, "provider", "model")
            args = ["start", "--provider", body["provider"], "--model", body["model"]]
            for field, flag in (
                ("project", "--project"),
                ("profile", "--profile"),
                ("hop", "--hop"),
                ("requested_pair", "--requested-pair"),
                ("reason", "--reason"),
                ("trace_id", "--trace-id"),
            ):
                if body.get(field) is not None:
                    args.extend([flag, body[field]])
            trace_id = _subprocess_text("router_ledger.py", args)
            return 200, {"trace_id": trace_id, "outcome": "started"}
        if path == "/ledger/end":
            _required_strings(body, "trace_id", "outcome")
            if body["outcome"] not in {"success", "failure", "error"}:
                return 400, {"error": "outcome must be success, failure, or error"}
            args = ["end", "--trace-id", body["trace_id"], "--outcome", body["outcome"]]
            for field, flag in (
                ("latency_ms", "--latency-ms"),
                ("error_class", "--error-class"),
                ("tokens_in", "--tokens-in"),
                ("tokens_out", "--tokens-out"),
                ("reason", "--reason"),
            ):
                if body.get(field) is not None:
                    args.extend([flag, body[field]])
            trace_id = _subprocess_text("router_ledger.py", args)
            return 200, {"trace_id": trace_id, "outcome": body["outcome"]}
        if path.startswith("/listings/"):
            kind = path.rsplit("/", 1)[-1]
            if kind in {"provider", "model", "profile"}:
                return 200, _append_listing(kind, body)
        if path == "/api/v1/outcomes":
            # TR-049 ingest. A malformed payload is a caller bug -> 400 with
            # every problem named; a STORE problem is fail-open -> 200 with
            # appended=false + the reason (the reporter must never be blocked
            # by our disk, and the caller retries on the next tick).
            #
            # TR-065 owner fix (Bane 2026-11-03): a report landing in the store
            # is exactly the moment the rolling averages went stale, so refresh
            # them here (TTL-gated, fail-open) instead of leaving it to a cron.
            try:
                result = router_outcomes.ingest(body)
            except ValueError as exc:
                return 400, {"error": str(exc)}
            try:
                if result.get("appended"):
                    import router_store_sync as _rss
                    _rss.sync_if_due()
            except Exception:  # noqa: BLE001 — never fail an ingest over stats
                pass
            return 200, result
        if path in PROXY_PATHS:
            # TR-067 Path B: mirror endpoint — classify (or take the declared
            # profile), build the chain internally, call the upstream gateway
            # with a bounded fallback ladder, return the upstream response shape
            # plus additive _router metadata.
            # TR-129: /v1/responses through a Hermes-gateway upstream speaks the
            # gateway's session protocol (X-Hermes-Session-Key forward,
            # X-Hermes-Session-Id echo, SSE keepalive handling, idle deadline).
            # The OpenAI chat path keeps its original handler.
            if path == "/v1/responses":
                return _hermes_proxy_chat(body, headers)
            # TR-145: the client surface drops the internal routing markers; the
            # in-process consumers keep them (see _client_body).
            chat_status, chat_payload = proxy_chat(path, body, headers)
            return chat_status, _client_body(chat_payload)
        return 404, {"error": "not found"}

    def tools(self):
        """Mechanically derive MCP tools from OpenAPI paths and operations."""
        tools = []
        for name, (_method, _path, operation) in self.operations.items():
            properties = {}
            required = []
            for parameter in operation.get("parameters", []):
                properties[parameter["name"]] = parameter.get("schema", {})
                if parameter.get("required"):
                    required.append(parameter["name"])
            request_schema = (
                operation.get("requestBody", {})
                .get("content", {})
                .get("application/json", {})
                .get("schema", {})
            )
            properties.update(request_schema.get("properties", {}))
            required.extend(request_schema.get("required", []))
            schema = {"type": "object", "properties": properties}
            if required:
                schema["required"] = list(dict.fromkeys(required))
            tools.append(
                {
                    "name": name,
                    "description": operation.get("summary", name),
                    "inputSchema": schema,
                }
            )
        return tools

    def call_tool(self, name: Any, arguments: Any, headers: Any):
        if name not in self.operations:
            raise ValueError(f"unknown tool: {name}")
        if not isinstance(arguments, dict):
            raise ValueError("tool arguments must be an object")  # noqa: TRY004 — ValueError maps to HTTP 400
        method, path, operation = self.operations[name]
        query = {}
        query_names = {
            parameter["name"]
            for parameter in operation.get("parameters", [])
            if parameter.get("in") == "query"
        }
        for key in query_names:
            if key in arguments:
                query[key] = arguments[key]
        body = None
        if operation.get("requestBody"):
            body = {
                key: value for key, value in arguments.items() if key not in query_names
            }
        return self.dispatch(method, path, query=query, body=body, headers=headers)

    def mcp(self, request: Any, headers: Any) -> dict | dict[str, Any]:
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
            return self._rpc_error(
                request.get("id") if isinstance(request, dict) else None,
                -32600,
                "Invalid Request",
            )
        rpc_id = request.get("id")
        method = request.get("method")
        try:
            if method == "initialize":
                result = {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {
                        "name": "task-router-openapi-mcp",
                        "version": "1.0.0",
                    },
                }
            elif method == "tools/list":
                result = {"tools": self.tools()}
            elif method == "tools/call":
                params = request.get("params") or {}
                if not isinstance(params, dict) or not params.get("name"):
                    raise ValueError("tools/call requires params.name")
                status, payload = self.call_tool(
                    params["name"], params.get("arguments") or {}, headers
                )
                result = {
                    "content": [{"type": "text", "text": json.dumps(payload)}],
                    "structuredContent": payload,
                    "isError": status >= 400 or "error" in payload,
                }
            else:
                return self._rpc_error(rpc_id, -32601, "Method not found")
            return {"jsonrpc": "2.0", "id": rpc_id, "result": result}
        except ValueError as exc:
            return self._rpc_error(rpc_id, -32602, str(exc))
        except Exception as exc:  # noqa: BLE001 — fail-open contract
            return self._rpc_error(rpc_id, -32603, str(exc))

    @staticmethod
    def _rpc_error(rpc_id: Any, code: Any, message: Any) -> dict:
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "error": {"code": code, "message": message},
        }


PROXY_PATHS = ("/v1/chat/completions", "/v1/responses")

#: ACP-ROUTER-001: POST paths that are READS (compute-only, never mutate) and
#: therefore answer in read-only mode WITHOUT the edit key — the same trust
#: model as GET /resolve. Everything else stays behind _authorize.
#:
#: TR-049 REPORTING SURFACE (Bane 2026-11-03): `/api/v1/outcomes` is here BY
#: DESIGN, not by oversight. It does not touch router config, the registry or
#: any execution decision: it appends to the local measured-outcome store that
#: only READERS consume (the averages and the chain sort). Requiring the edit
#: key would mean a finished session could not report its own cost back — the
#: whole point of the self-report path — while the hourly importer wrote the
#: very same rows from cron. Keep it open; keep everything that mutates config
#: or issues decisions closed. (TR-361; superseded contract asserted in
#: tests/test_server.py::test_outcome_ingest_is_key_gated_like_every_mutation.)
#:
#: H1-F4: `/api/v1/execution-decision` is deliberately NOT here. It appends an
#: issuance record on every successful call, and an unauthenticated durable
#: write into the router state dir is exactly what the "read-only" label used
#: to hide. Verification (`.../verify`) is a genuine read: it is served
#: anonymously, but it reads only the receipt's own month file and writes
#: nothing.
READ_ONLY_POST_PATHS = (
    "/api/v1/execution-decision/verify",
    "/api/v1/outcomes",
)

#: POST paths that are NOT in the OpenAPI contract because they are dynamic.
_DYNAMIC_POST_PREFIXES = ("/listings/",)


# ---------------------------------------------------------------------------
# TR-276: SURFACE MODES — one binary, explicit surfaces.
#
# Three services run the same file today (API :9092, proxy :9391, web UI
# :9093) and the mode is decided by CLI flags nobody reads back, so "am I
# hitting the right process" had to be answered by guessing a port (REVIEW-
# TR-001; the second undocumented instance). `--surface {api,proxy,ui,all}`
# (default `all` for back-compat) makes the surface explicit, loggable at
# boot, and visible on /health next to the cache generation and admission
# headroom.
#
# Deliberate naming: `--mode` already means the AUTH mode (read-only|edit) —
# the systemd units, docs/integration.md, the muster battery and
# tests/test_muster_spec_parity.py all pin it — so the new axis takes a new
# flag. Surface refusal bodies name the surface ("ui mode is read-only");
# the AUTH refusal keeps its pinned body ("read-only mode") + the reason.
# ---------------------------------------------------------------------------
_SURFACE_MODES = ("api", "proxy", "ui", "all")
_DEFAULT_SURFACE_MODE = "all"
_SURFACE_MODE = {"name": None}

#: Deprecated aliases accepted for the launch lines this row replaces; each
#: maps onto its canonical surface.
_SURFACE_ALIASES = {
    "api-server": "api",
    "proxy-server": "proxy",
    "ui-server": "ui",
}


def normalize_surface_mode(value: Any) -> str:
    """Map a --surface value (or legacy alias) onto a canonical surface."""
    raw = str(value or "").strip().lower()
    return _SURFACE_ALIASES.get(raw, raw)


def set_surface_mode(value: Any) -> str:
    """Record the process surface; the single write point, called by main()."""
    _SURFACE_MODE["name"] = normalize_surface_mode(value)
    return _SURFACE_MODE["name"]


def surface_mode_name() -> str:
    """The ACTIVE surface (api|proxy|ui|all), as /health reports it."""
    return _SURFACE_MODE["name"] or _DEFAULT_SURFACE_MODE


def _read_only_body(mode: Any) -> dict:
    """The TR-276 surface-refusal body: which mode refused, and why.

    The reason is not decoration: a caller that just learned its write hit
    the wrong instance must be able to read WHERE the write would be
    accepted without grepping the source.
    """
    reasons = {
        "ui": "the ui surface is the read-only data plane; mutations need "
              "--surface api or --surface all with an edit key",
        "api": "the api surface serves reads and operator endpoints; run "
               "--surface all (with --mode edit and an edit key) to mutate",
        "proxy": "the proxy surface only accepts /v1/chat/completions, "
                 "/v1/responses and /listings/* appends; every other "
                 "mutation is refused here",
    }
    return {
        "error": f"{mode} mode is read-only",
        "reason": reasons.get(mode, f"the {mode} surface does not serve mutations"),
    }


def _is_listing_path(path: Any) -> bool:
    """The learn pipeline's /listings/<kind> appends (the proxy's one write)."""
    return any(
        str(path).startswith(prefix) and len(str(path)) > len(prefix)
        for prefix in _DYNAMIC_POST_PREFIXES
    )


def known_post_paths() -> list:
    """Every path this server answers a POST on (TR-140).

    The auth gate runs before path resolution, so an unknown POST in read-only
    mode used to answer "read-only mode" — a wrong answer to a question nobody
    asked: the caller had a typo, not a permission problem. This is the surface
    the 404 can name instead.
    """
    paths = set(PROXY_PATHS)
    try:
        for path, item in build_openapi().get("paths", {}).items():
            if "post" in item:
                paths.add(path)
    except Exception:  # noqa: BLE001, S110 — advisory: a broken contract must not block serving
        pass
    return sorted(paths)


def _is_known_post_path(path: Any):
    if path in PROXY_PATHS:
        return True
    try:
        if "post" in (build_openapi().get("paths", {}).get(path) or {}):
            return True
    except Exception:  # noqa: BLE001
        return True          # fail-open: never turn a real endpoint into a 404
    return any(path.startswith(p) and len(path) > len(p) for p in _DYNAMIC_POST_PREFIXES)



#: TR-129: the upstream is the REAL Hermes gateway when ROUTER_PROXY_UPSTREAM
#: points at one (the deployment recipe names the gateway's own port; the
#: legacy default is the gateway too). Feature-detect via /v1/capabilities.
_HERMES_CAPABILITY_MARKER = 'hermes.api_server.capabilities'
_HERMES_DEFAULT_UPSTREAM = 'http://127.0.0.1:8642'

#: SOURCE B caps session keys at 256 chars (the gateway echoes the key back in
#: a response header — a longer key is a header-injection risk on that path).
_HERMES_MAX_SESSION_HEADER_LEN = 256

#: TR-129 idle deadline (SOURCE A): a gateway turn that produces no real SSE
#: event for this long is aborted so the ladder can advance. Keepalives are
#: deliberately NOT activity (gateway emits them on a bare timer regardless of
#: agent liveness — a keepalive reset would disable the deadline entirely).
_HERMES_IDLE_TIMEOUT_S = 300.0


class _HermesIdleTimeout(Exception):
    """The idle deadline fired: no real SSE event inside the budget."""


class _HermesIdleWatch:
    """Resettable idle deadline for one gateway stream (SOURCE A turnWatch).

    Real events call reset(); the reader checks expired() BEFORE each blocking
    readline, so a keepalive-only stream dies inside the budget instead of
    hanging until the socket does. _clock is injectable for tests.
    """

    def __init__(self, timeout_s: Any, _clock: Any=time.monotonic) -> None:
        self._timeout_s = float(timeout_s)
        self._clock = _clock
        self._deadline = _clock() + self._timeout_s
        self.fired = False

    def reset(self) -> None:
        self._deadline = self._clock() + self._timeout_s

    def expired(self):
        if self.fired:
            return True
        if self._clock() >= self._deadline:
            self.fired = True
        return self.fired


def _hermes_idle_timeout_s():
    raw = os.environ.get('ROUTER_HERMES_IDLE_TIMEOUT_S', '')
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return _HERMES_IDLE_TIMEOUT_S
    return val if val > 0 else _HERMES_IDLE_TIMEOUT_S


def _sse_lines(reader: Any, watch: Any=None):
    """Yield raw SSE lines from `reader`, enforcing the idle watch.

    The deadline check sits BEFORE the blocking readline: a stream that keeps
    bytes arriving (keepalives) but produces no real event still trips it. A
    watch-free reader (tests, buffered bodies) never times out.
    """
    while True:
        if watch is not None and watch.expired():
            raise _HermesIdleTimeout('no real SSE event inside the idle budget')
        line = reader.readline()
        if not line:
            return
        yield line


def _read_hermes_sse(lines: Any, on_event: Any=None, watch: Any=None):
    """Consume a Hermes gateway /v1/responses SSE stream to its terminal event.

    SOURCE A parser semantics: `event:` sets the event name, `data:` lines
    accumulate, a blank line dispatches, a JSON body's `type` field wins over
    the event: line. SSE comments (`: keepalive` — the gateway's idle-time
    frame) are skipped WITHOUT counting as activity. response.completed
    returns the inner response envelope; response.failed raises (a failed turn
    is not a servable answer). Any other typed event is real activity and
    resets the idle watch. A stream that ends without a terminal event raises
    (SOURCE A: that is a transient — the gateway died mid-turn).

    `lines` is any iterable of raw lines (the _sse_lines generator carries the
    idle enforcement; a plain list works for buffered bodies/tests).
    """
    event_name = ''
    data_lines = []
    for raw in lines:
        if isinstance(raw, bytes):
            raw = raw.decode('utf-8', errors='replace')
        line = raw.rstrip('\r\n')
        if line == '':
            if data_lines:
                data = '\n'.join(data_lines)
                try:
                    payload = json.loads(data)
                except ValueError:
                    payload = None        # non-JSON data: activity, keep reading
                evt = (payload.get('type') if isinstance(payload, dict) else None) \
                    or event_name
                if evt in ('response.completed', 'response.failed'):
                    if watch is not None:
                        watch.reset()
                    if on_event is not None:
                        on_event(evt)
                    if not isinstance(payload, dict) or \
                            not isinstance(payload.get('response'), dict):
                        raise ValueError(f'{evt} envelope without a response object')
                    if evt == 'response.failed':
                        raise ValueError('upstream turn failed: response.failed')
                    return payload['response']
                if evt:                    # any typed event = real activity
                    if watch is not None:
                        watch.reset()
                    if on_event is not None:
                        on_event(evt)
                event_name = ''
                data_lines = []
            continue
        if line.startswith(':'):
            # SSE comment — the gateway's keepalive. Deliberately NOT activity
            # (same ruling as the scheduler's readSSEResponse).
            continue
        if line.startswith('event:'):
            event_name = line[len('event:'):].strip()
            continue
        if line.startswith('data:'):
            data_lines.append(line[len('data:'):].strip())
            continue
        # Unknown line shape: ignore (fail-open; SOURCE A keeps reading too).
    raise ValueError('upstream SSE stream ended without a terminal event')


def _hermes_session_key_error(session_key: Any) -> str | None:
    """Validate a caller-declared X-Hermes-Session-Key (SOURCE B rules).

    Returns None when usable (possibly the stripped value), or the 400 error
    message when the gateway itself would reject it. Absent/empty is valid —
    the header is optional.
    """
    if session_key is None:
        return None
    raw = str(session_key).strip()
    if not raw:
        return None
    if re.search(r'[\r\n\x00]', raw):
        return 'Invalid session key (control characters are not allowed)'
    if len(raw) > _HERMES_MAX_SESSION_HEADER_LEN:
        return f'Session key too long (max {_HERMES_MAX_SESSION_HEADER_LEN} chars)'
    return None


def _caller_session_key(headers: Any) -> tuple:
    """The caller's X-Hermes-Session-Key for the LEDGER (TR-173).

    Returns (key_or_None, error_or_None). The key is the caller's own join id —
    for the scheduler that is the TICK it is serving — validated with the SAME
    rules the forwarded header is (`_hermes_session_key_error`), so a value the
    gateway itself would reject is never persisted either. Absent header ->
    (None, None); a value that fails validation -> (None, reason). Never
    invents a placeholder: "no key" is None, on purpose.
    """
    if not isinstance(headers, dict):
        return None, None
    raw = headers.get('X-Hermes-Session-Key')
    if raw is None:
        raw = headers.get('x-hermes-session-key')
    if not raw:
        return None, None
    key_error = _hermes_session_key_error(raw)
    if key_error is not None:
        return None, key_error
    return str(raw).strip(), None


# ---------------------------------------------------------------- TR-151 UI API

_UI_LEDGER_DEFAULT_LIMIT = 50
_UI_LEDGER_MAX_LIMIT = 500
#: Rows the search will read before it stops. Reported back, never hidden: a search that silently
#: truncated is exactly how a browser looks complete when it is not.
_UI_LEDGER_SCAN_LIMIT = 200000


def _ui_one(query: Any, name: Any, default: Any=None):
    v = (query or {}).get(name)
    if isinstance(v, list):
        v = v[0] if v else None
    return v if v not in (None, '') else default


def _ui_int(query: Any, name: Any, default: Any):
    try:
        return int(str(_ui_one(query, name, default)).strip())
    except (TypeError, ValueError, AttributeError):
        return default


def _ui_float(query: Any, name: Any) -> float | None:
    v = _ui_one(query, name)
    if v is None:
        return None
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


def ui_ledger(query: Any) -> dict:
    """TR-151: search the outcome ledger and say how much of it was actually read.

    The ledger is the raw data every other stats surface summarises, so a browser over it must not
    imply completeness it does not have: every response carries rows_scanned, scan_limit,
    scan_truncated and total_matched, and `truncated` is true whenever either the scan window or the
    page cut the result short.

    `order=recent` (the default) reads the newest scan_limit rows and serves them newest-first: a
    browser over 325k rows has to start at the newest end, or it shows the oldest rows first and
    looks empty of anything current. `order=oldest` walks from the head for replay-style reading.
    """
    q = (_ui_one(query, 'q') or '').lower()
    f_outcome = _ui_one(query, 'outcome')
    f_source = _ui_one(query, 'complexity_source')
    f_provider = _ui_one(query, 'provider')
    f_model = _ui_one(query, 'model')
    f_band = _ui_one(query, 'band')
    since = _ui_float(query, 'since')
    until = _ui_float(query, 'until')
    order = (_ui_one(query, 'order') or 'recent').lower()
    limit = max(1, min(_ui_int(query, 'limit', _UI_LEDGER_DEFAULT_LIMIT), _UI_LEDGER_MAX_LIMIT))
    offset = max(0, _ui_int(query, 'offset', 0))
    scan_limit = max(1, _ui_int(query, 'scan_limit', _UI_LEDGER_SCAN_LIMIT))

    path = router_outcomes.outcomes_path()
    size = os.path.getsize(path) if os.path.exists(path) else None
    scanned = 0
    matched = 0
    page = []
    scan_truncated = False

    def _lines():
        if order != 'recent':
            with open(path, encoding='utf-8', errors='replace') as fh:
                for line in fh:
                    if line.strip():
                        yield line
            return
        import collections
        tail = collections.deque(maxlen=scan_limit)
        with open(path, encoding='utf-8', errors='replace') as fh:
            for line in fh:
                if line.strip():
                    tail.append(line)
        nonlocal scan_truncated
        scan_truncated = len(tail) >= scan_limit
        for line in reversed(tail):
            yield line

    try:
        for line in _lines():
            if scanned >= scan_limit:
                scan_truncated = True
                break
            scanned += 1
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if f_provider and d.get('provider') != f_provider:
                continue
            if f_model and d.get('model') != f_model:
                continue
            if f_source and d.get('complexity_source') != f_source:
                continue
            if f_band and str(d.get('complexity_sig') or '') != f_band:
                continue
            if f_outcome:
                ok = d.get('success')
                outcome = ('success' if ok is True else
                           'failed' if ok is False else
                           str(d.get('route_outcome') or 'unknown'))
                if f_outcome not in (outcome, str(d.get('route_outcome') or '')):
                    continue
            ts = d.get('ts')
            if since is not None and not (isinstance(ts, (int, float)) and ts >= since):
                continue
            if until is not None and not (isinstance(ts, (int, float)) and ts <= until):
                continue
            if q:
                hay = ' '.join(str(d.get(k) or '') for k in (
                    'provider', 'model', 'session_id', 'task_label', 'failure_reason',
                    'served_by_hop', 'complexity_sig', 'source_system', 'price_basis')).lower()
                if q not in hay:
                    continue
            matched += 1
            if offset <= matched - 1 < offset + limit:
                page.append(d)
    except OSError as e:
        return {'error': f'ledger unreadable: {e}', 'store': path, 'rows': [],
                'total_matched': 0, 'rows_scanned': 0, 'truncated': False,
                'scan_truncated': False}
    return {'rows': page, 'returned': len(page), 'total_matched': matched,
            'rows_scanned': scanned, 'scan_limit': scan_limit,
            'scan_truncated': scan_truncated,
            'order': order, 'scan_window': 'newest-first' if order == 'recent' else 'oldest-first',
            'offset': offset, 'limit': limit,
            'truncated': scan_truncated or matched > offset + len(page),
            'store': path, 'store_bytes': size,
            'filters': {'q': q or None, 'outcome': f_outcome, 'complexity_source': f_source,
                        'provider': f_provider, 'model': f_model, 'band': f_band,
                        'since': since, 'until': until}}


#: TR-146: the capabilities probe authenticates the way the rest of the fleet
#: does — a Bearer gateway credential resolved at runtime. Env names first
#: (the deployment artifact), then the same names in the hermes env file (the
#: source the fleet's own tools read). The value is never hardcoded, never
#: logged, and never echoed into a response body or error string.
GATEWAY_CREDENTIAL_ENV_VARS = ('GATEWAY_API_KEY', 'HERMES_API_KEY',
                               'API_SERVER_KEY')
_GATEWAY_ENV_FILE = os.path.join(os.path.expanduser('~'), '.hermes', '.env')


def _hermes_gateway_credential():
    """Resolve the gateway credential at runtime; '' when none is configured.

    Order: GATEWAY_API_KEY > HERMES_API_KEY > API_SERVER_KEY in the
    environment, then the same names in the hermes env file. The value is
    never printed, logged, or embedded in an error.
    """
    for name in GATEWAY_CREDENTIAL_ENV_VARS:
        value = (os.environ.get(name) or '').strip()
        if value:
            return value
    try:
        with open(_GATEWAY_ENV_FILE, 'r', errors='replace') as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                name, _, value = line.partition('=')
                if name.strip() in GATEWAY_CREDENTIAL_ENV_VARS:
                    value = value.strip().strip('"').strip("'").strip()
                    if value:
                        return value
    except OSError:
        pass
    return ''


def _hermes_capabilities_metadata(base: Any, _opener: Any=None):
    """Read session metadata from the upstream's /v1/capabilities at startup.

    TR-146: the probe authenticates like the rest of the fleet — the gateway
    credential is resolved at runtime and sent as the Bearer header. Where no
    credential is configured the recorded error is exactly "no gateway
    credential configured" and the doomed unauthenticated call is not fired.

    Fails OPEN: any problem is recorded in the returned dict as `error` and
    the proxy serves /v1/responses anyway (the capabilities endpoint is
    advisory; the wire behavior does not depend on it). The credential never
    appears in an error string, log line, or response body.
    """
    opener = _opener or urllib.request.urlopen
    credential = _hermes_gateway_credential()
    if not credential:
        # TR-146: no credential configured — say precisely that instead of
        # firing a call that can only end in a bare 401.
        return {'error': 'no gateway credential configured'}
    out = {}
    headers = {'User-Agent': 'task-router-proxy/1.0',
               'Authorization': 'Bearer ' + credential}
    try:
        req = urllib.request.Request(
            base.rstrip('/') + '/v1/capabilities',
            headers=headers)
        with opener(req, timeout=10) as resp:
            doc = json.loads(resp.read())
        if not isinstance(doc, dict):
            raise ValueError('capabilities payload is not an object')  # noqa: TRY004 — ValueError maps to HTTP 400
        out['object'] = doc.get('object')
        out['is_hermes_gateway'] = doc.get('object') == _HERMES_CAPABILITY_MARKER
        features = doc.get('features') if isinstance(doc.get('features'), dict) else {}
        out['responses_api'] = bool(features.get('responses_api'))
        out['session_key_header'] = features.get('session_key_header')
        out['session_continuity_header'] = features.get('session_continuity_header')
        endpoints = doc.get('endpoints') if isinstance(doc.get('endpoints'), dict) else {}
        ep = endpoints.get('responses') or {}
        out['responses_endpoint'] = ep.get('path')
        out['responses_method'] = ep.get('method')
    except Exception as exc:  # noqa: BLE001 — advisory probe must never block startup
        out['error'] = f'capabilities probe failed: {str(exc)[:200]}'
    return out


def _hermes_upstream_base():
    return os.environ.get('ROUTER_PROXY_UPSTREAM', _HERMES_DEFAULT_UPSTREAM)


def _hermes_responses_call(path: Any, body: Any, headers: Any, _opener: Any=None) -> tuple:
    """One hop to the REAL Hermes gateway on /v1/responses (SOURCE A/B wire).

    Returns (status, payload_dict, session_id). A streamed answer is consumed
    through the SSE parser (keepalives skipped, idle deadline enforced); a
    buffered JSON answer passes through. X-Hermes-Session-Id is read from the
    RESPONSE headers in both cases. HTTP error statuses are returned (not
    raised) so the ladder treats them as a step; transport failures raise.
    """
    base = _hermes_upstream_base()
    fwd_headers = {
        'Content-Type': 'application/json',
        'User-Agent': 'task-router-proxy/1.0',
    }
    for name in ('authorization', 'x-api-key'):
        if headers.get(name):
            fwd_headers[name] = headers[name]
    session_key = headers.get('x-hermes-session-key')
    if session_key:
        fwd_headers['X-Hermes-Session-Key'] = session_key
    # TR-264: the hop itself carries the deadline wire headers, sourced from
    # the ladder's derived block (x-router-deadline-echo) when present.
    for _name, _value in _deadline_wire_headers(
            headers.get('x-router-deadline-echo') or {}).items():
        fwd_headers.setdefault(_name, _value)
    # TR-264: the /v1/responses hop obeys the same forward rule as the default
    # upstream site — a declared X-Caller-Budget-S never rides through
    # unchanged; this layer charges its own elapsed time (measured by the
    # ladder into x-router-hop-elapsed-s) against the declared total before
    # the hop leaves. Parse is fail-open: a malformed header degrades to
    # forward-as-received-minus-aliases, never a failed request.
    _dl_declared, _dl_problems = _parse_caller_deadline(headers)
    try:
        _dl_elapsed = float(headers.get(ROUTER_PROXY_HOP_ELAPSED_HEADER) or 0.0)
    except (TypeError, ValueError):
        _dl_elapsed = 0.0
    for alias in ROUTER_PROXY_DEADLINE_HEADER_ALIASES:
        fwd_headers.pop(alias, None)
        fwd_headers.pop(alias.title(), None)
    fwd_headers.pop(ROUTER_PROXY_HOP_ELAPSED_HEADER, None)
    if _dl_declared.get('budget_s') is not None:
        fwd_headers['X-Caller-Budget-S'] = (
            f"{max(0.0, _dl_declared['budget_s'] - _dl_elapsed):.6f}")
        fwd_headers['X-Router-Hop-Elapsed-S'] = f'{_dl_elapsed:.3f}'
        fwd_headers['X-Caller-Deadline-Mode'] = _dl_declared.get('mode') or 'idle'
        if _dl_declared.get('margin_s') is not None:
            fwd_headers['X-Caller-Margin-S'] = f"{_dl_declared['margin_s']:.6f}"
    fwd_body = dict(body)
    want_stream = bool(fwd_body.pop('stream', None))
    # TR-355: the hop loop stamps this on a DEGRADED (requirements_unmet)
    # fallback hop; it is read here, where every hop's budget is decided, and
    # stripped below so it never reaches the upstream.
    _degraded_hop = str(fwd_headers.pop(_HOP_DEGRADED_HEADER, '') or '') == '1'
    # TR-241: one ladder helper budgets both upstream sites (the default
    # gateway caller below used to compute its own — the two disagreed).
    timeout = _hop_budget_s(want_stream, degraded=_degraded_hop)
    # TR-264: a declared budget is an upper bound for THIS hop too (this site
    # has no derive context — the ladder carries the row/envelope evidence).
    if _dl_declared.get('budget_s') is not None:
        timeout = min(timeout, max(0.0, _dl_declared['budget_s'] - _dl_elapsed))
    req = urllib.request.Request(
        base.rstrip('/') + path,
        data=json.dumps(fwd_body).encode(),
        headers=fwd_headers,
        method='POST')
    opener = _opener or urllib.request.urlopen
    try:
        resp = opener(req, timeout=timeout)
    except urllib.error.HTTPError as exc:      # a REAL response, not transport
        try:
            detail = exc.read().decode(errors='replace')[:400]
        except Exception:  # noqa: BLE001
            detail = ''
        return exc.code, {'error': detail or f'HTTP {exc.code}'}, ''
    if not hasattr(resp, '__enter__'):         # test double returning bare object
        resp = _BareResponse(resp)
    try:
        session_id = resp.headers.get('X-Hermes-Session-Id') or ''
        ctype = resp.headers.get('Content-Type') or ''
        if want_stream or 'text/event-stream' in ctype:
            events = []
            result = _read_hermes_sse(
                _sse_lines(resp, _HermesIdleWatch(_hermes_idle_timeout_s())),
                on_event=events.append)
            resp._router_events = events       # test visibility only
            return 200, result, session_id
        raw = resp.read()
        try:
            payload = json.loads(raw)
        except ValueError:
            return (resp.status if isinstance(resp.status, int) else 200), \
                {'error': 'upstream returned non-JSON'}, session_id
        return (resp.status if isinstance(resp.status, int) else 200), payload, \
            session_id
    finally:
        try:
            resp.close()
        except Exception:  # noqa: BLE001, S110
            pass


class _BareResponse:
    """Adapt a bare (non-context-manager) response object to the interface
    _hermes_responses_call expects (headers/status/read/close)."""

    def __init__(self, resp: Any) -> None:
        self._resp = resp

    @property
    def status(self):
        return getattr(self._resp, 'status', None)

    @property
    def headers(self):
        return getattr(self._resp, 'headers', _HeadersLike())

    def read(self, n: int=-1):
        return self._resp.read(n)

    def readline(self):
        return self._resp.readline()

    def close(self) -> None:
        try:
            self._resp.close()
        except Exception:  # noqa: BLE001, S110
            pass


class _HeadersLike:
    def get(self, name: Any, default: Any=None):
        return default

    def close(self) -> None:
        pass


def _hermes_proxy_chat(body: Any, headers: Any, upstream: Any=None) -> tuple:
    """TR-129 Path H: /v1/responses through a REAL Hermes gateway upstream.

    Reuses the ladder (chain, metering, outcome rows, fail-open) from
    proxy_chat and only swaps the hop: each attempt goes out with the caller's
    X-Hermes-Session-Key and the gateway's stream semantics (idle deadline, no
    stream wish forwarded — the gateway streams when its answer is SSE, which
    the parser handles either way). The caller gets the gateway's response
    envelope plus additive _router metadata with the session echo.
    """
    upstream = upstream or _UPSTREAM_CALL or _hermes_responses_call
    # TR-173: ONE reader for the caller's key (parse + validate); the 400
    # contract below is unchanged — an invalid key never reaches the ladder,
    # and (proven by tests/test_proxy_caller_session_key.py) never the ledger.
    hermes_session_key, key_error = _caller_session_key(headers)
    if key_error:
        return 400, {'error': key_error}
    t0 = time.time()

    def _hop(path: Any, hop_body: Any, hop_headers: Any) -> tuple:
        merged = {**(headers if isinstance(headers, dict) else {})}
        if hermes_session_key:
            merged['x-hermes-session-key'] = hermes_session_key
        # TR-264: the ladder's derived deadline rides to the hop call site as
        # a private key; _hermes_responses_call stamps the same wire headers
        # the buffered upstream path forwards (never silently dropped).
        try:
            # TR-264 (fixed TR-REV-20261027-01): this block read
            # `dl_declared_b`/`hop_dl`, names defined in NO enclosing scope —
            # the NameError was swallowed by this except and the echo NEVER
            # reached the wire-consume half in _hermes_responses_call. The
            # ladder does not stamp the private key, so re-derive the hop
            # deadline here the same way the default upstream site does:
            # parse -> this hop's elapsed -> derive.
            _hop_h = {str(k).strip().lower(): v
                      for k, v in (hop_headers or {}).items()}
            _hop_declared, _ = _parse_caller_deadline(_hop_h)
            try:
                _hop_elapsed = float(
                    _hop_h.get(ROUTER_PROXY_HOP_ELAPSED_HEADER) or 0.0)
            except (TypeError, ValueError):
                _hop_elapsed = 0.0
            _hop_dl = _derive_deadline_budget(_hop_declared, True,
                                              elapsed_s=_hop_elapsed)
            merged['x-router-deadline-echo'] = {
                'declared': _deadline_declared(_hop_declared),
                'declared_s': _hop_dl.get('declared_s'),
                'mode': _hop_dl.get('mode'),
                'applied_s': _hop_dl.get('hop_budget_s'),
                'layer': 'router-proxy',
                'stricter_reason': _hop_dl.get('stricter_reason')}
        except Exception:  # noqa: BLE001, S110 — a lost echo never fails the hop
            pass
        status, payload, session_id = upstream(path, hop_body, merged)
        if session_id:
            payload = dict(payload)
            payload['_router_hermes_session_id'] = session_id
        return status, payload

    status, payload = proxy_chat('/v1/responses', body, headers,
                                 upstream=_hop)
    wall = round(time.time() - t0, 3)
    out = payload if isinstance(payload, dict) else {'upstream': payload}
    meta = out.get('_router')
    if isinstance(meta, dict):
        session_id = out.pop('_router_hermes_session_id', '') or ''
        # Echo ONLY what the gateway actually advertised — never a fabricated id.
        meta['hermes_session_id'] = str(session_id)[:256]
        meta['hermes_session_key'] = hermes_session_key
        meta['hermes_wall_time_s'] = wall
        meta['hermes_idle_timeout_s'] = _hermes_idle_timeout_s()
    return status, out

#: TR-355: stamped by the hop loop on a DEGRADED fallback hop, read (and
#: stripped) where that hop's budget is decided. Private to this layer.
_HOP_DEGRADED_HEADER = 'X-Router-Hop-Degraded-Fallback'

#: Injectable upstream call for tests: (path, body, headers) -> (status, payload)
_UPSTREAM_CALL = None


#: Every way a hop can end without serving an answer (TR-137). A DEADLINE hit is
#: deliberately its own class: measured 2026-09-24, every hop killed by the 180s
#: budget reported `transport-failure`/status=0, so a slow-but-alive model was
#: indistinguishable from a dead one — exactly the information a fallback
#: decision needs. Keep this tuple the single source of the vocabulary; the
#: tests import it so a new code cannot drift in unannounced.
HOP_FAILURE_REASONS = (
    "idle-timeout",      # the gateway SSE idle deadline fired (no real event in budget)
    "hop-wall-timeout",  # the transport budget expired (slow, not necessarily dead)
    "transport-error",   # connection refused / DNS / reset / TLS
    "upstream-4xx",      # the upstream answered with an unclassified client error
    "upstream-5xx",      # the upstream answered with an unclassified server error
    "unservable-2xx",    # 2xx carrying an error envelope and no content
    "no-hops",           # nothing eligible to attempt
    # TR-288 taxonomy — the WHY the probe has always known, now on the hop
    # row. Definitions + blast radius + retry policy live in
    # scripts/router_hop_taxonomy.py (the one vocabulary for probe, ladder
    # and ledger).
    "429-capacity",             # concurrency/rate pressure on THIS model
    "429-quota-window",         # plan/weekly window exhausted (business codes)
    "402-no-credit",            # credit exhausted (provider-wide)
    "401-403-auth",             # auth/permission misconfig (provider-wide)
    "404-405-route",            # wrong endpoint/model id for this provider
    "408-timeout",              # the upstream itself reported a timeout
    "5xx-overloaded",           # transient server-side capacity
    "context-length-exceeded",  # payload larger than the model's context
)


def _classify_hop_failure(exc: Any=None, status: Any=None, unservable: bool=False, body: Any=None) -> tuple:
    """(reason_code, detail) for one failed hop attempt (TR-288).

    Timeouts are matched by exception type AND by message, because the two
    budgets surface differently: the SSE idle deadline raises the module's own
    _HermesIdleTimeout, while the transport wall raises socket.timeout /
    TimeoutError from urllib. Anything unrecognised degrades to
    transport-error with the exception name in the detail — never to a code the
    tuple does not define.

    TR-288: an upstream STATUS is now named by the shared taxonomy
    (scripts/router_hop_taxonomy.py — the same vocabulary the probe and the
    circuit speak): a 402 no-credit, a 429 quota window, a 401/403 auth and a
    404/405 route error are distinct codes, not one `upstream-4xx` bucket. The
    legacy coarse codes (`upstream-4xx` / `upstream-5xx`) stay in the tuple and
    remain the fallback for statuses the taxonomy does not name — consumers
    that read them keep working.
    """
    if unservable:
        return "unservable-2xx", "2xx with an error envelope and no choices"
    if exc is not None:
        text = str(exc)
        low = text.lower()
        # The idle deadline is decided by its own message FIRST: the exception
        # type varies (the gateway watch may surface a plain RuntimeError with
        # the deadline text), and a message that says "idle" is decisive on its
        # own. Checking the type before the text mislabelled it transport-error.
        if "idle" in low:
            return "idle-timeout", text or "no real SSE event inside the idle budget"
        timeoutish = isinstance(exc, (TimeoutError,)) or type(exc).__name__ in (
            "timeout", "Timeout", "socket.timeout", "_HermesIdleTimeout")
        if timeoutish or "timed out" in low or "timeout" in low:
            return "hop-wall-timeout", text or "transport budget expired"
        return "transport-error", f"{type(exc).__name__}: {text}"[:200]
    try:
        code = int(status or 0)
    except (TypeError, ValueError):
        code = 0
    if code <= 0:
        return "transport-error", "no HTTP status (transport failure)"
    body_text = ''
    if isinstance(body, dict):
        err = body.get('error')
        if isinstance(err, dict):
            err = err.get('message')
        body_text = err if isinstance(err, str) else json.dumps(body)[:300]
    elif isinstance(body, str):
        body_text = body[:300]
    # TR-340 preflight: before classifying a status code, reject router-generated
    # bodies (the router's own 503 'no open hop' / 'unservable-rating' / etc.)
    # so they never feed taxonomy classes like '5xx-overloaded' or 'api_down'
    # that demote real pairs/providers. This mirrors the guard at the _proxy_record
    # and _is_router_generated caller — if the body is router-generated, return a
    # soft, pair-scoped class that never demotes.
    if _is_router_generated(body_text):
        return ("none-generated",
                f"upstream HTTP {code} (router-generated refusal)")
    # TR-360: mirror of the TR-340 preflight above, one hop later. A 429 whose
    # body names the GATEWAY's own concurrency cap ('Too many concurrent runs
    # (max 10)') is the shared gateway refusing work the ROUTER saturated —
    # never provider health. Classified out of the taxonomy here so the code
    # and its detail demote nothing (see _HOP_GATEWAY_CONCURRENCY); the
    # circuit-side mirror lives at the _is_router_generated caller in
    # _proxy_record.
    # TR-360's mirror on the credential axis (measured 2026-12-09): a 401 whose
    # body names the GATEWAY's own caller-key check is the proxy's passthrough
    # credential being refused — the caller's problem, not the provider's. It is
    # classified out of the taxonomy here so neither the code nor its detail
    # demotes anything (the circuit-side mirror is in _demote_on_taxonomy and
    # _proxy_record).
    if _is_gateway_auth(body_text):
        return (_HOP_GATEWAY_AUTH,
                f"upstream HTTP {code} (gateway caller credential rejected)")
    if _is_gateway_concurrency(body_text):
        return ("gateway-concurrency",
                f"upstream HTTP {code} (gateway concurrency cap)")
    tax = router_hop_taxonomy.code_from_status(code, body_text)
    if tax is not None:
        return tax, f"upstream HTTP {code}: {body_text[:160]}" if body_text \
            else f"upstream HTTP {code}"
    if 400 <= code < 500:
        return "upstream-4xx", f"upstream HTTP {code}"
    if code >= 500:
        return "upstream-5xx", f"upstream HTTP {code}"
    return "transport-error", f"unclassified status {code}"


def _failure_envelope(meta: Any, session_id: Any, source_system: Any, parent_session_id: Any, ladder_t0: Any,
                      terminal: Any, tried: Any, error_reason: Any, registry_missing: Any=None):
    """The _router block for ANY path that served nothing (TR-136).

    Measured 2026-09-24: a real proxied 502 returned served_by/usage/cost/
    session/wall_time all null while the ledger held the chain, the hops and the
    latencies. There are TWO such exits in this function (nothing eligible, and
    an exhausted ladder) and both must explain themselves identically — which is
    why the block lives here instead of being copied into each return.

    TR-235: `registry_missing` (True when the resolver's own provenance says
    registry.json is absent) is additive on the failure envelope only, so a
    caller — and a row built from it — can distinguish "every lane was gated"
    from "there was never a registry to route with".
    """
    out = {**meta,
           'served_by': None,
           'served_by_reason': error_reason,
           'rolling': None,
           'rolling_reason': 'no served lane to average',
           'gateway_session_id': None,
           'gateway_session_reason': 'no hop produced a session id',
           # the success envelope names the caller's declared session; the failure
           # envelope must carry the same key or the superset contract breaks
           'parent_session_id': parent_session_id,
           'exhausted': True,
           'terminal_reason': terminal,
           'hops_attempted': len(tried),
           # TR-148: parity with the success envelope — one field, both paths.
           'steps': len(tried),
           'usage': None, 'usage_reason': 'no hop produced a usage block',
           'cost_usd': None, 'cost_reason': 'no served hop to price',
           'session_id': session_id,
           'outcome_row': {'source_system': source_system, 'session_id': session_id,
                           'parent_session_id': parent_session_id},
           'wall_time_s': round(time.time() - ladder_t0, 3)}
    degraded = [h for h in tried if isinstance(h, dict) and (h.get('requirements_unmet') or h.get('fallback') or h.get('degraded'))]
    if degraded:
        out['fallback_policy'] = 'degraded-wall-cap'
        out['degraded_wall_s'] = _proxy_degraded_wall_s()
        out['degraded_reason'] = 'requirements_unmet'
    if registry_missing:
        # additive and only-when-true: the plain no-hops envelope is unchanged
        out['registry_missing'] = True
    return out


#: THE TIMEOUT LADDER (TR-241). Every layer between the client and the model
#: has a patience, and the router must always answer BEFORE the caller gives
#: up — an inner budget that reaches the caller's tolerance kills work the
#: client was still waiting for and reports a hop failure for a turn that
#: would have succeeded. From the outside in:
#:
#:     caller (scheduler per-turn tolerance)  1800s   <- must never be reached
#:     gateway (Hermes upstream allow)        3600s
#:     hop wall ceiling (ROUTER_PROXY_HOP_WALL_S) 3600s  <- streamed hops only
#:     hop budget (streamed)  = max(idle budget, wall ceiling)        >= caller
#:     hop budget (buffered)  = ROUTER_PROXY_HOP_TIMEOUT_S, clamped strictly
#:                              below the caller patience
#:
#: The streamed hop is IDLE-shaped (TR-138): it may outlive the caller's wall
#: patience because progress resets the watch and the router answers the
#: moment the turn completes. The buffered hop has no progress signal, so its
#: WALL budget must be strictly below the caller's — the clamp lives in
#: _hop_budget_s, and it may rise from the 180s default toward but never
#: reach the caller's 1800s.
ROUTER_CALLER_PATIENCE_S = 1800.0
"""The caller's per-turn tolerance: the scheduler's
SCHEDULER_GATEWAY_RESPONSE_TIMEOUT default (30m). Any wall-clock inner budget
must stay strictly below this."""

ROUTER_HOP_LADDER_MARGIN_S = 60.0
"""The ladder margin: how far below the caller patience a clamped hop budget
must stay. Not tunable — one notch of headroom so the router's failure
response still has time to reach the client."""


def _proxy_hop_timeout_s():
    """Bounded per-hop timeout (seconds) for the upstream mirror.

    Was a hardcoded 1800s: one unresponsive lane held the request — and with the
    fleet wired through the proxy, the caller's whole tick — for half an hour
    while the ladder sat on hop 1 (measured 2026-09-23: a real proxied request
    exceeded 300s with no response and no row). A hop that cannot answer inside
    the budget must FAIL so the ladder advances; the ladder already treats a
    transport error as a step, so this is a timeout, not a retry policy.
    """
    raw = os.environ.get('ROUTER_PROXY_HOP_TIMEOUT_S', '180')
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return 180.0
    return val if val > 0 else 180.0


#: Internal routing markers. They are EVIDENCE for the caller's envelope and the
#: ledger, and several in-process consumers read them off the payload — but a
#: model-answer body is not the place for them: an OpenAI client would have to
#: filter them out of `choices`. One place decides.
_INTERNAL_BODY_KEYS = ('_router_hermes_session_id', '_router_stream')


def _client_body(payload: Any):
    """The client-visible body: the answer plus `_router`, minus internal markers."""
    if not isinstance(payload, dict):
        return payload
    return {k: v for k, v in payload.items() if k not in _INTERNAL_BODY_KEYS}


def _stream_hops_enabled() -> bool:
    """Ask gateway hops to stream (TR-138). Default ON; 0/false disables."""
    raw = (os.environ.get('ROUTER_PROXY_STREAM_HOPS') or '').strip().lower()
    return raw not in ('0', 'false', 'no', 'off')


def _proxy_idle_budget_s():
    """Idle budget for a proxied HOP (TR-138). Distinct from the wall budget.

    Measured 2026-09-24: a real long prompt through :9391 died at exactly
    180.1s x 3 hops because the hop budget was a WALL clock — a turn that was
    alive and working was killed for being slow. An idle deadline is the better
    shape: a hop that keeps producing events may run as long as it needs.

    DO NOT justify this budget by "the gateway keepalives keep a slow hop warm".
    Measured 2026-09-26 that premise is false: a turn whose TOOL ran quietly for
    330s produced no events at all and died at ~305s on two hops
    (failure_reason=idle-timeout). An idle deadline cannot tell a slow tool from
    a dead upstream, so the budget must come from the CALLER's tolerance, never
    from a hope about keepalives.

    CALLER TOLERANCE RULE: this budget must be >= the caller's per-turn
    tolerance (the scheduler's SCHEDULER_GATEWAY_RESPONSE_TIMEOUT, 30m default,
    idle mode). A middle layer that is stricter than its caller does not protect
    anything — it converts a working turn into a failure and burns the fallback
    hops doing it (3 hops x 5m of the caller's tick, observed). Set from
    ROUTER_PROXY_IDLE_TIMEOUT_S; the live value is 1800s.
    """
    raw = os.environ.get('ROUTER_PROXY_IDLE_TIMEOUT_S', '')
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return _hermes_idle_timeout_s()
    return val if val > 0 else _hermes_idle_timeout_s()


def _proxy_wall_ceiling_s():
    """The ABSOLUTE per-hop ceiling (a backstop, not the primary budget).

    The idle watch bounds a stalled stream; this bounds a pathological one that
    keeps dribbling events forever. Without it a runaway hop holds a caller's
    whole tick indefinitely (the reason the wall existed at all).
    """
    raw = os.environ.get('ROUTER_PROXY_HOP_WALL_S', '3600')
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return 3600.0
    return val if val > 0 else 3600.0


def _proxy_degraded_wall_s():
    """The leash on a hop that is ALREADY known not to meet the requirements.

    Measured 2026-10-29: 18 of 32 scheduler failures in 24h were 30-minute
    stalls, and the envelope showed the mechanism — with every eligible hop
    health-DOWN/circuit-OPEN, the exhausted-chain fallback served a lane whose
    ladder row carried `requirements_unmet`, and that lane was allowed to run the
    full 600s hop wall before answering 502 (wall_time_s 600.38). A lane that
    cannot satisfy the task's requirements cannot succeed at it; the full wall
    only converts a certain failure into a ten-minute one, and the caller gets no
    earlier signal with which to re-admit the project.

    So a DEGRADED fallback hop gets this budget instead (ROUTER_DEGRADED_WALL_S,
    default 120s), clamped against whatever the ladder already allowed — it can
    only ever SHORTEN a hop, never extend one. Healthy hops are untouched: the
    clamp is keyed on the hop's own `requirements_unmet`, not on load or policy.
    """
    raw = os.environ.get('ROUTER_DEGRADED_WALL_S', '120')
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return 120.0
    return val if val > 0 else 120.0


def _hop_budget_s(want_stream: Any, degraded: bool = False):
    """THE TIMEOUT LADDER (TR-241): one helper decides every hop's budget.

    The invariant: the router must answer the caller BEFORE the caller gives
    up. A streamed hop (want_stream=True) is idle-shaped — TR-138 semantics,
    max(idle budget, wall ceiling) — and may outlast the caller's wall
    patience because progress resets the watch. A buffered hop has no
    progress signal, so its wall budget is the configured hop timeout CLAMPED
    strictly below the caller's patience (ROUTER_CALLER_PATIENCE_S minus the
    ladder margin): it may rise from the 180s default toward but never reach
    the caller's 1800s. Operators with sane values are unaffected; only a
    pathological configuration (or knob stack, e.g. a huge
    ROUTER_HERMES_IDLE_TIMEOUT_S feeding _proxy_idle_budget_s' fallback) gets
    clamped.

    Every upstream call site budgets through THIS function — the two
    pre-TR-241 formulas (site A: max(_proxy_hop_timeout_s(),
    _hermes_idle_timeout_s()); site B: _proxy_hop_timeout_s() alone) disagreed
    by 120s on the same hop shape.
    """
    if want_stream:
        budget = max(_proxy_idle_budget_s(), _proxy_wall_ceiling_s())
    else:
        ceiling = ROUTER_CALLER_PATIENCE_S - ROUTER_HOP_LADDER_MARGIN_S
        budget = min(_proxy_hop_timeout_s(), ceiling)
    if degraded:
        # TR-355: only ever shortens (min), so a configured degraded wall above
        # the ladder can never extend a hop past what it was already allowed.
        budget = min(budget, _proxy_degraded_wall_s())
    return budget


#: THE CALLER-DECLARED DEADLINE CONTRACT (TR-264). TR-241 built a ladder from
#: what THIS layer guessed about its caller; a caller that DECLARES its own
#: budget (X-Caller-Budget-S etc.) turns the ladder into arithmetic: this
#: layer's budget is the declared total minus elapsed time minus the declared
#: housekeeping margin, and the hop forwarded downstream carries the
#: decremented remainder — never the original. Absent headers keep the
#: TR-241 defaults, and every row + response stamps declared=false so a
#: default can never masquerade as an honour. Reading is fail-open: any
#: header surprise degrades to declared=false WITH a recorded reason, never
#: a failed request.
ROUTER_PROXY_DEADLINE_HEADER_ALIASES = {
    'x-caller-name': 'X-Caller-Name',
    'x-caller-budget-s': 'X-Caller-Budget-S',
    'x-caller-deadline-mode': 'X-Caller-Deadline-Mode',
    'x-caller-idle-budget-s': 'X-Caller-Idle-Budget-S',
    'x-caller-max-hops': 'X-Caller-Max-Hops',
    'x-caller-margin-s': 'X-Caller-Margin-S',
}
#: This layer's own bookkeeping header: the elapsed time already charged to
#: the declared budget before a hop left (stripped on forward like the rest).
ROUTER_PROXY_HOP_ELAPSED_HEADER = 'x-router-hop-elapsed-s'


def _parse_caller_deadline(headers: Any):
    """TR-264 READ half: the caller's declared deadline from the request headers.

    Header names are case-insensitive (the ladder lowercases once at entry, but
    callers of this helper may hand it raw wsgi-style dicts). Returns
    (declared_dict, problems): `declared` holds ONLY the keys actually declared
    (budget_s / mode / idle_budget_s / max_hops / margin_s / name); `problems`
    names every dropped value — a dropped header is NEVER guessed, per the
    fleet convention that a null must carry a reason. Never raises.
    """
    declared, problems = {}, []
    try:
        norm = {}
        for k, v in dict(headers or {}).items():
            key = str(k).strip().lower()
            val = v.strip() if isinstance(v, str) else v
            norm[key] = val
    except Exception as exc:  # noqa: BLE001 — fail-open: a live request cannot die here
        return {}, [f'deadline headers unreadable: {type(exc).__name__}: {str(exc)[:80]}']

    def _num(header: Any):
        raw = norm.get(header)
        if raw is None or raw == '':
            return None
        try:
            val = float(raw)
        except (TypeError, ValueError):
            problems.append(f'{header}: dropped unparsable value {str(raw)[:60]!r}')
            return None
        if math.isnan(val) or val < 0:  # NaN or negative — neither is a budget
            problems.append(f'{header}: dropped out-of-range value {val!r}')
            return None
        return val

    for header, key in (('x-caller-budget-s', 'budget_s'),
                        ('x-caller-idle-budget-s', 'idle_budget_s'),
                        ('x-caller-max-hops', 'max_hops'),
                        ('x-caller-margin-s', 'margin_s')):
        val = _num(header)
        if val is not None:
            declared[key] = val
    mode_raw = norm.get('x-caller-deadline-mode')
    if mode_raw:
        mode = str(mode_raw).strip().lower()
        if mode in ('idle', 'wall'):
            declared['mode'] = mode
        else:
            problems.append(
                f'x-caller-deadline-mode: dropped unknown mode {str(mode_raw)[:60]!r} '
                f'(expected idle|wall)')
    name = norm.get('x-caller-name')
    if name:
        declared['name'] = str(name).strip()[:128]
    return declared, problems


def _deadline_wire_headers(block: Any):
    """TR-264: the response ECHO as wire headers, from a deadline block.

    One vocabulary for every surface (buffered `_send` extra, the SSE
    synthesizers, the `_router_headers` dict): a client reads the same five
    names whatever shape it asked for. Never raises.
    """
    try:
        h = {'X-Applied-Layer': str(block.get('layer') or 'router-proxy'),
             'X-Applied-Declared': 'true' if block.get('declared') else 'false'}
        if block.get('declared'):
            h['X-Applied-Deadline-Mode'] = str(block.get('mode') or 'idle')
            declared_s = block.get('declared_s')
            applied_s = block.get('applied_s')
            stricter = block.get('stricter_reason')
            if declared_s is not None:
                h['X-Applied-Budget-S'] = f"{float(declared_s):.6f}"
            if applied_s is not None:
                h['X-Applied-Hop-Budget-S'] = f"{float(applied_s):.6f}"
            if stricter:
                h['X-Applied-Stricter-Than-Caller'] = str(stricter)[:400]
        if isinstance(block.get('problems'), list) and block['problems']:
            h['X-Router-Deadline-Problems'] = \
                '; '.join(str(p) for p in block['problems'])[:400]
        return h
    except Exception:  # noqa: BLE001 — an echo defect may never fail the reply
        return {}


def _deadline_declared(declared: Any) -> bool:
    """TR-264: does this request carry a caller-declared deadline at all?

    Any one of the budget shapes declares; a bare X-Caller-Name does not (a
    label is not a deadline)."""
    return bool(declared.get('budget_s') is not None
                or declared.get('idle_budget_s') is not None
                or declared.get('mode'))


def _no_deadline(reason: Any) -> dict:
    """TR-264: the explicit undeclared deadline block. A null never stands
    alone — every null field carries its reason."""
    return {'declared': False, 'declared_s': None,
            'declared_reason': reason,
            'mode': None, 'mode_reason': 'not declared',
            'applied_s': None, 'applied_reason': reason,
            'hop_budget_s': None, 'layer': 'router-proxy',
            'aligned': True, 'stricter_reason': None,
            'caller_name': None}


def _derive_deadline_budget(declared: Any, want_stream: Any, elapsed_s: float=0.0) -> dict:
    """TR-264 DERIVE half: this layer's budgets as a function of the declared values.

    mode=wall: the declared total minus this hop's already-elapsed time minus
    the declared margin, clamped by the TR-241 ladder (streamed wall backstop /
    buffered caller-patience ceiling). mode=idle: the same applied budget, and
    the caller's declared idle budget feeds the idle watch. Returns a dict:
    declared_s, mode, budget_s (applied total for the FORWARD), hop_budget_s
    (this layer's transport budget), idle_budget_s (the SSE watch), and
    stricter_reason (None when the applied budget honours the declared
    remaining; a human-readable reason when the ladder forced us stricter).
    """
    mode = declared.get('mode') or 'idle'
    margin = declared.get('margin_s') or 0.0
    elapsed = elapsed_s if elapsed_s and elapsed_s > 0 else 0.0
    stricter_reason = None
    declared_budget = declared.get('budget_s')
    if declared_budget is None:
        # Undeclared: today's configured defaults, verbatim (TR-241).
        hop = _hop_budget_s(want_stream)
        return {'declared_s': None, 'mode': mode, 'budget_s': None,
                'hop_budget_s': hop, 'idle_budget_s': _proxy_idle_budget_s(),
                'stricter_reason': None, 'elapsed_s': elapsed, 'margin_s': margin}
    remaining = max(0.0, float(declared_budget) - elapsed - margin)
    hop = remaining
    ceiling = ROUTER_CALLER_PATIENCE_S - ROUTER_HOP_LADDER_MARGIN_S
    if want_stream:
        wall = min(_proxy_wall_ceiling_s(), ceiling)
        if hop > wall:
            hop = wall
            stricter_reason = (
                f'ladder wall backstop clamped the streamed hop to {hop:g}s '
                f'(caller declared {declared_budget:g}s total, {elapsed:g}s elapsed, '
                f'{margin:g}s margin)')
    else:
        if hop > ceiling:
            hop = ceiling
            stricter_reason = (
                f'ladder clamp: a buffered hop may never reach the caller patience '
                f'({ROUTER_CALLER_PATIENCE_S:g}s minus ladder margin '
                f'{ROUTER_HOP_LADDER_MARGIN_S:g}s = {ceiling:g}s ceiling; caller '
                f'declared {declared_budget:g}s total, {elapsed:g}s elapsed, '
                f'{margin:g}s margin)')
    idle = declared.get('idle_budget_s')
    if idle is None:
        idle = _proxy_idle_budget_s()
    # The transport budget bounds the watch: arithmetic identity, not a
    # stricter choice (the hop budget carries the reason when clamped).
    idle = min(idle, hop)
    return {'declared_s': float(declared_budget), 'mode': mode,
            'budget_s': remaining, 'hop_budget_s': hop, 'idle_budget_s': idle,
            'stricter_reason': stricter_reason,
            'elapsed_s': elapsed, 'margin_s': margin}


def _collect_openai_stream(lines: Any, path: str='/v1/chat/completions', on_event: Any=None, watch: Any=None):
    """Assemble an SSE stream into the buffered payload a non-streaming client expects.

    Mirror semantics are preserved deliberately: the client asked for a buffered
    answer (the proxy strips `stream` for that reason) and still gets one. What
    changes is that we consume the upstream AS a stream, so the idle watch can
    see progress and a long turn survives. Returns the accumulated
    chat-completions (or responses) payload, with the live stream facts attached
    so the row and the envelope can prove it streamed.
    """
    text, reasoning, role = [], [], None
    usage, model, finish = None, None, None
    events = 0

    def handle(event_name: Any, data: Any) -> None:
        nonlocal events, usage, model, finish
        events += 1
        # TR-138: a real frame is activity, so it resets the idle watch. Without
        # this the watch would fire on a turn that is working steadily but takes
        # longer than the budget — the exact defect this fix exists to remove.
        # (Keepalives do not reset it: they are connection liveness, not work.)
        if watch is not None:
            watch.reset()
        if on_event:
            on_event(event_name, data)
        if not isinstance(data, dict):
            return
        if isinstance(data.get('model'), str) and data['model']:
            model = data['model']
        if isinstance(data.get('usage'), dict):
            usage = data['usage']
        for choice in (data.get('choices') or []):
            if not isinstance(choice, dict):
                continue
            if choice.get('finish_reason'):
                finish = choice['finish_reason']
            delta = choice.get('delta') or choice.get('message') or {}
            if not isinstance(delta, dict):
                continue
            # delta['role'] is validated but never re-emitted; the
            # assembled text/reasoning sinks carry the payload.
            _ = isinstance(delta.get('role'), str)
            for key, sink in (('content', text), ('reasoning_content', reasoning)):
                v = delta.get(key)
                if isinstance(v, str):
                    sink.append(v)
        # /v1/responses shape: a completed envelope carries the final text
        if data.get('type') == 'response.completed':
            resp = data.get('response') or {}
            if isinstance(resp.get('model'), str):
                model = resp['model']
            if isinstance(resp.get('usage'), dict):
                usage = resp['usage']
            for item in (resp.get('output') or []):
                for chunk in (item.get('content') or []) if isinstance(item, dict) else []:
                    if isinstance(chunk, dict) and isinstance(chunk.get('text'), str):
                        text.append(chunk['text'])

    event_name, data_lines = '', []
    for raw in lines:
        if isinstance(raw, bytes):
            raw = raw.decode('utf-8', errors='replace')
        line = raw.rstrip('\r\n')
        if line == '':
            if data_lines:
                blob = '\n'.join(data_lines)
                try:
                    parsed = json.loads(blob)
                except ValueError:
                    parsed = None
                if parsed is not None:
                    handle(event_name, parsed)
            event_name, data_lines = '', []
            continue
        if line.startswith(':'):
            continue    # keepalive: activity for the watch, not data for the answer
        if line.startswith('event:'):
            event_name = line[6:].strip()
        elif line.startswith('data:'):
            data_lines.append(line[5:].strip())

    body = ''.join(text)   # deltas are text fragments: concatenate, never join
    payload = {'choices': [{'index': 0, 'message': {'role': role or 'assistant', 'content': body},
                            'finish_reason': finish or 'stop'}],
               'model': model, 'usage': usage}
    if reasoning:
        payload['choices'][0]['message']['reasoning_content'] = ''.join(reasoning)
    # the streamed facts, for the row/envelope (TR-138 evidence)
    payload['_router_stream'] = {'events': events, 'streamed': True,
                                 'idle_budget_s': _proxy_idle_budget_s(),
                                 'wall_ceiling_s': _proxy_wall_ceiling_s()}
    return payload


def _proxy_upstream_default(path: Any, body: Any, headers: Any, _opener: Any=None) -> tuple:
    """POST the request to the upstream gateway (default: the Hermes gateway
    on localhost). Returns (status, payload-dict). Transport failure raises —
    the ladder treats it exactly like a 5xx. `_opener` is the test seam for
    the socket (same shape as _hermes_responses_call's)."""
    base = os.environ.get('ROUTER_PROXY_UPSTREAM', 'http://127.0.0.1:8642')
    # TR-138: ask the gateway to STREAM even though the client wants a buffered
    # answer. Measured 2026-09-24: three live hops were killed at exactly 180.1s
    # each (502 after 553s) because the budget was a wall clock, while the
    # gateway was emitting tool progress and `: keepalive` every 10s — a
    # slow-but-alive turn looked dead. A stream is the only way to see progress,
    # so the idle watch can replace the wall. This decision lives HERE, in the
    # gateway caller, not in the ladder: the ladder's body contract (TR-120
    # strips the client's stream wish) and any provider-specific upstream are
    # untouched, and the assembled answer is what the caller gets.
    ask_stream = (_stream_hops_enabled() and str(path).rstrip('/').endswith('/chat/completions'))
    send_body = {**body, 'stream': True} if ask_stream else body
    # TR-264: READ the caller's declared deadline (fail-open), charge what the
    # ladder already spent (this hop's `headers` carry x-router-hop-elapsed-s
    # when the ladder declared a budget), then FORWARD the decremented
    # remainder — never the caller's original value unchanged. The aliases are
    # stripped first so a stale value can never survive under our stamp.
    dl_declared, dl_problems = _parse_caller_deadline(headers)
    try:
        dl_elapsed = float(headers.get(ROUTER_PROXY_HOP_ELAPSED_HEADER) or 0.0)
    except (TypeError, ValueError):
        dl_elapsed = 0.0
    dl = _derive_deadline_budget(dl_declared, ask_stream or bool(body.get('stream')),
                                 elapsed_s=dl_elapsed)
    fwd_headers = {k: v for k, v in headers.items()
                   if k.lower() in ('authorization', 'x-api-key')}
    for alias in ROUTER_PROXY_DEADLINE_HEADER_ALIASES:
        fwd_headers.pop(alias, None)
    fwd_headers.pop(ROUTER_PROXY_HOP_ELAPSED_HEADER, None)
    if dl['budget_s'] is not None:
        fwd_headers['X-Caller-Budget-S'] = f"{dl['budget_s']:.6f}"
        fwd_headers['X-Caller-Deadline-Mode'] = dl['mode']
        fwd_headers['X-Caller-Margin-S'] = f"{dl['margin_s']:.6f}"
        fwd_headers['X-Router-Hop-Elapsed-S'] = f'{dl_elapsed:.3f}'
        if dl_declared.get('idle_budget_s') is not None:
            fwd_headers['X-Caller-Idle-Budget-S'] = f"{dl_declared['idle_budget_s']:.6f}"
        if dl_problems:
            # A dropped header is never silent (TR-264 fail-open contract).
            fwd_headers['X-Router-Deadline-Problems'] = '; '.join(dl_problems)[:400]
    req = urllib.request.Request(
        base.rstrip('/') + path, data=json.dumps(send_body).encode(),
        headers=fwd_headers
        | {'Content-Type': 'application/json', 'User-Agent': 'task-router-proxy/1.0'})
    # TR-138: when the hop asked the upstream to stream, the budget is the IDLE
    # watch (plus the wall as a backstop), and the stream is assembled into the
    # buffered payload the client asked for. A hop that cannot stream is
    # unaffected: same wall, same buffered read.
    # TR-241: the ladder helper owns the budget for BOTH shapes — the
    # buffered branch used to take _proxy_hop_timeout_s() alone, ten times
    # below the caller's patience, killing slow-but-alive work.
    # TR-264: a declared caller budget replaces the guess with arithmetic
    # (declared minus elapsed minus margin, ladder-clamped); undeclared
    # requests keep exactly the configured default.
    budget = dl['hop_budget_s']
    watch_budget = dl['idle_budget_s']
    try:
        with (_opener or urllib.request.urlopen)(req, timeout=budget) as resp:
            ctype = ''
            try:
                ctype = (resp.headers.get('Content-Type') or '')
            except Exception:  # noqa: BLE001 — test doubles may lack headers
                ctype = ''
            # TR-145: capture the GATEWAY's session id and hand it back with the
            # payload, so the row can be joined to the Hermes session it served.
            # The /v1/responses path has done this since TR-129, but chat
            # completions — the shape every harness and the scheduler actually
            # send — never captured it, so every row from that path carried
            # gateway_session_id: null and "which Hermes session did this pay for"
            # was unanswerable. The header rides the RESPONSE headers, so it is
            # available before the body is read (streamed or not).
            gw_session = ''
            try:
                gw_session = resp.headers.get('X-Hermes-Session-Id') or ''
            except Exception:  # noqa: BLE001 — test doubles may lack headers
                gw_session = ''
            # Assemble ONLY a real stream. Asking for one does not guarantee it:
            # an upstream that ignores `stream` answers with JSON, and treating
            # that body as SSE produced an empty answer (caught by the chat-shape
            # regression guard). The content type is the fact, the request is
            # only a wish.
            if 'text/event-stream' in ctype:
                watch = _HermesIdleWatch(watch_budget)  # TR-264: declared feeds the watch
                payload = _collect_openai_stream(_sse_lines(resp, watch), path, watch=watch)
                if gw_session:
                    payload['_router_hermes_session_id'] = gw_session
                return 200, payload
            raw = resp.read()
            status = resp.status
    except urllib.error.HTTPError as exc:      # a REAL response, not transport
        return exc.code, {'error': exc.read().decode()[:400]}
    try:
        payload = json.loads(raw)
    except ValueError:
        # TR-120: a 200 whose body is not JSON (an upstream that streamed SSE
        # anyway) is NOT a servable answer — the OpenAI clients read `choices`
        # and report an empty stream. Treat it like a transport failure so the
        # ladder advances instead of handing the client garbage.
        return (status if isinstance(status, int) else 200), {
            'error': 'upstream returned non-JSON',
            'raw': raw[:200].decode(errors='replace')}
    if gw_session and isinstance(payload, dict) and not payload.get('_router_hermes_session_id'):
        payload['_router_hermes_session_id'] = gw_session
    return (status if isinstance(status, int) else 200), payload


#: Path segments that name an API version. A provider's `api_base_url` is the
#: OpenAI-compatible BASE and normally already carries one (muse-code:
#: https://api.meta.ai/v1, commandcode-2: https://api.commandcode.ai/provider/v1),
#: while our routes are spelled with the version (/v1/chat/completions).
_VERSION_SEGMENTS = ('v1', 'v2', 'v3', 'v4', 'v1beta', 'v1alpha')


def _join_upstream_url(base: Any, path: Any):
    """Join a provider base_url with a route WITHOUT doubling the version segment.

    Naive concatenation (``base.rstrip('/') + path``) is wrong for every provider
    whose base already ends in a version: https://api.meta.ai/v1 +
    /v1/chat/completions = https://api.meta.ai/v1/v1/chat/completions. Measured
    2026-10-03: 100% of the last-mile hops were broken this way — 12 scheduler
    ticks died on
    ``POST https://api.commandcode.ai/provider/v1/v1/responses -> 404`` and the
    recorded api_down failures opened 4 commandcode-2 breakers.

    A base that carries NO version segment is joined unchanged, so this is a
    de-duplication, never a rewrite of the operator's configured base.
    """
    base = str(base or '').rstrip('/')
    segs = [s for s in str(path or '').split('/') if s]
    tail = base.rsplit('/', 1)[-1]
    if tail in _VERSION_SEGMENTS and segs and segs[0] == tail:
        segs = segs[1:]
    if not segs:
        return base + '/'
    return base + '/' + '/'.join(segs)


def _hop_uses_provider_last_mile(path: Any, upstream_supplied: Any) -> bool:
    """Does a hop on this request ride the provider's OWN last-mile upstream?

    Only the OpenAI CHAT shape may. Two cases must fall back to the default
    (Hermes gateway) upstream:

    * ``upstream_supplied`` — the caller passed an explicit hop call (the
      /v1/responses driver does); that upstream is authoritative and last-mile
      routing must never silently override it.
    * the /v1/responses shape — the Hermes Responses API exists only on a Hermes
      gateway. A raw provider carrier speaks the OpenAI chat API, so asking it
      for /v1/responses can only 404.
    """
    if upstream_supplied:
        return False
    return not str(path or '').rstrip('/').endswith('/responses')


def _provider_upstream_factory(provider_id: Any, providers_map: Any):
    """Return a hop-specific upstream call function for a provider, or None.

    If the provider row carries api_base_url, the returned function POSTs
    directly to that URL (the 'last mile'), injecting the provider's own API
    key from the env var named in api_key_env.  If no api_base_url is set for
    this provider, returns None — caller should use the global upstream."""
    info = providers_map.get(provider_id, {})
    base = info.get('api_base_url')
    if not base:
        return None
    key_env = info.get('api_key_env', '')
    api_key = os.environ.get(key_env, '') if key_env else ''

    def _call(path: Any, body: Any, headers: Any) -> tuple:
        req = urllib.request.Request(
            _join_upstream_url(base, path),
            data=json.dumps(body).encode(),
            headers={
                'Content-Type': 'application/json',
                'User-Agent': 'task-router-proxy/1.0',
                **({'Authorization': f'Bearer {api_key}'} if api_key else {}),
            })
        try:
            # TR-241: the provider last-mile hop serves the same caller as the
            # default upstream, so its buffered wall rides the same ladder
            # (clamped below the caller patience; identical at sane configs).
            # TR-355: the hop loop stamps DEGRADED fallback hops on the way
            # in; read it here (never pop — a retry-same-hop attempt re-uses
            # this headers dict) and leash the wall exactly like the default
            # upstream site does. The outbound dict stays unchanged: the
            # internal stamp is not copied in, so it never reaches the
            # provider.
            degraded = str(headers.get(_HOP_DEGRADED_HEADER) or '') == '1'
            with urllib.request.urlopen(
                    req, timeout=_hop_budget_s(False, degraded=degraded)) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            return exc.code, {'error': exc.read().decode()[:400]}
        except Exception as exc:  # noqa: BLE001 — fail-open contract
            return 0, {'error': str(exc)[:300]}
    return _call


_PROVIDER_ROUTING_CACHE = None


def _load_provider_routing():
    """Load providers.jsonl and return {provider_id: {api_base_url, api_key_env}}.
    Cached in-process after first call."""
    global _PROVIDER_ROUTING_CACHE
    if _PROVIDER_ROUTING_CACHE is not None:
        return _PROVIDER_ROUTING_CACHE
    path = os.path.join(DATA_DIR, 'providers.jsonl')
    result = {}
    try:
        with open(path) as f:
            for line in f:
                row = json.loads(line)
                pid = row.get('id')
                if pid and row.get('api_base_url'):
                    result[pid] = {
                        'api_base_url': row['api_base_url'],
                        'api_key_env': row.get('api_key_env', ''),
                    }
    except Exception:  # noqa: BLE001, S110 — advisory pass, never fails the caller
        pass
    _PROVIDER_ROUTING_CACHE = result
    return result


def _normalize_developer_role(body: Any, headers: Any) -> tuple:
    """Rewrite `role:developer` -> `role:system` (TR-074/TR-075, spec §6.4).

    The spec's §3 wire table predicted this failure: pi and deepseek-harness
    reason about a `compat.supportsDeveloperRole` flag, and OpenAI-compatible
    servers vary on whether they accept `developer`. The proxy forwards the body
    UNCHANGED, so a host that sends `developer` burns the whole ladder on a
    payload the proxy could have accepted — measured: 400 at the upstream, with
    `role:system` of the same content returning 200.

    The two roles are the same message with different spellings (`developer` is
    OpenAI's rename of `system` for newer models), so normalizing is lossless
    for the providers that lack it and harmless for those that have it. Done
    here rather than per-driver because FIVE drivers would otherwise each carry
    the workaround and drift (spec §1).

    Returns (body, count). Count is disclosed in the envelope so the rewrite is
    never silent. Callers that genuinely need `developer` preserved send
    `x-router-developer-role: preserve`.
    """
    if not isinstance(body, dict):
        return body, 0
    if str(headers.get('x-router-developer-role', '')).lower() == 'preserve':
        return body, 0
    msgs = body.get('messages')
    if not isinstance(msgs, list):
        return body, 0
    n = 0
    out = []
    for m in msgs:
        if isinstance(m, dict) and m.get('role') == 'developer':
            m = {**m, 'role': 'system'}
            n += 1
        out.append(m)
    if not n:
        return body, 0
    return {**body, 'messages': out}, n


_CATS_CACHE: list = []
_CATS_CACHE_AT = 0.0
# TR-139: registry task_profiles ids, cached like the categories above, used to
# validate the ROUTER_EMPTY_MATRIX_PROFILE override on the unrated path.
_PROFILE_IDS_CACHE: set = None
_PROFILE_IDS_CACHE_AT = 0.0


def _registry_categories(registry_path: Any=None):
    """The registry's category list — data-driven: whatever the profiles declare.

    Used to build a FLOOR requirement set when the classifier reports that a prompt
    presses no category (TR-161). Returns [] when the registry cannot be read, so the
    caller can fall back to the previous behaviour instead of inventing a scale.

    TR-277: the read goes through the runtime data cache when available — the
    registry is parsed once per file identity, so a change is visible within one
    read (change-driven) instead of up to one TTL late. The 300s TTL memo stays
    as the secondary net for the no-cache path (and for explicit-path callers,
    which never touch the cache).
    """
    global _CATS_CACHE_AT, _CATS_CACHE
    ttl = 300.0
    if router_data_cache is not None and registry_path is None \
            and os.environ.get('ROUTER_CACHE', '1') not in ('0', 'false', 'no', 'off'):
        try:
            tables, _meta = router_data_cache.cached_read_json(
                os.environ.get("ROUTING_REGISTRY", str(REPO / "registry.json")))
            if isinstance(tables, dict):
                tables = tables.get('tables') or {}
            cats = []
            for r in (tables.get("task_profile_requirements") or []):
                c = r.get("category")
                if c and c not in cats:
                    cats.append(c)
            return cats
        except Exception:  # noqa: BLE001, S110 — fail-open to the plain read below
            pass
    if registry_path is None and _CATS_CACHE and (time.time() - _CATS_CACHE_AT) < ttl:
        return list(_CATS_CACHE)
    path = Path(registry_path or os.environ.get("ROUTING_REGISTRY", REPO / "registry.json"))
    try:
        # 2.8 MB of generated registry: parse once per TTL, never per request.
        tables = (json.loads(path.read_text()) or {}).get("tables", {})
    except (ValueError, OSError):
        return []
    cats = []
    for r in tables.get("task_profile_requirements") or []:
        c = r.get("category")
        if c and c not in cats:
            cats.append(c)
    if registry_path is None:
        _CATS_CACHE_AT, _CATS_CACHE = time.time(), list(cats)
    return cats


# ---------------------------------------------------------------------------
# TR-171 Admission control: a proxy that accepts EVERYTHING can turn a caller's
# retries into an outage.
#
# Measured on 2026-09-25: after the fleet was pointed at this proxy, the gateway
# saturated and the scheduler's ticks failed in a loop. Root cause is asymmetric
# to the caller's own design: the scheduler bounds work by ACCEPTED SLOTS (it
# queues the rest and stays healthy), so a FAILING call costs it almost nothing
# and its bounded retry (4 POSTs with exponential backoff) fires immediately. On
# this side, every one of those attempts was accepted and then spent an upstream
# model call — including a rating call that carries the caller's whole context
# (~46k tokens) — so a broken path multiplied instead of shedding load.
#
# The contract this adds: bound the work IN FLIGHT, bound the QUEUE, and when
# both are full REFUSE with a retryable status that says so. Refusal is a
# deliberate answer with a ledger row, never a silent drop — an overloaded
# proxy that reports nothing is the failure mode that hid in this incident.
#
# All three are env-tunable so an operator can size them for a real fleet:
#   ROUTER_PROXY_MAX_INFLIGHT  (default 8)  concurrently executing requests
#   ROUTER_PROXY_QUEUE_MAX     (default 32) requests allowed to WAIT
#   ROUTER_PROXY_QUEUE_WAIT_S  (default 20) how long one may wait before refusal
# ---------------------------------------------------------------------------
class _ProxyOverloaded(Exception):
    """Raised when admission is refused: the caller should retry later."""


_ADMISSION = {'lock': threading.Lock(), 'waiting': 0, 'accepted': 0,
              'rejected': 0, 'peak_inflight': 0, 'inflight': 0}
_ADMISSION_SEM = None
# TR-377: the /metrics admission gauges read THIS dict at scrape time (the
# collecting pattern — no duplicate of in-process state). Non-numeric keys
# (the dict carries its own lock) are ignored by the collector.
router_prometheus.register_admission_source(lambda: dict(_ADMISSION))


def _admission_limits():
    def _num(name: Any, default: Any, low: int=1):
        try:
            v = int(os.environ.get(name) or default)
        except (TypeError, ValueError):
            return default
        return v if v >= low else default
    return (_num('ROUTER_PROXY_MAX_INFLIGHT', 8),
            _num('ROUTER_PROXY_QUEUE_MAX', 32, 0),
            float(_num('ROUTER_PROXY_QUEUE_WAIT_S', 20)))


def _admission_semaphore() -> None:
    global _ADMISSION_SEM
    if _ADMISSION_SEM is None:
        _ADMISSION_SEM = threading.BoundedSemaphore(_admission_limits()[0])
    return _ADMISSION_SEM


def _admission_stats():
    """Live admission numbers for /health — an operator must be able to SEE the bound."""
    cap, qmax, wait_s = _admission_limits()
    with _ADMISSION['lock']:
        d = dict(_ADMISSION)
    d.pop('lock', None)
    d.update({'max_inflight': cap, 'queue_max': qmax, 'queue_wait_s': wait_s})
    return d


class _admission:
    """Context manager bounding concurrent work; raises _ProxyOverloaded when full.

    Deliberately NOT a silent queue-forever: an unbounded wait would just move the
    saturation one layer up, where it is harder to see. A refusal carries the reason.
    """

    def __enter__(self):
        _cap, qmax, wait_s = _admission_limits()
        # Take an immediately available slot before counting queue capacity. The
        # queue bound is for callers that must WAIT; a zero-sized queue must not
        # reject the first request merely because no one is waiting.
        acquired = _admission_semaphore().acquire(blocking=False)
        if not acquired:
            with _ADMISSION['lock']:
                if _ADMISSION['waiting'] >= qmax:
                    _ADMISSION['rejected'] += 1
                    raise _ProxyOverloaded(f'queue full ({qmax} waiting)')
                _ADMISSION['waiting'] += 1
            try:
                acquired = _admission_semaphore().acquire(timeout=wait_s)
            finally:
                with _ADMISSION['lock']:
                    _ADMISSION['waiting'] -= 1
            if not acquired:
                with _ADMISSION['lock']:
                    _ADMISSION['rejected'] += 1
                raise _ProxyOverloaded(f'no slot within {wait_s}s')
        with _ADMISSION['lock']:
            _ADMISSION['inflight'] += 1
            _ADMISSION['accepted'] += 1
            _ADMISSION['peak_inflight'] = max(_ADMISSION['peak_inflight'], _ADMISSION['inflight'])
        return self

    def __exit__(self, *exc: object) -> bool:
        try:
            _admission_semaphore().release()
        finally:
            with _ADMISSION['lock']:
                if _ADMISSION['inflight'] > 0:
                    _ADMISSION['inflight'] -= 1
        return False


# ---------------------------------------------------------------------------
# TR-274: the serving path — HOW accepted connections get CPU time.
#
# Legacy (default, kept): ThreadingHTTPServer spins one handler thread per
# accepted connection; the proxy's admission semaphore (above) bounds the
# upstream-blocking work to ROUTER_PROXY_MAX_INFLIGHT, so the thread count is
# bounded INDIRECTLY by admission. It stays the default and selectable until
# the bounded path below is proven.
#
# Bounded ("async"): plain single-threaded HTTPServer + an explicitly sized
# ThreadPoolExecutor. The LISTEN loop is never the bottleneck (one accept +
# dispatch to the pool), so a saturating client cannot grow the process by one
# thread per connection. Admitted work is never silently dropped: each queued
# connection runs to completion or names its failure. The pool's queue bound
# is ENFORCED at accept — a connection that cannot be queued is CLOSED there,
# before it is admitted to work, so the bound is a refusal (a full socket the
# caller sees immediately), never a silent loss of accepted work.
# ---------------------------------------------------------------------------

_SERVING_MODES = ("async", "thread")
#: Default is the LEGACY path: it is today's proven serving surface; flip only
#: when the bounded path has soaked (this decision is a config datum, not a
#: code default drift).
DEFAULT_SERVING_MODE = "thread"
_SERVING_MODE = {"name": None}
#: The live async server (set by main()); /health reads its bounds + gauges.
_SERVING_STATE = {"server": None, "busy": 0}


def serving_mode_name() -> str:
    """The ACTIVE serving path ('thread' | 'async'), as /health reports it."""
    return _SERVING_MODE["name"] or DEFAULT_SERVING_MODE


def serving_stats() -> dict:
    """/health 'serving' block: the named path plus the explicit bounds.

    `mode` names the ACTIVE path; `pool` is null on the legacy path (there is
    no pool — the thread count follows admission) and the pool's own shape on
    the bounded path. `busy_workers` is the live gauge of pool threads
    currently inside a handler.
    """
    mode = serving_mode_name()
    if mode != "async":
        return {"mode": "thread", "pool": None, "busy_workers": None}
    server = _SERVING_STATE["server"]
    limits = getattr(server, "_pool_limits", None) if server is not None else None
    return {
        "mode": "async",
        "pool": {
            "max_workers": limits[0] if limits else None,
            "queue_bound": limits[1] if limits else None,
        },
        "busy_workers": _SERVING_STATE["busy"],
    }


def _serving_mode_from_cli_or_env(cli_value: Any=None) -> str:
    """--serving wins over ROUTER_SERVING_MODE wins over the legacy default.

    An unknown env value fails CLOSED to the documented default with the
    problem printed (never a guessed mode silently served).
    """
    if cli_value is not None:
        return cli_value
    raw = (os.environ.get("ROUTER_SERVING_MODE") or "").strip().lower()
    if not raw:
        return DEFAULT_SERVING_MODE
    if raw in _SERVING_MODES:
        return raw
    print(
        f"router_server: ROUTER_SERVING_MODE={raw!r} is not one of "
        f"{'|'.join(_SERVING_MODES)} — using the default "
        f"'{DEFAULT_SERVING_MODE}'",
        file=sys.stderr,
    )
    return DEFAULT_SERVING_MODE


def _server_pool_limits(mode: Any) -> tuple[Any, ...]:
    """(pool_size, queue_bound) for the async serving path.

    The pool is deliberately SMALL and explicit: it bounds the threads the
    process grows for proxied work, which is the whole point of the path. The
    proxy admission ceiling (ROUTER_PROXY_MAX_INFLIGHT) stays the work bound;
    the pool is the concurrency bound of the LISTENER's execution, sized above
    the admission ceiling so admission is what saturates first (a pool at or
    below the admission ceiling would queue accepted work behind pool slots
    and turn refusals into latency). queue_bound is ENFORCED (a slot
    semaphore around submit): a connection that cannot be queued is closed at
    accept — the honest full-socket refusal, never a silent queue-forever.
    """
    try:
        size = int(os.environ.get("ROUTER_POOL_SIZE") or 0)
    except (TypeError, ValueError):
        size = 0
    if size < 1:
        cap, _qmax, _w = _admission_limits()
        size = cap + 4
    try:
        qbound = int(os.environ.get("ROUTER_POOL_QUEUE_MAX")
                     or (size + size // 2))
    except (TypeError, ValueError):
        qbound = size + size // 2
    return size, max(1, qbound)


class RouterHTTPServerAsync(HTTPServer):
    """Bounded serving path: one accept loop, an explicitly sized pool.

    Same RouterHandler, same lifecycle accounting, same proxy contract — only
    WHO runs the handler changes. `request_started`/`request_finished` stay on
    the serving worker so the drain window and /readyz mean exactly what they
    mean on the legacy path.
    """

    allow_reuse_address = True
    #: The kernel accept queue must be deep enough that a burst wider than
    #: the pool queues in OUR bounded slot semaphore instead of tripping the
    #: kernel's default backlog of 5 (measured: 40 simultaneous connects
    #: reset by Linux at backlog 5 — the bound must be ours, not the
    #: kernel's residual default). Still a bound; still explicit.
    request_queue_size = 128

    def __init__(self, address: Any, app: Any, pool_size: Any=None, queue_bound: Any=None) -> None:
        self.app = app
        size, qbound = _server_pool_limits("async")
        if pool_size is not None:
            size = pool_size
        if queue_bound is not None:
            qbound = queue_bound
        self._pool_limits = (size, qbound)
        self.pool_queue_bound = qbound
        # ENFORCED queue bound: one slot per queued-or-running connection.
        # When every slot is taken the accept loop closes the socket instead
        # of queueing — the bound on /health is a real bound, not a label.
        self._pool_slots = threading.BoundedSemaphore(size + qbound)
        self._busy_lock = threading.Lock()
        self._busy = 0
        _SERVING_STATE["server"] = self
        _SERVING_STATE["busy"] = 0
        self._pool = ThreadPoolExecutor(
            max_workers=size, thread_name_prefix="router-serve")
        super().__init__(address, RouterHandler)

    def process_request(self, request: Any, client_address: Any) -> None:
        """Queue the connection instead of growing a thread for it.

        Admission (proxy work) and the pool's own queue bound are checked
        HERE, on the accept loop, so an overloaded server refuses against a
        FULL socket and the client's connect fails fast rather than after a
        queued wait. `request_finished` on either reject path balances the
        `request_started` the handler would have taken.
        """
        admitted = self.app.lifecycle.request_started()
        if not admitted:
            try:
                request.close()
            finally:
                self.app.lifecycle.request_finished()
            return
        # acquire(blocking=False) RETURNS False when full (ValueError is only
        # a release-side signal on a BoundedSemaphore) — check the result.
        if not self._pool_slots.acquire(blocking=False):
            # Queue bound hit: close at accept (fail-fast refusal; the
            # caller's connect/read errors immediately). This is the pool's
            # honest overload answer — never a silent queue-forever.
            try:
                try:
                    # A blocked reader with an already-sent request needs a
                    # RESET to learn the answer right now: a FIN alone leaves
                    # it waiting on a read that will never complete.
                    request.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER,
                                       struct.pack("ii", 1, 0))
                except OSError:
                    pass  # already gone — the close below is still correct
            finally:
                try:
                    request.close()
                finally:
                    self.app.lifecycle.request_finished()
            return
        try:
            self._pool.submit(self._serve_connection, request, client_address)
        except RuntimeError:
            # Pool already shut down (drain race): close without starting work.
            try:
                request.close()
            finally:
                self.app.lifecycle.request_finished()

    def _serve_connection(self, request: Any, client_address: Any) -> None:
        with self._busy_lock:
            self._busy += 1
            _SERVING_STATE["busy"] = self._busy
        try:
            # Same shape as ThreadingHTTPServer.process_request_thread: serve,
            # name the error, always retire the socket.
            try:
                self.finish_request(request, client_address)
            except Exception:  # noqa: BLE001 — fail-open contract
                self.handle_error(request, client_address)
            finally:
                self.shutdown_request(request)
        finally:
            with self._busy_lock:
                self._busy -= 1
                _SERVING_STATE["busy"] = self._busy
            self._pool_slots.release()
            self.app.lifecycle.request_finished()

    def server_close(self) -> None:
        # Wait for queued connections, then stop the workers. bounded shutdown
        # of the in-flight streams happens in main()'s drain, which runs BEFORE
        # server_close on both paths.
        try:
            self._pool.shutdown(wait=True)
        finally:
            super().server_close()


# ---------------------------------------------------------------------------
# TR-171 Rating cache. The rating step is a model call, so an identical prompt
# must not be rated twice: fleet ticks repeat their prompts almost verbatim
# (nudges, retries, resumed ticks), and during the incident 430 of 495 rows made
# NO upstream hop while still paying for a classification each.
#
# Only SUCCESSFUL ratings are cached ('classifier'/'jev' with a matrix, and
# 'classifier-empty'). A failure is never frozen — a broken scorer must recover
# on the next request, and a cached failure would quietly become policy.
# Bounded (max entries) and TTL'd so it cannot grow without limit or serve a
# rating from a model/registry generation that has moved.
# ---------------------------------------------------------------------------
_CLASSIFY_CACHE = {}
_CLASSIFY_CACHE_AT = {}
_CLASSIFY_STATS = {'hits': 0, 'misses': 0, 'puts': 0, 'evictions': 0}
_CLASSIFY_LOCK = threading.Lock()


def _classify_cache_limits():
    def _num(name: Any, default: Any, low: int=1):
        try:
            v = int(os.environ.get(name) or default)
        except (TypeError, ValueError):
            return default
        return v if v >= low else default
    return _num('ROUTER_CLASSIFY_CACHE_MAX', 512), float(_num('ROUTER_CLASSIFY_CACHE_TTL_S', 900))


def _classify_cache_key(text: Any):
    import hashlib as _hl
    return _hl.sha256((text or '').encode('utf-8', 'replace')).hexdigest()


def classify_cache_get(text: Any) -> tuple:
    """(hit: bool, value). Expired entries are dropped on read, never served."""
    key = _classify_cache_key(text)
    _maxn, ttl = _classify_cache_limits()
    now = time.time()
    with _CLASSIFY_LOCK:
        at = _CLASSIFY_CACHE_AT.get(key)
        if at is None:
            _CLASSIFY_STATS['misses'] += 1
            return False, None
        if (now - at) > ttl:
            _CLASSIFY_CACHE.pop(key, None)
            _CLASSIFY_CACHE_AT.pop(key, None)
            _CLASSIFY_STATS['misses'] += 1
            return False, None
        val = _CLASSIFY_CACHE.get(key)
        _CLASSIFY_STATS['hits'] += 1
        return True, val


def classify_cache_put(text: Any, value: Any) -> bool:
    """Cache a SUCCESSFUL rating only (see the block comment above)."""
    if not isinstance(value, dict) or value.get('matrix') is None:
        return False
    key = _classify_cache_key(text)
    maxn, _ttl = _classify_cache_limits()
    with _CLASSIFY_LOCK:
        if len(_CLASSIFY_CACHE) >= maxn and key not in _CLASSIFY_CACHE:
            oldest = min(_CLASSIFY_CACHE_AT, key=_CLASSIFY_CACHE_AT.get, default=None)
            if oldest is not None:
                _CLASSIFY_CACHE.pop(oldest, None)
                _CLASSIFY_CACHE_AT.pop(oldest, None)
                _CLASSIFY_STATS['evictions'] += 1
        _CLASSIFY_CACHE[key] = value
        _CLASSIFY_CACHE_AT[key] = time.time()
        _CLASSIFY_STATS['puts'] += 1
    return True


def classify_cache_stats():
    with _CLASSIFY_LOCK:
        d = dict(_CLASSIFY_STATS)
        d['entries'] = len(_CLASSIFY_CACHE)
    maxn, ttl = _classify_cache_limits()
    d.update({'max_entries': maxn, 'ttl_s': ttl})
    total = d['hits'] + d['misses']
    d['hit_rate'] = round(d['hits'] / total, 4) if total else None
    return d


def _registry_profile_ids(registry_path: Any=None):
    """TR-139: the registry's task_profiles ids, for override validation.

    Same data-driven discipline as _registry_categories: read what the registry
    declares, cache it for 300s, return an empty set when the registry cannot be
    read (the caller then treats the override as absent — never guesses).
    """
    global _PROFILE_IDS_CACHE_AT, _PROFILE_IDS_CACHE
    ttl = 300.0
    if router_data_cache is not None and registry_path is None \
            and os.environ.get('ROUTER_CACHE', '1') not in ('0', 'false', 'no', 'off'):
        try:
            tables, _meta = router_data_cache.cached_read_json(
                os.environ.get("ROUTING_REGISTRY", str(REPO / "registry.json")))
            if isinstance(tables, dict):
                tables = tables.get('tables') or {}
            ids = {r.get("id") for r in tables.get("task_profiles") or []}
            ids.discard(None)
            return ids
        except Exception:  # noqa: BLE001, S110 — fail-open to the plain read below
            pass
    if registry_path is None and _PROFILE_IDS_CACHE is not None \
            and (time.time() - _PROFILE_IDS_CACHE_AT) < ttl:
        return set(_PROFILE_IDS_CACHE)
    path = Path(registry_path or os.environ.get("ROUTING_REGISTRY", REPO / "registry.json"))
    try:
        tables = (json.loads(path.read_text()) or {}).get("tables", {})
        ids = {r.get("id") for r in tables.get("task_profiles") or []}
        ids.discard(None)
    except (ValueError, OSError):
        return set()
    if registry_path is None:
        _PROFILE_IDS_CACHE_AT, _PROFILE_IDS_CACHE = time.time(), set(ids)
    return ids


def _empty_matrix_profile(registry_path: Any=None) -> tuple:
    """TR-139: what an UNRATED prompt (a rating failure) may degrade to.

    Returns (profile_id, problems). ROUTER_EMPTY_MATRIX_PROFILE, when set to a
    profile that exists in the registry's task_profiles, names the degrade
    profile; anything else — unset (the default), an unknown name, an unreadable
    registry — returns (None, [...]) meaning the CHEAP floor path. A rating
    FAILURE is not "needs the best": it must not bill like P0_FORE, and an
    override the router cannot honour is ignored VISIBLY, never silently.
    """
    name = (os.environ.get('ROUTER_EMPTY_MATRIX_PROFILE') or '').strip()
    if not name:
        return None, []
    if name in _registry_profile_ids(registry_path):
        return name, []
    return None, [(f'ROUTER_EMPTY_MATRIX_PROFILE={name[:80]} is not a registry '
                   'task_profile: override ignored, fail-cheap floor applies (TR-139)')]


def _stamp_unrated(problems: Any, entry: Any):
    """TR-139: make the fail-cheap degrade the FIRST problem, keeping the rating
    cause right behind it. problems[0] is the string degrade_reason carries (see
    proxy_chat / _proxy_record), so this is what makes the unrated rate greppable
    from a ledger row alone."""
    problems = list(problems or [])
    if problems:
        problems[0] = f'{problems[0]} | {entry}'
    else:
        problems = [entry]
    return problems


def _infer_reference_profile():
    """The profile plane an INFERRED matrix is clamped against.

    `ROUTER_INFER_PROFILE` (default P0_FORE — the documented default profile,
    and the one whose declarations define what a foreman tick actually needs).
    Empty string disables the clamp. Read per call, fail-open to the default.
    """
    try:
        return (os.environ.get('ROUTER_INFER_PROFILE', 'P0_FORE') or '').strip()
    except Exception:  # noqa: BLE001
        return 'P0_FORE'


def _clamp_inferred(matrix: Any, problems: Any):
    """Clamp a SCORER-produced matrix (never an explicit --profile-req) to the
    rungs the ladder can express and the categories the reference profile
    declares. Every adjustment is appended to `problems` — a clamped rating is
    visible, never silent. Fail-open: any error returns the matrix unchanged.
    """
    ref = _infer_reference_profile()
    if not ref or not matrix:
        return matrix
    try:
        import router_outcomes as ro
        levels, notes = ro.clamp_inferred_levels(matrix, profile_id=ref)
    except Exception:  # noqa: BLE001 — advisory, never fatal
        return matrix
    if not notes:
        return levels or matrix
    for cat in sorted(notes):
        problems.append(f'inferred-matrix clamp ({ref}): {notes[cat]}')
    return levels


def _proxy_requirements(body: Any, headers: Any, path: Any) -> tuple:
    """Decide the complexity for this request. Returns (source, payload) where
    source ∈ declared | classifier | default, payload carries the matrix,
    complexity_sig and (for the classifier) prompt version/model/problems.

    TR-139: the 'default' source (a rating FAILURE) no longer substitutes
    P0_FORE — profile_id is the ROUTER_EMPTY_MATRIX_PROFILE override or None
    (the cheap floor path, which the proxy_chat branch builds); the failure
    reason itself stays visible in problems."""
    declared = headers.get('x-router-profile')
    if declared:
        sig = None
        try:
            import router_outcomes as ro
            sig = ro.complexity_sig(ro.profile_signature(declared) or {})
        except Exception:  # noqa: BLE001, S110
            pass
        return 'declared', {'profile_id': declared, 'matrix': None,
                            'complexity_sig': sig, 'problems': []}
    text = []
    for m in (body.get('messages') or []) if isinstance(body, dict) else []:
        c = m.get('content') if isinstance(m, dict) else None
        if isinstance(c, str):
            text.append(c)
    if isinstance(body, dict) and isinstance(body.get('input'), str):
        text.append(body['input'])
    text = '\n'.join(text)[-20000:]
    # Scorer selection (Bane 2026-09-20): JEV is the cheap alternative scorer —
    # one decisions call, input cheap / output free, score on a 0..2 scale that
    # selects a band whose LEVELS are the same complexity matrix. Per-request
    # header wins over the deployment default so a caller can choose per call.
    scorer = str(headers.get('x-router-scorer') or os.environ.get('ROUTER_SCORER') or 'classifier').lower()
    if scorer in ('jev', 'decisions'):
        try:
            import router_jev
            jres = router_jev.classify(text)
        except Exception as exc:  # noqa: BLE001
            _ovr, _ovr_warn = _empty_matrix_profile()
            return 'default', {'profile_id': _ovr, 'matrix': None, 'complexity_sig': None,
                               'problems': _stamp_unrated(
                                   [f'jev scorer unavailable: {str(exc)[:200]}'],
                                   'unrated -> fail-cheap floor requirements (TR-139)') +
                                   _ovr_warn}
        if jres.get('matrix') is None:
            # Same R10 discipline as the classifier: degrade VISIBLY — and CHEAP
            # (TR-139): the failure is stamped with the override profile or the
            # cheap floor, never the priciest profile.
            _ovr, _ovr_warn = _empty_matrix_profile()
            return 'default', {'profile_id': _ovr, 'matrix': None, 'complexity_sig': None,
                               'confidence': jres.get('confidence'),
                               'scorer': 'jev', 'score': jres.get('score'),
                               'model': jres.get('model'), 'problems': _stamp_unrated(
                                   jres.get('problems') or [],
                                   'unrated -> fail-cheap floor requirements (TR-139)') +
                                   _ovr_warn}
        _probs = list(jres.get('problems') or [])
        _m = _clamp_inferred(jres['matrix'], _probs)
        _sig = jres.get('complexity_sig')
        if _m != jres['matrix']:
            # the requirement set changed, so the band key must follow it —
            # the inferred matrix stays visible for evidence.
            try:
                import router_outcomes as _ro_sig
                _sig = _ro_sig.complexity_sig(_m)
            except Exception:  # noqa: BLE001, S110
                pass
        return 'jev', {'matrix': _m, 'matrix_inferred': jres['matrix'],
                       'complexity_sig': _sig,
                       'confidence': jres.get('confidence'), 'scorer': 'jev',
                       'score': jres.get('score'), 'band': jres.get('band'),
                       'model': jres.get('model'), 'problems': _probs}
    try:
        import router_classify
        # TR-171: an identical prompt is rated ONCE, not once per attempt.
        _hit, _cached = classify_cache_get(text)
        if _hit:
            res = dict(_cached)
            res['cached'] = True
        else:
            res = router_classify.classify(text)
            classify_cache_put(text, res)
    except Exception as exc:  # noqa: BLE001
        _ovr, _ovr_warn = _empty_matrix_profile()
        return 'default', {'profile_id': _ovr, 'matrix': None, 'complexity_sig': None,
                           'problems': _stamp_unrated(
                               [f'classifier unavailable: {str(exc)[:200]}'],
                               'unrated -> fail-cheap floor requirements (TR-139)') +
                               _ovr_warn}
    if res.get('matrix') is None:
        # R10: degrade WITH the reason visible — and, since TR-139, CHEAP: the
        # override profile or the cheap floor, never the priciest profile.
        _ovr, _ovr_warn = _empty_matrix_profile()
        return 'default', {'profile_id': _ovr, 'matrix': None, 'complexity_sig': None,
                           'confidence': res.get('confidence'),
                           'prompt_version': res.get('prompt_version'),
                           'model': res.get('model'),
                           # TR-294/AC4: the row must carry the call_meta even on
                           # the degrade path (thinking + structured rung named).
                           'call_meta': res.get('call_meta'),
                           'problems': _stamp_unrated(
                               res.get('problems') or [],
                               'unrated -> fail-cheap floor requirements (TR-139)') +
                               _ovr_warn}
    _probs = list(res.get('problems') or [])
    _m = _clamp_inferred(res['matrix'], _probs)
    _sig = res.get('complexity_sig')
    if _m != res['matrix']:
        try:
            import router_outcomes as _ro_sig
            _sig = _ro_sig.complexity_sig(_m)
        except Exception:  # noqa: BLE001, S110
            pass
    return 'classifier', {'matrix': _m, 'matrix_inferred': res['matrix'],
                          'complexity_sig': _sig,
                          'confidence': res.get('confidence'),
                          'prompt_version': res.get('prompt_version'),
                          'model': res.get('model'),
                          # TR-294/AC4: the call_meta (thinking + structured rung)
                          # rides the requirements dict to the ledger row.
                          'call_meta': res.get('call_meta'), 'problems': _probs}


def _lane_hint(headers: Any) -> Any:
    """TR-344: the caller's own lane identity, when it declares one.

    A fleet scheduler lane is named `<project>-<family>` (`lore-qa`,
    `task-router-releng`). The proxy has no other way to know which LANE a
    request came from (one gateway, one key, many lanes), so the caller may
    name it with `x-router-lane` (preferred) or `x-router-project`. Nothing
    declared -> None: the census then says 'primary' WITH
    lane_class_source='default-no-lane-hint', never a silent guess.
    """
    if not isinstance(headers, dict):
        return None
    for key in ('x-router-lane', 'x-router-project'):
        v = headers.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()[:200]
    return None


def _lane_class_of(hint: Any) -> str:
    """The rated lane family for a hint (TR-344), via the one classifier the
    census uses — the row and the counter can never disagree."""
    try:
        import router_nohops
        return router_nohops.lane_class(hint)
    except Exception:  # noqa: BLE001 — evidence, never fatal
        return 'primary'


def _requested_model(body: Any, headers: Any, requirements: Any=None) -> str | None:
    """Return a caller-named model, when the caller actually names one.

    ``auto`` (and the other router sentinel values) means "use the resolved
    chain".  Any other model is an explicit request.  The optional header is
    an additive escape hatch for clients that cannot put a model in the body.
    Keeping this decision in one place prevents the resolver and the hop walk
    from disagreeing about whether a model was requested (TR-352).
    """
    req = requirements if isinstance(requirements, dict) else {}
    for key in ('requested_model', 'explicit_model'):
        value = req.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    hdrs = headers if isinstance(headers, dict) else {}
    for key in ('x-router-model', 'x-router-requested-model'):
        value = hdrs.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    # The OpenAI body `model` is deliberately only a provider hint on the
    # proxy surface (docs/integration.md). Callers that need an explicit lane
    # use the router header or the already-normalized requirements payload.
    return None


def _model_matches(provider: Any, model: Any, requested: Any) -> bool:
    """Match a requested model against a registry or provider wire spelling."""
    if not isinstance(requested, str) or not requested:
        return False
    candidates = {str(model or ''), str(provider or '') + '/' + str(model or '')}
    requested = requested.strip()
    return requested in candidates or requested.rsplit('/', 1)[-1] == str(model or '')


def _choice_required(requested: Any, missing_capability: Any, *, resolved: Any=None,
                     reason: Any=None) -> dict:
    """Build the fail-closed TR-352 model-choice response."""
    capability = str(missing_capability or requested or 'requested model')
    text = reason or (f'explicit model {requested!r} is unavailable; '
                      f'missing capability: {capability}')
    return {
        'error': 'choice_required',
        'code': 'choice_required',
        'choice_required': True,
        'missing_capability': capability,
        'requested_model': requested,
        'reason': text,
        'resolution': resolved if isinstance(resolved, dict) else {},
    }


def _resolution_skips(resolved: Any) -> list:
    """Project resolver skip evidence without inventing a substitute."""
    if not isinstance(resolved, dict):
        return []
    skips = resolved.get('resolution_skips')
    if skips is None:
        skips = resolved.get('skipped')
    if isinstance(skips, list):
        return [s for s in skips if isinstance(s, dict)]
    return []


def _proxy_chain(requirements: Any, sort_spec: Any=None, window_h: Any=None,
                 lane: Any=None):
    """Ask the router for the chain (subprocess: the CLI stays the single
    source of truth for resolve semantics).

    TR-344: `lane` rides as `--lane`, which keys the unservable-rating census
    ONLY — the resolver's routing, gates and ordering ignore it.
    """
    args = ['--format', 'json']
    if requirements.get('profile_id'):
        args += ['--profile', requirements['profile_id']]
    if requirements.get('matrix'):
        args += ['--profile-req', ' '.join(f'{c}={v}' for c, v in sorted(requirements['matrix'].items()))]
    if sort_spec:
        args += ['--sort', sort_spec]
    if window_h:
        args += ['--window-h', str(window_h)]
    if isinstance(lane, str) and lane.strip():
        args += ['--lane', lane.strip()]
    try:
        raw = _subprocess_text("router_spawn.py", args, timeout=180)
        out = json.loads(raw) if raw else {}
    except Exception:  # noqa: BLE001 — resolve problems degrade, never 500
        return {}
    if not isinstance(out, dict):
        return {}

    # TR-352: a caller-named model is an explicit choice, not a hint. The
    # resolver may return a normal price-ordered chain, but serving its head
    # after the requested lane disappeared is silent substitution. Fail closed
    # before the hop loop can send any request.
    requested = None
    if isinstance(requirements, dict):
        for key in ('requested_model', 'explicit_model'):
            value = requirements.get(key)
            if isinstance(value, str) and value.strip():
                requested = value.strip()
                break
    skips = _resolution_skips(out)
    if skips:
        # Keep the resolver's evidence under one stable name for callers. The
        # original alias remains untouched for backwards compatibility.
        out['resolution_skips'] = skips
    chain = out.get('chain')
    if not isinstance(chain, list):
        chain = []
    if requested:
        matching = [h for h in chain if isinstance(h, dict) and
                    _model_matches(h.get('provider'), h.get('model'), requested)]
        if not matching:
            return _choice_required(requested, requested, resolved=out,
                                    reason=(f'explicit model {requested!r} is unavailable; '
                                            'no eligible chain entry confirmed it'))
        selected = matching[0]
        unmet = selected.get('requirements_unmet')
        if unmet:
            capability = unmet[0][0] if isinstance(unmet, (list, tuple)) and unmet \
                and isinstance(unmet[0], (list, tuple)) else unmet
            return _choice_required(
                requested, capability, resolved=out,
                reason=(f'explicit model {requested!r} is unavailable; '
                        f'missing capability: {capability}'))
        # Explicit requests must not be reordered into an unrelated head.
        out['chain'] = [selected] + [h for h in chain if h is not selected]
    elif chain:
        head = chain[0] if isinstance(chain[0], dict) else {}
        unmet = head.get('requirements_unmet') if isinstance(head, dict) else None
        # The designated degraded fallback is an intentional, reported path.
        # A non-fallback head carrying unmet requirements is instead an
        # unavailable head and must not be allowed to masquerade as eligible.
        if unmet and not (head.get('fallback') or head.get('degraded')):
            capability = unmet[0][0] if isinstance(unmet, (list, tuple)) and unmet \
                and isinstance(unmet[0], (list, tuple)) else unmet
            return _choice_required(
                f"{head.get('provider')}/{head.get('model')}", capability,
                resolved=out,
                reason=(f"head-of-chain model {head.get('provider')}/{head.get('model')} "
                        f"is unavailable; missing capability: {capability}"))
    return out


def _proxy_usage(payload: Any) -> None | int | tuple[Any, ...]:
    """(tokens_in, tokens_out) from an OpenAI-compatible usage block.

    Both wire shapes are accepted because both are proxied: /v1/chat/completions
    reports prompt_tokens/completion_tokens, /v1/responses reports
    input_tokens/output_tokens. A missing or non-numeric meter stays None — the
    row must say "not measured", never 0 (Bane: no fake zeros; a zero here would
    drag the cost-per-task average down as if the work were free).
    """
    if not isinstance(payload, dict):
        return None, None
    usage = payload.get('usage')
    if not isinstance(usage, dict):
        return None, None
    def num(*names: Any) -> int | None:
        for n in names:
            v = usage.get(n)
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                continue
            return int(v)
        return None
    return num('prompt_tokens', 'input_tokens'), num('completion_tokens', 'output_tokens')


def _proxy_usage_full(payload: Any):
    """Every meter the wire reports, each None when unreported (TR-143).

    The row was blind to cache traffic: 291 lanes now carry a published
    cache-read rate (a5b0bf0) and the economics of a long agent turn are mostly
    cache reads, so a cost-per-task average that ignores them overstates the
    cost of exactly the workloads this proxy exists to serve. Both wire shapes
    are read (OpenAI `prompt_tokens_details.cached_tokens`, OpenAI-compatible
    `*_input_tokens` detail blocks) and an absent detail block stays None —
    never 0, because 0 cached tokens and "the provider did not say" are
    different facts and only one of them is free.
    """
    tokens_in, tokens_out = _proxy_usage(payload)
    out = {'tokens_in': tokens_in, 'tokens_out': tokens_out,
           'cache_read_tokens': None, 'cache_write_tokens': None,
           'tokens_reasoning': None}
    if not isinstance(payload, dict) or not isinstance(payload.get('usage'), dict):
        return out
    usage = payload['usage']

    def deep(*path: Any):
        cur = usage
        for key in path:
            if not isinstance(cur, dict):
                return None
            cur = cur.get(key)
        return cur if isinstance(cur, int) and not isinstance(cur, bool) else None

    cache_read = (deep('prompt_tokens_details', 'cached_tokens')
                  or deep('input_tokens_details', 'cached_tokens'))
    if cache_read is None:
        v = usage.get('cache_read_input_tokens')
        cache_read = v if isinstance(v, int) and not isinstance(v, bool) else None
    out['cache_read_tokens'] = cache_read
    v = usage.get('cache_creation_input_tokens')
    out['cache_write_tokens'] = v if isinstance(v, int) and not isinstance(v, bool) else None
    out['tokens_reasoning'] = (deep('completion_tokens_details', 'reasoning_tokens')
                               or deep('output_tokens_details', 'reasoning_tokens'))
    return out


def _proxy_cost(hop: Any, tokens_in: Any, tokens_out: Any) -> tuple:
    """(cost_usd, basis) for one attempt, from the HOP's own prices.

    Reporting uses the PUBLIC list price (Bane 2026-08-27). The hop already
    carries the public split — `router_spawn._pub_prices` substitutes the
    normalized rate when a lane was stamped `public_price: 0.0` because it is
    covered by a subscription, so a plan lane cannot report FREE here either.

    A zero-or-absent price is NOT a cost of zero: when nothing usable is priced
    the answer is (None, reason). Unknown is reported as unknown.
    """
    if tokens_in is None and tokens_out is None:
        return None, 'no usage block; price not applied'
    tin, tout = tokens_in or 0, tokens_out or 0
    inp, outp = hop.get('in_per_m'), hop.get('out_per_m')
    if inp or outp:                                  # a real per-1M split
        return (tin / 1e6) * (inp or 0.0) + (tout / 1e6) * (outp or 0.0), \
               'public split (in_per_m/out_per_m)'
    blend = hop.get('usd_1m')
    if blend:
        return ((tin + tout) / 1e6) * blend, 'public blended (usd_1m)'
    return None, 'no price on this hop; cost unknown'



#: How much of the option chain and the gate evidence a row carries. A chain can hold
#: 160+ lanes; a row is read by a human or a query, and an unbounded list makes both
#: useless (and the ledger huge). Truncation is EXPLICIT (chain_truncated) — a capped
#: list that does not say it was capped is a lie about the resolver's options.
_PROXY_CHAIN_ROW_CAP = 20
_PROXY_EXCLUSION_ROW_CAP = 30


def _prompt_evidence(body: Any) -> tuple:
    """(chars, sha256-hex) of the caller's prompt text — never the text itself.

    Rows are queried by GROUPING: a fleet tick's prompt recurs almost verbatim across
    nudges, so the hash lets a reader ask "how many requests shared this prompt" without
    the ledger becoming a store of everything the fleet has ever been asked. Returns
    (None, None) when no text can be found — an unmeasured row says nothing, like every
    other meter here.
    """
    try:
        parts = []
        if isinstance(body, dict):
            for m in (body.get('messages') or []):
                if isinstance(m, dict):
                    c = m.get('content')
                    if isinstance(c, str):
                        parts.append(c)
                    elif isinstance(c, list):
                        parts.extend(str(x.get('text') or '') for x in c if isinstance(x, dict))
            for m in (body.get('input') or []):
                if isinstance(m, dict):
                    c = m.get('content')
                    if isinstance(c, str):
                        parts.append(c)
        text = '\n'.join(parts) if parts else ''
        if not text:
            return None, None
        import hashlib as _hl
        return len(text), _hl.sha256(text.encode('utf-8', 'replace')).hexdigest()
    except Exception:  # noqa: BLE001 — evidence gathering never fails a request
        return None, None


def _classifier_evidence(requirements: Any, source: Any) -> dict:
    """Why the rating is what it is, from the row alone.

    `parse` is the single word a reader needs: ok (the classifier produced a usable
    matrix), empty-matrix (it ran and said this prompt presses no category),
    no-json (it answered in prose and the parse failed -> fail-open),
    declared (the CALLER named a profile, so the classifier never ran).
    """
    if source in ('classifier', 'jev'):
        parse = 'ok'
    elif source == 'classifier-empty':
        parse = 'empty-matrix'
    elif source == 'declared':
        parse = 'declared'
    else:
        parse = 'no-json'
    try:
        problems = list(requirements.get('problems') or [])[:6]
    except Exception:  # noqa: BLE001
        problems = []
    return {'source': source, 'parse': parse, 'model': requirements.get('model'),
            'prompt_version': requirements.get('prompt_version'),
            'confidence': requirements.get('confidence'),
            # TR-294/AC4: the classifier call's own meta (thinking mode, the
            # structured-output rung that produced the answer). None on legacy
            # rows is honest — the evidence was not recorded before TR-294.
            'call_meta': requirements.get('call_meta'),
            'problems': problems}


def _resolve_registry_missing(resolved: Any) -> bool:
    """TR-235: does THIS resolver payload say the registry.json is missing?

    The resolver (router_spawn.py) is the single source of truth for resolve
    semantics, so the attribution reads its OWN provenance shapes instead of
    re-deriving a verdict in the proxy:

      * the normal shape — tables still resolved from the committed
        data/tables fallback — carries the loader warning
        ('registry.json missing ...') in `warnings` (or the data_home note,
        same loader text) with fallback_used/data_home.fallback true;
      * the broken shape — both stores unreadable — is the fail-open error
        doc whose message names the missing registry.

    A seeded registry (fallback false), a CORRUPT registry (a different
    loader message: 'present but not an object'/'empty tables key'), and any
    payload without that provenance are NOT registry-missing — attribution,
    not relabeling: a plain gating no-hops must keep its plain reason.
    Fail-open: any shape surprise is False (the request keeps the honest
    'no-hops'), never an exception into the request path.
    """
    if not isinstance(resolved, dict):
        return False
    texts = []
    for block in (resolved.get('warnings'),
                  resolved.get('reasons'),
                  ((resolved.get('data_home') or {}).get('note')
                   if isinstance(resolved.get('data_home'), dict) else None),
                  resolved.get('error')):
        if isinstance(block, str):
            texts.append(block)
        elif isinstance(block, list):
            texts.extend(t for t in block if isinstance(t, str))
    if not any('registry.json missing' in t for t in texts):
        return False
    # The error-doc shape carries no fallback flag at all; the fallback shape
    # must actually be ON the fallback (a seeded registry that merely quotes
    # the warning text somewhere is not missing).
    fallback = resolved.get('fallback_used')
    dh = resolved.get('data_home')
    if isinstance(fallback, bool) and fallback:
        return True
    if isinstance(dh, dict) and dh.get('fallback'):
        return True
    return not isinstance(fallback, bool) and not isinstance(dh, dict)


def _resolver_had_no_eligible_hop(resolved: Any) -> bool:
    """TR-194: did THIS resolver payload say nothing was ever ELIGIBLE?

    The 2026-09-26 incident proximate trigger: a rating no model in the registry
    could satisfy dead-ended as a bare `no-hops` row, indistinguishable on the
    row from "lanes existed and gates excluded them all". c49b18a made the
    resolver itself distinguish the two (the eligibility-stage early return now
    falls through to the gates and the fallback section); this reads that
    distinction off the payload so the ROW can carry it.

    The claim is named ONLY on positive evidence: the resolver's structured
    error doc whose message names the empty chain — the one shape c49b18a
    returns when nothing was eligible AND no always-run lane could serve
    (which includes the fallback lanes existing but gated). A success shape
    with an empty ladder is NOT named: the real payload always carries its
    `exclusions` there (all-gated), and a chainless payload without them is
    not evidence of anything — naming it would mislabel, so it keeps the
    plain reason. Fail-open: any shape surprise is False; error docs that are
    NOT no-chain docs (INVALID_REQUIREMENT, PROFILE_NOT_FOUND,
    project-not-in-registry) are not this shape either — they never reached
    the ledger as no-hops.
    """
    if not isinstance(resolved, dict):
        return False
    if not resolved.get('error'):
        return False
    return 'no chain' in str(resolved.get('error'))


def _chain_evidence(resolved: Any, chain: Any):
    """The OPTION CHAIN as resolvable evidence: what the resolver offered, in order.

    Shipped after the 2026-09-26 incident: a row read 'route_outcome no-hops,
    hops_attempted 0' and could not say WHY nothing was eligible — the exclusions had
    been computed and handed to the envelope, then dropped on the floor before the row
    was written. The ledger is the artefact that survives; it has to explain itself.
    """
    def _hops(items: Any, cap: Any):
        out = []
        # TR-184: this is the row's fail-open boundary, so it must survive ANY payload shape.
        # `(items or [])[:cap]` raised TypeError on an int payload - a malformed resolver response
        # could take down the ledger row it was only supposed to be described by.
        if not isinstance(items, (list, tuple)):
            return []
        for h in items[:cap]:
            if not isinstance(h, dict):
                continue
            out.append({k: h.get(k) for k in
                        ('hop', 'provider', 'model', 'why', 'codes', 'price', 'effective_price',
                         # TR-291: the price basis explains the ordering (free-by-promo /
                         # plan-effective / list); absent means the lane declared no price.
                         'price_basis',
                         # TR-194: a DEGRADED fallback hop carries its unmet
                         # requirement; dropping it here is how a row can say it
                         # was served degraded without saying what was unmet.
                         'requirements_unmet', 'fallback', 'degraded', 'timeout_kind', 'retry_policy')
                        if k in h})
        return out
    chain = chain or []
    excl = (resolved or {}).get('exclusions') or []
    # TR-184: `_hops` is the fail-open filter (non-objects are dropped, not iterated as garbage -
    # a malformed resolver output must not raise inside a ledger row). The same filtered list
    # backs both the exclusions field and TR-158's skip detail, so the two can never disagree.
    _skips = _hops(excl, _PROXY_EXCLUSION_ROW_CAP)
    # TR-184: a resolver that emits its own skip COUNT is the authority on the count (that is the
    # field's documented shape); the detail is always the filtered exclusions. Which of the two
    # produced the number is recorded, so a row whose count and detail disagree is auditable
    # instead of mysterious.
    _resolver_skips = (resolved or {}).get('skipped_hops')
    _skip_count = _resolver_skips if isinstance(_resolver_skips, int) else len(_skips)
    _skip_source = 'resolver' if isinstance(_resolver_skips, int) else 'derived-from-exclusions'
    return {
        'chain': _hops(chain, _PROXY_CHAIN_ROW_CAP),
        'chain_length': len(chain),
        'chain_truncated': len(chain) > _PROXY_CHAIN_ROW_CAP,
        'exclusions': _skips,
        'exclusions_truncated': len(_skips) > _PROXY_EXCLUSION_ROW_CAP,
        # TR-158: the row records WHICH CHAIN POSITIONS WERE SKIPPED, and the gate that skipped each.
        # It used to read `resolved['skipped_hops']`, a key the resolver has never emitted (its payload
        # carries chain/exclusions/gate/gate_reasons and no skipped_hops), so the field was always
        # null - which is why a flow view could show "served at hop 28 with 1 attempt" and read as a
        # contradiction. The skip evidence exists: every entry in `exclusions` carries the hop position
        # it occupies in the registry's enumeration plus the machine-readable gate code. A run with no
        # skips records an EMPTY LIST, never null-with-no-reason.
        # TR-184: `skipped_hops` stays the COUNT the ledger's shape has always been (a consumer
        # reading 0 breaks on a list), and TR-158's which-positions detail rides alongside it under
        # its own key. Additive, never a replacement - and every entry is a real object, because a
        # malformed exclusions payload must not raise here.
        'skipped_hops': _skip_count,
        'skipped_hops_source': _skip_source,
        'skipped_hops_detail': [
            {'hop': e.get('hop'), 'provider': e.get('provider'), 'model': e.get('model'),
             'codes': e.get('codes'), 'why': (e.get('why') or [])[:2]}
            for e in _skips],
        'skipped_hops_truncated': len(_skips) > _PROXY_EXCLUSION_ROW_CAP,
        'first_attempt_hop': (resolved or {}).get('first_attempt_hop'),
        'gate': (resolved or {}).get('gate'),
    }


# ---------------------------------------------------------------------------
# TR-172 Session stats in the ledger.
#
# Bane's design intent: the end-of-request reply carries the SESSION's accounting
# (tokens, time, turns, other stats) and that belongs in the JSONL.
#
# Measured against the live gateway (2026-09-26) on both wire shapes: the reply does
# NOT carry them. A /v1/chat/completions body is {choices, created, id, model, object,
# usage{prompt_tokens, completion_tokens, total_tokens}}, the streamed /v1/responses
# final event is {id, object, status, created_at, model, output[], usage{input_tokens,
# output_tokens, total_tokens}}, and the only session fact either one sends is the
# `X-Hermes-Session-Id` HEADER. Turns, cumulative session tokens, cache/reasoning
# splits, duration, tool calls and cost are all absent — the per-request `usage` is
# coarse (47,030/2 on a measured one-word turn) while the session's own fine-grained
# meters live in the gateway's state.db.
#
# So the router FETCHES them for the session it just used and stamps them on the row.
# Read-only, one bounded lookup per request, and every field None when the session
# cannot be read — a missing measurement is never an invented 0.
# ---------------------------------------------------------------------------
def _hermes_state_db():
    """The gateway's state.db path (env override wins, then the standard location)."""
    return (os.environ.get('ROUTER_HERMES_STATE_DB')
            or str(Path.home() / '.hermes' / 'state.db'))


#: Columns the row wants, in the shape state.db stores them. Kept as data so a schema
#: move shows up as a missing field rather than an exception in the request path.
_SESSION_FIELDS = ('message_count', 'tool_call_count', 'input_tokens', 'output_tokens',
                   'cache_read_tokens', 'cache_write_tokens', 'reasoning_tokens',
                   'api_call_count', 'started_at', 'last_activity_at', 'title',
                   'billing_provider', 'billing_base_url', 'estimated_cost_usd',
                   'actual_cost_usd', 'cost_status', 'cost_source')


def _hermes_session_stats(gateway_session_id: Any, timeout_s: float=3.0):
    """The session's own accounting, straight from the gateway's state.db.

    Returns None when there is no id to look up, the session is not there yet, or the
    database cannot be read — the caller stamps None and says nothing false. Never
    raises and never blocks the request path beyond `timeout_s`.
    """
    if not gateway_session_id:
        return None
    import sqlite3
    db = _hermes_state_db()
    con = None
    try:
        con = sqlite3.connect(f'file:{db}?mode=ro', uri=True, timeout=timeout_s)
        cur = con.execute(
            'SELECT ' + ', '.join(_SESSION_FIELDS) + ' FROM sessions WHERE id = ?',
            (gateway_session_id,))
        row = cur.fetchone()
        if not row:
            return None
        stats = dict(zip(_SESSION_FIELDS, row))

        def _num(v: Any):
            """state.db may store these as TEXT; a tokens field that is a string breaks
            every downstream sum silently, so coerce, and leave an unparseable value
            alone rather than inventing one."""
            if v is None or isinstance(v, (int, float)):
                return v
            try:
                f = float(v)
            except (TypeError, ValueError):
                return v
            return int(f) if f.is_integer() else f

        for _k in ('message_count', 'tool_call_count', 'input_tokens', 'output_tokens',
                   'cache_read_tokens', 'cache_write_tokens', 'reasoning_tokens',
                   'api_call_count', 'started_at', 'last_activity_at',
                   'estimated_cost_usd', 'actual_cost_usd'):
            if _k in stats:
                stats[_k] = _num(stats[_k])
        # turns: the session's own api_call_count IS the turn count. `turns` has been a
        # hardcoded None on every proxy row since the field was added; this is the fact
        # it was waiting for.
        stats['turns'] = stats.get('api_call_count')
        # duration: measured from the session's own clock, only when both ends are
        # present (state.db stores epoch seconds).
        try:
            if stats.get('started_at') is not None and stats.get('last_activity_at') is not None:
                stats['duration_s'] = round(
                    float(stats['last_activity_at']) - float(stats['started_at']), 3)
        except (TypeError, ValueError):
            stats['duration_s'] = None
        # per-model split: what this session actually ran on, and how much of it.
        try:
            models = con.execute(
                'SELECT model, billing_provider, api_call_count, input_tokens, output_tokens '
                'FROM session_model_usage WHERE session_id = ? ORDER BY api_call_count DESC',
                (gateway_session_id,)).fetchall()
            stats['models'] = [{'model': m, 'provider': p, 'api_calls': c,
                                'tokens_in': ti, 'tokens_out': to} for m, p, c, ti, to in models]
        except Exception:  # noqa: BLE001
            stats['models'] = None
        stats['source'] = 'state.db'
        return stats
    except Exception:  # noqa: BLE001 — the ledger must never fail a served request
        return None
    finally:
        try:
            if con is not None:
                con.close()
        except Exception:  # noqa: BLE001, S110
            pass


_NOT_A_LANE = frozenset(('', 'none', 'unknown', 'n/a', 'null'))

#: TR-340: the router's OWN gate vocabulary. Text this router generated to
#: refuse a request (a no-hop resolve, an unsatisfiable rating, a missing
#: registry) is a ROUTING/POLICY outcome, not an upstream provider event, and it
#: must never reach the pair failure recorder.
#:
#: Measured live 2026-10-19 20:47-21:05Z: a gateway restart window produced
#: genuine 'connection refused' records AND every docs/readme resolve returned
#: this router's own 503 {"error": "no open hop for this request"} with
#: chain_length 0. The proxy recorded THAT text as an api_down failure on
#: whichever pair the ladder had been trying -- 22 pairs across 12 UNRELATED
#: providers and 5 provider-level breakers inside 17 minutes, while the hourly
#: probe simultaneously reported 22/28 providers OK and deepseek held a $453.98
#: balance. The router was gating traffic on its own failure response. TR-172's
#: identity guard could not stop this: the pairs it opened were REAL pairs, not
#: the `none` placeholder, so its `provider == 'none'` early return never fired.
_ROUTER_GENERATED_MARKERS = ('no open hop', 'no-hops', 'no hops',
                             'unservable-rating', 'registry-missing',
                             'no eligible model')


def _is_router_generated(reason: Any) -> bool:
    """True when the failure TEXT was produced by this router's own gate (TR-340).

    A 'no open hop' / no-hops / unservable-rating / registry-missing reason is
    the router declining to ROUTE -- evidence about the rating and the gates,
    never about the (provider, model) pair the ladder happened to be trying. Such
    a reason must not open a pair or a provider breaker, whatever identity the
    caller named.

    Fail-open and never raises: a classification predicate must not be able to
    fail a served request (see the module's fail-open contract).
    """
    try:
        if not reason:
            return False
        r = reason if isinstance(reason, str) else str(reason)
    except Exception:  # noqa: BLE001 -- a predicate must never raise
        return False
    r = r.lower()
    return any(m in r for m in _ROUTER_GENERATED_MARKERS)


#: TR-360: the GATEWAY's own concurrency limiter (scheduler max-concurrent)
#: answers an oversaturated gateway with HTTP 429 and a body that names the
#: gateway cap — measured live 2026-11: the scheduler saturated the gateway
#: (max-concurrent 10 == gateway cap 10) and FOUR provider breakers opened
#: while every provider was healthy. 'Too many concurrent runs (max 10)' is
#: a statement about THIS router's own shared gateway, never evidence about
#: the (provider, model) pair the ladder happened to be trying — the same
#: doctrine as _ROUTER_GENERATED_MARKERS (TR-340) one hop later. Matched by
#: _is_gateway_concurrency (normalised: case + whitespace runs), so a REAL
#: provider-side 429 with any other body still records exactly as before.
_GATEWAY_CONCURRENCY_MARKER = 'too many concurrent runs'

#: TR-360: the pair-scoped hop code _classify_hop_failure returns when the
#: upstream BODY (or the recorded reason) is the gateway's own concurrency
#: limiter. Not in HOP_FAILURE_REASONS and not in the shared taxonomy's
#: BLAST_RADIUS: it demotes neither a pair nor a provider — the same shape
#: as the TR-340 'none-generated' classification arm.
_HOP_GATEWAY_CONCURRENCY = 'gateway-concurrency'


#: TR-417 follow-up (measured 2026-12-09): the gateway's CALLER-CREDENTIAL
#: refusal. The classic proxy runs ROUTER_PROXY_AUTH=passthrough, so the key it
#: presents upstream is the CALLER's. A caller with a missing/stale key gets
#: HTTP 401 and a body naming the gateway's own credential check
#: ('Invalid gateway API key (API_SERVER_KEY)', type gateway_auth_error, code
#: gateway_auth_failed). That is the TR-360 shape one hop over: a statement
#: about THIS caller, never about the (provider, model) pair the ladder was
#: trying. Measured live: six pair breakers plus a minimax provider breaker
#: opened on that reason while the same proxy served 200 for the scheduler's
#: key and the probe reported those lanes OK.
_GATEWAY_AUTH_MARKERS = (
    'gateway_auth_error',
    'gateway_auth_failed',
    'invalid gateway api key',
)

#: The hop code _classify_hop_failure returns for a gateway caller-credential
#: refusal. Like _HOP_GATEWAY_CONCURRENCY it is not in HOP_FAILURE_REASONS and
#: not in the shared taxonomy's BLAST_RADIUS: it demotes neither a pair nor a
#: provider.
_HOP_GATEWAY_AUTH = 'gateway-auth'


def _is_gateway_auth(reason: Any) -> bool:
    """True when the failure TEXT is the gateway rejecting the CALLER key.

    Mirrors _is_gateway_concurrency (TR-360) and keeps the same contract: the
    marker is matched on normalised text (case + whitespace runs), a provider's
    own 401 ('Invalid API key', 'unauthorized') never matches, and the
    predicate never raises — a classification predicate must not be able to
    fail a served request.
    """
    try:
        if not reason:
            return False
        r = reason if isinstance(reason, str) else str(reason)
        norm = ' '.join(r.lower().split())
        return any(m in norm for m in _GATEWAY_AUTH_MARKERS)
    except Exception:  # noqa: BLE001 -- a predicate must never raise
        return False


def _is_gateway_concurrency(reason: Any) -> bool:
    """True when the failure TEXT is the gateway's own concurrency cap (TR-360).

    A 'Too many concurrent runs (max 10)' 429 is the shared gateway rejecting
    a request because the ROUTER saturated it — its blast radius is the
    gateway's slot pool, not the provider. Recording it as an api_down/
    429-capacity (provider, model) event self-poisoned the circuit store.
    Normalised before matching: case and whitespace runs (the body can be
    re-wrapped on the way through the envelope) never change the verdict, and
    nothing else is exempted — a provider-side 429 with a different body must
    still open its pair.

    Fail-open and never raises: a classification predicate must not be able to
    fail a served request (see the module's fail-open contract).
    """
    try:
        if not reason:
            return False
        r = reason if isinstance(reason, str) else str(reason)
        return _GATEWAY_CONCURRENCY_MARKER in ' '.join(r.lower().split())
    except Exception:  # noqa: BLE001 -- a predicate must never raise
        return False


#: Cache for the shared kind -> circuit-class table (router_circuit's
#: FAILURE_CLASS_MAP). A list-box (rebound in place, never reassigned) so the
#: hot path reads it without taking a module lock -- the same pattern the
#: fallback-session counter below uses.
_KIND_CLASS_CACHE = [None]


def _kind_circuit_class(kind: str) -> str:
    """The shared FAILURE_CLASS_MAP's class for a hop-failure KIND, else ''.

    TR-288/TR-190: ONE table decides a kind's blast radius. The kind vocabulary
    ('5xx-overloaded', '429-capacity', '402-no-credit', ...) is what the probe,
    the ladder and the circuit all speak, so a kind must never be re-classified
    by the prose branches below -- before TR-340 a '5xx-overloaded' kind (a
    transient capacity failure, SOFT in the shared table) fell through them to
    the HARD api_down.

    Lazy + cached + fail-open: an unavailable sibling module must stay
    indistinguishable from an unknown kind (both return '') so the caller falls
    through to the prose branches instead of failing a served request.
    """
    if _KIND_CLASS_CACHE[0] is None:
        table = {}
        try:
            import router_circuit as _rc
            table = {str(k).strip().lower(): v[0]
                     for k, v in _rc.FAILURE_CLASS_MAP.items()}
        except Exception:  # noqa: BLE001 -- never fail a request over this
            table = {}
        _KIND_CLASS_CACHE[0] = table
    return _KIND_CLASS_CACHE[0].get(kind) or ''


def _circuit_class(reason: Any) -> str:
    """Decide the failure CLASS, because the class decides the blast radius (TR-182).

    HARD (api_down 1800s / out_of_credit 14400s) opens a PROVIDER-WIDE breaker once >=3 of
    the same class land inside the class window, across any model of that provider; SOFT
    (overload 120s / quota_window 300s) gates only the (provider, model) pair.

    Every proxy failure used to be recorded with NO class, so all of them took the hard
    default: three slow hops or three rate-limited hops removed a whole provider for 30
    minutes. That is the mechanism measured in the 2026-09-25 lockup -- 65 failed rows
    became provider-wide breakers, then every chain was gated, then every request died as
    "no open hop". A timeout is not a provider outage, so it must not be recorded as one.

    TR-340: the SAME rule now covers the router's own gate text. 'no open hop for this
    request' -- the router declining to route -- took the api_down default too and opened
    provider-wide breakers across 12 unrelated providers (see _is_router_generated). A
    non-provider event may only ever buy the SOFT pair-scoped class, and _proxy_record
    refuses to record it at all. HARD stays reserved for a POSITIVE provider signal:
    'connection refused', a transport death, an upstream 4xx. TR-182's own pins in
    tests/test_proxy_circuit_hygiene.py ('', 'upstream down' -> api_down) are preserved.
    """
    r = (reason or '').lower()
    # TR-288/TR-190: when the reason IS one of the shared hop-failure kinds, the ONE
    # table decides (probe, ladder and circuit share this vocabulary).
    kind_class = _kind_circuit_class(r.strip())
    if kind_class:
        return kind_class
    # TR-340: the router's own gate text is not a provider event.
    if _is_router_generated(r):
        return 'overload'
    if any(t in r for t in ('timeout', 'timed out', 'idle', 'deadline', 'too slow')):
        return 'overload'
    if any(t in r for t in ('429', 'quota', 'rate limit', 'rate-limit', 'rate_limit')):
        return 'quota_window'
    return 'api_down'


def _demote_on_taxonomy(provider: Any, model: Any, code: Any, detail: str='') -> None:
    """TR-288: in-flight demotion from a taxonomy code, fail-open.

    The hourly probe learns a provider is out of credit or at its ceiling up
    to an hour late; an in-flight 402/429-quota auth failure is FRESH
    evidence and must gate the next resolve immediately. Two levels, decided
    by the taxonomy's blast radius:

      model-level  (429-capacity, 5xx-overloaded, timeouts, context length,
                    404/405) -> circuit record-failure for the (provider,
                    model) pair only; the provider's other models stay up.
      provider-level (429-quota-window, 402-no-credit, 401-403-auth) ->
                    circuit provider-wide demotion IMMEDIATELY (no 3-failure
                    threshold — the condition is account-wide the moment one
                    hop proves it) via --provider-hard, plus the router's own
                    quota gate so the quota/health gates see it too.
    """
    try:
        _p = (provider or '').strip()
        _m = (model or '').strip()
        if not _p or not _m or _p.lower() in _NOT_A_LANE or _m.lower() in _NOT_A_LANE:
            return
        # TR-360: the gateway's own concurrency cap demotes NOTHING. The
        # classify preflight hands this path _HOP_GATEWAY_CONCURRENCY, and a
        # legacy/taxonomy path can still carry the raw 'Too many concurrent
        # runs' text inside the detail -- both arms return here instead of
        # shelling out to router_circuit.py. The ledger row is still written;
        # only the circuit is left alone (same contract as the TR-340 guard).
        if (_HOP_GATEWAY_CONCURRENCY == str(code or '').strip().lower()
                or _is_gateway_concurrency(f'{code or ""} {detail or ""}')):
            return
        # Same contract on the credential axis (2026-12-09): the gateway refused
        # the CALLER key, so no provider evidence exists. Demote nothing.
        if (_HOP_GATEWAY_AUTH == str(code or '').strip().lower()
                or _is_gateway_auth(f'{code or ""} {detail or ""}')):
            return
        # TR-346: the provider's OWN reset instant, parsed from the FULL detail
        # (the reason passed to the circuit is truncated to 200 chars, and the
        # reset sentence can sit past that cut — that truncation is exactly how
        # a weekly-cap 429 kept being re-picked every 300s cooldown). Lazy +
        # fail-open: no parse -> today's conservative behaviour, unchanged.
        _stated_reset = None
        try:
            import router_circuit as _rc
            _stated_reset = _rc.parse_reset_at(f'{code} {detail or ""}')
        except Exception:  # noqa: BLE001 — demotion must never fail a request
            _stated_reset = None
        if router_hop_taxonomy.demote_provider(code):
            _args = ['record-failure', _p, _m,
                     '--provider-hard', '--class', 'out_of_credit']
            if _stated_reset:
                _args += ['--reset-at', _stated_reset]
            _args.append(f'{code} {detail or "provider-wide condition"}'[:200])
            _subprocess_text("router_circuit.py", _args)
            if code in ('429-quota-window', '402-no-credit'):
                # the plan-window quota gate is the surface the resolver's
                # quota/health gates already read — a weekly window is the
                # probe's own vocabulary (quota-state.json), so write it there
                # too. TR-346: when the failure stated its reset, the gate
                # expires exactly then; otherwise keep the conservative 24h
                # reset (the hourly probe's calibration is the authority that
                # clears it early).
                import router_quota
                # TR-117: resolve the state dir at CALL time. The circuit
                # write above is a SUBPROCESS (it inherits os.environ), but
                # this quota write is in-process and router_quota snapshots
                # ROUTER_STATE_DIR at import — so a caller that steered the
                # env after import (an isolation battery, measured 2026-11-03:
                # the TR-191 battery gated 'tr191-rl429' into the LIVE
                # ~/.hermes/model-router/quota-state.json) wrote the live
                # gate file while its circuit state went to tmp. Resolving
                # here makes the in-process write steer with the same env
                # the subprocess inherits; production resolves identically
                # (the env is set before any import).
                try:
                    import state_dir as _sd_mod
                    _quota_dir = _sd_mod.resolve_state_dir(script_file=__file__)
                except ImportError:  # live byte-copy not yet synced
                    _quota_dir = os.environ.get(
                        'ROUTER_STATE_DIR',
                        os.path.expanduser('~/.hermes/model-router'))
                router_quota.quota_set(
                    _p, f'TR-288 in-flight: {code} {detail}'[:200],
                    _stated_reset or
                    (datetime.datetime.now(datetime.UTC)
                     + datetime.timedelta(seconds=86400)).isoformat(timespec='seconds'),
                    state_dir_arg=_quota_dir)
        else:
            fclass = {'429-capacity': 'quota_window',
                      '404-405-route': 'api_down'}.get(code, 'overload')
            _args = ['record-failure', _p, _m, '--class', fclass]
            if _stated_reset:
                _args += ['--reset-at', _stated_reset]
            _args.append(f'{code} {detail or "hop failure"}'[:200])
            _subprocess_text("router_circuit.py", _args)
    except Exception:  # noqa: BLE001, S110 — demotion must never fail a request
        pass


def _proxy_record(provider: Any, model: Any, ok: Any, requirements: Any, reason: str='', latency_s: Any=None,
                  source: str='router-proxy', session_id: Any=None,
                  tokens_in: Any=None, tokens_out: Any=None, cost_usd: Any=None,
                  parent_session_id: Any=None, price_basis: Any=None,
                  cache_read_tokens: Any=None, cache_write_tokens: Any=None,
                  tokens_reasoning: Any=None, gateway_session_id: Any=None,
                  route_outcome: Any=None, failure_reason: Any=None, hops_attempted: Any=None,
                  served_by_hop: Any=None, max_hops: Any=None, complexity_source: Any=None,
                  degrade_reason: Any=None, steps: Any=None, chain_evidence: Any=None,
                  classifier_evidence: Any=None, attempts: Any=None,
                  prompt_chars: Any=None, prompt_sha: Any=None, session_stats: Any=None,
                  caller_session_key: Any=None, deadline: Any=None,
                  lane_class: Any=None, lane_class_source: Any=None) -> None:
    """One outcome row per attempt + breaker evidence (best effort, fail-open).

    TR-071: `source` is the DRIVER identity when the caller declared one
    (`x-router-caller`, see drivers/ and SPEC-PROXY-DRIVERS §2). Before this, the
    row was always stamped 'router-proxy', so a proxied hermes session was
    indistinguishable from any other anonymous proxy traffic — the caller could
    not be attributed, which is the whole point of wiring a host to the proxy.
    Default stays 'router-proxy' for undeclared callers, so nothing silently
    changes class.

    `wall_time_s` is the failing hop's latency on failure and the TOTAL ladder
    time on success (see proxy_chat), so the row means "time to get an answer".
    """
    try:
        # TR-377: one increment per finished proxy request — the proxy's own
        # /metrics view (spec §3.1). Same fail-open contract as the row.
        router_prometheus.note_proxy_request(route_outcome, source,
                                             lane_class)
        import router_outcomes as ro
        row = {'source_system': source,
               'session_id': session_id or f'proxy-{time.time()}',
               'parent_session_id': parent_session_id,
               'provider': provider, 'model': model,
               # The store contract lists `complexity` AND `required_categories`
               # (the latter is the matrix). Proxy rows only ever carried the
               # richer pair (matrix + sig), so a row read through the documented
               # STORE_FIELDS came up short; the alias is filled from the same
               # matrix rather than invented.
               'complexity': requirements.get('matrix'),
               # TR-REV-20261005-3 follow-through: when there is NO matrix (a
               # declared profile — no rating ran), the levels the chain was
               # admitted on live in requirements['levels'] (resolved through
               # router_outcomes.required_levels above). The row and the
               # envelope can never disagree: alias the levels, never None on
               # a seeded host. A PRESENT matrix (classifier or floor) still
               # wins — that dict is the per-category evidence.
               'required_categories': (requirements.get('matrix')
                                       if requirements.get('matrix') is not None
                                       else requirements.get('levels')),
               'complexity_sig': requirements.get('complexity_sig'),
               'profile_id': requirements.get('profile_id'),
               'turns': None,
               # TR-172: the SESSION's own accounting (its turn count, cumulative
               # tokens, duration, tool calls, cost) fetched from the gateway's
               # state.db, because the reply only carries per-request usage plus a
               # session-id header. Deliberately NOT folded into `turns`: that field
               # already means the accumulated turns of THIS ledger row, and two
               # different quantities under one name is how a column stops being
               # trustworthy.
               'session': session_stats,
               # TR-143: steps used to be the constant 1 on every row, so a
               # task that needed four fallback hops and one that answered
               # first-try were the same row. Real step count (the ladder
               # attempts this request made) is what makes the average
               # meaningful.
               'steps': steps if steps is not None else 1,
               'tokens_in': tokens_in, 'tokens_out': tokens_out,
               # Meters the proxy was blind to until TR-143: the economics of a
               # long agent turn are mostly cache reads.
               'cache_read_tokens': cache_read_tokens,
               'cache_write_tokens': cache_write_tokens,
               'tokens_reasoning': tokens_reasoning,
               'cost_usd': cost_usd, 'wall_time_s': latency_s, 'success': ok,
               # Which price basis produced cost_usd (list vs plan-offset), so a
               # reader can tell a cheap lane from a plan lane without guessing.
               'price_basis': price_basis,
               # The Hermes session this call ran under, when the driver could
               # report it: the join key back to state.db (TR-129/TR-145).
               'gateway_session_id': gateway_session_id or None,
               # served | failed | no-hops — the row says which door it came out
               # of, and a failure carries its reason CODE, not just prose.
               'route_outcome': route_outcome,
               'failure_reason': failure_reason,
               'hops_attempted': hops_attempted, 'served_by_hop': served_by_hop,
               'max_hops': max_hops, 'complexity_source': complexity_source,
               'degrade_reason': degrade_reason,
               # TR-163: the OPTION CHAIN, the gate evidence, and the rating's own
               # explanation. Without these the row could say a request was served from
               # hop 3 but not what hops 1-2 were or why they were skipped, and a
               # 'no-hops' row could not say why nothing was eligible — which is exactly
               # the question the 2026-09-26 incident needed answered from disk.
               'chain': (chain_evidence or {}).get('chain'),
               'chain_length': (chain_evidence or {}).get('chain_length'),
               'chain_truncated': (chain_evidence or {}).get('chain_truncated'),
               'exclusions': (chain_evidence or {}).get('exclusions'),
               'exclusions_truncated': (chain_evidence or {}).get('exclusions_truncated'),
               'skipped_hops': (chain_evidence or {}).get('skipped_hops'),
               # TR-191: WHICH authority produced the skip count — the resolver's
               # own count ('resolver') or a count derived from the exclusions
               # ('derived-from-exclusions'). _chain_evidence always computes it,
               # but the fixed projection above dropped it, so the row could not
               # say whether a skip count and its detail disagreed by design or
               # by accident. Same key the envelope already carries.
               'skipped_hops_source': (chain_evidence or {}).get('skipped_hops_source'),
               # TR-189/TR-184: the DETAIL and the truncation flag were computed by _chain_evidence and
               # dropped here, so a live row carried the count and its source but not WHICH positions were
               # skipped - the exact intent of TR-158/TR-184, half-delivered. Same projection bug class as
               # skipped_hops_source, found by the write-path isolation test (TR-191) in the first instance.
               'skipped_hops_detail': (chain_evidence or {}).get('skipped_hops_detail'),
               'skipped_hops_truncated': (chain_evidence or {}).get('skipped_hops_truncated'),
               'first_attempt_hop': (chain_evidence or {}).get('first_attempt_hop'),
               'gate': (chain_evidence or {}).get('gate'),
               'classifier': classifier_evidence,
               'attempts': attempts,
               # A HASH and a length, never the prompt text.
               'prompt_chars': prompt_chars, 'prompt_sha': prompt_sha,
               # TR-173: the caller's own X-Hermes-Session-Key — for the
               # scheduler, the TICK the call served — validated with the same
               # rules as the forwarded header. null = the caller sent no key
               # (or one the gateway itself would reject); never a placeholder.
               # This is the per-task join key the ledger was missing: one line
               # names the tick AND the lane/cost facts already on the row.
               'caller_session_key': caller_session_key,
               # TR-344: WHICH rated lane family this request belonged to
               # (qa | releng | docs | readme | review | foreman | primary). A
               # scheduler tick that dies on an unservable rating could not be
               # told apart from a gateway outage once the row landed, and the
               # fleet concentrated those failures in -qa/-releng lanes. The
               # class is the caller's own declaration (x-router-lane /
               # x-router-project) or the resolver's census verdict; NULL plus
               # its source means no lane identity reached this layer — never
               # an invented 'primary'.
               'lane_class': (lane_class if isinstance(lane_class, str)
                              and lane_class.strip() else None),
               'lane_class_source': (lane_class_source
                                    if isinstance(lane_class_source, str)
                                    else None),
               # TR-264: the deadline verdict on EVERY row (criterion A/C).
               # Undeclared reads {'declared': False, 'declared_s': None,
               # 'declared_reason': 'caller declared no deadline headers', ...} —
               # a null with its reason, never a bare null (fleet convention).
               'deadline': deadline if isinstance(deadline, dict) else {
                   'declared': False, 'declared_s': None,
                   'declared_reason': 'caller declared no deadline headers',
                   'mode': None, 'mode_reason': 'not declared',
                   'applied_s': None, 'applied_reason': 'no declared budget',
                   'hop_budget_s': None, 'layer': 'router-proxy',
                   'aligned': True, 'stricter_reason': None,
                   'caller_name': None},
               'task_label': reason[:200] or None, 'ts': time.time()}
        if parent_session_id:
            # Accumulate: one row per (source_system, session, model) that grows as
            # the session's steps land, so the task's tokens/cost/steps stay
            # associated with the session the caller declared. Also fixes the
            # O(store) scan the bulk append path did on every proxied hop.
            ro.accumulate_row(ro.outcomes_path(), row)
        else:
            ro.append_row_fast(ro.outcomes_path(), row)
    except Exception:  # noqa: BLE001, S110
        pass
    try:
        _p = (provider or '').strip()
        _m = (model or '').strip()
        if route_outcome in ('rejected', 'no-hops') or (source == 'router-proxy' and provider == 'none'):
            # TR-172: router-generated refusals and no-hop outcomes must never open
            # a provider-wide breaker from the router's own failure response.
            return
        if _is_router_generated(reason):
            # TR-340: the gate's own VERDICT TEXT is not an upstream event, and the
            # TR-172 guard above only covers the placeholder `none` identity. When a
            # REAL pair carried router text -- the live 2026-10-19 arm, where the
            # failed hop's payload echoed this router's 503 'no open hop for this
            # request' -- the pair was opened for 30m and, at 3 in the class window,
            # took its whole provider with it: 22 pairs / 12 providers / 5 provider
            # breakers in 17 minutes while the probe reported 22/28 providers OK. A
            # routing/policy outcome says nothing about the provider, so it opens
            # nothing. The ledger row (above) is still written -- only the circuit
            # is left alone.
            return
        if _is_gateway_concurrency(reason):
            # TR-360: the GATEWAY's own concurrency limiter is not provider
            # health either. The scheduler saturated the shared gateway
            # ('Too many concurrent runs (max 10)') and every saturated pair's
            # 429 was recorded as api_down/quota events on healthy (provider,
            # model) pairs, until FOUR provider-level breakers opened. As with
            # TR-340 the ledger row above is still written; the circuit hears
            # nothing. A 429 with any OTHER body is NOT matched here and still
            # records exactly as before.
            return
        if _is_gateway_auth(reason):
            # Same doctrine on the credential axis (measured 2026-12-09): the
            # passthrough key was refused BY THE GATEWAY ('Invalid gateway API
            # key (API_SERVER_KEY)'). Six pair breakers and a provider breaker
            # opened on that reason while the same proxy served 200 for the
            # scheduler's key — the caller's key was the fault, not the lanes.
            # Ledger row kept, circuit untouched. A provider 401 with its own
            # body ("Invalid API key") does NOT match and still records.
            return
        if _p.lower() in _NOT_A_LANE or _m.lower() in _NOT_A_LANE:
            # TR-182: a router-internal outcome is NOT a provider event. The no-hops row
            # calls _proxy_record('none', 'none', ...) with the router's own error string
            # as the reason, and this branch shelled out unchanged -- so it opened a
            # breaker for a provider called `none` whose reason read "no open hop for
            # this request". Observed live in circuit-state.json (open_until in the
            # future), i.e. the router was gating traffic on its own failure text.
            pass
        elif ok:
            _subprocess_text("router_circuit.py", ['record-success', _p, _m])
        else:
            _subprocess_text("router_circuit.py",
                             ['record-failure', _p, _m,
                              '--class', _circuit_class(reason),
                              reason or 'transport failure'])
    except Exception:  # noqa: BLE001, S110
        pass


#: Fallback-identity uniqueness state (INT-CI-20260927-01): a process-local
#: counter (list-box: rebound in place, never reassigned) under a lock, so two
#: requests in one millisecond still get distinct ids. The uuid4 fragment is
#: the belt to the counter's suspenders (fork/multi-process safety).
_FALLBACK_SESSION_SEQ = [0]
_FALLBACK_SESSION_LOCK = threading.Lock()


def _fallback_proxy_session_id(source_system: Any, _clock: Any=None, _uuid4: Any=None,
                               _lock: Any=None) -> str:
    """Identity for a request whose caller declared NO session.

    Was ``f'{source_system}-{int(time.time() * 1000)}'``: two requests inside
    the same millisecond collided, and the store's bounded-tail dedupe
    (same source_system + session_id + model) silently swallowed the second
    row (CI 36301868291). Uniqueness is now carried by a process-local counter
    under a lock plus a uuid4 fragment; the epoch-ms stamp is kept FIRST so the
    id still sorts by time in the ledger. The seam parameters are resolved
    LATE (None -> module-level clock/uuid) so a test that freezes
    ``rsrv.time.time`` moves the stamp the same way it moves every other
    clock read in this module (tests/test_proxy_metering.py).

    The DECLARED-session id (``<caller>:<x-router-session>``) is a different
    surface with accumulation semantics and is NOT built here.
    """
    if _clock is None:
        _clock = time.time                   # late-bound: a frozen test clock applies
    if _uuid4 is None:
        _uuid4 = uuid.uuid4
    if _lock is None:
        _lock = _FALLBACK_SESSION_LOCK
    with _lock:
        n = _FALLBACK_SESSION_SEQ[0] + 1
        _FALLBACK_SESSION_SEQ[0] = n
    return f'{source_system}-{int(_clock() * 1000)}-{n:04d}-{_uuid4().hex[:8]}'


def proxy_chat(path: Any, body: Any, headers: Any, max_hops: Any=None, upstream: Any=None):
    """TR-172 admission-bounded entry point for every proxied request.

    Bounds in-flight work and queue depth, and REFUSES with 429 when both are full —
    a deliberate answer with a ledger row, never a silent drop. Measured reason this
    exists (2026-09-25 incident): the scheduler bounds work by accepted slots and its
    own failure retry is bounded and backed off, so a failing call cost it almost
    nothing; on THIS side every attempt was accepted and spent an upstream model call,
    so a broken path multiplied instead of shedding load until the gateway saturated.

    Callers that stream (/v1/responses) and callers inside the process (tests) both
    come through here, so admission applies to every proxied request whatever the shape.
    """
    try:
        with _admission():
            return _proxy_chat_inner(path, body, headers, max_hops=max_hops, upstream=upstream)
    except _ProxyOverloaded as exc:
        hdrs = {k.lower(): v for k, v in (headers or {}).items()}
        session_id = hdrs.get('x-router-session') or _fallback_proxy_session_id('router-proxy')
        reason = f'proxy overloaded: {exc}'
        refusal_key = None                   # bound even if the block below fails
        try:
            # TR-173: headers ARE in scope on this exit, so the caller's key is
            # honestly available and lands on the refusal row too (validated by
            # the same rules; an invalid value stays off the ledger).
            refusal_key, _refusal_key_err = _caller_session_key(headers)
            _proxy_record('none', 'none', False, {}, reason=reason, latency_s=0.0,
                          source='router-proxy', session_id=session_id,
                          caller_session_key=refusal_key,
                          route_outcome='rejected', failure_reason='overloaded',
                          hops_attempted=0, max_hops=0, steps=0)
        except Exception:  # noqa: BLE001, S110 — a refusal must still be answerable
            pass
        retry_s = 5
        # TR-264: even the refusal carries the deadline verdict — the caller
        # learns whether its declared budget was honoured (it was: nothing was
        # served against it) without reading the body.
        try:
            _dl_hdrs = {str(k).strip().lower(): v for k, v in (headers or {}).items()}
            _dl_d, _dl_p = _parse_caller_deadline(_dl_hdrs)
            _dl_declared_b = _deadline_declared(_dl_d)
        except Exception:  # noqa: BLE001 — a refusal must still be answerable
            _dl_declared_b = False
        return 429, {
            'error': reason,
            'retry_after_s': retry_s,
            '_router': {
                'outcome': 'rejected', 'failure_reason': 'overloaded',
                'retry_after_s': retry_s, 'admission': _admission_stats(),
                'session_id': session_id, 'terminal_reason': reason,
                'caller_session_key': refusal_key,
                'note': ('admission refused: the proxy bounds work in flight and queue depth, '
                         'and refuses rather than accepting a load it cannot serve'),
                'usage': None, 'cost_usd': None,
                # TR-264: the refusal deadline block mirrors the caller's
                # declaration — declared=True when headers declared (nothing
                # was served against the budget, so applied_s=None with that
                # reason); declared=False with its own reason otherwise.
                'deadline': ({'declared': True,
                              'declared_s': _dl_d.get('budget_s'),
                              'mode': _dl_d.get('mode') or 'idle',
                              'applied_s': None,
                              'applied_reason': 'request refused before any '
                                                'hop ran; budget untouched',
                              'hop_budget_s': None,
                              'layer': 'router-proxy',
                              'aligned': True, 'stricter_reason': None,
                              'caller_name': _dl_d.get('name'),
                              **({'problems': _dl_p} if _dl_p else {})}
                             if _dl_declared_b else
                             _no_deadline('request refused before any hop '
                                          'ran; caller declared no deadline')),
            }}


def _proxy_chat_inner(path: Any, body: Any, headers: Any, max_hops: Any=None, upstream: Any=None):
    """TR-067 Path B implementation. Never raises: any internal failure returns a
    shaped error with the ladder trail (fail-open, the caller is a live client)."""
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    body = body if isinstance(body, dict) else {}
    # TR-264: READ the caller-declared deadline once, at entry, fail-open. Any
    # dropped header is named in `dl_problems` (a null never stands without a
    # reason) and the request proceeds with what survived.
    dl_declared, dl_problems = _parse_caller_deadline(headers)
    dl_declared_b = _deadline_declared(dl_declared)
    # TR-071: a DRIVER may declare itself so proxied attempts are attributed to
    # it instead of landing as anonymous 'router-proxy' traffic. Validated
    # against the driver registry, so a typo or a random header value cannot
    # invent a source_system; an unknown value degrades to 'router-proxy' with
    # the reason visible in the envelope.
    caller = (headers.get('x-router-caller') or '').strip()
    caller_problems = []
    if caller:
        try:
            # TR-202: realpath — through the live ~/.hermes/scripts symlink the
            # abspath form resolved a drivers/ dir that does not exist.
            sys.path.insert(0, os.path.join(
                os.path.dirname(os.path.realpath(__file__)), 'drivers'))
            import drivers
            if caller not in drivers.list_drivers():
                caller_problems.append(
                    f'unknown caller {caller!r}; attributed as router-proxy')
                caller = ''
        except Exception as exc:  # noqa: BLE001 — never fail a live request here
            caller_problems.append(f'caller lookup failed: {str(exc)[:120]}')
            caller = ''
    source_system = caller or 'router-proxy'
    # TR-173: read the caller's X-Hermes-Session-Key ONCE, validated by the
    # same rules the forwarded header answers to (`_hermes_session_key_error`).
    # The chat path never rejected this header and fail-open stays — but a
    # value the gateway itself would reject is never persisted either; the
    # drop is named in the envelope's `problems` (reason visible, never
    # silent). No key at all stays (None, None): the row's field is null.
    caller_session_key, caller_key_error = _caller_session_key(headers)
    if caller_key_error:
        caller_problems.append(
            f'caller X-Hermes-Session-Key not persisted: {caller_key_error}')
    # TR-074/TR-075: normalize `role:developer` -> `role:system` BEFORE the walk.
    # A payload the upstream rejects must not burn every hop, and the rewrite is
    # the same for all five drivers (spec §1: one place, not five).
    body, dev_rewrites = _normalize_developer_role(body, headers)
    try:
        hops = int(headers.get('x-router-max-hops') or
                   os.environ.get('ROUTER_PROXY_MAX_HOPS') or (max_hops or 3))
    except (TypeError, ValueError):
        hops = 3
    if dl_declared.get('max_hops') is not None:
        # TR-264: X-Caller-Max-Hops is an ALIAS into the existing hops
        # decision — it steers the same knob, it never creates a second one.
        try:
            hops = int(dl_declared['max_hops'])
        except (TypeError, ValueError):
            dl_problems.append('x-caller-max-hops: non-integer value dropped')
    source, requirements = _proxy_requirements(body, headers, path)
    # TR-352: explicit model selection is carried separately from the OpenAI
    # body model hint. It must survive into the resolver so an unavailable
    # request cannot be replaced by the normal price-ordered head.
    requested_model = _requested_model(body, headers, requirements)
    if requested_model and isinstance(requirements, dict):
        requirements = {**requirements, 'requested_model': requested_model}
    # TR-163: one measurement per request, reused by every row this request writes.
    _prompt_stats = _prompt_evidence(body)
    # TR-142: the envelope states the LEVELS that admitted the served lane, resolved
    # through the one authority (router_outcomes.required_levels) rather than being
    # re-derived here. None when the levels are genuinely unknown (an unrated prompt
    # with no profile) — never an invented set.
    if isinstance(requirements, dict) and not requirements.get('levels'):
        try:
            import router_outcomes as _ro_levels
            requirements['levels'] = _ro_levels.required_levels(
                profile_id=requirements.get('profile_id'),
                matrix=requirements.get('matrix'))
        except Exception:  # noqa: BLE001 — advisory evidence, never fatal
            requirements['levels'] = None
    if source in ('classifier', 'default') and not (requirements.get('matrix') or {}):
        # An empty matrix is a SUCCESSFUL rating that says "this prompt presses no
        # category": any lane can serve it, so the chain must be built from a FLOOR
        # requirement set (every category at the scale minimum). That yields the full
        # eligible pool sorted by effective price, which puts the cheapest capable lane
        # first. Probed: P0_FORE -> 16 lanes, head $0.108/M; a lenient requirement -> 166
        # lanes, head $0.000/M (a free lane).
        #
        # This branch used to substitute P0_FORE, the PRICIEST profile, so "needs
        # nothing" was billed as "needs the best": on live rows, degraded calls averaged
        # $0.0654 against $0.0278 for rated calls, on a median of 10 output tokens.
        #
        # TR-139: a rating FAILURE (source 'default' — classifier call failed, JEV
        # failed, or the parse failed) now takes the SAME cheap floor chain instead of
        # falling into P0_FORE. The source stamp stays 'default' (the row still reads as
        # an unrated request) and the degrade is named as the FIRST problem, so
        # degrade_reason carries 'unrated -> fail-cheap' and the rate is countable from
        # the ledger alone.
        cats = _registry_categories()
        # TR-139: a HONOURED override is already stamped on requirements — the named
        # profile's own requirement set drives the chain (a floor matrix would only
        # dilute it), so it is kept, never rebuilt.
        override_profile = requirements.get('profile_id') if source == 'default' else None
        if cats and not override_profile:
            if source == 'classifier':
                source = 'classifier-empty'
                degrade_entry = ('empty matrix -> no category pressurised: floor '
                                 'requirements, cheapest eligible lane')
            else:
                degrade_entry = 'unrated prompt -> fail-cheap floor requirements (TR-139)'
            requirements = {**requirements, 'profile_id': None,
                            'matrix': {c: -5 for c in cats},
                            'problems': (requirements.get('problems') or []) +
                                        [degrade_entry]}
        elif override_profile:
            requirements = {**requirements, 'problems': (requirements.get('problems') or []) +
                                        [(f'unrated prompt -> operator override profile '
                                          f'{override_profile} (TR-139)')]}
        elif source == 'classifier':
            # No category list available: keep the old, visible fall-back rather than
            # guess a scale.
            source = 'classifier-empty'
            requirements = {**requirements, 'profile_id': 'P0_FORE',
                            'problems': (requirements.get('problems') or []) +
                                        [('empty matrix -> default profile P0_FORE '
                                          '(registry categories unreadable)')]}
        else:
            # TR-139 last resort: a FAILURE with no floor set available (registry
            # categories unreadable) and NO honoured override — an override is
            # honourable exactly when the profile list is readable, and then it was
            # already stamped at the rating step (the branch above keeps it). So this
            # arm is the one place P0_FORE may still appear, explicitly named.
            requirements = {**requirements, 'profile_id': 'P0_FORE',
                            'problems': (requirements.get('problems') or []) +
                                        [('unrated prompt -> floor set unavailable (registry '
                                          'categories unreadable); degrading to P0_FORE as '
                                          'last resort (TR-139)')]}
    lane_hint = _lane_hint(headers)  # TR-344: the caller's own lane identity
    resolved = _proxy_chain(requirements, sort_spec=headers.get('x-router-sort'),
                            window_h=headers.get('x-router-window-h'),
                            lane=lane_hint)
    if isinstance(resolved, dict) and resolved.get('choice_required'):
        # No upstream call and no ladder fallback: the caller explicitly chose
        # an unavailable capability, so it must choose another one.
        return 409, {
            **resolved,
            '_router': {
                'status': 'choice_required',
                'requested_model': resolved.get('requested_model'),
                'missing_capability': resolved.get('missing_capability'),
                'resolution': resolved.get('resolution') or {},
            },
        }
    chain = resolved.get('chain') or []
    resolution_skips = _resolution_skips(resolved)
    if resolution_skips:
        resolved['resolution_skips'] = resolution_skips
    # TR-081: the ladder must be SELF-AUDITING. The resolver filters gated lanes
    # before the proxy ever sees the chain, so a caller can be served at hop 4
    # (e.g. $1.52/M) while the registry's own chain head was 18x cheaper — and
    # nothing in the response explained it. Pass the skip evidence through and
    # count what was never attempted.
    try:
        exclusions = resolved.get('exclusions') or []
        if not isinstance(exclusions, list):
            exclusions = []
    except Exception:  # noqa: BLE001 — a malformed resolver must not break the proxy
        exclusions = []
    try:
        gate_reasons = resolved.get('gate_reasons') or []
        if not isinstance(gate_reasons, list):
            gate_reasons = []
    except Exception:  # noqa: BLE001
        gate_reasons = []
    # skipped_hops = chain entries the walk will not reach because it is bounded
    # by max_hops. (Hops gated BEFORE the chain was built are not chain entries
    # at all; they are named in `exclusions` with their `why`.) Honest count:
    # only entries that exist in the chain and exceed the bound.
    attempted_bound = max(0, min(len(chain), hops))
    # TR-136: the ladder clock and the session identity are needed by EVERY exit
    # from this function — including the early "nothing eligible" return, which
    # used to leave the caller with no session id and no wall time at all. They
    # are derived here (both are pure functions of the headers and the clock)
    # rather than duplicated at each return.
    ladder_t0 = time.time()
    # Both are pure functions of the headers, so they move up with the clock: the
    # early "nothing eligible" exit needs them too (TR-136).
    declared_session = (headers.get('x-router-session') or '').strip()[:200]
    parent_session_id = declared_session or None
    session_id = (f'{source_system}:{declared_session}' if declared_session
                  else _fallback_proxy_session_id(source_system))

    # TR-264: the clock the deadline arithmetic charges against — the
    # declared budget starts spending the moment this layer accepted the
    # request, not when the first hop leaves.
    dl_t0 = time.time()

    def _dl_deadline(elapsed_s: Any, dl: Any, problems: Any=None):
        """TR-264: the ledger deadline block for one exit.

        Undeclared: every null names its reason (declared_reason /
        applied_reason), never a bare null. Declared: applied_s is this
        layer's budget for the FINAL answer (the whole ladder), aligned is
        True unless the ladder forced a stricter budget, and stricter_reason
        carries the ladder's excuse. Elapsed time may keep the applied budget
        below the declared remaining — that is arithmetic (time already
        spent), not strictness, and is named as such.
        """
        if not dl_declared_b:
            reason = 'caller declared no deadline headers'
            blk = _no_deadline(reason)
            if problems:
                blk['problems'] = problems
            return blk
        declared_total = dl['declared_s']
        applied = dl['hop_budget_s']
        stricter = dl.get('stricter_reason')
        remaining_declared = max(0.0, float(declared_total)
                                 - float(elapsed_s or 0.0)
                                 - float(dl.get('margin_s') or 0.0))
        if not stricter and applied + 1e-9 < remaining_declared:
            stricter = (f'time already charged: {float(elapsed_s or 0.0):g}s elapsed '
                        f'+ {float(dl.get("margin_s") or 0.0):g}s margin against the '
                        f'declared {float(declared_total):g}s total')
        return {'declared': True, 'declared_s': float(declared_total),
                'mode': dl['mode'],
                'applied_s': float(applied),
                'layer': 'router-proxy',
                'aligned': stricter is None,
                'stricter_reason': stricter,
                'idle_budget_s': dl.get('idle_budget_s'),
                'margin_s': float(dl.get('margin_s') or 0.0),
                'elapsed_s': float(elapsed_s or 0.0),
                'remaining_declared_s': remaining_declared,
                'caller_name': dl_declared.get('name'),
                **({'problems': problems} if problems else {})}

    def _dl_echo(dl: Any, elapsed_s: Any, problems: Any=None):
        """TR-264: the response ECHO — the client-facing reply stamps what
        this layer actually applied (criterion E), never what it guessed."""
        h = {'X-Applied-Layer': 'router-proxy', 'X-Applied-Declared':
             'true' if dl_declared_b else 'false'}
        if dl_declared_b:
            h['X-Applied-Deadline-Mode'] = str(dl.get('mode') or 'idle')
            h['X-Applied-Budget-S'] = f"{float(dl['declared_s']):.6f}"
            h['X-Applied-Hop-Budget-S'] = f"{float(dl['hop_budget_s']):.6f}"
            if dl.get('stricter_reason'):
                h['X-Applied-Stricter-Than-Caller'] = str(dl['stricter_reason'])[:400]
        if problems:
            h['X-Router-Deadline-Problems'] = '; '.join(problems)[:400]
        return h

    meta = {'complexity_source': source, 'requirements': requirements,
            'sort': resolved.get('sort'), 'chain_length': len(chain),
            'max_hops': hops, 'ladder': [],
            'first_attempt_hop': (chain[0].get('hop') if chain else None),
            'skipped_hops': max(0, len(chain) - attempted_bound),
            'exclusions': exclusions, 'gate_reasons': gate_reasons,
            'degrade_reason': (requirements.get('problems') or [None])[0],
            'caller': source_system,
            'developer_role_rewrites': dev_rewrites,
            # TR-138: disclose the budget MODE, because "the hop timed out" means
            # something different under a wall clock than under an idle watch.
            'stream_hops': _stream_hops_enabled(),
            'idle_budget_s': _proxy_idle_budget_s(),
            'wall_ceiling_s': _proxy_wall_ceiling_s(),
            # TR-264: the deadline verdict rides the envelope too, so a caller
            # reads it without joining the ledger. Stamped by EVERY exit below
            # via meta['deadline'] = ...; absent is impossible.
            'deadline': _dl_deadline(0.0, _derive_deadline_budget(
                dl_declared, False, elapsed_s=0.0)),
            'problems': list(caller_problems),
            'fallback_policy': 'degraded-wall-cap',
            'degraded_wall_s': _proxy_degraded_wall_s()}
    if dev_rewrites:
        # never silent: the caller's payload was adjusted
        meta['problems'].append(
            f'normalized {dev_rewrites} role:developer message(s) -> system '
            f'(reference provider compat; x-router-developer-role: preserve to keep)')
    if not chain:
        meta['gate'] = resolved.get('gate')
        meta.pop('fallback_policy', None)
        meta.pop('degraded_wall_s', None)
        # TR-235: attribute the empty chain BEFORE the row is written. When the
        # resolver's own provenance says registry.json is MISSING, the row and
        # the body must say 'registry-missing', not a bare 'no-hops' — the
        # 2026-09-28 incident produced hundreds of bare no-hops rows (no chain,
        # no cost, no session) with nothing anywhere naming the actual cause.
        # Fail-open preserved: the attribution only relabels the REASON; the
        # outcome vocabulary, the status code and the envelope shape are
        # untouched, and a non-missing empty chain keeps 'no-hops' byte-for-byte.
        try:
            registry_missing = _resolve_registry_missing(resolved)
        except Exception:  # noqa: BLE001 — a shape surprise is not a crash
            registry_missing = False
        if registry_missing:
            failure_reason = 'registry-missing'
            error_msg = ('registry.json missing on the serving host — every '
                         'resolve falls back to the committed sample tables, so '
                         'no hop is eligible. Run scripts/router_seed.py to '
                         'generate it (then restart or wait for the freshness '
                         'cron).')
            print('router_proxy: REGISTRY MISSING — serving no-hops '
                  '(registry-missing); fix: run scripts/router_seed.py',
                  file=sys.stderr)
        else:
            failure_reason = 'no-hops'
            error_msg = 'no open hop for this request'
        # TR-194: the incident proximate trigger — an UNSATISFIABLE rating (nothing
        # eligible in the registry at all) used to land as a bare `no-hops` row,
        # indistinguishable from "eligible lanes existed and the gates excluded
        # them all". Name the difference on the failure_reason plane, exactly as
        # TR-235 did for the registry-missing arm: `route_outcome` stays 'no-hops'
        # (the vocabulary the ledger's no-hops-rate baseline counts — TR-195), the
        # envelope shape is untouched, and every other no-hops keeps 'no-hops'
        # byte-for-byte. The naming claims only what the resolver payload
        # POSITIVELY says (its structured error doc); a chainless payload without
        # that doc is not evidence of anything and keeps the plain reason. The
        # rating evidence on this row (required_categories + complexity_source,
        # via _proxy_record) is the OTHER half of the fix: the falsifier's
        # SERVED-DEGRADED arm reads it.
        if not registry_missing and _resolver_had_no_eligible_hop(resolved):
            failure_reason = 'unservable-rating'
            error_msg = ('no eligible model for this rating in the registry and no '
                         'fallback lane could serve (requirements_unmet: the rating '
                         'outruns the fleet — see TR-185)')
        # TR-344: the row already names the CLASS ('unservable-rating', TR-194);
        # what it could not say is WHICH rated lane family starved, so a
        # supervisor tick could not tell routing starvation from a gateway
        # outage and could not see that -qa/-releng carried the damage. The
        # resolver's census verdict wins (it keyed the counter); else the
        # caller's own declaration. A plain gating no-hops with NO declaration
        # stamps nothing: 'primary' is a claim about a lane family, and
        # inventing it for an undeclared caller would be a guess on the row.
        _row_lane_class = None
        _row_lane_source = None
        if failure_reason == 'unservable-rating':
            _row_lane_class = (resolved.get('lane_class')
                               if isinstance(resolved.get('lane_class'), str)
                               else _lane_class_of(lane_hint))
            _row_lane_source = (resolved.get('lane_class_source')
                                if isinstance(resolved.get('lane_class_source'), str)
                                else ('declared' if lane_hint
                                      else 'default-no-lane-hint'))
        elif lane_hint:
            _row_lane_class = _lane_class_of(lane_hint)
            _row_lane_source = 'declared'
        # TR-136: this is the OTHER blind exit — it returns before the ladder, so
        # it needs the same envelope or a caller cannot tell it apart from a
        # transport death.
        # TR-264: the deadline verdict is stamped on this exit too — declared
        # or not, the caller gets the echo headers and the row gets the block.
        dl = _derive_deadline_budget(dl_declared, False,
                                     elapsed_s=time.time() - dl_t0)
        meta['deadline'] = _dl_deadline(time.time() - dl_t0, dl,
                                        problems=list(dl_problems))
        _proxy_record('none', 'none', False, requirements,
                      reason=error_msg,
                      latency_s=round(time.time() - ladder_t0, 3), source=source_system,
                      session_id=session_id, parent_session_id=parent_session_id,
                      caller_session_key=caller_session_key,
                      route_outcome='no-hops', failure_reason=failure_reason,
                      hops_attempted=0, max_hops=hops, complexity_source=source,
                      degrade_reason=(requirements.get('problems') or [None])[0],
                      steps=0,
                      chain_evidence=_chain_evidence(resolved, chain),
                      classifier_evidence=_classifier_evidence(requirements, source),
                      prompt_chars=_prompt_stats[0], prompt_sha=_prompt_stats[1],
                      deadline=meta['deadline'],
                      lane_class=_row_lane_class,
                      lane_class_source=_row_lane_source)
        # TR-344: the body names the class and the lane family too, so a
        # supervisor tick classifies the failure without reading the ledger.
        _lane_body = ({'lane_class': _row_lane_class} if _row_lane_class else {})
        return 503, {'error': error_msg,
                     'registry_missing': registry_missing,
                     'failure_reason': failure_reason,
                     **_lane_body,
                     '_router': _failure_envelope(meta, session_id, source_system,
                                                  parent_session_id, ladder_t0,
                                                  'no-hops', [], failure_reason,
                                                  registry_missing=registry_missing),
                     **meta}

    # Load per-provider routing (last-mile): providers with api_base_url defined
    # get their own hop-level upstream; others fall back to the global upstream.
    provider_routing = _load_provider_routing()
    _default_upstream = upstream or _UPSTREAM_CALL or _proxy_upstream_default
    # TR-243: last-mile routing is for the OpenAI CHAT shape only. See
    # _hop_uses_provider_last_mile — the /v1/responses shape lives only on the
    # Hermes gateway, and a caller-supplied upstream is authoritative.
    _last_mile_ok = _hop_uses_provider_last_mile(path, upstream is not None)

    def _hop_call(prov_id: Any):
        if not _last_mile_ok:
            return _default_upstream
        return _provider_upstream_factory(prov_id, provider_routing) or _default_upstream

    last = None
    # One session id per REQUEST (not per hop): a client's request spans
    # several attempts, and the TR-049 store dedupes on
    # (source_system, session_id, model) — a per-hop id made every collapsed
    # attempt indistinguishable. The ladder is preserved in the envelope's
    # `_router.ladder` for the attempts that the store collapses.
    # TR-049/TR-120 session association: a caller may declare its own session
    # (the Hermes session id) so the router's outcome row can be joined to the
    # session record — cost, provider, steps and tokens land on ONE task row that
    # grows as the session's steps are served (see router_outcomes.accumulate_row).
    # TR-122 fallback: the OpenAI `user` field (a stable client-side id) when the
    # header is absent.  This lets any OpenAI-shaped client send a session marker
    # without knowing the router's custom header name.
    if not declared_session:
        body_user = (body.get('user') or '').strip()
        if body_user:
            declared_session = body_user[:200]
    for hop in chain[:hops]:
        provider, model = hop.get('provider'), hop.get('model')
        # TR-148: the WIRE id is per-provider data (clinepass serves
        # 'cline-pass/<bare>'; :free lanes their vendor-org ids — probe_fixes
        # latest-wins, provider default otherwise). The bare registry id stays
        # the vocabulary of attempts, rows, breaker keys and envelopes (TR-233);
        # only the outgoing request body carries the wire form, and each
        # attempt discloses what it actually sent via 'wire_id'.
        wire = router_wire_ids.wire_model_id(provider, model)
        attempt = {'hop': hop.get('hop'), 'provider': provider, 'model': model,
                   'wire_id': wire,
                   'usd_1m': hop.get('usd_1m'),
                   'stats_fallback': (hop.get('outcomes') or {}).get('stats_fallback')}
        fwd = dict(body)
        fwd.pop('stream', None)  # TR-120: the mirror is buffered; strip the client's stream wish
        fwd['model'] = wire
        # TR-417: a hop served by the Hermes GATEWAY must carry its provider in
        # the BODY. The gateway binds a bare `model` to its own default
        # provider — measured 2026-12-06: the P1_WORKER head (stepfun /
        # step-5-preview) went out as model=step-5-preview, the gateway resolved
        # it against provider=custom (api.z.ai) and answered HTTP 400 "Unknown
        # Model" on call 1, so the lane never served and fell back. The gateway
        # reads body `provider` (api_server._request_agent_overrides ->
        # requested_provider) while the x-router-provider header is inert
        # there. Only gateway-served hops get the field: a provider's own
        # last-mile carrier speaks plain OpenAI chat and must not receive a
        # router-only key.
        if provider and _hop_call(provider) is _default_upstream:
            fwd['provider'] = str(provider)
        # TR-264: the DECLARED budget is charged this layer's elapsed time and
        # the declared margin BEFORE the hop leaves; the hop call site re-derives
        # from the forwarded value (declared - elapsed - margin) and clamps by
        # the same ladder. Undeclared requests forward nothing and keep the
        # configured default (never a silent guess).
        dl_elapsed = time.time() - dl_t0
        hop_dl = _derive_deadline_budget(dl_declared, True, elapsed_s=dl_elapsed)
        fwd_headers = {**headers, 'x-router-provider': str(provider)}
        # TR-355: the hop dict is the only place that knows this attempt is a
        # DEGRADED fallback (its ladder row carries requirements_unmet). Stamp it
        # so the budget site can leash the hop to ROUTER_DEGRADED_WALL_S; the
        # stamp is stripped before the request leaves this layer.
        # TR-194 names the two keys a resolver marks a fallback hop with; accept
        # both (and the explicit `degraded`) so a resolver that reports either
        # shape activates the leash instead of silently riding the full wall.
        if (hop.get('requirements_unmet') or hop.get('fallback')
                or hop.get('degraded')):
            attempt['degraded'] = True
            attempt['degraded_wall_s'] = _proxy_degraded_wall_s()
            attempt['fallback_policy'] = 'degraded-wall-cap'
            fwd_headers[_HOP_DEGRADED_HEADER] = '1'
        if dl_declared_b:
            for alias in ROUTER_PROXY_DEADLINE_HEADER_ALIASES:
                fwd_headers.pop(alias, None)
            fwd_headers.pop(ROUTER_PROXY_HOP_ELAPSED_HEADER, None)
            fwd_headers['X-Caller-Budget-S'] = f"{hop_dl['budget_s']:.6f}"
            fwd_headers['X-Caller-Deadline-Mode'] = hop_dl['mode']
            fwd_headers['X-Caller-Margin-S'] = f"{hop_dl['margin_s']:.6f}"
            fwd_headers['X-Router-Hop-Elapsed-S'] = f'{dl_elapsed:.3f}'
            if dl_declared.get('idle_budget_s') is not None:
                fwd_headers['X-Caller-Idle-Budget-S'] = \
                    f"{dl_declared['idle_budget_s']:.6f}"
        hdrs = fwd_headers

        def _attempt_once(provider=fwd and provider, fwd=fwd, hdrs=hdrs) -> tuple:
            t0 = time.time()
            exc_seen = None
            try:
                st_, pl_ = _hop_call(provider)(path, fwd, hdrs)
            except Exception as exc:  # noqa: BLE001 — transport failure == ladder step
                st_, pl_ = 0, {'error': str(exc)[:300]}
                exc_seen = exc
            lat = round(time.time() - t0, 3)
            return st_, pl_, exc_seen, lat

        status, payload, exc_seen, attempt['latency_s'] = _attempt_once()
        attempt['status'] = status
        if dl_declared_b:
            # TR-264: the hop's own budget is evidence — the row and the echo
            # prove which budget the serving hop actually ran under.
            attempt['deadline_hop_budget_s'] = hop_dl['hop_budget_s']
        ok = 200 <= int(status or 0) < 300
        if ok and isinstance(payload, dict) and not payload.get('choices') \
                and payload.get('error') and path == '/v1/chat/completions':
            # TR-120: a 2xx that carries an error envelope and no choices is not
            # a servable completion — the client reads `choices` and reports an
            # empty stream. Count the hop as failed so the ladder advances
            # instead of serving garbage with a green status.
            ok = False
            attempt['outcome'] = 'unservable-2xx'
        if ok:
            attempt['outcome'] = 'ok'
        else:
            reason, detail = _classify_hop_failure(
                exc=exc_seen, status=status,
                unservable=(attempt.get('outcome') == 'unservable-2xx'),
                body=payload)
            attempt['reason'] = reason
            attempt['reason_detail'] = detail
            # TR-137: keep the legacy vocabulary for genuine transport/HTTP
            # failures (consumers and tests read 'transport-failure' /
            # 'unservable-2xx'), but a DEADLINE hit now says 'timeout' with the
            # specific kind, so slow-but-alive stops looking dead.
            if attempt.get('outcome') == 'unservable-2xx':
                pass
            elif reason in ('idle-timeout', 'hop-wall-timeout'):
                attempt['outcome'] = 'timeout'
                attempt['timeout_kind'] = reason
            else:
                attempt['outcome'] = 'transport-failure'
            # TR-288: the per-code retry policy. A transient 5xx/408/transport
            # failure retries THE SAME HOP once; every other code skips to the
            # next hop (quota/auth/credit codes never re-send the payload) and
            # a context-length failure skips rather than re-sending the same
            # oversized payload.
            policy = router_hop_taxonomy.RETRY_POLICY.get(reason, 'skip')
            attempt['retry_policy'] = policy
            if policy == 'retry-same' and not attempt.get('retried_same_hop'):
                attempt['retried_same_hop'] = True
                status, payload, exc_seen, lat2 = _attempt_once()
                attempt['latency_s'] = round(attempt['latency_s'] + lat2, 3)
                attempt['status'] = status
                ok = 200 <= int(status or 0) < 300
                if ok:
                    attempt['outcome'] = 'ok'
                    attempt.pop('reason', None)
                    attempt.pop('reason_detail', None)
                else:
                    reason, detail = _classify_hop_failure(
                        exc=exc_seen, status=status, body=payload)
                    attempt['reason'] = reason
                    attempt['reason_detail'] = detail
                    attempt['outcome'] = 'transport-failure'
            # TR-288 blast radius: the taxonomy code decides WHICH level of
            # state the failure demotes — immediately, not at the next hourly
            # probe.
            if not ok:
                _demote_on_taxonomy(provider, model, reason, detail)
        meta['ladder'].append(attempt)
        last = (status, payload)
        # On success the row means "time to get an answer" (total ladder time);
        # on failure it is that hop's latency, so a slow dead hop is still
        # visible. Measured ONCE and reused for the envelope, so the row and the
        # client-visible `wall_time_s` cannot disagree — `_proxy_record` runs a
        # subprocess, so measuring again after it would inflate the envelope by
        # the router's own bookkeeping time.
        wall = (round(time.time() - ladder_t0, 3) if ok else attempt['latency_s'])
        # Metering (2026-09-23): a proxied request is the ONLY place the router
        # sees the work itself, so the usage block is what lets the
        # cost-per-task averages learn from real traffic. Without it every
        # proxied row was cost-blind and the ledger could only be filled by
        # post-hoc state.db imports (no prompt, no complexity, no cost).
        # Served hops only. The meters are still taken from the payload alone —
        # never estimated — and a FAILED hop records None on purpose: a 5xx that
        # echoes a usage block is not trustworthy evidence of spend, and letting
        # it price the row would inflate exactly the failure costs an operator
        # reads to decide whether a lane is worth keeping (test_proxy_metering
        # pins this). TR-143 keeps that contract and adds the ladder facts.
        meters = _proxy_usage_full(payload if ok else None)
        tokens_in, tokens_out = meters['tokens_in'], meters['tokens_out']
        cost_usd, price_basis = _proxy_cost(hop, tokens_in, tokens_out)
        attempt['tokens_in'], attempt['tokens_out'] = tokens_in, tokens_out
        attempt['cache_read_tokens'] = meters['cache_read_tokens']
        attempt['cost_usd'], attempt['price_basis'] = cost_usd, price_basis
        _proxy_record(str(provider), str(model), ok, requirements,
                      reason='' if ok else str(payload.get('error') if isinstance(payload, dict) else payload)[:200],
                      latency_s=wall,
                      source=source_system, session_id=session_id,
                      tokens_in=tokens_in, tokens_out=tokens_out, cost_usd=cost_usd,
                      parent_session_id=parent_session_id,
                      caller_session_key=caller_session_key,
                      price_basis=price_basis,
                      cache_read_tokens=meters['cache_read_tokens'],
                      cache_write_tokens=meters['cache_write_tokens'],
                      tokens_reasoning=meters['tokens_reasoning'],
                      gateway_session_id=(payload.get('_router_hermes_session_id')
                                          if isinstance(payload, dict) else None),
                      session_stats=_hermes_session_stats(
                          payload.get('_router_hermes_session_id')
                          if isinstance(payload, dict) else None),
                      route_outcome='served' if ok else 'failed',
                      failure_reason=None if ok else attempt.get('reason'),
                      deadline=_dl_deadline(time.time() - dl_t0, hop_dl,
                                            problems=list(dl_problems)),
                      hops_attempted=len(meta['ladder']), served_by_hop=(hop.get('hop') if ok else None),
                      max_hops=hops, complexity_source=source,
                      degrade_reason=(requirements.get('problems') or [None])[0],
                      steps=len(meta['ladder']),
                      chain_evidence=_chain_evidence(resolved, chain),
                      classifier_evidence=_classifier_evidence(requirements, source),
                      attempts=list(meta['ladder']),
                      prompt_chars=_prompt_stats[0], prompt_sha=_prompt_stats[1])
        if ok:
            out = dict(payload) if isinstance(payload, dict) else {'upstream': payload}
            # TR-138: the live-stream facts (events seen, idle budget, wall
            # ceiling) are routing evidence, so they go in the ladder/envelope —
            # never into the model's answer body, where an OpenAI client would
            # have to filter them out.
            if isinstance(out, dict) and isinstance(out.get('_router_stream'), dict):
                attempt['stream'] = out.pop('_router_stream')
            # TR-145: read the marker BEFORE popping it — it is the value the
            # envelope reports, and popping first is how the first version of
            # this patch reported a session of None while holding the real id.
            # TR-145: capture it into the envelope/row WITHOUT removing it — this
            # ladder is shared, and the /v1/responses handler above reads this very
            # marker off the payload we return. Popping it here reported a session
            # of None in the chat envelope and broke the responses echo in the same
            # edit. Stripping is the CLIENT surface's job (see _client_body).
            gw_session_id = out.get('_router_hermes_session_id') if isinstance(out, dict) else None
            # TR-144: the caller learns how THIS lane has been performing for THIS
            # complexity band without a second round trip. None (with a reason on
            # the failure path) when the lane has no history yet — a first call
            # must not read as a lane with a 0% success rate.
            try:
                import router_proxy_stats as rps
                band, _ = rps.band_for({'required_categories': requirements.get('matrix')})
                rolling = rps.rolling_for(str(provider), str(model), band)
            except Exception:  # noqa: BLE001
                rolling = None
            out['_router'] = {**meta, 'served_by': {'provider': provider, 'model': model,
                                                    'wire_id': wire,
                                                    'tokens_in': tokens_in, 'tokens_out': tokens_out,
                                                    'cost_usd': cost_usd, 'price_basis': price_basis},
                              'outcome_row': {'source_system': source_system,
                                              'session_id': session_id,
                                              'parent_session_id': parent_session_id},
                              'rolling': rolling,
                              # TR-145: the router's OWN session id and the gateway's.
                              # The row had both while the envelope reported
                              # session_id: null, so a caller could not reconcile the
                              # two without parsing the ledger — the whole point of
                              # the custody check.
                              'session_id': session_id,
                              'parent_session_id': parent_session_id,
                              'gateway_session_id': gw_session_id,
                              # TR-148: the envelope carried the full per-hop ladder but
                              # NOT the aggregate step count the ledger row records, so a
                              # caller had to count hops to answer "how many attempts did
                              # this take?". Same expression the row uses, so the two can
                              # never disagree.
                              'steps': len(meta['ladder']),
                              'wall_time_s': wall}
            # TR-264: the deadline verdict over the WHOLE ladder, stamped
            # before the response leaves (criterion A: applied_s present).
            meta['deadline'] = _dl_deadline(time.time() - dl_t0, hop_dl,
                                            problems=list(dl_problems))
            out['_router']['deadline'] = meta['deadline']
            out['_router_headers'] = _dl_echo(hop_dl, time.time() - dl_t0,
                                              problems=list(dl_problems))
            return 200, out
    status, payload = last or (502, {'error': 'no hops attempted'})
    out = dict(payload) if isinstance(payload, dict) else {'upstream': payload}
    # TR-264: the exhausted ladder carries the same deadline verdict and echo
    # as the served one — a caller whose budget was honoured into a wall of
    # failures can tell the difference from a caller that was silently
    # clamped.
    dl = _derive_deadline_budget(dl_declared, True, elapsed_s=time.time() - dl_t0)
    meta['deadline'] = _dl_deadline(time.time() - dl_t0, dl,
                                    problems=list(dl_problems))
    # TR-136: the failure envelope must be as informative as the LEDGER. Measured
    # 2026-09-24: a real proxied 502 returned served_by/usage/cost/session/
    # wall_time all null while the ledger row for the same request held the
    # chain, the three hops attempted and their latencies — the caller (a
    # foreman) learned "timed out" and nothing else, and the operator could not
    # audit the failed route. Every field below is either a real value or an
    # explicit null WITH a reason; nothing is fabricated.
    tried = meta.get('ladder') or []
    terminal = (tried[-1].get('reason') if tried else None) or ('no-hops' if not tried else 'unknown')
    out['_router'] = _failure_envelope(meta, session_id, source_system, parent_session_id,
                                       ladder_t0, terminal, tried,
                                       'no hop served a response')
    out['_router']['deadline'] = meta['deadline']
    out['_router_headers'] = _dl_echo(dl, time.time() - dl_t0,
                                      problems=list(dl_problems))
    return (status if isinstance(status, int) and status >= 400 else 502), out


def _peer_is_loopback(peer: Any) -> bool:
    """TR-377: is this TCP peer on loopback?

    /metrics exports provider mix and cost, so it is loopback-scoped at the
    peer level: the servers bind 127.0.0.1 by default, but the bind address
    alone is not a gate — if a later row widens the bind (TR-378,
    owner-gated), this check keeps the endpoint closed to non-loopback
    callers. An unparseable peer fails CLOSED.
    """
    text = str(peer or "")
    try:
        return ipaddress.ip_address(text).is_loopback
    except ValueError:
        return False


class RouterHandler(BaseHTTPRequestHandler):
    server_version = "task-router/1.0"
    @property
    def app(self):
        return self.server.app

    def _headers(self) -> dict:
        # HTTP field names are case-insensitive. BaseHTTPRequestHandler
        # canonicalizes X-API-Key to X-Api-Key, so normalize at the boundary.
        return {key.lower(): value for key, value in self.headers.items()}

    def _read_body(self):
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise ValueError("invalid Content-Length") from exc
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("request body too large")
        raw = self.rfile.read(length)
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"invalid JSON body: {exc}") from exc

    def _send(self, status: Any, payload: Any, extra_headers: Any=None) -> None:
        encoded = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        headers = dict(extra_headers or {})
        # TR-172: an overload refusal has to be actionable BEFORE the caller parses
        # anything — a real client honours Retry-After, and the scheduler's own retry
        # reads that hint. Body-only backpressure is a hint nobody is obliged to see.
        if status == 429 and 'Retry-After' not in headers:
            ra = (payload or {}).get('retry_after_s') if isinstance(payload, dict) else None
            try:
                headers['Retry-After'] = str(max(1, int(ra or 5)))
            except (TypeError, ValueError):
                headers['Retry-After'] = '5'
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(encoded)

    def _send_html(self, status: Any, html: Any) -> None:
        encoded = html.encode('utf-8')
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def _send_metrics(self) -> None:
        # TR-377: Prometheus text exposition. Loopback-scoped (see
        # _peer_is_loopback); the body is rendered at scrape time from the
        # registry (call-site counters + collecting callbacks), never cached.
        peer = self.client_address[0] if self.client_address else ""
        if not _peer_is_loopback(peer):
            self._send(403, {"error": "metrics endpoint is loopback-scoped"})
            return
        body = router_prometheus.render_metrics()
        self.send_response(200)
        self.send_header("Content-Type", router_prometheus.CONTENT_TYPE)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        try:
            parsed = urlparse(self.path)
            if parsed.path in ('/ui', '/ui/'):
                # TR-150: the data command center, served by this service itself. No separate build,
                # no second deploy, and nothing fetched from the network at view time.
                self._send_html(200, router_ui_page.page_html())
                return
            if parsed.path in ('/v1/models', '/models'):
                # Interop: every OpenAI-compatible client probes the model list
                # first, and Hermes does too. A 404 here reads as "provider is
                # broken" and sends the caller to a fallback lane.
                self._send(200, openai_models_payload())
                return
            if parsed.path == '/metrics':
                # TR-377: Prometheus exposition, served BEFORE dispatch so it
                # answers on every surface (api | proxy | ui | all).
                self._send_metrics()
                return
            status, payload = self.app.dispatch(
                "GET",
                parsed.path,
                query=parse_qs(parsed.query),
                headers=self._headers(),
            )
            self._send(status, payload)
        except Exception as exc:  # noqa: BLE001 — fail-open contract
            self._send(500, {"error": str(exc)})

    def do_POST(self) -> None:
        try:
            parsed = urlparse(self.path)
            body = self._read_body()
            if parsed.path == "/mcp":
                self._send(200, self.app.mcp(body, self._headers()))
                return
            status, payload = self.app.dispatch(
                "POST",
                parsed.path,
                query=parse_qs(parsed.query),
                body=body,
                headers=self._headers(),
            )
            if status == 200 and isinstance(body, dict) and body.get("stream") \
                    and parsed.path in PROXY_PATHS:
                # TR-120: clients that ask for SSE (the OpenAI SDK always does
                # for agent loops) cannot read a buffered JSON body — the
                # stream reader sees zero chunks and reports an empty stream.
                # The mirror buffers the upstream answer; re-serve it as one
                # synthesized SSE completion so the client's wire shape holds.
                # TR-129: /v1/responses emits the Responses-API event set
                # (response.created -> response.completed/failed), not chat
                # chunks; X-Hermes-Session-Id rides the stream headers.
                if parsed.path == "/v1/responses":
                    self._send_sse_responses(payload)
                else:
                    self._send_sse_chat(payload)
                return
            # Buffered answer (or non-200). On /v1/responses the upstream
            # session id (SOURCE B: the gateway sends it on buffered responses
            # too) rides the response headers.
            extra = {}
            if parsed.path in PROXY_PATHS and isinstance(payload, dict):
                # TR-264: the deadline echo rides EVERY proxied reply — served,
                # exhausted and the 429 refusal alike. `_router_headers`
                # (the ladder's own dict) wins when present; the 429 envelope
                # carries only the deadline block, so it is echoed from there.
                if isinstance(payload.get("_router_headers"), dict):
                    extra.update(payload["_router_headers"])
                else:
                    meta429 = payload.get("_router")
                    if isinstance(meta429, dict) and \
                            isinstance(meta429.get("deadline"), dict):
                        extra.update(_deadline_wire_headers(meta429["deadline"]))
            if parsed.path == "/v1/responses" and status == 200 \
                    and isinstance(payload, dict):
                meta = payload.get("_router")
                if isinstance(meta, dict) and meta.get("hermes_session_id"):
                    extra["X-Hermes-Session-Id"] = str(meta["hermes_session_id"])
            self._send(status, payload, extra_headers=extra)
        except ValueError as exc:
            self._send(400, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001 — fail-open contract
            self._send(500, {"error": str(exc)})

    # TR-276 (AC3): PUT/PATCH/DELETE reach the same dispatch gate as POST, so
    # a read-only SURFACE refuses them with the named 403 — the base class's
    # built-in 501 "Unsupported method" would answer a mutation the surface
    # owns nothing for, and 501 is neither a refusal nor a reason.
    def do_PUT(self) -> None:
        self.do_POST()

    def do_PATCH(self) -> None:
        self.do_POST()

    def do_DELETE(self) -> None:
        self.do_POST()

    def _send_sse_chat(self, payload: Any) -> None:
        """Buffered completion -> OpenAI chat-completions SSE frames.

        The upstream answer is already complete; emit it as one delta chunk
        (role+content), the finish chunk, and [DONE] — the exact frame set the
        OpenAI SDK's stream reader needs. An error payload is forwarded as a
        data frame so the client's error path sees the reason (never silence).
        """
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        # TR-264: a streaming client gets the deadline echo on the stream
        # headers — the same names the buffered reply carries.
        _meta = payload.get("_router") if isinstance(payload, dict) else None
        if isinstance(_meta, dict) and isinstance(_meta.get("deadline"), dict):
            for _k, _v in _deadline_wire_headers(_meta["deadline"]).items():
                self.send_header(_k, _v)
        self.end_headers()
        def _frame(obj: Any) -> None:
            self.wfile.write(b"data: " + json.dumps(obj).encode() + b"\n\n")
        if isinstance(payload, dict) and payload.get("choices"):
            choice0 = payload["choices"][0] or {}
            msg = choice0.get("message") or {}
            cid = payload.get("id") or "chatcmpl-router"
            model = payload.get("model") or ""
            _frame({"id": cid, "object": "chat.completion.chunk", "created": payload.get("created") or int(time.time()),
                    "model": model, "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}]})
            content = msg.get("content") or ""
            if content:
                _frame({"id": cid, "object": "chat.completion.chunk", "created": payload.get("created") or int(time.time()),
                        "model": model, "choices": [{"index": 0, "delta": {"content": content}, "finish_reason": None}]})
            _frame({"id": cid, "object": "chat.completion.chunk", "created": payload.get("created") or int(time.time()),
                    "model": model, "choices": [{"index": 0, "delta": {},
                                                 "finish_reason": choice0.get("finish_reason") or "stop"}]})
            if isinstance(payload.get("usage"), dict):
                _frame({"id": cid, "object": "chat.completion.chunk", "created": payload.get("created") or int(time.time()),
                        "model": model, "choices": [], "usage": payload["usage"]})
        else:
            # Unserved (ladder exhausted / shaped error): keep the visible reason.
            _frame(payload if isinstance(payload, dict) else {"error": str(payload)})
        self.wfile.write(b"data: [DONE]\n\n")

    def _send_sse_responses(self, payload: Any) -> None:
        """Buffered /v1/responses envelope -> Responses-API SSE frames (TR-129).

        The gateway's own event set is response.created -> (deltas/items) ->
        response.completed / response.failed; a buffered mirror cannot replay
        the live deltas, so it emits the created frame and the terminal frame
        carrying the full envelope — the same wire shape the OpenAI Responses
        stream reader consumes. X-Hermes-Session-Id (when the upstream echoed
        one) rides the stream headers, exactly as the gateway's own SSE does.
        """
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        # TR-264: deadline echo on the /v1/responses stream headers too.
        _meta = payload.get("_router") if isinstance(payload, dict) else None
        if isinstance(_meta, dict) and isinstance(_meta.get("deadline"), dict):
            for _k, _v in _deadline_wire_headers(_meta["deadline"]).items():
                self.send_header(_k, _v)
        session_id = ""
        if isinstance(payload, dict):
            meta = payload.get("_router")
            if isinstance(meta, dict):
                session_id = str(meta.get("hermes_session_id") or "")
        if session_id:
            self.send_header("X-Hermes-Session-Id", session_id)
        self.end_headers()

        def _frame(event: Any, obj: Any) -> None:
            self.wfile.write(f"event: {event}\n".encode()
                             + b"data: " + json.dumps(obj).encode() + b"\n\n")

        if isinstance(payload, dict) and not payload.get("error") \
                and (payload.get("object") == "response" or "output" in payload):
            response_id = payload.get("id") or "resp-router"
            created = payload.get("created_at") or int(time.time())
            _frame("response.created", {"type": "response.created",
                                        "response": {"id": response_id,
                                                     "created_at": created}})
            _frame("response.completed", {"type": "response.completed",
                                          "response": payload})
        else:
            # Unserved / shaped error: forward as a data frame so the client's
            # error path sees the reason (never silence).
            self.wfile.write(b"data: " + json.dumps(
                payload if isinstance(payload, dict) else {"error": str(payload)}
            ).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, format_: Any, *args: Any) -> None:
        print(
            f"router_server: {self.address_string()} {format_ % args}", file=sys.stderr
        )


class RouterHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    block_on_close = False

    def __init__(self, address: Any, app: Any) -> None:
        self.app = app
        super().__init__(address, RouterHandler)

    def process_request_thread(self, request: Any, client_address: Any) -> None:
        admitted = self.app.lifecycle.request_started()
        if not admitted:
            # shutdown() may race one already-accepted socket after readiness
            # flipped false. Do not start fresh work during the drain window.
            try:
                request.close()
            finally:
                self.app.lifecycle.request_finished()
            return
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.app.lifecycle.request_finished()


def _drain_timeout_s(value: Any=None):
    """Graceful-drain budget, bounded below systemd's default stop timeout."""
    raw = value if value is not None else os.environ.get("ROUTER_DRAIN_TIMEOUT_S", "60")
    try:
        return max(0.0, min(80.0, float(raw)))
    except (TypeError, ValueError):
        return 60.0


def _install_graceful_signals(server: Any) -> tuple:
    """SIGTERM/SIGINT stop admission, stop accept, then drain active handlers.

    ThreadingHTTPServer.shutdown() must run on a thread other than the one in
    serve_forever(); invoking it directly from a signal handler can deadlock.
    The helper also waits until serve_forever is entered, covering the tiny
    boot race between the listening log and the loop.
    """
    serving = threading.Event()

    def request_shutdown(signum: Any, _frame: Any) -> None:
        server.app.lifecycle.begin_drain()
        print(json.dumps({"event": "drain_started", "signal": signum,
                          **server.app.lifecycle.snapshot()}), flush=True)

        def stop_accepting() -> None:
            serving.wait()
            server.shutdown()

        threading.Thread(target=stop_accepting, name="router-shutdown",
                         daemon=True).start()

    previous = {}
    for sig in (signal.SIGTERM, signal.SIGINT):
        previous[sig] = signal.signal(sig, request_shutdown)
    return serving, previous


def _classifier_failure_is_fatal(problem_text: Any) -> bool:
    """Is a classifier failure a DEPLOYMENT error or a transient blip?

    Fatal (refuse to serve): credential/permission failures — a 401/403 means
    every request would silently degrade to the default profile, which is exactly
    the misconfiguration the startup self-check exists to catch.

    Transient (warn and START): 429 rate limits, 5xx, timeouts, transport errors.
    Refusing to boot on a rate limit makes the proxy unavailable precisely when
    its classifier is busiest, and the request path already degrades VISIBLY (R10).
    Measured 2026-09-23: z.ai returned 429 at startup, the self-check returned
    False, and the server sys.exit(1) — so the wired client had no router at all.

    Module level rather than nested in main() so the rule is unit-testable.
    """
    text = str(problem_text or '')
    low = text.lower()
    return ('401' in text) or ('403' in text) or ('unauthor' in low) \
        or ('invalid api key' in low) or ('authentication' in low)


_OPENAI_MODELS_CACHE = {"at": 0.0, "payload": None}


def _lane_capabilities(row: Any, cat_row: Any) -> dict:
    """TR-369: the per-lane `capabilities` block for GET /v1/models.

    Read from the STORE (models.jsonl columns), never re-derived here: the
    seed's derivation is the single writer of cap_* values. Categories list
    the task categories with perf evidence; price prefers the PUBLIC sticker
    rates (Bane cost law: public-first) and names its basis; modality/tool_call
    come from the model's models.dev catalog row (model-level facts). The
    OpenAI-compatible keys of the lane dict are untouched — this block is
    purely additive.
    """
    cats = [c for c in _cvocab.PERF_CATEGORIES
            if row.get('perf_' + c) is not None]
    price = None
    basis = None
    pin, pout = row.get('public_in_per_m'), row.get('public_out_per_m')
    evidence = row.get('price_evidence') or ''
    if pin is not None or pout is not None:
        price = {'per_m_input': pin, 'per_m_output': pout, 'currency': 'usd'}
        if row.get('public_cache_read_per_m') is not None:
            price['per_m_cache_read'] = row['public_cache_read_per_m']
        if row.get('public_cache_write_per_m') is not None:
            price['per_m_cache_write'] = row['public_cache_write_per_m']
        basis = 'public list price' + (f' ({evidence})' if evidence else '')
    elif row.get('public_price') is not None:
        price = {'blended_per_m': row['public_price'], 'currency': 'usd'}
        basis = ('public list price (blended)'
                 + (f' ({evidence})' if evidence else ''))
    elif row.get('normalized_price') is not None:
        price = {'blended_per_m': row['normalized_price'], 'currency': 'usd'}
        basis = 'normalized internal price (no public sticker on record)'
    caps = {
        'categories': cats,
        'context_limit': row.get('context_limit'),
        'price': price,
        'price_basis': basis,
        'vision': row.get('vision'),
        'thinking': row.get('thinking'),
        'modality': (cat_row or {}).get('modality'),
        'tool_call': (cat_row or {}).get('tool_call'),
    }
    for fam in _cvocab.CAPABILITY_FAMILIES:
        caps[fam] = row.get(_cvocab.family_column(fam))
    return caps


def openai_models_payload(data_dir: Any=None, max_age_s: int=300):
    """GET /v1/models — the OpenAI-compatible model list for this router.

    Clients probe this before sending traffic (the OpenAI SDK, Hermes itself and
    other harnesses all do); a 404 makes them treat the provider as broken and
    fall back. Built from the registry's own table (DATA, never a hardcoded
    list), filtered to lanes a request could actually reach: not archived, not
    disabled, inside the lifecycle window (available_from <= today < valid_to).
    Cached briefly so a hammering client does not re-scan the table.

    TR-369: every lane additionally carries an additive `capabilities` block
    (task categories with evidence, the six capability families, vision/
    thinking flags, catalog modality/tool_call, context_limit, price + basis).
    The OpenAI-compatible keys {id, object, created, owned_by} are unchanged.
    """
    now = time.time()
    if (_OPENAI_MODELS_CACHE["payload"] is not None
            and (now - _OPENAI_MODELS_CACHE["at"]) < max_age_s):
        return _OPENAI_MODELS_CACHE["payload"]
    ddir = Path(data_dir) if data_dir else DATA_DIR
    today = datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%d')
    data = []
    cat_rows = []
    try:
        with open(Path(ddir) / 'model_catalog.jsonl') as cfh:
            for line in cfh:
                line = line.strip()
                if line:
                    try:
                        cat_rows.append(json.loads(line))
                    except ValueError:
                        continue
    except OSError:
        cat_rows = []  # no catalog mirror -> modality/tool_call publish as null
    cat_lookup = _cvocab.catalog_candidates(cat_rows)
    try:
        with open(Path(ddir) / 'models.jsonl') as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get('archive') or row.get('disabled'):
                    continue
                af = row.get('available_from')
                if af and str(af)[:10] > today:        # announced, not yet routable
                    continue
                vt = row.get('valid_to')
                if vt and str(vt)[:10] <= today:       # retired
                    continue
                model = row.get('model')
                if not model:
                    continue
                cands = cat_lookup(row.get('provider'), model)
                data.append({'id': str(model), 'object': 'model', 'created': 0,
                             'owned_by': str(row.get('provider') or 'unknown'),
                             'capabilities': _lane_capabilities(row, cands[0] if cands else None)})
    except OSError:
        data = []
    payload = {'object': 'list', 'data': data}
    _OPENAI_MODELS_CACHE.update({'at': now, 'payload': payload})
    return payload


def main(argv: Any=None) -> bool | int:
    parser = argparse.ArgumentParser(description="Task Router OpenAPI + MCP server")
    parser.add_argument("--mode", choices=("read-only", "edit"), default="read-only")
    parser.add_argument(
        "--surface", choices=_SURFACE_MODES, default=_DEFAULT_SURFACE_MODE,
        help="TR-276: which surface this process serves — api (control "
             "plane), proxy (chat mirror + listing appends), ui (read-only "
             "data plane), or all (default; every route, back-compat). "
             "Mutations on a read-only surface answer 403 with a reason.")
    parser.add_argument(
        "--serving", choices=_SERVING_MODES, default=None,
        help="serving path for accepted connections: 'thread' = one handler "
             "thread per connection (legacy, default), 'async' = a bounded "
             "ThreadPoolExecutor sized by ROUTER_POOL_SIZE (default: proxy "
             "admission ceiling + 4). Default preserves the legacy path.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9092)
    args = parser.parse_args(argv)
    surface = set_surface_mode(args.surface)
    serving_mode = _serving_mode_from_cli_or_env(args.serving)
    _SERVING_MODE["name"] = serving_mode

    edit_key = os.environ.get("ROUTER_EDIT_API_KEY", "")
    if args.mode == "edit" and not edit_key:
        print(
            "router_server: ROUTER_EDIT_API_KEY is required in edit mode",
            file=sys.stderr,
        )
        return 2

    app = RouterApplication(args.mode, edit_key, surface=surface)

    # TR-235: the registry check a boot log cannot skip. A missing
    # registry.json used to be invisible at startup — the server served, the
    # gate went invalid, and every proxied request died as a bare no-hops
    # with nothing anywhere naming the cause (measured live 2026-09-28).
    # Fail-open is sacred: this NEVER blocks the boot, it only makes the
    # absence impossible to scroll past.
    try:
        _boot_registry = router_health.registry_path()
        if not _boot_registry.exists():
            print(
                f"router_server: REGISTRY MISSING: {_boot_registry} does not "
                f"exist — the validate gate is invalid and every resolve "
                f"falls back to the committed sample tables (no-hops). "
                f"Fix: run scripts/router_seed.py to generate it. "
                f"Continuing (fail-open).",
                file=sys.stderr,
                flush=True,
            )
    except Exception as _reg_exc:  # noqa: BLE001 — advisory, never fatal
        print(
            f"router_server: registry presence check failed ({_reg_exc}) — "
            f"continuing (fail-open)",
            file=sys.stderr,
        )

    # TR-129: read session metadata from the upstream /v1/capabilities at
    # startup. This is an ADVISORY probe — it records what the upstream
    # advertises (session headers, the responses endpoint, whether it IS a
    # Hermes gateway) so the deployment recipe can be verified at boot. It
    # never blocks startup: an unreachable or foreign upstream only logs.
    app.hermes_capabilities = _hermes_capabilities_metadata(_hermes_upstream_base())
    if app.hermes_capabilities.get("error"):
        print(
            "router_server: upstream /v1/capabilities probe failed "
            f"({app.hermes_capabilities['error']}) — continuing (advisory)",
            file=sys.stderr,
        )
    else:
        print(
            "router_server: upstream capabilities: "
            f"hermes_gateway={app.hermes_capabilities.get('is_hermes_gateway')} "
            f"responses={app.hermes_capabilities.get('responses_method')} "
            f"{app.hermes_capabilities.get('responses_endpoint')} "
            f"session_key_header={app.hermes_capabilities.get('session_key_header')}",
            file=sys.stderr,
        )

    # TR-119 startup self-check: the proxy must not serve traffic with a broken
    # classifier.  ROUTER_CLASSIFIER_* env vars are the deployment artifact — the
    # docs recipe (docs/integration.md) names them; server code reads the env and
    # nothing else.  If the env is not set we still start (the proxy degrades
    # visibly), but a SET env that is unreachable is a deployment error we catch
    # here before accepting any request.
    def _check_classifier() -> bool:
        """Quick ping: call the classifier once, 10 s timeout.

        Two outcomes:
        - env NOT configured → matrix=null is EXPECTED, proxy starts with
          visible degrade (R10) — do not block.
        - env IS configured but returns null or raises → the user set a
          classifier that is broken; fail fast so they fix the env before
          accepting traffic.
        """
        try:
            import router_classify as _rc
            # If no env is configured we skip the check entirely (degrade path).
            if not os.environ.get('ROUTER_CLASSIFIER_BASE_URL'):
                print(
                    "router_server: classifier env not configured — "
                    "proxy will degrade visibly to default profile",
                    file=sys.stderr,
                )
                return True
            res = _rc.classify(
                "ping",
                categories=["code_gen", "debug", "test"],
                timeout_s=10,
            )
            if res.get("matrix") is None:
                problems = res.get('problems')
                fatal = _classifier_failure_is_fatal(problems)
                print(
                    f"router_server: classifier self-check returned matrix=null — "
                    f"{'REFUSING TO SERVE (deployment error)' if fatal else 'starting anyway (transient)'}"
                    f". Problems: {problems}",
                    file=sys.stderr,
                )
                return not fatal
            print(
                f"router_server: classifier self-check OK "
                f"(matrix={res['matrix']}, confidence={res.get('confidence')})",
                file=sys.stderr,
            )
            return True
        except Exception as exc:  # noqa: BLE001 — fail-open contract
            fatal = _classifier_failure_is_fatal(exc)
            print(
                f"router_server: classifier self-check FAILED ({exc}) — "
                f"{'misconfigured, refusing to serve' if fatal else 'transient, starting anyway'}",
                file=sys.stderr,
            )
            return not fatal

    if not _check_classifier():
        sys.exit(1)

    # TR-276 (AC4): the constructor is the bind point — the socket is bound
    # here, BEFORE the boot line, the readiness log, signals and the serve
    # loop — so a second process on a taken port dies here, loudly, naming
    # the port: the silent second instance REVIEW-TR-001 found can never
    # happen again. allow_reuse_address (TIME_WAIT reuse) is untouched; a
    # LIVE listener still refuses the bind with EADDRINUSE.
    try:
        if serving_mode == "async":
            server = RouterHTTPServerAsync((args.host, args.port), app)
        else:
            server = RouterHTTPServer((args.host, args.port), app)
    except OSError as exc:
        if getattr(exc, "errno", None) == errno.EADDRINUSE:
            print(
                f"router_server: port {args.port} already in use",
                file=sys.stderr,
            )
            return 2
        raise
    actual_host, actual_port = server.server_address[:2]
    # TR-276: the boot line the row asks for — one INFO line naming the
    # surface, the bound port and the loaded commit, so "which process is
    # this" is answered by the log, not by guessing a port.
    try:
        boot_commit = str(router_health.health(mode=args.mode).get(
            "commit", "unknown") or "unknown")
    except Exception:  # noqa: BLE001 — identity is advisory, never a boot blocker
        boot_commit = "unknown"
    print(
        f"router_server mode={surface} port={actual_port} "
        f"commit={boot_commit}",
        flush=True,
    )
    print(
        json.dumps(
            {
                "status": "listening",
                "host": actual_host,
                "port": actual_port,
                "mode": args.mode,
                "surface": surface,
                "serving": serving_mode,
            }
        ),
        flush=True,
    )
    serving, previous_signals = _install_graceful_signals(server)
    # TR-366: the serving process owns the outcome loops. The averages
    # refresh + the TR-116 driver sweep run on a background thread whose
    # due-ness derives from file mtimes (a restart never resets the clock);
    # failures surface in /health. Never a boot blocker: a failed start is
    # logged and the server still serves.
    app.background_jobs = None
    try:
        app.background_jobs = router_background_jobs.start_default()
        print(json.dumps({'event': 'background_jobs',
                          'started': app.background_jobs is not None}),
              flush=True)
    except Exception as exc:  # noqa: BLE001 — fail-open, serving comes first
        print(f'router_server: background jobs failed to start ({exc})',
              file=sys.stderr, flush=True)
    try:
        serving.set()
        server.serve_forever()
    finally:
        # Also close readiness if serve_forever exits through an unexpected exception.
        if app.background_jobs is not None:
            app.background_jobs.stop()
        app.lifecycle.begin_drain()
        # Stop accepting before waiting. Handler threads are daemonized and
        # block_on_close=False, so this wait is explicitly bounded rather than
        # allowing one wedged upstream stream to hold systemd's restart forever.
        server.server_close()
        timeout_s = _drain_timeout_s()
        drained = app.lifecycle.wait_for_idle(timeout_s)
        print(json.dumps({
            "event": "drain_finished",
            "drained": drained,
            "timeout_s": timeout_s,
            **app.lifecycle.snapshot(),
        }), flush=True)
        for sig, previous in previous_signals.items():
            signal.signal(sig, previous)
    return 0


if __name__ == "__main__":
    sys.exit(main())
