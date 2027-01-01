"""Recheck of test 5 that does not use its judging or counting code.
python3 recheck5.py cases   are the reserved cases really unlinked up to 2019, and linked by the named 2020 paper? (plain Python sets)
python3 recheck5.py marks   recompute the headline numbers from the saved rows in plain Python
python3 recheck5.py redraw  the saved model again, with new random partners"""
import gzip, json, os, sys
from pathlib import Path
import numpy as np
H = Path(__file__).parent; sys.path[:0] = [str(H), str(H.parents[1] / "src")]
CUT = int(os.environ.get("LT_CUTOFF", 2008)); GROUPS = (8, 9) if CUT == 2008 else range(5)
OUT = H / ("test5" if CUT == 2008 else "test6"); rd = lambda n: json.load(gzip.open(OUT / n, "rt"))


def cases():
    import snapshot as s
    names = s.vocab()[1]; C = [c for c in rd("cases.json.gz") if c["group"] in GROUPS]; num = {n: i for i, n in enumerate(names)}
    want = {(num[c["a"]], num[c["b"]]): c["paper"] for c in C}; A = np.array(sorted({a for a, _ in want})); before, own = 0, set()
    for d in ("before", "after"):
        for p in sorted((s.DIR / d).glob("*.npz")):
            Z = np.load(p); kw, n, y, wid = Z["kw"], Z["n"].astype(int), Z["year"], Z["wid"]; end = np.cumsum(n)
            for w in np.unique(np.searchsorted(end, np.flatnonzero(np.isin(kw, A)), side="right")):
                if y[w] > 2020:
                    continue
                k = set(kw[end[w] - n[w]:end[w]].tolist())
                if len(k) > 1:
                    for a in k.intersection(A.tolist()):
                        for b in k:
                            if (a, b) in want:
                                if y[w] < 2020: before += 1
                                elif f"W{wid[w]}" == want[a, b]: own.add((a, b))
    print("cases", len(want), "| works with both tags before 2020:", before, "| linked by their own 2020 paper:", len(own))


def marks():
    R, G = rd("final_rows.json.gz"), {r["paper"]: r for r in rd("final_engine_rows.json.gz")}; n = len(R); ks = list(next(r for r in R if "top10" in r)["top10"])
    for k in ks:
        print(k.ljust(18), "reverse", round(100 * sum(r["win"][k] if r["reachable"] else .5 for r in R) / n, 1), "forward", round(100 * sum(r["top10"][k] if "top10" in r else 0 for r in R) / n, 1))
    for k in ("G", "G_without_pool", "P"):
        print("engine", k, round(100 * sum(G[r["paper"]]["win"][k] for r in R if r["paper"] in G) / len(G), 1))
    print("unreachable partners:", sum(not r["reachable"] for r in R))


def redraw():
    import joblib, engine_check as ec, engine_new as e, snapshot as s, test4
    R = rd("final_rows.json.gz"); C = [{k: r[k] for k in ("ai", "bi")} for r in R]; M = joblib.load(ec.RAW / f"model{CUT}.joblib"); W = e.Worlds(CUT); old, later = test4.bands(sorted({c["ai"] for c in C}), [(0, CUT), (CUT + 1, 2020)], ("before", "after"))
    e.SEED = 777; N = e.evaluate(W, M, C, old, later); f = lambda Q, k: round(100 * float(np.mean([r["win"][k] if r["reachable"] else .5 for r in Q])), 1)
    for k in M.keys() | {"shared", "path", "title_shared", "title_path"}:
        print(k.ljust(18), "first draw", f(R, k), "| new draw", f(N, k), "| same top-10 result:", all(a.get("top10", {}).get(k) == b.get("top10", {}).get(k) for a, b in zip(R, N)))


if __name__ == "__main__":
    {"cases": cases, "marks": marks, "redraw": redraw}[sys.argv[1]]()
