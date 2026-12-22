"""Score every generated rule once as a post-selection diagnostic."""

import json
import sys
from pathlib import Path

from decision import cache, load_cache, load_pack, pack, save


def inspect(results, paths):
    report = {}
    for task, fn, load, path in (
        ("cache", cache, load_cache, paths[0]),
        ("packing", pack, load_pack, paths[1]),
    ):
        result = results[task]
        cases = load(path)
        assert [i for i, _ in cases] == result["case_ids"]
        rules = sorted(
            {
                tuple(rule)
                for portfolio in result["model_portfolios"].values()
                for rule in portfolio
            }
        )
        losses = {rule: [fn(c, rule) for _, c in cases[5:]] for rule in rules}
        report[task] = [
            {
                "rule": rule,
                "proposed_by": [
                    arm
                    for arm, rows in result["model_portfolios"].items()
                    if list(rule) in rows
                ],
                "held_out_total": sum(losses[rule]),
                "case_losses": losses[rule],
                "delta_vs_anchor": sum(losses[rule]) - result["totals"]["anchor"],
            }
            for rule in rules
        ]
    return report


if __name__ == "__main__":
    source, trace, bins, output = map(Path, sys.argv[1:])
    save(output, inspect(json.loads(source.read_text()), (trace, bins)))
