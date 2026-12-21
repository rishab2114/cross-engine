"""Boundary and interior features over frozen tok2vec states."""

import sys
from pathlib import Path

import numpy as np
from assembly import save, sha
from interfaces import load
from learner import extract, readers
from qualify import spans
from sklearn.linear_model import LogisticRegression


def corpus(path, cache):
    meta = load(cache / (path.stem + ".json"))
    vectors = cache / (path.stem + ".npy")
    if meta["source"] != sha(path) or meta["vectors"] != sha(vectors):
        raise ValueError("cache mismatch")
    data = load(path)
    x = np.load(vectors, allow_pickle=False)
    if len(x) != sum(len(d["tokens"]) for d in data):
        raise ValueError("length")
    offset = 0
    for d, row in zip(data, meta["rows"], strict=True):
        if d["tokens"] != [t[0] for t in row]:
            raise ValueError("tokens")
        yield d, row, x[offset : offset + len(row)]
        offset += len(row)


def proposals(v):
    n = len(v)
    i, j = np.triu_indices(n)
    keep = j - i < 24
    i = i[keep]
    j = j[keep] + 1
    z = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-8)
    pads = np.pad(z, ((1, 1), (0, 0)))
    prefix = pads.cumsum(axis=0)
    m = (prefix[j] - prefix[i]) / (j - i)[:, None]
    features = np.column_stack(
        [
            z[i],
            z[j - 1],
            pads[i],
            pads[j + 1],
            m,
            z[i] * z[j - 1],
            (j - i == 1),
            np.log(j - i),
            i == 0,
            j == n,
        ]
    )
    return [("qualifier", int(a), int(b)) for a, b in zip(i, j)], features


def train(data):
    xs = []
    ys = []
    rng = np.random.default_rng(73)
    for d, row, v in data:
        ref = {e for e in spans(d) if e[0] == "qualifier"}
        cand, f = proposals(v)
        y = np.array([p in ref for p in cand])
        keep = (
            np.array([any(x == a or y == b for _, x, y in ref) for _, a, b in cand])
            | (rng.random(len(y)) < 0.12)
            | y
        )
        xs.append(f[keep])
        ys.append(y[keep])
    return LogisticRegression(C=3, solver="liblinear", random_state=73).fit(
        np.vstack(xs), np.concatenate(ys)
    )


def predict(model, v):
    cand, f = proposals(v)
    scores = model.decision_function(f)
    return sorted(zip(cand, scores), key=lambda x: (-x[1], x[0]))


def select(ranking, threshold):
    # No global non-overlap suppression. Allow nested and partially shared spans.
    return {p for p, s in ranking if s >= threshold}


def calibrate(model, dev, base):
    rows = [
        (set(spans(d)), set(extract(base, row)), predict(model, v)) for d, row, v in dev
    ]
    results = []
    for threshold in [-4, -3, -2, -1, 0, 1, 2, 3, 4, 8, 100]:
        tp = n = g = 0
        for y, old, s in rows:
            ref = {p for p in y if p[0] == "qualifier"}
            got = {p for p in old if p[0] == "qualifier"} | select(s, threshold)
            tp += len(got & ref)
            n += len(got)
            g += len(ref)
        results.append(
            dict(
                threshold=threshold,
                correct=tp,
                predicted=n,
                reference=g,
                f1=2 * tp / max(1, n + g),
            )
        )
    return dict(
        selected=max(results, key=lambda r: (r["f1"], r["threshold"]))["threshold"],
        grid=results,
    )


if __name__ == "__main__":
    cache, trainfile, devfile, models, out = map(Path, sys.argv[1:])
    model = train(corpus(trainfile, cache))
    save(out, calibrate(model, corpus(devfile, cache), readers(models)))
