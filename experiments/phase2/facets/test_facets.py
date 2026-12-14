import numpy as np
import pytest
from index import Index, VIEWS, views
from dense import Encoder


def papers():
    return [dict(id='M',title='First',abstract=['We used regression.', 'We found a delay.'],
                 pred_labels=['method_label','result_label']),
            dict(id='F',title='Second',abstract=['Regression remains uncertain.'],
                 pred_labels=['result_label'])]


def test_roles_and_persistence(tmp_path):
    ix = Index(papers())
    path = tmp_path/'test'
    ix.save(path)
    copy = Index.load(path)
    for name in VIEWS:
        assert np.allclose(ix.matrices[name].toarray(),copy.matrices[name].toarray())
    assert copy.search('regression','method')[0]['id']=='M'
    assert copy.search('regression','finding')[0]['id']=='F'
    assert copy.search('regression','finding')[0]['positions']==[0]
    assert copy.search('regression','constraint')==[]
    assert copy.search('outofvocabulary','method')==[]
    with pytest.raises(FileExistsError):
        ix.save(path)


def test_bad_metadata():
    with pytest.raises(ValueError):
        views(dict(papers()[0],pred_labels=[]))
    with pytest.raises(ValueError):
        Index(papers()*2)


def test_model_binding(tmp_path):
    enc = Encoder.__new__(Encoder)
    enc.hashes = ['a','b']
    enc.encode = lambda texts: np.ones((len(texts),2),dtype=float)/np.sqrt(2)
    path = tmp_path/'index'
    ix = Index(papers())
    ix.save(path)
    enc.build(papers(),path)
    assert len(enc.search(ix,path,'regression','method',5))==1
    assert enc.search(ix,path,'regression','mechanism',5)==[]
    enc.hashes = ['other']
    with pytest.raises(ValueError):
        enc.search(ix,path,'regression','method',5)


def test_combined_keeps_paper_only_matches():
    ix = Index(papers())
    assert not ix.search('regression','mechanism')
    results = ix.search('regression','mechanism',combine=True)
    assert len(results)==2
    assert all(r['facet_cosine']==0 and not r['passages'] for r in results)
    assert not ix.search('unknownword','mechanism',combine=True)


def test_keywords_survive_roundtrip(tmp_path):
    rows = papers()
    rows[0]['keywords'] = ['heliostat']
    ix = Index(rows)
    ix.save(tmp_path/'index')
    copy = Index.load(tmp_path/'index')
    assert copy.search('heliostat', 'concept')[0]['id'] == 'M'
    assert not copy.search('heliostat', 'paper')


@pytest.mark.parametrize('file', ['index.json', 'method.npz'])
def test_swapped_rows_rejected(tmp_path, file):
    import json
    from scipy.sparse import save_npz
    ix = Index(papers())
    folder = tmp_path/'index'
    ix.save(folder)
    target = folder/file
    if file == 'index.json':
        data = json.loads(target.read_text())
        data['records'].reverse()
        target.write_text(json.dumps(data))
    else:
        save_npz(target, ix.matrices['method'][[1, 0]])
    with pytest.raises(ValueError, match='integrity'):
        Index.load(folder)


def test_dense_provenance(tmp_path):
    enc = Encoder.__new__(Encoder)
    enc.hashes = ['a','b']
    enc.encode = lambda texts: np.ones((len(texts), 2))
    folder = tmp_path/'index'
    ix = Index(papers())
    ix.save(folder)
    with pytest.raises(ValueError):
        enc.build(papers()[::-1], folder)
    enc.build(papers(), folder)
    with pytest.raises(ValueError):
        enc.search(Index(papers()[::-1]), folder, 'sensor', 'method', 5)
    with (folder/'dense.npz').open('ab') as out:
        out.write(b'changed')
    with pytest.raises(ValueError):
        enc.search(ix, folder, 'sensor', 'method', 5)
