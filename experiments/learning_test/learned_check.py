"""After test 8 (not a mark): the learned method alone against every simple rule, on the saved rows.  python3 learned_check.py"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import engine_new as e, test3, test8 as t
if __name__ == "__main__":
    Z = test3.load_json(t.OUT / "final_rows.json.gz"); C = Z["cases"]; top = np.array([c["ai"] for c in C]); L = t.ALL.index(t.g.L); o = {}
    for m in ("win", "shuffled", "any", "top10"):
        x = np.array([h[:-1] for h in Z["topics"].values()]) if m == "top10" else np.array([c["r"][m] or [0.5] * len(t.ALL) for c in C]); g = np.arange(len(x)) if m == "top10" else top
        o[m] = {k: e.cluster(x[:, L] - x[:, i], g) for i, k in enumerate(t.ALL) if i != L}; k = min(t.RULES, key=lambda k: o[m][k]["diff"]); c = o[m][k]; print(m, "learned", round(100 * x[:, L].mean(), 1), "| closest rule", k, round(100 * x[:, t.ALL.index(k)].mean(), 1), [round(100 * v, 1) for v in (c["diff"], *c["ci95"])], "| beats all 12:", all(o[m][q]["ci95"][0] > 0 for q in t.RULES))
    R = np.array([c["r"]["rank"] for c in C])
    for k in (t.g.L, "merged", "title_shared", "title_path"):
        i = t.ALL.index(k); print(k.ljust(14), "exact partner in top 10/100/1000:", [round(100 * float((R[:, i] < n).mean()), 1) for n in (10, 100, 1000)])
    (t.OUT / "learned_check.json").write_text(json.dumps(o, indent=1))
