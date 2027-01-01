"""Test 5, step 2: a cross-field method for the engine. Differences from G: looks at every concept of another field, checks newness in the
whole literature, and ranks with a model trained on which links formed later.
Two views of the literature: 'tags' (780,000 sampled papers, all tags) and 'titles' (every English article, only tags named in its own title).
python3 engine_new.py dev   stand in 2003, real papers of 2008; nothing later is read"""
import collections, json, random, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, scipy.sparse as sp
import joblib
from joblib import Parallel, delayed
H = Path(__file__).parent; sys.path[:0] = [str(H), str(H.parents[1] / "src")]
import engine_check as ec, explore, model as m, run, snapshot as s, test3, test4, titles
SEED, OUT, RULES = 20270103, ec.OUT, ["popularity", "growing", "similarity", "path", "shared", "spread"]


def _title_rows(a):
    p, T, col = a; Z = np.load(p); n = Z["n"].astype(np.int64); r = np.repeat(np.arange(len(n)), n); y = Z["year"]; kw = Z["kw"]
    k = Z["hit"] & (y[r] <= (min(T, 2008) if titles.NEW and p.parent == titles.OUT else T)) & (y[r] >= test4.LO); k &= col[kw] >= 0; c = np.bincount(r[k], minlength=len(n)); k &= c[r] > 1; u, rr = np.unique(r[k], return_inverse=True); return rr, col[kw[k]], y[u]


class Worlds:
    """Both views as of T, over the same concepts."""
    def __init__(self, T):
        self.w = w = test4.World(T); col = np.full(len(s.vocab()[0]) + 1, -1, np.int32); col[w.num] = np.arange(len(w.num)); R, C, Y, n = [], [], [], 0
        with ProcessPoolExecutor(4) as ex:
            for r, c, y in ex.map(_title_rows, [(p, T, col) for p in titles.paths()], chunksize=16):
                R.append(r + n); C.append(c); Y.append(y); n += len(y)
        V = len(w.num); R.append(np.arange(V) + n); C.append(np.arange(V)); Y.append(np.full(V, T)); y = np.concatenate(Y); assert y.max() <= T      # one blank paper per concept keeps every concept defined
        X = sp.csr_matrix((np.ones(sum(map(len, R)), np.float32), (np.concatenate(R), np.concatenate(C))), (n + V, V)); old = m.MIN_DF, m.MAX_SHARE; m.MIN_DF, m.MAX_SHARE = 1, 1.0
        try:
            self.t = explore.Rich(X, y, np.zeros(len(y), int), w.s.names, T)
        finally:
            m.MIN_DF, m.MAX_SHARE = old
        assert len(self.t.vocab) == V; self.title_papers = n

    def feats(self, a, bs):
        return np.column_stack([self.w.s.rich(a, bs), self.t.rich(a, bs)])


K = len(explore.COLS); VIEWS = {"tags": slice(0, K), "titles": slice(K, 2 * K), "both": slice(0, 2 * K)}


def train_rows(W, a_s, old, new, neg=600):
    w = W.w
    def one(a):
        rng = np.random.default_rng([SEED, int(a)]); bs = w.partners(a, old[w.num[a]]); hit = new[w.num[a]][w.num[bs]] >= 2; F = W.feats(a, bs); p, q = np.flatnonzero(hit), np.flatnonzero(~hit)
        hard = q[np.argsort(-F[q, explore.COLS.index("path")], kind="stable")[:neg]]; rest = np.setdiff1d(q, hard); easy = rng.choice(rest, min(neg, len(rest)), replace=False)
        return F[np.r_[p, hard, easy]], np.r_[np.ones(len(p)), np.zeros(len(hard) + len(easy))], np.r_[np.ones(len(p) + len(hard)), np.full(len(easy), len(rest) / max(1, len(easy)))]
    r = Parallel(4, prefer="threads")(delayed(one)(a) for a in a_s); return [np.concatenate([x[i] for x in r]) for i in range(3)]


def fit(F, y, w, kinds):
    import lightgbm as lgb
    M = {}
    for k in kinds:
        view, kind = k.split("_"); G = F[:, VIEWS[view]]
        M[k] = run.fit(m.make_models()["logistic"], G, y.astype(int), w) if kind == "logistic" else lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=200, subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=1.0, random_state=0, n_jobs=4, verbose=-1).fit(G, y.astype(int), sample_weight=w)
    return M


def scores(W, M, a, old):
    bs = W.w.partners(a, old[W.w.num[a]]); F = W.feats(a, bs); out = {}
    for v, pre in (("tags", ""), ("titles", "title_")):
        G = F[:, VIEWS[v]]; out |= {pre + q: x for q, x in {**m.simple_scores(G), "spread": G[:, explore.COLS.index("spread")]}.items()}
    return bs, {**out, **{k: mod.predict_proba(F[:, VIEWS[k.split("_")[0]]])[:, 1] for k, mod in M.items()}}


def evaluate(W, M, C, old, later):
    """Per case: real partner against 20 random partners of near-equal popularity; its place among all partners; and how the topic's own top 10 fared later."""
    w = W.w; ix = {n: i for i, n in enumerate(w.num.tolist())}
    def one(c):
        a, b = ix.get(c["ai"]), ix.get(c["bi"]); r = {"reachable": False}
        if a is None:
            return r
        bs, S = scores(W, M, a, old); rng = np.random.default_rng([SEED, c["ai"], c["bi"]]); tie = rng.random(len(bs)); hit = later[w.num[a]][w.num[bs]] >= 2
        r["top10"] = {k: float(hit[np.lexsort((tie, -v))[:10]].sum() / 10) for k, v in S.items()}; r["n"] = len(bs); j = np.flatnonzero(bs == b) if b is not None else []
        if len(j):
            j = j[0]; o = np.flatnonzero(np.arange(len(bs)) != j); near = o[np.lexsort((tie[o], np.abs(w.s.rec[bs[o]] - w.s.rec[b])))[:20]]; f = lambda v, i: float(((v[j] > v[i]) + 0.5 * (v[j] == v[i])).mean())
            r |= {"reachable": True, "win": {k: f(v, near) for k, v in S.items()}, "pct": {k: f(v, o) for k, v in S.items()}, "rank": {k: int((v > v[j]).sum() + 1) for k, v in S.items()}}
        return r
    return Parallel(4, prefer="threads")(delayed(one)(c) for c in C)


def summary(R):
    ks = next(r for r in R if "top10" in r)["top10"]; Q = [r for r in R if r["reachable"]]
    return {"cases": len(R), "reachable": len(Q), "partners": float(np.median([r["n"] for r in Q])), **{k: {"win": float(np.mean([r["win"][k] if r["reachable"] else 0.5 for r in R])), "percentile": float(np.mean([r["pct"][k] for r in Q])),
            "top100": float(np.mean([r["reachable"] and r["rank"][k] <= 100 for r in R])), "top1000": float(np.mean([r["reachable"] and r["rank"][k] <= 1000 for r in R])), "forward_top10": float(np.mean([r["top10"][k] for r in R if "top10" in r]))} for k in ks}}


def find_cases(w, year, groups, cap=2, limit=400):
    names, ids = s.vocab()[1], s.vocab()[0]; home = dict(zip(w.num.tolist(), w.home.tolist()))
    with ProcessPoolExecutor(4) as ex:
        out = [x for r in ex.map(ec._pairs, [(p, home, year) for p in titles.paths()], chunksize=16) for x in r]
    out = [x for x in out if run.group(ids[x[3]]) in groups]; n, = ec.count([(x[3], x[4]) for x in out], [(0, year - 1)], ("before",)); out = [x for x, k in zip(out, n) if k == 0]
    random.Random(SEED).shuffle(out); seen, per, C = set(), collections.Counter(), []
    for wid, t, f, a, b in out:
        if wid not in seen and (a, b) not in seen and per[a] < cap:
            seen |= {wid, (a, b)}; per[a] += 1; C.append({"paper": f"W{wid}", "title": t, "ai": a, "bi": b, "a": names[a], "b": names[b]})
    return C[:limit]


def dev():
    t = time.time(); tick = lambda x: print(x, round(time.time() - t), "s", flush=True)
    W0 = Worlds(1998); tr = W0.w.topics(range(7), 700, 1); tick(f"1998: {len(W0.w.num)} concepts, {W0.title_papers} title papers"); W1 = Worlds(2003); tick(f"2003: {len(W1.w.num)} concepts, {W1.title_papers} title papers")
    C = find_cases(W1.w, 2008, (7, 8, 9)); tick(f"{len(C)} cases"); ai = {c["ai"] for c in C}
    B = test4.bands(np.r_[W0.w.num[tr], sorted(ai)], [(0, 1998), (1999, 2003), (2004, 2008)]); tick("links counted"); F, y, wt = train_rows(W0, tr, B[0], B[1]); tick(f"training rows {len(y)}, hits {int(y.sum())}")
    M = fit(F, y, wt, ["tags_logistic", "titles_logistic", "both_logistic", "both_trees"]); del F; tick("trained"); R = evaluate(W1, M, C, s.Rows(sorted(B[0]), B[0].M + B[1].M), B[2]); r = summary(R); tick("scored")
    (OUT / "dev.json").write_text(json.dumps(r, indent=1)); print({k: v for k, v in r.items() if not isinstance(v, dict)})
    for k, v in r.items():
        if isinstance(v, dict):
            print(k.ljust(18), *[f"{x} {100 * z:5.1f}" for x, z in v.items()])


def cluster(d, topic, seed=1):
    """Mean difference with a 95% interval that resamples topics, not cases."""
    u, i = np.unique(topic, return_inverse=True); g = np.bincount(i, d) ; c = np.bincount(i); rng = np.random.default_rng(seed); k = rng.integers(0, len(u), (10000, len(u)))
    return {"diff": float(np.mean(d)), "ci95": np.percentile(g[k].sum(1) / c[k].sum(1), [2.5, 97.5]).tolist()}


def final():
    """Once per cut-off, on reserved 2020 cases. Test 5: papers to 2008, groups 8 and 9. Test 6: papers to 2015, groups 0 to 4."""
    T = test4.CUT; test_groups, train_groups = ((8, 9), range(7)) if T == 2008 else (range(5), range(5, 10))
    F_ = OUT / "final_rows.json.gz"; assert not F_.exists(), "already run"; t = time.time(); tick = lambda x: print(x, round(time.time() - t), "s", flush=True)
    no = ec._first(s.vocab()[1]); C = [{**c, "ai": no[c["a"]], "bi": no[c["b"]]} for c in test3.load_json(OUT / "cases.json.gz") if c["group"] in test_groups]
    W0 = Worlds(T - 5); tr = W0.w.topics(train_groups, 700, 1); W1 = Worlds(T); tick(f"{len(C)} cases, {len(tr)} training topics, {len(W1.w.num)} concepts, {W1.title_papers} title papers")
    B = test4.bands(np.r_[W0.w.num[tr], sorted({c["ai"] for c in C})], [(0, T - 5), (T - 4, T)]); F, y, wt = train_rows(W0, tr, B[0], B[1]); tick(f"training rows {len(y)}, hits {int(y.sum())}")
    M = fit(F, y, wt, ["titles_logistic", "both_logistic"]); joblib.dump(M, ec.RAW / f"model{T}.joblib"); del F, W0
    later, = test4.bands(sorted({c["ai"] for c in C}), [(T + 1, 2020)], ("before", "after")); R = evaluate(W1, M, C, s.Rows(sorted(B[0]), B[0].M + B[1].M), later); test3.save_json(F_, [{**c, **r} for c, r in zip(C, R)]); tick("scored")


def judge():
    """Needs final_rows and final_engine_rows (the unchanged engine on the same cases)."""
    R = test3.load_json(OUT / "final_rows.json.gz"); G = {r["paper"]: r for r in test3.load_json(OUT / "final_engine_rows.json.gz")}; assert set(G) <= {r["paper"] for r in R}; E = np.array([r["paper"] in G for r in R]); top = np.array([r["ai"] for r in R])
    win = lambda k: np.array([r["win"][k] if r["reachable"] else 0.5 for r in R]); fwd = lambda k: np.array([r["top10"][k] if "top10" in r else 0.0 for r in R]); ok = lambda c: c["ci95"][0] > 0
    rules = [p + q for p in ("", "title_") for q in RULES]; L, T = "both_logistic", "titles_logistic"; out = {"summary": summary(R), "engine_win": {k: float(np.mean([G[r["paper"]]["win"][k] for r in R if r["paper"] in G])) for k in ("G", "G_without_pool", "P")}}
    out["vs_engine"] = {k: cluster(win(L)[E] - np.array([G[r["paper"]]["win"][k] for r in R if r["paper"] in G]), top[E]) for k in ("G", "G_without_pool", "P")}
    out["reverse_vs"], out["forward_vs"] = ({q: cluster(f(L) - f(q), top) for q in rules} for f in (win, fwd)); out["titles_only_win_vs_chance"] = cluster(win(T) - 0.5, top)
    out["titles_only_vs"] = {n: {q: cluster(f(T) - f(q), top) for q in rules if q.startswith("title_")} for n, f in (("reverse", win), ("forward", fwd))}
    out["mark1_beats_engine"], out["mark2_reverse"], out["mark3_forward"] = ok(out["vs_engine"]["G"]), all(map(ok, out["reverse_vs"].values())), all(map(ok, out["forward_vs"].values()))
    out["PASS"] = bool(out["mark1_beats_engine"] and out["mark2_reverse"] and out["mark3_forward"]); (OUT / "final.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"dev": dev, "final": final, "judge": judge}[sys.argv[1]]()
