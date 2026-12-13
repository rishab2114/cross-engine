"""Post hoc alternatives over the same generated paths. No proposal is deleted."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import re
import sys


def signature(text):
    return set(re.findall(r"[a-z]{4,}",text.lower()))-set("this that with from have paper".split())


def overlap(a,b):
    x,y = signature(a),signature(b)
    return len(x&y)/max(1,min(len(x),len(y)))


def variants(data, budget=5):
    atoms = {a['id']:a for a in data['atoms']}
    rows = data['proposals']['typed']
    def works(p):
        return frozenset(atoms[i]['work'] for i in p['atoms'])
    def redundant(p):
        return any(overlap(atoms[i]['text'],atoms[j]['text'])>=.65
                   for i,j in combinations(p['atoms'],2))
    def eligible(p):
        a,b,c = [atoms[i] for i in p['atoms']]
        return (not redundant(p) and 'method' in b['tags'] and
                set(a['tags']) & {'gap','constraint','limitation','problem','complement'} and
                set(c['tags']) & {'design','finding'} and p['second_bridge'])
    def choose(portfolio):
        used,seen,chosen = Counter(),set(),[]
        while len(chosen)<budget:
            options = [(used[op] if portfolio else 0,n,op) for n,p in enumerate(rows)
                       if works(p) not in seen and eligible(p) for op,_ in p['relations']]
            if not options:
                break
            _,n,op = min(options)
            seen.add(works(rows[n]))
            chosen.append(dict(rows[n],selected=op))
            used[op]+=1
        return chosen
    def summary(group):
        return dict(n=len(group),sources=len(set().union(*(works(p) for p in group))),
                    distinct_triples=len({works(p) for p in group}),
                    repeated_evidence=sum(redundant(p) for p in group),
                    roles=[p.get('selected',p['relations'][0][0]) for p in group],
                    mean_score=sum(p['score'] for p in group)/len(group) if group else None,
                    paths=[p['atoms'] for p in group])
    return {name:summary(group) for name,group in
            [('original',rows[:budget]),('checked',choose(False)),('balanced',choose(True))]}


if __name__=='__main__':
    results = {}
    for case in ['self','heat']:
        for part in ['early','all']:
            data = json.loads((Path(sys.argv[1])/case/(part+'.json')).read_text())
            results[case+'_'+part] = variants(data)
    print(json.dumps(results,indent=2))
