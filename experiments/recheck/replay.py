"""Offline, selection-only sensitivity and independent E01 enumeration."""
import collections
import json
from pathlib import Path

import numpy as np
from scipy.stats import rankdata, spearmanr

ROOT = Path(__file__).resolve().parents[1] / 'phase2'


def load(path):
    return json.loads((ROOT / path).read_text())


def association(pos, neg):
    rows = pos + neg
    c, g, p = [np.array([r[k] for r in rows]) for k in ('cosine', 'path_score', 'popularity')]
    n = len(pos)

    def auc(x):
        return (rankdata(x)[:n].sum() - n*(n+1)/2)/(n*len(neg))

    anchors = [a for a, count in collections.Counter(r['a'] for r in pos).items()
               if count == 1 and sum(r['a'] == a for r in neg) == 1]
    wins = {}
    for k in ['cosine', 'path_score']:
        wins[k] = np.mean([next(r[k] for r in pos if r['a'] == a) >
                           next(r[k] for r in neg if r['a'] == a) for a in anchors])
    return dict(n=[n, len(neg)], cosine=auc(c), path=auc(g), popularity=auc(p),
                fusion=auc(rankdata(c)+rankdata(g)), rho=spearmanr(c, g).statistic,
                unique_anchors=len(anchors), strict_wins=wins)


def recovery(rows):
    rng = np.random.default_rng(20261212)
    # Resample whole anchors, preserving repeated targets within each anchor.
    a = np.array([r['a'] for r in rows])
    keys, idx = np.unique(a, return_inverse=True)
    counts = rng.multinomial(len(keys), np.ones(len(keys))/len(keys), size=10000)[:, idx]
    baseline = 1/np.array([r['rank_cosine'] for r in rows])
    out = dict(n=len(rows), anchors=len(keys))
    for k in rows[0]:
        if not k.startswith('rank_'):
            continue
        x = np.array([r[k] for r in rows])
        delta = 1/x-baseline
        ci = np.percentile((counts @ delta)/counts.sum(axis=1), [2.5, 97.5])
        out[k[5:]] = dict(mrr=np.mean(1/x), recall10=np.mean(x <= 10),
                          recall50=np.mean(x <= 50), delta=delta.mean(), ci=ci.tolist())
    return out


def optimum(calendar, maximum):
    inst = load('e01/instance.json')
    tasks = list(inst['activities'].items())
    lags = [(i,j,d) for i,j,d in inst['lags'] if maximum or d >= 0]
    starts = {}
    for horizon in range(1, inst['horizon']+1):
        work = [t for t in range(horizon) if not calendar or t not in inst['breaks']]
        capacity = [inst['capacity']]*horizon

        def feasible(index):
            if index == len(tasks):
                return True
            task, params = tasks[index]
            for offset in range(len(work)-params['d']+1):
                slots = work[offset:offset+params['d']]
                if min(capacity[t] for t in slots) < params['r']:
                    continue
                starts[task] = slots[0]
                if all(starts[j]-starts[i] >= d for i,j,d in lags if i in starts and j in starts):
                    for t in slots:
                        capacity[t] -= params['r']
                    if feasible(index+1):
                        return True
                    for t in slots:
                        capacity[t] += params['r']
                del starts[task]
            return False

        if feasible(0):
            return dict(makespan=horizon, starts=starts)
    raise ValueError('infeasible')


def main():
    trace = load('trace/results.json')['rows']
    pos, neg = [trace[k]['post2019'] for k in ('positives','mismatched')]
    rows = load('factorial/results.json')['windows']['post2019']['rows']
    def key(r):
        return r['a'], r['b']

    assert list(map(key, pos)) == list(map(key, rows))
    def eligible(r):
        a,b = key(r)
        return not r['direct'] and a not in b and b not in a

    assert all(map(eligible, neg))
    clean = [r for r in pos if eligible(r)]
    subset = [r for r,p in zip(rows,pos) if eligible(p)]
    unique = list({key(r): r for r in clean}.values())
    # Preserve the first stored draw for repeated pairs.
    first = list({key(r): r for r in reversed(subset)}.values())
    result = dict(excluded=[key(p) for p in pos if not eligible(p)],
                  association=association(pos, neg), eligible_auc=association(clean, neg),
                  distinct_auc=association(unique, neg), original=recovery(rows),
                  eligible=recovery(subset), distinct=recovery(first))
    result['schedules'] = {}
    for name, args in dict(full=(1,1), no_calendars=(0,1), no_max_lags=(1,0), neither=(0,0)).items():
        answer = optimum(*args)
        assert answer['makespan'] == load('e01/evaluation.json')[name]['makespan']
        result['schedules'][name] = answer
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
