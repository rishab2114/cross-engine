"""Independent audit of Alien's recurring and strict novelty annotations."""

import itertools
import json
from collections import Counter

from temporal import root, train


def run():
    p = train()
    Y = json.load(open(root / "targets_2025.json"))
    seen = {s for v in p.values() for s in itertools.combinations(v, 3)}
    exact = {tuple(v) for v in p.values() if len(v) == 3}
    counts = Counter()
    for x in Y:
        k = tuple(sorted(x["atoms"]))
        assert (k in exact) == x["recurring"] and (k not in seen) == x["strictly_novel"]
        counts[
            "recurring" if k in exact else "subset_only" if k in seen else "strict"
        ] += 1
    ids = set(p) & {k for y in Y for k in y["papers"]}
    assert not ids
    return dict(
        exact=len(exact), subsets_inclusive=len(seen), overlap=len(ids), targets=counts
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
