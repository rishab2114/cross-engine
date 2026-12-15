"""Offline audit regressions. Never use the actual holdout or write measurement outputs."""
import json
from types import SimpleNamespace

import numpy as np
import pytest
from discovery import analysis, judge_eval, llm, main_run, manifest, retrieval_v2
from discovery.retrieval import Retriever


def test_explicit_field_is_a_hard_filter_even_when_k_exceeds_supply():
    r = Retriever.__new__(Retriever)
    r.docs = [{'id': 'W1', 'field': 'econ'}, {'id': 'W2', 'field': 'trans'}]
    r.bm25 = SimpleNamespace(get_scores=lambda _: np.array([1.,2.]))
    r.Z = np.eye(2)
    r.embed = lambda _: np.array([1.,0.])
    assert r.search('x', fields=['econ']) == [r.docs[0]]
    assert r.search('x', fields=['missing']) == []


@pytest.mark.parametrize('module',[judge_eval,retrieval_v2])
@pytest.mark.parametrize('changed',[0,1])
def test_modified_reference(module,changed,tmp_path,monkeypatch):
    files = [tmp_path/name for name in manifest.REFERENCES]
    for file in files:
        file.parent.mkdir(exist_ok=True)
        file.write_text('{"positives":[],"hard_negatives":[]}')
    monkeypatch.setattr(manifest,'MANIFEST',tmp_path/'manifest.json')
    monkeypatch.setattr(module,'SELECTION_FILE',files[0])
    monkeypatch.setattr(module,'HOLDOUT_FILE',files[1])
    manifest.freeze('J0','D',data=tmp_path)
    files[changed].write_text(files[changed].read_text()+' ')
    with pytest.raises(manifest.ManifestError):
        module.units('holdout')


@pytest.fixture
def sample(tmp_path,monkeypatch):
    for k in ('DATA','RESULTS'):
        monkeypatch.setattr(analysis,k,tmp_path)
    monkeypatch.setattr(llm,'JOBS',tmp_path)
    monkeypatch.setattr(analysis,'figures',lambda *args: None)
    monkeypatch.setattr(analysis,'cost',lambda: {})
    monkeypatch.setattr(analysis,'judge_agreement',lambda: None)
    monkeypatch.setattr(main_run,'require_complete_generation',lambda: {'n_ideas':2})
    (tmp_path/'questions.json').write_text(json.dumps({'main':[{'qid':'econ1'},{'qid':'tran1'}]}))
    ideas = [dict(qid=q,method='G',rank=1,a='alpha',b='beta') for q in ['econ1','tran1']]
    (tmp_path/'ideas_main.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in ideas))
    return tmp_path, [dict(r,hit=False) for r in ideas]


def test_provisional_cannot_replace_final(sample):
    folder, rows = sample
    (folder/'labelled_main.jsonl').write_text(json.dumps(rows[0])+'\n')
    final = folder/'analysis_main.json'
    final.write_text('preserve')
    result = analysis.run('main',provisional=True)
    assert final.read_text()=='preserve'
    assert 'PROVISIONAL' in result['status']
    assert (folder/'analysis_main_PROVISIONAL.json').exists()


@pytest.mark.parametrize('mode',['duplicate','changed','non_boolean'])
def test_same_length_corruption_rejected(sample,mode):
    folder, rows = sample
    if mode=='duplicate':
        rows[0]=rows[1]
    elif mode=='changed':
        rows[0]['a']='something else'
    else:
        rows[0]['hit']='false'
    (folder/'labelled_main.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    with pytest.raises(analysis.IncompleteLabels):
        analysis.run('main')


def test_unknown_window_is_not_a_negative(tmp_path,monkeypatch):
    monkeypatch.setattr(llm,'JOBS',tmp_path)
    (tmp_path/'leak_out').mkdir()
    (tmp_path/'leak_out'/'probe.json').write_text(json.dumps({'answers':[
        dict(item_id='pair',before_2020='yes',in_2020_2024='no')]}))
    probe = analysis.leakage([dict(pair_key='pair',method='G',hit=False,
                                   pre2020_match=True,post2019_match=None)])
    assert probe['in_2020_2024']['n_answered']==0
    assert probe['in_2020_2024']['n_unknown_truth']==1


def test_complete_inputs_and_sensitivity_plots(sample,monkeypatch):
    folder,rows=sample
    plots=[]
    monkeypatch.setattr(analysis,'figures',lambda rates,qids,dest: plots.append(dest))
    for suffix in ('','_S1','_S2','_U'):
        (folder/f'labelled_main{suffix}.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        assert analysis.run('main',suffix)['status']=='complete'
    assert len(set(plots))==4


def test_budget_retry_redacts_key(tmp_path,monkeypatch):
    from discovery import openalex as oa
    monkeypatch.setattr(oa,'CACHE',tmp_path)
    monkeypatch.setattr(oa,'COST_LOG',tmp_path/'cost')
    monkeypatch.setattr(oa,'_last_remaining_usd',None)
    monkeypatch.setattr(oa.time,'sleep',lambda _:None)
    monkeypatch.setattr(oa.requests,'get',lambda *a,**kw: SimpleNamespace(status_code=503,headers={}))
    with pytest.raises(RuntimeError) as err:
        oa.get('works',{'api_key':'fixture-secret'},retries=1)
    assert 'fixture-secret' not in str(err.value)


def test_unwritable_cost_receipt_blocks_progress(tmp_path,monkeypatch):
    from discovery import openalex as oa
    monkeypatch.setattr(oa,'COST_LOG',tmp_path)
    with pytest.raises(oa.BudgetExceeded):
        oa._log_cost('works',{},'0.01')
