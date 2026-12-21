"""Translate cited cues into a small, explicitly supplied cache policy language."""

import itertools
import math
import random
import re
import statistics
from collections import Counter

CUES = {
    "recent": r"\brecency\b|least recently used",
    "popular": r"\bfrequency\b|frequently used",
    "cost": r"recomputation cost|cost of recomput|retrieval cost",
    "fade": r"probability decay|time decay|exponential decay|decaying weight",
}


def compile_portfolio(atoms):
    evidence = {}
    for key, pattern in CUES.items():
        hits = []
        for a in atoms:
            match = re.search(pattern, a["text"], re.I)
            if match and re.search(r"cach(?:e|ing)|evict", a["text"], re.I):
                hits.append(
                    (
                        bool(
                            re.search(
                                r"rather than|replace standard|instead of|not |least recently used",
                                a["text"],
                                re.I,
                            )
                        ),
                        a["id"],
                        match.span(),
                    )
                )
        if hits:
            evidence[key] = [dict(atom=i, span=span) for _, i, span in sorted(hits)[:3]]
    policies = [
        parts for k in (2, 3) for parts in itertools.combinations(sorted(evidence), k)
    ]
    return evidence, policies


def trace(mode, seed, n=800):
    rng = random.Random(seed)
    costs = [rng.choice([1, 2, 4, 16]) for i in range(96)]
    out = []
    for step in range(n):
        if mode == "stable":
            i = int(96 * rng.random() ** 3)
        elif mode == "shift":
            i = ((step // 100) * 17 + rng.randrange(24)) % 96
        elif mode == "scan":
            i = step % 96 if step % 50 < 24 else rng.randrange(12)
        elif mode == "uniform":
            i = rng.randrange(96)
        else:
            raise ValueError(mode)
        out.append((i, costs[i]))
    return out


def stream(requests, policy, cap=16):
    policies = policy if callable(policy) else lambda: tuple(policy)
    if cap < 1:
        raise ValueError(cap)
    resident = {}
    counts = Counter()
    last = {}
    heat = {}

    for t, (i, c) in enumerate(requests):
        policy = policies()
        missed = i not in resident
        if missed:
            if len(resident) == cap:

                def score(j):
                    if policy == ("fifo",):
                        return resident[j][0], j
                    age = t - last[j]
                    value = {
                        "recent": 1 / age,
                        "popular": counts[j],
                        "cost": resident[j][1],
                        "fade": heat[j] * 2 ** (-age / 32),
                    }
                    return math.prod(value[k] for k in policy), last[j], j

                del resident[min(resident, key=score)]
            resident[i] = (t, c)
        counts[i] += 1
        heat[i] = 1 + heat.get(i, 0) * 2 ** (-(t - last.get(i, t)) / 32)
        last[i] = t
        yield (c if missed else 0), int(missed)


def simulate(requests, policy, cap=16):
    loss = miss = 0
    for c, m in stream(requests, policy, cap):
        loss += c
        miss += m
    return loss, miss


def run(atoms):
    evidence, policies = compile_portfolio(atoms)
    if not policies:
        raise ValueError("insufficient source cues")
    controls = [("fifo",), ("recent",), ("popular",), ("cost",), ("fade",)]
    modes = ["stable", "shift", "scan", "uniform"]

    def batch(seeds):
        data = {}
        for mode in modes:
            for seed in seeds:
                requests = trace(mode, seed)
                data[f"{mode}-{seed}"] = {
                    "+".join(p): simulate(requests, p) for p in controls + policies
                }
        return data

    train = batch(range(8))

    def choose(pool):
        return min(
            ("+".join(p) for p in pool),
            key=lambda k: (sum(r[k][0] for r in train.values()), k),
        )

    baseline = choose(controls)
    winner = choose(policies)
    test = batch(range(100, 132))
    summary = {}
    for mode in modes + ["overall"]:
        rows = [
            r for k, r in test.items() if mode == "overall" or k.startswith(mode + "-")
        ]
        paired = [r[winner][0] - r[baseline][0] for r in rows]
        summary[mode] = dict(
            n=len(rows),
            wins=sum(d < 0 for d in paired),
            ties=paired.count(0),
            delta=statistics.mean(paired),
            means={
                k: [statistics.mean(r[k][i] for r in rows) for i in range(2)]
                for k in rows[0]
            },
        )
    return dict(
        evidence=evidence,
        candidates=["+".join(p) for p in policies],
        baseline=baseline,
        selected=winner,
        summary=summary,
        development=train,
        evaluation=test,
    )
