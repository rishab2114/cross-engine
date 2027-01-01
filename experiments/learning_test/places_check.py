"""Side check after test 7, on its used-up cases: how much of the result comes from place names?
LT_CUTOFF=2015 python3 places_check.py"""
import collections, json, sys
from pathlib import Path
import joblib, numpy as np
from joblib import Parallel, delayed
H = Path(__file__).parent; sys.path[:0] = [str(H)]
import engine_check as ec, engine_new as e, merged as g, snapshot as s, test3, test4
from places import is_place
T = test4.CUT; Z = test3.load_json(g.OUT / "final_rows.json.gz"); st = joblib.load(s.DIR.parent / f"merged_engine_{T}.joblib"); W = st["worlds"]; M = joblib.load(ec.RAW / "model2015_test7.joblib"); V = s.vocab()[1]; names = [V[i] for i in W.w.num]; pl = np.array([is_place(n) for n in names]); w = W.w; ix = {n: i for i, n in enumerate(w.num.tolist())}
print("topics that are places:", round(pl.mean(), 3)); tops = sorted({ix[r["ai"]] for r in Z if r["ai"] in ix}); old, later = test4.bands([w.num[a] for a in tops], [(0, T), (T + 1, 2020)], ("before", "after")); KS = [g.L, g.R, "shared", "title_path", "spread", "title_spread", "merged"]
def one(a):
    bs, S = e.scores(W, M, a, old); S["merged"] = g.merge(S, 0.5); tie = np.random.default_rng([1, a]).random(len(bs)); hit = later[w.num[a]][w.num[bs]] >= 2; o = {}
    for k in KS:
        x = np.lexsort((tie, -S[k])); y = x[~pl[bs[x]]]; o[k] = (float(pl[bs[x[:10]]].mean()), float(hit[x[:10]].mean()), float(hit[y[:10]].mean()), [int(bs[q]) for q in y[:10]])
    return o
R = Parallel(4, prefer="threads")(delayed(one)(a) for a in tops if not pl[a]); o = {"topics": len(R)}; top = np.arange(len(R))
for k in KS:
    c = collections.Counter(q for r in R for q in r[k][3]); o[k] = {"places_in_top10": np.mean([r[k][0] for r in R]), "top10_hits": np.mean([r[k][1] for r in R]), "top10_hits_without_places": np.mean([r[k][2] for r in R]), "most_repeated_without_places": [[names[q], n] for q, n in c.most_common(8)]}
for k in KS[:-1]:
    o[k]["merged_minus_this_without_places"] = e.cluster(np.array([r["merged"][2] - r[k][2] for r in R]), top)
NP = [r for r in Z if r["reachable"] and not is_place(r["a"]) and not is_place(r["b"])]; o["pairs_without_places"] = len(NP); o["win_without_places"] = {k: float(np.mean([r["win"][k] for r in NP])) for k in KS}
tt = np.array([r["ai"] for r in NP]); o["merged_minus_title_rule_win"] = e.cluster(np.array([r["win"]["merged"] - r["win"][g.R] for r in NP]), tt); (g.OUT / "places_check.json").write_text(json.dumps(o, indent=1, default=float)); print(json.dumps(o, default=float, indent=0))
