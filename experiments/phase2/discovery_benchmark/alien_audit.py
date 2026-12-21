"""Separate independently aligned coherence from provisional availability fusion."""

import itertools
import json

import numpy as np

from temporal import root, train, triples


def run():
    checks = json.load(open("alignment.json"))
    assert checks["coherence"]["correlation"] > 0.9999
    a = np.load(root / "candidate_scores.npz")
    t = triples()
    lookup = {
        tuple(sorted(v["atoms"])): v
        for v in json.load(open(root / "targets_2025.json"))
    }
    seen = {p for v in train().values() for p in itertools.combinations(v, 3)}

    def z(x):
        return (x - x.mean()) / x.std()

    c = a["coherence"].astype(float) * checks["coherence_sign"]
    u = a["unavailability"].astype(float) * checks["unavailability_sign"]
    result = {}
    for name, s in [
        ("verified_coherence", c),
        ("provisional_fusion", 0.3 * z(c) + 0.7 * z(u)),
    ]:
        assert len(s) == len(t) and np.isfinite(s).all()
        rank = np.argsort(-s, kind="stable")
        result[name] = {}
        for mode in ["all", "unseen"]:
            selected = []
            for i in rank:
                v = tuple(map(int, t[i]))
                if mode == "all" or v not in seen:
                    selected.append(v)
                if len(selected) == 1000:
                    break
            curve = {}
            for k in [100, 1000]:
                matches = [lookup[v] for v in selected[:k] if v in lookup]
                curve[k] = dict(
                    hits=len(matches),
                    nonrecurring=sum(not x["recurring"] for x in matches),
                    strict=sum(x["strictly_novel"] for x in matches),
                    coverage=len(set(itertools.chain.from_iterable(selected[:k]))),
                )
            result[name][mode] = dict(curve=curve, first=selected[:10])
    return result


if __name__ == "__main__":
    with open("alien_results.json", "x") as f:
        json.dump(run(), f, indent=2)
