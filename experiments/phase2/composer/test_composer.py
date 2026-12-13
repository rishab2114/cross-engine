import json
from pathlib import Path
from copy import deepcopy

import pytest
from adapter import adapt
from compose import extract, Model, generate
from experiment import run

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE/'pv.json').read_text())
DOCS = json.loads((HERE/'sources.json').read_text())


def test_replay_and_all_paths():
    out = run(CFG,DOCS)
    assert json.loads(json.dumps(out)) == json.loads((HERE/'results.json').read_text())
    assert {p['id'] for p in out['proposals']}=={p['id'] for p in json.loads((HERE/'abstract_audit.json').read_text())['proposals']}
    assert len(out['proposals'])==14
    assert 'f24' in out['unresolved']
    assert not next(x for x in out['atoms'] if x['source']=='f30')['paths']
    for atom in out['atoms']:
        source = next(d for d in DOCS if d['id']==atom['source'])
        assert atom['trigger'] in source['excerpt'][slice(*atom['span'])]


def test_scope_and_sign():
    r = run(CFG,DOCS)
    actions = [p for p in r['proposals'] if p['actions']==('canopy','wind catcher')]
    assert len(actions)==2
    cold = next(p for p in actions if p['roles'][0]['air']==-1)
    assert 'f34' in cold['counterevidence']
    assert cold['break_even_vs_single']['flux']==pytest.approx(-2.21134,abs=1e-4)
    assert cold['stress_contrast']['gain']<0<cold['example']['gain']
    assert cold['beats_each_count']==9
    assert cold['positive_interaction']==27


@pytest.mark.parametrize('text', ['Trees do not reduce wind speed.', 'Trees have no effect on wind speed.',
                                   'Trees are present. Fans increase wind speed.',
                                   'Trees and wind catchers reduce wind speed.'])
def test_abstain(text):
    assert not extract(dict(id='x',excerpt=text,scope='test'),CFG)


def test_units_cycles_and_bounds():
    with pytest.raises(ValueError):
        Model(CFG).run({'wind':-10})
    bad = deepcopy(CFG)
    bad['variables']['flux']['unit']='Wh/m2'
    with pytest.raises(ValueError):
        Model(bad)
    bad = deepcopy(CFG)
    bad['models'][1]['expression']='dc'
    with pytest.raises(ValueError):
        Model(bad)


def test_generic_second_domain():
    # Constructed operational example, no PV variable names or coefficients.
    cfg = dict(objective=dict(variable='energy',direction=-1,label='energy per batch'),
               actions={'sleep mode':['sleep mode'],'batching':['batching']},
               variables=dict(power=dict(names=['power draw'],base=20,unit='W',step=[2],scope='constant demand'),
                              time=dict(names=['runtime'],base=4,unit='h',step=[1],scope='per batch'),
                              energy=dict(unit='Wh')),
               parameters={},bounds=dict(power=[0,100],time=[0,10]),controls=[],
               models=[dict(id='product',out='energy',expression=['*','power','time'])])
    docs = [dict(id='s',excerpt='Sleep mode reduces power draw.',scope='equipment'),
            dict(id='b',excerpt='Batching decreases runtime.',scope='process')]
    combined = next(p for p in run(cfg,docs)['proposals'] if len(p['actions'])==2)
    assert combined['example']['gain']==26
    assert combined['example']['interaction']==-2
    assert combined['margin_over_best_single']==6
    assert len(generate(cfg,docs[:1])['proposals'])==1


def test_duplicate_resolution():
    a = dict(title='Example',abstract='Trees reduce wind speed.',id='a')
    records,skipped = adapt([a,dict(a,id='b',doi='10.1/abc')])
    assert len(records)==len(skipped)==1
    assert records[0]['work']=='b'
