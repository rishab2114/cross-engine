import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import Discovery, atoms, unique
from portfolio import variants
from alien_random import random_subset_selection


def fixture():
    return [dict(id=str(i),title=f"Source {i}",abstract=text) for i,text in enumerate([
        "This method requires storage capacity under peak workload pressure. It may increase latency.",
        "We propose a method that provides storage capacity via caching.",
        "Experiments show caching can reduce latency.",
        "This approach does not reduce latency.",
        "Assume x = y + z. This remains unclear."])]


def test_spans():
    a,b = atoms(fixture()[0])
    assert b['qualified'] and b['text'] in a['context']
    assert not list(atoms(fixture()[3]))[0]['effects']
    assert 'equation' in list(atoms(fixture()[4]))[0]['tags']


def test_edges():
    d = Discovery(fixture(),"storage capacity caching latency")
    assert 'complement' in dict(d.edges(0,2))
    assert 'opposed directions' in dict(d.edges(1,3))
    assert d.search("storage","method")
    assert not d.search("storage","equation")
    paths = [d.proposal(p) for p in d.generate()]
    assert paths and all(len({s.split(':')[0] for s in p['atoms']})==3 for p in paths)
    assert variants(dict(atoms=d.a,proposals=dict(typed=paths)))['balanced']['n']


def test_dedup():
    assert len(list(unique(fixture()*2)))==5
    assert random_subset_selection(list(range(5)),3,13)==[2,4,3]


def test_reopen():
    from checks import reopen
    d = Discovery(fixture()+[dict(id="6",title="Evaluation",abstract="A caching benchmark measures performance.")],"caching")
    paths = [d.proposal(p) for p in d.generate()]
    assert any(p['atoms'][-1]=='6:0' for p in reopen(dict(atoms=d.a,proposals=dict(typed=paths))))


def test_memory():
    from replay import replay
    def row(i,j):
        return dict(atoms=[f"{i}:0",f"{j}:1","z:1"],score=1,relations=[("gap","shared")])
    result = replay([row(1,2)],[row(2,1),row(3,4)],1)
    assert result['no_memory']['prior_pairs']==1
    assert result['historical']['prior_pairs']==0
    assert result['historical']['paths'][0][0]=='3:0'
