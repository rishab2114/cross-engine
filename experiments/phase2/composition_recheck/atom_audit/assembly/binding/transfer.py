"""Exploratory transfer of candidate-based minimum Bayes risk decoding to frame extraction."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import roles
from assembly import metrics, save, sha

from learner import bind, build, extract, fit, frames, load, reference


def utility(x, y):
    return 2 * len(x & y) / (len(x) + len(y)) if x or y else 1.0


def choose(samples):
    # One complete candidate per sentence. Preserve duplicates as empirical mass.
    scores = [sum(utility(x, y) for y in samples) for x in samples]
    return samples[max(range(len(scores)), key=scores.__getitem__)]


def pooling(samples):
    counts = Counter(x for s in samples for x in s)
    return {x for x, n in counts.items() if n * 2 > len(samples)}


def run(train, test, out):
    data, syntax = load(train, Path("train.syntax"))
    ds, rows = load(test, Path(test.stem + ".syntax"))
    out.mkdir()
    rng = np.random.default_rng(73)
    proposals = []
    for i in range(6):
        ids = range(len(data)) if i == 0 else rng.integers(len(data), size=len(data))
        sample = [data[k] for k in ids]
        parses = [syntax[k] for k in ids]
        models = build(sample, parses, out / str(i))
        arg = roles.train_roles(sample)
        linker = fit(sample, parses)
        predictions = []
        for row in rows:
            items = extract(models, row)
            predicted = roles.predict([t[0] for t in row], items, arg)
            predicted.update(x for x in bind(linker, row, items) if x[2] == "modifier")
            predictions.append(predicted)
        proposals.append(predictions)
        save(out / f"{i}.json", [sorted(p) for p in predictions])
        print(i, flush=True)
    arms = dict(
        single=proposals[0], first_bootstrap=proposals[1], vote=[], mbr=[], shuffled=[]
    )
    perm = rng.permutation(len(rows))
    for i, samples in enumerate(zip(*proposals[1:])):
        arms["vote"].append(pooling(samples))
        arms["mbr"].append(choose(samples))
        # Shuffle the selected index, keeping each sentence's own candidate set.
        other = [p[perm[i]] for p in proposals[1:]]
        arms["shuffled"].append(samples[other.index(choose(other))])
    report = {}
    draws = rng.integers(len(rows), size=(2000, len(rows)))
    for task in ("triples", "qualified", "roles", "modifiers"):
        result = {}
        boot = {}
        for name, sets in arms.items():
            counts = []
            for d, p in zip(ds, sets, strict=True):
                y = frames(reference(d))[task]
                x = frames(p)[task]
                counts.append([len(x & y), len(x), len(y)])
            result[name] = metrics(*np.sum(counts, axis=0).tolist())
            t, n, g = np.array(counts)[draws].sum(1).T
            boot[name] = 2 * t / np.maximum(n + g, 1)
        result["mbr_minus_control95"] = {
            k: np.quantile(boot["mbr"] - v, [0.025, 0.975]).tolist()
            for k, v in boot.items()
            if k != "mbr"
        }
        report[task] = result
    save(
        out / "results.json",
        dict(
            source=sha(train),
            test=sha(test),
            hashes=[sha(out / f"{i}.json") for i in range(6)],
            tasks=report,
        ),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
