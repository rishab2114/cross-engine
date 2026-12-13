"""Independent numerical checks with published pvlib implementations."""
import json
from itertools import product
from pathlib import Path

import pvlib
from scipy.optimize import brentq
from compose import Model

HERE = Path(__file__).resolve().parent


def power(air,wind,flux,u0=25.,u1=6.84,gamma=-.004):
    temp = pvlib.temperature.faiman(flux,air,wind,u0,u1)
    return float(pvlib.pvsystem.pvwatts_dc(flux,temp,400,gamma))


def verify():
    cfg = json.loads((HERE/'pv.json').read_text())
    receipt = json.loads((HERE/'results.json').read_text())
    model = Model(cfg)
    ctrl = power(32,2,800)
    errors = [abs(ctrl-receipt['baseline'])]
    checks = {}
    for proposal in receipt['proposals']:
        actions = proposal['example']['actions']
        def evaluate(actions,delta=0):
            return power(32+sum(x.get('air',0) for x in actions),2+sum(x.get('wind',0) for x in actions),800+delta)
        singles = [evaluate([a]) for a in actions]
        for value,expected in zip(singles,proposal['example']['isolated'],strict=True):
            errors.append(abs(value-ctrl-expected))
        for name in ('best_nominal','example','stress_contrast'):
            example = proposal[name]
            errors.append(abs(evaluate(example['actions'],example['stress']['flux'])-ctrl-example['gain']))
        for delta in proposal['break_even'].values():
            if delta is not None:
                errors.append(abs(evaluate(actions,delta)-ctrl))
        if len(actions)!=2 or evaluate(actions)<=max(singles):
            continue
        best = max(singles)
        def diff(x,actions=actions,best=best):
            return evaluate(actions,-x)-best
        threshold = brentq(diff,0,80) if diff(80)<0 else None
        if abs(proposal['margin_over_best_single']-diff(0))>1e-8:
            raise AssertionError('Single intervention comparison')
        predicted = proposal['break_even_vs_single'].get('flux')
        if threshold is not None and (predicted is None or abs(predicted+threshold)>1e-8):
            raise AssertionError('Threshold disagreement')
        margins = []
        for u0,u1,gamma in product([20.,25.,30.],[5.,6.84,9.],[-.005,-.004,-.002]):
            def calc(changes,u0=u0,u1=u1,gamma=gamma):
                return power(32+sum(x.get('air',0) for x in changes),
                             2+sum(x.get('wind',0) for x in changes),800,u0,u1,gamma)
            margins.append(calc(actions)-max(calc([a]) for a in actions))
        checks[proposal['id']] = dict(over_best_W=diff(0),flux_loss_to_tie_best_W_m2=threshold,
                                      parameter_cases_winning=sum(m>0 for m in margins),
                                      parameter_margin_range=[min(margins),max(margins)])
    for a,w,f in product([20,28,30,32,34,40],[.2,1,1.5,2,2.5,3,4],[500,720,760,792,800,1000]):
        errors.append(abs(model.run(dict(air=a-32,wind=w-2,flux=f-800))['dc']-power(a,w,f)))
    if max(errors)>1e-8:
        raise AssertionError('Power disagreement')
    return dict(pvlib=pvlib.__version__,comparisons=len(errors),max_error_W=max(errors),pairs=checks)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
