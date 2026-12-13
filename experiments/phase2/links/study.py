from collections import Counter
import json
from pathlib import Path
import sys
import time

from extract import clean, dedup, extract
from link import search, comparisons

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'facets'))
from dense import Encoder


def run(case,folder,nlp,model):
    start = time.monotonic()
    rows = json.loads((folder/(case+'.json')).read_text())
    ref = json.loads((HERE.parent/'idea_lab'/(case+'_receipt.json')).read_text())
    q = ref['all']['question']
    docs,excluded = dedup(rows)
    items = [a for p,doc in zip(docs,nlp.pipe([clean(r['abstract']) for r in docs]),strict=True)
             for a in extract(p,doc)]
    words = sorted({q}|{a[k] for a in items for k in ('quote','source','target')},key=lambda x:(len(x),x))
    vectors = dict(zip(words,model.encode(words),strict=True))
    receipt = dict(question=q,excluded=excluded,documents=len(docs),model=model.hashes,
                   parser=nlp.meta['version'],roles=Counter(a['kind'] for a in items),
                   retained=sum(not a['flags'] for a in items),relations=len(items))
    receipt["comparisons"] = comparisons(items)
    for threshold in [None,.80,.85,.90]:
        rows = search(items,vectors,q,threshold)
        (folder/f"{case}_paths_{threshold}.json").write_text(json.dumps(rows))
        receipt[str(threshold)] = dict(counts=Counter(len(p["ids"]) for p in rows),
            top=[next((p for p in rows if len(p["ids"])==n),None) for n in (2,3,4)])
    (folder/f"{case}_atoms.json").write_text(json.dumps(items))
    receipt["seconds"] = time.monotonic()-start
    return receipt


if __name__=='__main__':
    import spacy
    folder = Path(sys.argv[1])
    nlp = spacy.load("en_core_web_sm",disable=["ner"])
    model = Encoder(*sys.argv[2:4])
    print(json.dumps({k:run(k,folder,nlp,model) for k in ["self","heat"]},indent=2))
