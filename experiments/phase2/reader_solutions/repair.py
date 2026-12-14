"""Local alternative spans and downstream directed use diagnostics."""

import json
import pickle
import random
import sys
from pathlib import Path

import numpy as np
from contextual_vectors import Context, filehash
from reader import gold
from sklearn.linear_model import LogisticRegression


def window(a, b, lo, hi):
    return [
        (i, j)
        for i in range(max(a - 2, lo), min(b + 1, a + 3))
        for j in range(max(i, a, b - 2), min(hi, b + 3))
        if abs(i - a) + abs(j - b) <= 2
    ]


def sentence_bounds(sentences):
    result = []
    for s in sentences:
        result.extend([(len(result), len(result) + len(s))] * len(s))
    return result


def features(v, bounds, span):
    a, b = span
    lo, hi = bounds[a]
    zero = np.zeros_like(v[0])
    return np.concatenate(
        [
            v[a],
            v[b],
            v[a - 1] if a > lo else zero,
            v[b + 1] if b + 1 < hi else zero,
            v[a : b + 1].mean(0),
            np.array([a == b, b - a == 1, b - a == 2, b - a >= 3], dtype="f"),
        ]
    )


def mentions(doc):
    return {tuple(s[:2]) for seq in doc["ner"] for s in seq}


def fit(data, ctx, n):
    rng = random.Random(13)
    x, y = [], []
    for doc in data:
        s = doc["sentences"]
        bounds = sentence_bounds(s)
        v = ctx.encode(s)
        true = mentions(doc)
        for a, b in sorted(true):
            pool = [t for t in window(a, b, *bounds[a]) if t not in true]
            for t in [(a, b)] + rng.sample(pool, min(n, len(pool))):
                x.append(features(v, bounds, t))
                y.append(int(t in true))
    return LogisticRegression(max_iter=400, random_state=13).fit(np.stack(x), y)


def predict(reader, clf, s):
    original, scores = reader.predict(s)
    baseline = {tuple(x[:2]): x[2] for x in original}
    out = {"original": (baseline, scores)}
    if not baseline:
        return {
            name: out["original"]
            for name in ("original", "replace", "joint", "expanded")
        }
    v = reader.ctx.encode(s)
    bounds = sentence_bounds(s)
    neighborhoods = {k: window(*k, *bounds[k[0]]) for k in baseline}
    options = sorted({x for group in neighborhoods.values() for x in group})
    prob = dict(
        zip(
            options,
            clf.predict_proba(np.stack([features(v, bounds, k) for k in options]))[
                :, 1
            ],
        )
    )

    def score(spans):
        return reader.score_pairs(s, sorted((*k, t) for k, t in spans.items()))

    replacement = {}
    union = dict(baseline)
    for k, t in baseline.items():
        best = max([k] + neighborhoods[k], key=prob.get)
        replacement.setdefault(best, t)
        union.setdefault(best, t)
    out["replace"] = (replacement, score(replacement))
    expanded = score(union)
    out["expanded"] = (union, expanded)
    joint = {k: p * prob[k[:2]] * prob[k[2:]] for k, p in expanded.items()}
    out["joint"] = (union, joint)
    return out


def run(train, dev, reader, n):
    clf = fit(train, reader.ctx, n)
    rows = []
    for doc in dev:
        arms = predict(reader, clf, doc["sentences"])
        budget = sum(p >= 0.5 for p in arms["original"][1].values())
        truth = gold(doc)
        row = {}
        for name, (spans, scores) in arms.items():
            chosen = set(sorted(scores, key=lambda k: (-scores[k], k))[:budget])
            row[name] = [
                len(spans),
                len(set(spans) & mentions(doc)),
                len(scores),
                len(truth & scores.keys()),
                len(chosen),
                len(chosen & truth),
            ]
        rows.append(row)
    totals = {arm: np.sum([r[arm] for r in rows], axis=0).tolist() for arm in rows[0]}
    delta = {}
    for arm in totals:
        diff = np.array([r[arm][-1] - r["original"][-1] for r in rows])
        draws = np.random.default_rng(13).choice(diff, (5000, len(rows))).sum(1)
        delta[arm] = {
            "delta": int(diff.sum()),
            "interval": np.percentile(draws, [2.5, 97.5]).tolist(),
            "better": int(sum(diff > 0)),
            "worse": int(sum(diff < 0)),
        }
    return {"totals": totals, "change": delta, "by_document": rows}


if __name__ == "__main__":
    train, dev, model, tok, cache, local = sys.argv[1:]
    # Only use the locally generated private object from fit.py.
    with open(local, "rb") as f:
        reader = pickle.load(f)
    reader.ctx = Context(model, tok, cache)
    data, validation = [
        list(map(json.loads, Path(f).read_text().splitlines())) for f in (train, dev)
    ]
    result = {
        "columns": [
            "spans",
            "correct_spans",
            "pairs",
            "reachable",
            "predicted",
            "correct",
        ],
        "hashes": [filehash(f) for f in (train, dev, model, tok)],
        "references": sum(len(gold(d)) for d in validation),
        "mentions": sum(len(mentions(d)) for d in validation),
    }
    for n in (1, 4):
        result[str(n)] = run(data, validation, reader, n)
        print(n, result[str(n)]["totals"], flush=True)
    Path("outcomes.json").write_text(json.dumps(result) + "\n")
