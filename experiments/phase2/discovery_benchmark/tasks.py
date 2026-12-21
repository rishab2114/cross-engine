import gzip
import hashlib
import itertools
import json
import re
import time
from pathlib import Path

import numpy as np
from controls import car
from episodes import arc, compile_policy

from choose import parts


def nasa():
    assert (
        hashlib.sha256(Path("nasa.gz").read_bytes()).hexdigest()
        == "14995aed0ba4558ab832613ebea9a3ef2d87cb4297fc67f5694e0032bbb6b788"
    )
    ids = {}
    stream = []
    with gzip.open("nasa.gz") as f:
        for line in f:
            m = re.search(
                rb'"GET\s+([^\s"?]+)(?:\?[^\s"]*)?(?:\s+[^"]*)?"\s+200\s+', line
            )
            if m:
                stream.append(ids.setdefault(m[1], len(ids)))
    assert len(stream) >= 4096 * 20
    for i in range(20):
        start = i * (len(stream) - 4096) // 19
        seq = stream[start : start + 4096]
        yield str(start), seq


def orlib():
    path = Path("binpack1.txt")
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "891fe4b3be86371b120ccaf37ce4525b5b0a2fc249d38725cd3216fbaa42b172"
    )
    it = iter(path.read_text().split())
    assert int(next(it)) == 20
    for _ in range(20):
        key = next(it)
        cap, n, ref = (int(next(it)) for _ in range(3))
        sizes = [int(next(it)) for _ in range(n)]
        assert all(0 < x <= cap for x in sizes)
        yield key, (cap, sizes, ref)
    assert next(it, None) is None


def pack(case, terms, offline=False):
    cap, sizes, _ = case
    bins = []
    loads = []
    for x in sorted(sizes, reverse=True) if offline else sizes:
        valid = [i for i, s in enumerate(loads) if s + x <= cap]
        if not valid:
            bins.append([])
            loads.append(0)
            valid = [len(bins) - 1]

        def criteria(i):
            return [cap - loads[i] - x, i, len(bins[i])]

        # Equal values get identical competition ranks. Common normalizer per placement.
        columns = list(zip(*(criteria(i) for i in valid)))
        table = [
            {v: j for j, v in reversed(list(enumerate(sorted(col))))} for col in columns
        ]

        def priority(i):
            return sum(table[t][criteria(i)[t]] for t in terms) / len(valid)

        b = min(valid, key=priority)
        bins[b].append(x)
        loads[b] += x
    assert all(sum(b) <= cap for b in bins) and sorted(
        itertools.chain.from_iterable(bins)
    ) == sorted(sizes)
    return len(bins)


def run(task, selection):
    start = time.process_time()
    data = list(nasa() if task == "cache" else orlib())

    def losses(case):
        if task == "cache":
            return [
                compile_policy(tuple(("recent", "popular", "fade")[j] for j in p))(
                    case, 64
                )
                for p in parts
            ]
        return [pack(case, p) for p in parts]

    # Scores for the last 15 are only computed after every portfolio has selected its program.
    train = np.array([losses(c) for _, c in data[:5]])
    sums = train.sum(0)

    def select(ids):
        return min(ids, key=lambda i: (sums[i], i))

    arms = {k: v["selected"] for k, v in selection.items()}
    arms.update(composition=[3, 4, 5], singles=[0, 1, 2])
    chosen = {k: select(v) for k, v in arms.items()}
    rand = [select(ids) for ids in itertools.combinations(range(7), 3)]
    test = [c for _, c in data[5:]]
    matrix = np.array([losses(c) for c in test])
    scores = {k: matrix[:, i] for k, i in chosen.items()}
    scores["random_expected"] = matrix[:, rand].mean(1)
    if task == "cache":
        scores.update(
            ARC=np.array([arc(c, 64) for c in test]),
            CAR=np.array([car(c, 64) for c in test]),
            LRU=matrix[:, 0],
        )
    else:
        scores.update(
            first_fit=matrix[:, 1],
            best_fit=matrix[:, 0],
            FFD=np.array([pack(c, (1,), True) for c in test]),
            published=np.array([c[2] for c in test]),
        )
    draws = np.random.default_rng(73).integers(0, len(test), (2000, len(test)))

    def metrics(v):
        diff = v - scores["singles"]
        return dict(
            total=float(v.sum()),
            mean=float(v.mean()),
            wins=int(sum(diff < 0)),
            ties=int(sum(diff == 0)),
            losses=int(sum(diff > 0)),
            delta=float(diff.mean()),
            interval=np.quantile(diff[draws].mean(1), [0.025, 0.975]).tolist(),
            values=v.tolist(),
        )

    return dict(
        cases=[k for k, c in data],
        development=train.tolist(),
        options=arms,
        selected=chosen,
        random_choices=rand,
        test=matrix.tolist(),
        metrics={k: metrics(v) for k, v in scores.items()},
        cpu=time.process_time() - start,
    )


if __name__ == "__main__":
    selections = json.load(open("decisions.json"))
    for key in ("pack", "cache"):
        result = run(key, selections[key])
        with open(key + ".json", "x") as f:
            json.dump(result, f, indent=2)
        print(
            key,
            result["selected"],
            {k: v["total"] for k, v in result["metrics"].items()},
            flush=True,
        )
