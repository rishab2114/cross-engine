"""python3 run.py dev     choose the model on development years
python3 run.py freeze  fit the final model and rank test candidates from papers <= 2014 (reads no 2015-2019 outcome)
python3 run.py world   download worldwide co-tags for the 100 gate-1 anchors
python3 run.py test    the single final test; refuses to run twice"""
import gzip, hashlib, json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import joblib, numpy as np, scipy.sparse as sp
H = Path(__file__).parent; sys.path.insert(0, str(H))
import fetch, model as m
SEED = 20261229; RAW = fetch.RAW


def load(max_year):
    """Papers up to max_year only, so a stage cannot see years it should not."""
    ids, names, rows, cols, year, field = {}, [], [], [], [], []
    for fi, f in enumerate(("economics", "transport")):
        for y in range(2000, max_year + 1):
            for line in gzip.open(RAW / f"{f}_{y}.tsv.gz", "rt"):
                ks = line.rstrip("\n").split("\t")[2]
                for k in ks.split("\x1e") if ks else []:
                    kid, nm = k.split("\x1f")
                    if kid not in ids:
                        ids[kid] = len(names); names.append((kid, nm))
                    rows.append(len(year)); cols.append(ids[kid])
                year.append(y); field.append(fi)
    X = sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), (len(year), len(names)))
    X.data[:] = 1
    return X, np.array(year), np.array(field), [n for _, n in names], [k for k, _ in names]


def group(kid):
    """Stable split of concepts: 0-4 train, 5-6 development, 7-9 test."""
    return int(hashlib.sha256(f"{SEED}:{kid}".encode()).hexdigest(), 16) % 10


def anchors(s, kids, groups, n, seed):
    ok = [i for i in range(len(s.vocab)) if s.rec[i] >= m.MIN_ANCHOR and group(kids[s.vocab[i]]) in groups]
    return np.random.default_rng(seed).permutation(ok)[:n]


def future(X, year, s, lo, hi):
    P = X[(year >= lo) & (year <= hi)][:, s.vocab]
    return (P.T @ P).tocsr()


def train_set(s, fut, anc, rng, neg=300):
    Fs, ys, ws = [], [], []
    for a in anc:
        bs = s.candidates(a); hit = np.asarray(fut[a].todense()).ravel()[bs] >= 2
        p, q = np.flatnonzero(hit), np.flatnonzero(~hit); pick = rng.choice(q, min(neg, len(q)), replace=False)
        Fs.append(s.features(a, bs[np.r_[p, pick]])); ys.append(np.r_[np.ones(len(p)), np.zeros(len(pick))])
        ws.append(np.r_[np.ones(len(p)), np.full(len(pick), len(q) / len(pick))])
    return np.vstack(Fs), np.concatenate(ys), np.concatenate(ws)


def fit(mod, F, y, w):
    return mod.fit(F, y, **({"logisticregression__sample_weight": w} if hasattr(mod, "steps") else {"sample_weight": w}))


def evaluate(s, fut, anc, mods):
    out = []
    for a in anc:
        rng = np.random.default_rng([SEED, int(a)]); bs = s.candidates(a); F = s.features(a, bs)
        hit = np.asarray(fut[a].todense()).ravel()[bs] >= 2
        sc = {**m.simple_scores(F), **{k: v.predict_proba(F)[:, 1] for k, v in mods.items()}}
        mp = m.matched_pairs(s.rec[bs], hit, rng)
        out.append({"random": float(hit.mean()), "n_hits": int(hit.sum()), "top10": {k: m.top10(v, hit, rng) for k, v in sc.items()},
                    "win": {k: m.win_rate(v, mp) for k, v in sc.items()} if len(mp) else None})
    return out


def means(rows):
    ks = rows[0]["top10"]; w = [r for r in rows if r["win"]]
    return {"anchors": len(rows), "random_top10": float(np.mean([r["random"] for r in rows])),
            "top10": {k: float(np.mean([r["top10"][k] for r in rows])) for k in ks},
            "win": {k: float(np.mean([r["win"][k] for r in w])) for k in ks}, "win_anchors": len(w)}


def dev():
    X, yr, fl, names, kids = load(2014)
    s0 = m.Snapshot(X, yr, fl, names, 2004); rng = np.random.default_rng(SEED)
    F, y, w = train_set(s0, future(X, yr, s0, 2005, 2009), anchors(s0, kids, range(5), 600, 1), rng)
    mods = {k: fit(v, F, y, w) for k, v in m.make_models().items()}
    mods["shuffled"] = fit(m.make_models()["boost_small"], F, rng.permutation(y), w)
    s1 = m.Snapshot(X, yr, fl, names, 2009)
    r = means(evaluate(s1, future(X, yr, s1, 2010, 2014), anchors(s1, kids, (5, 6), 200, 2), mods))
    r.update(vocab_2004=len(s0.vocab), vocab_2009=len(s1.vocab), train_rows=len(y), train_hits=int(y.sum()))
    r["chosen"] = max(m.make_models(), key=lambda k: r["top10"][k])
    (H / "dev.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))


def freeze():
    if (H / "frozen.json").exists():
        sys.exit("already frozen")
    chosen = json.loads((H / "dev.json").read_text())["chosen"]
    X, yr, fl, names, kids = load(2014)
    s = m.Snapshot(X, yr, fl, names, 2009)
    F, y, w = train_set(s, future(X, yr, s, 2010, 2014), anchors(s, kids, range(7), 1000, 3), np.random.default_rng(SEED + 1))
    mod = fit(m.make_models()[chosen], F, y, w); joblib.dump(mod, RAW / "final.joblib")
    t = m.Snapshot(X, yr, fl, names, 2014); anc = anchors(t, kids, (7, 8, 9), 300, 4)
    rec = {"model": chosen, "model_sha256": hashlib.sha256((RAW / "final.joblib").read_bytes()).hexdigest(), "train_rows": len(y), "train_hits": int(y.sum()),
           "vocab_2014": len(t.vocab), "test_anchors": [kids[t.vocab[a]] for a in anc], "gate1_anchors": [kids[t.vocab[a]] for a in anc[:100]]}
    (H / "frozen.json").write_text(json.dumps(rec, indent=1)); print({k: v for k, v in rec.items() if "anchors" not in k}, len(anc))


def cotags(kid, window, state=None):
    """Every keyword sharing any OpenAlex work with kid in the window, with counts. `state` keeps finished pages,
    so a download stopped by the daily cap resumes where it left off."""
    state = {"cursor": "*", "out": {}} if state is None else state
    while state["cursor"]:
        d = fetch.call({"filter": f"keywords.id:{kid},publication_year:{window}", "group_by": "keywords.id", "per_page": 200, "cursor": state["cursor"]})
        state["out"].update({g["key"].rsplit("/", 1)[-1]: g["count"] for g in d["group_by"]})
        state["cursor"] = d["meta"].get("next_cursor") if d["group_by"] else None
    return state["out"]


def world():
    f, pf = H / "worldwide.json.gz", H / "worldwide_partial.json.gz"
    read = lambda p: json.load(gzip.open(p, "rt")) if p.exists() else {}
    done, part = read(f), read(pf)
    todo = [f"{k}|{w}" for k in json.loads((H / "frozen.json").read_text())["gate1_anchors"] for w in ("-2014", "2015-2019") if f"{k}|{w}" not in done]
    for k in todo:
        part.setdefault(k, {"cursor": "*", "out": {}})

    def job(k):
        try:
            cotags(*k.split("|"), part[k])
        except fetch.oa.BudgetExceeded:
            pass
    try:
        with ThreadPoolExecutor(10) as ex:
            list(ex.map(job, todo))
    finally:
        done.update({k: part[k]["out"] for k in todo if part[k]["cursor"] is None})
        part = {k: v for k, v in part.items() if v["cursor"] not in (None, "*")}
        for p, d in ((f, done), (pf, part)):
            with gzip.open(p, "wt") as fh:
                json.dump(d, fh)
    print(len(done), "of 200 windows;", len(part), "part-done; spent today", round(fetch.oa.spent_today_usd(), 3))


def test():
    if (H / "results.json").exists():
        sys.exit("the final test has already been run once")
    fz = json.loads((H / "frozen.json").read_text()); W = json.load(gzip.open(H / "worldwide.json.gz", "rt")); assert len(W) == 200
    assert hashlib.sha256((RAW / "final.joblib").read_bytes()).hexdigest() == fz["model_sha256"]
    X, yr, fl, names, kids = load(2019); t = m.Snapshot(X, yr, fl, names, 2014); assert len(t.vocab) == fz["vocab_2014"]
    idx = {kids[v]: i for i, v in enumerate(t.vocab)}; mods = {"learned": joblib.load(RAW / "final.joblib")}
    anc = [idx[k] for k in fz["test_anchors"]]; rows = evaluate(t, future(X, yr, t, 2015, 2019), anc, mods)
    g1, examples = [], []
    for k in fz["gate1_anchors"]:
        a = idx[k]; rng = np.random.default_rng([SEED, 1, a]); before, after = W[f"{k}|-2014"], W[f"{k}|2015-2019"]
        bs = np.array([b for b in t.candidates(a) if kids[t.vocab[b]] not in before])
        hit = np.array([after.get(kids[t.vocab[b]], 0) >= 2 for b in bs]); F = t.features(a, bs)
        sc = {**m.simple_scores(F), "learned": mods["learned"].predict_proba(F)[:, 1]}
        g1.append({"anchor": t.names[a], "economics_share": float(t.fshare[a]), "candidates": len(bs), "random": float(hit.mean()), "top10": {n: m.top10(v, hit, rng) for n, v in sc.items()}})
        examples += [[t.names[a], t.names[bs[i]], bool(hit[i])] for i in np.argsort(-sc["learned"], kind="stable")[:10]]
    mean1 = {n: float(np.mean([g["top10"][n] for g in g1])) for n in g1[0]["top10"]}
    wr = [r for r in rows if r["win"]]
    out = {"gate1": {"mean_top10": mean1, "random": float(np.mean([g["random"] for g in g1])), "median_candidates": float(np.median([g["candidates"] for g in g1])), "vs": {}},
           "gate2": {"mean_win": {n: float(np.mean([r["win"][n] for r in wr])) for n in wr[0]["win"]}, "vs": {}}, "within_fields": means(rows)}
    for b in m.SIMPLE:
        c1 = m.boot([g["top10"]["learned"] - g["top10"][b] for g in g1], SEED); c2 = m.boot([r["win"]["learned"] - r["win"][b] for r in wr], SEED)
        c1["pass"] = c1["ci95"][0] > 0 and mean1["learned"] >= 1.2 * mean1[b]; c2["pass"] = c2["ci95"][0] > 0
        out["gate1"]["vs"][b], out["gate2"]["vs"][b] = c1, c2
    for nm, f in (("economics", lambda g: g["economics_share"] >= .5), ("transport", lambda g: g["economics_share"] < .5)):
        gs = [g for g in g1 if f(g)]; out["gate1"][nm] = {"anchors": len(gs), **({n: float(np.mean([g["top10"][n] for g in gs])) for n in mean1} if gs else {})}
    for g in ("gate1", "gate2"):
        out[g]["pass"] = all(v["pass"] for v in out[g]["vs"].values())
    out["PASS"] = out["gate1"]["pass"] and out["gate2"]["pass"]; out["per_anchor_gate1"] = g1
    (H / "results.json").write_text(json.dumps(out, indent=1)); (H / "top_picks.json").write_text(json.dumps(examples, indent=0))
    print(json.dumps({k: v for k, v in out.items() if k != "per_anchor_gate1"}, indent=1))


def gate2():
    """Gate 2 of the registered test on its own (it needs no worldwide data). Runs once."""
    if (H / "results_gate2.json").exists():
        sys.exit("gate 2 has already been run once")
    fz = json.loads((H / "frozen.json").read_text())
    assert hashlib.sha256((RAW / "final.joblib").read_bytes()).hexdigest() == fz["model_sha256"]
    X, yr, fl, names, kids = load(2019); t = m.Snapshot(X, yr, fl, names, 2014); assert len(t.vocab) == fz["vocab_2014"]
    idx = {kids[v]: i for i, v in enumerate(t.vocab)}
    rows = evaluate(t, future(X, yr, t, 2015, 2019), [idx[k] for k in fz["test_anchors"]], {"learned": joblib.load(RAW / "final.joblib")})
    wr = [r for r in rows if r["win"]]; out = {"within_fields": means(rows), "vs": {}, "top10_within_fields_vs": {}}
    for b in m.SIMPLE:
        c = m.boot([r["win"]["learned"] - r["win"][b] for r in wr], SEED); c["pass"] = c["ci95"][0] > 0; out["vs"][b] = c
        out["top10_within_fields_vs"][b] = m.boot([r["top10"]["learned"] - r["top10"][b] for r in rows], SEED)
    out["pass"] = all(v["pass"] for v in out["vs"].values())
    (H / "results_gate2.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"gate2": gate2, "dev": dev, "freeze": freeze, "world": world, "test": test}[sys.argv[1]]()
