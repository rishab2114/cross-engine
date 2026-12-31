"""Learning test 2 (PROTOCOL_2.md). Stages, in order:
python3 test2.py freeze | before | outcomes | test      ('before' is repeated daily until complete)"""
import gzip, hashlib, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import joblib, numpy as np
H = Path(__file__).parent; sys.path.insert(0, str(H))
import explore, fetch, model as m, run
SEED = 20261230; SIX = m.SIMPLE + ["spread"]; ALL = SIX + ["learned"]
F_FROZEN, F_MODEL, F_BEFORE, F_PART, F_OUT, F_RES = (H / f"test2_{x}" for x in
    ("frozen.json", "model.joblib", "before.json.gz", "before_partial.json.gz", "outcomes.json", "results.json"))


def read(p):
    return json.load(gzip.open(p, "rt")) if p.exists() else {}


def write(p, d):
    with gzip.open(p, "wt") as fh:
        json.dump(d, fh)


def freeze():
    if F_FROZEN.exists():
        sys.exit("already frozen")
    X, yr, fl, names, kids = run.load(2019)
    s = explore.Rich(X, yr, fl, names, 2014)
    F, y, w, _ = explore.rows(s, run.future(X, yr, s, 2015, 2019), run.anchors(s, kids, range(7), 1000, 11), SEED)
    joblib.dump(run.fit(m.make_models()["logistic"], F, (y >= 2).astype(int), w), F_MODEL)
    t = explore.Rich(X, yr, fl, names, 2019); used = set(json.loads((H / "frozen.json").read_text())["test_anchors"])
    pool = [kids[t.vocab[a]] for a in run.anchors(t, kids, (7, 8, 9), 10**6, 12)]
    anc = [k for k in pool if k not in used][:100]
    rec = {"model_sha256": hashlib.sha256(F_MODEL.read_bytes()).hexdigest(), "train_rows": len(y), "train_hits": int((y >= 2).sum()),
           "vocab_2019": len(t.vocab), "available": len(pool) - len(used & set(pool)), "anchors": anc}
    F_FROZEN.write_text(json.dumps(rec, indent=1)); print({k: v for k, v in rec.items() if k != "anchors"}, len(anc))


def before():
    """Worldwide co-tags up to 2019 for each topic. Reads nothing from 2020 on. Keeps finished pages when the cap stops it."""
    done, part = read(F_BEFORE), read(F_PART); todo = [k for k in json.loads(F_FROZEN.read_text())["anchors"] if k not in done]
    for k in todo:
        part.setdefault(k, {"cursor": "*", "out": {}})

    def job(k):
        try:
            run.cotags(k, "-2019", part[k])
        except fetch.oa.BudgetExceeded:
            pass
    try:
        with ThreadPoolExecutor(10) as ex:
            list(ex.map(job, todo))
    finally:
        done.update({k: part[k]["out"] for k in todo if part[k]["cursor"] is None})
        write(F_BEFORE, done); write(F_PART, {k: v for k, v in part.items() if v["cursor"] not in (None, "*")})
    print(len(done), "of 100 topics; spent today", round(fetch.oa.spent_today_usd(), 3))


def picks(scores, new, popular, tie):
    """Top 10 new partners per method, for gate 1 (all) and gate 2 (most popular quarter removed)."""
    out = {}
    for g, ok in (("gate1", new), ("gate2", new & ~popular)):
        i = np.flatnonzero(ok)
        out[g] = {k: i[np.lexsort((tie[i], -np.asarray(v)[i]))[:10]].tolist() for k, v in scores.items()}
    return out


def lists():
    fz = json.loads(F_FROZEN.read_text()); assert hashlib.sha256(F_MODEL.read_bytes()).hexdigest() == fz["model_sha256"]
    B = read(F_BEFORE); assert set(B) == set(fz["anchors"]), "the 'before' stage is not complete"
    X, yr, fl, names, kids = run.load(2019); s = explore.Rich(X, yr, fl, names, 2019); assert len(s.vocab) == fz["vocab_2019"]
    idx = {kids[v]: i for i, v in enumerate(s.vocab)}; mod = joblib.load(F_MODEL); cut = np.quantile(s.rec, 0.75); out = {}
    for n, k in enumerate(fz["anchors"]):
        a = idx[k]; bs = s.candidates(a); G = s.rich(a, bs); rng = np.random.default_rng([SEED, n]); kb = np.array([kids[s.vocab[b]] for b in bs])
        sc = {**m.simple_scores(G), "spread": G[:, explore.COLS.index("spread")], "learned": mod.predict_proba(G)[:, 1]}
        new = np.array([x not in B[k] for x in kb]); p = picks(sc, new, s.rec[bs] > cut, rng.random(len(bs)))
        out[k] = {"name": s.names[a], "labels": {kb[i]: s.names[bs[i]] for g in p.values() for v in g.values() for i in v},
                  **{g: {q: [str(kb[i]) for i in v] for q, v in d.items()} for g, d in p.items()},
                  "random": [str(x) for x in rng.choice(kb[new], min(20, new.sum()), replace=False)]}
    return out


def count_after(k, partners):
    """2020-2024 works carrying k and each partner. One OR-query per batch; partners absent from the full group list have none."""
    got = {}
    for i in range(0, len(partners), 50):
        ps, cur = partners[i:i + 50], "*"; seen = {}
        while cur:
            d = fetch.call({"filter": f"keywords.id:{k},keywords.id:{'|'.join(ps)},publication_year:2020-2024", "group_by": "keywords.id", "per_page": 200, "cursor": cur})
            seen.update({g["key"].rsplit("/", 1)[-1]: g["count"] for g in d["group_by"]}); cur = d["meta"].get("next_cursor") if d["group_by"] else None
        got.update({p: seen.get(p, 0) for p in ps})
    return got


def outcomes():
    F = H / "test2_picks.json"
    if not F.exists():
        F.write_text(json.dumps(lists(), indent=0))
    L = json.loads(F.read_text()); done = json.loads(F_OUT.read_text()) if F_OUT.exists() else {}
    todo = [k for k in L if k not in done]

    def job(k):
        try:
            done[k] = count_after(k, sorted({p for g in ("gate1", "gate2") for v in L[k][g].values() for p in v} | set(L[k]["random"])))
        except fetch.oa.BudgetExceeded:
            pass
    try:
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(job, todo))
    finally:
        F_OUT.write_text(json.dumps(done, indent=0, sort_keys=True))
    print(len(done), "of", len(L), "topics; spent today", round(fetch.oa.spent_today_usd(), 3))


def judge(L, O):
    rate = lambda k, ps: sum(O[k][p] >= 2 for p in ps) / 10
    out = {"random_rate": float(np.mean([np.mean([O[k][p] >= 2 for p in L[k]["random"]]) for k in L]))}
    for g in ("gate1", "gate2"):
        R = {q: np.array([rate(k, L[k][g][q]) for k in L]) for q in ALL}; r = {"hit_rate": {q: float(v.mean()) for q, v in R.items()}, "vs": {}}
        for b in SIX:
            c = m.boot(R["learned"] - R[b], SEED); c["pass"] = c["ci95"][0] > 0
            if g == "gate1" and b in m.SIMPLE:
                c["pass"] = c["pass"] and R["learned"].mean() >= 1.2 * R[b].mean() - 1e-12
            r["vs"][b] = c
        r["pass"] = all(c["pass"] for c in r["vs"].values()); out[g] = r
    out["PASS"] = out["gate1"]["pass"] and out["gate2"]["pass"]
    return out


def test():
    if F_RES.exists():
        sys.exit("test 2 has already been run")
    L, O = json.loads((H / "test2_picks.json").read_text()), json.loads(F_OUT.read_text()); assert len(L) == 100 and set(L) == set(O)
    txt = json.dumps(judge(L, O), indent=1, default=bool); F_RES.write_text(txt); print(txt)  # default: numpy booleans


if __name__ == "__main__":
    {"freeze": freeze, "before": before, "outcomes": outcomes, "test": test}[sys.argv[1]]()
