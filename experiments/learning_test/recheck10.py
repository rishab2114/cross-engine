"""Separate check of test 10: 40 random test topics at one cut-off. First joint years are recounted with plain Python sets from the raw files;
the learned top 10 and its hits are rebuilt and compared with the saved numbers.  LT_CUTOFF=<T> python3 recheck10.py"""
import json, random, sys
from concurrent.futures import ProcessPoolExecutor
import joblib, numpy as np
import test10 as t


def years(a):
    p, tops = a; Z = np.load(p); kw, n, y = Z["kw"], Z["n"].astype(int), Z["year"]; end = np.cumsum(n); out = {}
    for w in np.unique(np.searchsorted(end, np.flatnonzero(np.isin(kw, tops)), side="right")):
        k = set(kw[end[w] - n[w]:end[w]].tolist())
        for a_ in k.intersection(tops):
            d = out.setdefault(a_, {})
            for b in k:
                d[b] = min(d.get(b, 9999), int(y[w]))
    return out


if __name__ == "__main__":
    Z = np.load(t.OUT / f"final_{t.T}.npz"); pick = sorted(random.Random(10).sample(range(len(Z["topic"])), 40)); tops = [int(Z["topic"][i]) for i in pick]; F = {a: {} for a in tops}
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(years, [(p, tops) for d in ("before", "after") for p in sorted((t.s.DIR / d).glob("*.npz"))], chunksize=8):
            for a, d in r.items():
                for b, y in d.items():
                    F[a][b] = min(F[a].get(b, 9999), y)
    W = t.e.Worlds(t.T); w = W.w; M = joblib.load(t.RAW / f"model_{t.T}.joblib")[t.g.L]; ix = {n: i for i, n in enumerate(w.num.tolist())}; worst, old, seal = 0, 0, 0
    for i, a in zip(pick, tops):
        k = ix[a]; seal += t.sealed(w.kids[k]); cand = [b for b in range(len(w.num)) if b != k and w.home[b] != w.home[k] and F[a].get(int(w.num[b]), 9999) > t.T and w.s.names[b] not in w.s.names[k] and w.s.names[k] not in w.s.names[b] and w.s.C[k, b] == 0]; s = M.predict_proba(W.feats(k, np.array(cand)))[:, 1]; assert len(cand) == Z["size"][i], (len(cand), Z["size"][i])
        for j, h in enumerate(t.HOR):
            if t.T + h <= t.LAST:
                top = np.argsort(-s, kind="stable")[:10]; hit = np.mean([F[a].get(int(w.num[cand[x]]), 9999) <= t.T + h for x in top]); worst = max(worst, abs(hit - float(Z["R"][i, 0, 0, j]))); old += abs(hit - float(Z["R"][i, 0, 0, j])) > 1e-3
    print(t.T, "| 40 topics | locked topics used:", seal, "| largest difference in a top-10 rate:", round(worst, 3), "| cells that differ:", old)
