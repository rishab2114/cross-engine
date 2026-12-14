"""Paired, post hoc tests of whether position alone establishes meaning."""

import json

from controls import movement
from study import scores


def minimal():
    # Relative to the first sentence, the same displacement has different consequences.
    examples = [
        ("sam and lee met", "lee and sam met", True),
        ("sam called lee yesterday", "lee called sam yesterday", False),
        ("sam and lee arrived", "lee and sam arrived", True),
        ("sam paid lee yesterday", "lee paid sam yesterday", False),
    ]
    for before, after, same in examples:
        a, b = before.split(), after.split()
        yield {
            "before": before,
            "after": after,
            "paraphrase": same,
            "position_scores": scores(a, b),
            "movement": movement(a, b),
        }


if __name__ == "__main__":
    print(json.dumps(list(minimal()), indent=2))
