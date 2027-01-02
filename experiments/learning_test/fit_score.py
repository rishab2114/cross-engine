"""Test 16: partners that fit THIS topic, not partners that fit every topic.
Everything is a matrix, topics x partners, so a partner can be compared across topics.
LT_CUTOFF=<T> python3 fit_score.py dev | final      python3 fit_score.py judge"""
import collections, json, sys, time
from pathlib import Path
import joblib, numpy as np
from joblib import Parallel, delayed
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
import test10 as t
e, g, C, K, T = t.e, t.g, t.C, t.K, t.T; AHEAD, REF, SEED = 5, 300, 20270116; OUT = t.H / "test16"; BOTH = [k for k in range(2 * K)]


def train_fit(n=700, per=40, neg=4):
    """Learn what makes a topic fit a partner: a linked pair (a, b) against other topics a' with the SAME partner b, not linked in those years.
    The partner's own popularity cancels out, so it cannot be learned."""
    W0 = e.Worlds(T - 5); w = W0.w; tr = t.topics(w, range(5), n, 1); old, new = t.test4.bands(w.num[tr], [(0, T - 5), (T - 4, T)], ("before",)); rng = np.random.default_rng(SEED)
    cand = [w.partners(a, old[w.num[a]]) for a in tr]; free = np.zeros((len(tr), len(w.num)), bool); hit = np.zeros_like(free)
    for i, a in enumerate(tr):
        free[i, cand[i]] = True; hit[i] = free[i] & (new[w.num[a]][w.num] >= 2)
    any_ = np.stack([new[w.num[a]][w.num] > 0 for a in tr]); P = []
    for i in range(len(tr)):
        for b in rng.permutation(np.flatnonzero(hit[i]))[:per]:
            o = np.flatnonzero(free[:, b] & ~any_[:, b]); P += [(i, j, b) for j in rng.choice(o, min(neg, len(o)), replace=False)]
    P = np.array(P); need = collections.defaultdict(list); [need[i].append((r, 0, b)) for r, (i, _, b) in enumerate(P)]; [need[j].append((r, 1, b)) for r, (_, j, b) in enumerate(P)]; X = np.zeros((2, len(P), 2 * K), np.float32)
    def one(i):
        q = np.array(need[i]); X[q[:, 1], q[:, 0]] = W0.feats(tr[i], cand[i])[np.searchsorted(cand[i], q[:, 2])]
    Parallel(4, prefer="threads")(delayed(one)(i) for i in list(need)); D = X[0] - X[1]; sd = X.reshape(-1, 2 * K).std(0) + 1e-6; D = D / sd; s = np.where(rng.random(len(D)) < 0.5, 1, -1); m = LogisticRegression(C=0.1, max_iter=2000, fit_intercept=False).fit(D * s[:, None], s); return (m.coef_[0] / sd).astype(np.float32), len(D)


def matrices(W, top, old, M, coef):
    """Scores of every method for every cell; nan where the pair is not a candidate."""
    w = W.w; names = ["learned", "fit"] + t.RULES; S = {k: np.full((len(top), len(w.num)), np.nan, np.float32) for k in names}; L = M.named_steps if hasattr(M, "named_steps") else None
    def one(i):
        bs = w.partners(top[i], old[w.num[top[i]]]); F = W.feats(top[i], bs); S["learned"][i, bs] = M.decision_function(F); S["fit"][i, bs] = F @ coef
        for v, pre in ((0, ""), (K, "title_")):
            for k, c in t.SIMPLE.items():
                S[pre + k][i, bs] = F[:, v + C.index("rec_b")] + F[:, v + C.index("grow_b")] if c is None else F[:, v + C.index(c)]
    Parallel(4, prefer="threads")(delayed(one)(i) for i in range(len(top))); return S


def centre(S, R, lam=1.0, shrink=True):
    """How much better is this partner for this topic than for the reference topics? Each score is first put on one scale within its topic."""
    z = lambda X: (X - np.nanmean(X, 1, keepdims=True)) / (np.nanstd(X, 1, keepdims=True) + 1e-6); mu = np.nan_to_num(np.nanmean(z(R), 0)); return z(S) - lam * mu


def setup(groups, n):
    W = e.Worlds(T); w = W.w; M = joblib.load(t.RAW / f"model_{T}.joblib")[g.L]; coef, rows = train_fit(); te = t.topics(w, groups, n, SEED); ref = t.topics(w, range(5), 2000, 77); seen = set(np.asarray(te).tolist()); ref = np.array([a for a in ref if a not in seen], int)[:REF]; assert len(ref) >= 200, "too few comparison topics"
    old, one = t.test4.bands([w.num[a] for a in np.r_[te, ref]], [(0, T), (T + 1, T + AHEAD)], ("before", "after")); S, R = matrices(W, te, old, M, coef), matrices(W, ref, old, M, coef); Y = np.stack([one[w.num[a]][w.num] for a in te]); assert Y.sum() > 0, "no outcomes counted"; return W, te, S, R, Y, rows


def measure(s, Y, need=1):
    """Per topic: top 10 hits, and hits beyond what each partner earns with the other test topics (so trends earn nothing). Per partner: does it pick the right topics?"""
    ok = ~np.isnan(s); y = (Y >= need) & ok; c, k = ok.sum(0), y.sum(0); exp = (k[None] - y) / np.maximum(c[None] - 1, 1); o = np.argsort(np.where(ok, -s, np.inf), 1, kind="stable")[:, :10]; r = np.arange(len(s))[:, None]; hit, ex = y[r, o].mean(1), (y[r, o] - exp[r, o]).mean(1); A = []
    use = np.flatnonzero((k >= 1) & (c - k >= 20))
    for lo in range(0, len(use), 2000):
        b = use[lo:lo + 2000]; z = rankdata(np.where(ok[:, b], s[:, b], np.inf), axis=0); m = k[b]; A.append(((z * y[:, b]).sum(0) - m * (m + 1) / 2) / (m * (c[b] - m)))
    A = np.concatenate(A) if A else np.array([])
    n = collections.Counter(o.ravel().tolist()); return {"hit": hit, "extra": ex, "auc": A, "partner": use, "kinds": len(n) / o.size, "top20": sum(x for _, x in n.most_common(20)) / o.size}


def variants(S, R):
    z = lambda X: (X - np.nanmean(X, 1, keepdims=True)) / (np.nanstd(X, 1, keepdims=True) + 1e-6); c = lambda k, lam=1.0: centre(S[k], R[k], lam); V = {"learned": S["learned"], "learned_half": c("learned", 0.5), "learned_centred": c("learned"), "fit_raw": S["fit"], "fit_centred": c("fit")}
    V["both_centred"] = V["learned_centred"] + V["fit_centred"]; V["both_half"] = V["learned_half"] + V["fit_centred"]; return V


def dev():
    t0 = time.time(); f = t.RAW / f"fit_dev_{T}.joblib"; f.exists() or joblib.dump((lambda x: (x[0].w.s.names, *x[1:]))(setup(range(5), 600)), f); N, te, S, R, Y, rows = joblib.load(f); print(T, "practice topics", len(te), "training comparisons", rows, round(time.time() - t0), "s", flush=True); V = variants(S, R)
    for k in t.RULES:
        V[k] = S[k]; V[k + "_centred"] = centre(S[k], R[k])
    for k, v in V.items():
        m = measure(v, Y); print(k.ljust(26), "extra hits %.2f | hits %.2f | right topic for partner %.2f | different partners %.0f%% | top-20 share %.0f%%" % (100 * m["extra"].mean(), 100 * m["hit"].mean(), 100 * m["auc"].mean(), 100 * m["kinds"], 100 * m["top20"]), flush=True)
    b = V["both_centred"]
    for i in range(3):
        print(N[te[i]], "| learned:", [N[x] for x in np.argsort(np.where(np.isnan(S["learned"][i]), np.inf, -S["learned"][i]))[:5]], "| new:", [N[x] for x in np.argsort(np.where(np.isnan(b[i]), np.inf, -b[i]))[:5]])


FINAL = (2004, 2009, 2014, 2019); N_FINAL = 600; RIVALS = t.RULES + [r + "_half" for r in t.RULES] + [r + "_centred" for r in t.RULES]


def final():
    """Unseen topics only (groups 5-9, none locked for test 14). The comparison topics for centring are training-side topics; no outcome is used for them."""
    f = OUT / f"final_{T}.npz"; assert T in FINAL and not f.exists(), "not a final cut-off, or already run"; OUT.mkdir(exist_ok=True); t0 = time.time(); W = e.Worlds(T); w = W.w; M = joblib.load(t.RAW / f"model_{T}.joblib")[g.L]; te = np.asarray(t.topics(w, range(5, 10), N_FINAL, SEED)); ref = np.asarray(t.topics(w, range(5), REF, 77)); assert not set(te.tolist()) & set(ref.tolist())
    old, one = t.test4.bands([w.num[a] for a in np.r_[te, ref]], [(0, T), (T + 1, T + AHEAD)], ("before", "after")); zero = np.zeros(2 * K, np.float32); S, R = matrices(W, te, old, M, zero), matrices(W, ref, old, M, zero); Y = np.stack([one[w.num[a]][w.num] for a in te]); assert Y.sum() > 0; V = {"learned": lambda: S["learned"], "learned_half": lambda: centre(S["learned"], R["learned"], 0.5)}
    for k in t.RULES:
        V |= {k: lambda k=k: S[k], k + "_half": lambda k=k: centre(S[k], R[k], 0.5), k + "_centred": lambda k=k: centre(S[k], R[k])}
    names = ["learned", "learned_half"] + RIVALS; m = [measure(V[k](), Y) for k in names]; np.savez_compressed(f, names=names, topic=w.num[te], extra=np.stack([x["extra"] for x in m]), hit=np.stack([x["hit"] for x in m]), auc=[x["auc"].mean() for x in m], kinds=[x["kinds"] for x in m], top20=[x["top20"] for x in m]); print(T, len(te), "topics", round(time.time() - t0), "s", flush=True)


def judge():
    Z = [dict(np.load(OUT / f"final_{c}.npz")) for c in FINAL]; n = Z[0]["names"].tolist(); u = np.unique(np.concatenate([z["topic"] for z in Z])); G = np.random.default_rng(1).poisson(1, (4000, len(u))).astype(float); B = 0
    for z in Z:
        q = G[:, np.searchsorted(u, z["topic"])]; B = B + (q @ z["extra"].T) / q.sum(1, keepdims=True) / len(Z)
    by = np.stack([z["extra"].mean(1) for z in Z]); x = by.mean(0); top = np.mean([z["top20"] for z in Z], 0); riv = np.arange(2, len(n)); b = riv[np.argmax(x[riv])]; lo = lambda i: np.percentile(B[:, [i]] - B[:, riv], 1.25, axis=0); each = lambda i: bool((by[:, i] > by[:, riv].max(1)).all()); r = B[:, 1] / B[:, 0]
    o = {"A1_learned_beats_all_54": bool((lo(0) > 0).all() and each(0)), "A2_gain_10pc": bool(x[0] >= 1.1 * x[b]), "B1_half_keeps_hits": bool(x[1] >= 0.95 * x[0] and np.percentile(r, 1.25) >= 0.90), "B2_half_halves_repeats": bool(top[1] <= top[0] / 2), "B3_half_beats_all_54": bool((lo(1) > 0).all() and each(1)), "best_rival": n[b], "kept": [float(x[1] / x[0]), *np.percentile(r, [1.25, 98.75]).tolist()], "worst_lower": [float(lo(0).min()), float(lo(1).min())]}
    for i in [0, 1, *riv[np.argsort(-x[riv])[:5]]]:
        o.setdefault("table", {})[n[i]] = {"extra": float(x[i]), "hits": float(np.mean([z["hit"][i].mean() for z in Z])), "right_topic": float(np.mean([z["auc"][i] for z in Z])), "different": float(np.mean([z["kinds"][i] for z in Z])), "top20": float(top[i]), "extra_by_cutoff": by[:, i].tolist(), "top20_by_cutoff": [float(z["top20"][i]) for z in Z]}
    (OUT / "final.json").write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))


if __name__ == "__main__":
    {"dev": dev, "final": final, "judge": judge}[sys.argv[1]]()
