"""2026-12-10 — router_probefix error SCOPE + rename-cycle tests.

Defect under test: scan_health() classified "invalid model id" with an
UNANCHORED substring regex (r'404|400|...'), so the digits inside request-id
UUIDs and billing URLs of NON-ID failures matched. Live consequence: 78 HTTP
402 (billing) and 9 HTTP 429 (quota) DOWN rows entered the id-resolution path,
and the version-rename auto-fix then invented

    meta-model muse-spark-1.2-contributor -> muse-spark-1.3-contributor
    meta-model muse-spark-1.3-contributor -> muse-spark-1.2-contributor

at the same timestamp — a rename cycle produced by a billing outage.

The contract these tests pin:
  1. an explicit HTTP status decides: only 400/404 are id errors;
     a 402/429 body whose text contains '400'/'404' is NOT collected,
  2. status-less text bodies still use the phrase regex (ModelError-shape),
  3. a provenance-proven version rename still auto-fixes,
  4. A->B plus B->A is refused as a cycle (GAP for the agent, no new fix row).

Hermetic: tmp data dir (ROUTING_DATA_DIR) + state dir (ROUTER_STATE_DIR);
live catalogs come from a loopback http.server started inside the test, so no
external network is used.
"""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = ("/home/kara/.hermes/venvs/board/bin/python3"
      if os.path.exists("/home/kara/.hermes/venvs/board/bin/python3") else sys.executable)
SCRIPT = os.path.join(REPO, "scripts", "router_probefix.py")

BILLING_402 = ('HTTP 402: {"error":{"message":"Insufficient Balance (request_id: '
               '61e40440-ce5f-4b9d-b97e-3c4157f0d50d)","type":"insufficient_balance_error"}}')
BILLING_402_META = ('HTTP 402: {"error":{"code":"billing_not_configured","message":'
                    '"Billing verification failed. To resolve this issue, go here: '
                    'https://dev.meta.ai/billing/?team_id=1400185462058754"}}')
QUOTA_429 = ('HTTP 429: {"error":{"message":"you have reached your weekly usage limit, '
             'add usage credits: https://ollama.com/settings (ref: '
             '4e374003-ca37-4180-aae6-a6a107678559)"}}')
REAL_404 = 'HTTP 404: {"error":{"message":"Model not found"}}'


def _write(path, rows):
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def _rows(path):
    if not os.path.exists(path):
        return []
    return [json.loads(line) for line in open(path) if line.strip()]


def _env(tmp_path, health_runs, providers=None, fixes=None, keys="K=x\n",
         modelsdev=None):
    data = tmp_path / "data"
    data.mkdir(parents=True, exist_ok=True)
    state = tmp_path / "state"
    state.mkdir(parents=True, exist_ok=True)
    _write(data / "provider_rules.jsonl", [])
    _write(data / "probe_fixes.jsonl", fixes or [])
    _write(data / "probe_excludes.jsonl", [])
    _write(data / "probe_gaps.jsonl", [])
    _write(data / "probe_providers.jsonl", providers or [])
    _write(state / "health.jsonl", health_runs)
    env_file = tmp_path / "env-file"
    env_file.write_text(keys)
    mdev = tmp_path / "modelsdev.json"
    mdev.write_text(json.dumps(modelsdev or {}))
    env = dict(os.environ)
    env.update({"ROUTING_DATA_DIR": str(data), "ROUTER_STATE_DIR": str(state),
                "MODELSDEV_CACHE": str(mdev), "ROUTER_ENV_FILE": str(env_file)})
    return env, data


def _run(env, *args):
    return subprocess.run([PY, SCRIPT, *args], cwd=REPO, env=env,
                          capture_output=True, text=True, timeout=120)


def _down(providers_dict):
    return {"ts": "2026-12-10T10:04:19+00:00", "probe_version": 3,
            "providers": providers_dict}


def _down_one(prov, model, error):
    return _down({prov: {"models": {model: {"status": "DOWN", "error": error}}}})


class _Catalog(BaseHTTPRequestHandler):
    """Minimal /models endpoint; ids come from the class attribute."""

    ids = []

    def do_GET(self):  # noqa: N802 (BaseHTTPRequestHandler contract)
        body = json.dumps({"data": [{"id": i} for i in self.ids]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # keep pytest output clean
        pass


def _serve(ids):
    _Catalog.ids = ids
    srv = HTTPServer(("127.0.0.1", 0), _Catalog)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _provider(prov, base, key_env="K"):
    return {"id": prov, "base_url": base, "key_env": key_env,
            "default_model": None, "enabled": True}


# --- 1. status decides, not digits in the body -----------------------------

def test_billing_402_body_with_404_in_uuid_is_not_collected(tmp_path):
    env, data = _env(tmp_path, [_down_one("deepseek-foreman", "deepseek-flash", BILLING_402)])
    p = _run(env, "--runs", "5")
    assert p.returncode == 0, p.stderr
    assert "no invalid-model-id failures" in p.stdout, p.stdout
    assert _rows(data / "probe_gaps.jsonl") == []
    assert _rows(data / "probe_fixes.jsonl") == []


def test_billing_402_url_with_400_is_not_collected(tmp_path):
    env, data = _env(tmp_path, [_down_one("meta-model", "muse-spark-1.2", BILLING_402_META)])
    p = _run(env, "--runs", "5")
    assert p.returncode == 0, p.stderr
    assert "no invalid-model-id failures" in p.stdout, p.stdout
    assert _rows(data / "probe_gaps.jsonl") == []


def test_quota_429_body_with_400_in_ref_is_not_collected(tmp_path):
    env, data = _env(tmp_path, [_down_one("ollama-cloud", "glm-5.3-flash", QUOTA_429)])
    p = _run(env, "--runs", "5")
    assert "no invalid-model-id failures" in p.stdout, p.stdout
    assert _rows(data / "probe_gaps.jsonl") == []


# --- 2. real id signals are still collected --------------------------------

def test_real_404_is_still_collected(tmp_path):
    env, data = _env(tmp_path, [_down_one("meta-model", "muse-spark-1.2", REAL_404)],
                     providers=[_provider("meta-model", "http://127.0.0.1:9")])
    p = _run(env, "--runs", "5")
    assert "1 invalid-model-id failure" in p.stdout, p.stdout
    gaps = _rows(data / "probe_gaps.jsonl")
    assert len(gaps) == 1 and gaps[0]["model"] == "muse-spark-1.2", gaps
    # unreachable catalog must never be reported as "catalog serves the id"
    assert gaps[0]["action"].startswith("provider-catalog-unavailable"), gaps


def test_statusless_text_error_is_still_collected(tmp_path):
    env, data = _env(tmp_path,
                     [_down_one("meta-model", "muse-spark-1.2", "ModelError: invalid model id")],
                     providers=[_provider("meta-model", "http://127.0.0.1:9")])
    p = _run(env, "--runs", "5")
    assert "1 invalid-model-id failure" in p.stdout, p.stdout


# --- 3./4. rename auto-fix still works, cycles are refused -----------------

def test_version_rename_fix_still_applies(tmp_path):
    srv, base = _serve(["muse-spark-1.3-contributor"])
    try:
        env, data = _env(
            tmp_path,
            [_down_one("meta-model", "muse-spark-1.2-contributor", REAL_404)],
            providers=[_provider("meta-model", base)])
        p = _run(env, "--runs", "5")
    finally:
        srv.shutdown()
    assert p.returncode == 0, p.stderr
    fixes = _rows(data / "probe_fixes.jsonl")
    assert len(fixes) == 1, (p.stdout, fixes)
    assert fixes[0]["fix_to"] == "muse-spark-1.3-contributor", fixes
    assert "version rename" in fixes[0]["reason"], fixes


def test_version_rename_cycle_is_refused(tmp_path):
    srv, base = _serve(["muse-spark-1.3-contributor"])
    try:
        env, data = _env(
            tmp_path,
            [_down_one("meta-model", "muse-spark-1.2-contributor", REAL_404)],
            providers=[_provider("meta-model", base)],
            fixes=[{"provider": "meta-model", "model": "muse-spark-1.3-contributor",
                    "fix_to": "muse-spark-1.2-contributor", "reason": "auto-fixed",
                    "ts": "2026-12-10T10:04:19+00:00", "source": "auto"}])
        p = _run(env, "--runs", "5")
    finally:
        srv.shutdown()
    assert p.returncode == 0, p.stderr
    fixes = _rows(data / "probe_fixes.jsonl")
    assert len(fixes) == 1, f"cycle must not append a mirror fix row: {fixes}"
    assert fixes[0]["fix_to"] == "muse-spark-1.2-contributor"
    gaps = _rows(data / "probe_gaps.jsonl")
    assert any(g["model"] == "muse-spark-1.2-contributor"
               and g["action"] == "replace-or-exclude (agent)" for g in gaps), gaps


# --- 5. a 400 only counts when its BODY names the model ---------------------
#
# 2026-12-11 sharpening: status alone is not enough for 400. Live rows show a
# bare 'HTTP 400' (probe shape), 'Provider returned error' (upstream passthrough)
# and 'You have insufficient credits' (billing) all being auto-"fixed" into
# version renames — including the same 1.2 <-> 1.3 pair the 402 outage invented.

CREDITS_400 = ('HTTP 400: {"error":{"message":"You have insufficient credits to '
               'make this request. Please purchase more credits to continue using '
               'the service.","code":"BAD_REQUEST"}}')


def test_insufficient_credits_400_is_not_an_id_error(tmp_path):
    srv, base = _serve(["muse-spark-1.3-contributor"])
    try:
        env, data = _env(tmp_path,
                         [_down_one("commandcode-2", "muse-spark-1.2-contributor", CREDITS_400)],
                         providers=[_provider("commandcode-2", base)])
        p = _run(env, "--runs", "5")
    finally:
        srv.shutdown()
    assert p.returncode == 0, p.stderr
    assert _rows(data / "probe_fixes.jsonl") == [], "billing 400 must not rename a lane"
    assert _rows(data / "probe_gaps.jsonl") == []
    assert "EXCLUDED commandcode-2 muse-spark-1.2-contributor" in p.stdout, p.stdout
    assert "1 excluded as non-id" in p.stdout, p.stdout


def test_bare_400_without_a_model_signal_is_not_an_id_error(tmp_path):
    srv, base = _serve(["muse-spark-1.3-contributor"])
    try:
        env, data = _env(tmp_path,
                         [_down_one("opencode-go", "hy3-preview", "HTTP 400")],
                         providers=[_provider("opencode-go", base)])
        p = _run(env, "--runs", "5")
    finally:
        srv.shutdown()
    assert p.returncode == 0, p.stderr
    assert _rows(data / "probe_fixes.jsonl") == []
    assert _rows(data / "probe_gaps.jsonl") == []


def test_400_that_names_the_model_is_still_an_id_error(tmp_path):
    srv, base = _serve(["hy4-preview"])
    try:
        env, data = _env(tmp_path,
                         [_down_one("opencode-go", "hy3-preview",
                                    'HTTP 400: {"error":{"message":"unknown model: hy3-preview"}}')],
                         providers=[_provider("opencode-go", base)])
        p = _run(env, "--runs", "5")
    finally:
        srv.shutdown()
    fixes = _rows(data / "probe_fixes.jsonl")
    assert len(fixes) == 1 and fixes[0]["fix_to"] == "hy4-preview", (p.stdout, fixes)


def test_410_retired_is_still_an_id_error(tmp_path):
    """410 Gone is how ollama-cloud retires an id — it must stay actionable."""
    env, data = _env(
        tmp_path,
        [_down_one("ollama-cloud", "deepseek-v4-flash:0731",
                   'HTTP 410: {"error":{"message":"deepseek-v4-flash:0731 was retired"}}')],
        providers=[_provider("ollama-cloud", "http://127.0.0.1:9")])
    p = _run(env, "--runs", "5")
    assert "1 invalid-model-id failure" in p.stdout, p.stdout
    gaps = _rows(data / "probe_gaps.jsonl")
    assert len(gaps) == 1 and gaps[0]["model"] == "deepseek-v4-flash:0731", gaps


def test_provider_rules_explanation_still_fires_for_a_non_id_400(tmp_path):
    """provider_rules explains PROBE SHAPE — it must not be masked by the scope fix."""
    data = tmp_path / "data"
    data.mkdir(parents=True, exist_ok=True)
    _write(data / "provider_rules.jsonl",
           [{"provider": "opencode-go", "rule": "probe-400-artifact",
             "explains_probe": ["missingx-opencode-session|400"],
             "detail": "x-opencode-session header required", "valid_to": None}])
    state = tmp_path / "state"
    state.mkdir(parents=True, exist_ok=True)
    _write(state / "health.jsonl",
           [_down_one("opencode-go", "glm-5.3-flash", "HTTP 400")])
    _write(data / "probe_fixes.jsonl", [])
    _write(data / "probe_excludes.jsonl", [])
    _write(data / "probe_gaps.jsonl", [])
    _write(data / "probe_providers.jsonl", [])
    env_file = tmp_path / "env-file"
    env_file.write_text("")
    env = dict(os.environ)
    env.update({"ROUTING_DATA_DIR": str(data), "ROUTER_STATE_DIR": str(state),
                "MODELSDEV_CACHE": str(tmp_path / "none.json"),
                "ROUTER_ENV_FILE": str(env_file)})
    p = _run(env, "--runs", "5")
    assert "EXPLAINED opencode-go glm-5.3-flash" in p.stdout, p.stdout
    assert "1 explained by provider_rules" in p.stdout, p.stdout
    assert _rows(data / "probe_gaps.jsonl") == []
