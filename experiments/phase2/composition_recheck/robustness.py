"""Add a side-by-side report without changing registered tests or running the main study."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon


def integer_counts(rates, denominator):
    x = np.asarray(rates, dtype=float)
    if (
        type(denominator) is not int
        or denominator < 1
        or x.ndim != 1
        or not len(x)
        or not np.isfinite(x).all()
        or (x < 0).any()
        or (x > 1).any()
    ):
        raise ValueError("invalid rate or denominator")
    scaled = x * denominator
    counts = np.rint(scaled)
    if not np.allclose(counts, scaled, rtol=0, atol=1e-9):
        raise ValueError("off-grid rate")
    return counts.astype(int)


def paired(a, b, denominator):
    x, y = integer_counts(a, denominator), integer_counts(b, denominator)
    if x.shape != y.shape:
        raise ValueError("incomplete pairing")

    def test(u, v):
        return (
            1.0
            if np.all(u == v)
            else float(
                wilcoxon(u, v, zero_method="pratt", alternative="two-sided").pvalue
            )
        )

    return dict(
        p=test(np.asarray(a), np.asarray(b)),
        count_p=test(x, y),
        mean_diff=float((x - y).mean() / denominator),
    )


def table(result):
    registered = {
        "G_vs_R": result["primary_G_vs_R"],
        **result["key_secondary"],
        **result["other_secondary"],
    }
    sensitivity = result["integer_count_sensitivity"]
    if registered.keys() != sensitivity.keys():
        raise ValueError("different contrast families")
    rows = []
    for k, a in registered.items():
        b = sensitivity[k]
        field = "p_holm" if k in result["other_secondary"] else "p"
        x, y = a[field], b[field]
        if not (0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError("invalid p value")
        rows.append(
            dict(
                contrast=k,
                adjustment=field,
                registered=x,
                integer=y,
                decision_changes=(x < 0.05) != (y < 0.05),
            )
        )
    return rows


def synthetic():
    x = np.array([2] * 70 + [3] * 46 + [1] * 4)
    y = np.array([1] * 70 + [4] * 46 + [2] * 4)
    return paired(x / 10, y / 10, 10)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps({"synthetic_only": synthetic()}, indent=2))
    else:
        print(json.dumps(table(json.loads(Path(sys.argv[1]).read_text())), indent=2))
