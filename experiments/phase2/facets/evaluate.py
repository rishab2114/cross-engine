"""CSFCube development-only pool reranking."""
import json
import sys
from pathlib import Path
from hashlib import sha256

import numpy as np
from sklearn.metrics import ndcg_score

from index import Index, fuse


def evaluate(root):
    source = root/'abstracts-csfcube-preds.jsonl'
    splits = json.loads((root/'evaluation_splits.json').read_text())
    corpus = [json.loads(line) for line in source.open()]
    ix = Index(dict(id=p['paper_id'],title=p['title'],abstract=p['abstract'],pred_labels=p['pred_labels'])
               for p in corpus)
    ids = {k:i for i,k in enumerate(ix.ids)}
    rows = []
    for task,facet in [('background','background'),('method','method'),('result','finding')]:
        pools = json.loads((root/f'test-pid2anns-csfcube-{task}.json').read_text())
        for q in splits[task]['fold1_dev']:
            key = q.rsplit('_',1)[0]
            pool = pools[key]
            targets = [ids[x] for x in pool['cands']]
            truth = np.array([pool['relevance_adju']])
            assert len(set(targets))==len(targets)
            idx = ids[key]
            def scores(view, targets=targets, idx=idx):
                m = ix.matrices[view]
                return (m[targets]@m[idx].T).toarray().ravel()
            m = ix.matrices[facet]
            missing = np.diff(m[targets].indptr)==0
            empty = m[idx].nnz==0
            paper,role = scores('paper'),scores(facet)
            fallback = np.where(missing|empty,paper,role)
            fusion = fuse(paper,role)
            row = dict(query=q,task=task,n=len(targets),missing=int(missing.sum()),empty=bool(empty))
            for name,s in dict(paper=paper,facet=role,fallback=fallback,fusion=fusion).items():
                row[name] = ndcg_score(truth,s[None,:],k=10)
                keep = np.array(targets)!=idx
                row[name+'_no_self'] = ndcg_score(truth[:,keep],s[None,keep],k=10)
            rows.append(row)
    assert {r['query'] for r in rows}==set(splits['all']['fold1_dev'])
    summary = {}
    rng = np.random.default_rng(20261213)
    for task in ['background','method','result','all']:
        group = [r for r in rows if r['task']==task or task=='all']
        stats = dict(n=len(group),missing_queries=sum(r['empty'] for r in group),
                     missing_candidates=sum(r['missing'] for r in group),candidates=sum(r['n'] for r in group))
        keys,inv = np.unique([r['query'].split('_')[0] for r in group],return_inverse=True)
        stats['distinct_queries'] = len(keys)
        weights = rng.multinomial(len(keys),np.ones(len(keys))/len(keys),size=10000)[:,inv]
        for name in [k+suffix for k in ('paper','facet','fallback','fusion') for suffix in ('','_no_self')]:
            base = 'paper_no_self' if name.endswith('_no_self') else 'paper'
            delta = np.array([r[name]-r[base] for r in group])
            stats[name] = dict(ndcg10=float(np.mean([r[name] for r in group])),
                               delta_ci=np.percentile((weights@delta)/weights.sum(axis=1),[2.5,97.5]).tolist())
        summary[task] = stats
    return dict(source=sha256(source.read_bytes()).hexdigest(),papers=len(ids),summary=summary,rows=rows)


if __name__=='__main__':
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
