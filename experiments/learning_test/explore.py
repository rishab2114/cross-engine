"""Second round of methods, development years only (papers <= 2014 are the latest ever loaded).
Choose on the 200 development anchors already used; confirm on development anchors never used before.
python3 explore.py select | confirm"""
import json, sys, time
from pathlib import Path
import numpy as np, scipy.sparse as sp
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier
H = Path(__file__).parent; sys.path.insert(0, str(H))
import model as m, run

EXTRA = ["spread", "spread_recent", "path_recent", "path_mixed", "path_growth", "spread3", "shared_recent", "common_recent", "surprise", "emb_big"]
RANKED = ["path", "shared", "resource", "similarity", "spread", "spread_recent", "path_recent", "path_mixed", "spread3", "emb_big"]
COLS = m.FEATURES + EXTRA + ["r_" + k for k in RANKED]


class Rich(m.Snapshot):
    """Adds recent-years versions of the graph and an 'expected future co-count' (spread) feature."""
    def __init__(self, X, year, field, names, T):
        super().__init__(X, year, field, names, T)
        P = X[(year <= T) & (year > T - 5)][:, self.vocab].astype(np.float32)
        self.Cr = self._co(P); r = np.maximum(self.rec, 1)
        self.Br = self.Cr.copy(); self.Br.data[:] = 1; self.degr = np.maximum(np.asarray(self.Br.sum(1)).ravel(), 1)
        D = sp.diags(1 / np.sqrt(r)); self.Wr = (D @ self.Cr @ D).tocsr()
        self.S, self.Sr = (sp.diags(1 / self.df) @ self.C).tocsr(), (sp.diags(1 / r) @ self.Cr).tocsr()
        M = self.W + self.Wr; U, s, Vt = m.randomized_svd(M, 200, random_state=0); self.U, self.V = (U * s).astype(np.float32), Vt.T.astype(np.float32)

    def rich(self, a, bs):
        row = lambda M: np.asarray(M.todense()).ravel()[bs]
        F = self.features(a, bs); g = lambda k: F[:, m.FEATURES.index(k)]
        s1 = self.C[a] @ self.S; pr = row(self.Wr[a] @ self.Wr); exp = self.deg[a] * self.deg[bs] / len(self.vocab)
        e = {"spread": np.log1p(row(s1)), "spread_recent": np.log1p(row(self.Cr[a] @ self.Sr)), "path_recent": pr,
             "path_mixed": row(self.Wr[a] @ self.W) + row(self.W[a] @ self.Wr), "path_growth": np.log((pr + 1e-3) / (g("path") + 1e-3)),
             "spread3": np.log1p(np.asarray(self.S.T @ np.asarray(s1.todense()).ravel()).ravel()[bs]),
             "shared_recent": row(self.Br[a].multiply(1 / np.log(self.degr + 1)).tocsr() @ self.Br), "common_recent": np.log1p(row(self.Br[a] @ self.Br)),
             "surprise": (np.expm1(g("common")) - exp) / np.sqrt(exp), "emb_big": self.V[bs] @ self.U[a]}
        F = np.column_stack([F] + [np.asarray(e[k], np.float32) for k in EXTRA]); c = {k: i for i, k in enumerate(m.FEATURES + EXTRA)}
        n = len(bs); R = [-np.log((np.argsort(np.argsort(-F[:, c[k]], kind="stable"), kind="stable") + 1) / n).astype(np.float32) for k in RANKED]
        return np.column_stack([F] + R)


def rows(s, fut, anc, seed, neg=600):
    def one(a):
        rng = np.random.default_rng([seed, int(a)]); bs = s.candidates(a); y = np.asarray(fut[a].todense()).ravel()[bs]
        F = s.rich(a, bs); hit = y >= 2; q = np.flatnonzero(~hit); p = np.flatnonzero(hit)
        hard = q[np.argsort(-F[q, COLS.index("path")], kind="stable")[:neg]]; rest = np.setdiff1d(q, hard); easy = rng.choice(rest, min(neg, len(rest)), replace=False)
        i = np.r_[p, hard, easy]; w = np.r_[np.ones(len(p) + len(hard)), np.full(len(easy), len(rest) / max(1, len(easy)))]
        return F[i], y[i], w, len(i)
    r = Parallel(4, prefer="threads")(delayed(one)(a) for a in anc)
    return np.vstack([x[0] for x in r]), np.concatenate([x[1] for x in r]), np.concatenate([x[2] for x in r]), [x[3] for x in r]


def fit_all(F, y, w, grp, seed=0):
    import lightgbm as lgb
    hit = (y >= 2).astype(int); base = dict(learning_rate=0.05, n_estimators=300, num_leaves=15, min_child_samples=100, reg_lambda=1.0, subsample=0.8,
                                          subsample_freq=1, colsample_bytree=0.7, random_state=seed, n_jobs=4, verbose=-1)
    gain = np.minimum(np.ceil(np.log2(np.maximum(y, 1))), 5).astype(int)
    out = {"rich_logistic": run.fit(m.make_models()["logistic"], F, hit, w), "rich_boost": lgb.LGBMClassifier(**base).fit(F, hit, sample_weight=w),
           "rank_hit": lgb.LGBMRanker(objective="lambdarank", lambdarank_truncation_level=20, **base).fit(F, hit, group=grp),
           "rank_count": lgb.LGBMRanker(objective="lambdarank", lambdarank_truncation_level=20, label_gain=[0, 1, 2, 3, 4, 5], **base).fit(F, gain, group=grp)}
    return {k: (lambda G, v=v: v.predict_proba(G)[:, 1] if hasattr(v, "predict_proba") else v.predict(G)) for k, v in out.items()}


def scores(F, mods):
    z = {k: f(F) for k, f in mods.items()}
    rk = lambda v: -np.log((np.argsort(np.argsort(-v, kind="stable"), kind="stable") + 1) / len(v))
    if len(z) > 1:
        z["blend"] = sum(rk(z[k]) for k in ("rich_logistic", "rich_boost", "rank_hit", "rank_count"))
    return z


def evaluate(s, fut, anc, mods, first):
    def one(a):
        rng = np.random.default_rng([run.SEED, int(a)]); bs = s.candidates(a); F = s.rich(a, bs); B = F[:, :len(m.FEATURES)]
        hit = np.asarray(fut[a].todense()).ravel()[bs] >= 2
        sc = {**m.simple_scores(B), "first_model": first(B), "spread_rule": F[:, COLS.index("spread")], "recent_path_rule": F[:, COLS.index("path_recent")], **scores(F, mods)}
        mp = m.matched_pairs(s.rec[bs], hit, rng)
        return {"random": float(hit.mean()), "top10": {k: m.top10(v, hit, rng) for k, v in sc.items()}, "win": {k: m.win_rate(v, mp) for k, v in sc.items()} if len(mp) else None}
    return Parallel(4, prefer="threads")(delayed(one)(a) for a in anc)


def main(stage):
    t = time.time(); X, yr, fl, names, kids = run.load(2014)
    s0 = Rich(X, yr, fl, names, 2004); f0 = run.future(X, yr, s0, 2005, 2009); tr = run.anchors(s0, kids, range(5), 600, 1)
    F, y, w, grp = rows(s0, f0, tr, run.SEED); print("train", F.shape, round(time.time() - t), "s", flush=True)
    if stage == "select":
        mods = fit_all(F, y, w, grp)
    else:  # confirm only the method already chosen
        assert json.loads((H / "explore_select.json").read_text())["chosen"] == "rich_logistic"
        lr = run.fit(m.make_models()["logistic"], F, (y >= 2).astype(int), w); mods = {"rich_logistic": lambda G: lr.predict_proba(G)[:, 1]}
    F1, y1, w1 = run.train_set(s0, f0, tr, np.random.default_rng(run.SEED))
    lg = run.fit(m.make_models()["logistic"], F1, y1, w1); print("fit", round(time.time() - t), "s", flush=True)
    s1 = Rich(X, yr, fl, names, 2009); al = run.anchors(s1, kids, (5, 6), 10**6, 2); anc = al[:200] if stage == "select" else al[200:600]
    res = evaluate(s1, run.future(X, yr, s1, 2010, 2014), anc, mods, lambda B: lg.predict_proba(B)[:, 1]); r = run.means(res)
    r["available_dev_anchors"] = len(al); new = ["rich_logistic", "rich_boost", "rank_hit", "rank_count", "blend"]
    if stage == "select":
        r["chosen"] = max(new, key=lambda k: r["top10"][k])
    else:
        c = json.loads((H / "explore_select.json").read_text())["chosen"]; r["chosen"] = c; wr = [q for q in res if q["win"]]
        r["vs"] = {b: {"top10": m.boot([q["top10"][c] - q["top10"][b] for q in res], 1), "relative": r["top10"][c] / r["top10"][b] - 1,
                       "win": m.boot([q["win"][c] - q["win"][b] for q in wr], 1)} for b in m.SIMPLE + ["first_model", "spread_rule", "recent_path_rule"]}
    (H / f"explore_{stage}.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1), round(time.time() - t), "s")


if __name__ == "__main__":
    main(sys.argv[1])
