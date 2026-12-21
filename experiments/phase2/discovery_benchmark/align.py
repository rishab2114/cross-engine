"""Check candidate ordering and orientation without opening target labels."""

import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import torch
from generation.sample import score_sets_coherence
from generation.scoring import load_availability_model, load_model, score_sets_alien


def verify():
    meta = json.load(open("models.json"))["files"]
    for k, v in meta.items():
        if k.startswith("temporal") and k.endswith((".pt", "mapping.json")):
            assert hashlib.sha256(Path(k).read_bytes()).hexdigest() == v["sha256"]
    arrays = np.load("data/temporal/candidate_scores.npz")
    n = len(arrays["coherence"])
    ix = np.linspace(0, n - 1, 21, dtype=int)
    probe = set(ix)
    triples = [
        x for i, x in enumerate(itertools.combinations(range(191), 3)) if i in probe
    ]
    assert len(triples) == len(ix)
    model, mapping = load_model("temporal_coherence_model")
    coh = score_sets_coherence(triples, model, mapping, "cpu", 64)
    av, m = load_availability_model("temporal_availability_model")
    bank = torch.load(
        "temporal_availability_model/author_embeddings.pt",
        map_location="cpu",
        weights_only=True,
    )
    un = score_sets_alien(triples, av, m, bank, device="cpu", batch_size=64)
    result = {"verified": True, "indices": ix.tolist()}
    for key, v in [("coherence", coh), ("unavailability", un)]:
        actual = arrays[key][ix]
        corr = float(np.corrcoef(actual, v)[0, 1])
        sign = 1 if corr > 0 else -1
        result[key + "_sign"] = sign
        result[key] = dict(
            correlation=corr, recomputed=v.tolist(), stored=actual.tolist()
        )
        result["verified"] &= abs(corr) > 0.9999
    return result


if __name__ == "__main__":
    result = verify()
    with open("alignment.json", "x") as f:
        json.dump(result, f, indent=2)
    print(
        result["verified"],
        result["coherence"]["correlation"],
        result["unavailability"]["correlation"],
    )
