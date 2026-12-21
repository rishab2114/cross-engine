from pathlib import Path
from interfaces import read_data,load,digest
from assembly import save
import sys

def packet(base,binding):
 rows,docs=read_data(base/'build/propositions.json',base/'../../composition_2b/design.json')
 index={x['uid']:x for x in load(binding/'domain/index.json')}
 selected=[r for r in rows if r['proposed_role']=='unknown' and index[r['uid']]['triples']]
 if len(selected)!=45:raise ValueError('unexpected selection')
 cards=[]
 for i,r in enumerate(sorted(selected,key=lambda x:x['uid'])):
    p=r['predicate'];a,b=p['start'],p['end'];s=r['parent']['start'];e=r['parent']['end']
    raw=docs[r['work']]['abstract']
    print(i,raw[s:a]+'['+raw[a:b]+']'+raw[b:e])
    cards.append(dict(code=digest('review-v1/'+r['uid']),abstract=raw,title=docs[r['work']]['title'],focus=[a,b],parent=[s,e],work=r['work'],uid=r['uid']))
 save(Path('cards.json'),cards)
if __name__=='__main__':packet(*map(Path,sys.argv[1:]))
