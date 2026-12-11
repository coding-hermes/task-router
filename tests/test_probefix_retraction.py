"""2026-12-11 — probefix_retract_false_ids: the data half of the id-scope fix.

The scanner fix stops NEW false "renames". This verb removes the ones already
written to probe_fixes.jsonl (which router_wire_ids.py feeds dispatch from) and
leaves a greppable audit trail in probe_retractions.jsonl.

Contract under test:
  1. an auto row whose evidence was 402/429/billing is retracted,
  2. an auto row with a real id signal (404 Model not found) is preserved,
  3. a VERIFIED row (source != 'auto') is never auto-retracted,
  4. untouched lines survive byte-for-byte (append-only ledger discipline),
  5. dry run writes nothing; --apply is idempotent.
"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = ("/home/kara/.hermes/venvs/board/bin/python3"
      if os.path.exists("/home/kara/.hermes/venvs/board/bin/python3") else sys.executable)
SCRIPT = os.path.join(REPO, "scripts", "probefix_retract_false_ids.py")

FALSE_402 = ("auto-fixed on HTTP 402: {\"error\":{\"code\":\"billing_not_configured\","
             "\"message\":\"Billing verification failed ... team_id=1400185462058754\"}}"
             " — muse-spark-1.3-contributor matched in live /models (version rename)")
FALSE_429 = ("auto-fixed on HTTP 429: {\"error\":{\"message\":\"Plan quota exhausted for "
             "the 7-day window (1400 USD).\"}} — openai/gpt-6.1-terra matched in live "
             "/models (version rename)")
REAL_404 = ("auto-fixed on HTTP 404: {\"error\":{\"message\":\"Model not found\"}}"
            " — fireworks-glm-5p3 matched in live /models (version rename)")


def _write(path, rows):
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def _env(tmp_path, rows):
    data = tmp_path / "data"
    data.mkdir(parents=True, exist_ok=True)
    _write(data / "probe_fixes.jsonl", rows)
    env = dict(os.environ)
    env["ROUTING_DATA_DIR"] = str(data)
    return env, data


def _run(env, *args):
    return subprocess.run([PY, SCRIPT, *args], cwd=REPO, env=env,
                          capture_output=True, text=True, timeout=120)


def _rows(path):
    return [json.loads(l) for l in open(path) if l.strip()]


BASE = [
    {"provider": "meta-model", "model": "muse-spark-1.2-contributor",
     "fix_to": "muse-spark-1.3-contributor", "reason": FALSE_402,
     "ts": "2026-12-10T10:04:19+00:00", "source": "auto"},
    {"provider": "xkiro", "model": "openai/gpt-5.6-terra",
     "fix_to": "openai/gpt-6.1-terra", "reason": FALSE_429,
     "ts": "2026-12-10T10:04:19+00:00", "source": "auto"},
    {"provider": "fireworks-ai", "model": "glm-5p2", "fix_to": "fireworks-glm-5p3",
     "reason": REAL_404, "ts": "2026-12-09T01:00:00+00:00", "source": "auto"},
    {"provider": "clinepass", "model": "glm-5.3", "fix_to": "cline-pass/glm-5.3",
     "reason": "battery: 18/18 listed ids probed 200", "ts": "2026-09-09",
     "source": "live probe battery 2026-09-09"},
]


def test_dry_run_writes_nothing(tmp_path):
    env, data = _env(tmp_path, BASE)
    before = open(data / "probe_fixes.jsonl").read()
    p = _run(env)
    assert p.returncode == 0, p.stderr
    assert "2 row(s) would be removed" in p.stdout, p.stdout
    assert open(data / "probe_fixes.jsonl").read() == before
    assert not (tmp_path / "probe_retractions.jsonl").exists()


def test_apply_retracts_only_non_id_auto_rows(tmp_path):
    env, data = _env(tmp_path, BASE)
    p = _run(env, "--apply")
    assert p.returncode == 0, p.stderr
    remaining = _rows(data / "probe_fixes.jsonl")
    kept = {(r["provider"], r["model"]) for r in remaining}
    assert kept == {("fireworks-ai", "glm-5p2"), ("clinepass", "glm-5.3")}, kept
    audit = _rows(tmp_path / "probe_retractions.jsonl")
    assert {(a["provider"], a["model"]) for a in audit} == {
        ("meta-model", "muse-spark-1.2-contributor"), ("xkiro", "openai/gpt-5.6-terra")}
    assert all("not a model-id error" in a["reason"] for a in audit), audit


def test_preserved_lines_are_byte_identical(tmp_path):
    """Append-only ledger discipline: surviving rows keep their exact text."""
    env, data = _env(tmp_path, BASE)
    before = open(data / "probe_fixes.jsonl").read().splitlines(keepends=True)
    _run(env, "--apply")
    after = open(data / "probe_fixes.jsonl").read().splitlines(keepends=True)
    assert after == [before[2], before[3]], (after, before[2], before[3])


def test_apply_is_idempotent(tmp_path):
    env, data = _env(tmp_path, BASE)
    _run(env, "--apply")
    n_audit = len(_rows(tmp_path / "probe_retractions.jsonl"))
    p = _run(env, "--apply")
    assert "none to retract" in p.stdout, p.stdout
    assert len(_rows(tmp_path / "probe_retractions.jsonl")) == n_audit
