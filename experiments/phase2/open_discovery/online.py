"""Three shadow policies. Decisions always precede the next observed outcome."""

import json
import random
import statistics
import sys
from pathlib import Path

from cache_lab import stream, trace

POLICIES = (("cost",), ("cost", "popular"), ("cost", "fade"))


def episode(requests):
    shadow = [stream(requests, p) for p in POLICIES]
    scores = [0.0, 0.0, 0.0]
    live = stream(requests, lambda: POLICIES[scores.index(min(scores))])
    for observed in live:
        references = [next(m) for m in shadow]
        scores[:] = [s * 2 ** (-1 / 64) + r[0] for s, r in zip(scores, references)]
        yield [observed, *references]


def run():
    data = {}
    rng = random.Random(73)
    for mode in ("stable", "shift", "scan", "uniform"):
        data[mode] = []
        for seed in range(1000, 1032):
            rows = list(episode(trace(mode, seed)))
            data[mode].append([[sum(x) for x in zip(*arm)] for arm in zip(*rows)])
    summary = {}
    for name, groups in [(k, [v]) for k, v in data.items()] + [
        ("overall", list(data.values()))
    ]:
        means = [
            statistics.mean(r[i][0] for group in groups for r in group)
            for i in range(4)
        ]
        differences = [
            statistics.mean(r[0][0] - r[1][0] for r in block) for block in zip(*groups)
        ]
        boot = sorted(
            statistics.mean(rng.choices(differences, k=32)) for _ in range(2000)
        )
        summary[name] = dict(costs=means, delta_interval=[boot[49], boot[1949]])
    return dict(
        arms=["online"] + ["+".join(p) for p in POLICIES], summary=summary, data=data
    )


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as f:
        json.dump(run(), f)
