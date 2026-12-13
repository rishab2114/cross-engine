"""Generate local blinded worksheets. Keep key and raw judgments outside the repository."""
import csv
import json
from pathlib import Path
import secrets
import sys

HERE = Path(__file__).resolve().parent
FIELDS = ['mapping','assumptions','falsifiability','feasibility','originality','interest']


def prepare(folder):
    folder.mkdir(parents=True,exist_ok=False)
    proposal = json.loads((HERE/'schedule.json').read_text())['proposal']
    key = {}
    rows = []
    for example in proposal['candidates']:
        for formulation in ['base','conditional']:
            code = secrets.token_hex(10)
            key[code] = [example['domain'],formulation]
            mapping = example['mapping']
            prediction = ('For two independent equal-length jobs sharing one slot, jointly adding a slot and '
                          'moving the second release to zero saves min(duration, release delay) beyond additive savings.')
            if formulation=='conditional':
                prediction += (' For unequal durations a and b predict max(0,min(a,r)-max(0,a-b)) with release r. '
                               'If B must follow A, predict no interaction.')
            rows.append([code,example['domain'],json.dumps(mapping),json.dumps(example['assumptions']),
                         prediction,proposal['test'],*['']*len(FIELDS),'',''])
    (folder/'key.json').write_text(json.dumps(key))
    for reviewer in (1,2):
        secrets.SystemRandom().shuffle(rows)
        with (folder/f'reviewer{reviewer}.csv').open('x',newline='') as f:
            w = csv.writer(f)
            w.writerow(['code','domain','mapping_context','conditions','prediction','test',*FIELDS,'evidence','reason'])
            w.writerows(rows)


def check(folder):
    key = json.loads((folder/'key.json').read_text())
    panels = []
    for reviewer in (1,2):
        with (folder/f'reviewer{reviewer}.csv').open() as f:
            rows = list(csv.DictReader(f))
        if len(rows)!=len(key) or {r['code'] for r in rows}!=set(key):
            raise ValueError('Review inventory mismatch')
        if any(r[k] not in {'1','2','3','4','5','NA'} for r in rows for k in FIELDS):
            raise ValueError('Missing or invalid grade')
        if any(not r[k].strip() for r in rows for k in ['evidence','reason']):
            raise ValueError('Evidence and reasoning required')
        panels.append({r['code']:r for r in rows})
    return {k:{code:[panel[code][k] for panel in panels] for code in key} for k in FIELDS}


if __name__=='__main__':
    action,path = sys.argv[1:]
    if action=='prepare':
        prepare(Path(path))
    elif action=='check':
        print(json.dumps(check(Path(path))))
    else:
        raise ValueError('Use prepare or check')
