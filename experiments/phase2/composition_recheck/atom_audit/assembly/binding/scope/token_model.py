"""Independent type-specific CRFs with contextual vectors, allowing cross-type overlap."""

import sys
from pathlib import Path

import numpy as np
import pycrfsuite
from learner import feats
from qualify import spans

from phrases import corpus


def tokens(row, x):
    for sparse, dense in zip(feats(row), x, strict=True):
        z = 4 * dense / max(1e-8, np.linalg.norm(dense))
        yield {
            **dict.fromkeys(sparse, 1.0),
            **{f"cnn{i}": float(w) for i, w in enumerate(z)},
        }


def fit(data, out):
    out.mkdir()
    fs = [list(tokens(r, x)) for d, r, x in data]
    for t in ("qualifier", "factor", "association"):
        model = pycrfsuite.Trainer(verbose=False)
        for f, (d, r, x) in zip(fs, data):
            y = ["O"] * len(f)
            for k, a, b in spans(d):
                if t == k:
                    y[a:b] = ["B"] + ["I"] * (b - a - 1)
            model.append(f, y)
        model.set_params(
            {
                "c1": 0.05,
                "c2": 0.2,
                "max_iterations": 90,
                "feature.possible_transitions": True,
            }
        )
        model.train(str(out / (t + ".crf")))
        print(t, flush=True)


def decode(models, row, v):
    f = list(tokens(row, v))
    result = set()
    for t, m in models.items():
        start = None
        for i, y in enumerate(m.tag(f) + ["O"]):
            if start is not None and y != "I":
                result.add((t, start, i))
                start = None
            if start is None and y != "O":
                start = i
    return result


if __name__ == "__main__":
    fit(list(corpus(Path(sys.argv[1]), Path(sys.argv[2]))), Path(sys.argv[3]))
