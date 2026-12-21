import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import qualify
import roles
from assembly import metrics, save, sha

from learner import bind, build, extract, fit, frames, load, reference


def baseline(row, items, w):
    return roles.predict([t[0] for t in row], items, w) | {
        (h, e, "modifier") for h, e in qualify.links(items)
    }


def evaluate(train, test, out):
    data, rows = load(train, Path("train.syntax"))
    ds, inputs = load(test, Path(test.stem + ".syntax"))
    if {tuple(d["tokens"]) for d in ds} & {tuple(d["tokens"]) for d in data}:
        raise ValueError("train overlap")
    out.mkdir()
    taggers = build(data, rows, out / "models")
    linker = fit(data, rows)
    old = qualify.fit(data)
    w = roles.train_roles(data)
    counts = defaultdict(lambda: defaultdict(list))
    predictions = []
    for d, row in zip(ds, inputs, strict=True):
        ref = qualify.spans(d)
        before = qualify.extract(old, d["tokens"])
        after = extract(taggers, row)

        def tasks(items, edges):
            return {
                **frames(edges),
                **{k: {e for e in items if e[0] == k} for k in taggers},
            }

        target = tasks(ref, reference(d))
        for name, items, edges in [
            ("original", before, baseline(row, before, w)),
            ("binding_only", before, bind(linker, row, before)),
            ("spans_only", after, baseline(row, after, w)),
            ("combined", after, bind(linker, row, after)),
            (
                "hybrid",
                after,
                {e for e in baseline(row, after, w) if e[2] != "modifier"}
                | {e for e in bind(linker, row, after) if e[2] == "modifier"},
            ),
            ("oracle_binding", ref, bind(linker, row, ref)),
        ]:
            if name == "hybrid":
                predictions.append(dict(spans=items, edges=sorted(edges)))
            for k, got in tasks(items, edges).items():
                y = target[k]
                counts[k][name].append([len(got & y), len(got), len(y)])
    draws = np.random.default_rng(73).integers(len(ds), size=(2000, len(ds)))
    report = {}
    for k, arms in counts.items():
        result = {}
        for name, v in arms.items():
            result[name] = metrics(*np.sum(v, axis=0).tolist())

        def boot(name):
            t, p, g = np.array(arms[name])[draws].sum(1).T
            return 2 * t / np.maximum(p + g, 1)

        result["combined_delta95"] = np.quantile(
            boot("combined") - boot("original"), [0.025, 0.975]
        ).tolist()
        result["hybrid_delta95"] = np.quantile(
            boot("hybrid") - boot("original"), [0.025, 0.975]
        ).tolist()
        report[k] = result
    save(out / "predictions.json", predictions)
    save(
        out / "metrics.json",
        dict(
            n=len(ds),
            train=sha(train),
            test=sha(test),
            predictions=sha(out / "predictions.json"),
            tasks=report,
        ),
    )
    for k, v in report.items():
        print(
            k,
            [
                round(v[a]["f1"] or 0, 3)
                for a in [
                    "original",
                    "binding_only",
                    "spans_only",
                    "combined",
                    "oracle_binding",
                ]
            ],
            v["combined"]["gold"],
        )


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
