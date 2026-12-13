"""Offline evidence ledger. Only explicitly requested imports. No ranking feedback."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent


def connect(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS episodes (
        id TEXT PRIMARY KEY, question TEXT NOT NULL, context TEXT NOT NULL,
        evidence TEXT NOT NULL, outcome TEXT NOT NULL, record TEXT NOT NULL)""")
    return db


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False).encode()).hexdigest()


def record(db,question,context,evidence,outcome,details):
    if outcome not in {'hypothesis','supported','refuted','uncertain'}:
        raise ValueError('Unknown evidence type')
    if not all((question,context,evidence,details)):
        raise ValueError('Require scope, provenance and details')
    key = digest([question,context,evidence,outcome,details])
    db.execute('INSERT OR IGNORE INTO episodes VALUES(?,?,?,?,?,?)',
               (key,question,digest(context),digest(evidence),outcome,
                json.dumps(dict(context=context,evidence=evidence,details=details),sort_keys=True)))
    return key


def recall(db,question,context,evidence):
    rows = db.execute('SELECT id,evidence,outcome,record FROM episodes WHERE question=? AND context=? ORDER BY id',
                      (question,digest(context))).fetchall()
    current = []
    stale = []
    for key,h,state,raw in rows:
        obj = json.loads(raw)
        if digest([question,obj['context'],obj['evidence'],state,obj['details']])!=key or digest(obj['evidence'])!=h or digest(obj['context'])!=digest(context):
            raise ValueError('Corrupt evidence')
        if h==digest(evidence):
            current.append(dict(id=key,outcome=state,**obj))
        else:
            stale.append(key)
    outcomes = {row['outcome'] for row in current}
    status = 'unresolved'
    if {'supported','refuted'}<=outcomes:
        status = 'conflict'
    elif 'refuted' in outcomes:
        status = 'refuted'
    elif 'supported' in outcomes and 'uncertain' not in outcomes:
        status = 'supported'
    return dict(status=status,records=current,stale=stale)


def seed(db):
    def source(name):
        raw = (HERE/name).read_bytes()
        return json.loads(raw),dict(file=name,sha256=hashlib.sha256(raw).hexdigest())
    s,ref = source('schedule.json')
    for arm,group in s['evaluation']['results'].items():
        context = dict(model='two job MILP',arm=arm)
        q = 'Does min(d,r) predict every interaction in this grid?'
        record(db,q,context,ref,'hypothesis',dict(rule='min(d,r)'))
        record(db,q,context,ref,'refuted' if group['violations'] else 'supported',
               dict(n=group['n'],violations=group['violations'],
                    first_counterexample=next((x for x in group['rows'] if x[-2]!=x[-1]),None)))
    f,ref = source('followup.json')
    for name,result in f['summary'].items():
        record(db,'Does the rule predict every new case?',dict(rule=name,grid='followup'),ref,
               'supported' if result['exact']==result['n'] else 'refuted',result)
    m,ref = source('mir.json')
    for panel in ['any_positive','pure']:
        for name,scores in m[panel]['metrics'].items():
            if name!='bm25':
                lo,hi = scores['delta_ci_vs_bm25'][1]
                state = 'supported' if lo>0 else 'refuted' if hi<0 else 'uncertain'
                record(db,'Positive MRR difference vs BM25 on MIR development?',dict(panel=panel,arm=name),ref,
                       state,dict(ci=[lo,hi],n=m[panel]['n']))
    return dict(db.execute('SELECT outcome,COUNT(*) FROM episodes GROUP BY outcome'))


if __name__=='__main__':
    with connect(sys.argv[1]) as connection:
        print(json.dumps(seed(connection),sort_keys=True))
