"""Re-summarise the factorial on the eligible post-2019 positives only (no pre-2020 co-mention edge).

Codex's recheck: 13 of 35 post-2019 positives already had edges while the distractors were novel-filtered.
This keeps the saved ranks (same pools, same seed) and only drops positives with a prior edge, so no pool is redrawn.
Usage: PYTHONPATH=src python experiments/phase2/factorial/eligible.py
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from discovery.engine import Engine  # noqa: E402
import factorial as F  # noqa: E402

res = json.loads((F.OUT).read_text())
g = Engine.load().graph
rows = res["windows"]["post2019"]["rows"]
elig = [r for r in rows if g.is_novel_pair(r["a"], r["b"])]
ranks = {r: [x[f"rank_{r}"] for x in elig] for r in F.RULES}
out = {"n_all": len(rows), "n_eligible": len(elig), "n_with_prior_edge": len(rows) - len(elig),
       "metrics": F.summarise(ranks, random.Random(F.SEED))}
(Path(__file__).resolve().parent / "results_eligible.json").write_text(json.dumps(out, indent=1))
for r, m in out["metrics"].items():
    print(f"{r:14s} MRR {m['mrr']:.3f} CI {m['mrr_ci95'][0]:.3f}-{m['mrr_ci95'][1]:.3f}  R@10 {m['recall@10']:.2f}  "
          + (f"diff-vs-cosine {m['mrr_minus_cosine_ci95'][0]:+.3f}..{m['mrr_minus_cosine_ci95'][1]:+.3f}" if "mrr_minus_cosine_ci95" in m else ""))
print(out["n_all"], out["n_eligible"], out["n_with_prior_edge"])
