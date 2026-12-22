"""Recompute report totals and the frozen continuation decision."""

import json
import statistics
import sys
from pathlib import Path


def verify(path):
    results = json.loads(Path(path).read_text())
    output = {}
    for task, result in results.items():
        assert len(set(result["case_ids"])) == 20
        totals = result["totals"]
        losses = result["case_losses"]
        assert all(len(row) == 15 for row in losses.values())
        assert {k: sum(v) for k, v in losses.items()} == totals
        dev = {tuple(row["rule"]): sum(row["losses"]) for row in result["dev"]}
        anchor = tuple(result["picks"]["anchor"])
        checks = {}
        for arm, candidates in result["model_portfolios"].items():
            candidates = list(map(tuple, candidates))
            assert (
                candidates[0] == anchor and len(set(candidates)) == len(candidates) <= 4
            )
            expected = min(
                candidates, key=lambda r: (dev[r], r != anchor, candidates.index(r))
            )
            assert list(expected) == result["picks"][arm]
        for arm in ("anchor", "flat"):
            deltas = [
                base - trial
                for base, trial in zip(losses[arm], losses["facets"], strict=True)
            ]
            wins = sum(d > 0 for d in deltas)
            fraction = sum(deltas) / totals[arm]
            assert wins == result["comparisons"][arm]["wins"]
            assert fraction == result["comparisons"][arm]["fraction_improvement"]
            checks[arm] = fraction >= 0.01 and wins >= 8
        assert (
            statistics.mean(v for k, v in totals.items() if k.startswith("random_"))
            == result["random_mean"]
        )
        output[task] = dict(
            passed=checks,
            totals={k: totals[k] for k in ("facets", "flat", "anchor")},
            random_mean=result["random_mean"],
        )
    return dict(
        continue_expansion=all(all(x["passed"].values()) for x in output.values()),
        tasks=output,
    )


if __name__ == "__main__":
    print(json.dumps(verify(sys.argv[1]), indent=2))
