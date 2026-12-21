"""Diagnostic class imbalance intervention. Only the qualifier CRF changes."""

import sys
from collections import Counter
from pathlib import Path

import pycrfsuite
import roles
from assembly import metrics, save
from learner import bind, extract, feats, fit, frames, load, readers, reference
from qualify import spans


def run(root, out):
    data, rows = load(root / "../train.json", root / "train.syntax")
    out.mkdir()
    tags = readers(root / "audit/models")
    crf = pycrfsuite.Trainer(verbose=False)
    for d, row in zip(data, rows, strict=True):
        y = ["O"] * len(row)
        for t, a, b in spans(d):
            if t == "qualifier":
                y[a:b] = ["B"] + ["I"] * (b - a - 1)
        for _ in range(3 if "B" in y else 1):
            crf.append(list(feats(row)), y)
    crf.set_params(
        {
            "c1": 0.05,
            "c2": 0.2,
            "max_iterations": 90,
            "feature.possible_transitions": True,
        }
    )
    crf.train(str(out / "qualifier.crf"))
    adjusted = {**tags, **readers(out)}
    weights = roles.train_roles(data)
    linker = fit(data, rows)
    report = {}
    for name, path in [("val", root / "val.json"), ("claims", root / "../claims.json")]:
        test, inputs = load(path, root / (name + ".syntax"))
        report[name] = {}
        for mode, model in [("original", tags), ("upweight3", adjusted)]:
            counts = Counter()
            hits = []
            for i, (d, row) in enumerate(zip(test, inputs, strict=True)):
                items = extract(model, row)
                p = {e for e in items if e[0] == "qualifier"}
                g = {e for e in spans(d) if e[0] == "qualifier"}
                counts.update(tp=len(p & g), p=len(p), g=len(g))
                args = roles.predict(d["tokens"], items, weights)
                edges = args | {
                    e for e in bind(linker, row, items) if e[2] == "modifier"
                }
                got = frames(edges)["qualified"]
                y = frames(reference(d))["qualified"]
                counts.update(correct=len(got & y), n=len(got), total=len(y))
                hits.extend((i, x) for x in sorted(got & y))
            report[name][mode] = dict(
                qualifier=metrics(counts["tp"], counts["p"], counts["g"]),
                qualified=metrics(counts["correct"], counts["n"], counts["total"]),
                hits=hits,
            )
    save(out / "results.json", report)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
