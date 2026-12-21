"""Cross-work retrieval on fixed SciREX document tuples, no test labels in rankings."""

import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from assembly import ROLES, assemble, rank, save, sha, swap


def sim(x, y):
    a, b = [set(re.findall("[a-z0-9]+", z.lower())) for z in (x, y)]
    return len(a & b) / max(1, len(a | b))


def mmr(order, k=5):
    chosen = []
    pool = order.copy()
    while pool and len(chosen) < k:
        pick = max(
            pool,
            key=lambda x: (
                0.7 / (1 + order.index(x))
                - 0.3 * max([sim(x, y) for y in chosen] + [0])
            ),
        )
        chosen.append(pick)
        pool.remove(pick)
    return chosen


def options(query, train):
    arms = rank(query, train)
    score = defaultdict(float)
    for name in ("shared_roles", "metric_only", "material_only"):
        for i, m in enumerate(arms[name], 1):
            score[m] += 1 / (60 + i)
    arms["rrf"] = sorted(score, key=lambda x: (-score[x], x))
    arms["mmr"] = mmr(arms["shared_roles"])
    return {k: v[:5] for k, v in arms.items()}


def measure(path, out):
    import json

    gold = {}
    evidence = {}
    for d in map(json.loads, path.open()):
        w = d["doc_id"]
        if w in gold:
            raise ValueError("duplicate")
        gold[w] = {tuple(r[k] for k in ROLES) for r in d["n_ary_relations"]}
        names = defaultdict(set)
        for key, spans in d["coref"].items():
            for s in spans:
                names[tuple(s)].add(key)
        m = [(a, b, t, z) for a, b, t in d["ner"] for z in names[a, b]]
        evidence[w] = set(assemble(w, m, [(0, len(d["words"]))]))
    gold, evidence = swap(gold), swap(evidence)
    obs = defaultdict(list)
    portfolios = defaultdict(set)
    for w in sorted(gold):
        train = {k: v for k, v in evidence.items() if k != w}
        counts = defaultdict(int)
        for q in sorted({r[1:] for r in gold[w]}):
            y = {r[0] for r in gold[w] if r[1:] == q}
            for arm, p in options(q, train).items():
                counts[arm] += len(y & set(p))
                portfolios[arm].update(p)
        for arm, n in counts.items():
            obs[arm].append([n, len(gold[w])])
    draws = np.random.default_rng(73).integers(
        len(obs["shared_roles"]), size=(2000, len(obs["shared_roles"]))
    )
    stats = {}
    boot = {}
    for arm, rows in obs.items():
        x = np.array(rows)
        a, b = x[draws].sum(1).T
        boot[arm] = a / b
        n, g = x.sum(0).tolist()
        stats[arm] = dict(hit=n, gold=g, recall=n / g, unique=len(portfolios[arm]))
    for arm in stats:
        stats[arm]["vs_shared_roles95"] = np.quantile(
            boot[arm] - boot["shared_roles"], [0.025, 0.975]
        ).tolist()
    save(out, dict(hash=sha(path), works=len(gold), results=stats))


if __name__ == "__main__":
    measure(*map(Path, sys.argv[1:]))
