#!/usr/bin/env python3
"""Dogfood run 49: time the headline CLI resolve on the seeded HEAD archive."""
import json, os, time, subprocess
ROOT = "/home/kara/.hermes/cache/scratch/task-router-dogfood-20261130-run"
ENV = {
    "TASK_ROUTER_HOME": os.path.join(ROOT, "home"),
    "ROUTER_STATE_DIR": os.path.join(ROOT, "state"),
    "ROUTING_DATA_DIR": os.path.join(ROOT, "data", "tables"),
    "ROUTING_REGISTRY": os.path.join(ROOT, "home", "registry.json"),
    "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
}
RUNNER = "/home/kara/task-router/.venv/bin/router"
out = {"repository": ROOT, "runner": RUNNER, "loadavg_1m": round(os.getloadavg()[0], 2), "runs": []}
for label, n in (("first_launch_after_seed", 1), ("warm_repeat", 6)):
    for _ in range(n):
        t0 = time.monotonic()
        t0 = time.monotonic()
        r = subprocess.run([RUNNER, "spawn", "--profile", "P1_CODING", "--format", "json"],
                           cwd=ROOT, env=ENV, capture_output=True, text=True, timeout=120)
        dt = time.monotonic() - t0
        head = None
        try:
            head = json.loads(r.stdout).get("head", {}).get("provider")
        except Exception:
            head = None
        out["runs"].append({"label": label, "seconds": round(dt, 3), "rc": r.returncode, "head_provider": head})
with open(os.path.join(ROOT, "evidence", "spawn-timing.json"), "w") as f:
    json.dump(out, f, indent=2)
print(json.dumps({
    "loadavg_1m": out["loadavg_1m"],
    "first": out["runs"][0],
    "warm_s": [r["seconds"] for r in out["runs"][1:]],
    "all_rc0": all(r["rc"] == 0 for r in out["runs"]),
}, indent=2))
