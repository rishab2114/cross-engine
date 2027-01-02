"""Test 9 formula audit: the two published simple rules (M4A, M4B) rebuilt line for line from their public code, on all 18 versions.
M4A adds the two topics' link counts, repeats included. M4B counts shared neighbours, weighted by repeats.  python3 audit9.py <years ahead> | join"""
import json, sys
import numpy as np
from joblib import Parallel, delayed
import s4c, test9 as t


def one(d):
    L = [s4c.load(d, c, w) for c, w in t.FILES]; C = t.graph(L[0][0]); deg = np.asarray(C.sum(1)).ravel().astype(np.float64); P = np.concatenate([x[1] for x in L]); Y = [x[2] for x in L]; n = len(Y[0]); o = np.argsort(P[:, 0], kind="stable"); st = np.searchsorted(P[o, 0], np.arange(t.N + 1)); cn = np.zeros(len(P), np.float32)
    def f(lo):
        hi = min(lo + 128, t.N); q = o[st[lo]:st[hi]]
        if len(q):
            cn[q] = (C[lo:hi] @ C).toarray()[P[q, 0] - lo, P[q, 1]]
    Parallel(4, prefer="threads")(delayed(f)(lo) for lo in range(0, t.N, 128)); pa = deg[P[:, 0]] + deg[P[:, 1]]; r = {}
    for j, (c, w) in enumerate(t.FILES):
        u = slice(j * n, (j + 1) * n); r[f"{d}_{c}_{w}"] = {"M4A": t.auc(pa[u], Y[j])[0], "M4B": t.auc(cn[u], Y[j])[0]}
    (t.OUT / f"audit_{d}.json").write_text(json.dumps(r, indent=1))


def join():
    P = json.loads((t.OUT / "published.json").read_text())["auc"]; R = {k: v for d in s4c.DELTAS for k, v in json.loads((t.OUT / f"audit_{d}.json").read_text()).items()}; F = {f"{d}_{k}": v["learned"][0] for d in s4c.DELTAS for k, v in json.loads((t.OUT / f"final_{d}.json").read_text()).items()}; o = {}
    for m, n in (("M4A", "M4A Preferential attachment"), ("M4B", "M4B Common neighbours")):
        g = {k: R[k][m] - P[n][k] for k in R}; w = max(g, key=lambda k: abs(g[k])); o[m] = {"largest_gap": abs(g[w]), "where": w, "mean_gap": float(np.mean(np.abs(list(g.values())))), "mean_auc": float(np.mean([v[m] for v in R.values()])), "ours_ahead": sum(F[k] > R[k][m] for k in R)}; print(m, o[m], {k: round(v, 4) for k, v in g.items()})
    (t.OUT / "audit.json").write_text(json.dumps(o, indent=1))


if __name__ == "__main__":
    join() if sys.argv[1] == "join" else one(int(sys.argv[1]))
