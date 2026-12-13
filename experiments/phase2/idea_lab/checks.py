"""Reopen the third slot to find an evaluation instead of accepting the nearest sentence."""
from pathlib import Path
import json
import re
import sys

from portfolio import overlap, signature

METHOD = r'\b(we (?:introduce|use|propose|develop|present|design|formulate|integrate)|this (?:study|paper|research) (?:introduces|uses|proposes|develops|presents|integrates)|using (?:a|the)|based on a)\b'
CHECK = r'\b(benchmark\w*|case study|measurements?|measured|measuring|simulat\w*|dataset\w*|randomized|baseline\w*|trials?|field data|observations?)\b'


def reopen(data):
    a = {x['id']:x for x in data['atoms']}
    candidates = []
    for p in data['proposals']['typed']:
        i,j,old = p['atoms']
        x,y = a[i],a[j]
        if not set(x['tags'])&{'gap','problem','limitation','constraint'}:
            continue
        if not re.search(METHOD,y['text'],re.I) or overlap(x['text'],y['text'])>=.65:
            continue
        for k,z in a.items():
            if z['truncated'] or not re.search(CHECK,z['text'],re.I):
                continue
            if len({x['work'],y['work'],z['work']})<3:
                continue
            bridge = sorted(signature(y['text'])&signature(z['text'])-set('research study approach using scientific paper methods based methods system'.split()))
            if not bridge or overlap(y['text'],z['text'])>=.65:
                continue
            candidates.append(dict(atoms=[i,j,k],old=old,bridge=bridge,
                                   test=f"Under «{x['text']}» test the transfer of «{y['text']}» using the evaluation setting suggested by «{z['text']}»."))
    return candidates


if __name__=='__main__':
    results = {}
    for case in ['self','heat']:
        for part in ['early','all']:
            folder = Path(sys.argv[1])/case
            rows = reopen(json.loads((folder/(part+'.json')).read_text()))
            (folder/(part+'_checks.json')).write_text(json.dumps(rows))
            results[case+'_'+part] = dict(count=len(rows),top=[{k:v for k,v in r.items() if k!='test'} for r in rows[:5]])
    print(json.dumps(results,indent=2))
