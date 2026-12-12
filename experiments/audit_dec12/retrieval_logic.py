"""Development replay with all known sources per query, one endpoint or both."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import re
import sys

import numpy as np
import onnxruntime as ort
from rank_bm25 import BM25Okapi
from scipy.stats import rankdata
from tokenizers import Tokenizer


ROOT = Path(__file__).resolve().parents[2]


def encode(model, tokenizer, docs, queries):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    session = ort.InferenceSession(str(model), options, providers=['CPUExecutionProvider'])
    tok = Tokenizer.from_file(str(tokenizer))
    tok.enable_padding()
    tok.enable_truncation(max_length=512)
    def vectors(texts):
        batches = []
        for i in range(0,len(texts),8):
            rows = tok.encode_batch(texts[i:i+8])
            inputs = {k:np.asarray([getattr(r,v) for r in rows], dtype=np.int64)
                      for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),
                                  ('token_type_ids','type_ids')]}
            x = session.run(None,inputs)[0][:,0,:]
            batches.append(x/np.linalg.norm(x,axis=1,keepdims=True))
        return np.vstack(batches)
    prefix = 'Represent this sentence for searching relevant passages: '
    return vectors([prefix+q for q in queries]) @ vectors(docs).T


def metrics(scores, truth, ids):
    # Fixed OpenAlex ID breaks ties independently of input row order.
    top = np.lexsort((ids,-scores))
    ranks = np.flatnonzero(np.isin(top,list(truth)))+1
    discounted = lambda x: (1/np.log2(1+x)).sum()
    return [1/ranks[0],np.mean(ranks<=5),discounted(ranks)/discounted(np.arange(1,len(ranks)+1))]


def main(model,tokenizer):
    source = ROOT/'data/units_v2_selection.json'
    baseline = json.loads((ROOT/'experiments/phase2/pilot/benchmark.json').read_text())['manifest']
    for k,p in dict(source=source,model=model,tokenizer=tokenizer).items():
        if hashlib.sha256(p.read_bytes()).hexdigest()!=baseline[k]:
            raise ValueError('Input digest mismatch: '+k)
    units = json.loads(source.read_text())['positives']
    docs = [r['paper']['title']+' '+r['paper']['abstract'] for r in units]
    ids = np.array([r['paper']['id'] for r in units])
    assert len(set(ids))==len(units)
    groups = {}
    for mode in ['both','first','second']:
        truth = defaultdict(set)
        for j,u in enumerate(units):
            query = {'both':u['a']+' '+u['b'],'first':u['a'],'second':u['b']}[mode]
            truth[query].add(j)
        groups[mode] = truth
    queries = sorted({q for g in groups.values() for q in g})
    dense = encode(model,tokenizer,docs,queries)
    tokenize = lambda text: re.findall(r'\w+',text.lower())
    bm = BM25Okapi([tokenize(d) for d in docs])
    sparse = np.stack([bm.get_scores(tokenize(q)) for q in queries])
    fusion = sum(1/(60+rankdata(-arr,axis=1)) for arr in [sparse,dense])
    methods = dict(bm25=sparse,bge=dense,rrf60=fusion)
    rng = np.random.default_rng(20261212)
    out = {}
    for mode,truth in groups.items():
        draws = rng.integers(0,len(truth),(10000,len(truth)))
        stats = {}
        for method,arr in methods.items():
            x = np.array([metrics(arr[queries.index(q)],relevant,ids) for q,relevant in truth.items()])
            if method=='bm25':
                base = x
            delta = x-base
            stats[method] = dict(zip(['mrr','recall5','ndcg'],x.mean(axis=0),strict=True))
            stats[method]['delta_vs_bm25_ci'] = np.percentile(delta[draws].mean(axis=1),[2.5,97.5],axis=0).T.tolist()
        out[mode] = dict(queries=len(truth),multi_source=sum(len(s)>1 for s in truth.values()),metrics=stats)
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
