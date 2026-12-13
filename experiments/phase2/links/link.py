"""Explore distinct-source signed paths and fan-out to proposed users and evaluators."""
import math
import re

import numpy as np


def strata(text):
    return re.findall(r"\d+(?:\.\d+)?|\b(?:kg|mg|km|cm|m|s|ms|day|year|kwh|kw|w|percent)\b",text.lower())


def search(atoms,vectors,question,threshold=.80,depth=4,limit=10000):
    if depth<2 or limit<1:
        raise ValueError("Require depth >= 2 and positive path budget")
    usable = [a for a in atoms if not a['flags']]
    def cosine(x,y):
        return float(np.clip(vectors[x]@vectors[y],-1,1))
    def match(x,y):
        if x==y:
            return ("exact",1.)
        if strata(x)!=strata(y):
            return None
        if threshold is not None:
            score = cosine(x,y)
            if score>=threshold:
                return ("suggested",score)
    edges = {}
    for a in usable:
        for b in usable:
            if a['work']==b['work']:
                continue
            if a['kind']==b['kind']=='effect':
                slot = b['source']
            elif a['kind']=='make' and b['kind'] in ('check','use'):
                slot = b['target']
            else:
                continue
            m = match(a['target'],slot)
            if m:
                edges.setdefault(a['id'],[]).append((b,dict(left=a['target'],right=slot,
                    mapping=m[0],cosine=m[1],role=b['kind'])))
    results = []
    def visit(path,maps):
        if len(results)>=limit:
            return
        if maps:
            first,last = path[0],path[-1]
            signed = first['kind']=='effect'
            sign = math.prod(a['sign'] for a in path) if signed else None
            if signed:
                target = last['target']
                claim = f"If the effects transfer, {first['source']} would {'increase' if sign>0 else 'decrease'} {target}."
                test = "Compare endpoint change with control, then hold each mediator fixed in turn."
            else:
                claim = f"Route {first['target']} from {first['source']} to " + " and ".join(
                    f"{b['source']} ({b['verb']} {b['target']})" for b in path[1:])
                test = "Compare against the original inputs at equal cost. Hold out sources and measure invalid outputs."
            conflicts = [b["id"] for b in usable for a in path if a['sign'] and b['sign']==-a['sign']
                         and (a['source'],a['target'])==(b['source'],b['target'])]
            results.append(dict(ids=[a["id"] for a in path],links=maps,claim=claim,sign=sign,
                counterexamples=conflicts,test=test,
                relevance=sum(cosine(question,a['quote']) for a in path)/len(path)))
        if len(path)==depth:
            return
        fan = path[0]['kind']=='make'
        for b,m in edges.get(path[0 if fan else -1]['id'],[]):
            if any(a['work']==b['work'] for a in path):
                continue
            if fan and maps and b['id']<=path[-1]['id']:
                continue
            if not fan and b['target'] in {a['source'] for a in path}:
                continue
            visit(path+[b],maps+[m])
            if len(results)>=limit:
                break
    for a in usable:
        visit([a],[])
    results.sort(key=lambda p:-p['relevance'])
    return results


def comparisons(atoms):
    """Two different sources proposing the same nominal output and a third discussing its evaluation."""
    rows = []
    makers = [a for a in atoms if a['kind']=='make' and not a['flags']]
    checks = [a for a in atoms if a['kind']=='check' and not a['flags']]
    for i,a in enumerate(makers):
        for b in makers[:i]:
            if a['target']!=b['target'] or a['source']==b['source']:
                continue
            for c in checks:
                if len({x['work'] for x in [a,b,c]})!=3:
                    continue
                if c['target'] not in (a['target'],a['target']+' generation'):
                    continue
                rows.append(dict(ids=[x['id'] for x in (a,b,c)],output=a['target'],
                    arms=[a['source'],b['source']],evaluation=c['target'],
                    warning="Shared output only. Confirm distinct implementations, compatible data and a usable evaluation.",
                    design="Blind the source labels and compare at matched input and output budgets on unseen tasks."))
    return rows
