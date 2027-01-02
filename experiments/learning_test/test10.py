"""Test 10 (PROTOCOL_10.md): how many years ahead does the frozen learned recipe predict first links between topics of different fields?
LT_CUTOFF=<T> python3 test10.py prep | train | score [n topics, trial]      python3 test10.py judge"""
import hashlib, json, os, sys, time
from pathlib import Path
import joblib, numpy as np
from joblib import Parallel, delayed
from scipy.stats import rankdata, spearmanr
H = Path(__file__).parent; sys.path[:0] = [str(H), str(H.parents[1] / "src")]
import engine_new as e, explore, merged as g, old_titles, snapshot as s, test3, test4, titles
CUTS, HOR, LAST, N_TEST, SEED = (1994, 1999, 2004, 2009, 2014, 2019), (1, 2, 3, 5, 7, 10, 15, 20), 2024, 1000, 20270110
T = test4.CUT; OUT = H / "test10"; RAW = s.DIR.parent / "learning_test10"; C = explore.COLS; K = len(C)
SIMPLE = {"popularity": "rec_b", "attachment": "deg_b", "growing": None, "similarity": "similarity", "path": "path", "common": "common", "adamic_adar": "shared", "resource": "resource", "spread": "spread"}; RULES = [v + k for v in ("", "title_") for k in SIMPLE]; ALL = ["learned"] + RULES
METRICS = ("top10", "top10_two", "top100", "auc", "auc_window", "pr", "place")
titles.paths = lambda: [p for d in (titles.OUT, s.DIR / "titles_2009_2024", old_titles.OLD) for p in sorted(d.glob("*.npz"))]


def sealed(kid):
    """One topic in five is locked away for test 14: never a training or test topic in tests 10 to 13."""
    return int(hashlib.sha256(f"test14|{kid}".encode()).hexdigest(), 16) % 5 == 0


def topics(w, groups, n, seed):
    return w.topics(groups, n, seed, skip={k for k in w.kids if sealed(k)})


def prep():
    if not (test4.RAW / "sample.npz").exists():
        test4.sample()


def train():
    """The recipe of tests 5-8 and of the engine command: learn from links formed in the five years before the cut-off."""
    t = time.time(); RAW.mkdir(exist_ok=True); W0 = e.Worlds(T - 5); tr = topics(W0.w, range(5), 700, 1); B = test4.bands(W0.w.num[tr], [(0, T - 5), (T - 4, T)], ("before",)); X, y, wt = e.train_rows(W0, tr, *B); M = e.fit(X, y, wt, [g.L]); joblib.dump(M, RAW / f"model_{T}.joblib"); print(T, "trained on", len(tr), "topics,", int(y.sum()), "links", round(time.time() - t), "s")


def measure(v, first, two, hs, tie):
    """One method, one topic. first[i]: window (1..) in which the pair is first linked, 0 if never by the last horizon."""
    o = np.lexsort((tie, -v)); f = first[o]; r = rankdata(v); n = len(v); R = np.full((len(METRICS), len(HOR)), np.nan, np.float32)
    for j in range(len(hs)):
        pos = (f > 0) & (f <= j + 1); k = int(pos.sum()); R[0, j], R[1, j], R[2, j] = pos[:10].mean(), (two[j][o][:10] >= 2).mean(), pos[:100].mean(); q = (first > 0) & (first <= j + 1); w = first == j + 1; m = int(w.sum())
        if k:
            R[3, j] = (r[q].sum() - k * (k + 1) / 2) / (k * (n - k)) if n > k else np.nan; i = np.flatnonzero(pos); R[5, j] = float((np.arange(1, k + 1) / (i + 1)).mean()); R[6, j] = float(np.median(i + 1) / n)
        if m:
            z = w | ~q; rr = rankdata(v[z]); R[4, j] = (rr[w[z]].sum() - m * (m + 1) / 2) / (m * (z.sum() - m))
    l = first > 0; return R, (spearmanr(-v[l], first[l])[0] if l.sum() > 4 and np.ptp(v[l]) > 0 and np.ptp(first[l]) > 0 else np.nan)


def score(n=N_TEST, name="final"):
    f = OUT / f"{name}_{T}.npz"; assert not f.exists(), "already run"; OUT.mkdir(exist_ok=True); t = time.time(); W = e.Worlds(T); w = W.w; M = joblib.load(RAW / f"model_{T}.joblib")[g.L]; te = topics(w, range(5, 10) if name == "final" else range(5), n, SEED); hs = [h for h in HOR if T + h <= LAST]; spans = [(0, T)] + [(T + a + 1, T + b) for a, b in zip((0,) + HOR, hs)]; print(T, "world", round(time.time() - t), "s, horizons", hs, flush=True)
    rows, yr, base, size = [], [], [], []
    for lo in range(0, len(te), 250):
        block = te[lo:lo + 250]; B = test4.bands([w.num[a] for a in block], spans, ("before", "after"))
        def one(a):
            bs = w.partners(a, B[0][w.num[a]]); F = W.feats(a, bs); D = np.stack([b[w.num[a]][w.num[bs]] for b in B[1:]]); cum = np.cumsum(D, 0); first = np.where(cum[-1] > 0, (cum > 0).argmax(0) + 1, 0); tie = np.random.default_rng([SEED, int(w.num[a])]).random(len(bs)); S = [M.predict_proba(F)[:, 1]]
            for v in (0, K):
                S += [F[:, v + C.index("rec_b")] + F[:, v + C.index("grow_b")] if c is None else F[:, v + C.index(c)] for c in SIMPLE.values()]
            r = [measure(x, first, cum, hs, tie) for x in S]; return np.stack([x[0] for x in r]), [x[1] for x in r], [float((c > 0).mean()) for c in cum] + [np.nan] * (len(HOR) - len(hs)), len(bs)
        for a, b, c, d in Parallel(4, prefer="threads")(delayed(one)(a) for a in block):
            rows.append(a); yr.append(b); base.append(c); size.append(d)
        print(T, min(lo + 250, len(te)), "of", len(te), round(time.time() - t), "s", flush=True)
    np.savez_compressed(f, R=np.stack(rows).astype(np.float16), year=np.array(yr, np.float32), base=np.array(base, np.float32), size=np.array(size), topic=w.num[te], home=w.home[te])


def pooled(Z, met, h, alpha, seed=1, draws=4000):
    """Learned minus each rule at horizon h: equal weight per cut-off, resampling topics (one topic can appear at several cut-offs)."""
    j, k = HOR.index(h), METRICS.index(met); use = [c for c in CUTS if c + h <= LAST]; u = np.unique(np.concatenate([Z[c]["topic"] for c in use])); G = np.random.default_rng(seed).poisson(1, (draws, len(u))).astype(np.float32); P, B, by = [], 0, {}
    for c in use:
        x = Z[c]["R"][:, :, k, j].astype(np.float64); ok = ~np.isnan(x).any(1); x = x[ok]; g_ = G[:, np.searchsorted(u, Z[c]["topic"][ok])]; P.append(x.mean(0)); B = B + (g_ @ x) / g_.sum(1, keepdims=True); by[c] = x.mean(0)
    m = np.mean(P, 0); B = B / len(use); d = B[:, :1] - B[:, 1:]; lo, hi = np.percentile(d, [100 * alpha / 2, 100 - 100 * alpha / 2], axis=0); return m, lo, hi, by


def judge():
    Z = {c: dict(np.load(OUT / f"final_{c}.npz")) for c in CUTS}; A = 0.05 / 7; o = {}
    for met, gain in (("top10", 0.10), ("auc_window", 0.005), ("top10_two", None), ("top100", None), ("auc", None), ("pr", None), ("place", None)):
        for h in HOR:
            m, lo, hi, by = pooled(Z, met, h, A); b = int(np.argmin(m[1:]) if met == "place" else np.argmax(m[1:])); strong = {c: float(v[1:].min() if met == "place" else v[1:].max()) for c, v in by.items()}; r = {"learned": float(m[0]), "best_rule": RULES[b], "best": float(m[1 + b]), "lower": float(lo[b]), "upper": float(hi[b]), "beats_all": bool((hi < 0).all() if met == "place" else (lo > 0).all()), "cutoffs": {c: [float(v[0]), strong[c]] for c, v in by.items()}, "rules": dict(zip(RULES, m[1:].tolist()))}
            r["every_cutoff"] = all((a < b_) if met == "place" else (a > b_) for a, b_ in r["cutoffs"].values())
            if gain:
                r["gain_ok"] = bool(r["learned"] >= r["best"] * (1 + gain) if met == "top10" else r["learned"] - r["best"] >= gain); r["reliable"] = bool(r["beats_all"] and r["every_cutoff"] and r["gain_ok"])
            o.setdefault(met, {})[h] = r
    o["random"] = {h: float(np.mean([np.nanmean(Z[c]["base"][:, HOR.index(h)]) for c in CUTS if c + h <= LAST])) for h in HOR}; o["year_order"] = {m: float(np.mean([np.nanmean(Z[c]["year"][:, i]) for c in CUTS if c < 2019])) for i, m in enumerate(ALL)}; o["topics"] = {c: len(Z[c]["topic"]) for c in CUTS}
    for met in ("top10", "auc_window"):
        ok = [o[met][h]["reliable"] for h in HOR]; run = next((i for i, x in enumerate(ok) if not x), len(ok)); o[met + "_range"] = {"consecutive_from_1": list(HOR[:run]), "all_reliable": [h for h, x in zip(HOR, ok) if x], "largest_gain_at": max((h for h in HOR), key=lambda h: o[met][h]["learned"] - o[met][h]["best"]), "furthest_evaluated": HOR[-1]}
    (OUT / "final.json").write_text(json.dumps(o, indent=1))
    for met in ("top10", "auc_window", "top10_two", "top100", "auc", "pr", "place"):
        print(met); [print("  ", str(h).rjust(2), "y | learned", round(100 * r["learned"], 2), "| best rule", r["best_rule"], round(100 * r["best"], 2), "| diff", [round(100 * x, 2) for x in (r["learned"] - r["best"], r["lower"], r["upper"])], "| beats all", r["beats_all"], "| every cut-off", r["every_cutoff"], "| RELIABLE" if r.get("reliable") else "", "| random", round(100 * o["random"][h], 2) if met == "top10" else "") for h, r in o[met].items()]
    print({k: o[k] for k in ("top10_range", "auc_window_range", "topics")}); print("order of years", {k: round(v, 3) for k, v in o["year_order"].items()})


if __name__ == "__main__":
    {"prep": prep, "train": train, "score": lambda: score(), "trial": lambda: score(120, "trial"), "judge": judge}[sys.argv[1]]()
