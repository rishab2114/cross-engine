"""Shared development inputs. Only fold1_dev queries are selected."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'phase2/atom_trials'), str(ROOT / 'phase2/facets')]
from dense import Encoder


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def dev(folder):
    folder = Path(folder)
    splits = json.loads((folder/'evaluation_splits.json').read_text())
    papers = [dict(id=str(p['paper_id']), title=p['title'], abstract=p['abstract'],
                   pred_labels=p['pred_labels']) for p in map(json.loads, (folder/'abstracts-csfcube-preds.jsonl').open())]
    ids = {p['id']: i for i, p in enumerate(papers)}
    queries = []
    for task, facet in [('background','background'),('method','method'),('result','finding')]:
        pools = json.loads((folder/f'test-pid2anns-csfcube-{task}.json').read_text())
        for q in splits[task]['fold1_dev']:
            key = q.rsplit('_', 1)[0]
            pool = pools[key]
            pairs = [(ids[x], y) for x, y in zip(pool['cands'], pool['relevance_adju'], strict=True) if x != key]
            if len(set(x for x, _ in pairs)) != len(pairs) or not pairs:
                raise ValueError('Invalid candidate pool')
            queries.append((ids[key], facet, pairs))
    if len(ids) != len(papers) or len(queries) != len(splits['all']['fold1_dev']):
        raise ValueError('Incomplete development inputs')
    return papers, queries


def cached(texts, encoder, folder):
    import numpy as np
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    key = digest(['cls-512-v1', encoder.hashes, texts])
    file = path / (key+'.npz')
    if not file.exists():
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        x = encoder.encode([texts[i] for i in order])[np.argsort(order)]
        if not np.isfinite(x).all():
            raise ValueError('Invalid dense representation')
        with file.open('xb') as out:
            np.savez(out, x=x, checksum=sha256(x.tobytes()).hexdigest(), key=key)
    with np.load(file, allow_pickle=False) as data:
        x = data['x']
        if data['key'].item()!=key or len(x)!=len(texts) or sha256(x.tobytes()).hexdigest()!=data['checksum'].item():
            raise ValueError('Embedding cache mismatch')
        return x


if __name__=='__main__':
    papers, queries = dev(sys.argv[1])
    selected = sorted({q for q, _, _ in queries} | {x for _, _, pairs in queries for x, _ in pairs})
    print(cached([papers[i]['title'] for i in selected], Encoder(*sys.argv[2:4]), sys.argv[4]).shape)
