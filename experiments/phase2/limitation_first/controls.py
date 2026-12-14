"""Post hoc sensitivity to benchmark construction. No ranking weights fitted."""

import json
import sys
from collections import defaultdict, deque

import duckdb
import numpy as np

from study import auc, collisions, compare, scores, tokens


def movement(a, b):
    # Pair repeated occurrences left-to-right. Smaller displacement means higher similarity.
    positions = defaultdict(deque)
    for i, w in enumerate(a):
        positions[w].append(i)
    diff = [abs(i - positions[w].popleft()) for i, w in enumerate(b)]
    return -sum(diff) / (len(a) ** 2), -max(diff) / len(a)


def clean(rows):
    seen = set()
    for a, b, y in rows:
        key = tuple(sorted(a))
        if key not in seen:
            seen.add(key)
            yield a, b, y


def run(rows):
    y = np.array([z for _, _, z in rows])
    strength = np.array([scores(a, b)["ordered"] for a, b, _ in rows])
    mean, maximum = np.array([movement(a, b) for a, b, _ in rows]).T
    return {
        "n": len(rows),
        "positive": int(y.sum()),
        "precedence": auc(y, strength),
        "mean_movement": auc(y, mean),
        "max_movement": auc(y, maximum),
        "precedence_minus_mean_95": compare(y, strength, mean),
        "precedence_minus_max_95": compare(y, strength, maximum),
    }


if __name__ == "__main__":
    data = (
        duckdb.read_parquet(sys.argv[1]).select("sentence1,sentence2,label").fetchall()
    )
    rows = collisions([(tokens(a), tokens(b), int(y)) for a, b, y in data])
    print(
        json.dumps(
            {"all": run(rows), "first_per_multiset": run(list(clean(rows)))}, indent=2
        )
    )
