import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from extract import dedup, extract
from link import search


def edge(n,x,y,sign=1,kind="effect",flags=()):
    return dict(id=str(n),work=n,source=x,target=y,kind=kind,sign=sign,
                quote="query",flags=flags,verb=kind)


def paths(atoms,threshold=None,**kwargs):
    vec = {t:np.array([1.,0.]) for a in atoms for t in (a['source'],a['target'],'query')}
    return search(atoms,vec,'query',threshold,**kwargs)


def test_variable_depth():
    rows = [edge(i,str(i),str(i+1),-1) for i in range(5)]
    assert not any(len(p['ids'])==5 for p in paths(rows))
    assert next(p for p in paths(rows,depth=5) if len(p['ids'])==5)['sign']==-1
    assert len(paths(rows,limit=2))==2


def test_safeguards():
    a = edge(1,'x','y')
    for b in [edge(1,'y','z'),edge(2,'y','x'),edge(2,'y','z',flags=['negation'])]:
        assert not paths([a,b])
    assert not any(p['ids']==['1','2'] for p in paths([edge(1,'x','5 kg'),edge(2,'5 mg','z')],.8))
    p = paths([a,edge(2,'y','z'),edge(3,'x','y',-1)])
    assert p[0]['counterexamples']==['3']


def test_multiple_users():
    items = [edge(1,'tool','claim',0,'make'),edge(2,'verifier','claim',0,'check'),
             edge(3,'analyzer','statement',0,'use')]
    assert len(paths(items))==1
    p = next(p for p in paths(items,.8) if len(p['ids'])==3)
    assert p['sign'] is None and p['links'][1]['mapping']=='suggested'


def test_parser():
    spacy = pytest.importorskip('spacy')
    pytest.importorskip('en_core_web_sm')
    nlp = spacy.load('en_core_web_sm')
    row = dict(id="1",title="Storage",url="source",abstract="Cooling reduces demand. Demand is reduced by cooling. Cooling does not reduce demand.")
    result = list(extract(row,nlp(row['abstract'])))
    assert [(a['source'],a['target'],a['sign']) for a in result]==[('cooling','demand',-1)]*3
    assert result[-1]['flags']==['negation']
    assert len(dedup([row,dict(row,id="2",title="Other",url="other")])[0])==1


def test_review_version():
    from link_review import annotate
    p = dict(ids=['a','b','c'])
    atoms = {k:dict(raw_sha256='v1') for k in p['ids']}
    entry = dict(sources=[['a','v1'],['b','v1']],issue='unmatched roles')
    assert annotate(p,atoms,[entry])['prior_reviews']==[entry]
    atoms['b']['raw_sha256']='v2'
    assert not annotate(p,atoms,[entry])['prior_reviews']


def test_comparison():
    from link import comparisons
    items = [edge(1,'a','output',0,'make'),edge(2,'b','output',0,'make'),
             edge(3,'test','output generation',0,'check')]
    assert len(comparisons(items))==1
    items[2]['flags']=['uncertain']
    assert comparisons(items)==[]
