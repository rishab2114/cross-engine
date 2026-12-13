import csv
import json
from pathlib import Path
import numpy as np
import pytest

from followup import predictions
from memory import connect,record,recall,seed
from mir import evaluate
from review import prepare,check
from schedule import compatibility,enumerate_optimum,grid

HERE = Path(__file__).resolve().parent


def test_conflicting_unobserved_and_stale():
    db = connect(':memory:')
    args = ('claim',{'time':'slot'},{'source':'v1'})
    assert recall(db,*args)['status']=='unresolved'
    record(db,*args,'hypothesis',{'id':1})
    assert recall(db,*args)['status']=='unresolved'
    record(db,*args,'supported',{'id':2})
    assert recall(db,*args)['status']=='supported'
    stale = recall(db,*args[:2],{'source':'v2'})
    assert stale['status']=='unresolved' and len(stale['stale'])==2
    assert not recall(db,'claim',{'time':'week'},args[2])['records']
    record(db,*args,'refuted',{'id':3})
    assert recall(db,*args)['status']=='conflict'
    db.execute("UPDATE episodes SET outcome='supported' WHERE outcome='refuted'")
    with pytest.raises(ValueError):
        recall(db,*args)


def test_repeat_import():
    db = connect(':memory:')
    first = seed(db)
    assert first==seed(db) and sum(first.values())==22


def test_compatibility_and_portfolio():
    assert compatibility({})['status']=='unknown'
    assert compatibility({'parallel_allowed':False})['status']=='incompatible'
    proposal = json.loads((HERE/'schedule.json').read_text())['proposal']
    assert set(proposal['typed_order'])==set(proposal['graph_free'])
    assert len(proposal['candidates'])==4


def test_independent_grid():
    for a in range(1,8):
        for b in range(1,8):
            for r in range(10):
                for ordered in [True,False]:
                    base,cap,early,joint = [enumerate_optimum(a,b,t,c,ordered)
                                            for t,c in [(r,1),(r,2),(0,1),(0,2)]]
                    assert cap+early-base-joint==predictions(a,b,r,ordered)['typed']


def test_graph_replay():
    pytest.importorskip('gffs.sched')
    assert grid()==json.loads((HERE/'schedule.json').read_text())['evaluation']


def test_labels():
    scores = dict(bm25=np.array([[1,2,0],[2,0,1]]))
    labels = {('u','a'):{0,1},('u','b'):{0},('u','c'):{1},('v','a'):{0}}
    args = (scores,['u','v'],['a','b','c'],labels)
    assert evaluate(*args,False)['metrics']['bm25']['hard_wins']==0
    pure = evaluate(*args,True)
    assert pure['n']==1 and pure['rows'][0]['positives']==1


def test_ungraded_packets(tmp_path):
    path = tmp_path/'blind'
    prepare(path)
    with pytest.raises(ValueError):
        check(path)
    with pytest.raises(FileExistsError):
        prepare(path)
    for file in path.glob('*.csv'):
        with file.open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows)==8 and all(not row['interest'] for row in rows)
