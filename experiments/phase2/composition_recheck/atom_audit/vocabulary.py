"""Candidate recurring operations, without collapsing distinct source meanings."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import adjusted_rand_score

from clustering import _cluster_hdbscan, _reduce_umap

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "m1_snapshot/phase2/facets")
)
from dense import Encoder

sys.path.pop(0)


def phrase(r):
    words = [
        r["subject"]["text"],
        r["predicate"]["text"],
        (r["preposition"] or {}).get("text", ""),
        r["complement"]["text"],
    ]
    return " ".join(r["negation_cues"] + r["modal_cues"] + words).strip()


def run(src, model, tok, out):
    rows = sorted(json.loads(src.read_text()), key=lambda x: x["uid"])
    enc = Encoder(model, tok)
    vectors = enc.encode([phrase(r) for r in rows])
    low = _reduce_umap(vectors, 15, 8)
    labels = _cluster_hdbscan(low, 5, 3)
    check = _cluster_hdbscan(low, 8, 4)
    groups = []
    for label in sorted(set(labels) - {-1}):
        pos = np.flatnonzero(labels == label)
        v = vectors[pos]
        medoid = pos[(v @ v.mean(0)).argmax()]
        members = [rows[i]["uid"] for i in pos]
        groups.append(
            dict(
                id=hashlib.sha256("".join(members).encode()).hexdigest(),
                members=members,
                representative=rows[medoid]["uid"],
                works=len(set(rows[i]["work"] for i in pos)),
                roles=sorted(set(rows[i]["proposed_role"] for i in pos)),
            )
        )
    info = dict(
        encoder=enc.hashes,
        groups=len(groups),
        multi_work=sum(r["works"] > 1 for r in groups),
        mixed_role=sum(len(r["roles"]) > 1 for r in groups),
        noise=int(sum(labels == -1)),
        alternate_noise=int(sum(check == -1)),
        adjusted_rand=adjusted_rand_score(labels, check),
    )
    print(info)
    with out.open("x") as f:
        json.dump(
            dict(
                info=info,
                groups=groups,
                noise=[r["uid"] for i, r in enumerate(rows) if labels[i] == -1],
            ),
            f,
            indent=2,
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
