"""Learning test 4 (PROTOCOL_4.md): stand in 2008, find cross-field links that first appear in 2020.
python3 test4.py sample    one corpus of all 26 fields, papers of 1989-2008
python3 test4.py dev       development: stand in 2003, links first appearing in 2008. Reads nothing after 2008
python3 test4.py before    train and score with papers to 2008; save top lists and a fingerprint of every score
python3 test4.py test      once, after the picks are committed: read 2009-2024 and judge"""
import gzip, hashlib, json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import joblib, numpy as np, scipy.sparse as sp
from joblib import Parallel, delayed
H = Path(__file__).parent; sys.path.insert(0, str(H))
import explore, model as m, run, snapshot, test3
SEED, PER, TRAIN, TEST = 20270101, 1500, 1000, 600
CUT = int(os.environ.get("LT_CUTOFF", 2008)); LO = CUT - 19      # 2008 (tests 4 and 5) unless test 6 sets 2015; always a 20-year window
SIX = test3.SIX; ALL = SIX + ["learned"]; RAW, OUT = snapshot.DIR.parent / ("learning_test4" if CUT == 2008 else f"learning_test4_{CUT}"), H / "test4"
DOMAIN = {**dict.fromkeys((11, 13, 24, 28, 30), "life"), **dict.fromkeys((12, 14, 18, 20, 32, 33), "social"),
          **dict.fromkeys((15, 16, 17, 19, 21, 22, 23, 25, 26, 31), "physical"), **dict.fromkeys((27, 29, 34, 35, 36), "health")}


def _sample_one(p):
    Z = np.load(p); y, f, n = Z["year"], Z["field"], Z["n"].astype(np.int64); g = np.where((f > 0) & (y >= LO) & (y <= CUT) & (n > 1), f.astype(int) * 10000 + y, 0)
    i = np.flatnonzero(g); o = test3.order(Z["wid"][i] + 4); i, o = i[np.argsort(o)], np.sort(o); s = np.argsort(g[i], kind="stable"); i, o = i[s], o[s]
    _, st, c = np.unique(g[i], return_index=True, return_counts=True); k = (np.arange(len(i)) - np.repeat(st, c)) < PER; i, o = i[k], o[k]
    st = np.cumsum(n) - n; kw = Z["kw"]; return g[i], o, n[i], np.concatenate([kw[st[j]:st[j] + n[j]] for j in i]) if len(i) else np.zeros(0, np.int32)


def sample():
    """The PER English articles with the smallest scrambled id, per field and year, all fields together."""
    with ProcessPoolExecutor(4) as ex:
        g, o, n, kw = map(np.concatenate, zip(*ex.map(_sample_one, [p for d in (("before",) if CUT < 2020 else ("before", "after")) for p in sorted((snapshot.DIR / d).glob("*.npz"))], chunksize=8)))
    st = np.cumsum(n) - n; i = np.lexsort((o, g)); _, a, c = np.unique(g[i], return_index=True, return_counts=True); i = i[(np.arange(len(i)) - np.repeat(a, c)) < PER]
    RAW.mkdir(parents=True, exist_ok=True); np.savez(RAW / "sample.npz", year=g[i] % 10000, field=g[i] // 10000, n=n[i], kw=np.concatenate([kw[st[j]:st[j] + n[j]] for j in i])); print(len(i), "papers")


def corpus(T):
    Z = np.load(RAW / "sample.npz"); k = Z["year"] <= T; r = np.repeat(np.arange(len(k)), Z["n"]); q = k[r] & (Z["kw"] >= 0)
    ids, names, _ = snapshot.vocab(); u, c = np.unique(Z["kw"][q], return_inverse=True); new = np.cumsum(k) - 1
    X = sp.csr_matrix((np.ones(q.sum(), np.float32), (new[r[q]], c)), (k.sum(), len(u))); X.data[:] = 1
    return X, Z["year"][k], Z["field"][k], [names[i] for i in u], [ids[i] for i in u], u


class World:
    """Sampled literature as of T, plus each keyword's home field (where its sampled papers mostly sit; fields are sampled equally)."""
    def __init__(self, T):
        X, y, f, names, kids, num = corpus(T); self.s = explore.Rich(X, y, np.zeros(len(y), int), names, T); v = self.s.vocab
        self.kids, self.num, F = [kids[i] for i in v], num[v], sorted(set(f.tolist()))
        self.home = np.array(F)[np.stack([np.asarray(X[f == g][:, v].sum(0)).ravel() for g in F]).argmax(0)]
        self.domain = np.array([DOMAIN[h] for h in self.home])

    def topics(self, groups, n, seed, skip=()):
        ok = [i for i in range(len(self.kids)) if self.s.rec[i] >= m.MIN_ANCHOR and run.group(self.kids[i]) in groups and self.kids[i] not in skip]
        return np.random.default_rng(seed).permutation(ok)[:n]

    def partners(self, a, linked):
        """Keywords of another home field, never on one work with the topic (sample or whole world) so far."""
        b = self.s.candidates(a); return b[(self.home[b] != self.home[a]) & (linked[self.num[b]] == 0)]


def _bands_one(a):
    p, topics, V, bands = a; Z = np.load(p); y, kw, n = Z["year"], Z["kw"], Z["n"].astype(np.int64); band = np.full(len(y), -1)
    for i, (lo, hi) in enumerate(bands):
        band[(y >= lo) & (y <= hi)] = i
    st = np.cumsum(n) - n; lut = np.full(V + 1, -1, np.int32); lut[topics] = np.arange(len(topics)); w_all = np.repeat(np.arange(len(n)), n)
    h = np.flatnonzero((lut[kw] >= 0) & (band[w_all] >= 0)); w = w_all[h]; ln = n[w]
    if not len(h):
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    off = np.repeat(st[w] - np.r_[0, np.cumsum(ln)[:-1]], ln) + np.arange(ln.sum()); o = kw[off]; k = o >= 0
    return np.unique(((band[np.repeat(w, ln)] * len(topics) + np.repeat(lut[kw[h]], ln)).astype(np.int64) * V + o)[k], return_counts=True)


def bands(topics, spans, folders=("before",)):
    """One lookup per year span: topic number -> works shared with every keyword, over every work in any field."""
    assert all(a[1] < b[0] for a, b in zip(sorted(spans), sorted(spans)[1:])), "year spans must not overlap: each work is counted in one span only"
    V = len(snapshot.vocab()[0]); topics = np.array(sorted(set(map(int, topics)))); N = len(topics); M = [sp.csr_matrix((N, V), dtype=np.int32) for _ in spans]; buf = []
    def flush():
        c, n = map(np.concatenate, zip(*buf)); t = c // V
        for i in range(len(spans)):
            q = t // N == i; M[i] = M[i] + sp.csr_matrix((n[q].astype(np.int32), (t[q] % N, c[q] % V)), (N, V))
        buf.clear()
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(_bands_one, [(p, topics, V, spans) for d in folders for p in sorted((snapshot.DIR / d).glob("*.npz"))], chunksize=8):
            buf.append(r)
            if len(buf) == 100:
                flush()
    if buf:
        flush()
    return [snapshot.Rows(topics, x) for x in M]


def train(w, a_s, old, new, neg=600):
    """Test 2's recipe: hit = at least 2 works in the next five years; here counted over the whole literature, other fields only."""
    def one(a):
        rng = np.random.default_rng([SEED, int(a)]); bs = w.partners(a, old[w.num[a]]); hit = new[w.num[a]][w.num[bs]] >= 2; F = w.s.rich(a, bs); p, q = np.flatnonzero(hit), np.flatnonzero(~hit)
        hard = q[np.argsort(-F[q, explore.COLS.index("path")], kind="stable")[:neg]]; rest = np.setdiff1d(q, hard); easy = rng.choice(rest, min(neg, len(rest)), replace=False)
        return F[np.r_[p, hard, easy]], np.r_[np.ones(len(p)), np.zeros(len(hard) + len(easy))], np.r_[np.ones(len(p) + len(hard)), np.full(len(easy), len(rest) / max(1, len(easy)))]
    r = Parallel(4, prefer="threads")(delayed(one)(a) for a in a_s); F, y, wt = (np.concatenate([x[i] for x in r]) for i in range(3))
    print("training rows", len(y), "hits", int(y.sum()), flush=True); return run.fit(m.make_models()["logistic"], F, y.astype(int), wt)


def score(w, mod, a, old):
    bs = w.partners(a, old[w.num[a]]); G = w.s.rich(a, bs)
    sc = {**m.simple_scores(G), "spread": G[:, explore.COLS.index("spread")], "learned": mod.predict_proba(G)[:, 1]}
    return bs, np.stack([np.asarray(sc[q], np.float32) for q in ALL]), np.random.default_rng([SEED, int(a), 1]).random(len(bs))


def judge(w, S, ahead, gap, born):
    """S: topic -> (partners, scores, ties). ahead: works in all later years; gap: works between the cut-off and the birth year; born: in the birth year."""
    res = []
    for a, (bs, sc, tie) in S.items():
        t, n = w.num[a], w.num[bs]; hit = ahead[t][n] >= 2; late = gap[t][n] == 0; new = born[t][n] >= 2; far = w.domain[bs] != w.domain[a]; rng = np.random.default_rng([SEED, int(a), 2])
        top = {q: np.lexsort((tie, -v)) for q, v in zip(ALL, sc)}; r = {"field": int(w.home[a]), "random": float(hit.mean()), "births": int((late & new).sum())}
        r["forward"] = {q: float(hit[o[:10]].sum() / 10) for q, o in top.items()}; r["forward_far"] = {q: float(hit[o[far[o]][:10]].sum() / 10) for q, o in top.items()}
        L = np.flatnonzero(late); mp = m.matched_pairs(w.s.rec[bs[L]], new[L], rng)
        if len(mp):
            r["reverse"] = {q: m.win_rate(v[L], mp) for q, v in zip(ALL, sc)}; pos = np.flatnonzero(late & new)
            r["percentile"] = {q: [float((v < v[i]).mean() + (v == v[i]).mean() / 2) for i in pos] for q, v in zip(ALL, sc)}
        res.append(r)
    out = {"topics": len(res), "random_forward": float(np.mean([r["random"] for r in res])), "births": sum(r["births"] for r in res)}
    for g in ("forward", "forward_far", "reverse"):
        R = [r[g] for r in res if g in r]; d = lambda q: [x["learned"] - x[q] for x in R]
        out[g] = {"topics": len(R), "mean": {q: float(np.mean([x[q] for x in R])) for q in ALL}, "vs": {q: m.boot(d(q), SEED) for q in SIX}}
    out["reverse"]["learned_vs_chance"] = m.boot([r["reverse"]["learned"] - 0.5 for r in res if "reverse" in r], SEED)
    P = {q: np.array([x for r in res for x in r.get("percentile", {}).get(q, [])]) for q in ALL}
    out["where_births_ranked"] = {q: {"median_percentile": float(np.median(v)), "top_1pct": float((v >= 0.99).mean()), "top_10pct": float((v >= 0.9).mean())} for q, v in P.items()}
    out["by_field"] = {str(f): {"topics": len(R), **{q: float(np.mean([r["forward"][q] for r in R])) for q in ALL}} for f in sorted({r["field"] for r in res}) for R in [[r for r in res if r["field"] == f]]}
    up = lambda g: all(c["ci95"][0] > 0 for c in out[g]["vs"].values())
    out["mark1_forward"], out["mark2_reverse"] = up("forward"), bool(up("reverse") and out["reverse"]["learned_vs_chance"]["ci95"][0] > 0); out["PASS"] = bool(out["mark1_forward"] and out["mark2_reverse"])
    return out


def used():
    u = set(json.loads((H / "frozen.json").read_text())["test_anchors"]) | set(json.loads((H / "test2_frozen.json").read_text())["anchors"])
    return u | {k for p in (H / "test3").glob("*_picks.json.gz") for k in test3.load_json(p)["topics"]}


def dev():
    w0 = World(1998); tr = w0.topics(range(7), TRAIN, 1); w1 = World(2003); te = w1.topics((7, 8, 9), 300, 2, used()); print("vocabulary", len(w0.kids), len(w1.kids), flush=True)
    B = bands(np.r_[w0.num[tr], w1.num[te]], [(0, 1998), (1999, 2003), (2004, 2007), (2008, 2008)]); add = lambda *x: snapshot.Rows(sorted(x[0]), sum(r.M for r in x))
    mod = train(w0, tr, B[0], B[1]); old = add(B[0], B[1]); S = dict(zip(te, Parallel(4, prefer="threads")(delayed(score)(w1, mod, a, old) for a in te)))
    r = judge(w1, S, add(B[2], B[3]), B[2], B[3]); OUT.mkdir(exist_ok=True); (OUT / "dev.json").write_text(json.dumps(r, indent=1)); print(json.dumps({k: v for k, v in r.items() if k != "by_field"}, indent=1))


def fingerprint(S):
    h = hashlib.sha256()
    for a in sorted(S):
        for x in S[a]:
            h.update(np.ascontiguousarray(x).tobytes())
    return h.hexdigest()


def before():
    assert not (OUT / "picks.json.gz").exists(), "picks are already locked"
    w0 = World(2003); tr = w0.topics(range(7), TRAIN, 1); w1 = World(2008); te = w1.topics((7, 8, 9), TEST, 2, used())
    B = bands(np.r_[w0.num[tr], w1.num[te]], [(0, 2003), (2004, 2008)]); mod = train(w0, tr, B[0], B[1]); old = snapshot.Rows(sorted(B[0]), B[0].M + B[1].M)
    S = dict(zip(map(int, te), Parallel(4, prefer="threads")(delayed(score)(w1, mod, a, old) for a in te))); joblib.dump((w1, S), RAW / "scores.joblib")
    top = {w1.kids[a]: {"name": w1.s.names[a], "field": int(w1.home[a]), "top10": {q: [[w1.kids[b], w1.s.names[b], int(w1.home[b])] for b in bs[np.lexsort((tie, -v))[:10]]] for q, v in zip(ALL, sc)}} for a, (bs, sc, tie) in S.items()}
    test3.save_json(OUT / "picks.json.gz", {"sha256_of_all_scores": fingerprint(S), "vocabulary": len(w1.kids), "topics": top}); print(len(S), "topics, vocabulary", len(w1.kids), "partners per topic", int(np.median([len(s[0]) for s in S.values()])))


def test():
    F = OUT / "results.json"; assert not F.exists(), "test 4 has already been run"
    assert not subprocess.run(["git", "status", "--porcelain", "--", str(OUT)], capture_output=True, text=True, cwd=H).stdout, "commit the picks first"
    w, S = joblib.load(RAW / "scores.joblib"); assert fingerprint(S) == test3.load_json(OUT / "picks.json.gz")["sha256_of_all_scores"]
    B = bands([w.num[a] for a in S], [(2009, 2019), (2020, 2020)], ("before", "after")); joblib.dump(B, RAW / "outcomes.joblib")
    r = judge(w, S, snapshot.Rows(sorted(B[0]), B[0].M + B[1].M), B[0], B[1]); F.write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))


if __name__ == "__main__":
    {"sample": sample, "dev": dev, "before": before, "test": test}[sys.argv[1]]()
