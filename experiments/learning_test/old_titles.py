"""Titles of 1975-1988 for test 10, from the same public snapshot (columns id and title only): which tags have their words in the paper's own title.  python3 old_titles.py"""
import sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import snapshot as s, titles
LO, HI = 1975, 1988; OLD = s.DIR / f"titles_{LO}_{HI}"


def one(job):
    import pyarrow.parquet as pq
    i, f = job; p = OLD / f"{i:05d}.npz"
    if p.exists():
        return
    Z = np.load(s.DIR / "before" / f"{i:05d}.npz"); y, n = Z["year"], Z["n"].astype(np.int64); k = (Z["field"] > 0) & (n > 1) & (y >= LO) & (y <= HI); kw, n, wid, y, fld = Z["kw"][np.repeat(k, n)], n[k], Z["wid"][k], y[k], Z["field"][k]
    st = np.cumsum(n) - n; order = np.argsort(wid); sw = wid[order]; hit = np.zeros(len(kw), bool); N = titles.names()
    if len(wid):
        P = pq.ParquetFile(s.Remote(f["url"], f["meta"]["content_length"]))
        for g in range(P.num_row_groups):
            t = P.read_row_group(g, columns=["id", "title"]); w = np.array([int(x.rsplit("/W", 1)[1]) for x in t["id"].to_pylist()], np.int64); j = np.searchsorted(sw, w); j[j == len(sw)] = 0; rows = np.flatnonzero(sw[j] == w)
            for r, title in zip(rows, t["title"].take(rows).to_pylist()):
                if title:
                    q = order[j[r]]; tx = titles.norm(title)
                    for z in range(st[q], st[q] + n[q]):
                        hit[z] = kw[z] >= 0 and N[kw[z]] in tx
    tmp = p.with_suffix(".tmp")
    with open(tmp, "wb") as fh:
        np.savez(fh, wid=wid, year=y, field=fld, n=n.astype(np.uint16), kw=kw, hit=hit)
    tmp.replace(p)


if __name__ == "__main__":
    OLD.mkdir(exist_ok=True); titles.names(); t = time.time(); J = sorted(enumerate(s.files("works")["files"]), key=lambda j: -j[1]["meta"]["content_length"]); J = J[:int(sys.argv[1])] if len(sys.argv) > 1 else J
    with ProcessPoolExecutor(6) as ex:
        for k, _ in enumerate(ex.map(one, J), 1):
            if k % 100 == 0:
                print(k, "of", len(J), round((time.time() - t) / 60, 1), "min", flush=True)
    print("done", round((time.time() - t) / 60, 1), "min")
