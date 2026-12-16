"""Freeze the atom-pilot paper set: 120 pre-2020 corpus papers with abstracts, seeded and stratified by field.

Abstract-only (no full text): source coverage is labelled 'abstract'. Development only; no benchmark unit is used
(papers in data/units*.json are excluded so no pilot paper is a labelled source or target).
Usage: python experiments/phase2/atoms_pilot/select.py
"""
import hashlib
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEED, N = 20261216, 120
used = set()
for f in ("units.json", "units_v2_selection.json", "units_v2_holdout.json"):
    p = ROOT / "data" / f
    if p.exists():
        used |= {str(x) for x in json.dumps(json.loads(p.read_text())).split('"') if x.startswith("W") and x[1:].isdigit()}
pool = {}
for line in open(ROOT / "data" / "corpus.jsonl"):
    r = json.loads(line)
    a = (r.get("abstract") or "").strip()
    if len(a) >= 500 and r["id"] not in used and r["year"] <= 2019:
        pool.setdefault(r["field"], []).append(r)
rng = random.Random(SEED)
fields = sorted(pool)
sel = []
for f in fields:
    xs = sorted(pool[f], key=lambda r: r["id"])
    rng.shuffle(xs)
    sel += xs[: N // len(fields)]
sel = sorted(sel, key=lambda r: r["id"])[:N]
out = [{"id": r["id"], "title": r["title"], "year": r["year"], "field": r["field"], "abstract": r["abstract"],
        "abstract_sha256": hashlib.sha256(r["abstract"].encode()).hexdigest()} for r in sel]
(Path(__file__).parent / "papers.json").write_text(json.dumps(out, indent=1))
from collections import Counter
print(len(out), dict(Counter(r["field"] for r in out)), "excluded ids:", len(used))
