#!/usr/bin/env python3
"""router_ask.py — the ASK LOOP's support surface: a pluggable generator + caches.

AUG-SURGERY-1 (owner directive 2026-11-21: "include non jev support for the loop
with proper caching etc"). The CHD surgery loop asks "how hard is this / what
should be asked next?" and hard-depended on JEV through `router_jev.classify()`
— one HTTP round-trip per ask, ~20s when the provider is slow, and impossible
without a JEV key. This module is the seam that removes the dependency without
removing JEV:

  * GENERATOR — pluggable, JEV stays the DEFAULT. `load_config()` reads an
    optional JSON config; the `ROUTER_ASK_GENERATOR` env key outranks the file
    (the repo's convention: the env key is the per-invocation override).
    `select_generator()` returns `jev` or `heuristic`. `router_jev.classify()`
    consults it, so with the config unset nothing changes. An unknown name is a
    ValueError — a typo must never fall back silently to paying JEV.

  * HEURISTIC GENERATOR — deterministic, NO network, NO key. It scores hardness
    on the SAME 0..2 scale JEV answers (text length + breadth of category
    pressure) and fills a FULL category matrix: the band's own DATA levels for
    the categories the band names, and `baseline + the category's own pressure`
    for every other category in the vocabulary. The per-category pressure table
    is DATA (`data/classifier/ask-heuristic.jsonl`), so it retunes like the
    bands do — no code change.

    WHY this can be honest about categories: a scalar cannot see which
    categories a task stresses — that is JEV's own stated limitation and it is
    why a band carries a fixed matrix. The heuristic does not claim a model
    read either: its per-category level is an ESTIMATE from the text's own
    vocabulary pressure, seeded by the band severity selection uses, and the
    result is labelled `scorer: heuristic`. A caller that needs a model's
    judgement keeps the default.

  * CANDIDATE CACHE — generated candidates keyed
    `(namespace, project, corpus_state_hash)`. The hash is content-addressed
    over the project's ask-loop corpus, so "unchanged corpus" and "cache hit"
    are the same fact, and a decision WRITE invalidates by construction (the
    hash moves). One live entry per (namespace, project): stale-hash entries are
    evicted, so a busy project cannot grow the store without bound.

  * RECALL CACHE — embedding-provider results keyed `(query, corpus version)`
    with a TTL, so the ~20s round-trip is paid once per distinct query and not
    once per ask (or per process — the store is on disk).

Both caches are append-only JSONL under the router state dir
(`ROUTER_ASK_STATE_DIR` -> `ROUTER_STATE_DIR` -> `~/.hermes/model-router/ask`),
the repo's doctrine for append logs. They fail OPEN on a torn line (one bad row
never costs a recall) and never raise on read.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import sys
import time
from typing import Any

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEURISTIC_PATH = os.path.join(REPO, 'data', 'classifier', 'ask-heuristic.jsonl')
DEFAULT_CONFIG_PATH = os.path.join(REPO, 'data', 'classifier', 'ask-config.json')

#: select the ask loop's generator: `jev` (default) or `heuristic`.
GENERATOR_ENV = 'ROUTER_ASK_GENERATOR'
#: path to the optional JSON ask config (`{"generator": ..., "recall_ttl_s": ...}`).
CONFIG_ENV = 'ROUTER_ASK_CONFIG'
#: root for the ask-loop corpus + caches (defaults under the router state dir).
STATE_DIR_ENV = 'ROUTER_ASK_STATE_DIR'

DEFAULT_GENERATOR = 'jev'
GENERATORS = ('jev', 'heuristic')
#: how long a recall result is servable; the loop re-asks the provider after it.
DEFAULT_RECALL_TTL_S = 900
#: result `model` for the heuristic generator — never mistakable for a model id.
HEURISTIC_MODEL = 'ask-heuristic-v1'

_CONFIG_CACHE: dict = {}


# ---------------------------------------------------------------- config ---

def state_dir() -> str:
    """Root for the ask-loop corpus + caches (env-first, repo convention)."""
    for var in (STATE_DIR_ENV, 'ROUTER_STATE_DIR'):
        value = os.environ.get(var)
        if value:
            return os.path.abspath(os.path.expanduser(value))
    return os.path.expanduser('~/.hermes/model-router')


def _read_config_file(path: Any) -> tuple:
    """(config dict, problem) — mtime-keyed so the proxy hot path stays cheap.

    A missing file is NOT a problem (the config is optional). A file that exists
    but cannot be read or parsed IS: a broken switch must be loud, not silently
    equal to "unset".
    """
    if not path:
        return {}, None
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return {}, None
    cached = _CONFIG_CACHE.get(path)
    if cached and cached[0] == mtime:
        return cached[1], cached[2]
    try:
        with open(path) as fh:
            loaded = json.load(fh)
        if not isinstance(loaded, dict):
            raise ValueError('config root is not a JSON object')
        problem = None
    except (OSError, ValueError) as exc:
        loaded, problem = {}, f'ask config {path} unreadable: {str(exc)[:160]}'
    _CONFIG_CACHE[path] = (mtime, loaded, problem)
    return loaded, problem


def load_config(path: Any=None, environ: Any=None) -> dict:
    """The effective ask-loop config. Every key is OPTIONAL; unset = today's behavior.

    Order: defaults -> JSON config file -> `ROUTER_ASK_GENERATOR` env (wins).
    """
    env = os.environ if environ is None else environ
    chosen = path or env.get(CONFIG_ENV) or DEFAULT_CONFIG_PATH
    cfg = {'generator': DEFAULT_GENERATOR, 'recall_ttl_s': DEFAULT_RECALL_TTL_S,
           'config_path': None, 'problems': []}
    file_cfg, problem = _read_config_file(chosen)
    if problem:
        cfg['problems'].append(problem)
    if file_cfg:
        cfg['config_path'] = chosen
        if file_cfg.get('generator'):
            cfg['generator'] = str(file_cfg['generator']).strip().lower()
        if file_cfg.get('recall_ttl_s') is not None:
            try:
                ttl = float(file_cfg['recall_ttl_s'])
            except (TypeError, ValueError):
                cfg['problems'].append(
                    f"ask config recall_ttl_s {file_cfg['recall_ttl_s']!r} is not a number; "
                    f'using {DEFAULT_RECALL_TTL_S}s')
            else:
                cfg['recall_ttl_s'] = ttl if ttl >= 0 else DEFAULT_RECALL_TTL_S
    env_generator = (env.get(GENERATOR_ENV) or '').strip().lower()
    if env_generator:
        cfg['generator'] = env_generator
    return cfg


def select_generator(config: Any=None) -> str:
    """The generator name the ask loop must use: `jev` (default) or `heuristic`.

    Raises ValueError for a name neither is: a misconfigured switch must FAIL
    LOUDLY, because the alternative — quietly using JEV — spends a paid
    round-trip the operator explicitly tried to avoid.
    """
    cfg = load_config() if config is None else dict(config)
    name = str(cfg.get('generator') or DEFAULT_GENERATOR).strip().lower()
    if name not in GENERATORS:
        raise ValueError(f'unknown ask generator {name!r}; known generators: '
                         f'{", ".join(GENERATORS)} (set {GENERATOR_ENV} or {CONFIG_ENV})')
    return name


# ------------------------------------------------------------ heuristic ---

def load_pressure(path: Any=None) -> list:
    """Per-category keyword pressure from DATA. Missing/broken file -> [] (fail open).

    A missing table degrades the heuristic to length-only scoring — it never
    silently invents categories, and `heuristic_classify` says so in `problems`.
    """
    rows = []
    try:
        with open(path or HEURISTIC_PATH) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                keywords = row.get('keywords') or []
                if row.get('category') and keywords:
                    rows.append({'category': str(row['category']),
                                 'keywords': [str(k).lower() for k in keywords],
                                 'weight': float(row.get('weight') or 1.0)})
    except OSError:
        return []
    return rows


def _tokens(text: Any) -> list:
    return re.findall(r"[a-z0-9_-]+", str(text or '').lower())


def category_pressure(text: Any, rows: Any=None) -> dict:
    """category -> 0..weight pressure from the text's own keywords (deterministic)."""
    rows = rows if rows is not None else load_pressure()
    tokens = _tokens(text)
    if not tokens:
        return {}
    vocabulary = set(tokens)
    joined = ' '.join(tokens)
    out = {}
    for row in rows:
        hits = 0
        for keyword in row['keywords']:
            matched = keyword in joined if ' ' in keyword else keyword in vocabulary
            if matched:
                hits += 1
        if hits:
            out[row['category']] = min(1.0, hits / 2.0) * row['weight']
    return out


def heuristic_score(text: Any, rows: Any=None) -> float:
    """Deterministic hardness on JEV's documented 0..2 scale (1 = middle).

    Two features, no model: how much there is to read (length, saturating at 100
    words) and how many DIFFERENT capability categories the text names (breadth,
    saturating at 6). Breadth is the honest proxy for "multi-file reasoning" —
    a one-line edit names one category, a system decision names several.
    Quantized to sixths so the value is stable and lands inside a band.
    """
    tokens = _tokens(text)
    if not tokens:
        return 0.0
    length_p = min(1.0, len(tokens) / 100.0)
    breadth_p = min(1.0, len(category_pressure(text, rows)) / 6.0)
    raw = 0.45 * length_p + 0.45 * breadth_p
    return round(2.0 * raw * 6.0) / 6.0


def _vocabulary(categories: Any=None) -> tuple:
    """(vocabulary, problems): explicit -> registry -> level DATA (the JEV order)."""
    if categories is not None:
        return list(categories), []
    try:
        import router_classify as rc
        cats = rc.registry_categories()
        if cats:
            return list(cats), []
    except Exception:  # noqa: BLE001 — the registry is optional for this path
        pass
    try:
        import router_jev as rj
        cats = rj.data_categories()
    except Exception:  # noqa: BLE001
        cats = []
    if cats:
        return list(cats), []
    return [], ['category vocabulary unavailable: the heuristic matrix is not validated '
                'against any vocabulary']


def heuristic_matrix(text: Any, bands: Any=None, categories: Any=None) -> tuple:
    """(matrix, band, problems) — a FULL category matrix on the JEV band scale.

    Band levels come from the band DATA (same severity selection sees); every
    other category is rated `baseline + pressure`, where baseline is the band's
    severity on the -1..+1 scale and pressure is the category's own keyword hit.
    Levels are clamped to [-5, +5] and validated by the classifier's validator,
    exactly like the JEV path, so the two scorers cannot drift apart in shape.
    """
    problems = []
    if os.path.join(REPO, 'scripts') not in sys.path:
        sys.path.insert(0, os.path.join(REPO, 'scripts'))
    import router_jev as rj  # lazy: router_jev imports this module's seam
    bands = bands if bands is not None else rj.load_bands()
    if not bands:
        return None, None, ['no bands configured']
    pressure = category_pressure(text)
    rows_note = '' if load_pressure() else (
        'category pressure table unavailable: scoring is length-only')
    if rows_note:
        problems.append(rows_note)
    score = heuristic_score(text)
    band = rj.band_for(score, bands)
    if band is None:
        return None, None, problems + ['no band matched']
    cats, vocab_problems = _vocabulary(categories)
    problems.extend(vocab_problems)
    baseline = int(round(score)) - 1  # 0..2 -> -1..+1, the band's own severity
    levels = dict(band.get('levels') or {})
    matrix = {}
    for cat in cats:
        if cat in levels:
            matrix[cat] = int(levels[cat])
        else:
            matrix[cat] = max(-5, min(5, baseline + (1 if pressure.get(cat) else 0)))
    if cats:
        try:
            import router_classify as rc
            matrix, _conf, vproblems = rc.validate_matrix({'categories': matrix}, cats)
            problems.extend(vproblems)
            if matrix is None:
                problems.append('heuristic matrix rejected by the matrix validator')
        except Exception as exc:  # noqa: BLE001 — validation unavailable, still usable
            problems.append(f'matrix validation skipped: {str(exc)[:120]}')
    return matrix, band, problems


def heuristic_classify(text: Any, bands: Any=None, categories: Any=None,
                       config: Any=None) -> dict:
    """Drop-in peer of `router_jev.classify` / `router_classify.classify`.

    Same result keys, `scorer: heuristic`, `cost: None` (no provider), and the
    raw feature pressures kept in `raw` so the estimate is auditable rather than
    a number a reader has to trust.
    """
    cfg = config if config is not None else load_config()
    out = {'scorer': 'heuristic', 'model': HEURISTIC_MODEL, 'matrix': None,
           'complexity_sig': None, 'confidence': None, 'score': None, 'band': None,
           'band_title': None, 'band_note': None, 'prompt_version': None,
           'cost': None, 'categories_known': None, 'legend': None, 'key_name': None,
           'problems': [], 'raw': None}
    out['problems'].extend(cfg.get('problems') or [])
    score = heuristic_score(text)
    matrix, band, problems = heuristic_matrix(text, bands=bands, categories=categories)
    out['problems'].extend(problems)
    out['score'] = score
    if band:
        out['band'] = band.get('band')
        out['band_title'] = band.get('title')
        out['band_note'] = band.get('note')
    if matrix is None:
        return out
    out['matrix'] = matrix
    out['categories_known'] = len(matrix)
    pressure = category_pressure(text)
    out['raw'] = {'tokens': len(_tokens(text)), 'category_pressure': pressure,
                  'generator': 'heuristic', 'configured_generator': cfg.get('generator')}
    try:
        import router_outcomes as ro
        out['complexity_sig'] = ro.complexity_sig(matrix)
    except Exception:  # noqa: BLE001 — signature is telemetry, not a contract
        pass
    return out


# --------------------------------------------------------------- corpus ---

def corpus_state_hash(records: Any) -> str:
    """Content-addressed hash over the corpus rows (order included: it is a log)."""
    digest = hashlib.sha256()
    for record in records or []:
        digest.update(json.dumps(record, sort_keys=True, separators=(',', ':'),
                                 ensure_ascii=False).encode())
        digest.update(b'\n')
    return digest.hexdigest()


def _safe_component(value: Any) -> str:
    cleaned = re.sub(r'[^A-Za-z0-9._-]+', '_', str(value)).strip('._')
    return cleaned or '_'


def _read_jsonl(path: Any) -> list:
    """Tolerant read: a torn/half-written line is skipped, never fatal."""
    rows = []
    try:
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except OSError:
        return []
    return rows


def _append_jsonl(path: Any, row: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a') as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + '\n')


class AskStore:
    """Append-only ask-loop corpus, one JSONL file per (namespace, project).

    Rows are whatever the loop records — decisions, unknowns, questions — the
    hash only has to change when the askable surface changes. `write_decision`
    is the invalidation trigger AC2 pins: a decision write moves the hash, and
    the candidate cache key (namespace, project, hash) therefore misses.
    """

    def __init__(self, root: Any=None):
        self.root = os.path.abspath(os.path.expanduser(root or os.path.join(state_dir(), 'ask')))

    def path(self, namespace: Any, project: Any) -> str:
        return os.path.join(self.root, _safe_component(namespace),
                            _safe_component(project), 'corpus.jsonl')

    def records(self, namespace: Any, project: Any) -> list:
        return _read_jsonl(self.path(namespace, project))

    def state_hash(self, namespace: Any, project: Any) -> str:
        return corpus_state_hash(self.records(namespace, project))

    def write(self, namespace: Any, project: Any, row: Any, kind: str='decision') -> str:
        """Append one corpus row; returns the NEW state hash (the invalidation token)."""
        record = dict(row or {})
        record.setdefault('kind', kind)
        record.setdefault('recorded_at', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
        _append_jsonl(self.path(namespace, project), record)
        return self.state_hash(namespace, project)

    def write_decision(self, namespace: Any, project: Any, decision: Any) -> str:
        return self.write(namespace, project, decision, kind='decision')


class CandidateCache:
    """Generated ask-loop candidates keyed (namespace, project, corpus_state_hash).

    Append-only JSONL, LAST ROW WINS per key; one live entry per (namespace,
    project) — a write under a new hash evicts the old one (atomic replace), so
    the store cannot grow without bound on a busy project.
    """

    def __init__(self, root: Any=None, path: Any=None):
        self.root = os.path.abspath(os.path.expanduser(root or os.path.join(state_dir(), 'ask')))
        self.path = path or os.path.join(self.root, 'candidates.jsonl')

    @staticmethod
    def key(namespace: Any, project: Any, corpus_state_hash: Any) -> str:
        material = f'{namespace}\x1f{project}\x1f{corpus_state_hash}'.encode()
        return hashlib.sha256(material).hexdigest()

    def _current(self) -> dict:
        current = {}
        for row in _read_jsonl(self.path):
            if row.get('key'):
                current[row['key']] = row
        return current

    def get(self, namespace: Any, project: Any, corpus_state_hash: Any):
        return self._current().get(self.key(namespace, project, corpus_state_hash))

    def entries(self, namespace: Any=None, project: Any=None) -> list:
        return [row for row in self._current().values()
                if (namespace is None or row.get('namespace') == namespace)
                and (project is None or row.get('project') == project)]

    def put(self, namespace: Any, project: Any, corpus_state_hash: Any,
            candidates: Any, generator: Any=None) -> dict:
        row = {'key': self.key(namespace, project, corpus_state_hash),
               'namespace': namespace, 'project': project,
               'corpus_state_hash': corpus_state_hash, 'candidates': candidates,
               'generator': generator, 'stored_at': time.time()}
        _append_jsonl(self.path, row)
        self.evict_stale(namespace, project, keep=row['key'])
        return row

    def evict_stale(self, namespace: Any, project: Any, keep: Any) -> int:
        """Drop every entry for this pair except `keep` (atomic rewrite)."""
        current = self._current()
        removed = [key for key, row in current.items()
                   if row.get('namespace') == namespace and row.get('project') == project
                   and key != keep]
        if not removed:
            return 0
        for key in removed:
            current.pop(key, None)
        self._rewrite(current.values())
        return len(removed)

    def invalidate(self, namespace: Any, project: Any) -> int:
        current = self._current()
        removed = [key for key, row in current.items()
                   if row.get('namespace') == namespace and row.get('project') == project]
        if not removed:
            return 0
        for key in removed:
            current.pop(key, None)
        self._rewrite(current.values())
        return len(removed)

    def _rewrite(self, rows: Any) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + '.tmp'
        with open(tmp, 'w') as fh:
            for row in rows:
                fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + '\n')
        os.replace(tmp, self.path)


def ask_candidates(namespace: Any, project: Any, generate: Any, store: Any=None,
                   cache: Any=None, config: Any=None) -> dict:
    """The ask loop's candidate lookup: cache key (namespace, project, corpus hash).

    `generate(state)` is the paid half (a model call, JEV, or the heuristic) and
    is invoked EXACTLY when the pair+corpus is not already cached. The state it
    receives carries the corpus rows and the hash, so a generator can key its own
    work on the same fact the cache does.
    """
    store = store if store is not None else AskStore()
    cache = cache if cache is not None else CandidateCache(root=store.root)
    cfg = config if config is not None else load_config()
    state_hash = store.state_hash(namespace, project)
    hit = cache.get(namespace, project, state_hash)
    if hit is not None:
        return {'namespace': namespace, 'project': project,
                'corpus_state_hash': state_hash, 'candidates': hit.get('candidates'),
                'cached': True, 'generator': hit.get('generator')}
    state = {'namespace': namespace, 'project': project, 'corpus_state_hash': state_hash,
             'corpus': store.records(namespace, project), 'config': cfg}
    candidates = generate(state)
    row = cache.put(namespace, project, state_hash, candidates,
                    generator=cfg.get('generator'))
    return {'namespace': namespace, 'project': project, 'corpus_state_hash': state_hash,
            'candidates': row.get('candidates'), 'cached': False,
            'generator': row.get('generator')}


class RecallCache:
    """Embedding-provider results keyed (query, corpus version) with a TTL.

    Last row wins per key; an entry older than `ttl_s` is not served (0 or a
    negative ttl disables expiry). `clock` is injectable so tests never sleep.
    """

    def __init__(self, root: Any=None, path: Any=None, ttl_s: Any=None, clock: Any=None):
        self.root = os.path.abspath(os.path.expanduser(root or os.path.join(state_dir(), 'ask')))
        self.path = path or os.path.join(self.root, 'recall-cache.jsonl')
        self.ttl_s = float(DEFAULT_RECALL_TTL_S if ttl_s is None else ttl_s)
        self.clock = clock or time.time

    @staticmethod
    def key(query: Any, corpus_version: Any) -> str:
        return hashlib.sha256(f'{query}\x1f{corpus_version}'.encode()).hexdigest()

    def get(self, query: Any, corpus_version: Any):
        row = None
        for candidate in _read_jsonl(self.path):
            if candidate.get('key') == self.key(query, corpus_version):
                row = candidate
        if row is None:
            return None
        try:
            age = self.clock() - float(row.get('stored_at') or 0)
        except (TypeError, ValueError):
            return None
        if self.ttl_s > 0 and age > self.ttl_s:
            return None
        return row

    def put(self, query: Any, corpus_version: Any, result: Any) -> dict:
        row = {'key': self.key(query, corpus_version), 'query': query,
               'corpus_version': corpus_version, 'result': result,
               'stored_at': self.clock()}
        _append_jsonl(self.path, row)
        return row

    def clear(self) -> int:
        rows = _read_jsonl(self.path)
        if rows:
            self._rewrite([])
        return len(rows)

    def _rewrite(self, rows: Any) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + '.tmp'
        with open(tmp, 'w') as fh:
            for row in rows:
                fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + '\n')
        os.replace(tmp, self.path)


def recall(query: Any, provider: Any, corpus_version: Any='', cache: Any=None,
           ttl_s: Any=None) -> dict:
    """One recall, paid at most once per (query, corpus version) inside the TTL.

    `provider(query, corpus_version)` performs the embedding round-trip; it is
    called ONLY on a miss, and the result says which happened
    (`cached`, `embedding_round_trips`) so a caller can count real cost instead
    of inferring it from latency.
    """
    cache = cache if cache is not None else RecallCache(ttl_s=ttl_s)
    hit = cache.get(query, corpus_version)
    if hit is not None:
        payload = hit.get('result')
        out = dict(payload) if isinstance(payload, dict) else {'hits': payload}
        out.update({'query': query, 'corpus_version': corpus_version, 'cached': True,
                    'embedding_round_trips': 0, 'stored_at': hit.get('stored_at')})
        return out
    result = provider(query, corpus_version)
    row = cache.put(query, corpus_version, result)
    out = dict(result) if isinstance(result, dict) else {'hits': result}
    out.update({'query': query, 'corpus_version': corpus_version, 'cached': False,
                'embedding_round_trips': 1, 'stored_at': row.get('stored_at')})
    return out


def main(argv: Any=None) -> int:
    """Print the effective config (the operator's view of which generator runs)."""
    import argparse
    ap = argparse.ArgumentParser(description='Show the ask-loop config + caches.')
    ap.add_argument('--config', help='path to the JSON ask config')
    ap.add_argument('--text', help='score this text with the heuristic generator')
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    print(json.dumps({'config': cfg, 'generator': select_generator(cfg),
                      'state_dir': state_dir()}, indent=1))
    if args.text:
        print(json.dumps(heuristic_classify(args.text, config=cfg), indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
