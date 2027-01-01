"""Test 8 (PROTOCOL_8.md): the frozen merged method on a large random pool of real papers, 2016-2024 without 2020. Nothing is trained here.
LT_CUTOFF=2024 python3 test8.py cases | score | judge | recheck      (LT_CUTOFF only selects the title files; the method sees papers to 2015)"""
import collections, gc, json, random, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import joblib, numpy as np
from joblib import Parallel, delayed
H = Path(__file__).parent; sys.path[:0] = [str(H), str(H.parents[1] / "src")]
import engine_check as ec, engine_new as e, merged as g, run, snapshot as s, test3, test4, titles
OUT, T, YEARS, N, SEED, DRAWS = H / "test8", 2015, (2016, 2017, 2018, 2019, 2021, 2022, 2023, 2024), 10_000, 20270108, 5
RULES = [p + q for p in ("", "title_") for q in e.RULES]; ALL = RULES + [g.L, "merged"]


def state():
    return joblib.load(s.DIR.parent / f"merged_engine_{T}.joblib")["worlds"]


def _pairs(a):
    """Every (paper, year, topic, partner) where the title names two known topics: one from the paper's own field, one from another."""
    p, home, sub = a; Z = np.load(p); n = Z["n"].astype(np.int64); own = np.repeat(np.arange(len(n)), n); y, f, wid = Z["year"], Z["field"], Z["wid"]; hm = np.where(Z["kw"] >= 0, home[Z["kw"]], 0)
    k = Z["hit"] & (hm > 0) & np.isin(y[own], YEARS); own, kw, hm = own[k], Z["kw"][k], hm[k]; out = []; st = np.flatnonzero(np.r_[True, own[1:] != own[:-1]]) if len(own) else []; en = np.r_[st[1:], len(own)] if len(st) else []
    for a_, b_ in zip(st, en):
        if b_ - a_ > 1:
            i = own[a_]; q = list(zip(kw[a_:b_].tolist(), hm[a_:b_].tolist()))
            out += [(int(wid[i]), int(y[i]), x, z) for x, h in q if h == f[i] for z, h2 in q if h2 != h]
    return np.array(out, np.int64).reshape(-1, 4)


def _first(a):
    """Earliest year each asked pair appears on one work, in one snapshot file."""
    p, codes, tops, V = a; Z = np.load(p); y, kw, n = Z["year"], Z["kw"], Z["n"].astype(np.int64); st = np.cumsum(n) - n; own = np.repeat(np.arange(len(n)), n); is_top = np.zeros(V + 1, bool); is_top[tops] = True; P = []
    for h in np.array_split(np.flatnonzero(is_top[kw]), 1 + is_top[kw].sum() // 300_000):
        if len(h):
            w = own[h]; ln = n[w]; o = kw[np.repeat(st[w] - np.r_[0, np.cumsum(ln)[:-1]], ln) + np.arange(ln.sum())]; c = np.repeat(kw[h].astype(np.int64), ln) * V + o; c[o < 0] = -1
            k = np.searchsorted(codes, c); k[k == len(codes)] = 0; ok = codes[k] == c; P.append(k[ok] * 10000 + y[np.repeat(w, ln)[ok]])
    if not P:
        return np.zeros(0, np.int64)
    z = np.unique(np.concatenate(P)); return z[np.unique(z // 10000, return_index=True)[1]]


def cases():
    t = time.time(); W = state(); ids, names, _ = s.vocab(); V = len(ids); home = np.zeros(V + 1, np.int16); home[W.w.num] = W.w.home; del W; gc.collect()
    with ProcessPoolExecutor(4) as ex:
        C = np.concatenate(list(ex.map(_pairs, [(p, home, 0) for p in sorted(titles.MORE.glob("*.npz"))], chunksize=16)))
    C = C[[names[a] not in names[b] and names[b] not in names[a] for a, b in C[:, 2:]]]; code = C[:, 2] * V + C[:, 3]; u, inv = np.unique(code, return_inverse=True); print(len(C), "title pairs,", len(u), "different", round(time.time() - t), "s", flush=True)
    first = np.full(len(u), 9999); tops = np.unique(u // V)
    with ProcessPoolExecutor(3) as ex:
        for z in ex.map(_first, [(p, u, tops, V) for d in ("before", "after") for p in sorted((s.DIR / d).glob("*.npz"))], chunksize=4):
            np.minimum.at(first, z // 10000, z % 10000)
    C = C[first[inv] == C[:, 1]]; print(len(C), "where no work in any field joined them before that year", round(time.time() - t), "s", flush=True)
    C = C[np.random.default_rng(SEED).permutation(len(C))]; seen, pool = set(), []
    for w, y, a, b in C.tolist():
        q = frozenset((a, b))
        if w not in seen and q not in seen:
            seen |= {w, q}; pool.append({"paper": f"W{w}", "year": y, "ai": a, "bi": b, "a": names[a], "b": names[b]})
    print("pool", len(pool), "papers, one pair each; by year", sorted(collections.Counter(c["year"] for c in pool).items())); OUT.mkdir(exist_ok=True); test3.save_json(OUT / "cases.json.gz", pool[:N]); (OUT / "pool.json").write_text(json.dumps({"title_pairs": len(C), "pool": len(pool), "drawn": min(N, len(pool))}))


def models():
    """The two frozen models. Each topic is scored by the one that did not train on it."""
    A, B = joblib.load(ec.RAW / "model2015.joblib"), joblib.load(ec.RAW / "model2015_test7.joblib"); return lambda kid: {g.L: (A if run.group(kid) < 5 else B)[g.L]}


def score(name="final", seed=SEED, limit=None):
    F_ = OUT / f"{name}_rows.json.gz"; assert not F_.exists(), "already run"; t = time.time(); C = test3.load_json(OUT / "cases.json.gz")[:limit]; W = state(); w = W.w; M = models(); V = len(w.num); ix = {n: i for i, n in enumerate(w.num.tolist())}
    used = {r["ai"] for d in ("test6", "test7") for r in test3.load_json(H / d / "final_rows.json.gz")}; fw = [int(a) for a in w.topics(range(10), 10**6, SEED) if int(w.num[a]) not in used][:2000 if limit is None else 200]
    by = collections.defaultdict(list); [by[ix[c["ai"]]].append(j) for j, c in enumerate(C)]; todo = sorted(set(by) | set(fw)); fw = set(fw); rng = np.random.default_rng(seed); fake = np.array([[ix[C[j]["bi"]] for j in rng.permutation(len(C))] for _ in range(DRAWS * 4)]).T; res, top = {}, {}
    def one(a):
        bs, S = e.scores(W, M(w.kids[a]), a, old); S["merged"] = g.merge(S, 0.5); pos = np.full(V, -1); pos[bs] = np.arange(len(bs)); r = {}; X = np.stack([S[k] for k in ALL]); rec = w.s.rec[bs]
        for j in by.get(a, ()):
            q = pos[ix[C[j]["bi"]]]; R = np.random.default_rng([seed, j])
            if q < 0:
                r[j] = None; continue
            f = lambda i: ((X[:, [q]] > X[:, i]) + 0.5 * (X[:, [q]] == X[:, i])).mean(1); o = np.flatnonzero(np.arange(len(bs)) != q); near = o[np.lexsort((R.random(len(o)), np.abs(rec[o] - rec[q])))[:20]]; sh = pos[fake[j]]; sh = sh[(sh >= 0) & (sh != q)][:DRAWS]
            r[j] = {"win": f(near).round(4).tolist(), "shuffled": f(sh).round(4).tolist() if len(sh) else None, "any": f(R.choice(o, 200)).round(4).tolist(), "rank": (X > X[:, [q]]).sum(1).tolist(), "n": len(bs)}
        h = None
        if a in fw:
            hit = later[w.num[a]][w.num[bs]] >= 2; tie = np.random.default_rng([seed, a]).random(len(bs)); h = [float(hit[np.lexsort((tie, -v))[:10]].mean()) for v in X] + [float(hit.mean())]
        return r, h
    for lo in range(0, len(todo), 1500):
        block = todo[lo:lo + 1500]; old, later = test4.bands([w.num[a] for a in block], [(0, T), (T + 1, 2020)], ("before", "after"))
        for a, (r, h) in zip(block, Parallel(4, prefer="threads")(delayed(one)(a) for a in block)):
            res |= r
            if h:
                top[names_(w.num[a])] = h
        print(min(lo + 1500, len(todo)), "of", len(todo), "topics", round(time.time() - t), "s", flush=True)
    test3.save_json(F_, {"methods": ALL, "cases": [{**{k: c[k] for k in ("paper", "year", "ai", "bi")}, "r": res[j]} for j, c in enumerate(C)], "topics": top})


def names_(i):
    return s.vocab()[1][i]


def judge(name="final"):
    Z = test3.load_json(OUT / f"{name}_rows.json.gz"); C = Z["cases"]; top = np.array([c["ai"] for c in C]); yr = np.array([c["year"] for c in C]); home = dict(zip((w := state().w).num.tolist(), w.home.tolist())); fl = np.array([home[a] for a in top]); K = ALL.index("merged"); ok = lambda c: c["ci95"][0] > 0
    A = {m: np.array([c["r"][m] if c["r"] and c["r"][m] else [0.5] * len(ALL) for c in C]) for m in ("win", "shuffled", "any")}; A["top10"] = np.array([h[:-1] for h in Z["topics"].values()]); tt = {m: top if m != "top10" else np.arange(len(A["top10"])) for m in A}
    o = {"cases": len(C), "unreachable": sum(c["r"] is None for c in C), "different_topics": len(set(top.tolist())), "forward_topics": len(Z["topics"]), "forward_random": float(np.mean([h[-1] for h in Z["topics"].values()]))}
    for m, x in A.items():
        o[m] = {k: float(x[:, i].mean()) for i, k in enumerate(ALL)}; o[m + "_merged_ci95"] = [v + 0.5 for v in e.cluster(x[:, K] - 0.5, tt[m])["ci95"]]; o[m + "_merged_minus"] = {k: e.cluster(x[:, K] - x[:, i], tt[m]) for i, k in enumerate(ALL[:-1])}
    R = np.array([c["r"]["rank"][K] if c["r"] else 10**9 for c in C]); o["merged_rank"] = {"top10": float((R < 10).mean()), "top100": float((R < 100).mean()), "top1000": float((R < 1000).mean())}
    br = ALL.index(max(RULES, key=lambda k: o["win"][k])); o["best_rule"] = ALL[br]; part = lambda g_: {int(v): {"n": int((g_ == v).sum()), "merged": float(A["win"][g_ == v, K].mean()), "best_rule": float(A["win"][g_ == v, br].mean())} for v in np.unique(g_)}; o["by_year"], o["by_field"] = part(yr), part(fl)
    o["years_ahead"] = sum(v["merged"] > v["best_rule"] for v in o["by_year"].values()); o["fields_ahead"] = [sum(v["merged"] > v["best_rule"] for v in o["by_field"].values()), len(o["by_field"])]
    for i, m in enumerate(("win", "shuffled", "top10"), 1):
        o[f"mark{i}_{m}"] = all(ok(o[m + "_merged_minus"][k]) for k in RULES)
    o["mark4_years"] = o["years_ahead"] >= 6; o["PASS"] = bool(all(o[k] for k in o if k.startswith("mark"))); (OUT / f"{name}.json").write_text(json.dumps(o, indent=1)); p = lambda c: f"{100 * c['diff']:+.1f} ({100 * c['ci95'][0]:+.1f},{100 * c['ci95'][1]:+.1f})"
    for m in A:
        print(m, "merged", round(100 * o[m]["merged"], 1), [round(100 * x, 1) for x in o[m + "_merged_ci95"]]); print("  ", {k: (round(100 * o[m][k], 1), p(o[m + "_merged_minus"][k])) for k in ALL[:-1]})
    print({k: v for k, v in o.items() if not isinstance(v, dict) or k == "merged_rank"}); print("years", {k: (v["n"], round(100 * v["merged"], 1), round(100 * v["best_rule"], 1)) for k, v in o["by_year"].items()}); print("fields", {k: (v["n"], round(100 * v["merged"], 1), round(100 * v["best_rule"], 1)) for k, v in o["by_field"].items()})


def recheck():
    """Separate check: 400 random drawn cases, each pair's first joint year found with plain Python sets; then a full second scoring with new random partners."""
    C = random.Random(5).sample(test3.load_json(OUT / "cases.json.gz"), 400); want = {(c["ai"], c["bi"]): c for c in C}; A = np.array(sorted({a for a, _ in want})); AS = set(A.tolist()); early = own = 0
    for p in [p for d in ("before", "after") for p in sorted((s.DIR / d).glob("*.npz"))]:
        Z = np.load(p); kw, n, y, wid = Z["kw"], Z["n"].astype(int), Z["year"], Z["wid"]; end = np.cumsum(n)
        for w in np.unique(np.searchsorted(end, np.flatnonzero(np.isin(kw, A)), side="right")):
            k = set(kw[end[w] - n[w]:end[w]].tolist())
            for a in k & AS:
                for b in k:
                    c = want.get((a, b))
                    if c:
                        early += int(y[w]) < c["year"]; own += f"W{wid[w]}" == c["paper"]
    print("400 cases | joined in an earlier year:", early, "| joined by their own paper:", own, flush=True); score("recheck", 777); judge("recheck")


if __name__ == "__main__":
    {"recheck": recheck, "cases": cases, "trial": lambda: (score("trial", 1, 300)), "score": score, "judge": judge}[sys.argv[1]]()
