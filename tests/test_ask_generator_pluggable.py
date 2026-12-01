"""AUG-SURGERY-1 AC1 — the ask loop's generator is PLUGGABLE (JEV stays the default).

The CHD surgery loop asks "how hard is this?" and hard-depended on JEV
(`router_jev.classify` -> one HTTP round-trip to the decisions API, ~20s when
the provider is slow). The owner's directive (2026-11-21) is to keep JEV the
DEFAULT and make the generator selectable by CONFIG, so the loop still answers
when JEV is unavailable or unwanted.

Pinned here:
  1. config unset -> the JEV generator runs (the injected transport IS called).
     Today's behavior is the default, untouched.
  2. config selects the deterministic heuristic generator -> classify() returns
     a FULL category matrix (every category in the local vocabulary) derived
     from the local band/vocabulary DATA, with NO provider round-trip and no
     JEV key.
  3. the heuristic answer is the SAME shape the classifier/proxy consume —
     validated by the classifier's own validator, same complexity_sig — and it
     actually tracks the text (a trivial edit scores below a real decision).
  4. a generator name the code does not know is LOUD. A typo must never fall
     back silently to paying JEV.

The decision sample is REAL: `tests/fixtures/ask_decision_sample.json` is
decision D-019 of project P-CHD-SPEC-SYSTEM, copied verbatim from
`~/duckbrain/namespaces/auger/tables/decision.jsonl` (the CHD surgery corpus).
It is a fixture, not a live read: the suite must grade the tree, not the box.
"""
import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import router_ask  # noqa: E402
import router_classify  # noqa: E402
import router_jev  # noqa: E402
import router_outcomes  # noqa: E402

SAMPLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "fixtures", "ask_decision_sample.json")

#: the local DATA the heuristic derives from — read once, asserted below.
BANDS = router_jev.load_bands()
VOCAB = router_jev.data_categories()


def real_decision():
    with open(SAMPLE_PATH) as fh:
        return json.load(fh)


def _transport_must_not_be_used(url, payload, headers, timeout):
    raise AssertionError(
        f"the heuristic generator must not touch the network, but it called {url}")


def _jev_transport(calls, score=1.0):
    """A JEV answer with a named key, recording every round-trip."""
    def _call(url, payload, headers, timeout):
        calls.append(payload)
        return 200, {"answers": {"hardness": {"type": "score", "score": score,
                                             "confidence": 0.9}},
                     "usage": {"cost": 1e-05}, "model": "typesafe/jev-1.13-test"}
    return _call


# ------------------------------------------------------------ local DATA ---

def test_the_heuristic_inputs_are_local_data():
    """Bands and the category vocabulary are DATA files, not lists in code."""
    assert len(VOCAB) >= 20, f"category vocabulary too small to call a matrix full: {VOCAB}"
    assert BANDS and BANDS[0]["score_min"] == 0.0
    assert BANDS[-1]["score_max"] >= 2.0, "the 0..2 hardness scale must be fully covered"


# --------------------------------------------------- default is the JEV ---

def test_jev_is_the_default_generator_when_the_config_key_is_unset(monkeypatch):
    monkeypatch.delenv(router_ask.GENERATOR_ENV, raising=False)
    monkeypatch.delenv(router_ask.CONFIG_ENV, raising=False)
    # hermetic: env keys outrank ~/.hermes/.env, so the fake transport answers.
    monkeypatch.setenv("OR_JEV", "test-key")

    assert router_ask.select_generator() == "jev"

    calls = []
    res = router_jev.classify(real_decision()["chosen"], http=_jev_transport(calls),
                              bands=BANDS, categories=VOCAB)
    assert calls, "JEV must be the generator that ran with the config key unset"
    assert res["scorer"] == "jev"
    assert res["score"] == 1.0
    assert res["matrix"]["code_gen"] == -1, "the mid band's data levels came through"


# ----------------------------------------------- config selects heuristic ---

def test_config_selects_the_heuristic_generator_with_no_round_trip(monkeypatch):
    monkeypatch.setenv(router_ask.GENERATOR_ENV, "heuristic")
    monkeypatch.delenv(router_ask.CONFIG_ENV, raising=False)
    monkeypatch.delenv("OR_JEV", raising=False)  # no JEV key anywhere: it must not matter

    decision = real_decision()
    res = router_jev.classify(decision["chosen"], http=_transport_must_not_be_used,
                              bands=BANDS, categories=VOCAB)

    assert res["scorer"] == "heuristic"
    assert set(res["matrix"]) == set(VOCAB), (
        "a FULL category matrix: every local category is rated, not the band's subset")
    assert all(isinstance(v, int) and -5 <= v <= 5 for v in res["matrix"].values()), res["matrix"]
    assert res["score"] is not None and 0.0 <= res["score"] <= 2.0
    assert res["band"] in {b["band"] for b in BANDS}
    assert res["problems"] == [], res["problems"]
    assert res["cost"] is None, "no HTTP call means no cost to report"
    # same shape the classifier/proxy consume, validated by the SAME validator
    assert res["complexity_sig"] == router_outcomes.complexity_sig(res["matrix"])
    ok, _conf, problems = router_classify.validate_matrix({"categories": res["matrix"]}, VOCAB)
    assert ok == res["matrix"], problems


def test_a_config_file_selects_the_generator_and_env_outranks_it(tmp_path, monkeypatch):
    path = tmp_path / "ask-config.json"
    path.write_text(json.dumps({"generator": "heuristic", "recall_ttl_s": 120}))
    monkeypatch.setenv(router_ask.CONFIG_ENV, str(path))
    monkeypatch.delenv(router_ask.GENERATOR_ENV, raising=False)

    cfg = router_ask.load_config()
    assert cfg["generator"] == "heuristic"
    assert cfg["recall_ttl_s"] == 120

    # the explicit per-invocation env key wins over the file (repo convention)
    monkeypatch.setenv(router_ask.GENERATOR_ENV, "jev")
    assert router_ask.select_generator() == "jev"


def test_an_unknown_generator_name_is_loud(monkeypatch):
    monkeypatch.setenv(router_ask.GENERATOR_ENV, "gpt-magic")
    with pytest.raises(ValueError):
        router_ask.select_generator()


# ------------------------------------------------ the heuristic's quality ---

def test_the_heuristic_is_deterministic_and_tracks_the_text(monkeypatch):
    monkeypatch.setenv(router_ask.GENERATOR_ENV, "heuristic")
    monkeypatch.delenv(router_ask.CONFIG_ENV, raising=False)
    text = real_decision()["chosen"]

    a = router_jev.classify(text, http=_transport_must_not_be_used, bands=BANDS, categories=VOCAB)
    b = router_jev.classify(text, http=_transport_must_not_be_used, bands=BANDS, categories=VOCAB)
    assert (a["matrix"], a["score"], a["band"]) == (b["matrix"], b["score"], b["band"])

    trivial = router_jev.classify("fix typo", http=_transport_must_not_be_used,
                                 bands=BANDS, categories=VOCAB)
    assert trivial["score"] < a["score"], (trivial["score"], a["score"])
    assert trivial["band"] == "low", trivial["band"]
    assert trivial["matrix"]["debug"] <= a["matrix"]["debug"]
