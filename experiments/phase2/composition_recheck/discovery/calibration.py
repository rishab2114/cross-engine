"""Exploratory sensitivity across calibration fits, conditioned on one fixed evaluation pool."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from holdout import fingerprint, source


def run(archive, out):
    data, _, test = source(archive)
    truth = np.log([data[i][1] for i in test])
    lock = json.loads((out / "lock.json").read_text())
    if lock["test_hash"] != fingerprint(test):
        raise ValueError("changed test")
    rows = []
    for i, meta in enumerate(lock["fits"]):
        preds = json.loads((out / f"{i}.json").read_text())
        if fingerprint(preds) != meta["hash"]:
            raise ValueError("changed fit")
        rows.append({k: float(abs(np.log(v) - truth).mean()) for k, v in preds.items()})
    idx = np.random.default_rng(74).integers(len(rows), size=(10000, len(rows)))
    summary = {}
    for k in ("target_only", "single_cube", "cubic", "geometry", "regression"):
        d = np.array([r["transfer"] - r[k] for r in rows])
        summary[k] = dict(
            median=float(np.median(d)),
            resampled_calibration95=np.quantile(
                d[idx].mean(1), [0.025, 0.975]
            ).tolist(),
        )
    return dict(
        frequencies=Counter(
            str(r["models"]["transfer"]["powers"]) for r in lock["fits"]
        ),
        contrasts=summary,
        errors=rows,
    )


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), indent=2))
