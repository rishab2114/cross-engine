#!/usr/bin/env bash
# Run in atom_audit using the documented versions. Never overwrite an episode.
set -euo pipefail
out=${1:?supply an unused output directory}
export OPENBLAS_NUM_THREADS=1
python enrich.py "$out"
cmp build/inventory.json "$out/inventory.json"
cmp build/audit.json "$out/audit.json"
python release.py "$out/propositions.json" "$out/occurrences.json"
cmp occurrences.json "$out/occurrences.json"
python evaluate.py "$out/propositions.json" paired.json > "$out/results.json"
cmp results.json "$out/results.json"
python packets_v2.py "$out/propositions.json" "$out/cards.jsonl" 3
python - "$out" <<'PY'
import json,sys
from pathlib import Path
v=json.loads(Path('vocabulary.json').read_text())
records=json.loads((Path(sys.argv[1])/'occurrences.json').read_text())['items']
keys=[key for g in v['groups'] for key in g['members']]+v['noise']
assert len(keys)==len(set(keys)) and set(keys)==set(records)
assert all(g['representative'] in g['members'] for g in v['groups'])
print('Replayed source audit and both rankings. All vocabulary references bound.')
PY
