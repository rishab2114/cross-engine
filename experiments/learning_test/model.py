"""Features, ranking methods and metrics. Everything for a cut-off T is computed from papers dated <= T only."""
import numpy as np, scipy.sparse as sp
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.extmath import randomized_svd

SIMPLE = ["popularity", "growing", "similarity", "path", "shared"]
FEATURES = ["df_a", "df_b", "rec_a", "rec_b", "grow_a", "grow_b", "deg_a", "deg_b", "expected", "common", "shared", "resource",
            "path", "jaccard", "similarity", "similarity_recent", "field_gap"]
MIN_DF, MAX_SHARE, MIN_ANCHOR = 20, 0.05, 50


class Snapshot:
    """The world as of year T. X: papers x keywords (binary csr); year, field: per paper."""
    def __init__(self, X, year, field, names, T):
        past = year <= T
        P = X[past].tocsr(); y = year[past]
        df = np.asarray(P.sum(0)).ravel()
        self.vocab = np.flatnonzero((df >= MIN_DF) & (df <= MAX_SHARE * P.shape[0]))
        P = P[:, self.vocab].astype(np.float32); self.T, self.names = T, [names[i] for i in self.vocab]
        cnt = lambda m: np.asarray(P[m].sum(0)).ravel()
        self.df, self.rec, prev = cnt(slice(None)), cnt(y > T - 5), cnt((y > T - 10) & (y <= T - 5))
        self.grow = np.log((self.rec + 1) / (prev + 1))
        self.fshare = cnt(field[past] == 0) / self.df
        self.C = self._co(P); self.n = P.shape[0]
        self.B = self.C.copy(); self.B.data[:] = 1
        self.deg = np.maximum(np.asarray(self.B.sum(1)).ravel(), 1)
        D = sp.diags(1 / np.sqrt(self.df)); self.W = (D @ self.C @ D).tocsr()
        self.emb, self.emb_r = self._embed(self.C), self._embed(self._co(P[y > T - 5]))

    @staticmethod
    def _co(P):
        C = (P.T @ P).tocsr(); C.setdiag(0); C.eliminate_zeros(); return C

    @staticmethod
    def _embed(C, k=64):
        s = np.maximum(np.asarray(C.sum(1)).ravel(), 1); M = C.tocoo()
        v = np.log(M.data * s.sum() / (s[M.row] * s[M.col])); keep = v > 0
        U, S, _ = randomized_svd(sp.csr_matrix((v[keep], (M.row[keep], M.col[keep])), C.shape), k, random_state=0)
        E = U * np.sqrt(S); return (E / np.maximum(np.linalg.norm(E, axis=1, keepdims=True), 1e-9)).astype(np.float32)

    def candidates(self, a):
        ok = np.ones(len(self.vocab), bool); ok[a] = False; ok[self.C[a].indices] = False
        n = self.names[a]
        for b in np.flatnonzero(ok):
            if n in self.names[b] or self.names[b] in n:
                ok[b] = False
        return np.flatnonzero(ok)

    def features(self, a, bs):
        row = lambda M: np.asarray(M.todense()).ravel()[bs]
        common = row(self.B[a] @ self.B)
        f = {"df_a": np.log(self.df[a]), "df_b": np.log(self.df[bs]), "rec_a": np.log1p(self.rec[a]), "rec_b": np.log1p(self.rec[bs]),
             "grow_a": self.grow[a], "grow_b": self.grow[bs], "deg_a": np.log(self.deg[a]), "deg_b": np.log(self.deg[bs]),
             "expected": np.log(self.df[a] * self.df[bs] / self.n), "common": np.log1p(common),
             "shared": row(self.B[a].multiply(1 / np.log(self.deg + 1)).tocsr() @ self.B),
             "resource": row(self.B[a].multiply(1 / self.deg).tocsr() @ self.B), "path": row(self.W[a] @ self.W),
             "jaccard": common / (self.deg[a] + self.deg[bs] - common), "similarity": self.emb[bs] @ self.emb[a],
             "similarity_recent": self.emb_r[bs] @ self.emb_r[a], "field_gap": np.abs(self.fshare[bs] - self.fshare[a])}
        return np.column_stack([np.broadcast_to(np.asarray(f[k], np.float32), len(bs)) for k in FEATURES])


def simple_scores(F):
    c = lambda k: F[:, FEATURES.index(k)]
    return {"popularity": c("rec_b"), "growing": c("rec_b") + c("grow_b"), "similarity": c("similarity"), "path": c("path"), "shared": c("shared")}


def make_models(seed=0):
    gb = lambda leaves, lr: HistGradientBoostingClassifier(max_leaf_nodes=leaves, learning_rate=lr, max_iter=300, min_samples_leaf=100,
                                                           l2_regularization=1.0, early_stopping=False, random_state=seed)
    return {"logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), "boost_small": gb(8, 0.05), "boost_large": gb(31, 0.05)}


def top10(score, hit, rng):
    """Share of hits in the 10 best-scored candidates; ties broken at random."""
    return float(hit[np.lexsort((rng.random(len(score)), -score))[:10]].mean())


def matched_pairs(rec, hit, rng, near=20):
    """For each hit, one non-hit drawn from the `near` non-hits closest in recent paper count."""
    pos, neg = np.flatnonzero(hit), np.flatnonzero(~hit)
    if not len(pos) or not len(neg):
        return np.empty((0, 2), int)
    neg = neg[np.lexsort((rng.random(len(neg)), rec[neg]))]; r = rec[neg]; out = []
    for p in pos:
        i = np.searchsorted(r, rec[p]); lo, hi = max(0, i - near), min(len(neg), i + near)
        w = np.arange(lo, hi); w = w[np.argsort(np.abs(r[w] - rec[p]), kind="stable")[:near]]
        out.append((p, neg[rng.choice(w)]))
    return np.array(out)


def win_rate(score, pairs):
    d = score[pairs[:, 0]] - score[pairs[:, 1]]
    return float(((d > 0) + 0.5 * (d == 0)).mean())


def boot(d, seed, n=10_000):
    d = np.asarray(d, float); rng = np.random.default_rng(seed)
    bs = np.concatenate([rng.choice(d, (1000, len(d))).mean(1) for _ in range(n // 1000)])
    return {"diff": float(d.mean()), "ci95": [float(x) for x in np.percentile(bs, [2.5, 97.5])], "n": len(d)}
