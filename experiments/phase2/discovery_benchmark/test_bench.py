import math
import random

from episodes import compile_policy

from tasks import orlib, pack, parts
from temporal import train, triples


def test_packing():
    for case in [(10, [4, 6, 5, 5], 2), (10, [10, 10, 10], 3)]:
        for p in parts:
            assert pack(case, p) == case[-1]
    for c in orlib():
        cap, x, ref = c[1]
        bins = []
        for item in x:
            for i, r in enumerate(bins):
                if item <= r:
                    bins[i] -= item
                    break
            else:
                bins.append(cap - item)
        assert len(bins) == pack(c[1], (1,))
        assert math.ceil(sum(x) / cap) <= ref <= len(bins)


def test_programs():
    assert len(parts) == len(set(parts)) == 7
    r = random.Random(73)
    x = [r.randrange(32) for _ in range(2000)]
    keys = []
    miss = 0
    for i in x:
        if i in keys:
            keys.remove(i)
        else:
            miss += 1
        keys = ([i] + keys)[:8]
    assert compile_policy(("recent",))(x, 8) == miss


def test_candidates():
    t = triples()
    assert len(t) == math.comb(191, 3)
    assert tuple(t[0]) == (0, 1, 2) and tuple(t[-1]) == (188, 189, 190)
    assert all(len(s) == len(set(s)) for s in train().values())
