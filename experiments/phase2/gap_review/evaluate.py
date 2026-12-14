import sys,json,hashlib
from pathlib import Path
root=Path(sys.argv[1])/'experiments/phase2'
sys.path.insert(0,str(root/'links'))
import spacy
from study import Encoder,extract,dedup,clean,search,comparisons
from collections import Counter
docs,excluded=dedup(json.load(open('docs.json')))
questions=json.load(open('questions.json'))
nlp=spacy.load('en_core_web_sm',disable=['ner'])
atoms=[a for p in docs for a in extract(p,nlp(clean(p['abstract'])))]
encoder=Encoder(sys.argv[2],sys.argv[3])
texts=sorted(set(questions)|{a[k] for a in atoms for k in ['quote','source','target']},key=lambda x:(len(x),x))
vec=dict(zip(texts,encoder.encode(texts)))
out=dict(inputs=len(docs),excluded=excluded,encoder=encoder.hashes,roles=Counter(a['kind'] for a in atoms),flags=sum(bool(a['flags']) for a in atoms),comparisons=comparisons(atoms),runs={})
for t in [None,.8,.85,.9]:
 paths=search(atoms,vec,questions[0],t)
 out['runs'][str(t)]=dict(counts=Counter(len(p['ids']) for p in paths),top=[[p for p in search(atoms,vec,q,t)][:2] for q in questions])
json.dump(out,open('results.json','w'),indent=2)
json.dump(atoms,open('atoms.json','w'))
json.dump([dict(id=r['id'],title=r['title'],url=r['url'],sha256=hashlib.sha256(r['abstract'].encode()).hexdigest()) for r in json.load(open('docs.json'))],open('manifest.json','w'),indent=2)
