set -eu
python - <<'PY'
from pathlib import Path
import json,hashlib
for p in Path('models').glob('*/*'):
 if hashlib.sha256(p.read_bytes()).hexdigest()!=json.load(open('models/manifest.json'))['files'][str(p.relative_to('models'))]['sha256']:raise ValueError(p)
PY
python "$ALIEN/alien.py" sample --device cpu --seed 42 --n-gen 1000 --top-k 1000 --output-dir alien_run
