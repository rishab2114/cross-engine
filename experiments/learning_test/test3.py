"""Learning test 3 (PROTOCOL_3.md): the same method on 25 unseen fields.
python3 test3.py verify    check the lookup against test 2's saved counts, before anything else
python3 test3.py before    per field: sample papers <= 2019, train, rank, drop already-linked pairs, save picks. Repeat daily.
python3 test3.py outcomes  only once all 25 fields' picks are saved and committed. Repeat until complete.
python3 test3.py test      once"""
import gzip, hashlib, json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import joblib, numpy as np, scipy.sparse as sp
H = Path(__file__).parent; sys.path.insert(0, str(H))
import explore, fetch, model as m, run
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


def sample(f, y):
    """Up to 10,000 random English articles with abstracts from field f in year y, keywords only."""
    assert y <= 2019
    p = RAW / f"{f}_{y}.gz"
    if p.exists():
        return
    flt = f"primary_topic.field.id:{f},publication_year:{y},{fetch.corpus.BASE_FILTER}" + (",primary_topic.subfield.id:!3313" if f == 33 else "")
    rows, page, want = {}, 1, None
    while want is None or (page - 1) * 200 < want:
        d = fetch.call({"filter": flt, "sample": PER_YEAR, "seed": SEED, "per_page": 200, "page": page, "select": "id,keywords"}); want = d["meta"]["count"]; page += 1
        for w in d["results"]:
            rows[w["id"]] = "\x1e".join(sorted({k["id"].rsplit("/", 1)[-1] + "\x1f" + k["display_name"].lower() for k in w["keywords"] or []}))
    if len(rows) < 0.98 * want:
        raise RuntimeError(f"{f} {y}: got {len(rows)} of {want}")
    RAW.mkdir(parents=True, exist_ok=True); t = p.with_suffix(".tmp")
    with gzip.open(t, "wt") as fh:
        fh.writelines(rows[i] + "\n" for i in sorted(rows))
    t.replace(p)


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


def links(k, partners, window):
    """Works in the window, any field, carrying k and each partner. Lists the works that carry k and any partner, and counts."""
    got = dict.fromkeys(partners, 0)
    for i in range(0, len(partners), 100):
        ps, cur, seen, want = partners[i:i + 100], "*", set(), None
        while cur:
            d = fetch.call({"filter": f"keywords.id:{k},keywords.id:{'|'.join(ps)},publication_year:{window}", "per_page": 200, "cursor": cur, "select": "id,keywords"})
            want = d["meta"]["count"] if want is None else want
            for w in d["results"]:
                if w["id"] not in seen:
                    seen.add(w["id"])
                    for p in {x["id"].rsplit("/", 1)[-1] for x in w["keywords"]} & set(ps):
                        got[p] += 1
            cur = d["meta"].get("next_cursor") if d["results"] and len(seen) < want else None
        if len(seen) < 0.99 * want:
            raise RuntimeError(f"{k}: got {len(seen)} of {want} works")
    return got


def verify():
    """Before any new field is fetched: the lookup must reproduce test 2's saved 2020-2024 counts (made with a different query)."""
    O = json.loads((H / "test2_outcomes.json").read_text()); c0 = fetch.oa.spent_today_usd(); bad = n = 0
    for k in list(O)[:6]:
        g = links(k, sorted(O[k]), "2020-2024"); n += len(g); bad += sum(g[p] != O[k][p] for p in g)
    print(n, "pairs compared,", bad, "differ; cost", round(fetch.oa.spent_today_usd() - c0, 4))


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


def newness(topic, known):
    """Check partners against all OpenAlex works to 2019 until every list has its 10 new ones. `known` keeps finished checks."""
    k, L = topic
    while True:
        ask = sorted({p for q, v in L.items() for p in first_new(v, known, 20 if q == "random" else 10)[1]})
        if not ask:
            return {q: first_new(v, known, 20 if q == "random" else 10)[0] for q, v in L.items()}
        known.update(links(k, ask, "-2019"))


def before():
    for f in sorted(FIELDS, key=lambda f: hashlib.sha256(f"{SEED}:{f}".encode()).hexdigest()):
        fin, tmp = OUT / f"{f}_picks.json.gz", OUT / f"{f}_part.json.gz"
        if fin.exists():
            continue
        R = load_json(tmp)
        try:
            if R is None:
                with ThreadPoolExecutor(8) as ex:
                    list(ex.map(lambda y: sample(f, y), range(2000, 2020)))
                R = rank(f); R["known"] = {k: {} for k in R["topics"]}; save_json(tmp, R)
            try:
                with ThreadPoolExecutor(8) as ex:
                    P = list(ex.map(lambda k: newness((k, R["topics"][k]["lists"]), R["known"][k]), R["topics"]))
            finally:
                save_json(tmp, R)
        except fetch.oa.BudgetExceeded as e:
            print("stopped:", e); break
        T = {k: {"name": t["name"], "picks": p, "labels": {x: t["labels"][x] for v in p.values() for x in v}} for (k, t), p in zip(R["topics"].items(), P)}
        save_json(fin, {**{k: v for k, v in R.items() if k not in ("topics", "known")}, "topics": T}); tmp.unlink()
        print(f, FIELDS[f], "topics", len(T), "short lists", sum(len(v) < 10 for t in T.values() for v in t["picks"].values()), "spent", round(fetch.oa.spent_today_usd(), 3), flush=True)
    print(len(list(OUT.glob("*_picks.json.gz"))), "of 25 fields locked; spent today", round(fetch.oa.spent_today_usd(), 3))


def locked():
    P = {f: load_json(OUT / f"{f}_picks.json.gz") for f in FIELDS}; assert all(P.values()), "not all 25 fields are locked"
    return P


def outcomes():
    P = locked(); dirty = subprocess.run(["git", "status", "--porcelain", "--", str(OUT)], capture_output=True, text=True, cwd=H).stdout
    assert "_picks" not in dirty, "commit every field's picks first"
    F = OUT / "outcomes.json.gz"; O = load_json(F) or {}; todo = [(f, k) for f in P for k in P[f]["topics"] if f"{f}|{k}" not in O]

    def job(x):
        f, k = x
        try:
            O[f"{f}|{k}"] = links(k, sorted({p for v in P[f]["topics"][k]["picks"].values() for p in v}), "2020-2024")
        except fetch.oa.BudgetExceeded:
            pass
    try:
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(job, todo))
    finally:
        save_json(F, O)
    print(len(O), "topics done,", len(todo) - sum(f"{f}|{k}" in O for f, k in todo), "left; spent today", round(fetch.oa.spent_today_usd(), 3))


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
    {"verify": verify, "before": before, "outcomes": outcomes, "test": test}[sys.argv[1]]()
