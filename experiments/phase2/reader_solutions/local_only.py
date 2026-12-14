"""Post hoc repair restricted to already proposed edges."""

import json
import pickle
import sys
from pathlib import Path

import numpy as np
from audit_source import PARTS, adapt, load
from contextual_vectors import Context

from repair import features, fit, sentence_bounds, window


def revise(scores, s, ctx, clf):
    initial = {k for k, p in scores.items() if p >= 0.5}
    if not initial:
        return initial, initial
    v = ctx.encode(s)
    bounds = sentence_bounds(s)
    ends = {k for edge in initial for k in (edge[:2], edge[2:])}
    variants = {k: [k] + window(*k, *bounds[k[0]]) for k in ends}
    options = sorted({x for group in variants.values() for x in group})
    prob = dict(
        zip(
            options,
            clf.predict_proba(np.stack([features(v, bounds, k) for k in options]))[
                :, 1
            ],
        )
    )
    best = {k: max(group, key=prob.get) for k, group in variants.items()}
    out = set()
    for k in sorted(initial, key=lambda x: (-scores[x], x)):
        a, b = best[k[:2]], best[k[2:]]
        candidate = a + b
        if (
            max(a[0], b[0]) <= min(a[1], b[1])
            or candidate in initial
            or candidate in out
        ):
            candidate = k
        out.add(candidate)
    assert len(out) == len(initial)
    return initial, out


def evaluate(docs, reader, clf):
    rows = []
    for doc in docs:
        s = doc["sentences"]
        _, scores = reader.predict(s)
        before, after = revise(scores, s, reader.ctx, clf)
        truth = {
            tuple(r[:4])
            for sent in doc["relations"]
            for r in sent
            if r[4].upper() == "USED-FOR"
        }
        rows.append(
            [
                len(before),
                len(before - after),
                len(before & truth),
                len(after & truth),
                len((after - before) & truth),
                len((before - after) & truth),
            ]
        )
    arr = np.array(rows)
    diff = arr[:, 3] - arr[:, 2]
    boot = np.random.default_rng(13).choice(diff, (5000, len(diff))).sum(1)
    return {
        "columns": ["predictions", "changed", "original", "repaired", "gained", "lost"],
        "totals": arr.sum(0).tolist(),
        "interval": np.percentile(boot, [2.5, 97.5]).tolist(),
        "rows": rows,
    }


if __name__ == "__main__":
    train, dev, model, tok, cache, local, root = sys.argv[1:]
    with open(local, "rb") as f:
        reader = pickle.load(f)
    reader.ctx = Context(model, tok, cache)
    clf = fit(load(train), reader.ctx, 1)
    results = {
        "dev": evaluate(load(dev), reader, clf),
        "external": evaluate(
            [adapt(row) for p in PARTS for row in load(Path(root) / (p + ".jsonl"))],
            reader,
            clf,
        ),
    }
    Path("restricted.json").write_text(json.dumps(results) + "\n")
    print([v["totals"] for v in results.values()])
