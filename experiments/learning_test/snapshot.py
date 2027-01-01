"""Read the few columns test 3 needs from OpenAlex's free public snapshot (no account or key; needs `pip install pyarrow requests`).
Each part file becomes one small local file: keyword numbers per work, year, field (0 unless an English article), work id.
Papers to 2019 and papers of 2020-2024 are extracted in separate passes into separate folders."""
import functools, io, json, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, requests, scipy.sparse as sp
H = Path(__file__).parent; DIR = H.parents[1] / "data" / "raw" / "openalex_snapshot"; BASE = "https://openalex.s3.amazonaws.com"
COLS = ["id", "publication_year", "language", "type", "is_xpac", "primary_topic.field.id", "primary_topic.subfield.id", "keywords.list.element.id"]
S = requests.Session()


class Remote(io.RawIOBase):
    """A remote file read by byte ranges, so only the wanted columns are downloaded."""
    def __init__(self, url, size):
        self.url, self.size, self.pos = url.replace("s3://openalex", BASE), size, 0
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, o, w=0):
        self.pos = (0, self.pos, self.size)[w] + o; return self.pos
    def read(self, n=-1):
        n = self.size - self.pos if n is None or n < 0 else min(n, self.size - self.pos)
        for i in range(7):
            try:
                r = S.get(self.url, headers={"Range": f"bytes={self.pos}-{self.pos + n - 1}"}, timeout=90) if n > 0 else None
                d = r.content if r is not None else b""
                if r is None or (r.status_code == 206 and len(d) == n):
                    self.pos += n; return d
            except requests.RequestException:
                pass
            time.sleep(2 ** i)
        raise OSError(f"could not read {self.url}")


def files(entity):
    p = DIR / f"{entity}_manifest.json"
    if not p.exists():
        DIR.mkdir(parents=True, exist_ok=True); u = f"{BASE}/data/parquet/{entity}/manifest.json"
        for i in range(6):
            try:
                r = S.get(u, timeout=90); r.raise_for_status(); break
            except requests.RequestException:
                if i == 5:
                    raise
                time.sleep(2 ** i)
        p.write_bytes(r.content)
    return json.loads(p.read_text())


@functools.lru_cache(1)
def vocab():
    """Keyword ids (last part of the address) and lower-case names; the position is the keyword's number."""
    import pyarrow.parquet as pq
    p = DIR / "keywords.json"
    if not p.exists():
        d = {}
        for f in files("keywords")["files"]:
            t = pq.ParquetFile(Remote(f["url"], f["meta"]["content_length"])).read(columns=["id", "display_name"]).to_pydict()
            d.update(zip(t["id"], t["display_name"]))
        ks = sorted(d); p.write_text(json.dumps([[k.rsplit("/keywords/", 1)[-1] for k in ks], [(d[k] or "").lower() for k in ks], ks]))
    return json.loads(p.read_text())


@functools.lru_cache(1)
def _voc():
    import pyarrow as pa
    return pa.array(vocab()[2])


def extract_one(job):
    import pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq
    i, f, lo, hi, out = job; p = out / f"{i:05d}.npz"
    if p.exists():
        return 0
    voc = _voc(); P = pq.ParquetFile(Remote(f["url"], f["meta"]["content_length"])); R = {k: [] for k in ("kw", "n", "year", "field", "wid")}; miss = 0
    num = lambda c: pc.fill_null(pc.cast(pc.replace_substring_regex(c, r"^.*/", ""), pa.int32()), 0).to_numpy(zero_copy_only=False)
    for g in range(P.num_row_groups):
        t = P.read_row_group(g, columns=COLS); y = t["publication_year"]
        t = t.filter(pc.and_(pc.and_(pc.greater_equal(y, lo), pc.less_equal(y, hi)), pc.invert(pc.fill_null(t["is_xpac"], False)))).combine_chunks()
        if not t.num_rows:
            continue
        col = lambda c: pa.chunked_array(t[c]).combine_chunks() if t[c].num_chunks != 1 else t[c].chunk(0)
        k, pt = col("keywords"), col("primary_topic"); k = pc.fill_null(pc.list_value_length(k), 0), k
        kid = pc.struct_field(pc.list_flatten(k[1]), "id"); idx = pc.fill_null(pc.index_in(kid, voc), -1).to_numpy(zero_copy_only=False).astype(np.int32); miss += int((idx < 0).sum())
        fld, sub = num(pc.struct_field(pt, [1, 0]) if pt.type[1].name == "field" else pc.struct_field(pc.struct_field(pt, "field"), "id")), num(pc.struct_field(pc.struct_field(pt, "subfield"), "id"))
        ok = pc.and_(pc.fill_null(pc.equal(t["language"], "en"), False), pc.fill_null(pc.equal(t["type"], "article"), False)).to_numpy()
        R["kw"].append(idx); R["n"].append(k[0].to_numpy(zero_copy_only=False).astype(np.uint16)); R["year"].append(t["publication_year"].to_numpy().astype(np.int16))
        R["field"].append(np.where(ok & (sub != 3313), fld, 0).astype(np.int8)); R["wid"].append(pc.cast(pc.replace_substring_regex(t["id"], r"^.*/W", ""), pa.int64()).to_numpy())
    Z = {k: np.concatenate(v) if v else np.zeros(0, np.int64) for k, v in R.items()}; assert len(Z["kw"]) == Z["n"].sum(); tmp = p.with_suffix(".tmp")
    with open(tmp, "wb") as fh:
        np.savez(fh, miss=miss, **Z)
    tmp.replace(p); return len(Z["n"])


def extract(name, lo, hi, workers=8):
    out = DIR / name; out.mkdir(parents=True, exist_ok=True); vocab(); W = files("works"); t = time.time()
    jobs = sorted(((i, f, lo, hi, out) for i, f in enumerate(W["files"])), key=lambda j: -j[1]["meta"]["content_length"])
    with ProcessPoolExecutor(workers) as ex:
        for n, _ in enumerate(ex.map(extract_one, jobs), 1):
            if n % 200 == 0:
                print(n, "of", len(jobs), "files,", round((time.time() - t) / 60, 1), "min", flush=True)
    return out


def _cotag_one(a):
    p, topics, V = a; Z = np.load(p); kw, n = Z["kw"], Z["n"].astype(np.int64); st = np.r_[0, np.cumsum(n)]
    lut = np.full(V + 1, -1, np.int32); lut[topics] = np.arange(len(topics)); h = np.flatnonzero(lut[kw] >= 0)          # kw -1 reads the spare last slot
    if not len(h):
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    w = np.repeat(np.arange(len(n)), n)[h]; ln = n[w]; off = np.repeat(st[w] - np.r_[0, np.cumsum(ln)[:-1]], ln) + np.arange(ln.sum())
    other = kw[off]; t = np.repeat(lut[kw[h]], ln); keep = other >= 0
    return np.unique(t[keep].astype(np.int64) * V + other[keep], return_counts=True)


class Rows(dict):
    """topic number -> dense row of counts, built on demand (there are 1.9 million keywords)."""
    def __init__(self, topics, M):
        super().__init__((int(k), i) for i, k in enumerate(topics)); self.M = M
    def __getitem__(self, k):
        return np.asarray(self.M[super().__getitem__(k)].todense()).ravel()


def cotags(name, topics, workers=4):
    """For each topic number, works shared with every keyword, over all extracted works in any field."""
    V = len(vocab()[0]); topics = np.array(sorted(topics)); M = sp.csr_matrix((len(topics), V), dtype=np.int32)
    add = lambda c, n: sp.csr_matrix((n.astype(np.int32), (c // V, c % V)), M.shape); buf = []
    with ProcessPoolExecutor(workers) as ex:
        for c, n in ex.map(_cotag_one, [(p, topics, V) for p in sorted((DIR / name).glob("*.npz"))], chunksize=4):
            buf.append((c, n))
            if len(buf) == 100:
                M = M + add(*map(np.concatenate, zip(*buf))); buf = []
    return Rows(topics, M + add(*map(np.concatenate, zip(*buf))) if buf else M)
