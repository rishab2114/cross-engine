"""Depth vs corpus-size ablation of G's shortlists (Phase 2 diagnostic; Biomed handoff, 1 Dec 2026).

Development only. CPU only, $0, no LLM. It does not touch frozen main-run jobs: candidates are recomputed in
memory, and the baseline is checked against the frozen sidecar candidates.

Question: on the 40 main-run questions, do G's shortlists move when search depth changes (same corpus), and
when the corpus changes (same depth)? P (no paths) is the corpus-size reference: if G and P move together
with corpus size, the change comes from vocabulary and relevance, not from paths.

Usage: PYTHONPATH=src python experiments/phase2/ablation/ablation.py
"""
from __future__ import annotations

import copy
import functools
import json
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from discovery import corpus as corpus_mod, llm, study  # noqa: E402
from discovery.engine import Engine  # noqa: E402
from discovery.methods import candidates as cand  # noqa: E402

SEED = 20261202
FRACTIONS = (0.25, 0.5)
OUT = Path(__file__).resolve().parent / "results.json"


def two_hop_only(g, a, b, max_mid=50):
    paths = [(g.edge_weight(a, m) * g.edge_weight(m, b), (a, m, b)) for m in sorted(set(g.adj[a]) & set(g.adj[b]))]
    paths.sort(key=lambda t: (-t[0], t[1]))
    return sum(s for s, _ in paths), [p for _, p in paths[:3]]


def shortlist(e, method, q):
    fn = cand.graph_paths if method == "G" else cand.pairwise
    out = fn(e, q["text"])
    return [(c["a"], c["b"]) for c in out], [i for c in out for i in c["evidence_ids"]]


def jac(x, y):
    x, y = set(x), set(y)
    return len(x & y) / len(x | y) if x | y else 1.0


def compare(base, var):
    pj = [jac(base[k][0], var[k][0]) for k in base]
    ej = [jac(base[k][1], var[k][1]) for k in base]
    same = sum(base[k][0] == var[k][0] for k in base)
    return {"mean_pair_jaccard": statistics.mean(pj), "min_pair_jaccard": min(pj),
            "mean_evidence_jaccard": statistics.mean(ej), "identical_ordered_shortlists": same, "n": len(base)}


def run(e, qs, method, patch=None):
    g = e.graph
    orig = g.path_score
    if patch:
        g.path_score = functools.partial(patch, g) if patch is two_hop_only else patch
    try:
        return {q["qid"]: shortlist(e, method, q) for q in qs}
    finally:
        g.path_score = orig


def main():
    t0 = time.time()
    qs = study.questions("main")
    e = Engine.load()
    res = {"seed": SEED, "n_questions": len(qs), "depth": {}, "corpus": {}}

    base = {m: run(e, qs, m) for m in ("G", "P")}
    frozen_ok = {m: sum(set(base[m][q["qid"]][0]) == {(c["a"], c["b"]) for c in llm.read_meta("gen", f"{q['qid']}__{m}")["candidates"]}
                        for q in qs) for m in ("G", "P")}
    res["baseline_matches_frozen_pair_sets"] = frozen_ok
    print("baseline done", frozen_ok, round(time.time() - t0), flush=True)

    g = e.graph
    for name, patch in (("max_mid_25", functools.partial(type(g).path_score, g, max_mid=25)),
                        ("max_mid_100", functools.partial(type(g).path_score, g, max_mid=100)),
                        ("two_hop_only", two_hop_only)):
        res["depth"][name] = compare(base["G"], run(e, qs, "G", patch))
        print(name, res["depth"][name], round(time.time() - t0), flush=True)

    docs = corpus_mod.load()
    for frac in FRACTIONS:
        rng = random.Random(SEED)
        sub = copy.deepcopy(rng.sample(docs, int(len(docs) * frac)))
        es = Engine(sub)
        res["corpus"][f"frac_{frac}"] = {"n_docs": len(sub), "vocab": len(es.graph.vocab)}
        for m in ("G", "P"):
            res["corpus"][f"frac_{frac}"][m] = compare(base[m], run(es, qs, m))
        print(frac, res["corpus"][f"frac_{frac}"], round(time.time() - t0), flush=True)
        del es
    res["seconds"] = round(time.time() - t0)
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
