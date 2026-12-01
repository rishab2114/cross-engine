"""Tied paths must be ordered the same way under any PYTHONHASHSEED (Biomed handoff, 1 Dec 2026)."""
import json
import os
import subprocess
import sys
from pathlib import Path

SRC = str(Path(__file__).resolve().parents[1] / "src")

SCRIPT = r"""
import json
from discovery.graph import ConceptGraph
# symmetric corpus: a and b each co-occur once with many intermediates -> many exactly tied paths
mids = ["m%02d" % i for i in range(12)]
corpus = []
for i, m in enumerate(mids):
    corpus.append({"id": "Pa%d" % i, "concepts": ["alpha", m], "field": "f", "year": 2010})
    corpus.append({"id": "Pb%d" % i, "concepts": ["beta", m], "field": "f", "year": 2010})
    corpus.append({"id": "Pm%d" % i, "concepts": [m, mids[(i + 1) % len(mids)]], "field": "f", "year": 2010})
g = ConceptGraph(corpus, max_doc_share=1.0, min_doc_freq=1)
s, paths = g.path_score("alpha", "beta")
print(json.dumps({"score": repr(s), "paths": paths}))
"""


def _run(seed):
    env = dict(os.environ, PYTHONHASHSEED=str(seed), PYTHONPATH=SRC)
    out = subprocess.run([sys.executable, "-c", SCRIPT], env=env, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_path_score_is_independent_of_hash_seed():
    results = [_run(seed) for seed in (0, 1, 2, 3, 17)]
    assert all(r == results[0] for r in results), results
    assert len(results[0]["paths"]) == 3
