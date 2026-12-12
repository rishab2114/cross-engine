"""Run from GRAPH root with PYTHONPATH=src. Rebuild just the published trace key."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from gffs.sched import dataset as ds
from gffs.sched.kreter_trace import build


def replay():
    reference = json.loads(Path('results/e01_kreter_trace.json').read_text())
    family, template, seed = reference['scenario']['dataset_key']
    comp = next(c for c in ds.compositions() if ds.family_id(ds.generate(c,template,seed,hard=True)) == family)
    spec = ds.generate(comp,template,seed,hard=True)
    fp = ds.instance_fingerprint(spec)
    assert fp == reference['scenario']['fingerprint']
    target = ds.solve(ds.compile_spec(spec),time_limit=ds.FIRST)
    assert target['certified_optimal']
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'trace.jsonl'
        path.write_text(json.dumps(dict(spec=spec,family=family,template=template,seed=seed,
                                        fingerprint=fp,target=target)))
        receipt = build(path)
    assert receipt['trace_id'] == reference['trace_id']
    assert receipt['certificate']['independent_verifier']=='ok'
    assert receipt['certificate']['recomputed_makespan']==reference['certificate']['makespan']
    print(json.dumps(dict(trace=receipt['trace_id'],fingerprint=fp,certificate=receipt['certificate']),indent=2))


if __name__=='__main__':
    replay()
