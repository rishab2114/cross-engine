"""Sensitivity grid for the constructed E01 hypothesis, without fitting a predictor."""
from collections import Counter
import copy
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'recheck'))
import replay


def run():
    base = replay.load('e01/instance.json')
    results = []
    for first in range(7):
        for limit in range(4,10):
            instance = copy.deepcopy(base)
            instance['breaks'] = [t for t in range(instance['horizon']) if (t-first)%7 in (0,1)]
            assert instance['lags'][-1] == ['D','B',-6]
            instance['lags'][-1][-1] = -limit
            outcomes = {}
            with patch.object(replay,'load',return_value=instance):
                for name,args in dict(neither=(0,0), calendar=(1,0), lag=(0,1), joint=(1,1)).items():
                    try:
                        outcomes[name] = replay.optimum(*args)['makespan']
                    except ValueError as exc:
                        if str(exc) != 'infeasible':
                            raise
                        outcomes[name] = None
            delta = None
            if None not in outcomes.values():
                delta = outcomes['joint']-outcomes['calendar']-outcomes['lag']+outcomes['neither']
            results.append(dict(first=first,limit=limit,interaction=delta,**outcomes))
    assert next(r for r in results if r['first']==5 and r['limit']==6)['interaction']==3
    return dict(counts=Counter(r['interaction'] for r in results),grid=results)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
