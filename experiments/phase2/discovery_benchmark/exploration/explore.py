"""Compare anchored portfolios with and without a rationale for each operation."""

import gzip
import hashlib
import itertools
import json
import math
import re
import statistics
from collections import Counter
from pathlib import Path

from controls import car
from episodes import arc, compile_policy
from tasks import pack as previous_pack

SHA = {
    "july.gz": "199109ed0f273e095da6ccd5fc9dc4cd8bb58daa06d62135e62090fea9d27488",
    "binpack2.txt": "86fd8c3d3007047b2ed2e6d2d09924c04d286070968804643d20fd56f9123331",
}
SINGLES = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
STANDARD = ((1, 1, 0), (1, 0, 1), (0, 1, 1))
SIGNED = tuple(
    w
    for w in itertools.product((-1, 0, 1), repeat=3)
    if any(x < 0 for x in w) and sum(x != 0 for x in w) >= 2
)


def load_cache():
    paths = {}
    stream = []
    pattern = re.compile(rb'"GET\s+([^\s"?]+)(?:\?[^\s"]*)?(?:\s+[^"]*)?"\s+200\s+')
    with gzip.open("july.gz") as f:
        for line in f:
            match = pattern.search(line)
            if match:
                stream.append(paths.setdefault(match[1], len(paths)))
    size = 4096
    starts = [i * (len(stream) - size) // 19 for i in range(20)]
    assert all(b - a >= size for a, b in itertools.pairwise(starts))
    return [(str(start), stream[start : start + size]) for start in starts]


def load_pack():
    it = iter(Path("binpack2.txt").read_text().split())
    assert int(next(it)) == 20
    cases = []
    for _ in range(20):
        name = next(it)
        cap, size, ref = [int(next(it)) for _ in range(3)]
        items = [int(next(it)) for _ in range(size)]
        assert all(0 < item <= cap for item in items)
        cases.append((name, (cap, items, ref)))
    assert next(it, None) is None
    return cases


def cache(requests, weights, capacity=64):
    resident, last, count, heat = {}, {}, {}, {}
    misses = 0
    for t, item in enumerate(requests):
        if item not in resident:
            misses += 1
            if len(resident) == capacity:
                del resident[min(resident, key=resident.get)]
        count[item] = 1 + count.get(item, 0)
        heat[item] = 1 + heat.get(item, 0) * 2 ** (-(t - last.get(item, t)) / 32)
        last[item] = t
        priority = (
            weights[0] * t / 32
            + weights[1] * math.log2(count[item])
            + weights[2] * (math.log2(heat[item]) + t / 32)
        )
        resident[item] = (priority, t)
    return misses


def pack(case, weights):
    cap, items, _ = case
    loads, counts = [], []
    for item in items:
        eligible = [i for i, load in enumerate(loads) if load + item <= cap]
        if not eligible:
            loads.append(item)
            counts.append(1)
            continue
        columns = [
            [-loads[i] for i in eligible],
            eligible,
            [counts[i] for i in eligible],
        ]
        rank = [
            {value: index for index, value in reversed(list(enumerate(sorted(col))))}
            for col in columns
        ]

        scores = [
            sum(
                w * ranks[col[j]]
                for w, ranks, col in zip(weights, rank, columns, strict=True)
            )
            for j in range(len(eligible))
        ]
        i = min(zip(scores, eligible, strict=True))[1]
        loads[i] += item
        counts[i] += 1
    assert max(loads) <= cap and sum(loads) == sum(items)
    return len(loads)


def portfolio_metrics(portfolios, losses, anchor):
    def selection(portfolio):
        return min(portfolio, key=lambda p: (sum(losses[p][:5]), p != anchor, p))

    picks = Counter(selection(p) for p in portfolios)
    cases = [
        statistics.mean(losses[p][i] for p in picks.elements()) for i in range(5, 20)
    ]
    totals = [sum(losses[p][5:]) for p in picks.elements()]
    return {
        "portfolios": sum(picks.values()),
        "selections": [
            {"rule": rule, "count": count} for rule, count in sorted(picks.items())
        ],
        "mean_total": statistics.mean(totals),
        "totals": sorted(totals),
        "case_means": cases,
    }


def run(benchmark, cases):
    fn, anchor = (cache, SINGLES[1]) if benchmark == "cache" else (pack, SINGLES[0])
    # Compute and lock choices using development cases before calling evaluation functions.
    rules = SINGLES + STANDARD + SIGNED
    dev = {rule: [fn(c, rule) for _, c in cases[:5]] for rule in rules}
    for i, primitive in enumerate(SINGLES):
        for j, (_, case) in enumerate(cases[:5]):
            check = (
                compile_policy((("recent", "popular", "fade")[i],))(case, 64)
                if benchmark == "cache"
                else previous_pack(case, (i,))
            )
            assert check == dev[primitive][j]
    portfolios = {
        "primitive": [SINGLES],
        "positive": [(anchor, *p) for p in itertools.combinations(STANDARD, 2)],
        "signed": [(anchor, *p) for p in itertools.combinations(SIGNED, 2)],
    }
    locked = {
        name: [
            min(p, key=lambda rule: (sum(dev[rule]), rule != anchor, rule))
            for p in group
        ]
        for name, group in portfolios.items()
    }
    losses = {rule: dev[rule] + [fn(c, rule) for _, c in cases[5:]] for rule in rules}
    results = {
        name: portfolio_metrics(group, losses, anchor)
        for name, group in portfolios.items()
    }
    ref = results["primitive"]["mean_total"]
    for name, arm in results.items():
        assert {tuple(x["rule"]): x["count"] for x in arm["selections"]} == Counter(
            locked[name]
        )
        arm["beats_primitive"] = sum(t < ref for t in arm["totals"])
        arm["ties_primitive"] = arm["totals"].count(ref)
        arm["loses_to_primitive"] = sum(t > ref for t in arm["totals"])
    test = [c for _, c in cases[5:]]
    controls = (
        {"ARC": [arc(c, 64) for c in test], "CAR": [car(c, 64) for c in test]}
        if benchmark == "cache"
        else {
            "FFD": [previous_pack(c, (1,), True) for c in test],
            "published": [c[2] for c in test],
        }
    )
    ranking = sorted((sum(loss[5:]), rule) for rule, loss in losses.items())
    return {
        "cases": [k for k, _ in cases],
        "anchor": anchor,
        "portfolios": results,
        "controls": controls,
        "best_hindsight": ranking[:3],
        "loss_matrix": [{"rule": r, "loss": losses[r]} for r in rules],
    }


def main():
    for name, expected in SHA.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected
    results = {
        "cache": run("cache", load_cache()),
        "packing": run("packing", load_pack()),
    }
    with Path("results.json").open("x") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
