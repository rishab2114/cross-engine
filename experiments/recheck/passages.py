"""Known-paper retrieval only. Do not use as a discovery benchmark."""
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer

source = Path(__file__).resolve().parents[2] / 'data/units_v2_selection.json'
units = json.loads(source.read_bytes())['positives']
assert len({u['paper']['id'] for u in units}) == len(units)
abstracts = [u['paper']['abstract'] for u in units]
queries = [u['a']+' '+u['b'] for u in units]
titles = [u['paper']['title'] for u in units]
tf = TfidfVectorizer(stop_words='english').fit(abstracts+titles)
q = tf.transform(queries)
scores = {k:(q @ tf.transform(text).T).toarray() for k,text in
          [('title', titles), ('abstract', abstracts)]}
spans = []
for i, text in enumerate(abstracts):
    sentences = list(re.finditer(r'\S.*?(?:[.!?](?=\s)|$)', text, re.S))
    for j, match in enumerate(sentences):
        spans.append((i, match.span(), (sentences[max(0,j-1)].start(),
                                        sentences[min(len(sentences)-1,j+1)].end())))
receipts = {}
for k, col in [('sentence',1), ('context',2)]:
    pieces = [abstracts[s[0]][slice(*s[col])] for s in spans]
    similarities = (q @ tf.transform(pieces).T).toarray()
    best = np.full((len(units), len(units)), -1.)
    chosen = np.zeros(best.shape, dtype=int)
    for j, (i, *_) in enumerate(spans):
        better = similarities[:,j] > best[:,i]
        best[better,i] = similarities[better,j]
        chosen[better,i] = j
    scores[k] = best
    receipts[k] = [dict(uid=u['uid'], paper=u['paper']['id'],
                        offsets=spans[chosen[i,i]][col]) for i,u in enumerate(units)]

# Expected metrics for uniformly random ordering within exact score ties.
def metrics(row, i):
    ranks = np.arange(1+sum(row > row[i]), 1+sum(row >= row[i]))
    return np.array([(1/ranks).mean(), (ranks <= 5).mean(),
                     (1/np.log2(1+ranks)).mean()])

scores['rank_fusion'] = rankdata(scores['abstract'],axis=1)+rankdata(scores['context'],axis=1)
m = {k: np.stack([metrics(row,i) for i,row in enumerate(v)]) for k,v in scores.items()}
rng = np.random.default_rng(20261212)
idx = rng.integers(len(units), size=(10000,len(units)))
summary = {}
for k, values in m.items():
    delta = (values-m['abstract'])[:,0]
    summary[k] = dict(zip(['mrr','recall5','ndcg'],values.mean(axis=0)))
    summary[k]['delta_mrr_ci'] = np.percentile(delta[idx].mean(axis=1),[2.5,97.5]).tolist()
print(json.dumps(dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                      n=len(units), spans=len(spans), summary=summary, targets=receipts),indent=2))
