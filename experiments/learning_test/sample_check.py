"""Development check for test 3, economics papers to 2014 only: does the recipe still work when a field is sampled to N papers a year?
Train on links made 2005-2009, rank for 2010-2014. Newness and hits are read from the full economics set. python3 sample_check.py N"""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).parent; sys.path.insert(0, str(H))
import explore, model as m, run
N = int(sys.argv[1]); X, yr, fl, names, kids = run.load(2014); e = fl == 0; X, yr, fl = X[e], yr[e], fl[e]
rng = np.random.default_rng(5); keep = np.sort(np.concatenate([rng.permutation(np.flatnonzero(yr == y))[:N] for y in np.unique(yr)]))
Xs, ys, fs = X[keep], yr[keep], fl[keep]
s0 = explore.Rich(Xs, ys, fs, names, 2004); a0 = run.anchors(s0, kids, range(5), 1000, 1)
F, y, w, _ = explore.rows(s0, run.future(Xs, ys, s0, 2005, 2009), a0, 1); mod = run.fit(m.make_models()["logistic"], F, (y >= 2).astype(int), w)
s = explore.Rich(Xs, ys, fs, names, 2009); anc = run.anchors(s, kids, (5, 6), 100, 2); r = []; deep = []
P, A = X[yr <= 2009][:, s.vocab].tocsc(), X[(yr >= 2010)][:, s.vocab].tocsc()
for a in anc:
    bs = s.candidates(a); G = s.rich(a, bs); new = np.asarray((P[:, a].T @ P).todense()).ravel()[bs] == 0; hit = np.asarray((A[:, a].T @ A).todense()).ravel()[bs] >= 2
    sc = {**m.simple_scores(G), "spread": G[:, explore.COLS.index("spread")], "learned": mod.predict_proba(G)[:, 1]}; t = rng.random(len(bs)); d = {}
    for k, v in sc.items():
        o = np.lexsort((t, -v)); q = np.flatnonzero(new[o])[:10]; d[k] = hit[o][q].mean(); deep.append(q[-1] + 1)
    r.append(d | {"random": hit[new].mean()})
M = {k: round(float(np.mean([x[k] for x in r])), 4) for k in r[0]}
out = {"per_year": N, "papers": len(keep), "train_topics": len(a0), "train_hits": int((y >= 2).sum()), "vocab": len(s.vocab), "topics": len(anc), "top10": M,
       "vs": {k: m.boot([x["learned"] - x[k] for x in r], 1) for k in M if k not in ("learned", "random")}, "depth_p50_p95_max": [int(x) for x in np.percentile(deep, [50, 95, 100])]}
(H / f"sample_check_{N}.json").write_text(json.dumps(out, indent=1)); print(json.dumps({k: v for k, v in out.items() if k != "vs"}), {k: [round(z, 3) for z in (v["diff"], *v["ci95"])] for k, v in out["vs"].items()})
