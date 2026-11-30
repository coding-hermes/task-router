#!/usr/bin/env python3
"""Real-use probe: run task-router API + MCP from a clean archive on an ephemeral port."""
import json, os, signal, subprocess, sys, time, urllib.request, urllib.error

ROOT = "/home/kara/.hermes/cache/scratch/task-router-dogfood-20261130-run"
REPO = ROOT
PY = "/home/kara/task-router/.venv/bin/python3"
PORT = 19092
BASE = f"http://127.0.0.1:{PORT}"
OUT = os.path.join(ROOT, "evidence", "api-probe.json")
os.makedirs(os.path.join(ROOT, "evidence"), exist_ok=True)

env = os.environ.copy()
env.update({
    "TASK_ROUTER_HOME": os.path.join(ROOT, "api-home"),
    "ROUTER_STATE_DIR": os.path.join(ROOT, "api-state"),
    "ROUTING_DATA_DIR": os.path.join(REPO, "data", "tables"),
    "ROUTING_REGISTRY": os.path.join(ROOT, "home", "registry.json"),
    "PYTHONUNBUFFERED": "1",
})
os.makedirs(env["TASK_ROUTER_HOME"], exist_ok=True)
os.makedirs(env["ROUTER_STATE_DIR"], exist_ok=True)

log = open(os.path.join(ROOT, "evidence", "api-server.log"), "wb")
srv = subprocess.Popen(
    [PY, os.path.join(REPO, "scripts", "router_server.py"), "--mode", "read-only", "--port", str(PORT)],
    cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
)

def request(path, method="GET", body=None, headers=None, timeout=90):
    h = {"Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    req = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return {"status": r.status, "headers": dict(r.headers), "body": raw, "seconds": time.perf_counter() - t0}
    except urllib.error.HTTPError as e:
        raw = e.read()
        return {"status": e.code, "headers": dict(e.headers), "body": raw, "seconds": time.perf_counter() - t0}
    except Exception as e:
        return {"status": None, "error": repr(e), "seconds": time.perf_counter() - t0}

def as_json(r):
    try:
        return json.loads(r["body"])
    except Exception:
        return None

def call(path, method="GET", body=None, timeout=90):
    r = request(path, method, body, timeout=timeout)
    out = {"status": r.get("status"), "seconds": round(r.get("seconds", 0), 3), "error": r.get("error")}
    if r.get("headers"):
        out["content_type"] = r["headers"].get("Content-Type")
    j = as_json(r) if r.get("body") is not None else None
    if j is not None:
        out["json"] = j
    else:
        raw = r.get("body", b"")
        out["bytes"] = len(raw)
        out["preview"] = raw[:200].decode("utf-8", "replace")
    return out

result = {"timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "port": PORT, "repo": REPO, "pid": srv.pid}
try:
    t0 = time.perf_counter()
    ready = False
    health = None
    for _ in range(60):
        if srv.poll() is not None:
            break
        r = request("/health", timeout=5)
        if r.get("status") == 200:
            ready = True
            health = r
            break
        time.sleep(0.25)
    result["startup_to_health_s"] = round(time.perf_counter() - t0, 3)
    result["ready"] = ready
    result["process_returncode"] = srv.poll()
    if not ready:
        result["failure"] = "server did not answer /health"
        raise SystemExit(0)

    result["health"] = call("/health")
    result["status_endpoint"] = call("/status")
    result["openapi"] = call("/openapi.json")
    if result["openapi"].get("json"):
        result["openapi_paths"] = sorted(result["openapi"]["json"].get("paths", {}))
        result["openapi_path_count"] = len(result["openapi_paths"])
    result["profiles"] = call("/profiles")
    result["providers"] = call("/providers")
    result["resolve_profile"] = call("/resolve?project=P1_CODING")
    result["resolve_profile_warm"] = call("/resolve?project=P1_CODING")
    result["pricing"] = call("/pricing")
    result["gaps"] = call("/gaps")
    result["chains"] = call("/chains")
    result["circuit"] = call("/circuit/status")
    result["metrics"] = call("/metrics")
    result["ui"] = call("/ui")
    result["ui_chain"] = call("/api/ui/chain?profile=P1_CODING")
    result["ui_registry"] = call("/api/ui/registry?limit=2")
    result["ui_board"] = call("/api/ui/board?limit=2")
    result["ui_ledger"] = call("/api/ui/ledger?limit=2")
    result["ui_series"] = call("/api/ui/series?window_h=24")
    result["ui_nohops"] = call("/api/ui/nohops")
    result["ui_unservable"] = call("/api/ui/unservable")
    result["ui_quota"] = call("/api/ui/quota")
    result["models_alias"] = call("/v1/models")

    # MCP: real JSON-RPC handshake, tool discovery, one successful call, one negative.
    init = call("/mcp", "POST", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "dogfood", "version": "1"}}})
    result["mcp_initialize"] = init
    call("/mcp", "POST", {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
    tools = call("/mcp", "POST", {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    result["mcp_tools_list"] = tools
    tool_names = []
    if tools.get("json", {}).get("result"):
        tool_names = [t.get("name") for t in tools["json"]["result"].get("tools", [])]
    result["mcp_tool_count"] = len(tool_names)
    result["mcp_tool_names"] = tool_names[:30]
    target = next((n for n in tool_names if "resolve" in n.lower()), tool_names[0] if tool_names else None)
    result["mcp_success_tool"] = target
    if target:
        args = {}
        # Supply common required keys only when the tool schema names them.
        schema = None
        for t in tools.get("json", {}).get("result", {}).get("tools", []):
            if t.get("name") == target:
                schema = t.get("inputSchema") or {}
                break
        for key in (schema or {}).get("required", []) if schema else []:
            args[key] = "P1_CODING"
        result["mcp_success_args"] = args
        result["mcp_success"] = call("/mcp", "POST", {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": target, "arguments": args}})
    if target:
        result["mcp_negative"] = call("/mcp", "POST", {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": target, "arguments": {}}})
    result["unknown_route"] = call("/definitely-not-a-route")
finally:
    try:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        srv.wait(timeout=15)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(srv.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        srv.wait(timeout=10)
    log.close()
    result["teardown_returncode"] = srv.returncode
    with open(OUT, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({"ready": result.get("ready"), "startup_to_health_s": result.get("startup_to_health_s"), "openapi_path_count": result.get("openapi_path_count"), "mcp_tool_count": result.get("mcp_tool_count"), "output": OUT}, indent=2))
