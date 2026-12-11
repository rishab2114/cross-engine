"""Hidden-endpoint factorial of candidate-scoring rules (Phase 2 diagnostic, 10 Dec 2026).

Development only, CPU only, $0, no LLM. Uses the Amendment 5 *selection* units (holdout v2 is never read)
and the frozen pre-2020 engine. Not a benchmark outcome.

Task: for each adjudicated positive pair (a, b), hide b. Rank the true b among N seeded alternative partners
b' of a, using each scoring rule computed only from the pre-2020 corpus. Post-2019 pairs (no co-mention
before 2020, so the pool is novel partners of a, as G would see it) are the main test; pre-2020 pairs
(pool = any partner) are reported separately.

Scoring rules (all G/P components, separated):
  cosine          positive concept-centroid cosine (relatedness)
  dissimilarity   1 - cosine (the direct feature G and P currently reward)
  path            G's 2/3-hop path score
  path_x_dissim   path * dissimilarity (G's ranking without question relevance)
  fusion          mean of within-pool midrank percentiles of cosine and path
  popularity      df(b') (B-like)
  random          seeded random
Metrics: recall@10, recall@50, MRR, median rank; bootstrap 95% CIs over pairs, and paired difference vs cosine.

Usage: PYTHONPATH=src python experiments/phase2/factorial/factorial.py
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from discovery.engine import Engine  # noqa: E402

SEED = 20261210
N_POOL = 500
BOOT = 2000
OUT = Path(__file__).resolve().parent / "results.json"
RULES = ["cosine", "dissimilarity", "path", "path_x_dissim", "fusion", "popularity", "random"]


def midrank_pct(x):
    order = np.argsort(np.argsort(x, kind="mergesort"), kind="mergesort").astype(float)
    # average ties
    vals, inv = np.unique(x, return_inverse=True)
    out = np.zeros(len(x))
    for k in range(len(vals)):
        idx = np.where(inv == k)[0]
        out[idx] = order[idx].mean()
    return out / max(len(x) - 1, 1)


def rank_of_true(scores):
    """Rank (1 = best) of index 0 in scores; ties broken pessimistically-optimistically by averaging."""
    s0 = scores[0]
    better = np.sum(scores[1:] > s0)
    ties = np.sum(scores[1:] == s0)
    return 1 + better + ties / 2.0


def score_pool(e, a, pool, rng):
    g = e.graph
    ca = e.C[e.cidx[a]]
    cos = np.array([float(ca @ e.C[e.cidx[b]]) for b in pool])
    path = np.array([g.path_score(a, b)[0] for b in pool])
    pop = np.array([g.df[b] for b in pool], dtype=float)
    s = {"cosine": cos, "dissimilarity": 1 - cos, "path": path, "path_x_dissim": path * (1 - cos),
         "fusion": (midrank_pct(cos) + midrank_pct(path)) / 2, "popularity": pop,
         "random": np.array([rng.random() for _ in pool])}
    return {k: rank_of_true(v) for k, v in s.items()}


def summarise(ranks, rng):
    out = {}
    n = len(ranks["cosine"])
    for r in RULES:
        x = np.array(ranks[r])
        m = {"recall@10": float(np.mean(x <= 10)), "recall@50": float(np.mean(x <= 50)),
             "mrr": float(np.mean(1 / x)), "median_rank": float(np.median(x))}
        boots = []
        for _ in range(BOOT):
            idx = [rng.randrange(n) for _ in range(n)]
            boots.append(np.mean(1 / x[idx]))
        m["mrr_ci95"] = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]
        if r != "cosine":
            c = np.array(ranks["cosine"])
            d = []
            for _ in range(BOOT):
                idx = [rng.randrange(n) for _ in range(n)]
                d.append(np.mean(1 / x[idx]) - np.mean(1 / c[idx]))
            m["mrr_minus_cosine_ci95"] = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
        out[r] = m
    return out


def main():
    e = Engine.load()
    g = e.graph
    vocab = sorted(g.vocab)
    units = json.loads((ROOT / "data" / "units_v2_selection.json").read_text())["positives"]
    rng = random.Random(SEED)
    res = {"seed": SEED, "n_pool": N_POOL, "units_file": "data/units_v2_selection.json", "windows": {}}
    for w in ("post2019", "pre2020"):
        ranks = {r: [] for r in RULES}
        rows = []
        for u in units:
            if u["window"] != w:
                continue
            a, b = u["a"].lower(), u["b"].lower()
            if a not in g.vocab or b not in g.vocab or a == b:
                continue
            pool = [b]
            seen = {a, b}
            while len(pool) < N_POOL + 1:
                c = rng.choice(vocab)
                if c in seen:
                    continue
                if w == "post2019" and not g.is_novel_pair(a, c):
                    continue
                seen.add(c)
                pool.append(c)
            rk = score_pool(e, a, pool, rng)
            for r in RULES:
                ranks[r].append(rk[r])
            rows.append({"a": a, "b": b, **{f"rank_{r}": rk[r] for r in RULES}})
        res["windows"][w] = {"n": len(rows), "metrics": summarise(ranks, rng), "rows": rows}
        print(w, len(rows), json.dumps({r: {k: round(v, 3) if isinstance(v, float) else v
                                            for k, v in m.items() if k != "mrr_ci95"}
                                        for r, m in res["windows"][w]["metrics"].items()}, indent=0), flush=True)
    OUT.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
