"""TR-168 — (provider, model) uniqueness on the models table.

Origin: data/tables/models.jsonl carried 5 duplicate (provider, model) pairs
(four "payg-sticker duplicate of the offered tier row" tombstone twins from the
2026-08-28 id-fix, one byte-identical groq/qwen/qwen3.6-27b pair). A duplicate
row means TWO prices for one lane: the resolver picks whichever it meets first,
so chain order depends on file order — an accident, not a decision.

Rules locked here:
  1. The committed data/tables/models.jsonl has NO duplicate (provider, model)
     pair. A deduped survivor keeps the UNION of the twin's evidence (the
     better-evidenced row wins as the base; non-empty fields carry over;
     valid_from takes the max) and records the deleted twin's provenance in
     its `note` field ("deduped from twin row <n> on <date>").
  2. The survivor's ROUTABLE STATE is the better-evidenced row's: a dead
     tombstone twin ("duplicate of the offered tier row", id-fix 2026-08-28)
     never disables the live lane the id-fix deliberately kept. disabled /
     disabled_reason are therefore never carried across a fold.
  3. The writer path cannot re-introduce duplicates: router_seed.py dedupes
     the models table at LOAD time (before the duckdb build — one chokepoint
     the registry dump, the ns export and the data/tables tail-sync all read
     from). Measured before the fix: a full seed run carried all 5 twins
     through into the rewritten data/tables/models.jsonl.

Seed-driving tests run the REAL scripts/router_seed.py in a scratch dir
(ROUTING_REGISTRY / ROUTING_DATA_DIR / ROUTING_NS — same hermetic shape as
test_regression.py / test_seed_ns_guard.py); the script is top-level code, so
subprocess is the only honest wiring proof. No test touches the live registry
or the fleet mirror.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO, "data", "tables")
MODELS = os.path.join(DATA_DIR, "models.jsonl")
SEED = os.path.join(REPO, "scripts", "router_seed.py")
PY = sys.executable

try:
    import duckdb  # noqa: F401
    _HAS_DUCKDB = True
except ImportError:
    _HAS_DUCKDB = False

#: The 5 pairs TR-168 deduped: (provider, model, deleted twin's 1-based line
#: number in the pre-dedupe commit 1fcd9aa, whether the surviving lane must
#: stay ROUTABLE). The four live lanes were kept routable on purpose by the
#: 2026-08-28 id-fix ("payg-sticker duplicate of the offered tier row" is a
#: tombstone on the TWIN); groq/qwen/qwen3.6-27b is a retired lane (replaced_by
#: qwen3.8) whose twins were byte-identical, so the survivor stays disabled.
TR168_PAIRS = (
    ("groq", "openai/gpt-oss-120b", 815, True),
    ("groq", "openai/gpt-oss-20b", 817, True),
    ("groq", "qwen/qwen3.6-27b", 820, False),
    ("synthetic", "hf:Qwen/Qwen3.6-27B", 1525, True),
    ("synthetic", "hf:openai/gpt-oss-120b", 1531, True),
)
TWIN_LINES = [p[2] for p in TR168_PAIRS]
SURVIVOR_LINES = [p[2] - 1 for p in TR168_PAIRS]


def _rows(path=MODELS):
    out = []
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if line.strip():
            out.append((n, json.loads(line)))
    return out


def _dup_pairs(path=MODELS):
    seen, dups = {}, {}
    for n, r in _rows(path):
        key = (r.get("provider"), r.get("model"))
        if key in seen:
            dups.setdefault(key, [seen[key]]).append(n)
        else:
            seen[key] = n
    return dups


def _run_seed(registry, data, ns):
    env = dict(os.environ, ROUTING_REGISTRY=registry, ROUTING_DATA_DIR=data,
               ROUTING_NS=ns)
    return subprocess.run([PY, SEED], capture_output=True, text=True,
                          env=env, timeout=600)


# ---------------------------------------------------------------------------
# 1. AC1: the committed data file has unique (provider, model) pairs.
# ---------------------------------------------------------------------------
def test_models_jsonl_provider_model_pairs_unique():
    dups = _dup_pairs()
    assert not dups, (
        "duplicate (provider, model) pairs in data/tables/models.jsonl — "
        "two prices for one lane, the resolver picks whichever it meets "
        f"first: {dups}")


def test_missing_provider_or_model_is_a_loud_failure():
    """A row without provider/model is not 'unique by accident' — name it."""
    bad = [(n, r) for n, r in _rows()
           if not r.get("provider") or not r.get("model")]
    assert not bad, f"models.jsonl rows missing provider/model: {bad[:5]}"


# ---------------------------------------------------------------------------
# 2. AC1: survivors kept the union + the twin's provenance in `note`.
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("provider,model,twin_line,must_be_routable",
                         list(TR168_PAIRS))
def test_deduped_pair_keeps_union_row_with_twin_provenance(
        provider, model, twin_line, must_be_routable):
    hits = [r for _, r in _rows()
            if r.get("provider") == provider and r.get("model") == model]
    assert len(hits) == 1, f"{provider}/{model}: expected 1 survivor, got {len(hits)}"
    row = hits[0]
    note = row.get("note") or ""
    assert f"twin row {twin_line}" in note and "deduped" in note, (
        f"{provider}/{model}: survivor must record the deleted twin's "
        f"provenance in `note`, got {note!r}")
    # the survivor is the UNION row: prices + evidence + perf survived
    assert row.get("normalized_price") is not None, (
        f"{provider}/{model}: survivor lost its price")
    assert row.get("price_evidence"), f"{provider}/{model}: survivor lost its evidence"
    if must_be_routable:
        # rule 2: a tombstone twin never disables the live lane
        assert not row.get("disabled"), (
            f"{provider}/{model}: the live lane must stay routable — the twin's "
            f"disabled=True (a tombstone on the TWIN) must not be carried over")
        assert not row.get("disabled_reason")
    else:
        # the retired qwen3.6-27b pair was byte-identical tombstones: the
        # survivor keeps the retirement record (replaced_by qwen3.8)
        assert row.get("disabled"), "retired lane must keep its tombstone"
        assert row.get("replaced_by") == "groq/qwen/qwen3.8-27b"
        assert row.get("lifecycle_checked_at"), "retired lane lost its lifecycle record"


#: Lanes legitimately appended to models.jsonl AFTER the dedupe baseline
#: (1fcd9aa) and BEFORE this pin was relaxed to a subsequence walk. Each entry
#: must name its importer commit — an append that is not in this list (and not
#: added here with its evidence) fails the pin exactly like a lost lane.
POST_DEDUPE_ADDITIONS = {
    # 2026-12-02..12-06 wave (model-router-refresh cron): models.dev/carrier/clinepass
    # arrivals + the 12-05 clinepass plan-sweep disables + the xkiro retire prefix
    # sweep. Every arrival same-day gated (aliased / TR-362-disabled / archived /
    # stamped) per the 11-14 no-absorption-slack doctrine; evidence per entry.
    ("clinepass", "claude-mythos-5"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "claude-mythos-5.1"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "claude-mythos-5.2"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "deepseek-flash-latest:tee"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "deepseek-v4.1-flash-1017:tee"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "glm-5.3-flash:tee"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "glm-flash-latest:tee"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "qwen4-35b-a3b"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "tinsel-alpha"): "clinepass API sync 2026-12-05 — carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    ("clinepass", "flint-latest:free"): "clinepass API sync 2026-12-05 — carrier arrival, $0 :free teaser; TR-362-disabled 2026-12-06 (recursive flint has no measured base anywhere)",
    ("clinepass", "flint-v1.1:free"): "clinepass API sync 2026-12-05 — carrier arrival, $0 :free teaser; TR-362-disabled 2026-12-06 (recursive flint has no measured base anywhere)",
    ("fireworks-ai", "accounts/fireworks/routers/glm-5p3-flash-us"): "models.dev sync 2026-12-05 — catalog arrival, sticker 0.225, alias -> glm-5.3-flash (US 1.5x factor corroborated) 2026-12-06",
    ("minimax", "MiniMax-M4"): "models.dev sync 2026-12-04 — catalog arrival, PAYG outside minimax flat plan, plan-sweep disabled 2026-12-05 (new gen, no measured base)",
    ("morph", "morph-qwen4-35b-a3b"): "models.dev sync 2026-12-05 — catalog arrival, manual INPUT-sticker fill 0.06 (ergo precedent), TR-362-disabled 2026-12-06 (no measured base)",
    ("ollama-cloud", "ergo"): "ollama catalog arrival 2026-12-04 — bucket-plan lane, per-model rate unpublished -> NULL + documented gap + null-stamps 2026-12-06",
    ("ollama-cloud", "glm-5.4"): "ollama catalog arrival 2026-12-04 — bucket-plan lane, per-model rate unpublished -> NULL + documented gap + null-stamps 2026-12-06",
    ("opencode-go", "glm-5.4"): "models.dev sync 2026-12-04 — catalog arrival, TR-362-disabled 2026-12-06 (new gen, no measured base)",
    ("opencode-go", "minimax-m4"): "models.dev sync 2026-12-04 — catalog arrival, TR-362-disabled 2026-12-06 (new gen, no measured base)",
    ("opencode-go", "subq-savant-1.4-free"): "models.dev sync 2026-12-06 — catalog arrival, blended-est $0, TR-362-disabled 2026-12-06 (new vendor, no measured base)",
    ("openrouter", "anthropic/claude-mythos-5"): "carrier import 2026-12-05 — DEAD-ID (probe 2026-12-06 HTTP 404, absent from live catalog), disabled with price kept for audit",
    ("openrouter", "anthropic/claude-mythos-5.1"): "carrier import 2026-12-05 — DEAD-ID (probe 2026-12-06 HTTP 404, absent from live catalog), disabled with price kept for audit",
    ("openrouter", "anthropic/claude-mythos-5.2"): "carrier import 2026-12-05 — DEAD-ID (probe 2026-12-06 HTTP 404, absent from live catalog), disabled with price kept for audit",
    ("openrouter", "openai/gpt-5.6-cyber"): "carrier import 2026-12-05 — DEAD-ID (probe 2026-12-06 HTTP 404, absent from live catalog), disabled with price kept for audit",
    ("openrouter", "minimax/minimax-m4"): "carrier import 2026-12-04 — new-gen arrival, TR-362-disabled 2026-12-06 (no measured base)",
    ("openrouter", "qwen/qwen4-35b-a3b"): "carrier import 2026-12-05 — new-gen sibling arrival, TR-362-disabled 2026-12-06 (no measured base; distinct from measured qwen4-max)",
    ("openrouter", "recursive/flint-v1.1:free"): "carrier import 2026-12-06 — $0 :free teaser, TR-362-disabled 2026-12-06 (no measured base)",
    ("openrouter", "stealth/tinsel-alpha"): "carrier import 2026-12-05 — $0 stealth canary, TR-362-disabled 2026-12-06 (no measured base)",
    ("openrouter", "~recursive/flint-latest:free"): "carrier import 2026-12-06 — $0 :free floating alias, TR-362-disabled 2026-12-06 (no measured base)",
    ("openrouter", "deepseek/deepseek-v4.1-flash-1017:tee"): "carrier import 2026-12-06 — TEE-rail arrival, alias -> deepseek-v4.1-flash-1017 (sticker-corroborated, same weights) 2026-12-06",
    ("openrouter", "z-ai/glm-5.3-flash:tee"): "carrier import 2026-12-06 — TEE-rail arrival, alias -> glm-5.3-flash (sticker-corroborated, same weights) 2026-12-06",
    ("openrouter", "~deepseek/deepseek-flash-latest:tee"): "carrier import 2026-12-06 — TEE-rail arrival, alias -> deepseek-flash (sticker-corroborated, same weights) 2026-12-06",
    ("openrouter", "~z-ai/glm-flash-latest:tee"): "carrier import 2026-12-06 — TEE-rail arrival, alias -> glm-5.3-flash (sticker-corroborated, same weights) 2026-12-06",
    ("xkiro", "google/gemini-4-neon"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "minimax/minimax-m4"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "moonshotai/kimi-k3.1-pro"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "recursive/flint-v1.1:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "reflection/beam-contributor:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "stealth/glyph-cluster:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "stealth/iceman:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "stealth/tinsel-alpha:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "subquadratic/subq-savant-1.4:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "tencent/hy-mt3-1.8b"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "tencent/hy-mt3-30b-a3b"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "tencent/hy-mt3-7b"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro", "tencent/hy4-flash"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "google/gemini-4-neon"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "minimax/minimax-m4"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "moonshotai/kimi-k3.1-pro"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "recursive/flint-v1.1:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "reflection/beam-contributor:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "stealth/glyph-cluster:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "stealth/iceman:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "stealth/tinsel-alpha:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "subquadratic/subq-savant-1.4:free"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "tencent/hy-mt3-1.8b"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "tencent/hy-mt3-30b-a3b"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "tencent/hy-mt3-7b"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    ("xkiro-2", "tencent/hy4-flash"): "TR-167 carrier refresh arrival 2026-12-02..12-06 onto the RETIRED xkiro carrier — retire prefix sweep 2026-12-06: archived (valid_to 2026-11-30, provider archived 11-30)",
    # 2026-11-25 tick (model-registry-data-quality cron): models.dev + clinepass
    # sync arrivals, all arrival-day gated in the same tick (lesson
    # ratchet-arrival-day): measured-base aliases, or TR-362-disable with the
    # sticker kept for audit; capability columns null-stamped (no-sample-yet).
    ("fireworks-ai", "accounts/fireworks/models/hy4-flash"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.07, TR-362-disabled (measured-below-floor precedent 2026-11-17)",
    ("fireworks-ai", "accounts/fireworks/models/qwen4-max"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 1.5, alias -> qwen4-max (measured launch-chart tiers)",
    ("fireworks-ai", "accounts/fireworks/models/ultramarine-1-flash-us"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.15, TR-362-disabled (proprietary bundle, no measured base)",
    ("fireworks-ai", "accounts/fireworks/routers/deepseek-v4p1-flash-1017-flex"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.15, alias -> deepseek-v4.1-flash-1017 (flex tier)",
    ("fireworks-ai", "accounts/fireworks/routers/deepseek-v4p1-flash-1017-us"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.45, alias -> deepseek-v4.1-flash-1017 (US premium)",
    ("fireworks-ai", "accounts/fireworks/routers/deepseek-v4p1-flash-us"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.45, alias -> deepseek-v4.1-flash (US premium)",
    ("fireworks-ai", "accounts/fireworks/routers/glm-5p3-us"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 2.1, alias -> glm-5.3 (US premium)",
    ("fireworks-ai", "accounts/fireworks/routers/kimi-k3-us"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 4.5, alias -> kimi-k3 (US premium)",
    ("fireworks-ai", "accounts/fireworks/routers/kimi-k3p1-pro-us"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 2.5, alias -> kimi-k3.1-pro (US premium)",
    ("opencode-go", "hungerg-free"): "models.dev sync 2026-11-25 — catalog arrival, blended-est $0, TR-362-disabled (proprietary bundle, no measured base)",
    ("openrouter", "upstage/solar-mini-4-5"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.01, TR-362-disabled (new Solar 4.5 gen, no measured base)",
    ("openrouter", "upstage/solar-pro-4-contributor"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.09, alias -> solar-pro4 (contributor discount)",
    ("openrouter", "xiaomi/mimo-v2.6-flash-mopd"): "models.dev sync 2026-11-25 — catalog arrival, sticker-priced 0.15, alias -> xiaomi/mimo-v2.6-flash (mopd serving variant)",
    ("stepfun", "step-1o-turbo-vision"): "models.dev sync 2026-11-25 — catalog arrival, outside Step Plan included list, TR-362-disabled (unmeasured vision turbo)",
    ("zai-glm", "glm-5.3-flashx-legal"): "models.dev sync 2026-11-25 — name-variant arrival, TR-362-disabled (FlashX not on the GLM Coding Plan, 2026-09-19 doctrine)",
    ("clinepass", "solar-mini-4-5"): "clinepass API sync 2026-11-25 — carrier arrival, TR-362-disabled PAYG-outside-flat-plan (not in included_models)",
    ("clinepass", "solar-pro-4-contributor"): "clinepass API sync 2026-11-25 — carrier arrival, TR-362-disabled PAYG-outside-flat-plan (not in included_models)",
    ("clinepass", "mimo-v2.6-flash-mopd"): "clinepass API sync 2026-11-25 — carrier arrival, TR-362-disabled PAYG-outside-flat-plan (not in included_models)",
    # TR-254 tick 2026-10-14 (model-registry-data-quality cron): carrier-arrival
    # lanes from the daily syncs + the HELD-lane filing wave. Every key matches a
    # lane in the committed models.jsonl at HEAD; reasons per family below.
    ("clinepass", "extract"): "clinepass API sync 2026-10-14 (carrier arrivals, engine-priced)",
    # 2026-11-01 (model-router-refresh tick): two research filings
    ("commandcode", "inclusionai/ling-3.1-flash-1019:free"): "filed 2026-11-01 — carrier-arrival :free dated leaf, $0 window-cost-pending (TR-070), census-stamped",
    ("openrouter", "z-ai/glm-5.3-flashx-legal"): "models.dev sync 2026-11-03 — new catalog lane, sticker-priced 0.37 (normalized:payg-sticker)",
    # 2026-11-14 tick: 4 carrier/catalog arrivals, all arrival-day gated (lesson ratchet-arrival-day)
    ("clinepass", "ling-3.2-flash:free"): "clinepass API sync 2026-11-14 — :free arrival, alive (500 wrapping OR-429 limit_rpd), TR-362-disabled at zero ratchet headroom",
    ("openrouter", "inclusionai/ling-3.2-flash:free"): "models.dev/preset import 2026-11-14 — :free arrival, alive (200 pong), TR-362-disabled at zero ratchet headroom",
    ("sambanova", "GLM-5.3"): "models.dev sync 2026-11-14 — catalog arrival, free-plan convention $0 + disabled (key dead 401 since 2026-09-02)",
    ("sambanova", "MiniMax-M3.1-Flash"): "models.dev sync 2026-11-14 — catalog arrival, free-plan convention $0 + disabled (key dead 401 since 2026-09-02)",
    # 2026-11-05 morph onboard (Bane directive): new Morph provider (Ultra plan)
    ("morph", "morph-dsv41flash"): "morph onboard 2026-11-05 — chat lane, sticker 0.12/0.80 (Ultra-unlimited family)",
    ("morph", "morph-dsv41flash-1017"): "morph onboard 2026-11-05 — chat lane, sticker 0.12/0.80, Ultra-unlimited (no token meter)",
    ("morph", "morph-kimik31"): "morph onboard 2026-11-05 — Kimi K3.1 plan-exclusive, unpriced by design (Ultra unlimited, not-published-by-provider stamps)",
    ("morph", "morph-fast-apply"): "morph onboard 2026-11-05 — Fast Apply merge model, sticker 0.80/1.20",
    ("morph", "morph-compactor"): "morph onboard 2026-11-05 — Compact model, sticker 0.20/0.50",
    ("morph", "morph-warp-grep-v2.1"): "morph onboard 2026-11-05 — WarpGrep v2.1 code-search subagent, sticker 0.80/0.80",
    # 2026-11-09 tick (model-registry-data-quality cron): carrier-arrival wave
    ("clinepass", "deepseek-v4.1-flash-1017:batch"): "clinepass API sync 2026-11-09 — carrier :batch arrival, disabled PAYG-outside-flat-plan (not in included_models)",
    ("clinepass", "morph-v3-fast:batch"): "clinepass API sync 2026-11-09 — carrier :batch arrival, disabled PAYG-outside-flat-plan (not in included_models)",
    ("clinepass", "morph-v3-large:batch"): "clinepass API sync 2026-11-09 — carrier :batch arrival, disabled PAYG-outside-flat-plan (not in included_models)",
    ("fireworks-ai", "accounts/fireworks/models/kimi-k3p1-pro"): "models.dev sync 2026-11-09 — catalog arrival, sticker-priced 2.0 (normalized:payg-sticker), TR-039 neutral test fill",
    ("fireworks-ai", "accounts/fireworks/routers/deepseek-v4p1-flash-1017-ultrafast"): "models.dev sync 2026-11-09 — catalog arrival, sticker-priced 2.4, alias -> deepseek-v4.1-flash + TR-039 test fill",
    ("ollama-cloud", "kimi-k3.1-pro"): "models.dev sync 2026-11-09 — name-variant arrival, bucket-plan unpriced NULL+note, census-stamped",
    ("openrouter", "deepseek/deepseek-v4.1-flash-1017:batch"): "openrouter carrier refresh 2026-11-09 — priced :batch arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "morph/morph-v3-fast:batch"): "openrouter carrier refresh 2026-11-09 — priced :batch arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "morph/morph-v3-large:batch"): "openrouter carrier refresh 2026-11-09 — priced :batch arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "z-ai/glm-5.2:batch"): "openrouter carrier refresh 2026-11-09 — priced :batch arrival, TR-362 usability ratchet disable (unmeasured)",
    ("clinepass", "glm-5.3-flashx-legal"): "clinepass API sync 2026-11-03 — carrier mirror of the new glm-5.3-flashx-legal arrival, price null pending sticker",
    ("openrouter", "nvidia/switchyard"): "filed 2026-11-01 — router meta-model, active NULL by design (10-14 hold superseded; unblocked the openrouter preset apply)",
    # 2026-11-05 (model-router-refresh tick): models.dev sync arrivals (3) +
    # clinepass API-sync arrivals auto-disabled by the plan sweep (6) + two
    # mirror-priced filings from the VANISHED/removal slice
    # 2026-11-06 (model-router-refresh tick): models.dev sync arrivals (3)
    ("opencode-go", "crouton-alpha-free"): "models.dev sync 2026-11-06 — new catalog lane, priced sub-bucket blended est (opencode-go $12/5h per_request plan)",
    ("openrouter", "google/gemini-omni-1.1-flash"): "models.dev sync 2026-11-06 — new catalog lane, sticker-priced 1.5 (normalized:payg-sticker)",
    ("openrouter", "google/gemini-omni-1.2-flash"): "models.dev sync 2026-11-06 — new catalog lane, sticker-priced 1.5 (normalized:payg-sticker)",
    ("clinepass", "auto-code"): "clinepass API sync 2026-11-06 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("clinepass", "gemini-omni-1.1-flash"): "clinepass API sync 2026-11-06 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("clinepass", "gemini-omni-1.2-flash"): "clinepass API sync 2026-11-06 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("opencode-go", "hy4"): "models.dev sync 2026-11-05 — new catalog lane, priced sub-bucket blended est 0.9007",
    ("openrouter", "inclusionai/ling-3.0-tiny"): "models.dev sync 2026-11-05 — new catalog lane, sticker-priced 0.015 (normalized:payg-sticker)",
    ("openrouter", "ricursiveai/ripple-65b-preview"): "models.dev sync 2026-11-05 — new catalog lane, sticker-priced 0.2 (normalized:payg-sticker)",
    ("clinepass", "ling-3.0-tiny"): "clinepass API sync 2026-11-05 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("clinepass", "ripple-65b-preview"): "clinepass API sync 2026-11-05 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("clinepass", "crouton-alpha"): "clinepass API sync 2026-11-05 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("clinepass", "hy4"): "clinepass API sync 2026-11-05 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("clinepass", "grok-4.6:batch"): "clinepass API sync 2026-11-05 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("clinepass", "grok-4.7:batch"): "clinepass API sync 2026-11-05 — carrier arrival, plan-sweep disabled (PAYG outside flat plan)",
    ("commandcode", "inclusionai/ling-3.1-flash-1019"): "filed 2026-11-05 — paid dated-snapshot leaf, priced at the gateway twin's rate 0.075 (mirror evidence, model_note filed)",
    ("opencode-go-2", "hy4"): "filed 2026-11-05 — seat-2 mirror of opencode-go/hy4, sticker parity 0.834/2.501 -> blended 0.9007",
    # 2026-11-04 (model-router-refresh tick): openrouter carrier-refresh arrivals,
    # applied-with-probe rows; data_class/api_type filled from sibling convention
    # (zdr / openai-chat) same day, census-stamped nulls cleared
    ("openrouter", "stealth/crouton-alpha"): "openrouter carrier refresh 2026-11-04 — stealth free-teaser arrival, $0 verified live with revoke discount row",
    ("openrouter", "tencent/hy4"): "openrouter carrier refresh 2026-11-04 — carrier-arrival lane, sticker-priced",
    ("openrouter", "x-ai/grok-4.6:batch"): "openrouter carrier refresh 2026-11-04 — batch-twin arrival, sticker-priced",
    ("openrouter", "x-ai/grok-4.7:batch"): "openrouter carrier refresh 2026-11-04 — batch-twin arrival, sticker-priced",
    ("clinepass", "gemini-4-argon"): "clinepass API sync 2026-10-14 (carrier arrivals, engine-priced)",
    ("clinepass", "gemini-4-argon:batch"): "clinepass API sync 2026-10-14 (carrier arrivals, engine-priced)",
    ("clinepass", "lfm-2.5-24b-a2b"): "clinepass API sync 2026-10-14 (carrier arrivals, engine-priced)",
    ("clinepass", "pareto-26.9"): "clinepass API sync 2026-10-14 (carrier arrivals, engine-priced)",
    ("clinepass", "pareto-latest"): "clinepass API sync 2026-10-14 (carrier arrivals, engine-priced)",
    ("clinepass", "summarize"): "clinepass API sync 2026-10-14 (carrier arrivals, engine-priced)",
    ("commandcode", "claude-haiku-5-5"): "TR-254 HELD-lane filing 2026-10-14 (vendor stickers from models.dev)",
    ("commandcode", "google/gemini-4-argon"): "TR-254 HELD-lane filing 2026-10-14 (vendor stickers from models.dev)",
    ("commandcode", "meta/muse-wonder-1.0"): "TR-254 HELD-lane filing 2026-10-14 (vendor stickers from models.dev)",
    ("commandcode", "mistral/mistral-large-4"): "TR-254 HELD-lane filing 2026-10-14 (vendor stickers from models.dev)",
    ("commandcode", "stealth/glyph-cluster:free"): "TR-254 HELD-lane filing 2026-10-14 (vendor stickers from models.dev)",
    ("commandcode-2", "claude-haiku-5-5"): "TR-254 HELD-lane filing 2026-10-14 (vendor stickers from models.dev)",
    ("opencode-go", "cat-jam-free"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("opencode-go", "gemini-4-argon-contributor"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("opencode-go-2", "claude-haiku-5-5"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "anthropic/claude-haiku-5.5:batch"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "google/gemini-4-argon"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "google/gemini-4-argon:batch"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "liquid/lfm-2.5-24b-a2b"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "scaledown/extract"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "scaledown/summarize"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "unbiased/pareto-26.9"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("openrouter", "~unbiased/pareto-latest"): "models.dev sync 2026-10-14 (carrier arrivals, priced)",
    ("xkiro", "apodex/apodex-1.1-mini:free"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "meta/muse-spark-1.2-contributor:free"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "minimax/minimax-m2"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "minimax/minimax-m2.1"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "minimax/minimax-m2.1-highspeed"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "minimax/minimax-m2.5-highspeed"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "minimax/minimax-m2.7-highspeed"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "mistralai/mistral-large-4-0"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "moonshotai/kimi-k3-agent"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "stealth/big-pickle"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro", "tencent/hy3-preview"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "apodex/apodex-1.1-mini:free"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "meituan/longcat-2.5-preview:free"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "meta/muse-spark-1.2-contributor:free"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "minimax/minimax-m2"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "minimax/minimax-m2.1"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "minimax/minimax-m2.1-highspeed"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "minimax/minimax-m2.5-highspeed"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "minimax/minimax-m2.7-highspeed"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "mistralai/mistral-large-4-0"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "moonshotai/kimi-k3-agent"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "stealth/big-pickle"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    ("xkiro-2", "tencent/hy3-preview"): "xkiro carrier refresh 2026-10-14 (TR-167 import + TR-254 filing)",
    # sync arrivals 2026-10-26 (model-registry-data-quality cron):
    # 7 commandcode + 6 opencode-go-2 lanes filed by the carrier
    # refresh after preset sticker fills (models.dev-sourced).
    ("commandcode", "inclusionai/ling-3.1-flash"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("commandcode", "meta/muse-spark-open"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("commandcode", "minimax/minimax-m3.1-flash"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("commandcode", "moonshotai/Kimi-K3.1-Pro"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("commandcode", "nvidia/nemotron-3.5-super-vl"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("commandcode", "ornith/ornith-1.5-122b"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("commandcode", "reflection/beam:free"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev; free SKU + TR-070 tag)",
    ("opencode-go-2", "beam-free"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev; free SKU + TR-070 tag)",
    ("opencode-go-2", "gemini-4-argon"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("opencode-go-2", "iceman-contributor-free"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev; free SKU + TR-070 tag)",
    ("opencode-go-2", "kimi-k3.1-pro"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("opencode-go-2", "minimax-m3.1-flash"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    ("opencode-go-2", "step-5-preview"): "carrier refresh 2026-10-26 (preset sticker fills from models.dev)",
    # --- end TR-254 additions ---
    # models.dev sync 2026-10-19 (model-registry-data-quality cron pre-run):
    # two catalog arrivals. fireworks deepseek-v4p1-flash-1017 = dated
    # V4.1-Flash snapshot (alias row -> canonical weights + TR-039 test fill);
    # minimax MiniMax-M3.1-Flash = catalog-only, no sticker anywhere, NOT on
    # the Token Plan included list -> price NULL + model_note + null_reasons
    # stamp "not-published-by-provider" (census AC4 green same tick).
    ("fireworks-ai", "accounts/fireworks/models/deepseek-v4p1-flash-1017"): "models.dev sync 2026-10-19 (catalog arrival; TR-039 alias+test-fill pair)",
    ("minimax", "MiniMax-M3.1-Flash"): "models.dev sync 2026-10-19 (catalog arrival; unpriced, stamped not-published-by-provider)",
    # clinepass API sync 2026-10-13 (model-registry-data-quality cron pre-run):
    # new catalog lane listed by GET /models; chat-probed 404 at all three id
    # forms; plan sweep disabled it (not in included_models, no discount).
    # Evidence: probe_fixes clinepass/muse-wonder row 2026-10-13.
    ("clinepass", "muse-wonder"): "clinepass sync 2026-10-13 (sweep-disabled)",
    # sync arrivals 2026-10-22 (model-registry-data-quality cron pre-run):
    # clinepass API sync +1 (flint-v1.0:free — :free discount row + F3
    # window-cost-pending story) and models.dev sync +1 (openrouter
    # recursive/flint-v1.0:free — 0/0 sticker on the :free variant, paid SKU
    # unlisted -> same TR-070 pending tag).
    ("clinepass", "flint-v1.0:free"): "clinepass API sync 2026-10-22 (carrier arrival; :free + TR-070 window-cost-pending)",
    ("openrouter", "recursive/flint-v1.0:free"): "models.dev sync 2026-10-22 (carrier arrival; :free sticker 0/0 + TR-070 window-cost-pending)",
    # TR-217 weekly MODEL lane 2026-09-29: router_modelsdev.py sync imports.
    # sonnet-5.5 live-verified (chat 200); the two daybreak ids are catalog
    # rows for the documented-gap model_notes (absent from the live listing).
    ("openrouter", "anthropic/claude-sonnet-5.5"): "TR-217 (7de3c9b)",
    ("openai-codex", "gpt-daybreak-blue-latest"): "TR-217 (7de3c9b)",
    ("openai-codex", "gpt-daybreak-red-latest"): "TR-217 (7de3c9b)",
    # TR-217 continuation 2026-09-29/30 (7de3c9b + 3a88c97): weekly MODEL lane
    # imports — gpt-6.1-sol across lanes + provider syncs. Each row's
    # price_evidence carries the import provenance (TR-199 rule).
    ("commandcode", "claude-sonnet-5-5"): "TR-217 (3a88c97)",
    ("commandcode", "deepseek/deepseek-v4.1-flash-fast"): "TR-217 (3a88c97)",
    ("commandcode", "gpt-6.1-sol"): "TR-217 (3a88c97)",
    ("commandcode", "inclusionai/ling-3.1-flash:free"): "TR-217 (3a88c97)",
    ("opencode-go-2", "longcat-2.5-preview-free"): "TR-217 (3a88c97)",
    ("openrouter", "anthropic/claude-sonnet-5.5:batch"): "TR-217 (3a88c97)",
    ("openrouter", "openai/gpt-6.1-sol"): "TR-217 (3a88c97)",
    ("openrouter", "openai/gpt-6.1-sol-pro"): "TR-217 (3a88c97)",
    ("openrouter", "openai/gpt-6.1-sol-pro:batch"): "TR-217 (3a88c97)",
    ("openrouter", "openai/gpt-6.1-sol:batch"): "TR-217 (3a88c97)",
    ("xkiro", "openai/gpt-6.1-sol"): "TR-217 (3a88c97)",
    ("xkiro-2", "openai/gpt-6.1-sol"): "TR-217 (3a88c97)",
    ("xkiro-2", "moonshotai/kimi-k2.7-code-highspeed"): "TR-217 (3a88c97)",
    ("xkiro-2", "moonshotai/kimi-k2.8-preview"): "TR-217 (3a88c97)",
    ("xkiro-2", "moonshotai/kimi-k3-256k"): "TR-217 (3a88c97)",
    # xkiro/xkiro-2 preset import (3a88c97): plan-covered free SKUs; each row's
    # price_evidence now carries the TR-070 window-cost-pending tag.
    # 2026-09-30 pre-run syncs: clinepass API +6 lanes (claude-sonnet-5.5
    # paid+batch, gpt-6.1-sol family) and models.dev +1 (openai-codex
    # gpt-6.1-sol, priced same day, research row 2026-09-29 DevDay $2/$10).
    ("clinepass", "claude-sonnet-5.5"): "TR-217 (2026-09-30 clinepass API sync)",
    ("clinepass", "claude-sonnet-5.5:batch"): "TR-217 (2026-09-30 clinepass API sync)",
    ("clinepass", "gpt-6.1-sol"): "TR-217 (2026-09-30 clinepass API sync)",
    ("clinepass", "gpt-6.1-sol-pro"): "TR-217 (2026-09-30 clinepass API sync)",
    ("clinepass", "gpt-6.1-sol-pro:batch"): "TR-217 (2026-09-30 clinepass API sync)",
    ("clinepass", "gpt-6.1-sol:batch"): "TR-217 (2026-09-30 clinepass API sync)",
    ("openai-codex", "gpt-6.1-sol"): "TR-217 (2026-09-30 models.dev sync)",
    # 2026-10-02 pre-run syncs: models.dev +2 (openrouter apodex :free +
    # pareto-26.10-preview, both paid-sticker priced except the :free twin)
    # and clinepass API +2 (apodex-1.1-mini:free discount row +
    # pareto-26.10-preview, the latter quality-disabled on import).
    ("clinepass", "apodex-1.1-mini:free"): "TR-217 (2026-10-02 clinepass API sync)",
    ("clinepass", "pareto-26.10-preview"): "TR-217 (2026-10-02 clinepass API sync)",
    ("openrouter", "apodex/apodex-1.1-mini:free"): "TR-217 (2026-10-02 models.dev sync)",
    ("openrouter", "unbiased/pareto-26.10-preview"): "TR-217 (2026-10-02 models.dev sync)",
    ("xkiro", "dots-studio/dots-3-note-preview:free"): "TR-217 (3a88c97)",
    ("xkiro", "inclusionai/ling-3.0-flash-sante:free"): "TR-217 (3a88c97)",
    ("xkiro", "liquid/lfm-2.5-2.6b:free"): "TR-217 (3a88c97)",
    ("xkiro", "meta/muse-spark-1.3-contributor:free"): "TR-217 (3a88c97)",
    ("xkiro", "stealth/pixel-canary:free"): "TR-217 (3a88c97)",
    ("xkiro", "stealth/space-bunny-alpha:free"): "TR-217 (3a88c97)",
    ("xkiro", "xiaomi/mimo-v2.6-flash:free"): "TR-217 (3a88c97)",
    # 2026-10-07 pre-run syncs: models.dev +2 (openrouter google/
    # gemini-nano-banana-2.1 — image-output model, DISABLED same day as a
    # phantom-head — and mistralai/mistral-large-4-0) and clinepass API +2
    # (gemini-nano-banana-2.1, mistral-large-4-0 — both catalog rows).
    ("clinepass", "gemini-nano-banana-2.1"): "TR-217 (2026-10-07 clinepass API sync)",
    ("clinepass", "mistral-large-4-0"): "TR-217 (2026-10-07 clinepass API sync)",
    ("openrouter", "google/gemini-nano-banana-2.1"): "TR-217 (2026-10-07 models.dev sync)",
    ("openrouter", "mistralai/mistral-large-4-0"): "TR-217 (2026-10-07 models.dev sync)",
    ("xkiro-2", "dots-studio/dots-3-note-preview:free"): "TR-217 (3a88c97)",
    ("xkiro-2", "inclusionai/ling-3.0-flash-sante:free"): "TR-217 (3a88c97)",
    ("xkiro-2", "liquid/lfm-2.5-2.6b:free"): "TR-217 (3a88c97)",
    ("xkiro-2", "meta/muse-spark-1.3-contributor:free"): "TR-217 (3a88c97)",
    ("xkiro-2", "stealth/pixel-canary:free"): "TR-217 (3a88c97)",
    ("xkiro-2", "stealth/space-bunny-alpha:free"): "TR-217 (3a88c97)",
    ("xkiro-2", "xiaomi/mimo-v2.6-flash:free"): "TR-217 (3a88c97)",
    # 2026-10-03 pre-run syncs: models.dev +2 (openrouter inclusionai/
    # ling-3.1-flash $0 catalog-verified free launch 2026-10-02, synthetic
    # hf:zai-org/GLM-5.3 $1.4 sticker) and clinepass API +2 (ling-3.1-flash +
    # switchyard, both plan-swept PAYG-disabled at import). Note: the first
    # 10-03 seed silently dropped all 4 (lesson seed-silent-fallback-restore-
    # lanes); re-running the sync writers restored them verbatim before commit.
    ("clinepass", "ling-3.1-flash"): "TR-217 (2026-10-03 clinepass API sync)",
    ("clinepass", "switchyard"): "TR-217 (2026-10-03 clinepass API sync)",
    ("openrouter", "inclusionai/ling-3.1-flash"): "TR-217 (2026-10-03 models.dev sync)",
    ("synthetic", "hf:zai-org/GLM-5.3"): "TR-217 (2026-10-03 models.dev sync)",
    # 2026-10-05/06 pre-run models.dev sync: +1 (opencode-go/space-bunny,
    # catalog-only import; priced 0.168 sub-bucket blended est same run; the
    # stealth/space-bunny-alpha + pixel-canary mirror lanes were disabled
    # upstream-unpriceable 2026-10-06 — row EDITS do not affect this pin).
    ("opencode-go", "space-bunny"): "TR-217 (2026-10-05 models.dev sync)",
    # 2026-10-08 pre-run models.dev sync: +3 (opencode-go claude-haiku-5-5
    # catalog-only import, priced 0.116 sub-bucket blended est same run;
    # openrouter anthropic/claude-haiku-5.5 PAYG sticker 0.10 same run;
    # ollama-cloud mistral-large-4 catalog-only import, bucket-plan lane left
    # NULL with stamp + model_note 2026-10-08).
    ("opencode-go", "claude-haiku-5-5"): "TR-217 (2026-10-08 models.dev sync)",
    ("openrouter", "anthropic/claude-haiku-5.5"): "TR-217 (2026-10-08 models.dev sync)",
    ("ollama-cloud", "mistral-large-4"): "TR-217 (2026-10-08 models.dev sync)",
    # 2026-10-08 pre-run clinepass API sync: +2 (claude-haiku-5.5 + :batch,
    # catalog rows; PAYG sticker priced same run).
    ("clinepass", "claude-haiku-5.5"): "TR-217 (2026-10-08 clinepass API sync)",
    ("clinepass", "claude-haiku-5.5:batch"): "TR-217 (2026-10-08 clinepass API sync)",
    # 2026-10-08/09 pre-run syncs: clinepass API +2 (ling-3.0-flash-sante,
    # step-5-preview — clinepass-api provenance, catalog rows); models.dev
    # +2 (neuralwatt mimo-v2.6-pro + -flex, normalized:payg-sticker);
    # opencode-go +1 (step-5-preview-free, sub-bucket blended est);
    # openrouter +2 (inclusionai/ling-3.0-flash-sante,
    # stepfun/step-5-preview — normalized:payg-sticker).
    ("clinepass", "ling-3.0-flash-sante"): "TR-217 (2026-10-09 clinepass API sync)",
    ("clinepass", "step-5-preview"): "TR-217 (2026-10-09 clinepass API sync)",
    ("neuralwatt", "mimo-v2.6-pro"): "TR-217 (2026-10-09 models.dev sync)",
    ("neuralwatt", "mimo-v2.6-pro-flex"): "TR-217 (2026-10-09 models.dev sync)",
    ("opencode-go", "step-5-preview-free"): "TR-217 (2026-10-09 models.dev sync)",
    ("openrouter", "inclusionai/ling-3.0-flash-sante"): "TR-217 (2026-10-09 models.dev sync)",
    ("openrouter", "stepfun/step-5-preview"): "TR-217 (2026-10-09 models.dev sync)",
    # TR-222 (2026-10-12): xkiro kimi-k2.8 lane family — the bare k2.8-preview
    # id 404s upstream (live probe; the -agent serving form is the only one the
    # xkiro catalog lists), so the roster model onboarded as TWO dated rows
    # (xkiro + xkiro-2 mirror twin). Plus the LongCat-2.5 preview :free SKU.
    ("xkiro", "moonshotai/kimi-k2.8-preview-agent"): "TR-222 (2026-10-12 xkiro live catalog)",
    ("xkiro-2", "moonshotai/kimi-k2.8-preview-agent"): "TR-222 (2026-10-12 xkiro live catalog)",
    ("xkiro", "meituan/longcat-2.5-preview:free"): "TR-222 (2026-10-12 xkiro live catalog)",
    # TR-200 (2026-10-12): models.dev payload schema drift — the flat
    # vision/modality/knowledge_cutoff keys became modalities/knowledge.
    # Fixing the reader made `meta/muse-wonder` (openrouter) pass the
    # relevance gate for the first time (reasoning + 1M ctx, text out):
    # a legitimate chat-lane import, priced same run by router_pricing.py
    # (normalized:payg-sticker).
    ("openrouter", "meta/muse-wonder"): "TR-200 (2026-10-12 models.dev sync)",
    ("commandcode", "Qwen/Qwen3.8-Max-Prime"): "2026-10-15 cron: commandcode net-new lane filed via preset sticker_prices (OpenRouter sticker 4.0/12.0)",
    ("opencode-go-2", "cat-jam-free"): "2026-10-15 cron: og-2 HELD lane filed (models.dev opencode-go sticker 0/0)",
    ("opencode-go-2", "gemini-4-argon-contributor"): "2026-10-15 cron: og-2 HELD lane filed (models.dev opencode-go sticker 4/20)",
    ("opencode-go-2", "space-bunny"): "2026-10-15 cron: og-2 HELD lane filed (models.dev opencode-go sticker 0.15/0.6)",
    ("opencode-go-2", "step-5-preview-free"): "2026-10-15 cron: og-2 HELD lane filed (models.dev opencode-go sticker 0/0)",
    # 2026-10-16 cron (model-registry-data-quality): the models.dev sync's 8
    # catalog additions + the clinepass API sync's nemotron :free lane + the 4
    # clinepass catalog-mirror of the same models.dev arrivals. Engine-priced
    # same run (sticker / blended-est / :free discount; the two :free lanes
    # carry the F3 window-cost-pending story).
    ("clinepass", "moondream3-preview"): "clinepass API sync 2026-10-16 (models.dev OR arrival mirror, plan-swept unpriced disabled)",
    ("clinepass", "moondream3.1-9b-a2b"): "clinepass API sync 2026-10-16 (models.dev OR arrival mirror, plan-swept unpriced disabled)",
    ("clinepass", "muse-spark-open"): "clinepass API sync 2026-10-16 (models.dev OR arrival mirror, plan-swept unpriced disabled)",
    ("clinepass", "nemotron-3.5-super-vl"): "clinepass API sync 2026-10-16 (plan-swept: not in included_models, no discount)",
    ("clinepass", "nemotron-3.5-super-vl:free"): "clinepass API sync 2026-10-16 (:free lane, temporary-discount priced + F3 window story)",
    ("fireworks-ai", "accounts/fireworks/models/muse-spark-open"): "models.dev sync 2026-10-16 (catalog addition, payg-sticker priced)",
    ("ollama-cloud", "muse-spark-open"): "models.dev sync 2026-10-16 (catalog addition, bucket-plan unpriced documented)",
    ("opencode-go", "step-5-preview"): "models.dev sync 2026-10-16 (catalog addition, sub-bucket blended est)",
    ("openrouter", "meta/muse-spark-open"): "models.dev sync 2026-10-16 (catalog addition, payg-sticker priced)",
    ("openrouter", "moondream/moondream3-preview"): "models.dev sync 2026-10-16 (catalog addition, payg-sticker priced)",
    ("openrouter", "moondream/moondream3.1-9b-a2b"): "models.dev sync 2026-10-16 (catalog addition, payg-sticker priced)",
    ("openrouter", "nvidia/nemotron-3.5-super-vl"): "models.dev sync 2026-10-16 (catalog addition, payg-sticker priced)",
    ("openrouter", "nvidia/nemotron-3.5-super-vl:free"): "models.dev sync 2026-10-16 (catalog addition, :free discount priced + F3 window story)",
    # 2026-10-17 tick (model-registry-data-quality cron): 10-17 carrier/sync
    # arrivals. Every key verified present in models.jsonl at HEAD; priced
    # per provider convention or held unpriced per the HELD-lane law
    # (no sticker anywhere -> visible gap, tracked via data/catalogs notes).
    ("clinepass", "beam-1.0-501b-a23b"): "clinepass API sync 2026-10-17 (carrier arrival, payg-sticker priced)",
    ("clinepass", "deepseek-v4.1-flash-1017"): "clinepass API sync 2026-10-17 (carrier arrival, payg-sticker priced)",
    ("clinepass", "glimpse"): "clinepass API sync 2026-10-17 (carrier arrival, payg-sticker priced)",
    ("clinepass", "qwen3.7-plus:batch"): "clinepass API sync 2026-10-17 (carrier arrival, batch-tier priced)",
    ("clinepass", "xing4.0-29b-a4b:free"): "clinepass API sync 2026-10-17 (:free discount + F3 window-cost-pending tag; no sticker anywhere)",
    ("opencode-go", "beam-free"): "models.dev sync 2026-10-17 (Go catalog arrival; sub-bucket blended est, mirror held twin unpriced)",
    ("openrouter", "deepseek/deepseek-v4.1-flash-1017"): "models.dev sync 2026-10-17 (catalog addition, payg-sticker priced)",
    ("openrouter", "elorian/glimpse"): "models.dev sync 2026-10-17 (catalog addition, payg-sticker priced)",
    ("openrouter", "qwen/qwen3.7-plus:batch"): "models.dev sync 2026-10-17 (batch-tier priced; api_type/data_class stamped unknown-by-design)",
    ("openrouter", "reflection/beam-1.0-501b-a23b"): "models.dev sync 2026-10-17 (catalog addition, payg-sticker priced)",
    ("openrouter", "xingchen-agi/xing4.0-29b-a4b:free"): "models.dev sync 2026-10-17 (:free sticker 0/0 + F3 window-cost-pending tag; no paid sibling published)",
    ("xkiro", "anthropic/claude-haiku-5.5"): "xkiro catalog refresh 2026-10-16 (plan-covered lane; census-stamped api_type/data_class)",
    ("xkiro", "anthropic/claude-sonnet-5.5"): "xkiro catalog refresh 2026-10-16 (plan-covered lane; census-stamped api_type/data_class)",
    ("xkiro-2", "anthropic/claude-haiku-5.5"): "xkiro-2 catalog refresh 2026-10-16 (seat mirror; census-stamped api_type/data_class)",
    ("xkiro-2", "anthropic/claude-sonnet-5.5"): "xkiro-2 catalog refresh 2026-10-16 (seat mirror; census-stamped api_type/data_class)",
    # 2026-10-18 tick (model-router-refresh cron): carrier/sync arrivals.
    # clinepass pareto-26.10 plan-sweep-disabled on import (PAYG outside the
    # flat plan); ollama-cloud SKU is catalog-only unpriced (bucket plan,
    # null_reasons-stamped); openrouter lane engine-priced payg-sticker 0.8.
    ("clinepass", "pareto-26.10"): "clinepass API sync 2026-10-18 (carrier arrival, plan-sweep disabled)",
    ("ollama-cloud", "deepseek-v4.1-flash:1017"): "models.dev sync 2026-10-18 (new 10-17 SKU, catalog-only, bucket-plan unpriced + stamped)",
    ("openrouter", "unbiased/pareto-26.10"): "models.dev sync 2026-10-18 (carrier arrival, payg-sticker priced)",
    # 2026-10-20 tick (model-router-refresh cron): the minimax-m3.1-flash
    # generation + inception/mercury-3 arrived across 4 carriers + the
    # clinepass mirror. Engine-priced same run (sticker / blended-est /
    # :free discount); the two out-of-plan lanes were plan-sweep disabled.
    ("minimax", "MiniMax-M3.1-Flash"): "models.dev sync 2026-10-19 (catalog addition, plan-sweep disabled 2026-10-20: PAYG outside minimax flat plan)",
    ("clinepass", "mercury-3"): "clinepass API sync 2026-10-20 (carrier arrival, plan-sweep disabled: PAYG outside clinepass flat plan)",
    ("clinepass", "minimax-m3.1-flash:free"): "clinepass API sync 2026-10-20 (:free lane, temporary-discount priced + F3 tag)",
    ("ollama-cloud", "minimax-m3.1-flash"): "models.dev sync 2026-10-20 (catalog addition, bucket-plan unpriced + stamped)",
    ("opencode-go", "minimax-m3.1-flash-free"): "models.dev sync 2026-10-20 (Go catalog arrival; sub-bucket blended est)",
    ("openrouter", "inception/mercury-3"): "models.dev sync 2026-10-20 (catalog addition, payg-sticker priced)",
    ("openrouter", "minimax/minimax-m3.1-flash:free"): "models.dev sync 2026-10-20 (catalog addition, :free sticker 0/0 + F3 tag)",
    ("xkiro", "minimax/minimax-m3.1-flash"): "xkiro carrier refresh 2026-10-20 (plan-covered lane, internal /30)",
    ("xkiro-2", "minimax/minimax-m3.1-flash"): "xkiro-2 carrier refresh 2026-10-20 (seat mirror, internal /30)",
    ("ollama-cloud", "beam"): "models.dev sync 2026-10-21 (catalog addition, bucket-plan unpriced + stamped)",
    ("synthetic", "hf:deepseek-ai/DeepSeek-V4.1-Flash-1017"): "models.dev sync 2026-10-21 (catalog addition, payg-sticker priced)",
    ("clinepass", "cline-new27-20261022-gpt61sol-azure-r1"): "clinepass API sync 2026-10-23 (carrier arrivals, PAYG-outside-plan disabled)",
    ("clinepass", "cline-new27-20261022-nemotron35vl-coreweave-r1"): "clinepass API sync 2026-10-23 (carrier arrivals, PAYG-outside-plan disabled)",
    ("clinepass", "cline-new27-20261022-opus55-vertex-global-r1"): "clinepass API sync 2026-10-23 (carrier arrivals, PAYG-outside-plan disabled)",
    ("clinepass", "cline-new27-20261022-sonnet55-vertex-global-r1"): "clinepass API sync 2026-10-23 (carrier arrivals, PAYG-outside-plan disabled)",
    ("clinepass", "minimax-m3.1-flash"): "clinepass API sync 2026-10-23 (carrier arrivals, PAYG-outside-plan disabled)",
    ("fireworks-ai", "accounts/fireworks/models/minimax-m3p1-flash"): "models.dev sync 2026-10-23 (catalog arrivals, engine-priced)",
    ("fireworks-ai", "accounts/fireworks/routers/deepseek-v4p1-flash-1017-spot"): "models.dev sync 2026-10-23 (catalog arrivals, engine-priced)",
    ("fireworks-ai", "accounts/fireworks/routers/deepseek-v4p1-flash-spot"): "models.dev sync 2026-10-23 (catalog arrivals, engine-priced)",
    ("fireworks-ai", "accounts/fireworks/routers/glm-5p3-spot"): "models.dev sync 2026-10-23 (catalog arrivals, engine-priced)",
    ("fireworks-ai", "accounts/fireworks/routers/kimi-k3-spot"): "models.dev sync 2026-10-23 (catalog arrivals, engine-priced)",
    ("opencode-go", "minimax-m3.1-flash"): "models.dev sync 2026-10-23 (catalog arrivals, engine-priced)",
    ("openrouter", "minimax/minimax-m3.1-flash"): "models.dev sync 2026-10-23 (catalog arrivals, engine-priced)",
    # models.dev/clinepass sync 2026-10-24: two clinepass API arrivals and
    # two models.dev carrier arrivals; all are recorded by the same pre-run
    # sync and must remain explicit additions to the historical pin.
    ("clinepass", "cline-mistral-k5-20261023-large4-zdr-r1"): "clinepass API sync 2026-10-24 (carrier arrival, PAYG-outside-plan disabled)",
    ("clinepass", "kimi-k3.1-pro"): "clinepass API sync 2026-10-24 (carrier arrival, PAYG-outside-plan disabled)",
    ("opencode-go", "kimi-k3.1-pro"): "models.dev sync 2026-10-24 (catalog arrival, sub-bucket priced)",
    ("openrouter", "moonshotai/kimi-k3.1-pro"): "models.dev sync 2026-10-24 (catalog arrival, payg-sticker priced)",
    # models.dev sync 2026-10-25 (model-registry-data-quality cron): three
    # carrier arrivals (two sub-bucket priced opencode-go lanes, one
    # payg-sticker priced openrouter lane); TR-070 window-cost tags applied
    # to the two $0 SKUs in the same tick.
    ("opencode-go", "gemini-4-argon"): "models.dev sync 2026-10-25 (catalog arrival, sub-bucket priced)",
    ("opencode-go", "iceman-contributor-free"): "models.dev sync 2026-10-25 (catalog arrival, sub-bucket priced, $0 promo)",
    ("openrouter", "liquid/lfm-2.5-2.6b"): "models.dev sync 2026-10-25 (catalog arrival, payg-sticker priced)",
    # sync arrivals 2026-10-27 (model-registry-data-quality cron): the
    # gpt-6.1-terra wave — 10 lanes across 4 carriers (models.dev catalog
    # + clinepass API). Kit applied same tick: TR-039 alias+test-fill
    # (prefixed->bare), census stamp (codex price), thin-row backfills.
    ("clinepass", "gpt-6.1-terra"): "clinepass API sync 2026-10-27 (carrier arrival; sweep-disabled, thin row backfilled)",
    ("clinepass", "gpt-6.1-terra-pro"): "clinepass API sync 2026-10-27 (carrier arrival; sweep-disabled, thin row backfilled)",
    ("clinepass", "gpt-6.1-terra:batch"): "clinepass API sync 2026-10-27 (carrier arrival; sweep-disabled, thin row backfilled)",
    ("clinepass", "gpt-6.1-terra-pro:batch"): "clinepass API sync 2026-10-27 (carrier arrival; sweep-disabled, thin row backfilled)",
    ("commandcode", "gpt-6.1-terra"): "models.dev sync 2026-10-27 (payg-sticker priced; TR-039 alias+test-fill)",
    ("openai-codex", "gpt-6.1-terra"): "models.dev sync 2026-10-27 (unpriced; provider disabled TR-341 credits; census stamp)",
    ("openrouter", "openai/gpt-6.1-terra"): "models.dev sync 2026-10-27 (payg-sticker priced; TR-039 alias+test-fill)",
    ("openrouter", "openai/gpt-6.1-terra-pro"): "models.dev sync 2026-10-27 (payg-sticker priced)",
    ("openrouter", "openai/gpt-6.1-terra:batch"): "models.dev sync 2026-10-27 (payg-sticker priced; :batch twin backfilled)",
    ("openrouter", "openai/gpt-6.1-terra-pro:batch"): "models.dev sync 2026-10-27 (payg-sticker priced; :batch twin backfilled)",
    ("clinepass", "particle-1"): "clinepass carrier sync 2026-10-29 (arrival; plan-sweep disabled as PAYG-outside-plan; census stamp)",
    ("clinepass", "ternary-bonsai-2-9b"): "clinepass carrier sync 2026-10-29 (arrival; plan-sweep disabled as PAYG-outside-plan; census stamp)",
    ("openrouter", "particle-ai/particle-1"): "models.dev sync 2026-10-29 (arrival; payg-sticker priced)",
    ("openrouter", "prism-ml/ternary-bonsai-2-9b"): "models.dev sync 2026-10-29 (arrival; payg-sticker priced)",
    # bc3f890 (2026-10-29) weekly model-data lane 1/3 refresh: 4 xkiro/xkiro-2
    # carrier arrivals from the 10-29 provider_import preset sync. All are
    # plan-covered lanes (xkiro $200 coding plan covers catalog in-window).
    ("xkiro", "nvidia/nemotron-3.5-super-vl"): "xkiro carrier refresh 2026-10-29 (provider_import preset sync; plan-covered lane)",
    ("xkiro", "openai/gpt-6.1-terra"): "xkiro carrier refresh 2026-10-29 (provider_import preset sync; plan-covered lane)",
    ("xkiro-2", "nvidia/nemotron-3.5-super-vl"): "xkiro-2 carrier refresh 2026-10-29 (seat mirror; provider_import preset sync; plan-covered lane)",
    ("xkiro-2", "openai/gpt-6.1-terra"): "xkiro-2 carrier refresh 2026-10-29 (seat mirror; provider_import preset sync; plan-covered lane)",
    # 2026-11-02 (model-router-refresh tick): models.dev sync added 2 ollama-cloud
    # mimo-v2.6 name-variant lanes. Bucket-plan documented gap: NULL price +
    # model_notes row + null_reasons stamps (census green same tick).
    ("ollama-cloud", "mimo-v2.6-flash"): "models.dev sync 2026-11-02 (bucket-plan documented gap, census-stamped)",
    ("ollama-cloud", "mimo-v2.6-pro"): "models.dev sync 2026-11-02 (bucket-plan documented gap, census-stamped)",
    # 2026-11-07 (model-router-refresh tick, INT-CI-23 wave): clinepass API sync
    # arrivals (3), models.dev sync arrivals (2 liquid lanes), and openrouter
    # carrier-refresh batch-variant arrivals (5). Every lane census-stamped
    # same tick (TR-369); the two :free lanes carry the F3 window-cost-pending tag.
    ("clinepass", "lfm-3-1.7b"): "clinepass API sync 2026-11-07 (carrier arrival, price null pending sticker, census-stamped)",
    ("clinepass", "lfm-3-1.7b:free"): "clinepass API sync 2026-11-07 (carrier arrival with free-lane discount row; $0 window-cost-pending TR-070/F3, census-stamped)",
    ("clinepass", "qwen3.8-27b:batch"): "clinepass API sync 2026-11-07 (batch-variant carrier arrival, price null pending sticker, census-stamped)",
    ("openrouter", "deepseek/deepseek-v4-flash-0731:batch"): "openrouter carrier refresh 2026-11-07 (batch-variant arrival, carrier-sticker priced, census-stamped)",
    ("openrouter", "liquid/lfm-3-1.7b"): "models.dev sync 2026-11-07 (new catalog lane, sticker-priced, census-stamped)",
    ("openrouter", "liquid/lfm-3-1.7b:free"): "models.dev sync 2026-11-07 (:free twin, $0 window-cost-pending TR-070/F3, census-stamped)",
    ("openrouter", "meta/muse-glimmer-30b:batch"): "openrouter carrier refresh 2026-11-07 (batch-variant arrival, carrier-sticker priced, census-stamped)",
    ("openrouter", "minimax/minimax-m3:batch"): "openrouter carrier refresh 2026-11-07 (batch-variant arrival, carrier-sticker priced, census-stamped)",
    ("openrouter", "qwen/qwen3.8-27b:batch"): "openrouter carrier refresh 2026-11-07 (batch-variant arrival, carrier-sticker priced, census-stamped)",
    ("openrouter", "thinkingmachines/inkling-small:batch"): "openrouter carrier refresh 2026-11-07 (batch-variant arrival, carrier-sticker priced, census-stamped)",
    # 2026-11-10 tick (model-registry-data-quality cron): 14 dated arrivals —
    # 6 clinepass API sync lanes, 5 models.dev catalog lanes, 1 og-2 mirror
    # filing, 2 openrouter importer :batch mirrors. All census-stamped.
    ("clinepass", "claude-fable-5.2"): "clinepass API sync 2026-11-10 — carrier arrival (sticker priced, census-stamped)",
    ("clinepass", "claude-fable-5.2:batch"): "clinepass API sync 2026-11-10 — carrier :batch arrival (PAYG-outside-plan, disabled by sync writer, census-stamped)",
    ("clinepass", "inkling-2-small:free"): "clinepass API sync 2026-11-10 — carrier :free arrival (discount row, window-cost-pending TR-070, census-stamped)",
    ("clinepass", "muse-ember"): "clinepass API sync 2026-11-10 — carrier arrival (sticker priced, census-stamped)",
    ("clinepass", "nex-n2.6"): "clinepass API sync 2026-11-10 — carrier arrival (sticker priced, census-stamped)",
    ("clinepass", "qwen3.8-max-0902:batch"): "clinepass API sync 2026-11-10 — carrier :batch arrival (PAYG-outside-plan, disabled by sync writer, census-stamped)",
    ("opencode-go", "longcat-2.5-free"): "models.dev sync 2026-11-10 — new catalog lane (sub-bucket blended est, census-stamped)",
    ("opencode-go-2", "longcat-2.5-free"): "mirror row filed 2026-11-10 from the opencode-go lane-1 twin (sub-bucket blended est, census-stamped)",
    ("openrouter", "anthropic/claude-fable-5.2"): "models.dev sync 2026-11-10 — new catalog lane, sticker-priced 8.0 (normalized:payg-sticker)",
    ("openrouter", "anthropic/claude-fable-5.2:batch"): "openrouter carrier refresh 2026-11-10 (batch-variant mirror, importer row, census-stamped)",
    ("openrouter", "meta/muse-ember"): "models.dev sync 2026-11-10 — new catalog lane, sticker-priced 0.1 (normalized:payg-sticker)",
    ("openrouter", "nex-agi/nex-n2.6"): "models.dev sync 2026-11-10 — new catalog lane, sticker-priced 0.12 (normalized:payg-sticker)",
    ("openrouter", "qwen/qwen3.8-max-0902:batch"): "openrouter carrier refresh 2026-11-10 (batch-variant mirror, importer row, census-stamped)",
    ("openrouter", "thinkingmachines/inkling-2-small:free"): "models.dev sync 2026-11-10 — new catalog :free lane (window-cost-pending TR-070, census-stamped)",
    # 2026-11-12 tick (model-registry-data-quality cron): carrier-arrival wave
    ("clinepass", "ernie-5.5-flash-preview:free"): "sync 2026-11-12 — :free teaser arrival, TR-362 disable + rule-A exception note (zero headroom cycle)",
    ("clinepass", "ernie-light-dt-1.0-intl"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("clinepass", "gemini-4-carbon"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("clinepass", "gemini-4-carbon:batch"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("clinepass", "kimi-k3.1-pro:batch"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("clinepass", "midm-k-3.0-pro"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("clinepass", "motif-3"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("commandcode", "claude-fable-5-2"): "carrier refresh 2026-11-12 — HELD lane filed at twin-corroborated sticker, TR-362 disable (unmeasured)",
    ("commandcode", "google/gemini-4-carbon"): "carrier refresh 2026-11-12 — HELD lane filed at twin-corroborated sticker, TR-362 disable (unmeasured)",
    ("commandcode", "meta/muse-ember"): "carrier refresh 2026-11-12 — HELD lane filed at twin-corroborated sticker, TR-362 disable (unmeasured)",
    ("morph", "auto"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-dsv4flash"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-glm52-744b"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-glm53-744b"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-glm53flash"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-kimik3"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-kimik3-fast"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-v3-fast"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("morph", "morph-v3-large"): "models.dev sync 2026-11-12 — catalog arrival, manual sticker fill (input sticker; no plan_terms by 11-05 Ultra onboard design), TR-362 disable (unmeasured)",
    ("openrouter", "baidu/ernie-5.5-flash-preview:free"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "baidu/ernie-light-dt-1.0-intl"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "google/gemini-4-carbon"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "google/gemini-4-carbon:batch"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "kt/midm-k-3.0-pro"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "moonshotai/kimi-k3.1-pro:batch"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "motif-technologies/motif-3"): "models.dev sync 2026-11-12 — priced arrival, TR-362 usability ratchet disable (unmeasured)",
    ("clinepass", "gemini-4-hydrogen"): "models.dev+clinepass sync 2026-11-13 — priced arrival, plan-sweep disable (PAYG outside flat plan)",
    ("clinepass", "gemini-4-hydrogen:batch"): "models.dev+clinepass sync 2026-11-13 — priced arrival, plan-sweep disable (PAYG outside flat plan)",
    ("clinepass", "inkling-2-small"): "clinepass sync 2026-11-13 — priced arrival, plan-sweep disable (PAYG outside flat plan)",
    ("clinepass", "particle-1:free"): "clinepass sync 2026-11-13 — :free teaser arrival, probe battery 2026-11-13 200 pong, re-disabled on TR-369 zero headroom",
    ("openrouter", "google/gemini-4-hydrogen"): "models.dev sync 2026-11-13 — priced arrival, probe battery 2026-11-13 200 pong, re-disabled on TR-369 zero headroom",
    ("openrouter", "google/gemini-4-hydrogen:batch"): "models.dev sync 2026-11-13 — priced :batch mirror, TR-362 usability ratchet disable (unmeasured)",
    ("openrouter", "particle-ai/particle-1:free"): "models.dev sync 2026-11-13 — :free teaser arrival, probe battery 2026-11-13 200 pong, re-disabled on TR-369 zero headroom",
    ("openrouter", "thinkingmachines/inkling-2-small"): "models.dev sync 2026-11-13 — priced arrival, probe battery 2026-11-13 200 pong, re-disabled on TR-369 zero headroom",
    # 2026-11-15 tick: 14 arrivals — 12 models.dev wave (9 neuralwatt incl. 6 nw-* TR-362-disabled no-measured-base;
    # 2 synthetic hf: alias-tier'd; ollama-cloud inkling-2-small unpriced bucket-plan) + 2 clinepass ephemeral
    # nightly SKUs (sync auto-disabled, PAYG-outside-plan sweep). All arrival-day gated (lesson arrival-day-tier-or-disable-executed).
    ("neuralwatt", "deepseek-v4.1-flash-speed"): "models.dev sync 2026-11-15 — -speed serving variant, sticker 0.15==base, alias-tier'd",
    ("neuralwatt", "kimi-k3.1-pro"): "models.dev sync 2026-11-15 — exact-name match to measured family, sticker-priced",
    ("neuralwatt", "kimi-k3.1-pro-flex"): "models.dev sync 2026-11-15 — flex variant 0.65x base, alias-tier'd",
    ("neuralwatt", "nw-flash"): "models.dev sync 2026-11-15 — proprietary bundle name, no measured base, TR-362-disabled",
    ("neuralwatt", "nw-flash-flex"): "models.dev sync 2026-11-15 — no measured base, TR-362-disabled",
    ("neuralwatt", "nw-large"): "models.dev sync 2026-11-15 — no measured base, TR-362-disabled",
    ("neuralwatt", "nw-large-flex"): "models.dev sync 2026-11-15 — no measured base, TR-362-disabled",
    ("neuralwatt", "nw-small"): "models.dev sync 2026-11-15 — no measured base, TR-362-disabled",
    ("neuralwatt", "nw-small-flex"): "models.dev sync 2026-11-15 — no measured base, TR-362-disabled",
    ("ollama-cloud", "inkling-2-small"): "models.dev sync 2026-11-15 — bucket-plan unpriced (model_note), held out of chains",
    ("synthetic", "hf:Qwen/Qwen3.8-27B"): "models.dev sync 2026-11-15 — hf: explicit id, alias-tier'd to qwen3.8-27b",
    ("synthetic", "hf:moonshotai/Kimi-K3.1-Pro"): "models.dev sync 2026-11-15 — hf: explicit id, alias-tier'd to kimi-k3.1-pro",
    ("clinepass", "cline-astra-opus10-20261114-azure-r1"): "clinepass API sync 2026-11-15 — ephemeral nightly SKU, plan-sweep disabled",
    ("clinepass", "cline-fable52-opus10-20261114-vertex-global-r1"): "clinepass API sync 2026-11-15 — ephemeral nightly SKU, plan-sweep disabled",
    # 2026-11-17 tick (model-registry-data-quality cron): models.dev sync wave
    # (both new generations shipped ~11-16) + clinepass carrier SKUs
    ("opencode-go", "hy4-flash-free"): "models.dev sync 2026-11-17 — free serving variant of hy4-flash, TR-362-disabled (measured below every band floor)",
    ("opencode-go", "qwen4-max"): "models.dev sync 2026-11-17 — live, tier'd via Alibaba launch-chart bench rows (terminal -4 / long_horizon -3 / code_gen -5)",
    ("openrouter", "qwen/qwen4-max"): "models.dev sync 2026-11-17 — vendor-org mirror, aliased to qwen4-max base, live",
    ("openrouter", "tencent/hy4-flash"): "models.dev sync 2026-11-17 — vendor-org mirror of hy4-flash, TR-362-disabled (measured below every band floor)",
    ("clinepass", "qwen4-max"): "clinepass API sync 2026-11-17 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "hy4-flash"): "clinepass API sync 2026-11-17 — carrier SKU, plan-sweep disabled on arrival",
    # 2026-11-20 tick (model-registry-data-quality): 33 arrivals — today's clinepass
    # sync + models.dev openrouter gemini-4-neon, the ORPHANED uncommitted 11-18
    # gpt-6.2 wave (rows+aliases+stamps sat uncommitted in the worktree; completed
    # and landed with canonical stamps this tick), and this tick's arrivals.
    ("clinepass", "cline-sol62-blog47-20261117-openai-r1"): "clinepass API sync 2026-11-20 — odd catalog leaf, plan-sweep disabled on arrival (price NULL, no sticker source)",
    ("clinepass", "gemini-4-neon"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gemini-4-neon:batch"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-astra"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-astra-pro"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-astra-pro:batch"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-astra:batch"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-sol"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-sol-pro"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-sol-pro:batch"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "gpt-6.2-sol:batch"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival",
    ("clinepass", "pixtral-large-2502"): "clinepass API sync 2026-11-20 — carrier SKU, plan-sweep disabled on arrival (openrouter twin catalog-removed + overlay-pinned the same tick)",
    ("commandcode", "Qwen/Qwen4-Max"): "filed 2026-11-20 — Alibaba official 1.50/4.50 (commandcode catalog+models.dev listing absent), aliased to qwen4-max base (sticker ratio 1.0x), live",
    ("commandcode", "google/gemini-4-neon"): "filed 2026-11-20 — models.dev google sticker 3/15, live + tier'd via DeepMind launch-table bench rows (kingy/DataCamp corroborate)",
    ("commandcode", "gpt-6.2-astra"): "filed 2026-11-20 — official 8/40 input-sticker, live, inherits measured gpt-6.2-astra alias family",
    ("commandcode", "gpt-6.2-sol"): "filed 2026-11-20 — official 2/10 input-sticker, live, inherits measured gpt-6.2-sol alias family",
    ("commandcode", "tencent/hy4"): "filed 2026-11-20 — canonical tencent rate 0.834/2.501 (5 models.dev resellers agree), live, exact-name match to measured tencent/hy4",
    ("commandcode", "tencent/hy4-flash"): "filed 2026-11-20 — TR-362-disabled on arrival: measured-below-floor family (TB4 19.2 / ProgramBench 16.0 vs code_gen -5 floor 0.2116); price kept for audit",
    ("openai-codex", "gpt-6.2-astra"): "orphaned 11-18 seat work (models.dev openai->openai-codex alias catalog), completed + landed 2026-11-20 with canonical stamps; live via launch-documented 0.8x alias",
    ("openai-codex", "gpt-6.2-sol"): "orphaned 11-18 seat work, completed + landed 2026-11-20 with canonical stamps; live via 1.0x alias to measured gpt-6.1-sol",
    ("opencode-go-2", "hy4-flash-free"): "filed 2026-11-20 — TR-362-disabled on arrival: measured-below-floor family + :free (blank-default -1 would clear lenient bars); price kept for audit",
    ("opencode-go-2", "qwen4-max"): "filed 2026-11-20 — mirror-seat lane at the models.dev opencode-go sticker 1.5/4.5 (engine sub-bucket blended est 1.62), live + tier'd via the qwen4-max launch-chart rows",
    ("openrouter", "google/gemini-4-neon"): "models.dev sync 2026-11-20 — new 1M-ctx generation, sticker 3/15, live + tier'd via DeepMind launch-table bench rows",
    ("openrouter", "google/gemini-4-neon:batch"): "models.dev sync 2026-11-20 — 50% batch transport variant, :batch alias for the lane-level account only (spawn excludes batch lanes)",
    ("openrouter", "mistralai/pixtral-large-2502"): "2026-11-20 — resurrected from uncommitted sync state merged across a 22-commit ff-pull (absent from every committed tree); re-removed + lifecycle-overlay-pinned archive:true the same tick",
    ("openrouter", "openai/gpt-6.2-astra"): "orphaned 11-18 seat work, completed + landed 2026-11-20 (aliases + canonical stamps); live, launch-documented 0.8x",
    ("openrouter", "openai/gpt-6.2-astra-pro"): "orphaned 11-18 seat work, completed + landed 2026-11-20; pro == astra weights + priority",
    ("openrouter", "openai/gpt-6.2-astra-pro:batch"): "orphaned 11-18 seat work, completed + landed 2026-11-20; :batch transport variant",
    ("openrouter", "openai/gpt-6.2-astra:batch"): "orphaned 11-18 seat work, completed + landed 2026-11-20; :batch transport variant",
    ("openrouter", "openai/gpt-6.2-sol"): "orphaned 11-18 seat work, completed + landed 2026-11-20; live via 1.0x alias to measured gpt-6.1-sol + FrontierCode bench row",
    ("openrouter", "openai/gpt-6.2-sol-pro"): "orphaned 11-18 seat work, completed + landed 2026-11-20; pro inherits the measured sol base",
    ("openrouter", "openai/gpt-6.2-sol-pro:batch"): "orphaned 11-18 seat work, completed + landed 2026-11-20; :batch transport variant",
    ("openrouter", "openai/gpt-6.2-sol:batch"): "orphaned 11-18 seat work, completed + landed 2026-11-20; :batch transport variant",
    # 2026-11-21 tick (model-router daily): 4 catalog arrivals, all arrival-day gated
    ("clinepass", "daisyrose-27b"): "clinepass API sync 2026-11-21 — carrier arrival, priced at the docs reference (engine), twin of the radixark SKU",
    ("clinepass", "inkling-2-mini"): "clinepass API sync 2026-11-21 — carrier arrival of the inkling-2 generation, priced at the docs reference (engine)",
    ("openrouter", "radixark/daisyrose-27b"): "models.dev sync 2026-11-21 — new catalog lane, sticker-priced 0.15 (normalized:payg-sticker); TR-362-disabled on arrival (no measured base, blank -1 would clear lenient bars)",
    ("openrouter", "thinkingmachines/inkling-2-mini"): "models.dev sync 2026-11-21 — new-generation catalog lane, sticker-priced 0.10 (normalized:payg-sticker); TR-362-disabled on arrival (inkling/inkling-small are prior-gen; cross-gen alias would be a guess)",
    # TR-246 (2026-11-20 import, landed 2026-11-22 after rebase onto main): the
    # commandcode twin of the gpt-6.1-sol import. Named here per this test's
    # contract — a new lane is allowed only when the addition ledger names it.
    ("commandcode-2", "gpt-6.1-sol"): "TR-246 2026-11-20 — gpt-6.1-sol on the commandcode-2 carrier (keyless catalog probe HTTP 200, ctx 1,050,000, catalog price null = PAYG pass-through); sticker 2.0/10.0 from models.dev provenance, mirroring the commandcode twin (TR-217)",
    # 2026-11-23 arrivals sweep (cron data import; completed as b5d444ba + the
    # b9960a7b half-commit): 12 carrier/catalog arrivals, all stamped
    # (no-sample-yet perf + unknown-by-design capability) in null_reasons.jsonl.
    ("ollama-cloud", "hy4"): "2026-11-23 arrivals sweep — ollama-cloud carrier arrival, models.dev sticker 0.834/2.501 (normalized_price null: not-published-by-provider), ctx 1,048,576, vision+thinking, live census stamp",
    ("opencode-go", "longcat-2.5"): "2026-11-23 arrivals sweep — models.dev catalog arrival on the opencode-go usage-bucket plan, sub-bucket blended est 0.336; TR-362-disabled at arrival (no measured base for the longcat-2.5 generation, serving unverified)",
    ("xkiro", "google/gemini-4-argon"): "2026-11-23 arrivals sweep — gemini-4 generation mirror on the xkiro carrier catalog (plan-covered lane)",
    ("xkiro", "google/gemini-4-carbon"): "2026-11-23 arrivals sweep — gemini-4 generation mirror on the xkiro carrier catalog (plan-covered lane)",
    ("xkiro", "google/gemini-4-hydrogen"): "2026-11-23 arrivals sweep — gemini-4 generation mirror on the xkiro carrier catalog (plan-covered lane)",
    ("xkiro", "openai/gpt-6.2-astra"): "2026-11-23 arrivals sweep — gpt-6.2 generation mirror on the xkiro carrier catalog (plan-covered lane)",
    ("xkiro", "openai/gpt-6.2-sol"): "2026-11-23 arrivals sweep — gpt-6.2 generation mirror on the xkiro carrier catalog (plan-covered lane)",
    ("xkiro-2", "google/gemini-4-argon"): "2026-11-23 arrivals sweep — gemini-4 generation mirror on the xkiro-2 (2nd account) carrier catalog (plan-covered lane)",
    ("xkiro-2", "google/gemini-4-carbon"): "2026-11-23 arrivals sweep — gemini-4 generation mirror on the xkiro-2 (2nd account) carrier catalog (plan-covered lane)",
    ("xkiro-2", "google/gemini-4-hydrogen"): "2026-11-23 arrivals sweep — gemini-4 generation mirror on the xkiro-2 (2nd account) carrier catalog (plan-covered lane)",
    ("xkiro-2", "openai/gpt-6.2-astra"): "2026-11-23 arrivals sweep — gpt-6.2 generation mirror on the xkiro-2 (2nd account) carrier catalog (plan-covered lane)",
    ("xkiro-2", "openai/gpt-6.2-sol"): "2026-11-23 arrivals sweep — gpt-6.2 generation mirror on the xkiro-2 (2nd account) carrier catalog (plan-covered lane)",
    (('clinepass', 'deepseek-r1t2-chimera')): '2026-11-29 arrivals — clinepass API sync arrival, non-included SKU, TR-362-disabled at arrival',
    (('clinepass', 'ling-3.2-flash')): '2026-11-29 arrivals — clinepass API sync arrival, non-included SKU, TR-362-disabled at arrival (disabled, never free)',
    (('clinepass', 'lingsante-3.1-air-vl')): '2026-11-29 arrivals — clinepass API sync arrival, non-included SKU, TR-362-disabled at arrival',
    (('fireworks-ai', 'accounts/fireworks/models/inkling-2-mini')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced, TR-362-disabled (new-gen, measured predecessor inkling)',
    (('fireworks-ai', 'accounts/fireworks/models/inkling-2-small')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced, TR-362-disabled (new-gen, measured predecessor inkling)',
    (('fireworks-ai', 'accounts/fireworks/routers/glm-5p3-flash-flex')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced 0.075, alias -> glm-5.3-flash (flex tier), perf filled from family',
    (('fireworks-ai', 'accounts/fireworks/routers/glm-5p3-flex')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced 0.70, alias -> glm-5.3 (flex tier), perf filled from family',
    (('fireworks-ai', 'accounts/fireworks/routers/kimi-k3p1-pro-ultrafast')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced 5.0, alias -> kimi-k3.1-pro (ultrafast tier), perf filled from battery',
    (('openai-codex', 'gpt-6-astra-healthcare')): "2026-11-29 arrivals — models.dev 'openai' catalog import, zdr healthcare vertical, disabled (codex seat serves codex-family only)",
    (('openai-codex', 'gpt-6.1-sol-healthcare')): "2026-11-29 arrivals — models.dev 'openai' catalog import, zdr healthcare vertical, disabled (codex seat serves codex-family only)",
    (('openai-codex', 'gpt-6.2-astra-healthcare')): "2026-11-29 arrivals — models.dev 'openai' catalog import, zdr healthcare vertical, disabled (codex seat serves codex-family only)",
    (('openai-codex', 'gpt-6.2-sol-healthcare')): "2026-11-29 arrivals — models.dev 'openai' catalog import, zdr healthcare vertical, disabled (codex seat serves codex-family only)",
    (('openrouter', 'inclusionai/ling-3.2-flash')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced, TR-362-disabled (no measured ling base)',
    (('openrouter', 'inclusionai/lingsante-3.1-air-vl')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced, TR-362-disabled (no measured sante base)',
    (('openrouter', 'tngtech/deepseek-r1t2-chimera')): '2026-11-29 arrivals — models.dev sync catalog arrival, sticker-priced, TR-362-disabled (no measured base for the chimera merge)',
    (('xkiro', 'anthropic/claude-fable-5-2')): '2026-11-29 arrivals — xkiro preset arrival, plan-priced, disabled (Anthropic official-tools wall, probe 403)',
    (('xkiro', 'qwen/qwen3.8-max-preview:free')): '2026-11-29 arrivals — xkiro preset arrival, $0, TR-362-disabled (new-gen preview, live probe 200)',
    (('xkiro', 'z-ai/glm-5.3-flashx')): '2026-11-29 arrivals — xkiro preset arrival, plan-priced, live probe 200, exact-name tier inheritance (z-ai/glm-5.3-flashx battery)',
    (('xkiro', 'z-ai/glm-5.3-flashx-legal')): '2026-11-29 arrivals — xkiro preset arrival, plan-priced, live probe 200, alias -> glm-5.3-flashx (key repaired to bare model string)',
    (('xkiro', 'z-ai/glm-5.4')): '2026-11-29 arrivals — xkiro preset arrival, plan-priced, TR-362-disabled (new generation, live probe 200)',
    (('xkiro-2', 'anthropic/claude-fable-5-2')): '2026-11-29 arrivals — xkiro-2 preset arrival, plan-priced, disabled (Anthropic official-tools wall)',
    (('xkiro-2', 'qwen/qwen3.8-max-preview:free')): '2026-11-29 arrivals — xkiro-2 preset arrival, $0, TR-362-disabled (new-gen preview)',
    (('xkiro-2', 'z-ai/glm-5.3-flashx')): '2026-11-29 arrivals — xkiro-2 preset arrival, plan-priced, exact-name tier inheritance',
    (('xkiro-2', 'z-ai/glm-5.3-flashx-legal')): '2026-11-29 arrivals — xkiro-2 preset arrival, plan-priced, alias -> glm-5.3-flashx (key repaired)',
    (('xkiro-2', 'z-ai/glm-5.4')): '2026-11-29 arrivals — xkiro-2 preset arrival, plan-priced, TR-362-disabled (new generation)',
    (('zai-glm', 'glm-4-32b-0414-128k')): '2026-11-29 arrivals — models.dev sync catalog arrival, legacy id not callable on the GLM coding plan, disabled',


    (("clinepass", "gemini-carbon-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("clinepass", "gemini-hydrogen-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("clinepass", "gemini-neon-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("clinepass", "kimi-pro-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("clinepass", "ling-3.2-air")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("clinepass", "step-5")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("opencode-go", "hy4-flash")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("opencode-go", "step-5")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("openrouter", "inclusionai/ling-3.2-air")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("openrouter", "stepfun/step-5")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("openrouter", "~google/gemini-carbon-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("openrouter", "~google/gemini-hydrogen-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("openrouter", "~google/gemini-neon-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("openrouter", "~moonshotai/kimi-pro-latest")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("stepfun", "step-5")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro", "inclusionai/ling-3.1-flash")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro", "inclusionai/ling-3.1-flash-1019")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro", "meta/muse-spark-1.2")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro", "meta/muse-spark-1.3")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro", "meta/muse-spark-1.3-contributor")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro", "meta/muse-spark-open")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro", "tencent/hy4")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro-2", "inclusionai/ling-3.1-flash")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro-2", "inclusionai/ling-3.1-flash-1019")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro-2", "meta/muse-spark-1.2")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro-2", "meta/muse-spark-1.3")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro-2", "meta/muse-spark-1.3-contributor")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro-2", "meta/muse-spark-open")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    (("xkiro-2", "tencent/hy4")): "2026-12-01 arrivals — models.dev sync 2026-12-01 catalog arrivals (9 sync lanes incl. step-5/hy4-flash/-latest trio/kimi-pro-latest + 6 clinepass sync lanes); arrival-day gated same tick (TR-362-disable / alias / stamp)",
    # 2026-12-02 tick (model-router-refresh cron): 9 arrivals — 6 models.dev sync
    # (glm-5.4 generation x2, ergo-1.0 x2, toolcall:free, beam-contributor) +
    # 3 clinepass API sync (ergo-1.0/toolcall:free/glm-5.4). All arrival-day
    # gated same tick (lesson arrival-day-tier-or-disable): manual fills priced
    # zai-glm glm-5.4 (5.3 multiplier parity per launch reports) + morph-ergo
    # (input-sticker manual-fill law); the rest TR-362-disabled (new-gen
    # glm-5.4, no measured base for ergo/beam/toolcall).
    (("clinepass", "ergo-1.0")): "2026-12-02 arrivals — clinepass API sync arrival, plan-sweep disabled on arrival (PAYG outside flat plan)",
    (("clinepass", "toolcall:free")): "2026-12-02 arrivals — clinepass API sync arrival (:free discount row), TR-362-disabled (meta-router task endpoint, no measured base; discount kept for audit)",
    (("clinepass", "glm-5.4")): "2026-12-02 arrivals — clinepass API sync arrival, plan-sweep disabled on arrival (PAYG outside flat plan)",
    (("morph", "morph-ergo")): "2026-12-02 arrivals — models.dev sync catalog arrival, manual sticker fill 1.0 (input-sticker law; per-token morph lane), TR-362-disabled (no measured base for ergo-1.0)",
    (("opencode-go", "beam-contributor")): "2026-12-02 arrivals — models.dev sync catalog arrival, empty-sticker blended-est 0.0 kept for audit, TR-362-disabled (contributor variant, no measured base, alias uncorroborable without a sticker)",
    (("openrouter", "amazon/ergo-1.0")): "2026-12-02 arrivals — models.dev sync catalog arrival, sticker-priced 1.0, TR-362-disabled (no measured base for ergo-1.0)",
    (("openrouter", "scaledown/toolcall:free")): "2026-12-02 arrivals — models.dev sync catalog arrival (:free 0/0 sticker), TR-362-disabled (task endpoint, no measured base)",
    (("openrouter", "z-ai/glm-5.4")): "2026-12-02 arrivals — models.dev sync catalog arrival, sticker 1.4/4.4 == official launch pricing, TR-362-disabled (NEW generation; cross-gen alias forbidden 2026-11-23 law)",
    (("zai-glm", "glm-5.4")): "2026-12-02 arrivals — models.dev sync catalog arrival, manual points formula 0.207 (glm-5.3 multiplier 6.9 x $0.03; launch at 5.3 prices, on every Coding Plan tier per z.ai/subscribe), TR-362-disabled (new generation unmeasured)",
    # 2026-12-07 wave (model-router-refresh cron): baidu ERNIE-5.5-flash preview
    # arrived on two carriers the same morning. clinepass lane plan-sweep
    # disabled on arrival (PAYG outside the flat plan); openrouter lane
    # TR-362-disabled same tick (live+priced with no measured base on any
    # carrier — no alias base exists).
    (("openrouter", "baidu/ernie-5.5-flash-preview")): "2026-12-07 arrivals — models.dev sync catalog arrival, public-price fill 0.28, TR-362-disabled same tick (no measured base anywhere; re-enable on first measured row)",
    (("clinepass", "ernie-5.5-flash-preview")): "2026-12-07 arrivals — clinepass API sync carrier arrival, PAYG outside clinepass flat plan (not in included_models), plan-sweep disabled",
    (("commandcode", "amazon/ergo-1.0")): "2026-12-08 arrivals — carrier refresh filing of the 12-07 preset stickers, arrival-day TR-362-disabled same tick (no measured base anywhere)",
    (("commandcode", "minimax/minimax-m4")): "2026-12-08 arrivals — carrier refresh filing of the 12-07 preset stickers, arrival-day TR-362-disabled same tick (new gen, measured predecessor minimax-m3)",
    (("commandcode", "stepfun/Step-5")): "2026-12-08 arrivals — carrier refresh filing of the 12-07 preset stickers, arrival-day TR-362-disabled same tick (new gen, measured predecessor step-3.7-flash)",
    (("commandcode", "subquadratic/subq-savant-1.4")): "2026-12-08 arrivals — carrier refresh filing of the 12-07 preset stickers, arrival-day TR-362-disabled same tick (no measured base anywhere)",
    (("commandcode", "thinkingmachines/inkling-2-mini")): "2026-12-08 arrivals — carrier refresh filing of the 12-07 preset stickers, arrival-day TR-362-disabled same tick (no measured base anywhere)",
    (("commandcode", "thinkingmachines/inkling-2-small")): "2026-12-08 arrivals — carrier refresh filing of the 12-07 preset stickers, arrival-day TR-362-disabled same tick (no measured base anywhere)",
    (("commandcode", "zai-org/GLM-5.4")): "2026-12-08 arrivals — carrier refresh filing of the 12-07 preset stickers, arrival-day TR-362-disabled same tick (new gen, measured predecessors glm-5.3/glm-5.2)",
    (("opencode-go-2", "glm-5.4")): "2026-12-08 arrivals — carrier refresh filing, arrival-day TR-362-disabled same tick (new gen, measured predecessors glm-5.3/glm-5.2)",
    (("opencode-go-2", "hy4-flash")): "2026-12-08 arrivals — carrier refresh filing, arrival-day TR-362-disabled same tick (measured-below-floor: TB4 19.2 / ProgramBench 16.0, 11-17 precedent)",
    (("opencode-go-2", "longcat-2.5")): "2026-12-08 arrivals — carrier refresh filing, arrival-day TR-362-disabled same tick (new gen, twin of the 11-23 opencode-go disable b5d444ba)",
    (("opencode-go-2", "minimax-m4")): "2026-12-08 arrivals — carrier refresh filing, arrival-day TR-362-disabled same tick (new gen, measured predecessor minimax-m3)",
    (("opencode-go-2", "step-5")): "2026-12-08 arrivals — carrier refresh filing, arrival-day TR-362-disabled same tick (new gen, measured predecessor step-3.7-flash)",
    (("openrouter", "google/gemini-3.1-flash-lite-image:batch")): "2026-12-08 arrivals — models.dev sticker fill, image-output lane TR-362-disabled same tick (no chat-chain use, embedding-class precedent)",
    (("openrouter", "google/gemini-nano-banana-2.1:batch")): "2026-12-08 arrivals — models.dev sticker fill, image-generation lane TR-362-disabled same tick (no chat-chain use, embedding-class precedent)",
    (("openrouter", "google/gemma-4-26b-a4b-it:tee")): "2026-12-08 arrivals — models.dev sync :tee TEE-rail arrival TR-362-disabled same tick (base gemma-4-26b-a4b-it unmeasured; alias+re-enable on measurement)",
    (("openrouter", "qwen/qwen4-35b-a3b:tee")): "2026-12-08 arrivals — models.dev sync :tee TEE-rail arrival TR-362-disabled same tick (new gen, no measured base; alias+re-enable on measurement)",
    (("openrouter", "thinkingmachines/inkling-2-mini:tee")): "2026-12-08 arrivals — models.dev sync :tee TEE-rail arrival TR-362-disabled same tick (base inkling-2-mini unmeasured; alias+re-enable on measurement)",
    (("openrouter", "z-ai/glm-5.1:tee")): "2026-12-08 arrivals — models.dev sync :tee TEE-rail arrival TR-362-disabled same tick (legacy glm-5.1 unmeasured; alias+re-enable on measurement)",
    (("openrouter", "z-ai/glm-5.2:tee")): "2026-12-08 arrivals — models.dev sync :tee TEE-rail arrival, ALIAS -> glm-5.2 (sticker-corroborated 0.55 vs 0.6496 base, same weights) per the 12-06 TEE-rail precedent; measured base carries the tiers",
}


def test_only_the_five_twin_lines_were_removed_and_survivors_edited():
    """The dedupe touched ONLY the 5 fold sites — and later, ONLY the lanes
    named in POST_DEDUPE_ADDITIONS may have been appended: every pre-dedupe
    line of the file is lane-identical (same provider/model) to the pre-dedupe
    commit (1fcd9aa), the 5 twin lines are gone, and exactly the 5 survivor
    lines differ (union + note).

    2026-09-29: two post-dedupe evolutions broke the original byte-pin
    (date-rot, TR-135 class): (a) TR-199 ported dated `lifecycle_source`s onto
    post-dedupe rows (values legitimately evolve), and (b) the seed's
    tail-sync stamps schema columns (`note`, null) onto every rewritten row,
    which AC3's roundtrip test below REQUIRES to survive. A frozen-value pin
    against a historical snapshot can therefore not hold. What stays pinned:
    the line count (exactly the 5 twins removed), the lane SEQUENCE (every
    position keeps its provider/model — no accidental line replacement), and
    exactly the 5 survivor lines differing. Substance is pinned by the
    uniqueness test above and the per-pair union/provenance test below.

    2026-09-29 (TR-217, same day): the registry legitimately GROWS — the
    models.dev sync imports new lanes as dated rows (anthropic/
    claude-sonnet-5.5, gpt-daybreak-{blue,red}-latest). The sequence pin
    therefore becomes an ordered-subsequence pin: every pre-dedupe lane must
    still appear, in order, minus exactly the 5 twins, and the ONLY lanes
    allowed to be new are the ones named in POST_DEDUPE_ADDITIONS (an
    unexplained addition fails as loud as a lost lane)."""
    pre = subprocess.run(["git", "show", "1fcd9aa:data/tables/models.jsonl"],
                         capture_output=True, text=True, check=True,
                         cwd=REPO).stdout
    pre_lines = pre.splitlines()
    post_lines = open(MODELS, encoding="utf-8").read().splitlines()
    assert len(post_lines) == len(pre_lines) - 5 + len(POST_DEDUPE_ADDITIONS), (
        f"expected exactly 5 twins removed + the {len(POST_DEDUPE_ADDITIONS)} "
        f"pinned additions, {len(pre_lines)} -> {len(post_lines)}")
    survivors_edited = []
    pi = 0  # pre-file cursor (0-based)
    additions_seen = []
    for post in post_lines:
        post_row = json.loads(post)
        post_key = (post_row.get("provider"), post_row.get("model"))
        while (pi + 1) in TWIN_LINES:  # deleted twin lines consume no post line
            pi += 1
        if pi < len(pre_lines):
            pre_row = json.loads(pre_lines[pi])
            pre_key = (pre_row.get("provider"), pre_row.get("model"))
            if pre_key != post_key:
                # not the next pre lane: an APPEND (imported lane). Allow only
                # the pinned additions, at any position (the seed tail-sync
                # rewrites in key order, so imports can land mid-file).
                assert post_key in POST_DEDUPE_ADDITIONS, (
                    f"lane {post_key} is neither the expected next lane "
                    f"({pre_key}) nor a pinned POST_DEDUPE_ADDITIONS entry — "
                    f"unexplained models.jsonl change")
                additions_seen.append(post_key)
                continue
        else:
            # past the pre file's end: pure tail appends must also be pinned
            assert post_key in POST_DEDUPE_ADDITIONS, (
                f"lane {post_key} appended past the pre-dedupe baseline and "
                f"not in POST_DEDUPE_ADDITIONS — unexplained models.jsonl change")
            additions_seen.append(post_key)
            # a tail append consumes NO pre line — without this continue the
            # row falls through to pre_lines[pi] and IndexErrors (latent bug,
            # first exposed by the TR-200 tail append of muse-wonder)
            continue
        if (pi + 1) in SURVIVOR_LINES:
            survivors_edited.append(pi + 1)
        else:
            pre_row = json.loads(pre_lines[pi])
            # 2026-09-29: values legitimately evolve post-dedupe (TR-199
            # lifecycle ports, schema stamping on seed rewrite) — pin the
            # lane IDENTITY at every position instead of frozen values.
            assert (pre_row.get("provider"), pre_row.get("model")) == (
                post_row.get("provider"), post_row.get("model")), (
                f"line {pi + 1} must keep its lane identity "
                f"({pre_row.get('provider')}/{pre_row.get('model')} must not "
                f"be replaced): {pre_lines[pi][:100]!r} vs {post[:100]!r}")
        pi += 1
    while (pi + 1) in TWIN_LINES:
        pi += 1
    assert pi == len(pre_lines), "tail lines lost by the dedupe"
    assert sorted(survivors_edited) == SURVIVOR_LINES, (
        f"exactly the 5 survivor lines may differ, got {survivors_edited}")
    assert sorted(additions_seen) == sorted(POST_DEDUPE_ADDITIONS), (
        f"the pinned additions must each appear exactly once: expected "
        f"{sorted(POST_DEDUPE_ADDITIONS)}, saw {additions_seen}")


# ---------------------------------------------------------------------------
# 3. AC3: the seed cannot re-introduce duplicates (persistence across reseed).
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not _HAS_DUCKDB, reason="duckdb not importable")
def test_seed_roundtrip_keeps_the_committed_data_deduped(tmp_path):
    """Committed (deduped) data -> seed -> data/tables STILL unique, and the
    `note` provenance survives the registry round-trip (the tail-sync rewrites
    data/tables from the registry — the note column must ride along)."""
    reg = str(tmp_path / "registry.json")
    data = str(tmp_path / "data")
    shutil.copytree(DATA_DIR, data)
    p = _run_seed(reg, data, str(tmp_path / "ns"))
    assert p.returncode == 0, p.stderr[-2000:]
    out = os.path.join(data, "models.jsonl")
    dups = _dup_pairs(out)
    assert not dups, f"seed re-introduced duplicate pairs: {dups}"
    survivors = {(r.get("provider"), r.get("model")): r for _, r in _rows(out)}
    for provider, model, twin_line, _ in TR168_PAIRS:
        note = (survivors[(provider, model)].get("note") or "")
        assert f"twin row {twin_line}" in note, (
            f"{provider}/{model}: note provenance lost across the seed "
            f"round-trip, got {note!r}")


# ---------------------------------------------------------------------------
# 4. AC3: a file that ARRIVES with duplicates is deduped at seed LOAD time —
#    the registry and the data/tables tail-sync inherit the unique table
#    (one chokepoint; measured pre-fix: both surfaces kept the dups).
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not _HAS_DUCKDB, reason="duckdb not importable")
def test_seed_dedupes_a_file_that_arrives_with_duplicates(tmp_path):
    data = tmp_path / "data"
    shutil.copytree(DATA_DIR, data)
    models_path = data / "models.jsonl"
    base_rows = [json.loads(l) for l in open(models_path, encoding="utf-8")
                 if l.strip()]
    base = dict(base_rows[0])
    assert not base.get("public_cache_read_per_m"), (
        "fixture premise: row 1 must not carry a cache-read price")
    assert (base.get("valid_from") or "") < "2029-12-31"
    key = (base["provider"], base["model"])
    # a twin of row 1 with two non-empty fields the base lacks: a price field
    # and a NEWER valid_from. The base row wins on evidence count; the twin's
    # two fields must carry into the survivor, and the survivor must record
    # the dedupe.
    twin = {"provider": key[0], "model": key[1],
            "public_cache_read_per_m": 0.5,
            "valid_from": "2029-12-31"}
    # and a byte-identical twin pair (the qwen3.6-27b shape): folds to one row
    twin2 = dict(base_rows[1])
    with open(models_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(twin, ensure_ascii=False) + "\n")
        f.write(json.dumps(twin2, ensure_ascii=False) + "\n")

    reg = str(tmp_path / "registry.json")
    p = _run_seed(reg, str(data), str(tmp_path / "ns"))
    assert p.returncode == 0, p.stderr[-2000:]

    out_path = os.path.join(str(data), "models.jsonl")
    dups = _dup_pairs(out_path)
    assert not dups, f"seed left duplicate pairs in data/tables: {list(dups)}"
    out = _rows(out_path)
    hits = [r for _, r in out if (r.get("provider"), r.get("model")) == key]
    assert len(hits) == 1, f"expected the union survivor, got {len(hits)}"
    survivor = hits[0]
    # more evidence wins as the base: the base row's own price is intact…
    assert survivor.get("normalized_price") == base.get("normalized_price")
    # …and the twin's non-empty extras carried in (the union)
    assert survivor.get("public_cache_read_per_m") == 0.5, (
        "union must carry the twin's non-empty fields the base lacks")
    assert survivor.get("valid_from") == "2029-12-31", (
        "valid_from must take the max (the newest admission date)")
    assert "twin row" in (survivor.get("note") or ""), (
        f"survivor must record the dedupe in `note`, got {survivor.get('note')!r}")
    # the registry (the other write surface) inherited the unique table too
    doc = json.load(open(reg))
    reg_hits = [r for r in (doc.get("tables") or {}).get("models") or []
                if (r.get("provider"), r.get("model")) == key]
    assert len(reg_hits) == 1, "registry kept the duplicate pair"
    assert reg_hits[0].get("public_cache_read_per_m") == 0.5, \
        "registry did not inherit the union row"
    assert "twin row" in (reg_hits[0].get("note") or "")
    # the byte-identical pair folded to one row, provenance naming the twin
    key2 = (base_rows[1].get("provider"), base_rows[1].get("model"))
    hits2 = [r for _, r in out if (r.get("provider"), r.get("model")) == key2]
    assert len(hits2) == 1, "byte-identical twin pair was not folded"
    assert "twin row" in (hits2[0].get("note") or ""), \
        "the fold must name the removed twin line"


# ---------------------------------------------------------------------------
# 5. the disabled-state rule as data: a routable survivor never inherits a
#    tombstone twin's disabled=True (rule 2, exercised through the real seed).
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not _HAS_DUCKDB, reason="duckdb not importable")
def test_seed_union_never_disables_a_routable_survivor(tmp_path):
    data = tmp_path / "data"
    shutil.copytree(DATA_DIR, data)
    models_path = data / "models.jsonl"
    rows = [json.loads(l) for l in open(models_path, encoding="utf-8")
            if l.strip()]
    base = dict(rows[0])
    base.pop("disabled", None)
    base.pop("disabled_reason", None)
    # rewrite the file with the base row ACTIVE, then add its tombstone twin
    rows[0] = base
    twin = {"provider": base["provider"], "model": base["model"],
            "disabled": True, "disabled_reason": "tombstone twin (test)"}
    with open(models_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        f.write(json.dumps(twin, ensure_ascii=False) + "\n")

    reg = str(tmp_path / "registry.json")
    p = _run_seed(reg, str(data), str(tmp_path / "ns"))
    assert p.returncode == 0, p.stderr[-2000:]
    out = _rows(os.path.join(str(data), "models.jsonl"))
    key = (base["provider"], base["model"])
    hits = [r for _, r in out if (r.get("provider"), r.get("model")) == key]
    assert len(hits) == 1, f"expected 1 survivor, got {len(hits)}"
    assert not hits[0].get("disabled"), (
        "the active base row has more evidence than a 2-field tombstone — "
        "carrying the twin's disabled=True would kill the live lane")
    assert hits[0].get("disabled_reason") != "tombstone twin (test)", (
        "the tombstone's reason must not ride onto the live survivor")
