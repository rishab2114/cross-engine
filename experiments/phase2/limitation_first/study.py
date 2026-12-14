"""Order sensitivity of mean features. Only development data are read."""

import json
import sys
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from itertools import combinations, pairwise
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

from preflight import Proposal, advise

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "transfer_validation"))
from transfer import features, tokens

TARGET = "Kenter & de Rijke (2015), section 6, DOI 10.1145/2806416.2806475"
WHY = "Distinguish meaning changes under word reordering while tolerating benign reordering."
METHODS = {
    "static": (
        "Change only context-independent word vectors.",
        "A mean is a function of the multiset alone.",
    ),
    "additive": (
        "Add a position vector to each word before averaging.",
        "The sum separates into two independent sums.",
    ),
    "binding": ("Compare sets of (token, absolute position) pairs.", ""),
    "bigram": ("Compare sets of directed neighboring tokens.", ""),
    "ordered": ("Compare directed precedence pairs, ignoring absolute position.", ""),
}


def card(name):
    mechanism, reason = METHODS[name]
    return Proposal(
        name,
        WHY,
        TARGET,
        mechanism,
        "Higher similarity for labeled paraphrases under fixed token counts.",
        "Defer if invariant or if no incremental separation over the cheap reference.",
        "bigram" if name != "bigram" else "constant",
        reason,
    )


def collisions(rows):
    return [(a, b, y) for a, b, y in rows if a != b and Counter(a) == Counter(b)]


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else 1.0


def scores(a, b):
    return {
        "static": 1.0,
        "additive": 1.0,
        "binding": jaccard(set(enumerate(a)), set(enumerate(b))),
        "bigram": jaccard(set(pairwise(a)), set(pairwise(b))),
        "ordered": jaccard(set(combinations(a, 2)), set(combinations(b, 2))),
    }


def auc(y, x):
    n = y.sum()
    if n == 0 or n == len(y):
        return None
    return (rankdata(x)[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n))


def compare(y, x, ref):
    if not 0 < sum(y) < len(y):
        return None
    # Stratified paired resampling, identical sampled rows for both approaches.
    rng = np.random.default_rng(14)
    groups = [np.flatnonzero(y == i) for i in (0, 1)]
    diffs = []
    for _ in range(1000):
        idx = np.concatenate([rng.choice(g, len(g)) for g in groups])
        diffs.append(auc(y[idx], x[idx]) - auc(y[idx], ref[idx]))
    return np.quantile(diffs, [0.025, 0.975]).tolist()


def evaluate(rows):
    subset = collisions(rows)
    y = np.array([v for _, _, v in subset], int)
    observed = [scores(a, b) for a, b, _ in subset]
    out = {
        "total": len(rows),
        "exposed": len(subset),
        "positive": int(y.sum()),
        "constant_accuracy": max(y.mean(), 1 - y.mean()) if len(y) else None,
        "arms": {},
    }
    for name in METHODS:
        p = card(name)
        x = np.array([r[name] for r in observed])
        ref = np.array([r.get(p.baseline, 1.0) for r in observed])
        delta = compare(y, x, ref)
        changed = int((x != 1).sum())
        out["arms"][name] = {
            "changed": changed,
            "auc": auc(y, x),
            "delta_95": delta,
            "advice": advise(
                p,
                exposed=len(y),
                positive=int(y.sum()),
                changed=changed,
                delta_interval=delta,
            ),
        }
    return out


def sanity():
    # Exercise the previous implementation independently of the analytical shortcut.
    rng = np.random.default_rng(14)
    a = ["alex", "called", "sam"]
    b = ["sam", "called", "alex"]
    errors = []
    for _ in range(100):
        lookup = {w: rng.normal(size=50) for w in a}
        errors.append(float(np.max(abs(features([(a, b)], lookup) - [1, 0]))))
        pos = rng.normal(size=(3, 50))
        errors.append(
            float(
                np.max(
                    abs(
                        np.mean([lookup[w] for w in a] + pos, axis=0)
                        - np.mean([lookup[w] for w in b] + pos, axis=0)
                    )
                )
            )
        )
    return max(errors)


def run(train, paws):
    import duckdb

    mrpc = [
        line.split("\t")
        for line in train.read_text(encoding="utf-8-sig").splitlines()[1:]
    ]
    wiki = duckdb.read_parquet(str(paws)).select("sentence1,sentence2,label").fetchall()
    return {
        "inputs": {p.name: sha256(p.read_bytes()).hexdigest() for p in (train, paws)},
        "cards": [asdict(card(k)) for k in METHODS],
        "max_roundoff": sanity(),
        "mrpc_train": evaluate(
            [(tokens(a), tokens(b), int(y)) for y, _, _, a, b in mrpc]
        ),
        "paws_validation": evaluate(
            [(tokens(a), tokens(b), int(y)) for a, b, y in wiki]
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), indent=2))
