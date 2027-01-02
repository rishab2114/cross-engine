"""Does learning narrow the choices? Top 10 lists for 200 random topics as of 2024: how many different partners, and how common they are. No outcomes are used.  LT_CUTOFF=2024 python3 narrow_check.py"""
import collections, json
import joblib, numpy as np
from joblib import Parallel, delayed
import test10 as t
from discovery.methods import merged as eng
e, g = t.e, t.g
if __name__ == "__main__":
    st = joblib.load(t.s.DIR.parent / "merged_engine_2024.joblib"); W = st["worlds"]; w = W.w; te = t.topics(w, range(10), 200, 42); old, = t.test4.bands([w.num[a] for a in te], [(0, 2024)], ("before", "after")); pop = np.argsort(np.argsort(w.s.rec)) / len(w.num); names = w.s.names; U = eng.usual(st)
    def one(a):
        bs, S = e.scores(W, st["model"], a, old); S = {"learned_half": eng._z(st["model"][g.L].decision_function(W.feats(a, bs))) - 0.5 * U[bs], "learned": S[g.L], "merged": g.merge(S, 0.5), "shared": S["shared"], "path": S["path"], "similarity": S["similarity"], "random": np.random.default_rng(int(a)).random(len(bs))}; return {k: bs[np.argsort(-v)[:10]] for k, v in S.items()}
    R = Parallel(3, prefer="threads")(delayed(one)(a) for a in te); o = {}
    for k in R[0]:
        x = np.concatenate([r[k] for r in R]); c = collections.Counter(x.tolist()); o[k] = {"different_partners_of_2000": len(c), "typical_popularity_percentile": float(100 * np.median(pop[x])), "share_taken_by_20_commonest": sum(n for _, n in c.most_common(20)) / len(x), "commonest": [(names[i], n) for i, n in c.most_common(6)]}; print(k, o[k])
    (t.H / "test8/narrow_check.json").write_text(json.dumps(o, indent=1))
