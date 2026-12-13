"""Advisory review overlay. Never treat an old review as evidence about changed text."""
import json
from pathlib import Path
import sys


def signature(ids,atoms):
    return [[i,atoms[i]['raw_sha256']] for i in ids]


def annotate(proposal,atoms,ledger):
    keys = signature(proposal['ids'],atoms)
    notices = [entry for entry in ledger if all(k in keys for k in entry['sources'])]
    return dict(proposal,prior_reviews=notices)


if __name__=='__main__':
    directory = Path(sys.argv[1])
    ledger = json.loads(Path(__file__).with_name('ledger.json').read_text())
    for case in ['heat','self']:
        atoms = {a['id']:a for a in json.loads((directory/(case+'_atoms.json')).read_text())}
        proposals = json.loads((directory/(case+'_paths_0.8.json')).read_text())
        reviewed = [annotate(p,atoms,ledger) for p in proposals]
        (directory/(case+'_reviewed.json')).write_text(json.dumps(reviewed,indent=2))
        print(case,len(reviewed),sum(bool(p['prior_reviews']) for p in reviewed))
