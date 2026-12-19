"""Visible arithmetic cross-checks. Run after episode.py with no model calls."""

import json
from itertools import product

import numpy as np

from reasoning import compose
from representation import Inventory


def predict(*texts):
    inv = Inventory(
        [{"id": str(i), "title": "dev", "abstract": t} for i, t in enumerate(texts)]
    )
    return compose(inv, list(inv.transforms))["prediction"]


def check():
    errors = []
    pairs = list(product(range(-4, 5), repeat=2))
    for a, b in pairs:
        pred = predict(f"y = {a}*x + 2.", f"z = {b}*y - 3.")
        # Direct evaluation of perturbed and unperturbed outputs.
        before = b * (a * 5 + 2) - 3
        after = b * (a * 6 + 2) - 3
        if pred["magnitude"] != str(after - before):
            errors.append(["affine", a, b])
    gains = [i / 10 for i in range(-10, 31)]
    for gain in gains:
        pred = predict(
            "The measurement of x is delayed by one step.",
            f"x[t+1] = x[t] {gain:+.1f}*(r-x[t]).",
        )
        # Independent eigenvalue calculation on the two-state update.
        radius = max(abs(np.linalg.eigvals([[1, -gain], [1, 0]])))
        if (pred["direction"] == "converges") != (radius < 1 - 1e-9):
            errors.append(["feedback", gain])
    return {"affine_cases": len(pairs), "feedback_cases": len(gains), "errors": errors}


if __name__ == "__main__":
    results = check()
    print(json.dumps(results))
    raise SystemExit(bool(results["errors"]))
