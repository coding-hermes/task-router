"""TR-417 — a gateway-served hop must carry its provider in the BODY.

Measured defect (2026-12-06): the P1_WORKER/P7_MOCK/P9_REVIEW head is
``stepfun / step-5-preview``. On the ``/v1/responses`` path every hop rides the
Hermes gateway, and the ladder forwarded ``model`` only (provider travelled in
the ``x-router-provider`` header, which no gateway code reads). The gateway
resolved the bare model id against its own default provider (``custom`` ->
api.z.ai) and answered ``HTTP 400 Unknown Model`` on call 1 — the router's own
ledger recorded the stepfun pair while the Hermes session recorded
provider=custom. The gateway DOES honour a request-body ``provider``
(``api_server._request_agent_overrides`` -> ``requested_provider``), so the
ladder stamps it on gateway-served hops.

The provider's own last-mile carrier speaks plain OpenAI chat: it must never
receive a router-only ``provider`` key.
"""
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'scripts'))


@pytest.fixture
def rs(tmp_path, monkeypatch):
    import router_server
    monkeypatch.setenv('ROUTING_OUTCOMES_FILE', str(tmp_path / 'outcomes.jsonl'))
    return router_server


def _chain(provider='stepfun', model='step-5-preview'):
    return lambda *a, **k: {
        'chain': [{'hop': 1, 'provider': provider, 'model': model, 'usd_1m': 0.047}],
        'exclusions': [], 'gate_reasons': [], 'sort': 'price'}


def test_gateway_hop_forwards_the_hop_provider_in_the_body(rs, monkeypatch):
    monkeypatch.setattr(rs, '_proxy_chain', _chain())
    seen = []

    def upstream(path, body, headers):
        seen.append((dict(body), dict(headers)))
        return 200, {'output_text': 'ok'}

    status, _ = rs.proxy_chat('/v1/responses',
                              {'input': 'hi'},
                              {'x-router-profile': 'P1_WORKER'},
                              upstream=upstream)
    assert status == 200
    body = seen[0][0]
    assert body['model'] == 'step-5-preview', body
    assert body.get('provider') == 'stepfun', (
        'a gateway-served hop must name its provider in the body: the gateway '
        'binds a bare model to its own default provider (TR-417)')


def test_last_mile_hop_does_not_get_a_router_only_provider_key(rs, monkeypatch):
    """A provider carrier speaks OpenAI chat; a stray `provider` key is ours."""
    monkeypatch.setattr(rs, '_proxy_chain', _chain(provider='morph',
                                                   model='morph-kimik31'))
    monkeypatch.setattr(rs, '_load_provider_routing',
                        lambda *a, **k: {'morph': {'api_base_url': 'http://127.0.0.1:1/v1'}})
    seen = []

    def carrier(path, body, headers):
        seen.append(dict(body))
        return 200, {'choices': [{'message': {'content': 'ok'}}]}

    monkeypatch.setattr(rs, '_provider_upstream_factory',
                        lambda prov_id, routing: carrier)
    status, _ = rs.proxy_chat('/v1/chat/completions',
                              {'messages': [{'role': 'user', 'content': 'hi'}]},
                              {'x-router-profile': 'P1_WORKER'})
    assert status == 200
    assert seen and 'provider' not in seen[0], (
        'the provider key is router-to-gateway plumbing; a last-mile carrier '
        'must not receive it: %r' % (seen[0],))


def test_caller_supplied_upstream_is_treated_as_the_gateway(rs, monkeypatch):
    """An explicit upstream is authoritative AND gateway-shaped (TR-243)."""
    monkeypatch.setattr(rs, '_proxy_chain', _chain(provider='kimi-for-coding',
                                                   model='k3'))
    seen = []

    def upstream(path, body, headers):
        seen.append(dict(body))
        return 200, {'output_text': 'ok'}

    rs.proxy_chat('/v1/responses', {'input': 'hi'}, {}, upstream=upstream)
    assert seen[0].get('provider') == 'kimi-for-coding', seen[0]
