"""Reverse evidence tracing with a mismatched-pair control (Phase 2 diagnostic; Biomed handoff, 1 Dec 2026).

Development only. CPU only, $0. Reads the frozen pre-2020 engine and the *selection* units of Amendment 5
(`data/units_v2_selection.json`); the spent holdout v2 is never read. Not a benchmark outcome.

For each adjudicated positive control pair (a, b) whose concepts are both graph nodes:
  - direct co-mentions in the pre-2020 corpus;
  - strict 2-hop bridges m: some paper links a-m without b and a distinct paper links m-b without a;
  - G's path score;
  - post-2019 pairs (no co-mention by construction): percentile of path_score(a, b) among path_score(a, b')
    for 200 seeded novel partners b' of a (how high G's own signal would have put the realised pair);
  - pre-2020 pairs whose source paper is in the corpus: the same counts with that landmark paper removed.
Control: a seeded derangement of the b concepts within each window (mismatched pairs), scored identically.
Baselines (Biomed found popularity as strong as the graph): concept-centroid cosine similarity (what P uses) and
popularity (product of document frequencies), scored the same way. The graph signal matters only if it beats them.
Summary: share with >= 1 bridge, medians, AUC(positive vs mismatched) and partner percentiles for each signal.

Usage: PYTHONPATH=src python experiments/phase2/trace/trace.py
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from discovery.engine import Engine  # noqa: E402

SEED = 20261202
N_PARTNERS = 200
OUT = Path(__file__).resolve().parent / "results.json"


def edge_papers(g, a, b, drop=None):
    ps = g.edge_papers.get(g.key(a, b), [])
    return [p for p in ps if p != drop]


def bridges(g, a, b, drop=None):
    """Strict 2-hop bridges: a-m on a paper without b, m-b on a different paper without a."""
    out = []
    for m in sorted(set(g.adj[a]) & set(g.adj[b])):
        if m in (a, b):
            continue
        am = [p for p in edge_papers(g, a, m, drop) if b not in g.papers[p]["nodes"]]
        mb = [p for p in edge_papers(g, m, b, drop) if a not in g.papers[p]["nodes"]]
        if am and mb and (len(set(am) | set(mb)) >= 2):
            out.append(m)
    return out


def cosine(e, a, b):
    return float(e.C[e.cidx[a]] @ e.C[e.cidx[b]])


def popularity(g, a, b):
    return g.df[a] * g.df[b]


def pctl(x, others):
    return sum(o < x for o in others) / len(others) + 0.5 * sum(o == x for o in others) / len(others)


def partner_percentiles(e, a, b, rng):
    """Percentile of the realised pair among N novel partners of a, for path score, cosine and popularity."""
    g = e.graph
    vocab = sorted(g.vocab)
    partners, tries = [], 0
    while len(partners) < N_PARTNERS and tries < 50 * N_PARTNERS:
        tries += 1
        c = rng.choice(vocab)
        if c not in (a, b) and g.is_novel_pair(a, c):
            partners.append(c)
    return {"path_pctl": pctl(g.path_score(a, b)[0], [g.path_score(a, c)[0] for c in partners]),
            "cosine_pctl": pctl(cosine(e, a, b), [cosine(e, a, c) for c in partners]),
            "popularity_pctl": pctl(popularity(g, a, b), [popularity(g, a, c) for c in partners])}


def auc(pos, neg):
    if not pos or not neg:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def score(e, a, b, window, landmark, rng):
    g = e.graph
    r = {"a": a, "b": b, "window": window, "direct": g.cooccur(a, b),
         "cosine": cosine(e, a, b), "popularity": popularity(g, a, b)}
    br = bridges(g, a, b)
    r["bridges"], r["bridge_examples"] = len(br), br[:5]
    r["path_score"] = g.path_score(a, b)[0]
    if window == "post2019":
        r.update(partner_percentiles(e, a, b, rng))
    if landmark and landmark in g.papers:
        r["landmark_in_corpus"] = True
        r["direct_wo_landmark"] = len(edge_papers(g, a, b, drop=landmark))
        r["bridges_wo_landmark"] = len(bridges(g, a, b, drop=landmark))
    return r


def summarise(rows):
    if not rows:
        return {"n": 0}
    s = {"n": len(rows), "share_with_bridge": sum(r["bridges"] > 0 for r in rows) / len(rows),
         "median_bridges": statistics.median(r["bridges"] for r in rows),
         "median_path_score": statistics.median(r["path_score"] for r in rows)}
    for k in ("path_pctl", "cosine_pctl", "popularity_pctl"):
        if any(k in r for r in rows):
            s["median_" + k] = statistics.median(r[k] for r in rows if k in r)
    lm = [r for r in rows if r.get("landmark_in_corpus")]
    if lm:
        s["landmark_n"] = len(lm)
        s["share_direct_wo_landmark"] = sum(r["direct_wo_landmark"] > 0 for r in lm) / len(lm)
        s["share_bridge_wo_landmark"] = sum(r["bridges_wo_landmark"] > 0 for r in lm) / len(lm)
    return s


def main():
    e = Engine.load()
    g = e.graph
    units = json.loads((ROOT / "data" / "units_v2_selection.json").read_text())["positives"]
    rng = random.Random(SEED)
    cover = {"positives": len(units), "both_in_graph": 0}
    pos, neg = {"pre2020": [], "post2019": []}, {"pre2020": [], "post2019": []}
    by_w = {"pre2020": [], "post2019": []}
    for u in units:
        a, b = u["a"].lower(), u["b"].lower()
        if a in g.vocab and b in g.vocab and a != b:
            cover["both_in_graph"] += 1
            by_w[u["window"]].append((a, b, u["paper"]["id"]))
    for w, items in by_w.items():
        for a, b, pid in items:
            pos[w].append(score(e, a, b, w, pid if w == "pre2020" else None, rng))
        # mismatched control: derangement of b within the window, skipping accidental real pairs
        bs = [b for _, b, _ in items]
        real = {(a, b) for a, b, _ in items}
        for _ in range(100):
            perm = bs[:]
            rng.shuffle(perm)
            if all(perm[i] != bs[i] for i in range(len(bs))):
                break
        for (a, _, _), b2 in zip(items, perm):
            if a == b2 or (a, b2) in real:
                continue
            if w == "post2019" and not g.is_novel_pair(a, b2):
                continue  # keep the control comparable: post-2019 positives are novel pairs by construction
            neg[w].append(score(e, a, b2, w, None, rng))
    res = {"seed": SEED, "units_file": "data/units_v2_selection.json", "coverage": cover, "windows": {}}
    for w in by_w:
        res["windows"][w] = {
            "positives": summarise(pos[w]), "mismatched": summarise(neg[w]),
            "auc_bridges": auc([r["bridges"] for r in pos[w]], [r["bridges"] for r in neg[w]]),
            "auc_path_score": auc([r["path_score"] for r in pos[w]], [r["path_score"] for r in neg[w]]),
            "auc_cosine": auc([r["cosine"] for r in pos[w]], [r["cosine"] for r in neg[w]]),
            "auc_popularity": auc([r["popularity"] for r in pos[w]], [r["popularity"] for r in neg[w]]),
        }
    res["rows"] = {"positives": pos, "mismatched": neg}
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
