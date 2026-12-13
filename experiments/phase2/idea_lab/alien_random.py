"""From generation/baselines/selection.py at a55d660de75c99afe9e0948781cdb828fe3798eb
https://github.com/alejandrohdez00/alien-space-of-science

MIT License

Copyright (c) 2026 Alejandro Hernández Artiles

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
import random


def random_subset_selection(
    cluster_ids: list[int],
    k: int,
    seed: int | None = None,
) -> list[int]:
    """Randomly select k cluster IDs from the available pool."""
    if k > len(cluster_ids):
        raise ValueError(
            f"Cannot select {k} clusters from pool of {len(cluster_ids)}"
        )

    rng = random.Random(seed)
    return rng.sample(cluster_ids, k)
