"""Learning test 3 (PROTOCOL_3.md, amendments 1 and 2): the same method on 25 unseen fields, read from OpenAlex's free public snapshot.
python3 test3.py extract   papers to 2019 only
python3 test3.py verify    the lookup must agree with test 2's saved counts up to 2019
python3 test3.py before    sample each field, train, rank, drop already-linked pairs, save picks
python3 test3.py outcomes  only once all 25 fields' picks are committed: extract 2020-2024 and count
python3 test3.py test      once"""
import gzip, json, subprocess, sys
from pathlib import Path
import joblib, numpy as np, scipy.sparse as sp
H = Path(__file__).parent; sys.path.insert(0, str(H))
import explore, fetch, model as m, run, snapshot
SEED, PER_YEAR, TOPICS, DEPTH, STEP = 20261231, 10_000, 60, 400, 20
SIX = m.SIMPLE + ["spread"]; ALL = SIX + ["learned", "transferred"]; NEED = 18
FIELDS = {11: "Agricultural and Biological Sciences", 12: "Arts and Humanities", 13: "Biochemistry, Genetics and Molecular Biology",
          14: "Business, Management and Accounting", 15: "Chemical Engineering", 16: "Chemistry", 17: "Computer Science", 18: "Decision Sciences",
          19: "Earth and Planetary Sciences", 21: "Energy", 22: "Engineering", 23: "Environmental Science", 24: "Immunology and Microbiology",
          25: "Materials Science", 26: "Mathematics", 27: "Medicine", 28: "Neuroscience", 29: "Nursing",
          30: "Pharmacology, Toxicology and Pharmaceutics", 31: "Physics and Astronomy", 32: "Psychology", 33: "Social Sciences (without Transportation)",
          34: "Veterinary", 35: "Dentistry", 36: "Health Professions"}
RAW, OUT = fetch.RAW.parent / "learning_test3", H / "test3"


def load_json(p):
    return json.load(gzip.open(p, "rt")) if p.exists() else None


def save_json(p, d):
    p.parent.mkdir(exist_ok=True); t = p.with_suffix(".tmp")
    with gzip.open(t, "wt") as fh:
        json.dump(d, fh)
    t.replace(p)


def order(wid):
    """Fixed pseudo-random order of works (splitmix64 of the id and the seed); a sample is the first 10,000."""
    with np.errstate(over="ignore"):
        z = wid.astype(np.uint64) + np.uint64(SEED) * np.uint64(0x9E3779B97F4A7C15)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9); z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return z ^ (z >> np.uint64(31))


def samples():
    """Up to 10,000 random English articles per field and year, 2000-2019, as keyword lists."""
    if (RAW / "done").exists():
        return
    ids, names, _ = snapshot.vocab(); keep = {}
    for p in sorted((snapshot.DIR / "before").glob("*.npz")):
        Z = np.load(p); y, f, n, kw = Z["year"], Z["field"], Z["n"].astype(np.int64), Z["kw"]; st = np.r_[0, np.cumsum(n)]; assert not len(y) or y.max() <= 2019
        o = order(Z["wid"]); g = np.where((f > 0) & (y >= 2000), f.astype(int) * 10000 + y, 0)
        for c in np.unique(g[g > 0]):
            if c // 10000 in FIELDS:
                q = np.flatnonzero(g == c); q = q[np.argsort(o[q])[:PER_YEAR]]
                keep[c] = sorted(keep.get(c, []) + [(int(o[i]), kw[st[i]:st[i + 1]].tobytes()) for i in q])[:PER_YEAR]
    RAW.mkdir(parents=True, exist_ok=True)
    for f in FIELDS:
        for y in range(2000, 2020):
            with gzip.open(RAW / f"{f}_{y}.gz", "wt") as fh:
                for _, b in keep.get(f * 10000 + y, []):
                    fh.write("\x1e".join(ids[k] + "\x1f" + names[k] for k in np.frombuffer(b, np.int32) if k >= 0) + "\n")
    (RAW / "done").write_text("")


def load(f):
    ids, names, r, c, yr = {}, [], [], [], []
    for y in range(2000, 2020):
        for line in gzip.open(RAW / f"{f}_{y}.gz", "rt"):
            for k in filter(None, line.rstrip("\n").split("\x1e")):
                kid, nm = k.split("\x1f")
                if kid not in ids:
                    ids[kid] = len(names); names.append((kid, nm))
                r.append(len(yr)); c.append(ids[kid])
            yr.append(y)
    X = sp.csr_matrix((np.ones(len(r), np.float32), (r, c)), (len(yr), len(names))); X.data[:] = 1
    return X, np.array(yr), np.zeros(len(yr), int), [n for _, n in names], [k for k, _ in names]


def rank(f):
    """Train on papers <= 2014 and links of 2015-2019, then rank new partners for each test topic from papers <= 2019."""
    X, yr, fl, names, kids = load(f); s = explore.Rich(X, yr, fl, names, 2014)
    F, y, w, _ = explore.rows(s, run.future(X, yr, s, 2015, 2019), run.anchors(s, kids, range(7), 1000, 11), SEED)
    mods = {"learned": run.fit(m.make_models()["logistic"], F, (y >= 2).astype(int), w), "transferred": joblib.load(H / "test2_model.joblib")}
    t = explore.Rich(X, yr, fl, names, 2019); cut = np.quantile(t.rec, 0.75)
    used = set(json.loads((H / "frozen.json").read_text())["test_anchors"]) | set(json.loads((H / "test2_frozen.json").read_text())["anchors"])
    anc = [a for a in run.anchors(t, kids, (7, 8, 9), 10**6, 12) if kids[t.vocab[a]] not in used][:TOPICS]; T = {}
    for n, a in enumerate(anc):
        bs = t.candidates(a); G = t.rich(a, bs); rng = np.random.default_rng([SEED, f, n]); tie = rng.random(len(bs)); low = t.rec[bs] <= cut
        sc = {**m.simple_scores(G), "spread": G[:, explore.COLS.index("spread")], **{k: v.predict_proba(G)[:, 1] for k, v in mods.items()}}
        kb = [kids[t.vocab[b]] for b in bs]; L = {}
        for q, v in sc.items():
            o = np.lexsort((tie, -np.asarray(v)))
            L[f"gate1|{q}"], L[f"gate2|{q}"] = [kb[i] for i in o[:DEPTH]], [kb[i] for i in o[low[o]][:DEPTH]]
        L["random"] = [kb[i] for i in rng.permutation(len(bs))[:DEPTH]]
        nm = dict(zip(kb, (t.names[b] for b in bs)))
        T[kids[t.vocab[a]]] = {"name": t.names[a], "lists": L, "labels": {k: nm[k] for v in L.values() for k in v}}
    return {"field": FIELDS[f], "papers": len(yr), "train_rows": len(y), "train_hits": int((y >= 2).sum()), "vocab": len(t.vocab), "topics": T}


def verify():
    """Agreement with test 2's saved worldwide counts to 2019 (live API), amendment 2: of pairs with at least 2 works in one source,
    the share linked at all in the other. Fixed bar: 95% both ways. Amendment 1's check on all pairs failed (verify_amendment1.json)."""
    B = json.load(gzip.open(H / "test2_before.json.gz", "rt")); ids = snapshot.vocab()[0]; no = {k: i for i, k in enumerate(ids)}
    C = snapshot.cotags("before", [no[k] for k in B if k in no]); a = af = b = bf = 0
    for k, d in B.items():
        row = C[no[k]] if k in no else np.zeros(len(ids), int)
        for x, n in d.items():
            if x != k and n >= 2:
                a += 1; af += x in no and row[no[x]] > 0
        for i in np.flatnonzero(row >= 2):
            if ids[i] != k:
                b += 1; bf += ids[i] in d
    r = {"topics": len(B), "api_pairs_2plus": a, "found_in_snapshot": float(af / a), "snapshot_pairs_2plus": b, "found_in_api": float(bf / b)}
    r["pass"] = min(r["found_in_snapshot"], r["found_in_api"]) >= 0.95
    OUT.mkdir(exist_ok=True); (OUT / "verify.json").write_text(json.dumps(r, indent=1)); print(r)


def first_new(lst, known, n=10):
    """The first n partners with no earlier shared work, and the partners still to be checked before that is settled."""
    out, ask = [], []
    for p in lst:
        if p not in known:
            ask.append(p)
        elif known[p] == 0 and not ask:
            out.append(p)
        if len(out) == n or len(ask) == STEP:
            break
    return out, ask


def choose(L, known):
    return {q: first_new(v, known, 20 if q == "random" else 10)[0] for q, v in L.items()}


def before():
    assert json.loads((OUT / "verify.json").read_text())["pass"]; samples(); ids = snapshot.vocab()[0]; no = {k: i for i, k in enumerate(ids)}; R = {}
    for f in FIELDS:
        p = RAW / f"{f}_ranked.json.gz"
        if not p.exists():
            save_json(p, rank(f))
        R[f] = load_json(p); print(f, FIELDS[f], {k: v for k, v in R[f].items() if k not in ("topics", "field")}, "topics", len(R[f]["topics"]), flush=True)
    C = snapshot.cotags("before", {no[k] for r in R.values() for k in r["topics"]})
    for f, r in R.items():
        T = {}
        for k, t in r["topics"].items():
            row = C[no[k]]; pk = choose(t["lists"], {x: int(row[no[x]]) for v in t["lists"].values() for x in v})
            T[k] = {"name": t["name"], "picks": pk, "labels": {x: t["labels"][x] for v in pk.values() for x in v}}
        save_json(OUT / f"{f}_picks.json.gz", {**{k: v for k, v in r.items() if k != "topics"}, "topics": T})
        print(f, "lists short of 10:", sum(len(v) < 10 for t in T.values() for v in t["picks"].values()))


def locked():
    P = {f: load_json(OUT / f"{f}_picks.json.gz") for f in FIELDS}; assert all(P.values()), "not all 25 fields are locked"
    return P


def outcomes():
    P = locked(); dirty = subprocess.run(["git", "status", "--porcelain", "--", str(OUT)], capture_output=True, text=True, cwd=H).stdout
    assert not dirty, "commit every field's picks first"
    snapshot.extract("after", 2020, 2024); ids = snapshot.vocab()[0]; no = {k: i for i, k in enumerate(ids)}
    C = snapshot.cotags("after", {no[k] for r in P.values() for k in r["topics"]})
    O = {}
    for f, r in P.items():
        for k, t in r["topics"].items():
            row = C[no[k]]; O[f"{f}|{k}"] = {p: int(row[no[p]]) for p in sorted({p for v in t["picks"].values() for p in v})}
    save_json(OUT / "outcomes.json.gz", O); print(len(O), "topics done")


def judge(P, O):
    rate = lambda f, k, q: sum(O[f"{f}|{k}"][p] >= 2 for p in P[f]["topics"][k]["picks"][q]) / 10
    R = {g: {q: np.array([np.mean([rate(f, k, f"{g}|{q}") for k in P[f]["topics"]] or [0]) for f in P]) for q in ALL} for g in ("gate1", "gate2")}
    out = {"fields": {FIELDS[f]: {"topics": len(P[f]["topics"]), **{q: float(R["gate1"][q][i]) for q in ALL}, "popular_removed": {q: float(R["gate2"][q][i]) for q in ALL},
                                  "win": bool(all(R["gate1"]["learned"][i] > R["gate1"][q][i] for q in SIX))} for i, f in enumerate(P)}}
    out["random"] = float(np.mean([np.mean([O[f"{f}|{k}"][p] >= 2 for p in t["picks"]["random"]]) for f in P for k, t in P[f]["topics"].items() if t["picks"]["random"]]))
    for g, mark in (("gate1", "mark1_average"), ("gate2", "mark3_popular_removed")):
        r = {"mean": {q: float(v.mean()) for q, v in R[g].items()}, "vs": {}, "transferred_vs": {q: m.boot(R[g]["transferred"] - R[g][q], SEED) for q in SIX}}
        for q in SIX:
            c = m.boot(R[g]["learned"] - R[g][q], SEED); ok = c["ci95"][0] > 0
            if g == "gate1" and q in m.SIMPLE:
                ok = ok and R[g]["learned"].mean() >= 1.2 * R[g][q].mean() - 1e-12
            r["vs"][q] = {**c, "pass": bool(ok)}
        r["pass"] = all(c["pass"] for c in r["vs"].values()); out[mark] = r
    n = sum(v["win"] for v in out["fields"].values()); out["mark2_breadth"] = {"fields_won": n, "needed": NEED, "pass": n >= NEED}
    out["PASS"] = all(out[k]["pass"] for k in ("mark1_average", "mark2_breadth", "mark3_popular_removed"))
    return out


def test():
    F = OUT / "results.json"
    if F.exists():
        sys.exit("test 3 has already been run")
    P, O = locked(), load_json(OUT / "outcomes.json.gz"); assert {f"{f}|{k}" for f in P for k in P[f]["topics"]} == set(O)
    txt = json.dumps(judge(P, O), indent=1); F.write_text(txt); print(txt)


if __name__ == "__main__":
    {"extract": lambda: snapshot.extract("before", 0, 2019), "verify": verify, "before": before, "outcomes": outcomes, "test": test}[sys.argv[1]]()
