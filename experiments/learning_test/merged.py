"""Test 7 (PROTOCOL_7.md): one merged score from the learned method L and the shared-neighbours rule on titles.
LT_CUTOFF=2015 python3 merged.py dev     practice on test 6's used-up cases
LT_CUTOFF=2015 python3 merged.py final   once, on the 2020 cases of groups 5 to 9, with a model trained on groups 0 to 4"""
import json, sys, time
from pathlib import Path
import joblib, numpy as np
from joblib import Parallel, delayed
from scipy.stats import rankdata
H = Path(__file__).parent; sys.path[:0] = [str(H), str(H.parents[1] / "src")]
import engine_check as ec, engine_new as e, snapshot as s, test3, test4
OUT, L, R = H / "test7", "both_logistic", "title_shared"


def merge(S, w):
    """Weighted mean of the two percentile ranks among one topic's possible partners. w is the learned method's share."""
    n = len(S[L]); return (w * rankdata(S[L]) + (1 - w) * rankdata(S[R])) / n


def rrf(S, k=60):
    """Reciprocal-rank fusion: rewards being near the top of either list."""
    return 1 / (k + rankdata(-S[L])) + 1 / (k + rankdata(-S[R]))


def evaluate(W, M, C, old, later, make, n_random=20):
    """Same measures as engine_new.evaluate, for the two parents and the merged versions."""
    w = W.w; ix = {n: i for i, n in enumerate(w.num.tolist())}
    def one(c):
        a, b = ix.get(c["ai"]), ix.get(c["bi"]); r = {"reachable": False}
        if a is None:
            return r
        bs, S = e.scores(W, M, a, old); S = {**S, **make(S)}; rng = np.random.default_rng([e.SEED, c["ai"], c["bi"]]); tie = rng.random(len(bs)); hit = later[w.num[a]][w.num[bs]] >= 2
        r["top10"] = {k: float(hit[np.lexsort((tie, -v))[:10]].mean()) for k, v in S.items()}; r["n"] = len(bs); j = np.flatnonzero(bs == b) if b is not None else []
        if len(j):
            j = j[0]; o = np.flatnonzero(np.arange(len(bs)) != j); near = o[np.lexsort((tie[o], np.abs(w.s.rec[bs[o]] - w.s.rec[b])))[:n_random]]; f = lambda v, i: float(((v[j] > v[i]) + 0.5 * (v[j] == v[i])).mean())
            r |= {"reachable": True, "win": {k: f(v, near) for k, v in S.items()}, "pct": {k: f(v, o) for k, v in S.items()}, "rank": {k: int((v > v[j]).sum() + 1) for k, v in S.items()}}
        return r
    return Parallel(4, prefer="threads")(delayed(one)(c) for c in C)


def show(r):
    for k in [L, R] + [k for k in r if k.startswith("merged")]:
        print(k.ljust(16), *[f"{x} {100 * z:5.1f}" for x, z in r[k].items()], flush=True)


def dev():
    t = time.time(); T = test4.CUT; C = test3.load_json(ec.OUT / "final_rows.json.gz")[:500]; M = {L: joblib.load(ec.RAW / f"model{T}.joblib")[L]}; W = e.Worlds(T)
    old, later = test4.bands(sorted({c["ai"] for c in C}), [(0, T), (T + 1, 2020)], ("before", "after")); print("loaded", round(time.time() - t), "s", flush=True)
    res = e.summary(evaluate(W, M, C, old, later, lambda S: {**{f"merged_{w}": merge(S, w) for w in (0.25, 0.5, 0.75)}, "merged_rrf": rrf(S)})); OUT.mkdir(exist_ok=True); (OUT / "dev.json").write_text(json.dumps(res, indent=1)); show(res); print(round(time.time() - t), "s")


def fresh():
    """2020 cases of groups 5 to 9, without any paper or pair already used in test 5."""
    used = test3.load_json(H / "test5" / "cases.json.gz"); used = [c for c in used if c["group"] >= 7]; P = {c["paper"] for c in used}; Q = {frozenset((c["a"], c["b"])) for c in used}; no = ec._first(s.vocab()[1])
    return [{**c, "ai": no[c["a"]], "bi": no[c["b"]]} for c in test3.load_json(ec.OUT / "cases.json.gz") if c["group"] >= 5 and c["paper"] not in P and frozenset((c["a"], c["b"])) not in Q]


def final():
    F_ = OUT / "final_rows.json.gz"; assert not F_.exists(), "already run"; t = time.time(); tick = lambda x: print(x, round(time.time() - t), "s", flush=True); T = test4.CUT; C = fresh()
    W0 = e.Worlds(T - 5); tr = W0.w.topics(range(5), 700, 1); W = e.Worlds(T); tick(f"{len(C)} cases, {len(tr)} training topics")
    B = test4.bands(np.r_[W0.w.num[tr], sorted({c["ai"] for c in C})], [(0, T - 5), (T - 4, T)]); X, y, wt = e.train_rows(W0, tr, B[0], B[1]); M = e.fit(X, y, wt, [L]); joblib.dump(M, ec.RAW / "model2015_test7.joblib"); del X, W0; tick("trained")
    later, = test4.bands(sorted({c["ai"] for c in C}), [(T + 1, 2020)], ("before", "after")); res = evaluate(W, M, C, s.Rows(sorted(B[0]), B[0].M + B[1].M), later, lambda S: {"merged": merge(S, 0.5)}); test3.save_json(F_, [{**c, **r} for c, r in zip(C, res)]); tick("scored")


def engine(n=200):
    """The unchanged engine on the first n of the same cases."""
    import gc, multiprocessing
    from concurrent.futures import ProcessPoolExecutor
    ec.E = ec.load(test4.CUT); gc.freeze()
    with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork")) as ex:
        test3.save_json(OUT / "final_engine_rows.json.gz", list(ex.map(ec.one, fresh()[:n])))


def judge():
    Z = test3.load_json(OUT / "final_rows.json.gz"); G = {r["paper"]: r["win"]["G"] for r in test3.load_json(OUT / "final_engine_rows.json.gz")}; top = np.array([r["ai"] for r in Z]); K = "merged"; ok = lambda c: c["ci95"][0] > 0
    win = lambda k: np.array([r["win"][k] if r["reachable"] else 0.5 for r in Z]); fwd = lambda k: np.array([r["top10"][k] if "top10" in r else 0.0 for r in Z]); E = np.array([r["paper"] in G for r in Z]); g = np.array([G[r["paper"]] for r in Z if r["paper"] in G])
    rules = [p + q for p in ("", "title_") for q in e.RULES]; o = {"summary": e.summary(Z), "engine_cases": len(g), "engine_win": float(g.mean()), "vs_engine": e.cluster(win(K)[E] - g, top[E])}
    for n, f in (("reverse_vs", win), ("forward_vs", fwd)):
        o[n] = {q: e.cluster(f(K) - f(q), top) for q in rules}; o[n + "_learned"] = e.cluster(f(K) - f(L), top)
    o["mark1_beats_engine"], o["mark2_reverse"], o["mark3_forward"] = ok(o["vs_engine"]), all(map(ok, o["reverse_vs"].values())), all(map(ok, o["forward_vs"].values())); o["PASS"] = bool(o["mark1_beats_engine"] and o["mark2_reverse"] and o["mark3_forward"])
    (OUT / "final.json").write_text(json.dumps(o, indent=1)); show(o["summary"]); print(json.dumps({k: v for k, v in o.items() if k != "summary"}))


def redraw():
    """Recheck: the saved model with new random partners, and the headline numbers recomputed in plain Python."""
    Z = test3.load_json(OUT / "final_rows.json.gz"); M = joblib.load(ec.RAW / "model2015_test7.joblib"); T = test4.CUT; W = e.Worlds(T); old, later = test4.bands(sorted({r["ai"] for r in Z}), [(0, T), (T + 1, 2020)], ("before", "after")); e.SEED = 777
    N = evaluate(W, M, [{k: r[k] for k in ("ai", "bi")} for r in Z], old, later, lambda S: {"merged": merge(S, 0.5)})
    for k in ("merged", L, R):
        a, b = ([r["win"][k] if r["reachable"] else 0.5 for r in X] for X in (Z, N)); print(k.ljust(16), "first draw", round(100 * sum(a) / len(a), 1), "| new draw", round(100 * sum(b) / len(b), 1), "| top 10", round(100 * sum(r["top10"][k] if "top10" in r else 0 for r in N) / len(N), 1))


if __name__ == "__main__":
    {"dev": dev, "final": final, "engine": engine, "judge": judge, "redraw": redraw}[sys.argv[1]]()
