"""Offline composer. Declarative inputs only. No study state or retrieval ranking required."""
from collections import defaultdict
from hashlib import sha256
from itertools import combinations, product
import json
import math
import operator
import re

# Coordinates: power, area, temperature interval, velocity, time.
DIM = {'1':(0,0,0,0,0),'W':(1,0,0,0,0),'W/m2':(1,-1,0,0,0),
       'Wh/m2':(1,-1,0,0,1),'degC':(0,0,1,0,0),'m/s':(0,0,0,1,0),
       'W/m2/K':(1,-1,-1,0,0),'W/m2/K/(m/s)':(1,-1,-1,-1,0),
       '1/K':(0,0,-1,0,0),'K':(0,0,1,0,0),'h':(0,0,0,0,1),
       'W/h':(1,0,0,0,-1),'Wh':(1,0,0,0,1)}
OPS = {'+':operator.add,'-':operator.sub,'*':operator.mul,'/':operator.truediv}
VERB = re.compile(r'\b(reduc\w*|lower\w*|decreas\w*|enhanc\w*|rais\w*|increas\w*|boost\w*)\b',re.I)


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def mentions(text, vocabulary):
    matches = []
    for key,aliases in vocabulary.items():
        for alias in aliases:
            for m in re.finditer(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',text,re.I):
                matches.append((m.start(),m.end(),key))
    return sorted(matches,key=lambda x:(x[0],-x[1]))


def extract(source,cfg):
    text = source['excerpt']
    subjects = mentions(text,cfg['actions'])
    objects = mentions(text,{k:v.get('names',[]) for k,v in cfg['variables'].items()})
    forms = []
    for start,end,key in objects:
        before = text[:start]
        if re.search(r'\b(not|never|no|without|failed to|unclear|unrelated)\b',before,re.I):
            continue
        verbs = list(VERB.finditer(before))
        if not verbs:
            continue
        verb = verbs[-1]
        eligible = [s for s in subjects if s[1]<=verb.start()]
        if not eligible or verb.start()-eligible[-1][1]>190 or start-verb.end()>65:
            continue
        # Never silently carry the subject over another sentence.
        s = eligible[-1]
        if re.search(r'[.!?]\s',text[s[1]:start]):
            continue
        if len({x[2] for x in eligible})!=1:
            continue
        sign = -1 if verb.group().lower().startswith(('reduc','lower','decreas')) else 1
        forms.append(dict(action=s[2],variable=key,sign=sign,source=source['id'],
                          span=[s[0],end],trigger=verb.group(),scope=source['scope'],
                          hash=digest(source),status='inferred from selected excerpt'))
    return forms


def expression(tree, lookup):
    if isinstance(tree,str):
        return lookup(tree)
    op,left,right = tree
    x,dx = expression(left,lookup)
    y,dy = expression(right,lookup)
    if op in ('+','-'):
        if dx!=dy:
            raise ValueError('Incompatible dimensions')
        dim = dx
    else:
        dim = tuple((a+b if op=='*' else a-b) for a,b in zip(dx,dy,strict=True))
    return OPS[op](x,y),dim


class Model:
    def __init__(self,cfg):
        self.cfg = cfg
        self.target = cfg['objective']['variable']
        self.direction = cfg['objective']['direction']
        self.vars = cfg['variables']
        self.params = cfg['parameters']
        self.models = {m['out']:m for m in cfg['models']}
        if len(self.models)!=len(cfg['models']) or self.vars.keys() & self.params.keys():
            raise ValueError('Ambiguous model bindings')
        self.inputs = {k:v['base'] for k,v in self.vars.items() if 'base' in v}
        if self.inputs.keys() & self.models.keys() or self.direction not in (-1,1):
            raise ValueError('Invalid input or direction')
        self.paths = defaultdict(list)
        self.baseline = self.run({},trace=True)[self.target]

    def run(self,changes,trace=False):
        if changes.keys()-self.inputs.keys():
            raise ValueError('Cannot intervene on unmapped variable')
        values = {}
        def resolve(key,stack=()):
            if key in stack:
                raise ValueError('Cyclic dependency')
            if key in self.params:
                p = self.params[key]
                return p['value'],DIM[p['unit']]
            expected = DIM[self.vars[key]['unit']]
            if key in self.inputs:
                v = self.inputs[key]+changes.get(key,0)
                low,high = self.cfg['bounds'][key]
                if not low<=v<=high:
                    raise ValueError('Outside model domain: '+key)
                if trace:
                    self.paths[key].append([key,*reversed(stack)])
            else:
                rule = self.models[key]
                v,dim = expression(rule['expression'],lambda k:resolve(k,stack+(key,)))
                if dim!=expected:
                    raise ValueError('Output unit mismatch: '+key)
            if not math.isfinite(v):
                raise ValueError('Nonfinite result')
            values[key] = v
            return v,expected
        resolve(self.target)
        return values

    def gain(self,changes):
        return self.direction*(self.run(changes)[self.target]-self.baseline)


def generate(cfg,sources):
    model = Model(cfg)
    grouped = defaultdict(lambda:defaultdict(list))
    atoms,unresolved = [],[]
    if len({d['id'] for d in sources})!=len(sources):
        raise ValueError('Duplicate source')
    for source in sources:
        found = extract(source,cfg)
        if not found:
            unresolved.append(source['id'])
        for atom in found:
            key = atom['variable']
            atom['paths'] = model.paths.get(key,[])
            atoms.append(atom)
            if atom['paths']:
                grouped[atom['action']][key].append(atom)

    def variants(action):
        terms = grouped[action]
        keys = sorted(terms)
        for signs in product(*(sorted({a['sign'] for a in terms[k]}) for k in keys)):
            yield {k:s for k,s in zip(keys,signs,strict=True)}

    def scenarios(action,variant):
        for sizes in product(*(cfg['variables'][k]['step'] for k in variant)):
            yield {k:n*variant[k] for k,n in zip(variant,sizes,strict=True)}

    results = []
    for n in (1,2):
        for actions in combinations(sorted(grouped),n):
            for variants_ in product(*(variants(a) for a in actions)):
                evidence = sorted({atom['source'] for a,v in zip(actions,variants_,strict=True)
                                   for k,s in v.items() for atom in grouped[a][k] if atom['sign']==s})
                changed = sorted(set().union(*variants_))
                opposing = [k for k in changed if len({v.get(k) for v in variants_ if k in v})>1]
                rows = []
                for changes in product(*(scenarios(a,v) for a,v in zip(actions,variants_,strict=True))):
                    combined = {k:sum(d.get(k,0) for d in changes) for k in changed}
                    stress = cfg.get('stress',{})
                    for levels in product(*stress.values()):
                        perturb = dict(zip(stress,levels,strict=True))
                        trial = {k:combined.get(k,0)+perturb.get(k,0) for k in set(combined)|set(perturb)}
                        gains = [model.gain(d) for d in changes]
                        joint = model.gain(trial)
                        rows.append(dict(actions=changes,stress=perturb,isolated=gains,gain=joint,
                                         interaction=joint-sum(gains) if not any(levels) else None))
                base = [row for row in rows if not any(row['stress'].values())]
                if not base:
                    raise ValueError('Stress grid must include zero')
                best = max(base,key=lambda r:r['gain'])
                worst = min(rows,key=lambda r:r['gain'])
                rescue = [r for r in base if n==2 and min(r['isolated'])<0<r['gain']]
                wins = [r for r in base if n==2 and r['gain']>max(0,*r['isolated'])+1e-9]
                # Prefer an informative contrast. Retain contrary predictions.
                example = max(rescue or wins or base,key=lambda r:r['gain'])
                adverse = min((r for r in rows if r['actions']==example['actions']),key=lambda r:r['gain'])
                cid = digest([actions,variants_])[:12]
                results.append(dict(id=cid,actions=actions,roles=variants_,sources=evidence,
                                    opposing_inputs=opposing,inputs=changed,grid_size=len(rows),
                                    nominal_count=len(base),rescue_count=len(rescue),beats_each_count=len(wins),
                                    gain_range=[worst['gain'],max(r['gain'] for r in rows)],
                                    best_nominal=best,example=example,stress_contrast=adverse,
                                    positive_interaction=sum(r['interaction']>1e-9 for r in base),
                                    negative_interaction=sum(r['interaction']< -1e-9 for r in base),
                                    experimental_arms=['control',*actions]+(['joint'] if n==2 else []),
                                    counterevidence=[a['source'] for a in atoms if a['action'] in actions
                                                     and (not a['paths'] or a['source'] not in evidence)]))
    return dict(config=digest(cfg),source_hash=digest(sources),baseline=model.baseline,
                goal=cfg['objective'],atoms=atoms,unresolved=unresolved,proposals=results,
                by_interaction=sorted([x['id'] for x in results if x['positive_interaction']]),
                by_rescue=sorted([x['id'] for x in results if x['rescue_count']]),
                by_nominal_gain=[x['id'] for x in sorted(results,key=lambda x:-x['best_nominal']['gain'])])


if __name__=='__main__':
    import sys
    from pathlib import Path
    print(json.dumps(generate(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),indent=2,sort_keys=True))
