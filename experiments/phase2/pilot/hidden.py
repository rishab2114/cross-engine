"""New development protocol. Never writes into factorial or runs against held-out units."""
import json
import math
from pathlib import Path
import random

import numpy as np
from scipy.stats import rankdata


def pools(g, pairs, size, seed, matched):
    known = {frozenset(pair) for pair in pairs}
    rng = random.Random(seed)
    for a,b in sorted(set(pairs)):
        if a not in g.vocab or b not in g.vocab or not g.is_novel_pair(a,b):
            yield a,b,None,"ineligible"
            continue
        alternatives = [c for c in sorted(g.vocab) if g.is_novel_pair(a,c)
                        and frozenset((a,c)) not in known]
        if matched:
            alternatives = [c for c in alternatives if g.home_field(c)==g.home_field(b)
                            and abs(math.log2(g.df[c]/g.df[b])) <= 1]
        if len(alternatives)<size-1:
            yield a,b,None,"insufficient"
            continue
        candidates = [b]+rng.sample(alternatives,size-1)
        rng.shuffle(candidates)
        yield a,b,candidates,"ok"


def score(engine,a,pool):
    g = engine.graph
    vec = engine.C[engine.cidx[a]]
    cos = np.array([vec @ engine.C[engine.cidx[c]] for c in pool])
    path = np.array([g.path_score(a,c)[0] for c in pool])
    return dict(cosine=cos, path=path, dissimilarity=-cos,
                popularity=np.array([g.df[c] for c in pool]),
                fusion=rankdata(cos)+rankdata(path))


def evaluate(values, target):
    ranks = np.arange(1+sum(values>values[target]), 1+sum(values>=values[target]))
    return dict(rr=float((1/ranks).mean()), hit10=float((ranks<=10).mean()),
                ndcg=float((1/np.log2(1+ranks)).mean()), tied=len(ranks))


if __name__=='__main__':
    from discovery.engine import Engine
    root = Path(__file__).resolve().parents[3]
    units = json.loads((root/'data/units_v2_selection.json').read_text())['positives']
    pairs = [(u['a'].lower(),u['b'].lower()) for u in units if u['window']=='post2019']
    import hashlib
    corpus = root/'data/corpus.jsonl'
    with corpus.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=json.loads((root/'data/corpus_manifest.json').read_text())['sha256']:
            raise ValueError("Unverified historical corpus")
    engine = Engine([json.loads(line) for line in corpus.read_text().splitlines()])
    for matched in (False,True):
        for seed in (20261212,20261213,20261214):
            for a,b,pool,status in pools(engine.graph,pairs,501,seed,matched):
                result = dict(a=a,b=b,pool=pool,status=status,matched=matched,seed=seed)
                if pool:
                    result["metrics"] = {k:evaluate(v,pool.index(b)) for k,v in score(engine,a,pool).items()}
                print(json.dumps(result))
