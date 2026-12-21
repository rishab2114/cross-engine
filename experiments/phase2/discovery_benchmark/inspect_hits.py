"""Post-score evidence audit. Does not feed rankings."""

import hashlib
import itertools
import json

import numpy as np

from temporal import root, train, triples


def run():
    papers = train()
    year = {
        a["paper_id"]: a.get("venue_year")
        for a in json.load(open(root / "clusters_2024.json"))["atom_assignments"]
    }
    years = {str(year.get(k)) for k in papers}
    assert all(int(y) <= 2024 for y in years)
    observed = {q for v in papers.values() for q in itertools.combinations(v, 3)}
    pairs = {q for v in papers.values() for q in itertools.combinations(v, 2)}
    y = {
        tuple(sorted(x["atoms"])): x
        for x in json.load(open(root / "targets_2025.json"))
    }
    results = json.load(open("temporal_results.json"))
    data = dict(np.load("computed.npz"))

    def rr(s):
        return 1 / (61 + np.argsort(np.argsort(-s, kind="stable")))

    data["fusion"] = rr(data["graph"]) + rr(data["svd"])
    t = triples()
    report = dict(years=sorted(years), arms={})
    for name, ranker in data.items():
        selected = []
        for i in np.argsort(-ranker, kind="stable"):
            key = tuple(map(int, t[i]))
            if key not in observed:
                selected.append(key)
            if len(selected) == 1000:
                break
        expected = results["arms"][name]["unseen"]
        assert (
            hashlib.sha256(np.asarray(selected, dtype=np.int16).tobytes()).hexdigest()
            == expected["rank_hash"]
        )
        hits = [
            dict(
                rank=i + 1,
                known_pairs=sum(p in pairs for p in itertools.combinations(k, 2)),
                **y[k],
            )
            for i, k in enumerate(selected)
            if k in y
        ]
        assert len(hits) == expected["curve"]["1000"]["hits"]
        report["arms"][name] = hits
    return report


if __name__ == "__main__":
    result = run()
    with open("matched.json", "x") as f:
        json.dump(result, f, indent=2)
