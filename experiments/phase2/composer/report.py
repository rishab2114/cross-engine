"""Render the actual portfolio and rerun controls without a model service."""
import json
from pathlib import Path
from experiment import run

ROOT = Path(__file__).resolve().parent


def controls(cfg,sources,r):
    before = {p['id'] for p in r['proposals']}
    return dict(no_effect_records=len(run(cfg,[])['proposals']),
                direct_effects_on_objective=sum(x['variable']==cfg['objective']['variable'] for x in r['atoms']),
                singles=sum(len(x['actions'])==1 for x in r['proposals']),all=len(before),
                removed_by_omitting_source={s['id']:sorted(before-{p['id'] for p in
                    run(cfg,[q for q in sources if q['id']!=s['id']])['proposals']}) for s in sources})


def render(r,sources):
    index = {s['id']:s for s in sources}
    proposals = {p['id']:p for p in r['proposals']}
    text = ['# Generated intervention portfolio','',
            'Conditional model outputs only. Inputs are illustrative changes, not measured treatment effects. '
            'Ranking uses the margin over the best single action at the displayed grid point. '
            'Selected points can be optimistic. See the complete grid summaries and the source scopes.','']
    order = r['by_advantage_over_single']
    for cid in order+[k for k in r['by_nominal_gain'] if k not in order]:
        p = proposals[cid]
        text += ['## '+' + '.join(p['actions'])+' · '+cid,'',p['hypothesis'],'']
        if len(p['actions'])>1:
            text += [f"Joint improvement over both single actions in {p['beats_each_count']} of {p['nominal_count']} nominal settings. "
                     f"Positive interaction in {p['positive_interaction']}.",'']
        text += ['**Evidence and qualification**','']
        for key in p['sources']+p['counterevidence']:
            item = index[key]
            role = 'Input' if key in p['sources'] else 'Competing or unmapped evidence'
            text += [f"- {role} [{key}](https://doi.org/{item['doi']}) — {item['scope']}"]
        text += ['','**Proposed test**','',
                 'Compare '+', '.join(p['experimental_arms'])+'. Record '+', '.join(p['test']['measure'])+
                 '. Match '+', '.join(p['test']['controls'])+'. '+p['test']['rejection'],'']
        for field,heading in [('break_even','control'),('break_even_vs_single','best single intervention')]:
            for k,v in p.get(field,{}).items():
                if v is not None:
                    text += [f"Break-even change in {k} versus {heading} at this setting is {v:.3f} in the input unit.",'']
    return '\n'.join(text)


if __name__=='__main__':
    cfg,sources = [json.loads((ROOT/f).read_text()) for f in ['pv.json','sources.json']]
    report = run(cfg,sources)
    (ROOT/'controls.json').write_text(json.dumps(controls(cfg,sources,report),indent=2))
    print(render(report,sources),end="")
