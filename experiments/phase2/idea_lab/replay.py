"""Counterfactual replay. Keep the candidate set fixed. Assign no novelty labels."""
from collections import Counter
from pathlib import Path
import json
import sys


def replay(earlier, current, budget=5):
    def works(row):
        return {s.rsplit(':',1)[0] for s in row['atoms']}
    def slate(rows, previous):
        selected = []
        pairs = set()
        def pair(p):
            return frozenset(s.rsplit(':',1)[0] for s in p['atoms'][:2])
        def priority(p):
            return (pair(p) in previous,-p['score'])
        for row in sorted(rows,key=priority):
            if pair(row) in pairs:
                continue
            pairs.add(pair(row))
            selected.append(row)
            if len(selected)==budget:
                break
        return selected,pairs
    _,past = slate(earlier,set())
    first,recent = slate(current,set())
    def measure(memo, page=False):
        group,keys = slate(current,memo)
        if page:
            group,keys = slate([p for p in current if frozenset(s.rsplit(":",1)[0] for s in p["atoms"][:2]) not in recent],set())
        return dict(paths=[p['atoms'] for p in group],prior_pairs=len(keys & past),
                    repeated_first_page=len(keys & recent),
                    distinct_sources=len(set().union(*(works(p) for p in first+group))),
                    kinds=dict(Counter(p['relations'][0][0] for p in group)),
                    mean_score=sum(p['score'] for p in group)/len(group) if group else None)
    return dict(no_memory=measure(set()),pagination=measure(set(),True),historical=measure(past),
                historical_plus_first_page=measure(past|recent))


if __name__=='__main__':
    runs = {}
    for case in ['heat','self']:
        folder = Path(sys.argv[1])/case
        runs[case] = replay(*(json.loads((folder/(part+'.json')).read_text())['proposals']['typed']
                              for part in ['early','all']))
    print(json.dumps(runs,indent=2))
