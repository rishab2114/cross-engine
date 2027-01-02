"""Test 9 (PROTOCOL_9.md): our learned recipe on the public Science4Cast benchmark, against its published scores.
python3 test9.py train <delta> | rules <delta> | score <delta> | judge"""
import json, sys, time
from pathlib import Path
import joblib, numpy as np, scipy.sparse as sp
from joblib import Parallel, delayed
from scipy.stats import rankdata
from sklearn.utils.extmath import randomized_svd
H = Path(__file__).parent; sys.path[:0] = [str(H)]
import model as m, run, s4c
OUT, RAW, N, SEED, BLOCK, ANCH, NEG = H / "test9", s4c.ZIP.parent, 64719, 20270109, 96, 2400, 300
BASE = ["df_a", "df_b", "rec_a", "rec_b", "grow_a", "grow_b", "deg_a", "deg_b", "expected", "common", "shared", "resource", "path", "jaccard", "similarity", "similarity_recent"]
EXTRA = ["spread", "spread_recent", "path_recent", "path_mixed", "path_growth", "spread3", "shared_recent", "common_recent", "surprise", "emb_big"]
RANKED = ["path", "shared", "resource", "similarity", "spread", "spread_recent", "path_recent", "path_mixed", "spread3", "emb_big"]
COLS = BASE + EXTRA + ["r_" + k for k in RANKED]; RULES = ["attachment", "common", "shared", "path"]; KEEP = ["learned", "boosted"] + RULES
FILES = [(c, w) for c in s4c.CUTS for w in s4c.EDGES]


def graph(E):
    E = E[E[:, 0] != E[:, 1]]; a = np.r_[E[:, 0], E[:, 1]]; b = np.r_[E[:, 1], E[:, 0]]; C = sp.csr_matrix((np.ones(len(a), np.float32), (a, b)), (N, N)); C.sum_duplicates(); return C


class Net:
    """model.Snapshot + explore.Rich rebuilt from a list of dated edges. A topic's paper count is not in the benchmark, so its number of dated edges stands in."""
    def __init__(self, E, T):
        t = E[:, 2]; E = E[t < s4c.day(T)]; t = E[:, 2]; s = lambda C: np.asarray(C.sum(1)).ravel().astype(np.float64); self.C = graph(E); self.Cr = graph(E[t >= s4c.day(T - 5)]); prev = s(graph(E[(t >= s4c.day(T - 10)) & (t < s4c.day(T - 5))]))
        self.df0, self.rec = s(self.C), s(self.Cr); self.df = np.maximum(self.df0, 1); self.grow = np.log((self.rec + 1) / (prev + 1)); self.n = self.df.sum()
        one = lambda C: sp.csr_matrix((np.ones_like(C.data), C.indices, C.indptr), C.shape); dg = lambda v: sp.diags(v.astype(np.float32)); self.B, self.Br = one(self.C), one(self.Cr); self.deg0 = np.diff(self.C.indptr); self.deg = np.maximum(self.deg0, 1).astype(float); self.degr = np.maximum(np.diff(self.Cr.indptr), 1).astype(float); r = np.maximum(self.rec, 1)
        norm = lambda C, v: (dg(1 / np.sqrt(v)) @ C @ dg(1 / np.sqrt(v))).tocsr().astype(np.float32); self.W, self.Wr = norm(self.C, self.df), norm(self.Cr, r); self.S, self.Sr = (dg(1 / self.df) @ self.C).tocsr(), (dg(1 / r) @ self.Cr).tocsr(); self.ST = self.S.T.tocsr()
        self.Ba, self.Bres, self.Bra = (self.B @ dg(1 / np.log(self.deg + 1))).tocsr(), (self.B @ dg(1 / self.deg)).tocsr(), (self.Br @ dg(1 / np.log(self.degr + 1))).tocsr()
        self.emb, self.emb_r = m.Snapshot._embed(self.C), m.Snapshot._embed(self.Cr); U, z, Vt = randomized_svd(self.W + self.Wr, 200, random_state=0); self.U, self.V = (U * z).astype(np.float32), Vt.T.astype(np.float32)

    def block(self, a):
        """Values for every partner of the anchors a: name -> (len(a), N), plus the in-row rank features for the cells asked for."""
        d = lambda M: M.toarray().astype(np.float32); s1 = self.C[a] @ self.S; pa, pr = d(self.W[a] @ self.W), d(self.Wr[a] @ self.Wr); co = d(self.B[a] @ self.B); ex = (self.deg[a][:, None] * self.deg[None] / N).astype(np.float32)
        return {"common": np.log1p(co), "shared": d(self.Ba[a] @ self.B), "resource": d(self.Bres[a] @ self.B), "path": pa, "jaccard": co / np.maximum(self.deg[a][:, None] + self.deg[None] - co, 1).astype(np.float32), "similarity": self.emb[a] @ self.emb.T, "similarity_recent": self.emb_r[a] @ self.emb_r.T,
                "spread": np.log1p(d(s1)), "spread_recent": np.log1p(d(self.Cr[a] @ self.Sr)), "path_recent": pr, "path_mixed": d(self.Wr[a] @ self.W) + d(self.W[a] @ self.Wr), "path_growth": np.log((pr + 1e-3) / (pa + 1e-3)), "spread3": np.log1p((self.ST @ np.ascontiguousarray(d(s1).T)).T),
                "shared_recent": d(self.Bra[a] @ self.Br), "common_recent": np.log1p(d(self.Br[a] @ self.Br)), "surprise": (co - ex) / np.sqrt(ex), "emb_big": self.U[a] @ self.V.T}

    def rank(self, D):
        return {k: np.sort(D[k], axis=1) for k in RANKED}

    def rows(self, a, D, Z, i, b):
        """Feature rows for cells (anchor position i, partner b); i must be sorted."""
        A = a[i]; f = {"df_a": np.log(self.df[A]), "df_b": np.log(self.df[b]), "rec_a": np.log1p(self.rec[A]), "rec_b": np.log1p(self.rec[b]), "grow_a": self.grow[A], "grow_b": self.grow[b], "deg_a": np.log(self.deg[A]), "deg_b": np.log(self.deg[b]), "expected": np.log(self.df[A] * self.df[b] / self.n)}
        F = np.empty((len(b), len(COLS)), np.float32)
        for j, k in enumerate(BASE + EXTRA):
            F[:, j] = f[k] if k in f else D[k][i, b]
        st = np.searchsorted(i, np.arange(len(a) + 1))
        for j, k in enumerate(RANKED, len(BASE + EXTRA)):
            v = D[k][i, b]
            for r in range(len(a)):
                q = slice(st[r], st[r + 1]); F[q, j] = -np.log((N - np.searchsorted(Z[k][r], v[q], side="right") + 1) / N)
        return F


def auc(s, y):
    """Area under the curve with ties shared, and its standard error (DeLong)."""
    p, q = s[y], s[~y]; r = rankdata(np.r_[p, q]); n, k = len(p), len(q); a = (r[:n].sum() - n * (n + 1) / 2) / (n * k); vp = (r[:n] - rankdata(p)) / k; vq = 1 - (r[n:] - rankdata(q)) / n; return float(a), float(np.sqrt(vp.var(ddof=1) / n + vq.var(ddof=1) / k))


def train(d):
    """Learn from the benchmark's own past only: the graph at start - d, and which pairs had joined by start."""
    import lightgbm as lgb
    t = time.time(); E, _, _, start = s4c.load(d, 0, 1); T = start - d; net = Net(E, T); new = graph(E[E[:, 2] < s4c.day(start)]); print("graph", T, "->", start, round(time.time() - t), "s", flush=True); rng = np.random.default_rng([SEED, d]); dg = net.deg0; anc = rng.permutation(np.flatnonzero(dg >= 0))
    pick = {c: rng.permutation(anc[dg[anc] >= c])[:ANCH // 3 + 200] for c in s4c.CUTS}; todo = [(c, a) for c in s4c.CUTS for a in np.array_split(pick[c][:ANCH // 3], ANCH // 3 // 50)]; hold = [(c, a) for c in s4c.CUTS for a in np.array_split(pick[c][ANCH // 3:], 4)]
    def one(c, a, test):
        D = net.block(a); Z = net.rank(D); out = {w: [] for w in s4c.EDGES}; cnt = new[a].toarray(); free = (net.C[a].toarray() == 0) & (dg >= c)[None]; free[np.arange(len(a)), a] = False
        for w in s4c.EDGES:
            I, Bs, Y, Wt = [], [], [], []
            for r in range(len(a)):
                g = np.random.default_rng([SEED, d, c, w, int(a[r])]); ok = np.flatnonzero(free[r]); hit = cnt[r, ok] >= w; p, q = ok[hit], ok[~hit]
                hard = q[np.argsort(-D["path"][r, q], kind="stable")[:0 if test else NEG]]; rest = np.setdiff1d(q, hard); easy = g.choice(rest, min(2 * NEG if test else NEG, len(rest)), replace=False); b = np.r_[p, hard, easy]
                I.append(np.full(len(b), r)); Bs.append(b); Y.append(np.arange(len(b)) < len(p)); Wt.append(np.r_[np.ones(len(p) + len(hard)), np.full(len(easy), len(rest) / max(1, len(easy)))])
            i, b = np.concatenate(I), np.concatenate(Bs); out[w] = (net.rows(a, D, Z, i, b), np.concatenate(Y), np.concatenate(Wt))
        return c, out
    R = Parallel(4, prefer="threads")(delayed(one)(c, a, False) for c, a in todo); print("rows", round(time.time() - t), "s", flush=True); Hd = Parallel(4, prefer="threads")(delayed(one)(c, a, True) for c, a in hold); M = {}
    for c, w in FILES:
        F, y, wt = (np.concatenate([o[w][i] for k, o in R if k == c]) for i in range(3)); M[c, w, "learned"] = run.fit(m.make_models()["logistic"], F, y.astype(int), wt)
        M[c, w, "boosted"] = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=200, subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=1.0, random_state=0, n_jobs=4, verbose=-1).fit(F, y.astype(int), sample_weight=wt)
        G, z = (np.concatenate([o[w][i] for k, o in Hd if k == c]) for i in range(2)); print("past only, topics left out |", d, c, w, "joined pairs", int(y.sum()), int(z.sum()), {k: round(auc(predict(M[c, w, k], G), z)[0], 4) for k in KEEP[:2]} if z.any() else "", {k: round(auc(G[:, COLS.index(k)], z)[0], 4) for k in ("common", "path")} if z.any() else "", flush=True)
    joblib.dump(M, RAW / f"model9_{d}.joblib"); print("done", round(time.time() - t), "s")


def predict(M, F):
    return (M.decision_function(F) if hasattr(M, "decision_function") else M.booster_.predict(F, raw_score=True, num_threads=1)).astype(np.float32)


def score(d, rules_only=False):
    name = OUT / f"{'rules' if rules_only else 'final'}_{d}.json"; assert not name.exists(), "already run"; OUT.mkdir(exist_ok=True); t = time.time(); L = [s4c.load(d, c, w) for c, w in FILES]; E, start = L[0][0], L[0][3]; assert all(np.array_equal(E, x[0]) for x in L[1:]); P = np.concatenate([x[1] for x in L]); Y = [x[2] for x in L]; n = len(L[0][1]); del L
    M = None if rules_only else joblib.load(RAW / f"model9_{d}.joblib"); net = Net(E, start); print("graph", start, round(time.time() - t), "s", flush=True); keep = RULES if rules_only else KEEP; S = {k: np.zeros(len(P), np.float32) for k in keep}
    S["attachment"] = (np.log1p(net.deg0[P[:, 0]]) + np.log1p(net.deg0[P[:, 1]])).astype(np.float32); O = [np.argsort(P[:, s], kind="stable").astype(np.int32) for s in (0, 1)]; st = [np.searchsorted(P[o, s], np.arange(N + 1)) for s, o in enumerate(O)]
    def one(lo):
        a = np.arange(lo, min(lo + BLOCK, N)); q = [O[s][st[s][a[0]]:st[s][a[-1] + 1]] for s in (0, 1)]
        if not len(q[0]) + len(q[1]):
            return
        D = net.block(a) if not rules_only else {"common": (net.B[a] @ net.B).toarray(), "shared": (net.Ba[a] @ net.B).toarray(), "path": (net.W[a] @ net.W).toarray()}; i, b = P[q[0], 0] - lo, P[q[0], 1]
        for k in RULES[1:]:
            S[k][q[0]] = D[k][i, b]
        if rules_only:
            return
        Z = net.rank(D)
        for s in (0, 1):
            F = net.rows(a, D, Z, P[q[s], s] - lo, P[q[s], 1 - s]); f = q[s] // n
            for j, (c, w) in enumerate(FILES):
                h = np.flatnonzero(f == j)
                for k in KEEP[:2]:
                    if len(h):
                        half[s][k][q[s][h]] = predict(M[c, w, k], F[h])
    half = [{k: np.zeros(len(P), np.float32) for k in KEEP[:2]} for _ in (0, 1)]; B = list(range(0, N, BLOCK))
    for g in range(0, len(B), 120):
        Parallel(4, prefer="threads")(delayed(one)(lo) for lo in B[g:g + 120]); print(min(g + 120, len(B)), "of", len(B), round(time.time() - t), "s", flush=True)
    res = {}
    for j, (c, w) in enumerate(FILES):
        u = slice(j * n, (j + 1) * n); z = {k: S[k][u] for k in RULES}
        if not rules_only:
            z |= {k: half[0][k][u] + half[1][k][u] for k in KEEP[:2]}; z["merged"] = rankdata(z["learned"]) + rankdata(z["shared"])
        res[f"{c}_{w}"] = {"joined": int(Y[j].sum()), **{k: auc(v, Y[j]) for k, v in z.items()}}; print(d, c, w, res[f"{c}_{w}"]["joined"], {k: round(v[0], 4) for k, v in res[f"{c}_{w}"].items() if k != "joined"}, flush=True)
    name.write_text(json.dumps(res, indent=1))


def judge():
    """Place of each of our methods among the published ones, version by version."""
    P = json.loads((OUT / "published.json").read_text())["auc"]; R = {f"{d}_{k}": v for d in s4c.DELTAS for k, v in json.loads((OUT / f"final_{d}.json").read_text()).items()}; o = {}; assert len(R) == 18
    for k in KEEP + ["merged"]:
        a = {v: R[v][k][0] for v in R}; pl = {v: 1 + sum(x.get(v, 0) > a[v] for x in P.values()) for v in R}; o[k] = {"mean": float(np.mean(list(a.values()))), "mean_link1": float(np.mean([a[v] for v in a if v.endswith("_1")])), "mean_link3": float(np.mean([a[v] for v in a if v.endswith("_3")])), "places": pl, "mean_place": float(np.mean(list(pl.values()))), "beats": {n: [sum(a[v] > x[v] for v in x), len(x)] for n, x in P.items()}}; print(k.ljust(11), round(o[k]["mean"], 4), round(o[k]["mean_link1"], 4), round(o[k]["mean_link3"], 4), "| mean place of 11:", round(o[k]["mean_place"], 1), "|", {n[:3].strip(): f"{b[0]}/{b[1]}" for n, b in o[k]["beats"].items()})
    for n, x in P.items():
        f = lambda e: round(float(np.mean([z for v, z in x.items() if v.endswith(e)])), 4); print(n.ljust(30), f(""), f("_1"), f("_3"), len(x))
    print("version     learned (se)     boosted  merged   best published"); [print(v.ljust(8), "%.4f (%.4f)" % tuple(R[v]["learned"]), "%.4f" % R[v]["boosted"][0], "%.4f" % R[v]["merged"][0], max((x.get(v, 0), n) for n, x in P.items())) for v in sorted(R)]
    o["repeat"] = {n: float(np.max([abs(R[v][k][0] - P[n][v]) for v in R])) for k, n in (("common", "M4B Common neighbours"), ("attachment", "M4A Preferential attachment"))}; print("largest gap to the published score of the same simple rule:", o["repeat"]); (OUT / "final.json").write_text(json.dumps(o, indent=1))


if __name__ == "__main__":
    {"judge": judge, "train": lambda: train(int(sys.argv[2])), "rules": lambda: score(int(sys.argv[2]), True), "score": lambda: score(int(sys.argv[2]))}[sys.argv[1]]()
