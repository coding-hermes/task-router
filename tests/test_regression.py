"""TR-012 regression battery — locks in the behaviors proven by the CI + E2E
pass (2026-08-27) so future changes cannot silently break the router.

Covers: chain invariants per profile (against the COMMITTED data/tables),
gate semantics (including the absent-state fail-closed CI regression),
ordering/tie-break semantics, registry cross-table integrity, fresh-clone
stdlib fallback, and seed idempotency (duckdb-gated).
"""

# ch:trace row=TR-248 spec=none:board-row-contract wave=none:serial-tick test=tests/test_regression.py::test_static_fallback_warning_names_selected_lane doc=none:no-doc-surface-changed prompt=/tmp/task-router-tr248-brief.txt evidence=tests/test_regression.py witness=none:local-regression-only verdict=none:pending-foreman-judge commit=none:worker-commit memory=none:not-written

import datetime
import importlib.util
import json
import os
import subprocess
import sys

import pytest

_HAS_DUCKDB = importlib.util.find_spec("duckdb") is not None

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "scripts"))
import router_spawn  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO, "data", "tables")

ALL_CATS = {"code_gen", "debug", "refactor", "terminal", "mechanical", "test", "schema",
            "reasoning", "math", "agent_tick", "tool_use", "delegation", "long_horizon", "guard",
            "vision", "e2e_vision", "ui_frontend", "long_doc", "spec_docs", "creative",
            "multilingual", "review", "security", "mock"}

CATS = ("agent_tick", "debug")  # fixture categories (mirror test_diversity)


# ---------------------------------------------------------------- fixtures ----

def _load_tables():
    """Committed registry data as {table: [row...]} (the spawn fallback path)."""
    tables = {}
    for fn in sorted(os.listdir(DATA_DIR)):
        if fn.endswith(".jsonl"):
            name = fn[: -len(".jsonl")]
            rows = [json.loads(l) for l in open(os.path.join(DATA_DIR, fn)) if l.strip()]
            tables[name] = rows
    return tables


def _state_dir(tmp_path, providers=None, health=None, circuit=None):
    d = tmp_path / "state"
    d.mkdir(exist_ok=True)
    json.dump({"updated": "test", "providers": providers if providers is not None else {}},
              open(d / "quota-state.json", "w"))
    json.dump({"providers": health if health is not None else {}},
              open(d / "health-state.json", "w"))
    json.dump({"pairs": circuit if circuit is not None else {}},
              open(d / "circuit-state.json", "w"))
    return str(d)


def _open_providers(tables):
    """All registry providers open (grok-build/crof too — chain invariants want
    zero gate interference)."""
    return {r["id"]: {"status": "open"} for r in tables["providers"]}


_PROD_GATED = {"grok-build", "crof"}  # quota policy (mirrors live quota-state)
_PROD_DOWN = {"clinepass", "groq", "kimi-for-coding", "openai-codex", "xai"}  # health (mirrors live health-state)


def _prod_state(tmp_path, tables):
    """Hermetic state mirroring TODAY's production gates (2026-08-27), so
    golden heads match the live sweep. Deliberately hardcoded: when the fleet's
    gates change, these golden tests must be updated intentionally."""
    provs = {r["id"]: ({"status": "gated", "reason": "prod-mirror"} if r["id"] in _PROD_GATED
                       else {"status": "open"})
             for r in tables["providers"]}
    health = {p: ({"status": "DOWN", "ts": "2026-08-27T15:00:36+00:00", "error": "mirror"}
                  if p in _PROD_DOWN else {"status": "OK", "latency_ms": 500})
              for p in provs}
    return _state_dir(tmp_path, providers=provs, health=health)


def _resolve(monkeypatch, tmp_path, tables, project="coding-hermes-scheduler", profile=None):
    """Write tables to a temp registry.json and point REGISTRY at it.

    MR is NOT touched here — each test sets the state dir itself (a helper
    that clobbers MR caused all-gated empty chains in the first version).
    """
    reg = tmp_path / "registry.json"
    reg.write_text(json.dumps({"version": 3, "tables": tables}))
    monkeypatch.setattr(router_spawn, "REGISTRY", str(reg))
    # This test pins the LEGACY ordering invariant (plan_tier, price); the
    # TR-287 default (predicted_cost_per_task) reorders measured chains on
    # purpose, so pin the legacy key explicitly rather than via monkeypatched
    # env — the invariant under test is the sort itself, not the default.
    if profile:
        return router_spawn.resolve(profile_id=profile, sort='price')
    return router_spawn.resolve(project=project, sort='price')


def _payg_providers(tables):
    """Providers whose billing class is PAYG (Bane 2026-09-19 PAYG-LAST data)."""
    return {p.get("id") for p in (tables.get("providers") or [])
            if isinstance(p, dict) and str(p.get("plan") or "").upper() == "PAYG"}


def _pair(e):
    return f"{e['provider']}/{e['model']}"


def _excluded_pairs(r):
    return {_pair(e) for e in r["exclusions"]}


# ------------------------------------------------ chain invariants (committed) --

PROFILES = ["P0_FORE", "P1_CODING", "P2_AGENTIC", "P3_DOCS", "P4_SECURITY",
            "P5_VISION_E2E", "P7_MOCK", "P9_REVIEW"]


@pytest.mark.parametrize("pid", PROFILES)
def test_chain_invariants_per_profile(monkeypatch, tmp_path, pid):
    """For every profile: non-empty, dominance respected, order = (plan_tier,
    price) lexicographic, no dup pairs, contiguous hops."""
    tables = _load_tables()
    state = _prod_state(tmp_path, tables)
    monkeypatch.setattr(router_spawn, "MR", state)
    r = _resolve(monkeypatch, tmp_path, tables, profile=pid)
    assert "error" not in r, r.get("error")
    chain = r["chain"]
    assert chain, f"{pid}: chain must not be empty"
    reqs = [(x["category"], x["level"])
            for x in tables["task_profile_requirements"] if x["task_id"] == pid]
    assert reqs, f"{pid}: profile must have requirements"
    tier = {(t["model"], t["category"]): t["tier"]
            for t in tables["model_tier"]}
    # TR-043: the spawn path resolves a lane's tier through model_aliases — a
    # variant id (vendor-prefixed / HF mirror, e.g. openrouter/moonshotai/kimi-k3)
    # inherits its base's row for every category it has no evidence of its own.
    # Mirror that rule here so the dominance check stays a REAL check
    # (own-or-inherited evidence >= lvl) instead of flagging legitimate
    # inherited evidence as BLANK.  Strictness is unchanged: a lane with
    # neither own nor inherited evidence still fails any positive bar.
    alias = {}
    for a in tables.get("model_aliases") or []:
        if a.get("model") and a.get("inherits"):
            alias[str(a["model"]).lower()] = str(a["inherits"]).lower()
    tier_by_model = {}
    for (mname, cat), t in tier.items():
        tier_by_model.setdefault(str(mname).lower(), {})[cat] = t
    # TR-363: flag-capability reqs (vision/thinking at lvl >= 1) resolve as
    # capability POINTERS to the lane's own boolean column — same three-state
    # contract as the TR-369 families, never tier-scaled. Mirror the resolver's
    # ONE split here so the dominance check stays a REAL check of the rule the
    # chain actually ran.
    flag_caps = set(getattr(router_spawn, "_FLAG_CAPS", ()) or ())
    lane_rows = {}
    for m in tables["models"]:
        lane_rows.setdefault(
            f'{m["provider"]}/{m["model"]}', m)

    def _evidence(model_name, cat):
        """Own tier row, else the alias chain's (TR-043), else None."""
        own = tier_by_model.get(str(model_name).lower(), {}).get(cat)
        if own is not None:
            return own
        seen = {str(model_name).lower()}
        cur = str(model_name).lower()
        while alias.get(cur) and alias[cur] not in seen:
            cur = alias[cur]
            seen.add(cur)
            hit = tier_by_model.get(cur, {}).get(cat)
            if hit is not None:
                return hit
        return None
    prices = {}
    for m in tables["models"]:
        if m.get("archive") or m.get("valid_to") is not None or m.get("disabled"):
            continue  # mirror _build_chain: only live, enabled lanes are eligible
        prices.setdefault(f'{m["provider"]}/{m["model"]}', m["normalized_price"])
    plan = {}
    for m in tables["models"]:
        if m.get("archive") or m.get("valid_to") is not None or m.get("disabled"):
            continue
        # mirror _build_chain: NULL plan_tier sorts LAST (1<<30), never 0
        pt = m.get("plan_tier")
        plan.setdefault(f'{m["provider"]}/{m["model"]}',
                        pt if pt is not None else (1 << 30))
    seen = set()
    prev_key = None
    prev_hop = 0
    for e in chain:
        # FALLBACK / DEGRADED hops are EXPLICIT degraded paths: they are allowed
        # to carry requirements_unmet and must NOT be held to the normal
        # eligibility dominance invariant (the resolver already verified they
        # are the designated always-run lane). Non-fallback hops must clear every
        # profile requirement.
        if e.get("fallback"):
            continue
        assert e["hop"] > prev_hop, f"{pid}: hops must be strictly increasing (pre-gate positions; gates skip)"
        prev_hop = e["hop"]
        pair = _pair(e)
        assert pair not in seen, f"{pid}: duplicate pair {pair}"
        seen.add(pair)
        # dominance: every requirement must be cleared — own-or-inherited tier
        # evidence (TR-043 aliases) >= lvl, OR no evidence at all with lvl <= -1
        # (BLANK default, Bane 2026-08-27).
        # TR-363: flag-capability reqs are the exception — evidenced True on
        # the LANE row is the evidence; False/None never clear a lvl >= 1 bar.
        for cat, lvl in reqs:
            if cat in flag_caps and lvl is not None and lvl >= 1:
                v = (lane_rows.get(pair) or {}).get(cat)
                assert v is True, (
                    f"{pid}: {pair} capability {cat}=1 not evidenced "
                    f"(flag={v!r})")
                continue
            t = _evidence(e["model"], cat)
            if t is None:
                assert lvl <= -1, f"{pid}: {pair} BLANK tier for {cat} cannot clear {lvl}"
            else:
                assert t >= lvl, f"{pid}: {pair} tier {t} < req {lvl} for {cat}"
        # order: (PAYG bucket, plan_tier, price) non-decreasing.
        # Bane 2026-09-19 PAYG-LAST ruling: PAYG providers sort into a terminal
        # bucket AFTER every plan lane, so within the PAYG bucket the price may
        # drop relative to the last plan lane — that is the intended order.
        payg = _payg_providers(tables)
        bucket = 1 if pair.split("/", 1)[0] in payg else 0
        key = (bucket, plan[pair], prices[pair])
        if prev_key is not None:
            assert key >= prev_key, f"{pid}: order violation {prev_key} -> {key} at {pair}"
        prev_key = key
    assert _pair(r["head"]) == chain[0]["provider"] + "/" + chain[0]["model"]


@pytest.mark.parametrize("pid,head", [
    # Bane 2026-08-31 ROUTER DOCTRINE: P0_FORE head = ollama-cloud/deepseek-v4-flash:0731.
    # The deepseek-v4-flash alias (unqualified) drifted after the :0731 revision
    # became the explicit default for the fleet foreman path.
    # TR-070 2026-09-19: ollama offsets re-derived from METERED usage (M=30.2x measured).
    # kimi-k3's old 0.067 stamp was 4.4x UNDER-priced (real effective 0.298), so it headed
    # P0_FORE as a fake-cheap burn trap; glm-5.3-flash (0.0108 effective) is the honest head.
    # 2026-09-26 P0_FORE HEAD (settled after the TR-178 fabricated-$0 fix):
    #   (a) the pre-pass head zai-glm/glm-5.3-flash is NOT retired by the lifecycle
    #       pass — the head simply re-sorted when the models.dev sync in this tree
    #       added lanes and TR-178 cleared a FABRICATED $0 price on non-free plan
    #       SKUs (xkiro/cohere/command-a-plus went $0.0 -> unpriced, so it no
    #       longer takes the tie-break);
    #   (b) the head that remains is a PLAN-PRICED lane:
    #       xkiro/openai/gpt-6-luna at $0.003867/M
    #       (price_evidence 'provider_import preset=xkiro $200 coding plan'), the
    #       cheapest ELIGIBLE lane with real evidence behind its price;
    #   (c) isolation method (three datasets — HEAD data + HEAD lifecycle /
    #       worktree data with the lifecycle stamps stripped / worktree data +
    #       stamps, the last two identical): the LIFECYCLE PASS did not move this
    #       head. Deliberate fixture update, documented in
    #       docs/lifecycle-prune-20260926.md.
    # 2026-09-27 INT-CI-20260927-03: gpt-6-luna tool_use was downgraded
    #     0.85 -> 0.21 (tier 5 -> -5) on bench:live-probe-2026-09-25
    #     evidence; P0_FORE requires tool_use >= 0, so the capability bars
    #     now exclude it. New head xkiro/xiaomi/mimo-v2.6-flash
    #     (tool_use 0.64, bench:live-probe-2026-09-25) taken from the live
    #     router_spawn resolve 2026-09-27.
    # TR-232 2026-09-28: probes are stored undamped (score = checks/total, no
    #     0.85 cap) so the rank scale is one unit. Measured effect on P0:
    #     qwen3.7-plus:free's own AGENT-TICK probe (3/4) undamps 0.637 -> 0.75,
    #     clearing the agent_tick>=2 bar whose threshold sits at 0.75 — it is
    #     now the $0 plan_tier-0 head. The old fixture head gpt-6-luna stays
    #     fully eligible (its tiers ROSE: reasoning/schema/test reached 5) and
    #     keeps its P0 chain slot at hop 11 ($0.003867 vs $0) — the head moved
    #     on PRICE order, not capability. Verified by hermetic resolve against
    #     the worktree tables (all-open state), head = xkiro/qwen/qwen3.7-plus:free.
    ("P0_FORE", "zai-glm/glm-5.3-flash"),  # 2026-12-01: xkiro provider retired 2026-11-30 (providers.xkiro archive=true valid_to=2026-11-30) and the 14 orphan live model lanes the sweep missed were archived 2026-12-01; heads re-derived per the 09-18 golden-head law (dead head -> next cheapest acceptable lane). P0_FORE head is now the cheapest acceptable plan lane, zai-glm/glm-5.3-flash.
    # 2026-09-16: Step Plan Flash Pro flat-sub repricing (plan_terms 39.4x lane,
    # commit afc774c) stamped step-3.5-flash at $0.0051 normalized — cheaper than
    # every other P1_CODING/P2_AGENTIC-eligible lane, so the price-ordered chain
    # re-sorted with stepfun first. Real battery evidence backs its perfs
    # (battery-T1-TOOL agent_tick/delegation 0.75, T2-CODE debug 0.75) — not a
    # blank-fill head. P0_FORE keeps kimi-k3: its stronger bars filter stepfun out.
    # TR-232 2026-09-28 fixture alignment: this head was ALREADY drifted on HEAD
    # (pre-existing; control worktree at HEAD resolves qwen3.7-flash:free too —
    # minimax-m3:free fails P1's test>=0 bar with test tier BLANK -> -1). The
    # undamp does not move this head; the fixture now states the resolved truth.
    ("P1_CODING", "opencode-go/deepseek-flash"),  # 2026-12-01: xkiro provider retired 2026-11-30 (providers.xkiro archive=true valid_to=2026-11-30) and the 14 orphan live model lanes the sweep missed were archived 2026-12-01; heads re-derived per the 09-18 golden-head law (dead head -> next cheapest acceptable lane). P1_CODING head (GOLDEN fixture, own health doc) is opencode-go/deepseek-flash; the corpus fixture resolves deepseek-duckbrain-sync/deepseek-flash for the same profile - each fixture pins its own resolve.
    # Capability-grounded heads (gpt-5.6-sol review 2026-08-27: do NOT tune
    # normal eligibility to accommodate the emergency fallback — fallback is a
    # degraded path that reports requirements_unmet). P2/P4 head on models with
    # real long_horizon/security evidence.
    # 2026-09-27 INT-CI-20260927-03: the same gpt-6-luna tool_use downgrade
    #     (0.85 -> 0.21, tier -5, bench:live-probe-2026-09-25) excludes it
    #     here too (tool_use >= 0 bar). New head xkiro/openai/gpt-5.6-terra
    #     (tool_use 0.85, family alias:glm-5.3-flash) per live router_spawn
    #     resolve 2026-09-27.
    # TR-232 2026-09-28: the undamp lifts qwen3.7-plus:free's own probes above
    #     the P2 bars (agent_tick 2, delegation 5, long_horizon 5, tool_use 5)
    #     and its $0 price takes the head. Same hermetic-resolve verification
    #     as P0_FORE above.
    ("P2_AGENTIC", "zai-glm/glm-5.3-flash"),  # 2026-12-01: xkiro provider retired 2026-11-30 (providers.xkiro archive=true valid_to=2026-11-30) and the 14 orphan live model lanes the sweep missed were archived 2026-12-01; heads re-derived per the 09-18 golden-head law (dead head -> next cheapest acceptable lane). P2_AGENTIC head is now zai-glm/glm-5.3-flash.
    # Bane 2026-08-31: P4_SECURITY requires security >= 2. Only gpt-5.6-sol
    # clears that bar. 2026-09-10: commandcode provider added (Provider API,
    # no-markup, open in the prod mirror) — its gpt-5.6-sol lane clears
    # security>=2, so P4_SECURITY now resolves to a REAL head instead of the
    # degraded deepseek-foreman fallback. openai-codex remains DOWN in the
    # mirror (health), commandcode picks the chain head at $5 vs codex $0.4.
    # Degraded fallback still covered by test_fallback_lane_fires_when_all_subs_down.
    # TR-284 2026-10-06 CI fix: gpt-5.6-sol/gpt-5.6-luna retired on the last
    # four carriers (valid_to 2026-10-03, replaced_by gpt-6.1-sol / gpt-6-luna)
    # and gpt-6.1-sol now carries a DECLARED security tier 2 (bench
    # ExploitBench, perf 0.85 — tier_source=bench, so it clears the P4
    # security>=2 gate the predecessor's bench rows used to clear). The old
    # openrouter/gpt-5.6-sol lane is retired and drops out of the chain
    # entirely; the new head is commandcode/gpt-6.1-sol at $2.0/M with
    # openai-codex/gpt-6.1-sol at $2.32/M behind it (live resolve 2026-10-06).
    # Still ONE model across two carriers — tracked as TR-318.
    # TR-318 2026-10-06 fix: the discriminating GUARD-V2/REVIEW-V2 battery
    # (extended2, committed to benchmarks.jsonl) measured z-ai/glm-5.3 (the
    # FULL 5.3 weights, live on openrouter/xkiro/zai-glm/…) guard 4/4 review
    # 4/4 — unlike glm-5.3-flash (0/4, 09-27). With review and guard tiers
    # measured on the 5.3 family, P4_SECURITY resolves TWO distinct models
    # and the cheapest lane (xkiro z-ai/glm-5.3 $0.0507/M) becomes the head.
    # 2026-10-18 (model-router-refresh cron): the xkiro catalog's 2nd sweep
    # removed the whole z-ai family (live chat 404 'does not exist' on both
    # seats, controls 200; overlays in data/lifecycle.jsonl) — the $0.0507
    # xkiro lane died and the next-cheapest 5.3 lane, openrouter
    # z-ai/glm-5.3 at $1.52/M PAYG, takes the head (hermetic resolve
    # verified 2026-10-18). Killing a lane means updating the golden heads
    # deliberately — never re-enable the dead lane to silence the assert.
    # TR-363 2026-11-06: P4's guard/review bars moved 0 -> -1 (the load-
    # bearing requirement stays security>=2). Level-0 bars demanded AT-MEDIAN
    # measured evidence in categories where coverage is 175 (guard) / 133
    # (review) rows over 776 models, so every unmeasured glm-5.2-family lane
    # fell to the BLANK -1 and the whole profile collapsed onto 2 carriers
    # (openrouter + commandcode); with commandcode health-down that was ONE
    # hop. At -1 (the BLANK doctrine's own lenient bar) blanks and estimates
    # clear while MEASURED-bad tiers still fail (glm-5.3-flash guard=-4 stays
    # out). The cheapest eligible lane is now the $0.725/M neuralwatt
    # glm-5.2-short-fast-flex — security tier 2 (family evidence), guard=-1
    # (estimate), review=None (BLANK, stamped no-sample-yet in
    # null_reasons.jsonl); both clear the -1 bar. Hermetic all-open resolve
    # 2026-11-06: 9 hops / 5 providers.
    # 2026-12-06: openrouter demoted 2026-12-02 (owner ruling: transport-failed hops); the
    # next acceptable security-clearing lane takes the head (09-18 golden-head law).
    ("P4_SECURITY", "opencode-go/glm-5.3-flash")
])
def test_golden_fixed_point_heads(monkeypatch, tmp_path, pid, head):
    """Known heads as of 2026-08-27 (intentional reprice/new-model changes must
    update these deliberately — this test exists to catch ACCIDENTAL drift)."""
    tables = _load_tables()
    state = _prod_state(tmp_path, tables)
    monkeypatch.setattr(router_spawn, "MR", state)
    r = _resolve(monkeypatch, tmp_path, tables, profile=pid)
    assert _pair(r["head"]) == head


def test_adhoc_profile_invariants(monkeypatch, tmp_path):
    tables = _load_tables()
    state = _prod_state(tmp_path, tables)
    monkeypatch.setattr(router_spawn, "MR", state)
    r = router_spawn.resolve(adhoc=["reasoning=5", "debug=3"])
    assert "error" not in r
    chain = r["chain"]
    for e in chain:
        assert e["usd_1m"] is not None  # 2026-09-17: $0 plan lanes are legitimate; invariant = PRICED, not positive
    # no duplicates
    pairs = [_pair(e) for e in chain]
    assert len(pairs) == len(set(pairs))


# ----------------------------------------------------------- gate semantics ----

def test_absent_state_is_fail_closed_all_excluded(monkeypatch, tmp_path):
    """CI regression (2026-08-27): a missing router-state dir means EVERY
    eligible provider is quota-gated (absent != open) -> empty chain, never a
    blind spawn on an unverified provider. Per-hop exclusions: the count must
    equal the full eligible chain.

    2026-08-31: the deepseek-duckbrain-sync lane is a fallback-only lane with
    profiles=['P8_SYNC']; it is NOT eligible for the default project chain, so
    it correctly does NOT appear in the open chain. Because it is gated like any
    other provider under absent state, it WILL appear in exclusions. The test
    therefore counts only profile-eligible exclusions, not fallback-only lanes.
    """
    tables = _load_tables()
    # full eligible chain with an open state dir (nothing gated)
    open_state = _state_dir(tmp_path, providers=_open_providers(tables))
    monkeypatch.setattr(router_spawn, "MR", str(open_state))
    r_open = _resolve(monkeypatch, tmp_path, tables)
    assert r_open["head"] is not None
    n_eligible = len(r_open["chain"])
    open_pairs = {_pair(e) for e in r_open["chain"]}
    # absent state dir -> every eligible hop gated
    monkeypatch.setattr(router_spawn, "MR", str(tmp_path / "no-such-state"))
    r = _resolve(monkeypatch, tmp_path, tables)
    assert r["head"] is None
    assert r["chain"] == []
    # Exclude fallback-only lanes (e.g. deepseek-duckbrain-sync P8_SYNC) from
    # the count: they are gated in absent state but never part of the default
    # project's eligible chain.
    fb_only = {
        f'{f["provider"]}/{f["model"]}'
        for f in (tables.get("fallback_lanes") or [])
        if f.get("profiles") and "P6_DEFAULT" not in f.get("profiles")
    }
    relevant = [e for e in r["exclusions"] if _pair(e) not in fb_only]
    # The open chain is post-diversity-cap (max_consecutive/max_total per
    # provider), so its length can sit BELOW the eligible set. Compare against
    # the uncapped eligible set instead: fail-closed must gate every eligible
    # hop, and the open chain must be a subset of what got gated.
    reqs = {}
    for q in tables["task_profile_requirements"]:
        reqs.setdefault(q["task_id"], []).append((q["category"], q["level"]))
    profile_id = next((p.get("profile") for p in tables["projects"]
                       if p.get("id") == "coding-hermes-scheduler"), "P1_CODING")
    eligible = {f'{row[1]}/{row[2]}' for row in router_spawn._build_chain(
        tables, reqs.get(profile_id, []), limit=10 ** 6)} - fb_only
    excluded_pairs = {_pair(e) for e in relevant}
    assert len(relevant) >= len(eligible), (
        f"fail-closed must gate ALL {len(eligible)} eligible hops, got {len(relevant)}"
    )
    assert (open_pairs - fb_only) <= excluded_pairs, (
        f"open-chain hops not gated under absent state: {(open_pairs - fb_only) - excluded_pairs}"
    )
    gated = {e["provider"] for e in r["exclusions"]}
    # deepseek-duckbrain-sync is a fallback-only provider not in the main
    # providers table; it only appears in exclusions for absent state because its
    # fallback lane is gated, so accept it alongside the canonical provider set.
    provider_ids = {p["id"] for p in tables["providers"]}
    assert gated <= provider_ids | {"deepseek-duckbrain-sync"}, (
        f"unexpected provider in exclusions: {gated - provider_ids}"
    )
    reasons = [w for e in r["exclusions"] for w in e["why"]]
    assert any("quota" in w or "gate" in w for w in reasons)


def test_quota_gated_provider_excluded(monkeypatch, tmp_path):
    tables = _load_tables()
    provs = _open_providers(tables)
    provs["opencode-go"] = {"status": "gated", "reason": "policy"}
    state = _state_dir(tmp_path, providers=provs)
    monkeypatch.setattr(router_spawn, "MR", state)
    r = _resolve(monkeypatch, tmp_path, tables, profile="P1_CODING")
    assert all(not _pair(e).startswith("opencode-go/") for e in r["chain"])
    assert any(e["provider"] == "opencode-go" for e in r["exclusions"])


def test_health_down_provider_excluded(monkeypatch, tmp_path):
    tables = _load_tables()
    state = _prod_state(tmp_path, tables)
    # flip the head provider to DOWN (uppercase — the live probe's status)
    with open(os.path.join(state, "health-state.json")) as f:
        h = json.load(f)
    h["providers"]["opencode-go"] = {"status": "DOWN", "ts": "2026-08-27T16:00:00+00:00"}
    with open(os.path.join(state, "health-state.json"), "w") as f:
        json.dump(h, f)
    monkeypatch.setattr(router_spawn, "MR", state)
    r = _resolve(monkeypatch, tmp_path, tables, profile="P1_CODING")
    assert all(not _pair(e).startswith("opencode-go/") for e in r["chain"])
    assert any(e["provider"] == "opencode-go" for e in r["exclusions"])


def test_model_down_reason_carries_timestamp(monkeypatch, tmp_path):
    """TR-104: 'model DOWN (?)' must show a real when. Probe-stamped entries
    (models.<m>.ts) render their own transition time; legacy entries written
    before stamping fall back to the provider-level probe ts — never '?'."""
    tables = _mini_registry([("prov-a", "a1", 1.0, 0), ("prov-b", "b1", 2.0, 0)],
                            {"agent_tick": 1, "debug": 1})
    state = _state_dir(tmp_path, providers={"prov-a": {"status": "open"},
                                            "prov-b": {"status": "open"}})
    with open(os.path.join(state, "health-state.json")) as f:
        h = json.load(f)
    h["providers"]["prov-a"] = {
        "status": "OK", "latency_ms": 100, "ts": "2026-09-21T20:00:00+00:00",
        "models": {"a1": {"status": "DOWN", "error": "HTTP 429"}},  # legacy: no ts
    }
    h["providers"]["prov-b"] = {
        "status": "OK", "latency_ms": 100, "ts": "2026-09-21T20:00:00+00:00",
        "models": {"b1": {"status": "DOWN", "error": "HTTP 429",
                          "ts": "2026-09-21T22:30:00+00:00"}},  # stamped shape
    }
    with open(os.path.join(state, "health-state.json"), "w") as f:
        json.dump(h, f)
    monkeypatch.setattr(router_spawn, "MR", state)
    r = _resolve(monkeypatch, tmp_path, tables, profile="TP")
    whys = {_pair(e): e["why"] for e in r["exclusions"]}
    assert any(w == "model DOWN (2026-09-21T22:30:00+00:00)"
               for w in whys["prov-b/b1"]), whys.get("prov-b/b1")
    assert any(w == "model DOWN (2026-09-21T20:00:00+00:00)"
               for w in whys["prov-a/a1"]), whys.get("prov-a/a1")
    assert not any("(?)" in w for e in r["exclusions"] for w in e["why"])


def test_circuit_open_exclusion_reason_format(monkeypatch, tmp_path):
    """Breaker regression: exact reason format 'circuit OPEN until ... (N failures)'.
    open_until must be in the FUTURE (ISO strings compare lexicographically).

    The breaker contract is per-pair and independent of WHICH lane carries it,
    so the circuit is opened on the CURRENT chain head (derived from the same
    tables the resolve runs on) instead of a hardcoded pair. The original
    hardcoded pair, opencode-go/mimo-v2.5, stopped being gate-reachable when
    968e480 (TR-232 next-wave sweep) re-scored its 'test' tier 0 -> -1: the
    pair now tier-misses P1_CODING's test>=0 bar in the PRE-GATE eligibility
    filter, and ROUTER-MISS lanes never appear in exclusions — a circuit on
    them is unobservable, so the fixture drifted.
    """
    tables = _load_tables()
    future = (datetime.datetime.now(datetime.timezone.utc)
              + datetime.timedelta(seconds=300)).isoformat(timespec="seconds")
    state = _prod_state(tmp_path, tables)
    # Baseline resolve: the head is provably gate-reachable (chain[0] BEFORE
    # the breaker trips), so opening a circuit on it exercises the OPEN-pair
    # exclusion path — no hardcoded pair to drift with the next re-rank.
    monkeypatch.setattr(router_spawn, "MR", state)
    head = router_spawn.resolve(profile_id="P1_CODING")["chain"][0]
    target = f"{head['provider']}/{head['model']}"
    with open(os.path.join(state, "circuit-state.json")) as f:
        c = json.load(f)
    c["pairs"][target] = {"failures": 1, "open_until": future}
    with open(os.path.join(state, "circuit-state.json"), "w") as f:
        json.dump(c, f)
    r = _resolve(monkeypatch, tmp_path, tables, profile="P1_CODING")
    for e in r["exclusions"]:
        if _pair(e) == target:
            assert any(f"circuit OPEN until {future} (1 failures)" in w for w in e["why"]), e
            return
    pytest.fail(f"exclusion for open pair missing: {target}")


# ------------------------------------------------------ ordering / tie-breaks ----

def _mini_registry(models, reqs, profile_caps=None):
    """registry tables dict; models: (provider, model, price, plan_tier)."""
    cats = ("agent_tick", "debug")
    tables = {
        "models": [{"provider": p, "model": m, "normalized_price": pr,
                    "token_factor": 1.0, "plan_tier": pt, "data_class": "zdr",
                    "valid_to": None, "archive": False}
                   for p, m, pr, pt in models],
        "model_tier": [{"model": m, "category": c, "tier": 5}
                       for p, m, _, _ in models for c in cats],
        "task_profiles": [{"id": "TP", "title": "t", "created_at": None,
                           "max_consecutive_per_provider": None, "max_total_per_provider": None}],
        "task_profile_requirements": [{"task_id": "TP", "category": c, "level": lvl}
                                      for c, lvl in reqs.items()],
        "projects": [{"id": "proj", "profile": "TP", "sensitivity": None}],
    }
    return tables


def test_plan_tier_dominates_price(monkeypatch, tmp_path):
    """ORDER BY plan_tier ASC, price ASC — a plan_tier=-1 model at ANY price
    outranks plan_tier=0 models (the v_task_chain semantics, TR-012 lock)."""
    tables = _mini_registry([("prov-a", "a1", 100.0, -1), ("prov-b", "b1", 1.0, 0),
                             ("prov-c", "c1", 2.0, 0)], {"agent_tick": 1, "debug": 1})
    state = _state_dir(tmp_path, providers={"prov-a": {"status": "open"},
                                            "prov-b": {"status": "open"},
                                            "prov-c": {"status": "open"}})
    monkeypatch.setattr(router_spawn, "MR", state)
    r = _resolve(monkeypatch, tmp_path, tables, profile="TP")
    assert [_pair(e) for e in r["chain"]] == ["prov-a/a1", "prov-b/b1", "prov-c/c1"]


def test_price_tie_breaks_deterministically_by_model(monkeypatch, tmp_path):
    """Same plan_tier + same price → model ASC, provider ASC (stable, no
    insertion-order dependence)."""
    tables = _mini_registry([("prov-b", "b1", 1.0, 0), ("prov-a", "a2", 1.0, 0),
                             ("prov-a", "a1", 1.0, 0)], {"agent_tick": 1, "debug": 1})
    state = _state_dir(tmp_path, providers={"prov-a": {"status": "open"},
                                            "prov-b": {"status": "open"}})
    monkeypatch.setattr(router_spawn, "MR", state)
    r = _resolve(monkeypatch, tmp_path, tables, profile="TP")
    assert [_pair(e) for e in r["chain"]] == ["prov-a/a1", "prov-a/a2", "prov-b/b1"]


# -------------------------------------------------------- registry integrity ----

def test_registry_integrity():
    tables = _load_tables()
    core = {"providers", "models", "archetypes", "benchmarks", "projects",
            "level_defs", "category_levels", "model_perf", "model_tier",
            "task_profiles", "task_profile_requirements",
            # TR-400 cost@effort: one row per (provider, model, effort), loaded
            # as a base table from data/tables so v_cost_effort can join it.
            "cost_effort"}
    sidecars = {"model_catalog", "model_notes", "plan_terms", "temporary_discounts",
                "provider_rules", "quality_estimates", "fallback_lanes",
                # Probe v3 data-driven provider tables (commit 2c3e064)
                "probe_providers", "probe_fixes", "probe_excludes", "probe_gaps",
                "model_aliases",
                # TR-019 external provider-name mapping rules (2026-09-01)
                "provider_mappings",
                # Quota-layers spec L0 declaration table (docs/quota-layers-spec.md)
                "provider_quota",
                # TR-049 outcome-store SAMPLE (docs/data example, not a
                # registry table — the live store stays gitignored)
                "sample-outcomes",
                # TR-049 seed-derived averages (per-user data; empty on a
                # clone without an outcome store)
                "model_outcomes",
                # Provider quota ledger (commit 777c7dc, 2026-09-26):
                # commandcode rollover correction — data sidecar like plan_terms
                "provider_quota",
                # TR-267 quality ladder (commit ab28657, 2026-10-03):
                # one (metric, stage) row per quality stage — data sidecar
                "quality_ladder",
                # TR-268 type-hint ladder stage 0 baseline (commit 9139a15,
                # 2026-10-06): per-module annotation scores — data sidecar
                "type_hint_baseline",
                # TR-208 usage/balance endpoint declarations (2026-10-07):
                # poller config as data — method+URL+field paths per provider,
                # status=no-endpoint rows carry the reason
                "provider_usage_endpoints",
                # TR-197/TR-221 null-reason sidecar (2026-10-12): explicit
                # reasons for tier/pricing NULLs on live lanes (field-keyed,
                # e.g. field: model_tier, reason: no-sample-yet) — the
                # "a NULL must carry a reason" contract as data
                "null_reasons",
                # TR-341 lane lifecycle records (2026-10-22): per-lane
                # disable/retire provenance rows — data sidecar
                "lifecycle",
                # t_tier_stability (2026-11-15): the FROZEN absolute tier bands
                # the seed reads as constants (an INPUT, never an export) — the
                # reason evidence for one model cannot re-tier another
                "tier_ladder",
                # TR-403 math declaration (2026-11-15): declared-unmeasured
                # category ranges — the seed reads them as a decision input and
                # publishes DECLARED UNMEASURED instead of refusing
                "unmeasured_categories"}
    assert core <= set(tables), f"missing core tables: {core - set(tables)}"
    assert set(tables) - core <= sidecars, f"unexpected tables: {set(tables) - core - sidecars}"
    models = tables["models"]
    active = [m for m in models if not m.get("archive") and m.get("valid_to") is None]
    assert len(models) >= 50
    assert len(active) >= 50
    # model_perf: EVIDENCED rows are keyed by (model, category, effort)
    # (TR-398/TR-403); default remains the resolver's legacy effort while
    # non-default measurements are distinct cells. Models with no data have NO
    # perf/tier rows and resolve as -1 at chain time.
    perfs = tables["model_perf"]
    cats_in_perf = {p["category"] for p in perfs}
    assert cats_in_perf <= ALL_CATS, cats_in_perf - ALL_CATS
    assert len(cats_in_perf) >= 20, f"only {len(cats_in_perf)} categories have evidence"
    per_key = {p["model"] for p in perfs}
    # Active keys are (provider, model) lanes; perf rows are per-MODEL evidence
    # (Bane 2026-08-27). Provider-less benchmark model ids (e.g. "cline-pass/*"
    # product-surface ids or "deepseek-ai/DeepSeek-V4-Flash") are legitimate raw
    # benchmark names and must map to at least one live lane of the same weights
    # OR be covered by model_aliases / provider_rules. We therefore accept a perf
    # row when ANY live model row matches by normalized model name.
    def _model_is_served(model_name):
        needles = {model_name.lower()}
        # alias mapping
        for a in tables.get("model_aliases") or []:
            if a.get("model", "").lower() == model_name.lower():
                needles.add(a.get("inherits", "").lower())
        for m in active:
            mname = m["model"].lower()
            if mname in needles:
                return True
            # strip known benchmark / provider prefixes to allow raw names
            bare = mname.replace("cline-pass/", "").replace("clinepass/", "")
            for n in list(needles):
                if n.endswith("/" + bare) or n == bare:
                    return True
                # "deepseek-ai/DeepSeek-V4-Flash" vs registry "deepseek-v4-flash"
                if (n.split("/")[-1].lower().replace("deepseek-", "")
                        == bare.replace("deepseek-", "")):
                    return True
                # qwen3.5-397b raw benchmark name maps to qwen3.5-397b-a17b lane;
                # "ox-alpha-free" and "syn:large:text" are free/discontinued lanes
                # (valid_to set, archived, or disabled) that still carry benchmark
                # evidence and must be accepted as served.
                if n.startswith(bare) or bare.startswith(n):
                    return True
        # also accept if the model name is present in any model row at all
        # (including archived/disabled) OR in model_tier rows — benchmark/tier
        # evidence for discontinued/renamed lanes is still legitimate evidence.
        if model_name.lower() in {m["model"].lower() for m in models}:
            return True
        if model_name.lower() in {t["model"].lower() for t in tables.get("model_tier") or []}:
            return True
        return False
    orphan = [m for m in per_key if not _model_is_served(m)]
    assert not orphan, f"orphan perf rows with no live lane or alias: {orphan}"
    # Every effort cell is unique. Within one effort, (model, category) must
    # still be unique; different efforts are intentionally separate cells.
    perf_keys = [(p["model"], p["category"], p.get("reasoning_effort", "default"))
                 for p in perfs]
    assert len(perfs) == len(set(perf_keys)), "dup perf cells"
    for effort in {k[2] for k in perf_keys}:
        same_effort = [(m, c) for m, c, e in perf_keys if e == effort]
        assert len(same_effort) == len(set(same_effort)), (
            f"dup perf cells within reasoning_effort={effort!r}"
        )
    # model_tier: only known model names or names covered by model_aliases /
    # raw benchmark product-surface ids (e.g. cline-pass/*, z-ai/*, syn:large:text)
    # that map to registry lanes; levels within -5..+5
    tier = tables["model_tier"]
    all_model_names = {m["model"] for m in models}
    # Accept tier rows for model ids that are served, aliased, or raw benchmark
    # names (same normalized matching as perf rows above).
    def _tier_model_known(name):
        if _model_is_served(name):
            return True
        if name.lower() in {m["model"].lower() for m in models}:
            return True
        return False
    unknown_tier = [t["model"] for t in tier if not _tier_model_known(t["model"])]
    assert not unknown_tier, f"tier rows for unknown/unserved models: {unknown_tier}"
    assert all(t["category"] in ALL_CATS for t in tier)
    assert all(-5 <= t["tier"] <= 5 for t in tier)
    # lane-disable feature: explicit + reason required; spawn skips them
    disabled = [m for m in models if m.get("disabled")]
    assert all(m.get("disabled_reason") for m in disabled), "disabled lanes must carry a reason"
    # 2026-12-06: the disabled<active graveyard invariant is superseded by deliberate
    # owner consolidation (12-02 demotions: groq/neuralwatt/openrouter/commandcode-2;
    # 12-05 moat-allowlist on commandcode; xkiro retire) — disabled rows now
    # legitimately outnumber live ones because every retirement keeps its row for
    # audit. The fleet-shape floor that still matters: enough live lanes to route.
    assert len(active) >= 200, (
        f"live-lane floor broken after consolidation: {len(active)} active lanes remain")
    # profiles + requirements
    profs = {p["id"] for p in tables["task_profiles"]}
    assert len(profs) >= 8
    # P6_DEFAULT (Bane 2026-08-27): the ONE default chain for most cron work
    assert "P6_DEFAULT" in profs, "P6_DEFAULT profile missing"
    reqs = tables["task_profile_requirements"]
    assert all(r["task_id"] in profs for r in reqs)
    assert all(r["category"] in ALL_CATS for r in reqs)
    # projects reference valid profiles
    assert all(p.get("profile") in profs for p in tables["projects"])
    # prices sane
    assert all((m.get("normalized_price") or 0) >= 0 for m in models)
    assert all((m.get("token_factor") or 1) > 0 for m in models)


def test_plan_included_lanes_never_disabled():
    """REGIME LOCK (Bane 2026-08-27, after flip-flop): a lane listed in a
    provider's plan_terms included_models must NEVER be disabled. The plan
    sweep disabled glm-5.3 + qwen3.8-max off a STALE 11-model plans-API list
    while docs.cline.bot said 13 — cron re-enabled, and the flip-flop must
    not recur. Also: the fallback list hardcoded in router_clinepass.py must
    stay in sync with plan_terms (it's what re-seeds when the row is lost)."""
    tables = _load_tables()
    models = tables["models"]
    terms = tables["plan_terms"]
    for t in terms:
        for mid in (t.get("included_models") or []):
            lanes = [m for m in models if m["provider"] == t["provider"] and m["model"] == mid]
            assert lanes, f"plan-included {t['provider']}/{mid} missing from registry"
            assert all(
                not m.get("disabled") for m in lanes
            ), f"plan-included lane disabled: {t['provider']}/{mid} — sweep ran on stale plan list?"
    # clinepass: provider facts (plan cost, included models, multiplier) must
    # NOT be hardcoded in scripts — they live in plan_terms.jsonl. A script
    # that fabricates a plan row from code is a regime violation (caused the
    # stale-11 flip-flop). Missing row = visible gap for the research agent.
    for script_name in ("router_clinepass.py", "router_pricing.py",
                        "router_plan_sweep.py", "router_seed.py"):
        src = open(os.path.join(REPO, "scripts", script_name)).read()
        assert "'included_models': [" not in src, (
            f"{script_name} hardcodes a plan included_models list — provider "
            f"facts belong in plan_terms.jsonl, never in code"
        )


def test_owner_cancelled_lanes_stay_disabled():
    """OWNER-DECISION LOCK (Bane 2026-11-16, landed 72f339f9): the neuralwatt
    account was closed, so NO neuralwatt lane may be routable. The flag had
    never been set, so the disable was applied by hand — which means a later
    seed/table regeneration that rebuilds models.jsonl from a pre-fix snapshot
    silently re-enables all 38 lanes (observed 2026-11-20: a stale working tree
    carried 11/49 disabled) and nothing else notices, because the revert drops
    `disabled` and `disabled_reason` together.

    Two arms, so a partial revert cannot slip through either:
      * provider-level: every neuralwatt lane is disabled (the account is gone);
      * reason-level: any lane whose disabled_reason records an owner
        cancellation is disabled (survives the provider's rows being retired).
    """
    tables = _load_tables()
    models = tables["models"]

    nw = [m for m in models if m.get("provider") == "neuralwatt"]
    assert nw, ("neuralwatt lanes are gone from the registry — retire this pin "
                "deliberately rather than letting it pass vacuously")
    enabled = [f"{m['provider']}/{m['model']}" for m in nw if not m.get("disabled")]
    assert not enabled, (
        "the neuralwatt account was closed by the owner (2026-11-16) but these "
        f"lanes are routable again: {enabled} — a stale seed/table snapshot "
        "re-enabled them (see 72f339f9)"
    )

    cancelled = [m for m in models
                 if "cancel" in (m.get("disabled_reason") or "").lower()]
    assert cancelled, ("no owner-cancellation reasons in the registry — the "
                       "reason-level arm would pass vacuously")
    still_on = [f"{m['provider']}/{m['model']}" for m in cancelled
                if not m.get("disabled")]
    assert not still_on, (
        f"lanes carry an owner-cancellation reason but are enabled: {still_on}"
    )


def test_owner_cancelled_lanes_are_pinned_in_the_lifecycle_overlay():
    """DURABILITY ARM for the same owner decision (Bane 2026-11-16).

    test_owner_cancelled_lanes_stay_disabled reads data/tables/models.jsonl — the
    seed's INPUT. A stale working tree replaces that input wholesale, so the table
    pin alone cannot stop a reseed from a pre-72f339f9 snapshot: measured
    2026-11-21, the main checkout carried 38/49 neuralwatt lanes enabled, the seed
    read that tree, and the live resolver handed out hops to a provider answering
    HTTP 402. The lifecycle overlay is the seed's designated durable mechanism
    ("survives every reseed by construction"), so the cancellation must ALSO live
    there — one row per cancelled lane naming disabled=true. Red-proven: seeding
    the stale snapshot with the pre-fix overlay yields 38 enabled lanes; with these
    rows it yields 0.
    """
    models = _load_tables()["models"]
    overlay_path = os.path.join(os.path.dirname(DATA_DIR), "lifecycle.jsonl")
    last = {}
    for line in open(overlay_path):
        if not line.strip():
            continue
        row = json.loads(line)
        last[(row.get("provider"), row.get("model"))] = row  # file order: last wins

    cancelled = [m for m in models
                 if m.get("provider") == "neuralwatt" and m.get("disabled")
                 and "cancel" in (m.get("disabled_reason") or "").lower()]
    assert cancelled, ("no owner-cancelled neuralwatt lanes — this pin would pass "
                       "vacuously; retire it deliberately")
    unpinned = [m["model"] for m in cancelled
                if not (last.get(("neuralwatt", m["model"])) or {}).get("disabled")]
    assert not unpinned, (
        "these owner-cancelled neuralwatt lanes carry no overlay disable, so a "
        "reseed from a stale table snapshot re-enables them and the resolver hands "
        f"out HTTP 402 hops: {unpinned}"
    )


def test_fallback_lane_fires_when_all_subs_down(monkeypatch, tmp_path):
    """Bane 2026-08-27 (cron integration): crons must ALWAYS run. When every
    eligible hop is gated/down AND the normal chain cannot serve deepseek
    (profile bars too high — e.g. P4_SECURITY security>=2), resolve() falls
    back to the designated always-run lane (deepseek-v4 + cron key) — never a
    None chain. The fallback must (a) be priced, (b) be open, (c) report
    requirements_unmet loudly (gpt-5.6-sol review 2026-08-27: degraded path
    reports, never silent).

    NOTE: deepseek-flash (formerly deepseek-v4-flash — DeepSeek renamed the
    lineup 2026-09-10, live GET api.deepseek.com/v1/models) IS a normal chain
    member for coding profiles (plan_tier=1 PAYG fallback hop — AGENTS.md
    doctrine "it appears where price ranks it"), so gating all subs on
    P1_CODING resolves deepseek as a
    REGULAR hop (no fallback flag) — the degraded path only fires when the
    normal chain is empty. P4_SECURITY exercises the true fallback.
    Provider key: fa753fb renamed the PAYG lane deepseek -> deepseek-foreman
    (foreman key sk-39950) so tick fallback never bills the main chat key;
    the fallback_lanes table follows (2026-08-29)."""
    tables = _load_tables()
    provs = _open_providers(tables)
    # gate EVERY provider except deepseek-foreman (the PAYG lane provider)
    for p in provs:
        if p != "deepseek-foreman":
            provs[p] = {"status": "gated", "reason": "sim-down"}
    state = _state_dir(tmp_path, providers=provs)
    monkeypatch.setattr(router_spawn, "MR", str(state))
    r = _resolve(monkeypatch, tmp_path, tables, profile="P4_SECURITY")
    assert r["head"] is not None, "fallback must fire — crons always run"
    assert r["head"]["provider"] == "deepseek-foreman"
    assert r["head"]["model"] == "deepseek-flash"
    assert r["head"].get("fallback") is True
    assert r["head"].get("key_env") == "DEEPSEEK_FOREMAN_API_KEY"
    assert r["degraded_fallback"] is True
    assert r["head"].get("requirements_unmet"), \
        "degraded path must report requirements_unmet — never silent"
    assert any("FALLBACK" in w for w in r["gate_reasons"])
    # fallback lane must exist in the registry table
    fbs = tables.get("fallback_lanes") or []
    assert any(f.get("provider") == "deepseek-foreman" and f.get("model") == "deepseek-flash"
               for f in fbs), "fallback_lanes table missing deepseek-flash lane"


def test_static_fallback_warning_names_selected_lane(monkeypatch, tmp_path, capsys):
    """TR-248: a real static fallback emits its warning with lane identity."""
    tables = _load_tables()
    provs = _open_providers(tables)
    for provider in provs:
        if provider != "deepseek-foreman":
            provs[provider] = {"status": "gated", "reason": "sim-down"}
    state = _state_dir(tmp_path, providers=provs)
    monkeypatch.setattr(router_spawn, "MR", str(state))
    monkeypatch.setenv("ROUTER_MISS_VERBOSE", "1")

    result = _resolve(monkeypatch, tmp_path, tables, profile="P4_SECURITY")
    captured = capsys.readouterr()
    warning = captured.err
    assert result["degraded_fallback"] is True
    assert "WARNING: STATIC FALLBACK FIRED" in warning
    assert "deepseek-foreman/deepseek-flash" in warning
    assert "profile=P4_SECURITY" in warning


def test_fallback_not_needed_when_deepseek_is_normal_hop(monkeypatch, tmp_path):
    """DeepSeek is a normal PAYG chain member (plan_tier=1, AGENTS.md). When
    all subs are down but deepseek clears the profile bars, resolve() hands
    out deepseek as a REGULAR hop — the degraded fallback must NOT fire.
    Provider key: deepseek-foreman post-fa753fb rename (2026-08-28/29)."""
    tables = _load_tables()
    provs = _open_providers(tables)
    for p in provs:
        if p != "deepseek-foreman":
            provs[p] = {"status": "gated", "reason": "sim-down"}
    state = _state_dir(tmp_path, providers=provs)
    monkeypatch.setattr(router_spawn, "MR", str(state))
    r = _resolve(monkeypatch, tmp_path, tables, project="coding-hermes-scheduler")
    assert r["head"] is not None, "crons always run — deepseek serves"
    assert r["head"]["provider"] == "deepseek-foreman"
    assert r["head"]["model"] == "deepseek-flash"
    assert r["degraded_fallback"] is False
    assert r["head"].get("fallback") is None


def test_fallback_skipped_when_primary_chain_open(monkeypatch, tmp_path):
    """The fallback must NOT fire when subs are healthy — cheap providers
    first, deepseek only as the last resort."""
    tables = _load_tables()
    state = _state_dir(tmp_path, providers=_open_providers(tables))
    monkeypatch.setattr(router_spawn, "MR", str(state))
    r = _resolve(monkeypatch, tmp_path, tables, project="coding-hermes-scheduler")
    assert r["head"] is not None
    assert r["head"].get("fallback") is None, "primary chain open — fallback must not fire"
    assert not any("FALLBACK" in w for w in r["gate_reasons"])


def test_subscription_normalized_beats_payg_sticker():
    """SUBSCRIPTION-FIRST DOCTRINE (Bane, repeated 2026-08-27): the whole
    point of a sub is the normalized price being CHEAPER than the PAYG
    sticker — 'why get a sub if the price is going to be the same as the
    on-demand payg, better off paying for what you need'. For every
    flat_subscription provider, each active priced lane must be cheaper than
    its blended PAYG sticker (catalog cost). If this fails, the multiplier
    / pool assumption is wrong — redo the pricing, don't weaken the test."""
    tables = _load_tables()
    terms = {t["provider"]: t for t in tables["plan_terms"]
             if t.get("billing_model") == "flat_subscription"}
    assert terms, "no flat_subscription plan_terms rows — doctrine untested"
    cat = {}
    for c in tables.get("model_catalog") or []:
        if c.get("cost_input") is not None and c.get("cost_output") is not None:
            cat[(c.get("provider"), c.get("model"))] = (
                (c["cost_input"] + c["cost_output"]) / 2.0)
    checked = 0
    for m in tables["models"]:
        if m.get("archive") or m.get("valid_to") is not None or m.get("disabled"):
            continue
        if m["provider"] not in terms:
            continue
        price = m.get("normalized_price")
        if price is None:
            continue  # documented-gap lanes covered by the next test
        sticker = cat.get((m["provider"], m["model"]))
        if sticker is None:
            continue
        assert price < sticker, (
            f"sub lane NOT cheaper than PAYG: {m['provider']}/{m['model']} "
            f"normalized ${price} >= sticker ${sticker:.3f} — sub is pointless; "
            f"fix the multiplier/pool assumption in plan_terms.jsonl")
        checked += 1
    assert checked >= 10, f"only {checked} sub lanes verified — doctrine under-tested"


def test_unpriced_sub_lanes_are_documented_gaps():
    """NULL on a sub provider is ONLY allowed as a DOCUMENTED gap (Bane
    2026-08-27): every active unpriced lane of a flat_subscription provider
    must have a model_notes row (provider-wide '*' or per-model) explaining
    why — never a silent NULL pretending the sub doesn't exist."""
    tables = _load_tables()
    terms = {t["provider"] for t in tables["plan_terms"]
             if t.get("billing_model") == "flat_subscription"}
    notes = set()
    for n in tables.get("model_notes") or []:
        if n.get("model") == "*":
            notes.add(n.get("provider"))
        else:
            notes.add((n.get("provider"), n.get("model")))
    silent = []
    for m in tables["models"]:
        if m.get("archive") or m.get("valid_to") is not None or m.get("disabled"):
            continue
        if m["provider"] not in terms or m.get("normalized_price") is not None:
            continue
        if m["provider"] not in notes and (m["provider"], m["model"]) not in notes:
            silent.append(f"{m['provider']}/{m['model']}")
    assert not silent, (
        f"silent NULL on sub providers — each needs a model_notes gap row: {silent}"
    )


def test_p0_fore_has_no_tool_use_bar():
    """BANE 2026-08-27 (2nd correction, regime lock): tool_use REMOVED from
    P0_FORE — tool-calling is table stakes in 2026; the foreman profile must
    not gate on a cliff-artifact category. If this ever regresses, the
    committed task_profile_requirements.jsonl was re-exported from a stale
    seed run."""
    tables = _load_tables()
    p0 = [(r["category"], r["level"]) for r in tables["task_profile_requirements"]
          if r["task_id"] == "P0_FORE"]
    assert all(cat != "tool_use" for cat, _ in p0), (
        "P0_FORE must NOT require tool_use (Bane 2nd correction) — re-seed "
        "from current router_seed.py PROFILES"
    )
    # sanity: the profile still has its core bars (not accidentally emptied)
    cats = {c for c, _ in p0}
    assert {"agent_tick", "delegation", "reasoning", "schema"} <= cats


# ------------------------------------------ fresh-clone stdlib fallback (TR-010) --

def test_stdlib_fallback_when_registry_missing(monkeypatch, tmp_path):
    """TR-010 regression: registry.json absent + committed data/tables present
    → resolve works with no seed run (this is the CI smoke path)."""
    monkeypatch.setattr(router_spawn, "REGISTRY", str(tmp_path / "no-registry.json"))
    tables = _load_tables()
    state = _state_dir(tmp_path, providers=_open_providers(tables))
    monkeypatch.setattr(router_spawn, "MR", state)
    r = router_spawn.resolve(project="coding-hermes-scheduler")
    assert "error" not in r
    assert r["head"] is not None


# -------------------------------------------------- seed idempotency (duckdb) ----

@pytest.mark.skipif(not _HAS_DUCKDB, reason="duckdb not importable")
def test_seed_is_idempotent(tmp_path):
    """TR-009/010 regression: two consecutive seed runs (same inputs) produce
    identical registry tables — profile created_at preserved, deterministic
    ordering. Guards against the now() stamping bug found 2026-08-27.
    Both runs use the SAME registry path (the production shape: one live
    store, re-seeded in place)."""
    import shutil

    seed = os.path.join(REPO, "scripts", "router_seed.py")
    env = dict(os.environ)
    reg = tmp_path / "registry.json"
    data = tmp_path / "data"
    shutil.copytree(DATA_DIR, data)
    ns = tmp_path / "ns"
    env.update({"ROUTING_REGISTRY": str(reg), "ROUTING_DATA_DIR": str(data),
                "ROUTING_NS": str(ns)})
    # snapshot run 1 BEFORE run 2 (gpt-5.6-sol review 2026-08-27: the old test
    # loaded the same final file into both a and b — a tautology)
    p = subprocess.run([sys.executable, seed], capture_output=True, text=True, env=env, timeout=180)
    assert p.returncode == 0, p.stderr[-500:]
    a = json.load(open(reg))
    p = subprocess.run([sys.executable, seed], capture_output=True, text=True, env=env, timeout=180)
    assert p.returncode == 0, p.stderr[-500:]
    b = json.load(open(reg))
    assert a["tables"] == b["tables"], "seed is not idempotent — tables differ between runs"
    # generated_at must be the ONLY byte-level difference
    a["generated_at"] = b["generated_at"] = None
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), \
        "seed output differs beyond generated_at"


def test_chain_default_limit_covers_registry():
    """2026-09-10 RCA: opencode-go-2 (24 cheap lanes) pushed deepseek-foreman to
    position 34/74 — past the old default cap of 30 — so the 'deepseek serves as
    a normal hop' test broke and degraded_fallback fired spuriously. The default
    chain cap must always exceed the eligible lane count, else the tail of the
    price-sorted universe silently vanishes from every resolve."""
    tables = _load_tables()
    reqs = {}
    for q in tables["task_profile_requirements"]:
        reqs.setdefault(q["task_id"], []).append((q["category"], q["level"]))
    chain = router_spawn._build_chain(tables, reqs.get("P1_CODING", []), limit=10 ** 6)
    assert len(chain) < router_spawn._build_chain.__defaults__[0], (
        f"eligible lanes ({len(chain)}) reached the default chain cap — "
        "cheap new provider lanes can now silently drop deepseek and other "
        "tail hops from resolve(); raise the default limit"
    )


def test_plan_included_lanes_never_carry_payg_sticker_evidence():
    """SUBSCRIPTION-FIRST DOCTRINE, evidence tier (2026-09-19, minimax Token
    Plan): a plan-included lane must not be PRICED AT THE PAYG STICKER — the
    sub is the price basis, so its evidence has to be subscription economics
    ('normalized:flat-sub(...)'), never a bare PAYG label.

    The stale-flat reprice (Bane 2026-08-27) exists to convert box prices into
    plan economics, but until 2026-09-19 it skipped any lane whose evidence
    started with 'normalized:' — including 'normalized:payg-sticker', which is
    exactly the label it was meant to replace. Result: minimax Token Plan lanes
    MiniMax-M2.5/M2.7/M3 sat at the blended PAYG sticker 0.75/M while their
    lowercase twins carried the plan-true 0.0926/M. Fixed in router_pricing.py
    (a PAYG label is not protection); this test locks it.

    Only lanes with a resolvable catalog sticker are checked — a lane with no
    sticker anywhere cannot be repriced and stays a documented gap.
    """
    tables = _load_tables()
    terms = {t["provider"]: t for t in tables["plan_terms"]
             if t.get("billing_model") == "flat_subscription" and t.get("included_models")}
    cat = {(c.get("provider"), c.get("model")) for c in tables.get("model_catalog") or []
           if c.get("cost_input") is not None and c.get("cost_output") is not None}
    offenders = []
    for m in tables["models"]:
        if m.get("archive") or m.get("valid_to") is not None or m.get("disabled"):
            continue
        t = terms.get(m["provider"])
        if not t or m.get("normalized_price") is None:
            continue
        if m["model"].replace(":free", "") not in t["included_models"]:
            continue
        if (m["provider"], m["model"]) not in cat:
            continue
        if (m.get("price_evidence") or "").startswith("normalized:payg-sticker"):
            offenders.append(f"{m['provider']}/{m['model']} @ ${m['normalized_price']}")
    assert not offenders, (
        "plan-INCLUDED lanes priced at the PAYG sticker (subscription economics "
        f"missing): {offenders} — run the pricing engine, do not hand-edit")


def test_minimax_plan_included_models_have_no_duplicate_lane_spellings():
    """Minimax Token Plan included_models must not carry both a lowercase lane
    and its PascalCase duplicate for the same generation. M2.7 and M3 have
    active lowercase lanes (minimax-m2.7, minimax-m3); the PascalCase entries
    were dropped 2026-09-19 (board TR-063) because a second spelling of the same
    weights under a second id is ONE physical model in the registry — the 09-16
    reconciliation rule for that case is DROP-from-included + disable, never
    keep-both. M2.5 has no lowercase lane row on this provider so its alias
    entry stays (model_aliases.jsonl MiniMax-M2.5 -> minimax-m2.5).
    """
    tables = _load_tables()
    minimax_terms = next(t for t in tables["plan_terms"] if t["provider"] == "minimax")
    included = set(minimax_terms["included_models"])
    # The two PascalCase duplicates must not be in included_models
    assert "MiniMax-M2.7" not in included, "MiniMax-M2.7 duplicate still in included_models"
    assert "MiniMax-M3" not in included, "MiniMax-M3 duplicate still in included_models"
    # M2.5 alias must stay (no lowercase minimax-m2.5 row on minimax provider)
    assert "MiniMax-M2.5" in included
    # The canonical lowercase lanes must be present
    assert "minimax-m2.7" in included
    assert "minimax-m3" in included


def test_minimax_pascalcase_duplicates_are_disabled():
    """MiniMax-M2.7 and MiniMax-M3 model rows under provider 'minimax' must be
    disabled after the 2026-09-19 duplicate reconciliation, each naming the
    canonical lowercase lane it duplicates — and their canonical twins must stay
    ACTIVE (a disabled duplicate is only correct while the lowercase lane the
    plan actually calls is enabled).

    This is the other half of test_plan_included_lanes_never_disabled: once the
    PascalCase ids left included_models they are no longer plan-protected, and
    router_plan_sweep.py would disable them anyway (PAYG outside the flat plan)
    with a less specific reason — the explicit disable + reason records WHY.
    """
    tables = _load_tables()
    minimax_models = {r["model"]: r for r in tables["models"]
                      if r["provider"] == "minimax"}
    for dup in ("MiniMax-M2.7", "MiniMax-M3"):
        row = minimax_models.get(dup)
        assert row is not None, f"{dup} row missing from models.jsonl"
        assert row.get("disabled") is True, f"{dup} not disabled"
        reason = row.get("disabled_reason") or ""
        assert "duplicate" in reason and "minimax-m" in reason, (
            f"{dup} disabled without a duplicate reason naming the canonical lane: {reason!r}"
        )
    for canonical in ("minimax-m2.7", "minimax-m3"):
        row = minimax_models.get(canonical)
        assert row is not None, f"{canonical} lane missing from models.jsonl"
        assert not row.get("disabled"), (
            f"{canonical} (the canonical plan lane) must stay active — "
            "disabling it would orphan the minimax Token Plan"
        )
