import json,sys,hashlib
from collections import Counter
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from reader import Reader,gold
from contextual_vectors import Context
import numpy as np
import sklearn

train,dev,model,tok,cache=sys.argv[2:]
reader=Reader([json.loads(l) for l in open(train)],Context(model,tok,cache))
counts={'reader':Counter(),'union':Counter(),'union_fixed_count':Counter()}
for l in open(dev):
    d=json.loads(l)
    s=d['sentences']
    target=gold(d)
    neural,scores=reader.predict(s)
    prior,_=reader.dictionary.predict(s)
    spans={tuple(a[:2]):tuple(a) for a in list(prior)+list(neural)}
    pool=reader.score_pairs(s,sorted(spans.values()))
    full=[tuple(x) for sent in d["ner"] for x in sent]
    available=set(reader.score_pairs(s,sorted(full)))
    overlap={tuple(x[:2]) for x in full for y in full if x!=y and x[0]<=y[1] and y[0]<=x[1]}
    counts["reader"].update(oracle_pairs_available=len(available & target),overlapping_endpoint=sum(k[:2] in overlap or k[2:] in overlap for k in target))
    exact={tuple(x[:2]) for x in neural}
    for k in target:
        ends=[k[:2],k[2:]]
        hits=sum(x in exact for x in ends)
        partial=sum(any(x[0]<=y[1] and y[0]<=x[1] for y in exact) for x in ends)
        counts["reader"][f"exact_{hits}_overlap_{partial}"]+=1
    original={k for k,v in scores.items() if v>=.5}
    for name,pairs,proposed in [('reader',scores,original),('union',pool,{k for k,v in pool.items() if v>=.5}),('union_fixed_count',pool,set(sorted(pool,key=lambda k:(-pool[k],k))[:len(original)]))]:
        counts[name].update(reference=len(target),available=len(target & set(pairs)),possible=len(pairs),correct=len(target & proposed),predicted=len(proposed))
for v in counts.values():
    v['f1']=2*v['correct']/(v['reference']+v['predicted'])
print(json.dumps(dict(numpy=np.__version__,sklearn=sklearn.__version__,hashes=[hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in (train,dev,model,tok)],results=counts),indent=2))
