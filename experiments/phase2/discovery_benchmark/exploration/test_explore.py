import random

from episodes import compile_policy
from tasks import pack as previous_pack

from explore import SINGLES, STANDARD, cache, pack, portfolio_metrics


def test_positive_rules_reproduce_previous_semantics():
    rng = random.Random(42)
    requests = [rng.randrange(20) for _ in range(400)]
    packing = (70, [rng.randrange(4, 30) for _ in range(100)], 0)
    for weights in SINGLES + STANDARD:
        active = tuple(i for i, weight in enumerate(weights) if weight)
        terms = tuple(("recent", "popular", "fade")[i] for i in active)
        assert cache(requests, weights, 5) == compile_policy(terms)(requests, 5)
        assert pack(packing, weights) == previous_pack(packing, active)


def test_portfolio_prefers_anchor_on_tie_without_seeing_evaluation():
    anchor, experimental = SINGLES[1], STANDARD[0]
    losses = {anchor: [10] * 20, experimental: [10] * 5 + [1] * 15}
    result = portfolio_metrics([(anchor, experimental)], losses, anchor)
    assert result["selections"] == [{"rule": anchor, "count": 1}]
    assert result["mean_total"] == 150
