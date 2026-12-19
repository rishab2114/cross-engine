"""From generation/baselines/selection.py at a55d660. See LICENSE.alien."""

import random


def random_subset_selection(
    cluster_ids: list[int],
    k: int,
    seed: int | None = None,
) -> list[int]:
    """Randomly select k cluster IDs from the available pool."""
    if k > len(cluster_ids):
        raise ValueError(f"Cannot select {k} clusters from pool of {len(cluster_ids)}")

    rng = random.Random(seed)
    return rng.sample(cluster_ids, k)
