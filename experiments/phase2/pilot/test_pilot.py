import numpy as np
from hidden import pools, evaluate
from composition import compose


class Graph:
    df = dict(a=4,b=5,c=3,d=17,e=6,f=7,g=5)
    vocab = set(df)

    def home_field(self,c):
        return int(c=='g')

    def is_novel_pair(self,a,c):
        return a!=c and c!='e'


def test_hidden():
    rows = list(pools(Graph(),[('a','b'),('a','e'),('a','b')],3,42,True))
    assert len(rows)==2 and set(rows[0][2])==set('bcf')
    assert rows[1][-1]=='ineligible'
    assert next(pools(Graph(),[('a','b')],4,42,True))[-1]=='insufficient'
    assert list(pools(Graph(),[('a','b')],3,42,True))[0][2]==rows[0][2]


def test_ties():
    assert evaluate(np.ones(20),0)['hit10']==0.5


def test_portfolio():
    d=compose()
    assert sorted(d['typed'])==d['graph_free']
    assert len(d['candidates'][d['typed'][0]]['nodes'])==3
