"""Test 5, step 1 (PROTOCOL_5.md): does the CURRENT engine, given only papers up to a cut-off, find the link made by real later papers?
python3 engine_check.py build 2008   the unchanged Engine class on sampled papers of the 14 years up to the cut-off (original titles; no abstracts)
python3 engine_check.py cases        real 2020 papers whose own title names two topics of different fields, never on one work up to 2019
python3 engine_check.py check        the unchanged G and P methods on the check cases"""
import collections, gc, json, multiprocessing, pickle, random, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
H = Path(__file__).parent; sys.path[:0] = [str(H), str(H.parents[1] / "src")]
import run, snapshot as s, test3, test4, titles
from discovery.engine import Engine
from discovery.methods import candidates as cand
RAW, OUT, PER, SEED = s.DIR.parent / ("learning_test5" if test4.CUT == 2008 else "learning_test6"), H / ("test5" if test4.CUT == 2008 else "test6"), 600, 20270102
Q = "What new, testable relationships could help explain outcomes or improve methods in research on {}?"


def docs(T, years=14):
    """PER sampled English articles per field and year, T-13..T, all 26 fields."""
    ids, names, _ = s.vocab(); D = collections.defaultdict(list)
    for p in titles.paths():
        Z = np.load(p); tw = Z["tw"]
        if not len(tw):
            continue
        tt = dict(zip(tw.tolist(), Z["tt"].tobytes().decode().split("\n"))); y = Z["year"]; n = Z["n"].astype(np.int64); st = np.cumsum(n) - n; wid, fld, kw = Z["wid"], Z["field"], Z["kw"]
        for i in np.flatnonzero((y <= T) & (y > T - years) & np.isin(wid, tw)):
            D[int(fld[i]), int(y[i])].append((int(test3.order(wid[i:i + 1] + 4)[0]), int(wid[i]), tt[int(wid[i])], kw[st[i]:st[i] + n[i]].tolist()))
    return [{"id": f"W{w}", "title": t, "abstract": "", "year": y, "field": str(f), "keywords": [names[k] for k in ks if k >= 0]} for (f, y), v in sorted(D.items()) for _, w, t, ks in sorted(v)[:PER]]


def build(T):
    d = docs(T); assert max(x["year"] for x in d) <= T; t = time.time(); e = Engine(d); RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / f"engine{T}.pkl", "wb") as fh:
        pickle.dump(e, fh)
    print(len(d), "papers,", len(e.concepts), "concepts,", len(e.graph.edge_papers), "links,", round(time.time() - t), "s")


def load(T):
    with open(RAW / f"engine{T}.pkl", "rb") as fh:
        return pickle.load(fh)


def _first(names):
    """Keyword name -> number; the few repeated names are left out."""
    c = collections.Counter(names); return {n: i for i, n in enumerate(names) if c[n] == 1}


def _pairs(a):
    p, home, year = a; names = s.vocab()[1]; Z = np.load(p); tw, n, kw, hit, wid, fld = Z["tw"], Z["n"].astype(np.int64), Z["kw"], Z["hit"], Z["wid"], Z["field"]; st = np.cumsum(n) - n; out = []
    tt = dict(zip(tw.tolist(), Z["tt"].tobytes().decode().split("\n"))) if len(tw) else {}
    for i in np.flatnonzero((Z["year"] == year) & np.isin(wid, tw)):
        q = slice(st[i], st[i] + n[i]); k = [x for x in kw[q][hit[q]].tolist() if x in home]; f = int(fld[i])
        out += [(int(wid[i]), tt[int(wid[i])], f, a, b) for a in k for b in k if home[a] == f != home[b] and names[a] not in names[b] and names[b] not in names[a]]
    return out


def _count_one(a):
    p, codes, tops, V, spans = a; Z = np.load(p); y, kw, n = Z["year"], Z["kw"], Z["n"].astype(np.int64); st = np.cumsum(n) - n; w_all = np.repeat(np.arange(len(n)), n)
    is_top = np.zeros(V + 1, bool); is_top[tops] = True; out = np.zeros((len(spans), len(codes)), np.int32); H = np.flatnonzero(is_top[kw])
    for h in np.array_split(H, len(H) // 300_000 + 1):
        if len(h):
            w = w_all[h]; ln = n[w]; o = kw[np.repeat(st[w] - np.r_[0, np.cumsum(ln)[:-1]], ln) + np.arange(ln.sum())]; c = np.repeat(kw[h].astype(np.int64), ln) * V + o; c[o < 0] = -1
            k = np.searchsorted(codes, c); k[k == len(codes)] = 0; ok = codes[k] == c; k, yy = k[ok], y[np.repeat(w, ln)[ok]]
            for s_, (lo, hi) in enumerate(spans):
                out[s_] += np.bincount(k[(yy >= lo) & (yy <= hi)], minlength=len(codes)).astype(np.int32)
    return out


def count(pairs, spans, folders):
    """Works in the whole snapshot carrying both tags of each pair, per year span. Only the given pairs are counted."""
    V = len(s.vocab()[0]); c = np.array([a * V + b for a, b in pairs], np.int64); u, inv = np.unique(c, return_inverse=True); tops = np.unique(u // V); tot = 0
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(_count_one, [(p, u, tops, V, spans) for d in folders for p in sorted((s.DIR / d).glob("*.npz"))], chunksize=8):
            tot = tot + r
    return [x[inv] for x in tot]


def cases(year=2020, T=test4.CUT):
    """One case per paper: topic A from the paper's own field, partner B from another field, both named in the title."""
    e = load(T); g = e.graph; ids, names, _ = s.vocab(); no = _first(names); home = {no[c]: int(g.home_field(c)) for c in e.concepts if c in no and g.df[c] >= 20}; del e
    with ProcessPoolExecutor(4) as ex:
        out = [x for r in ex.map(_pairs, [(p, home, year) for p in titles.paths()], chunksize=16) for x in r]
    topics = sorted({c[3] for c in out}); print(len(out), "title pairs,", len(topics), "topics", flush=True); n, = count([(c[3], c[4]) for c in out], [(0, year - 1)], ("before",))
    out = [c for c, k in zip(out, n) if k == 0]; random.Random(SEED).shuffle(out); seen, per, C = set(), collections.Counter(), []
    for w, t, f, a, b in out:
        if w not in seen and (a, b) not in seen and (b, a) not in seen and per[a] < 2:
            seen |= {w, (a, b)}; per[a] += 1; C.append({"paper": f"W{w}", "title": t, "field": f, "a": names[a], "b": names[b], "b_field": home[b], "group": run.group(ids[a])})
    test3.save_json(OUT / "cases.json.gz", C); print(len(C), "cases", collections.Counter(c["group"] for c in C))


E = None        # loaded once in the parent; workers share it by fork


def one(c):
    """The unchanged engine on one case, plus where B stands among A's possible cross-field partners."""
    e, g, a, b = E, E.graph, c["a"], c["b"]; q = Q.format(a); rel = e.relevance(q); pool = {x for x, _ in e.top_concepts(q, cand.N_TARGETS)}; out = {}
    for m, f in (("G", cand.graph_paths), ("P", cand.pairwise)):
        L = [(x["a"], x["b"]) for x in f(e, q)]; out[m] = {"pairs": L, "exact": g.key(a, b) in L, "b_used": any(b in x for x in L)}
    rng = np.random.default_rng([SEED, int(c["paper"][1:])]); ha = g.home_field(a)
    R = [x for x in e.concepts if g.df[x] >= 20 and g.home_field(x) != ha and g.is_novel_pair(a, x) and x != b]; d = np.abs(np.array([g.df[x] for x in R]) - g.df[b])
    rnd = R[rng.choice(np.lexsort((rng.random(len(R)), d))[:20])]; big = [R[i] for i in rng.choice(len(R), 400, replace=False)]; na = g.adj[a]
    def sc(x):
        ps = g.path_score(a, x)[0]; D = cand.direct_score(e, a, x, rel); inp = x in pool
        return {"G": ps * D if inp else -1.0, "G_without_pool": ps * D, "G_path_only": ps, "P": D if inp else -1.0, "shared": sum(1 / np.log(len(g.adj[z]) + 1) for z in na if z in g.adj[x]), "popularity": float(g.df[x])}
    sb, sr, S = sc(b), sc(rnd), [sc(x) for x in big]; w = lambda u, v: float(u > v) + 0.5 * (u == v)
    return {**{k: c[k] for k in ("paper", "title", "a", "b", "field", "b_field")}, **out, "b_in_pool": b in pool, "random": rnd, "win": {k: w(sb[k], sr[k]) for k in sb}, "percentile": {k: float(np.mean([w(sb[k], x[k]) for x in S])) for k in sb}}


def check(groups=(7,), n=200, T=test4.CUT, name="check"):
    global E; C = [c for c in test3.load_json(OUT / "cases.json.gz") if c["group"] in groups][:n]; t = time.time()
    E = load(T); gc.freeze()
    with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork")) as ex:
        R = list(ex.map(one, C))
    print(len(R), "cases", round(time.time() - t), "s"); _, names, _ = s.vocab(); no = _first(names)
    P = {m: [x for r in R for x in r[m]["pairs"]] for m in "GP"}; r = {"cases": len(R), "b_in_engine_pool": float(np.mean([x["b_in_pool"] for x in R]))}
    for m, v in P.items():
        n0, n1 = count([(no[a], no[b]) for a, b in v], [(0, T), (T + 1, 2020)], ("before", "after")); kn, hit = n0 > 0, n1 >= 2
        r[m] = {"found_exact_link": int(sum(x[m]["exact"] for x in R)), "used_b_anywhere": int(sum(x[m]["b_used"] for x in R)), "pairs_suggested": len(v), "already_linked_by_2008": float(kn.mean()), "new_and_combined_by_2020": float((hit & ~kn).mean())}
    for k in ("win", "percentile"):
        M = {q: np.array([x[k][q] for x in R]) for q in R[0][k]}; r[k] = {q: {"mean": float(v.mean()), "median": float(np.median(v)), "ci95": test4.m.boot(v, 1)["ci95"]} for q, v in M.items()}
    test3.save_json(OUT / f"{name}_rows.json.gz", R); (OUT / f"{name}.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))


if __name__ == "__main__":
    {"build": lambda: build(int(sys.argv[2])), "cases": cases, "check": check, "final": lambda: check(*(((8, 9), 10**6) if test4.CUT == 2008 else (range(5), 400)), test4.CUT, "final_engine")}[sys.argv[1]]()
