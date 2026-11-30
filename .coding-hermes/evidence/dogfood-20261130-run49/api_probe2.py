#!/usr/bin/env python3
"""Dogfood run 49: cover the remaining documented read-only API routes once."""
import json, os, signal, subprocess, time, urllib.request, urllib.error
ROOT = "/home/kara/.hermes/cache/scratch/task-router-dogfood-20261130-run"
PORT = 19093
BASE = f"http://127.0.0.1:{PORT}"
PY = "/home/kara/task-router/.venv/bin/python3"
env = os.environ.copy()
env.update({
    "TASK_ROUTER_HOME": os.path.join(ROOT, "home"),
    "ROUTER_STATE_DIR": os.path.join(ROOT, "api-state"),
    "ROUTING_DATA_DIR": os.path.join(ROOT, "data", "tables"),
    "ROUTING_REGISTRY": os.path.join(ROOT, "home", "registry.json"),
})
log = open(os.path.join(ROOT, "evidence", "api-server-2.log"), "wb")
srv = subprocess.Popen([PY, os.path.join(ROOT, "scripts", "router_server.py"), "--mode", "read-only", "--port", str(PORT)],
                       cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
try:
    for _ in range(80):
        try:
            urllib.request.urlopen(BASE + "/health", timeout=2)
            break
        except Exception:
            if srv.poll() is not None:
                break
            time.sleep(0.25)
    def get(path):
        t = time.perf_counter()
        try:
            with urllib.request.urlopen(BASE + path, timeout=30) as r:
                body = r.read()
                st, hdr = r.status, dict(r.headers)
        except urllib.error.HTTPError as e:
            body = e.read(); st, hdr = e.code, dict(e.headers)
        except Exception as e:
            return {"status": None, "error": repr(e), "seconds": round(time.perf_counter()-t, 3)}
        try:
            j = json.loads(body)
            return {"status": st, "seconds": round(time.perf_counter()-t, 3), "json": j}
        except Exception:
            return {"status": st, "seconds": round(time.perf_counter()-t, 3), "bytes": len(body),
                    "content_type": hdr.get("Content-Type"), "preview": body[:150].decode("utf-8", "replace")}
    out = {k[4:]: get(v) for k, v in {
        "GET_/api/ui/flow?profile=P1_CODING": "/api/ui/flow?profile=P1_CODING",
        "GET_/api/ui/registry/edit": "/api/ui/registry/edit",
        "GET_/v1/capabilities": "/v1/capabilities",
        "GET_/api/provider-rollups": "/api/provider-rollups",
        "GET_/model_status": "/model_status",
        "GET_/listings/provider": "/listings/provider",
        "GET_/listings/profile": "/listings/profile",
        "GET_/listings/model": "/listings/model",
        "GET_/proxy/stats": "/proxy/stats",
    }.items()}
    with open(os.path.join(ROOT, "evidence", "api-probe2.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2)[:6000])
finally:
    try: os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
    except ProcessLookupError: pass
    try: srv.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try: os.killpg(os.getpgid(srv.pid), signal.SIGKILL)
        except ProcessLookupError: pass
        srv.wait(timeout=5)
    log.close()
