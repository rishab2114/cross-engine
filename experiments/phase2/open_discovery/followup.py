"""After observing shift losses, replace lifetime counts with existing 32-step heat."""

import json
import random
import statistics
from pathlib import Path

from cache_lab import simulate, trace


def run(trial):
    if (
        trial["selected"] != "cost+popular"
        or trial["baseline"] != "cost"
        or "cost+fade" not in trial["candidates"]
    ):
        raise ValueError("different episode")
    policies = [
        "cost",
        "cost+popular",
        "cost+fade",
        "recent",
        "popular",
        "fifo",
        "fade",
    ]
    records = {}
    for mode in ["stable", "shift", "scan", "uniform"]:
        records[mode] = []
        for seed in range(500, 532):
            req = trace(mode, seed)
            records[mode].append({p: simulate(req, p.split("+")) for p in policies})
    rng = random.Random(73)
    summary = {}
    for mode, rows in list(records.items()) + [
        ("overall", [r for group in records.values() for r in group])
    ]:
        means = {
            p: [statistics.mean(r[p][i] for r in rows) for i in (0, 1)]
            for p in policies
        }
        deltas = {}
        for ref in ("cost", "cost+popular"):
            # Resample whole seed blocks across regimes.
            groups = records.values() if mode == "overall" else [rows]
            paired = [
                statistics.mean(r["cost+fade"][0] - r[ref][0] for r in block)
                for block in zip(*groups)
            ]
            samples = sorted(
                statistics.mean(rng.choices(paired, k=len(paired))) for _ in range(2000)
            )
            deltas[ref] = dict(
                delta=statistics.mean(paired), interval=[samples[49], samples[1949]]
            )
        summary[mode] = dict(means=means, deltas=deltas)
    return dict(seeds=[500, 531], summary=summary, records=records)


if __name__ == "__main__":
    import sys

    with Path(sys.argv[2]).open("x") as f:
        json.dump(run(json.loads(Path(sys.argv[1]).read_text())), f)
