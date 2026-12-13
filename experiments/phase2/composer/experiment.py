"""Compose, perturb, test and produce a reviewable research question."""
import argparse
import json
from pathlib import Path
from adapter import adapt
from compose import digest, generate, Model


def threshold(model,example,variable,limit,reference=0):
    # Bracket a sign change between baseline and adverse condition.
    def evaluate(x):
        changes = {k:sum(a.get(k,0) for a in example['actions']) for k in model.inputs}
        changes[variable] += x
        return model.gain(changes)-reference
    left,right = 0.,limit
    if evaluate(left)*evaluate(right)>=0:
        return None
    for _ in range(55):
        mid = (left+right)/2
        if (evaluate(left)>0)==(evaluate(mid)>0):
            left = mid
        else:
            right = mid
    return (left+right)/2


def run(cfg,sources):
    model = Model(cfg)
    report = generate(cfg,sources)
    report['models'] = cfg['models']
    for x in report['proposals']:
        example = x['example']
        stress = x['stress_contrast']
        goal = cfg['objective']['label']
        unit = cfg['variables'][model.target]['unit']
        parts = []
        for action,inputs in zip(x['actions'],example['actions'],strict=True):
            inputs_text = ', '.join(f"{k} {n:+g} {cfg['variables'][k]['unit']}" for k,n in inputs.items())
            parts.append(f'{action} ({inputs_text})')
        x['hypothesis'] = ('If the mapped changes hold for '+ ' and '.join(parts)+
                           f", the model predicts a change in {goal} of {example['gain']*model.direction:+.3f} {unit} relative to control.")
        x['break_even'] = {k:threshold(model,example,k,v) for k,v in stress['stress'].items() if v}
        if len(example['actions'])>1:
            best = max(example['isolated'])
            x['margin_over_best_single'] = example['gain']-best
            x['break_even_vs_single'] = {k:threshold(model,example,k,v,best) for k,v in stress['stress'].items() if v}
            x['hypothesis'] += (f" Goal-directed margin over the stronger intervention alone: "
                                f"{x['margin_over_best_single']:+.3f} {unit}.")
        x['assumptions'] = ['Action effects add on the modeled inputs.',
                            'The excerpts transfer to these measurement conditions. Verify each with local observations.',
                            *[cfg['variables'][k]['scope'] for k in x['inputs']]]
        x['test'] = dict(arms=x['experimental_arms'],measure=x['inputs']+list(cfg.get('stress',{}))+[model.target],
                         controls=cfg.get('controls',[]),
                         rejection='First test input mapping separately. If matched, reject predicted direction when the uncertainty interval for the observed difference lies wholly on the opposite side of zero.')
    report['by_advantage_over_single'] = [x['id'] for x in sorted(
        [p for p in report['proposals'] if 'margin_over_best_single' in p],
        key=lambda x:-x['margin_over_best_single'])]
    return report


def abstract_audit(cfg,docs):
    records,skipped = adapt(docs)
    output = run(cfg,records)
    return dict(inputs=len(docs),duplicates=skipped,records=len(records),source_digest=digest(docs),
                documents=[dict(id=d['id'],doi=d.get('doi'),url=d.get('url'),sha=digest(d['abstract'])) for d in docs],
                atoms=output['atoms'],proposals=[dict(id=x['id'],sources=x['sources']) for x in output['proposals']])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('config',type=Path)
    parser.add_argument('records',type=Path)
    parser.add_argument('--abstracts',action='store_true')
    args = parser.parse_args()
    cfg,docs = [json.loads(p.read_text()) for p in (args.config,args.records)]
    if args.abstracts:
        docs,_ = adapt(docs)
    print(json.dumps(run(cfg,docs),indent=2,sort_keys=True))
