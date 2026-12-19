"""Post-hoc comparison. Fixed predictions and fixed splits from challenge.py."""

import json
import sys
from pathlib import Path

import numpy as np

from challenge import fit, grid, read, split


def run(folder, receipt):
    results = {}
    for name in ["trees", "penguins"]:
        data = read(folder, name)
        rec = json.loads((receipt / (name + ".json")).read_text())
        assert split(data) == (rec["train"], rec["test"])
        x, y = zip(*(data[i] for i in rec["train"]))
        test, truth = zip(*(data[i] for i in rec["test"]))
        n = len(x[0])
        results[name] = {}
        for arm, library in [
            ("degree_three", [p for p in grid(n) if sum(p) == 3]),
            ("single_cube", [p for p in grid(n) if sum(p) == 3 and 3 in p]),
            ("last_axis_cube", [(0,) * (n - 1) + (3,)]),
        ]:
            model = fit(np.log(x), np.log(y), library)[0]
            forecast = np.log(test) @ model["powers"] + model["log_scale"]
            results[name][arm] = dict(
                powers=model["powers"],
                mean_abs_log_error=float(np.mean(abs(np.log(truth) - forecast))),
                mae=float(np.mean(abs(truth - np.exp(forecast)))),
            )
    return results


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), indent=2))
