"""AUG-SURGERY-1 AC3 — the ask loop's RECALL cache: one embedding round-trip per query.

Before every ask, the loop recalls related evidence (`auger.py` -> `recall()`),
and a recall is an EMBEDDING-PROVIDER round-trip — measured at ~20s when the
provider is slow. The same query over the same corpus version returns the same
hits, so paying for it twice in one loop is pure waste.

Contract pinned here:
  * key = (query, corpus version). Two identical queries over the same corpus
    version perform exactly ONE provider round-trip — provider call count is
    asserted, not inferred from timing.
  * a DISTINCT query pays once for itself (one more round-trip).
  * TTL: an entry older than the ttl is not served; the provider is asked again.
    Time is injected, so the test does not sleep.
  * the corpus version is a key dimension: re-indexing (v2) must not serve v1's
    hits.
  * the cache is on disk, so the 20s is paid once per distinct query across
    loop iterations — not once per process.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import router_ask  # noqa: E402

HITS = [{"key": "/auger/P-CHD-SPEC-SYSTEM/D-019", "content": "supervisor is the gate"}]


def _provider(calls):
    """A stand-in for the embedding-provider recall; counts round-trips."""
    def call(query, corpus_version):
        calls.append((query, corpus_version))
        return {"hits": HITS, "embedding_model": "test-embed-4096"}
    return call


def test_a_second_identical_query_performs_no_round_trip(tmp_path):
    cache = router_ask.RecallCache(root=str(tmp_path / "recall"), ttl_s=900)
    calls = []
    provider = _provider(calls)

    first = router_ask.recall("deployment, boot survival, failure notification",
                              provider=provider, corpus_version="corpus-v1", cache=cache)
    second = router_ask.recall("deployment, boot survival, failure notification",
                               provider=provider, corpus_version="corpus-v1", cache=cache)

    assert len(calls) == 1, f"the round-trip must be paid once, paid {len(calls)}x"
    assert first["cached"] is False and first["embedding_round_trips"] == 1
    assert second["cached"] is True and second["embedding_round_trips"] == 0
    assert first["hits"] == second["hits"] == HITS
    assert second["embedding_model"] == "test-embed-4096"


def test_a_distinct_query_pays_exactly_one_round_trip(tmp_path):
    cache = router_ask.RecallCache(root=str(tmp_path / "recall"), ttl_s=900)
    calls = []
    provider = _provider(calls)

    router_ask.recall("deployment, boot survival, failure notification",
                      provider=provider, corpus_version="corpus-v1", cache=cache)
    router_ask.recall("retention horizons and privacy", provider=provider,
                      corpus_version="corpus-v1", cache=cache)

    assert len(calls) == 2
    assert [c[0] for c in calls] == ["deployment, boot survival, failure notification",
                                     "retention horizons and privacy"]


def test_the_ttl_expires_an_entry(tmp_path):
    now = {"t": 1_000.0}
    cache = router_ask.RecallCache(root=str(tmp_path / "recall"), ttl_s=60,
                                   clock=lambda: now["t"])
    calls = []
    provider = _provider(calls)
    query = "deployment, boot survival, failure notification"

    router_ask.recall(query, provider=provider, corpus_version="corpus-v1", cache=cache)
    now["t"] += 59.0
    assert router_ask.recall(query, provider=provider, corpus_version="corpus-v1",
                             cache=cache)["cached"] is True
    now["t"] += 2.0  # 61s after the write: past the 60s ttl
    stale = router_ask.recall(query, provider=provider, corpus_version="corpus-v1", cache=cache)
    assert stale["cached"] is False, "an expired entry must not be served"
    assert len(calls) == 2


def test_the_corpus_version_is_part_of_the_key(tmp_path):
    cache = router_ask.RecallCache(root=str(tmp_path / "recall"), ttl_s=900)
    calls = []
    provider = _provider(calls)
    query = "retention horizons and privacy"

    router_ask.recall(query, provider=provider, corpus_version="corpus-v1", cache=cache)
    reindexed = router_ask.recall(query, provider=provider, corpus_version="corpus-v2",
                                  cache=cache)

    assert len(calls) == 2, "a re-indexed corpus must not serve the old hits"
    assert reindexed["cached"] is False
    assert calls[-1] == (query, "corpus-v2")


def test_the_cache_survives_a_process_boundary(tmp_path):
    root = str(tmp_path / "recall")
    calls = []
    provider = _provider(calls)
    query = "retention horizons and privacy"

    router_ask.recall(query, provider=provider, corpus_version="corpus-v1",
                      cache=router_ask.RecallCache(root=root, ttl_s=900))
    assert len(calls) == 1

    fresh = router_ask.RecallCache(root=root, ttl_s=900)  # what a new loop iteration sees
    again = router_ask.recall(query, provider=provider, corpus_version="corpus-v1", cache=fresh)
    assert len(calls) == 1, "the 20s must be paid once per distinct query, not per process"
    assert again["cached"] is True and again["hits"] == HITS
    with open(os.path.join(root, "recall-cache.jsonl")) as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    assert any(r["query"] == query and r["corpus_version"] == "corpus-v1" for r in rows)
