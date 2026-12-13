"""Section 3.2.1 only. No fitted classifier or result on paraphrase labels."""

import json
import sys
from pathlib import Path

import numpy as np

from methods import ROOT, digest


def distance_features(space, left, right):
    """No cross-space dot products. Require coverage instead of filling missing words."""

    def mean(words):
        if not words or any(w not in space for w in words):
            raise ValueError("missing vocabulary")
        x = np.stack([space[w] for w in words])
        if x.ndim != 2 or not np.isfinite(x).all():
            raise ValueError("invalid input")
        return x.mean(axis=0)

    a, b = mean(left), mean(right)
    if a.shape != b.shape:
        raise ValueError("inconsistent width within one space")
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if not denom:
        raise ValueError("undefined cosine")
    return [float(a @ b / denom), float(np.linalg.norm(a - b))]


def run(path):
    evidence = json.loads((ROOT / "evidence.json").read_text())
    target = evidence["kenter"]["methods"]["evidence"]
    for key in ("mean_terms", "cosine", "euclidean"):
        if not any(s["section"].startswith("3.2 ") for s in target[key]):
            raise ValueError("feature evidence missing")
    if (
        "glove_use" not in target
        or "word_output" not in evidence["glove"]["methods"]["evidence"]
    ):
        raise ValueError("control missing")
    space = {}
    for line in path.read_text().splitlines():
        word, *values = line.split()
        if word in space:
            raise ValueError("duplicate key")
        space[word] = np.array(values, dtype=float)
    left = ["one", "year", "after"]
    out = {}
    for text in (
        "one year after",
        "two people said",
        "after one year",
        "one unseen_token",
    ):
        try:
            out[text] = distance_features(space, left, text.split())
        except ValueError as e:
            out[text] = str(e)
    return {
        "fixture": digest(path.read_bytes()),
        "keys": len(space),
        "width": len(space["one"]),
        "left": left,
        "columns": ["cosine", "euclidean"],
        "tests": out,
    }


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
