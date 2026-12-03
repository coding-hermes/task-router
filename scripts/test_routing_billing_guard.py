#!/usr/bin/env python3
"""Tests for the routing-billing-guard classifier (kanban
t_billing_guard_explicit_default, 2026-12-02).

The guard lives on the HOST plane — `~/.hermes/scripts/routing-billing-guard.py`
is not git-tracked (there is no toplevel; it is a host script, like
fleet-cooldown-policy.py before SCHED-PERF-006 gave that one a repo copy).
This test is the versioned half of the pair: it loads the deployed file by
path (ROUTING_BILLING_GUARD overrides) and skips when it is absent, so a
checkout without the host plane stays green while this host grades the real
deployed bytes.

Deployed-script pin (AC5 of the card): DEPLOYED_SHA256 below is the sha256 of
the guard this test was written against. `test_deployed_copy_matches_pinned_sha`
fails loud when the deployed file drifts, exactly like the
`.fleet-cooldown-policy.canonical.sha256` sidecar convention — bump the
constant deliberately in the same commit that changes the guard. No registry
file was extended: the cooldown sidecar is a per-script mechanism owned by
fleet-cooldown-policy.py's own --update-canonical path, and the guard has no
such path (adding one is a different card).

What is covered, by card acceptance criterion:
  AC1  explicit-request classification + the pre-fix red-proof
  AC2  default lane derived from config, never hardcoded (+ --json reports it)
  AC3  both directions on the real 2026-11-30 sessions (replay evidence: live
       agent.log* rotated past 11-30, values from the archived watchdog run
       ~/.hermes/cron/output/99023b0c7e50/2026-12-01_05-30-54.md:11-13)
  AC4  the leak arm still fires on a different-requested-provider session
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

GUARD = os.environ.get(
    "ROUTING_BILLING_GUARD", os.path.expanduser("~/.hermes/scripts/routing-billing-guard.py"))
LIVE_CONFIG = os.path.expanduser("~/.hermes/config.yaml")

# sha256 of the deployed guard this test grades (AC5 pin).
DEPLOYED_SHA256 = "d8558ba6e4deabf5da8b694b4b01192ee1afe7c54c8331f348f59faf93d0031c"

# The two sessions the 2026-12-01 05:30 watchdog run flagged. Their evidence
# lines were logged while agent.log* still covered 2026-11-30; today's logs do
# not, so the replay lines below reconstruct the exact values the guard's own
# parser resolved then: provider=deepseek, model=deepseek-v4-flash, no
# `Fallback activated` line (quoted in the archived run output).
SESSION_A = "e90741c2-daf6-4952-8584-74feab9cd42d"
SESSION_B = "b4863aad-edcb-46c9-9366-e66426a03012"
REPLAY_LINES = [
    ("2026-11-30 14:21:26,402", SESSION_B, "GW-OK #5"),
    ("2026-11-30 14:23:12,118", SESSION_A, "Run gitreins guard before commits"),
]


def _load_guard():
    if not os.path.exists(GUARD):
        raise unittest.SkipTest(f"deployed guard not present: {GUARD}")
    # SourceFileLoader (not spec_from_file_location) so the module can be
    # loaded from a non-.py probe path during development.
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader("routing_billing_guard", GUARD)
    spec = importlib.util.spec_from_loader("routing_billing_guard", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def _ts_for(epoch):
    """Log-line timestamp string for an epoch, in the parser's local clock."""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(epoch))


def _turn_line(ts, sid, model, provider, msg="probe"):
    return (f"{ts} INFO [{sid}] agent.turn_context: conversation turn: "
            f"session={sid} model={model} provider={provider} "
            f"platform=api_server history=0 msg='{msg}'\n")


def _fallback_line(ts, sid, frm, to, prov):
    return (f"{ts} INFO [{sid}] agent.chat_completion_helpers: "
            f"Fallback activated: {frm} → {to} ({prov})\n")


def _make_state_db(path, sessions, lanes):
    """Minimal stand-in for state.db: only the columns the guard reads.

    sessions: [(sid, title, source)]
    lanes:    [(sid, model, billing_provider, first_seen, api_call_count)]
    """
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE sessions (id TEXT PRIMARY KEY, title TEXT, source TEXT);
        CREATE TABLE session_model_usage (
            session_id TEXT, model TEXT, billing_provider TEXT,
            billing_base_url TEXT DEFAULT '', billing_mode TEXT DEFAULT '',
            task TEXT DEFAULT '', api_call_count INTEGER DEFAULT 0,
            first_seen REAL, last_seen REAL);
    """)
    con.executemany("INSERT INTO sessions VALUES (?,?,?)", sessions)
    con.executemany(
        "INSERT INTO session_model_usage(session_id, model, billing_provider,"
        " first_seen, last_seen, api_call_count) VALUES (?,?,?,?,?,?)",
        [(sid, model, prov, first_seen, first_seen + 60, calls)
         for sid, model, prov, first_seen, calls in lanes])
    con.commit()
    con.close()


def _cfg_text(provider="zai-glm", model="glm-5.3-flash"):
    return (
        "model:\n"
        f"  provider: {provider}\n"
        f"  default: {model}\n"
        "  context_length: 1000000\n"
        "  fallback_providers:\n"
        "    - deepseek-foreman/deepseek-flash\n"
        "providers:\n"
        f"  {provider}:\n"
        "    base_url: https://api.z.ai/api/coding/paas/v4\n"
        "    api_key_env: ZAI_API_KEY\n"
        "    models:\n"
        "      - glm-5.3-flash\n"
        "      - glm-4.7\n"
        "  zai-glm-default:\n"
        "    base_url: https://api.z.ai/api/coding/paas/v4\n"
        "    api_key_env: ZAI_DEFAULT_API_KEY\n"
        "    models:\n"
        "      - glm-5.3-flash\n"
        "  deepseek:\n"
        "    base_url: https://api.deepseek.com/v1\n"
        "    models:\n"
        "      - deepseek-v4-flash\n"
        "other:\n"
        "  provider: zai-glm\n"
    )


def _run(mod, argv, env=None):
    """Call main() in-process; return (rc, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    old = dict(os.environ)
    try:
        if env:
            os.environ.update(env)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = mod.main(argv)
    finally:
        os.environ.clear()
        os.environ.update(old)
    return rc, out.getvalue(), err.getvalue()


class ClassifyUnitTest(unittest.TestCase):
    """AC1 — pure classifier, no database, no logs."""

    def setUp(self):
        self.mod = _load_guard()
        self.family = {"zai-glm", "zai-glm-default"}
        self.lane = {"billing_provider": "zai-glm-default",
                     "model": "glm-5.3-flash", "first_seen": 100.0}

    def test_explicit_request_billed_to_the_same_lane(self):
        ev = {"requested": {("zai-glm", "glm-5.3-flash")}, "fallbacks": [],
              "first_ts": 100.0, "last_ts": 200.0}
        self.assertEqual(
            self.mod.classify(self.lane, ev, self.family, True, 50.0),
            self.mod.EXPLICIT)

    def test_pre_fix_classifier_reads_the_same_evidence_as_a_leak(self):
        """Red-proof for AC1: with explicit detection off, the identical
        evidence takes the leak branch."""
        ev = {"requested": {("zai-glm", "glm-5.3-flash")}, "fallbacks": [],
              "first_ts": 100.0, "last_ts": 200.0}
        self.assertEqual(
            self.mod.classify(self.lane, ev, self.family, True, 50.0,
                              explicit_enabled=False),
            self.mod.LEAK)

    def test_sub_request_billed_to_the_lane_without_fallback_is_a_leak(self):
        ev = {"requested": {("openrouter", "google/gemma-3-4b-it")},
              "fallbacks": [], "first_ts": 100.0, "last_ts": 200.0}
        self.assertEqual(
            self.mod.classify(self.lane, ev, self.family, True, 50.0),
            self.mod.LEAK)

    def test_same_evidence_on_a_side_lane_is_aux_not_leak(self):
        ev = {"requested": {("openrouter", "google/gemma-3-4b-it")},
              "fallbacks": [], "first_ts": 100.0, "last_ts": 200.0}
        self.assertEqual(
            self.mod.classify(self.lane, ev, self.family, False, 50.0),
            self.mod.AUX)

    def test_logged_fallback_explains_the_lane(self):
        ev = {"requested": {("openrouter", "google/gemma-3-4b-it")},
              "fallbacks": [("google/gemma-3-4b-it", "glm-5.3-flash",
                             "zai-glm-default")],
              "first_ts": 100.0, "last_ts": 200.0}
        self.assertEqual(
            self.mod.classify(self.lane, ev, self.family, True, 50.0),
            self.mod.FALLBACK)

    def test_evidence_truncated_by_rotation_is_unattributable(self):
        ev = {"requested": {("openrouter", "google/gemma-3-4b-it")},
              "fallbacks": [], "first_ts": 500.0, "last_ts": 600.0}
        self.assertEqual(
            self.mod.classify(self.lane, ev, self.family, True, 50.0),
            self.mod.TRUNCATED)

    def test_no_evidence_inside_coverage_fails_closed(self):
        self.assertEqual(
            self.mod.classify(self.lane, None, self.family, True, 50.0),
            self.mod.NO_EVIDENCE)

    def test_no_evidence_before_coverage_is_not_a_leak_claim(self):
        self.assertEqual(
            self.mod.classify(self.lane, None, self.family, True, 5000.0),
            self.mod.OUTSIDE_COVERAGE)


class ConfigResolutionTest(unittest.TestCase):
    """AC2 — the scanned lane comes from config (or flags), never hardcoded."""

    def setUp(self):
        self.mod = _load_guard()
        self.tmp = tempfile.mkdtemp(prefix="rbg-cfg-")
        self.cfg = os.path.join(self.tmp, "config.yaml")
        with open(self.cfg, "w") as fh:
            fh.write(_cfg_text())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_fixture_config_resolves_its_own_default(self):
        r = self.mod.resolve_default(self.cfg)
        self.assertEqual(r["provider"], "zai-glm")
        self.assertEqual(r["model"], "glm-5.3-flash")
        self.assertEqual(r["source"], "config")
        self.assertIsNone(r["config_error"])

    def test_family_is_base_url_and_model_derived(self):
        """zai-glm and zai-glm-default are the same upstream lane under two
        key names — requested-provider matching must fold them, or every
        explicit zai-glm request reads as a leak."""
        r = self.mod.resolve_default(self.cfg)
        self.assertEqual(r["family"], {"zai-glm", "zai-glm-default"})

    def test_different_default_in_fixture_is_honoured(self):
        with open(self.cfg, "w") as fh:
            fh.write(_cfg_text(provider="deepseek", model="deepseek-v4-flash"))
        r = self.mod.resolve_default(self.cfg)
        self.assertEqual((r["provider"], r["model"]),
                         ("deepseek", "deepseek-v4-flash"))

    def test_missing_config_fails_closed_with_a_reason(self):
        r = self.mod.resolve_default(os.path.join(self.tmp, "nope.yaml"))
        self.assertIsNotNone(r["config_error"])
        self.assertEqual(r["source"], "last-resort")

    def test_parser_ignores_the_rest_of_the_file(self):
        cfg = self.mod.parse_config_min(self.cfg)
        self.assertEqual(cfg["provider"], "zai-glm")
        self.assertIn("deepseek", cfg["providers"])
        self.assertEqual(cfg["providers"]["deepseek"]["base_url"],
                         "https://api.deepseek.com/v1")

    @unittest.skipUnless(os.path.exists(LIVE_CONFIG), "no live config")
    def test_live_config_names_the_current_default(self):
        """AC2 live half, data-driven: the guard must resolve whatever the LIVE
        config declares, never a frozen pair.

        This used to pin zai-glm/glm-5.3-flash (the default when the card was
        filed). The owner flips the gateway default without touching this
        repo, so a frozen literal reds the suite on a config change that is
        nobody's defect, while proving nothing about the resolver. Assert
        agreement with the config's OWN model block instead: it still fails if
        the resolver invents, drops or rewrites a provider/model."""
        cfg = self.mod.parse_config_min(LIVE_CONFIG)
        r = self.mod.resolve_default(LIVE_CONFIG)
        self.assertIsNone(r["config_error"])
        self.assertEqual(r["source"], "config")
        self.assertTrue(r["provider"], "live config has no model.provider")
        self.assertTrue(r["model"], "live config has no model.default")
        self.assertEqual(
            (r["provider"], r["model"]), (cfg["provider"], cfg["model"]),
            f"resolver disagrees with the live config's own model block "
            f"(resolved {r['provider']}/{r['model']}, "
            f"config says {cfg['provider']}/{cfg['model']})")


class HermeticEvidenceTest(unittest.TestCase):
    """AC1/AC4 end to end over a fixture state.db + fixture logs."""

    def setUp(self):
        self.mod = _load_guard()
        self.tmp = tempfile.mkdtemp(prefix="rbg-hermetic-")
        self.db = os.path.join(self.tmp, "state.db")
        self.logs = os.path.join(self.tmp, "logs")
        os.makedirs(self.logs)
        self.cfg = os.path.join(self.tmp, "config.yaml")
        with open(self.cfg, "w") as fh:
            fh.write(_cfg_text())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _argv(self, *extra):
        return ["--since", "1000", "--config", self.cfg, "--state-db", self.db,
                "--log-dir", self.logs, *extra]

    def _write_log(self, *lines):
        with open(os.path.join(self.logs, "agent.log"), "w") as fh:
            fh.writelines(lines)

    def test_explicit_request_exits_zero_and_is_named(self):
        _make_state_db(
            self.db,
            [("s1", "sched tick", "api_server")],
            [("s1", "glm-5.3-flash", "zai-glm-default", 1500.0, 6)])
        self._write_log(_turn_line(_ts_for(1500.0) + ",000", "s1",
                                   "glm-5.3-flash", "zai-glm"))
        rc, out, err = _run(self.mod, self._argv())
        self.assertEqual(rc, 0, msg=f"out={out}\nerr={err}")
        self.assertIn("EXPLICIT", err)
        self.assertIn("sched tick", err.replace("'", ""))
        self.assertNotIn("ROUTING-REGRESSION", out)

    def test_explicit_branch_off_re_fails_the_same_fixture(self):
        _make_state_db(
            self.db,
            [("s1", "sched tick", "api_server")],
            [("s1", "glm-5.3-flash", "zai-glm-default", 1500.0, 6)])
        self._write_log(_turn_line(_ts_for(1500.0) + ",000", "s1",
                                   "glm-5.3-flash", "zai-glm"))
        rc, out, _err = _run(self.mod, self._argv(),
                            env={"ROUTING_GUARD_DISABLE_EXPLICIT": "1"})
        self.assertEqual(rc, 1)
        self.assertIn("ROUTING-REGRESSION", out)

    def test_leak_arm_still_fires_on_a_different_requested_provider(self):
        """AC4 — billed on the default, evidence names another provider, no
        `Fallback activated` line: still a regression."""
        _make_state_db(
            self.db,
            [("s1", "worker task", "api_server")],
            [("s1", "glm-5.3-flash", "zai-glm-default", 1500.0, 40)])
        self._write_log(_turn_line(_ts_for(1500.0) + ",000", "s1",
                                   "openai/gpt-6-luna", "openrouter"))
        rc, out, _err = _run(self.mod, self._argv())
        self.assertEqual(rc, 1)
        self.assertIn("ROUTING-REGRESSION", out)
        self.assertIn("worker task", out.replace("'", ""))

    def test_logged_fallback_is_capacity_not_regression(self):
        _make_state_db(
            self.db,
            [("s1", "worker task", "api_server")],
            [("s1", "glm-5.3-flash", "zai-glm-default", 1500.0, 40)])
        self._write_log(
            _turn_line(_ts_for(1500.0) + ",000", "s1",
                       "openai/gpt-6-luna", "openrouter"),
            _fallback_line(_ts_for(1505.0) + ",000", "s1",
                           "openai/gpt-6-luna", "glm-5.3-flash",
                           "zai-glm-default"))
        rc, _out, err = _run(self.mod, self._argv())
        self.assertEqual(rc, 0)
        self.assertIn("fell back", err)

    def test_json_reports_the_resolved_default_and_agrees_with_text(self):
        """AC2/JSON: the machine view names the lane it scanned, and its ok
        flag matches the text exit code (the old build disagreed)."""
        _make_state_db(
            self.db,
            [("s1", "sched tick", "api_server")],
            [("s1", "glm-5.3-flash", "zai-glm-default", 1500.0, 6)])
        self._write_log(_turn_line(_ts_for(1500.0) + ",000", "s1",
                                   "glm-5.3-flash", "zai-glm"))
        rc, out, _err = _run(self.mod, self._argv("--json"))
        payload = json.loads(out)
        self.assertEqual(rc, 0)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["default_provider"], "zai-glm")
        self.assertEqual(payload["default_model"], "glm-5.3-flash")
        self.assertEqual(payload["scanned_model"], "glm-5.3-flash")
        self.assertEqual(payload["explicit"], 1)

    def test_flag_mode_keeps_the_gateway_default_labelled_as_config(self):
        """--provider audits a lane; the reported gateway default must stay
        the config default, not echo the flag (the bug's landing lane)."""
        _make_state_db(
            self.db,
            [("s1", "payg tick", "api_server")],
            [("s1", "deepseek-v4-flash", "deepseek", 1500.0, 6)])
        self._write_log(_turn_line(_ts_for(1500.0) + ",000", "s1",
                                   "deepseek-v4-flash", "deepseek"))
        rc, out, _err = _run(self.mod, self._argv(
            "--provider", "deepseek", "--json"))
        payload = json.loads(out)
        self.assertEqual(rc, 0)
        self.assertEqual(payload["scanned_providers"], ["deepseek"])
        self.assertIsNone(payload["scanned_model"])
        self.assertEqual(payload["default_provider"], "zai-glm")
        self.assertEqual(payload["default_model"], "glm-5.3-flash")
        self.assertEqual(payload["default_source"], "config")

    def test_unreadable_config_fails_closed(self):
        _make_state_db(self.db, [], [])
        self._write_log()
        rc, _out, err = _run(self.mod, ["--since", "1000",
                                       "--config", os.path.join(self.tmp, "nope"),
                                       "--state-db", self.db,
                                       "--log-dir", self.logs])
        self.assertEqual(rc, 2)
        self.assertIn("CANNOT resolve", err)


class LiveWindowTest(unittest.TestCase):
    """AC3 — both directions on the real 2026-11-30 sessions.

    The rows are COPIED from the live state.db at test time (never invented):
    live agent.log* rotated past 2026-11-30, so the turn lines are replayed
    from the archived watchdog output while the billing rows come straight
    from the live DB. Only these two sessions are copied — pointing the guard
    at the whole live DB would drag in every later deepseek lane, which a
    two-line replay log cannot attribute.
    """

    def setUp(self):
        self.mod = _load_guard()
        self.live_db = os.path.expanduser("~/.hermes/state.db")
        if not os.path.exists(self.live_db):
            raise unittest.SkipTest("no live state.db")
        con = sqlite3.connect(f"file:{self.live_db}?mode=ro", uri=True)
        try:
            sessions = con.execute(
                "SELECT id, title, source FROM sessions WHERE id IN (?, ?)",
                (SESSION_A, SESSION_B)).fetchall()
            lanes = con.execute(
                "SELECT session_id, model, billing_provider, first_seen,"
                " api_call_count FROM session_model_usage"
                " WHERE session_id IN (?, ?) ORDER BY first_seen",
                (SESSION_A, SESSION_B)).fetchall()
        finally:
            con.close()
        if len(sessions) != 2 or not lanes:
            raise unittest.SkipTest(
                "2026-11-30 sessions have rolled out of state.db")
        self.tmp = tempfile.mkdtemp(prefix="rbg-replay-")
        self.db = os.path.join(self.tmp, "state.db")
        _make_state_db(self.db, sessions, lanes)
        self.since = min(row[3] for row in lanes) - 60
        self.logs = os.path.join(self.tmp, "logs")
        os.makedirs(self.logs)
        with open(os.path.join(self.logs, "agent.log"), "w") as fh:
            for ts, sid, msg in REPLAY_LINES:
                fh.write(_turn_line(ts, sid, "deepseek-v4-flash", "deepseek",
                                    msg))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _argv(self):
        return ["--since", str(self.since), "--provider", "deepseek",
                "--state-db", self.db, "--log-dir", self.logs]

    def test_explicit_requests_exit_zero_and_are_named(self):
        rc, out, err = _run(self.mod, self._argv())
        self.assertEqual(rc, 0, msg=f"out={out}\nerr={err}")
        self.assertIn("EXPLICIT", err)
        self.assertIn("Run gitreins guard before commits", err)
        self.assertIn("GW-OK #5", err)

    def test_flipping_the_explicit_branch_off_fails_the_same_window(self):
        rc, out, _err = _run(self.mod, self._argv(),
                            env={"ROUTING_GUARD_DISABLE_EXPLICIT": "1"})
        self.assertEqual(rc, 1)
        self.assertIn("ROUTING-REGRESSION", out)
        self.assertIn("Run gitreins guard before commits", out)
        self.assertIn("GW-OK #5", out)


class DeployPinTest(unittest.TestCase):
    """AC5 — the deployed host file is pinned by sha256 here."""

    def test_deployed_copy_matches_pinned_sha(self):
        if not os.path.exists(GUARD):
            raise unittest.SkipTest(f"deployed guard not present: {GUARD}")
        if DEPLOYED_SHA256 == "PENDING":  # pragma: no cover - guard
            self.skipTest("pin not yet stamped")
        got = subprocess.run(["sha256sum", GUARD], capture_output=True,
                             text=True, check=True).stdout.split()[0]
        self.assertEqual(
            got, DEPLOYED_SHA256,
            "deployed routing-billing-guard.py changed without updating the "
            "pin — review the diff, run the gate arm, then bump DEPLOYED_SHA256")


if __name__ == "__main__":
    unittest.main(verbosity=2)
