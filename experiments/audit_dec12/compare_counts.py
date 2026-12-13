"""Side-by-side sensitivity on completed analysis receipts only. Never writes study files."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from discovery import analysis as a
from signed_rank import count_contrast


def compare(doc):
    if doc.get('status', 'complete' if doc.get('qset')=='pilot' else None) != 'complete' or doc.get('n_unjudged') != 0:
        raise ValueError('Need a complete analysis')
    rates = doc['per_question']
    keys = sorted(rates['G'])
    if len(keys) != {'main':40,'pilot':2}[doc['qset']] or any(sorted(rates[m])!=keys for m in a.METHODS):
        raise ValueError('Incomplete or inconsistent question panel')
    rows = {}
    for left,right in [a.PRIMARY,*a.KEY_SECONDARY,*a.OTHER_SECONDARY]:
        x,y = [np.array([rates[m][k] for k in keys]) for m in (left,right)]
        counts = count_contrast(x,y)
        current = a.paired_test(x,y)
        name = left+'_vs_'+right
        rows[name] = dict(count=counts,rate={k:current[k] for k in counts})
    family = [l+'_vs_'+r for l,r in a.OTHER_SECONDARY]
    for mode in ['rate','count']:
        adjusted = a.holm([rows[k][mode]['p'] for k in family])
        for k,p in zip(family,adjusted,strict=True):
            rows[k][mode]['p_holm'] = p
    for k,row in rows.items():
        field = 'p_holm' if k in family else 'p'
        row['decision_changed'] = (row['rate'][field]<a.ALPHA)!=(row['count'][field]<a.ALPHA)
    return rows


if __name__=='__main__':
    raw = Path(sys.argv[1]).read_bytes()
    print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(),sensitivity=compare(json.loads(raw))),indent=2))
