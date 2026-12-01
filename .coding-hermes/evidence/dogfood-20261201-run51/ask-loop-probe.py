#!/usr/bin/env python3
"""Real-use probe for the AUG-SURGERY-1 ask loop.

Run from a clean task-router checkout. Exercises the public module contract:
candidate cache hits + decision invalidation, recall cache warm hits and TTL,
config parsing, and the documented recall_ttl_s setting.
"""
import json
import os
import shutil
import sys
import tempfile
import time

REPO = os.environ.get("ROUTER_ASK_PROBE_REPO") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import router_ask as ra  # noqa: E402

root = tempfile.mkdtemp(prefix="router-ask-real-use-")
rows = []
def emit(name, **fields):
    rows.append(dict(case=name, ok=fields.pop("ok", True), **fields))

try:
    store = ra.AskStore(root=root)
    cache = ra.CandidateCache(root=root)
    calls = {"n": 0}

    def generate(state):
        calls["n"] += 1
        return [{"ask": "what is the smallest next decision?", "corpus": state["corpus_state_hash"][:12]}]

    cold = ra.ask_candidates("chd", "real-use", generate, store=store, cache=cache)
    warm = ra.ask_candidates("chd", "real-use", generate, store=store, cache=cache)
    emit("candidate-cache", cold_cached=cold["cached"], warm_cached=warm["cached"],
         generator_calls=calls["n"], entries=len(cache.entries("chd", "real-use")),
         ok=(calls["n"] == 1 and cold["cached"] is False and warm["cached"] is True))

    old_hash = store.state_hash("chd", "real-use")
    new_hash = store.write_decision("chd", "real-use", {"decision": "accept", "why": "real-use probe"})
    after = ra.ask_candidates("chd", "real-use", generate, store=store, cache=cache)
    emit("decision-invalidation", old_hash=old_hash, new_hash=new_hash,
         hash_moved=(old_hash != new_hash), cached=after["cached"],
         generator_calls=calls["n"], entries=len(cache.entries("chd", "real-use")),
         ok=(old_hash != new_hash and after["cached"] is False and calls["n"] == 2
             and len(cache.entries("chd", "real-use")) == 1))

    recalls = {"n": 0}
    def provider(query, corpus_version):
        recalls["n"] += 1
        return {"hits": [{"text": "a matching past ask"}], "provider": "probe"}

    first = ra.recall("how hard is this?", provider, corpus_version="corpus-v1",
                      cache=ra.RecallCache(root=root, ttl_s=900))
    second = ra.recall("how hard is this?", provider, corpus_version="corpus-v1",
                       cache=ra.RecallCache(root=root, ttl_s=900))
    emit("recall-cache", first_cached=first["cached"], second_cached=second["cached"],
         provider_calls=recalls["n"], first_round_trips=first["embedding_round_trips"],
         second_round_trips=second["embedding_round_trips"],
         ok=(recalls["n"] == 1 and first["cached"] is False and second["cached"] is True
             and second["embedding_round_trips"] == 0))

    bad = os.path.join(root, "bad-config.json")
    with open(bad, "w") as fh:
        fh.write("{not-json")
    bad_cfg = ra.load_config(bad, environ={})
    emit("broken-config", problems=bad_cfg["problems"], generator=bad_cfg["generator"],
         ok=(len(bad_cfg["problems"]) == 1 and "unreadable" in bad_cfg["problems"][0]))

    unknown = os.path.join(root, "unknown-generator.json")
    with open(unknown, "w") as fh:
        json.dump({"generator": "typo"}, fh)
    raised = None
    try:
        ra.select_generator(ra.load_config(unknown, environ={}))
    except ValueError as exc:
        raised = str(exc)
    emit("unknown-generator", raised=raised, ok=(raised is not None and "unknown ask generator" in raised))

    # The documented setting: examples/configuration.md says recall_ttl_s
    # controls the recall-cache TTL. Ask for 1 second and prove whether recall()
    # honors it without an explicit ttl_s argument.
    ttl_cfg = os.path.join(root, "ttl-config.json")
    with open(ttl_cfg, "w") as fh:
        json.dump({"generator": "heuristic", "recall_ttl_s": 1}, fh)
    cfg = ra.load_config(ttl_cfg, environ={})
    os.environ["ROUTER_ASK_CONFIG"] = ttl_cfg
    default_cache = ra.RecallCache(root=os.path.join(root, "ttl"))
    clock = {"now": 1000.0}
    default_cache.clock = lambda: clock["now"]
    default_cache.put("q", "v1", {"hits": ["fresh"]})
    clock["now"] = 1030.0
    served = default_cache.get("q", "v1")
    emit("config-recall-ttl", configured_ttl_s=cfg["recall_ttl_s"],
         effective_default_ttl_s=default_cache.ttl_s, age_s=30,
         served_after_configured_expiry=(served is not None),
         expectation="expired after 1s if the documented config key is honored",
         ok=False if served is not None else True)

    explicit = ra.RecallCache(root=os.path.join(root, "explicit-ttl"), ttl_s=1)
    clock2 = {"now": 2000.0}
    explicit.clock = lambda: clock2["now"]
    explicit.put("q", "v1", {"hits": ["fresh"]})
    clock2["now"] = 2030.0
    emit("explicit-recall-ttl", ttl_s=explicit.ttl_s, age_s=30,
         served_after_expiry=(explicit.get("q", "v1") is not None),
         ok=(explicit.get("q", "v1") is None))
finally:
    os.environ.pop("ROUTER_ASK_CONFIG", None)

print(json.dumps({"repo": REPO, "scratch_root": root, "cases": rows}, indent=1))
shutil.rmtree(root)
