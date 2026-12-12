"""Offline. Pass a checkout of the 9668e7c scale branch as argv[1]."""
import csv
import json
from pathlib import Path
import runpy
import sys

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / 'src'))
v4 = runpy.run_path(str(root / 'experiments/phase1_final_200k/run.py'))
with (root/'data/corpus_ids.tsv').open() as f:
    ids = list(csv.DictReader(f, delimiter='\t'))
assert len(ids) == len({r['openalex_id'] for r in ids}) == 60000
assert all(2000 <= int(r['year']) <= 2019 for r in ids)
assert json.loads((root/'data/corpus_manifest.json').read_text())['sha256'] == v4['BASE_HASH']
names = sorted(set(v4['COMBO_SUBFIELDS'].values()) | {v4['COMBO_LAW']})
# Mock names to exercise plan arithmetic only.
taxonomy = [dict(id=str(i), display_name=names[i] if i<len(names) else str(i))
            for i in [*range(250),1502,3614]]
plan = list(v4['strata'](taxonomy))
assert sum(r[-1] for r in plan) == 140000
print('IDs', len(ids), 'shards', len(plan), 'blocked quota',
      sum(r[-1] for r in plan if r[0] in {'subfield_1502','subfield_3614'}))
rows = [dict(id=f'W{i}', doi=f'10.1234/{i}', year=2007, abstract='text',
             sampling_stratum='subfield_1234', primary_subfield_id='1234') for i in range(1000)]
for case, change in dict(valid={}, duplicate_id=dict(id='W1'), wrong_year=dict(year=2026),
                         wrong_field=dict(primary_subfield_id='1111'),
                         duplicate_doi=dict(doi='10.1234/1')).items():
    try:
        v4['validate_shard']([dict(rows[0], **change), *rows[1:]], 'subfield_1234', 2000, 2009, set(), 1000)
    except ValueError:
        print(case, 'rejected')
    else:
        print(case, 'accepted')
