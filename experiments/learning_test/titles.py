"""Original titles for test 5, from the same public snapshot (columns id and title only).
For English articles of 1989-2008 and 2020: which tags have their words in the paper's own title.
Title text is kept for the sampled papers, and for 2020 papers whose title names at least two of their tags."""
import functools, re, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import snapshot as s, test3, test4
OUT, NEW = s.DIR / "titles", test4.CUT != 2008
MORE = s.DIR / f"titles_2009_{test4.CUT}"        # a later cut-off only adds the missing years


def paths():
    return sorted(OUT.glob("*.npz")) + (sorted(MORE.glob("*.npz")) if NEW else [])


def norm(t):
    """Lower case, punctuation to spaces, simple plurals removed."""
    return " " + " ".join(w[:-1] if len(w) > 3 and w[-1] == "s" and w[-2] not in "su" else w for w in re.sub(r"[^a-z0-9]+", " ", t.lower()).split()) + " "


@functools.lru_cache(1)
def names():
    return [norm(re.sub(r"\(.*?\)", "", n)) for n in s.vocab()[1]]


def limits():
    p = test4.RAW / "limits.npz"
    if not p.exists():
        with ProcessPoolExecutor(4) as ex:
            g, o = map(np.concatenate, zip(*((r[0], r[1]) for r in ex.map(test4._sample_one, [p for d in (("before",) if test4.CUT < 2020 else ("before", "after")) for p in sorted((s.DIR / d).glob("*.npz"))], chunksize=8))))
        k = np.unique(g); np.savez(p, k=k, v=np.array([np.sort(o[g == x])[:test4.PER][-1] for x in k], np.uint64))
    Z = np.load(p); return dict(zip(Z["k"].tolist(), Z["v"].tolist()))


def one(job):
    import pyarrow.compute as pc, pyarrow.parquet as pq
    i, f, lim = job; p = (MORE if NEW else OUT) / f"{i:05d}.npz"
    if p.exists():
        return 0
    wid, year, fld, n, kw = [], [], [], [], []
    for d in ("before", "after"):
        Z = np.load(s.DIR / d / f"{i:05d}.npz"); y, c = Z["year"], Z["n"].astype(np.int64); k = (Z["field"] > 0) & (c > 1) & (((y >= 2009) & (y <= test4.CUT)) if NEW else (((y >= 1989) & (y <= 2008)) | (y == 2020)))
        wid.append(Z["wid"][k]); year.append(y[k]); fld.append(Z["field"][k]); n.append(c[k]); kw.append(Z["kw"][np.repeat(k, c)])
    wid, year, fld, n, kw = map(np.concatenate, (wid, year, fld, n, kw)); st = np.cumsum(n) - n; order = np.argsort(wid); sw = wid[order]; hit = np.zeros(len(kw), bool); T = {}; N = names()
    if len(wid):
        o = test3.order(wid + 4); P = pq.ParquetFile(s.Remote(f["url"], f["meta"]["content_length"]))
        for g in range(P.num_row_groups):
            t = P.read_row_group(g, columns=["id", "title"]); w = np.array([int(x.rsplit("/W", 1)[1]) for x in t["id"].to_pylist()], np.int64); j = np.searchsorted(sw, w); j[j == len(sw)] = 0
            rows = np.flatnonzero(sw[j] == w)
            for r, title in zip(rows, t["title"].take(rows).to_pylist()):
                if title:
                    q = order[j[r]]; tx = norm(title); c = 0
                    for z in range(st[q], st[q] + n[q]):
                        if kw[z] >= 0 and N[kw[z]] in tx:
                            hit[z] = True; c += 1
                    if ((year[q] == 2020 or test4.CUT >= 2020) and c > 1) or (year[q] <= test4.CUT and int(o[q]) <= lim.get(int(fld[q]) * 10000 + int(year[q]), -1)):
                        T[int(wid[q])] = title
    tmp = p.with_suffix(".tmp")
    with open(tmp, "wb") as fh:
        np.savez(fh, wid=wid, year=year, field=fld, n=n.astype(np.uint16), kw=kw, hit=hit, tw=np.array(list(T), np.int64), tt=np.frombuffer("\n".join(" ".join(x.split()) for x in T.values()).encode(), np.uint8))   # read back with .tobytes().decode().split("\n")
    tmp.replace(p); return len(wid)


if __name__ == "__main__":
    (MORE if NEW else OUT).mkdir(exist_ok=True); lim = limits(); names(); t = time.time(); F = s.files("works")["files"]
    jobs = sorted(((i, f, lim) for i, f in enumerate(F)), key=lambda j: -j[1]["meta"]["content_length"])
    if len(sys.argv) > 1:
        jobs = jobs[:int(sys.argv[1])]
    with ProcessPoolExecutor(6) as ex:
        for k, _ in enumerate(ex.map(one, jobs), 1):
            if k % 100 == 0:
                print(k, "of", len(jobs), round((time.time() - t) / 60, 1), "min", flush=True)
    print("done", round((time.time() - t) / 60, 1), "min")
