"""AUG-SURGERY-1 AC2 — the ask loop's CANDIDATE cache is keyed on corpus state.

Generating the next-question candidates is the expensive half of the loop.
Two consecutive asks over an UNCHANGED corpus must not pay that twice; a
decision WRITE must make the next ask pay again.

The key is exactly the three things that decide what the candidates may say:
(namespace, project, corpus state hash). The hash is content-addressed over the
project's ask-loop corpus, so "unchanged corpus" and "same cache entry" are the
same fact — and a write changes the hash, which invalidates the entry by
construction. One live answer per (namespace, project): an entry under a stale
hash is evicted, so the cache cannot grow forever on a busy project.

Both decision rows used here are REAL (decision D-019 / D-020 of project
P-CHD-SPEC-SYSTEM), copied verbatim from
`~/duckbrain/namespaces/auger/tables/decision.jsonl`.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import router_ask  # noqa: E402

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
NS = "auger"
PID = "P-CHD-SPEC-SYSTEM"


def _decision(name="ask_decision_sample.json"):
    with open(os.path.join(FIXTURES, name)) as fh:
        return json.load(fh)


def _candidates():
    return [{"id": "Q-1", "text": "Which retention horizon applies to session exports?",
             "domain": "4.33", "confidence": 0.0}]


def _generator(calls):
    """A stand-in for the paid candidate generator; counts its invocations."""
    def generate(state):
        calls.append(state["corpus_state_hash"])
        return _candidates()
    return generate


def _setup(tmp_path):
    store = router_ask.AskStore(root=str(tmp_path / "ask"))
    cache = router_ask.CandidateCache(root=str(tmp_path / "ask"))
    store.write_decision(NS, PID, _decision())
    return store, cache


# ------------------------------------------------------------- the key ----

def test_the_key_is_namespace_project_and_corpus_state_hash(tmp_path):
    store, cache = _setup(tmp_path)

    # the hash is CONTENT-addressed: same rows -> same hash, any store, any order of arrival
    other = router_ask.AskStore(root=str(tmp_path / "elsewhere"))
    other.write_decision(NS, PID, _decision())
    h = store.state_hash(NS, PID)
    assert h == other.state_hash(NS, PID)
    assert h == router_ask.corpus_state_hash(store.records(NS, PID))
    assert h != router_ask.corpus_state_hash([])

    # ...and (namespace, project) are key dimensions of the cache, not just the hash
    cache.put(NS, PID, h, _candidates())
    assert cache.get(NS, PID, h) is not None
    assert cache.get(NS, "P-OTHER", h) is None, "another project must never inherit an answer"
    assert cache.get("another-ns", PID, h) is None, "another namespace must never inherit one"


# --------------------------------------------------- unchanged -> once ----

def test_two_asks_over_an_unchanged_corpus_run_the_generator_once(tmp_path):
    store, cache = _setup(tmp_path)
    calls = []
    generate = _generator(calls)

    first = router_ask.ask_candidates(NS, PID, generate, store=store, cache=cache)
    second = router_ask.ask_candidates(NS, PID, generate, store=store, cache=cache)

    assert len(calls) == 1, f"the paid generator must run exactly once, ran {len(calls)}x"
    assert first["cached"] is False
    assert second["cached"] is True
    assert first["corpus_state_hash"] == second["corpus_state_hash"] == store.state_hash(NS, PID)
    assert first["candidates"] == second["candidates"] == _candidates()


def test_the_cache_is_on_disk_not_in_process_memory(tmp_path):
    store, cache = _setup(tmp_path)
    calls = []
    router_ask.ask_candidates(NS, PID, _generator(calls), store=store, cache=cache)
    assert len(calls) == 1

    # a fresh store + cache over the same root is what a new process sees
    fresh_store = router_ask.AskStore(root=str(tmp_path / "ask"))
    fresh_cache = router_ask.CandidateCache(root=str(tmp_path / "ask"))
    again = router_ask.ask_candidates(NS, PID, _generator(calls), store=fresh_store,
                                      cache=fresh_cache)
    assert len(calls) == 1, "the answer must survive a process boundary"
    assert again["cached"] is True


# -------------------------------------------------- decision write ---- ---

def test_a_decision_write_invalidates_the_cached_candidates(tmp_path):
    store, cache = _setup(tmp_path)
    calls = []
    generate = _generator(calls)

    first = router_ask.ask_candidates(NS, PID, generate, store=store, cache=cache)
    router_ask.ask_candidates(NS, PID, generate, store=store, cache=cache)
    assert len(calls) == 1

    new_hash = store.write_decision(NS, PID, _decision("ask_decision_sample_2.json"))
    assert new_hash != first["corpus_state_hash"], "a write must move the corpus state"

    third = router_ask.ask_candidates(NS, PID, generate, store=store, cache=cache)
    assert len(calls) == 2, "the write must invalidate: the generator runs again"
    assert calls[-1] == third["corpus_state_hash"], "it ran against the NEW corpus state"
    assert third["cached"] is False
    assert third["corpus_state_hash"] == new_hash
    assert cache.get(NS, PID, first["corpus_state_hash"]) is None, (
        "the stale answer is evicted: one live entry per (namespace, project)")

    # ...and is cached again from there
    fourth = router_ask.ask_candidates(NS, PID, generate, store=store, cache=cache)
    assert len(calls) == 2
    assert fourth["cached"] is True


def test_a_different_project_never_reuses_another_corpus_answer(tmp_path):
    store, cache = _setup(tmp_path)
    calls = []
    generate = _generator(calls)
    router_ask.ask_candidates(NS, PID, generate, store=store, cache=cache)

    # the SAME corpus rows under another project id: same hash, different pair
    store.write_decision(NS, "P-OTHER", _decision())
    assert store.state_hash(NS, "P-OTHER") == store.state_hash(NS, PID)
    other = router_ask.ask_candidates(NS, "P-OTHER", generate, store=store, cache=cache)

    assert len(calls) == 2, "a different project must pay for its own candidates"
    assert other["cached"] is False
