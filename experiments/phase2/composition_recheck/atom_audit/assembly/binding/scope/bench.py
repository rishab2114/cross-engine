import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from assembly import metrics, save, sha
from interfaces import load
from learner import extract, fit, readers, reference
from qualify import spans
from roles import train_roles

from phrases import corpus, predict, select, train
from scope_links import infer, targets


def init(path, cache, models):
    ds = list(corpus(path, cache))
    data, rows, _ = zip(*ds)
    return (readers(models), train(ds), fit(data, rows), train_roles(data)), {
        tuple(d["tokens"]) for d in data
    }


def arms(state, row, v, threshold):
    crf, encoder, linker, args = state
    base = set(extract(crf, row))
    extra = select(predict(encoder, v), threshold)
    for label, items in [("prior", base), ("expanded", base | extra)]:
        for mode, edges in infer(row, sorted(items), linker, args).items():
            yield label + "_" + mode, items, edges


def score(state, seen, path, cache, threshold, runner=arms):
    sums = defaultdict(lambda: defaultdict(list))
    mistakes = defaultdict(int)
    n = 0
    for d, row, v in corpus(path, cache):
        if tuple(d["tokens"]) in seen:
            raise ValueError("overlap with training")
        n += 1
        gold = targets(spans(d), reference(d))
        for name, items, edges in runner(state, row, v, threshold):
            for task, got in targets(items, edges).items():
                y = gold[task]
                sums[task][name].append([len(got & y), len(got), len(y)])
            # Count true condition + predicate spans joined incorrectly.
            mistakes[name] += sum(
                e not in reference(d) and e[0] in spans(d) and e[1] in spans(d)
                for e in edges
                if e[1][0] == "qualifier"
            )
    draws = np.random.default_rng(73).integers(n, size=(2000, n))
    report = {}
    for task, m in sums.items():
        results = {}
        boot = {}
        for name, rows in m.items():
            a = np.array(rows)
            results[name] = metrics(*a.sum(0).tolist())
            t, p, g = a[draws].sum(1).T
            boot[name] = 2 * t / np.maximum(p + g, 1)
        results["delta_vs_prior95"] = {
            name: np.quantile(arr - boot["prior_base"], [0.025, 0.975]).tolist()
            for name, arr in boot.items()
            if name != "prior_base"
        }
        report[task] = results
    return dict(
        records=n,
        source=sha(path),
        tasks=report,
        wrong_links_between_gold_spans=mistakes,
    )


if __name__ == "__main__":
    cache, training, models, calibration, out, *paths = map(Path, sys.argv[1:])
    state, seen = init(training, cache, models)
    threshold = load(calibration)["selected"]
    out.mkdir()
    for p in paths:
        results = score(state, seen, p, cache, threshold)
        save(out / (p.stem + ".json"), results)
        for task, stats in results["tasks"].items():
            print(
                p.stem,
                task,
                [
                    (k, round(v["f1"] or 0, 3))
                    for k, v in stats.items()
                    if "f1" in v
                ],
                flush=True,
            )
