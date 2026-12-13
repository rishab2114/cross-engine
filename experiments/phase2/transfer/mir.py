"""MIR development-only hidden-source comparison. Publish no raw text."""
import csv
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
from rank_bm25 import BM25Okapi
from scipy.stats import rankdata
from sklearn.metrics import ndcg_score

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'audit_dec12'))


def prepare(path):
    docs, queries, labels = {}, {}, defaultdict(set)
    with path.open() as f:
        for row in csv.DictReader(f):
            q,d = row['actual_ids'],row['cited_paper_id']
            question = re.split(r'(?<=[.!?])\s+',row['proposal'].strip(),maxsplit=1)[0]
            if queries.setdefault(q,question)!=question or docs.setdefault(d,row['cited_paper_abstracts'])!=row['cited_paper_abstracts']:
                raise ValueError('Conflicting text')
            labels[q,d].add(int(row['inspirational']))
    return docs,queries,labels


def fingerprint(text,patterns):
    return np.array([bool(re.search(r'\b(?:'+p+r')\b',text,re.I)) for p in patterns],float)


def similarity(x,y):
    dot = x@y.T
    norm = np.linalg.norm(x,axis=1)[:,None]*np.linalg.norm(y,axis=1)
    return np.divide(dot,norm,out=np.zeros_like(dot),where=norm>0)


def rank(queries,docs,model,tok):
    from retrieval_logic import encode
    # Coarse action and input/output-role abstractions. No training from relevance.
    mechanisms = ['match\\w*|align\\w*|similarity|compar\\w*','rank\\w*|retriev\\w*|search',
        'predict\\w*|forecast\\w*|estimat\\w*','generat\\w*|synthesi\\w*|produc\\w*',
        'extract\\w*|detect\\w*|identif\\w*','classif\\w*|categor\\w*|label\\w*',
        'adapt\\w*|transfer\\w*|generaliz\\w*','translat\\w*|convert\\w*|transform\\w*',
        'attent\\w*|weight\\w*','optimi\\w*|minimiz\\w*|maximiz\\w*',
        'cluster\\w*|group\\w*','represent\\w*|encod\\w*|embed\\w*']
    structure = ['sequence\\w*|time series|ordered','pairs?|binary|two','graphs?|network structure|nodes?|edges?',
        'tree\\w*|hierarch\\w*','multiple|multi\\w*|many','latent|hidden|unobserved',
        'noisy|noise|uncertain\\w*','sparse|limited|low.resource','constraints?|bounded|restrictions?',
        'parallel|simultaneous|joint\\w*','probabil\\w*|distribution\\w*','iterat\\w*|recurr\\w*']
    def features(patterns):
        return similarity(*[np.stack([fingerprint(s,patterns) for s in texts]) for texts in (queries,docs)])
    def tokens(t):
        return re.findall(r'\w+',t.lower())
    bm = BM25Okapi([tokens(d) for d in docs])
    lexical = np.stack([bm.get_scores(tokens(q)) for q in queries])
    dense = encode(model,tok,docs,queries)
    mech,struct = features(mechanisms),features(structure)
    def fuse(*args):
        return sum(1/(60+rankdata(-x,axis=1)) for x in args)
    return dict(bm25=lexical,bge=dense,rrf=fuse(lexical,dense),mechanism=mech,
                structure=struct,all_views=fuse(lexical,dense,mech,struct))


def evaluate(scores,qs,ids,labels,pure):
    rows = []
    for i,q in enumerate(qs):
        keep = [j for j,d in enumerate(ids) if not pure or len(labels.get((q,d),()))<2]
        y = np.array([1 in labels.get((q,ids[j]),()) for j in keep],int)
        if not y.any():
            continue
        hard = [k for k,j in enumerate(keep) if labels.get((q,ids[j]))=={0}]
        row = dict(query=q,positives=int(y.sum()),negatives=len(hard))
        for name,matrix in scores.items():
            s = matrix[i,keep]
            # Ties broken by stable candidate ID, independently of query labels.
            order = np.argsort(-s,kind='stable')
            ranks = np.flatnonzero(y[order])+1
            wins = None
            if hard:
                diff = s[y==1,None]-s[hard]
                wins = float(((diff>0)+0.5*(diff==0)).mean())
            row[name]=[float(np.mean(ranks<=5)),float(1/ranks[0]),
                       float(ndcg_score(y[None,:],s[None,:],k=10)),wins]
        rows.append(row)
    draws = np.random.default_rng(20261213).integers(0,len(rows),(10000,len(rows)))
    summary = {}
    for name in scores:
        x = np.array([r[name][:3] for r in rows])
        diff = x-np.array([r['bm25'][:3] for r in rows])
        hard = [r[name][3] for r in rows if r['negatives']]
        summary[name] = dict(recall5=x[:,0].mean(),mrr=x[:,1].mean(),ndcg10=x[:,2].mean(),
                             hard_wins=np.mean(hard) if hard else None,
                             delta_ci_vs_bm25=np.percentile(diff[draws].mean(axis=1),[2.5,97.5],axis=0).T.tolist())
    return dict(n=len(rows),excluded=len(qs)-len(rows),hard_queries=sum(r['negatives']>0 for r in rows),
                metrics=summary,rows=rows)


def main(path,model,tok):
    docs,queries,labels = prepare(path)
    ids,qs = sorted(docs),sorted(queries)
    scores = rank([queries[q] for q in qs],[docs[d] for d in ids],model,tok)
    return dict(hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (path,model,tok)},
                proposals=len(qs),candidates=len(ids),mixed=sum(len(v)>1 for v in labels.values()),
                any_positive=evaluate(scores,qs,ids,labels,False),pure=evaluate(scores,qs,ids,labels,True))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2))
