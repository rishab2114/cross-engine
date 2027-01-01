"""Separate recheck of learning test 4: recounts from the extracted files with its own code, and tries other random pairings."""
import glob, gzip, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import joblib, numpy as np, scipy.sparse as sp
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); R = H.parents[1] / "data/raw"
from test4 import World  # only so the saved scores can be opened
Q = ["popularity", "growing", "similarity", "path", "shared", "spread", "learned"]; BANDS = [(0, 2008), (2009, 2019), (2020, 2020)]


def one(a):
    p, t, V = a; Z = np.load(p); n = Z["n"].astype(np.int64); ok = Z["kw"] >= 0
    X = sp.csr_matrix((np.ones(ok.sum(), np.int32), (np.repeat(np.arange(len(n)), n)[ok], Z["kw"][ok])), (len(n), V)); X.sum_duplicates(); X.data[:] = 1; out = []
    for lo, hi in BANDS:
        Y = X[(Z["year"] >= lo) & (Z["year"] <= hi)]; out.append((Y[:, t].T @ Y).tocsr())
    return out


if __name__ == "__main__":
    w, S = joblib.load(R / "learning_test4/scores.joblib"); A = sorted(S); t = w.num[A]; V = len(json.load(open(R / "openalex_snapshot/keywords.json"))[0]); C = [0, 0, 0]
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one, [(p, t, V) for d in ("before", "after") for p in glob.glob(str(R / f"openalex_snapshot/{d}/*.npz"))], chunksize=8):
            C = [c + x if not isinstance(c, int) else x for c, x in zip(C, r)]
    fw, rv, early, rng = [], [], 0, np.random.default_rng(99); rec = w.s.rec
    for j, a in enumerate(A):
        bs, sc, _ = S[a]; old, gap, born = (np.asarray(c[j].todense()).ravel()[w.num[bs]] for c in C); early += int((old > 0).sum()); assert (w.home[bs] != w.home[a]).all()
        hit = gap + born >= 2; jit = rng.random(len(bs)); fw.append([hit[np.lexsort((jit, -v))[:10]].mean() for v in sc])
        pos, neg = np.flatnonzero((gap == 0) & (born >= 2)), np.flatnonzero((gap == 0) & (born < 2))
        if len(pos):                                                            # five random pairings of near-equal 2008 popularity for each birth
            x = []
            for p in pos:
                d = np.abs(rec[bs[neg]] - rec[bs[p]]); c = neg[np.lexsort((rng.random(len(neg)), d))[:20]]; c = rng.choice(c, 5, replace=False)
                x.append([(np.sign(v[p] - v[c]) / 2 + 0.5).mean() for v in sc])
            rv.append(np.mean(x, 0))
    print("partners linked by 2008 (should be 0):", early)
    for name, M in (("forward", np.array(fw)), ("reverse", np.array(rv))):
        print(name, len(M), {q: round(100 * x, 2) for q, x in zip(Q, M.mean(0))})
        for i, q in enumerate(Q[:6]):
            d = M[:, 6] - M[:, i]; b = d[rng.integers(0, len(d), (10000, len(d)))].mean(1); s = (rng.choice([-1, 1], (10000, len(d))) * d).mean(1)
            print("  vs", q, round(100 * d.mean(), 2), np.round(100 * np.percentile(b, [2.5, 97.5]), 2), "sign-flip p", (1 + (abs(s) >= abs(d.mean())).sum()) / 10001)
