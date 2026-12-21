import hashlib
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np
from graph import ConceptGraph
from sklearn.decomposition import TruncatedSVD

root = Path("data/temporal")


def triples():
    return np.fromiter(
        itertools.combinations(range(191), 3), dtype=np.dtype((np.int16, 3))
    )


def train():
    directory = root / "coherence_2024"
    mapping = json.loads((directory / "token_mapping.json").read_text())[
        "cluster_to_token_id"
    ]
    decode = {v: int(k) for k, v in mapping.items()}
    papers = {}
    for part in ["train", "val"]:
        for line in (directory / f"coherence_{part}.jsonl").open():
            d = json.loads(line)
            ids = sorted({decode[i] for i in d["input_ids"][1:-1]})
            if papers.setdefault(d["paper_id"], ids) != ids:
                raise ValueError("permutation drift")
    return papers


def build():
    start = time.monotonic()
    papers = train()
    docs = [
        dict(id=k, field="unknown", year=2024, concepts=[f"c{i:03}" for i in v])
        for k, v in papers.items()
    ]
    graph = ConceptGraph(docs, min_doc_freq=1, max_doc_share=1)
    labels = [f"c{i:03}" for i in range(191)]
    assert len(graph.vocab) == len(labels)
    hist = np.zeros((191, 191))
    paths = hist.copy()
    for i, j in itertools.combinations(range(191), 2):
        hist[i, j] = hist[j, i] = graph.cooccur(labels[i], labels[j])
        paths[i, j] = paths[j, i] = graph.path_score(labels[i], labels[j])[0]
    svd = TruncatedSVD(8, random_state=13)
    latent = svd.fit_transform(hist) @ svd.components_
    latent = (latent + latent.T) / 2
    t = triples()
    a, b, c = t.T

    def agg(mat):
        return (mat[a, b] + mat[b, c] + mat[a, c]) / 3

    freq = np.array([graph.df[k] for k in labels])
    np.savez(
        "computed.npz",
        graph=agg(paths),
        svd=agg(latent),
        frequency=np.log(freq[t]).sum(1),
        random=np.random.default_rng(73).random(len(t)),
    )
    print(len(papers), len(t), time.monotonic() - start, flush=True)


def evaluate():
    t = triples()
    scores = dict(np.load("computed.npz"))
    official = np.load(root / "candidate_scores.npz")
    check = json.load(open("alignment.json"))
    if check["verified"]:

        def z(x):
            return (x - x.mean()) / x.std()

        scores["alien_coherence"] = (
            official["coherence"].astype(float) * check["coherence_sign"]
        )
        scores["alien_fusion"] = 0.3 * z(scores["alien_coherence"]) + 0.7 * z(
            official["unavailability"].astype(float) * check["unavailability_sign"]
        )

    def order(x):
        return np.argsort(-x, kind="stable")

    def rr(x):
        return 1 / (61 + np.argsort(order(x)))

    scores["fusion"] = rr(scores["graph"]) + rr(scores["svd"])
    papers = train()
    seen = {s for p in papers.values() for s in itertools.combinations(p, 3)}

    # Use integer encoding to avoid a million Python objects.
    def code(v):
        return (int(v[0]) * 191 + int(v[1])) * 191 + int(v[2])

    ids = (t[:, 0].astype(int) * 191 + t[:, 1]) * 191 + t[:, 2]
    novel = ~np.isin(ids, [code(s) for s in seen])
    ranks = {k: order(s) for k, s in scores.items()}
    target = json.load(open(root / "targets_2025.json"))
    labels = {code(sorted(x["atoms"])): x for x in target}
    assert len(labels) == len(target)
    out = dict(
        papers=len(papers),
        historical=len(seen),
        targets=len(labels),
        nonrecurring=sum(not x["recurring"] for x in target),
        strict=sum(x["strictly_novel"] for x in target),
        historical_disagreements=sum(
            bool(x["recurring"]) != (tuple(sorted(x["atoms"])) in seen) for x in target
        ),
        paper_overlap=len(set(papers) & {p for x in target for p in x["papers"]}),
        arms={},
    )
    for k, r in ranks.items():
        out["arms"][k] = {}
        for mode, idx in [("all", r), ("unseen", r[novel[r]])]:
            curve = {}
            for n in [100, 1000]:
                matches = [labels[j] for j in ids[idx[:n]] if j in labels]
                curve[n] = dict(
                    hits=len(matches),
                    nonrecurring=sum(not m["recurring"] for m in matches),
                    strict=sum(m["strictly_novel"] for m in matches),
                    coverage=len(np.unique(t[idx[:n]])),
                )
            out["arms"][k][mode] = dict(
                curve=curve,
                first=t[idx[:10]].tolist(),
                rank_hash=hashlib.sha256(t[idx[:1000]].tobytes()).hexdigest(),
            )
    with open("temporal_results.json", "x") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    {"build": build, "score": evaluate}[sys.argv[1]]()
