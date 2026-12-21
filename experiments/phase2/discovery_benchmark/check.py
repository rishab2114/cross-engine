"""Reconcile completed outputs without changing ranks, cases or choices."""

import json
import statistics
from pathlib import Path

import numpy as np


def read(k):
    return json.loads(Path(k + ".json").read_text())


def main():
    audit = {}
    for task in ["pack", "cache"]:
        r = read(task)
        cases = np.asarray(r["test"])
        dev = np.asarray(r["development"])
        assert cases.shape == (15, 7) and dev.shape == (5, 7)
        assert len(set(r["cases"])) == 20
        for name, ids in r["options"].items():
            assert len(set(ids)) == len(ids) == 3
            if name in ("rag", "standalone"):
                a = read("decisions")[task][name]
                assert len(a["logits"]) == 7
                assert (
                    np.isfinite(a["logits"]).all()
                    and (np.ptp(a["logits"], axis=1) > 1e-6).all()
                )
                assert (
                    np.argsort(-np.asarray(a["logits"]).mean(axis=0), kind="stable")[
                        :3
                    ].tolist()
                    == ids
                )
            j = min(ids, key=lambda i: (sum(dev[:, i]), i))
            assert (
                j == r["selected"][name]
                and cases[:, j].tolist() == r["metrics"][name]["values"]
            )
        assert len(r["random_choices"]) == 35
        totals = [int(sum(cases[:, k])) for k in r["random_choices"]]
        assert np.isclose(
            statistics.mean(totals), r["metrics"]["random_expected"]["total"]
        )
        v = r["metrics"]["composition"]["total"]
        audit[task] = dict(
            random_portfolios_better=sum(x < v for x in totals),
            random_portfolios_tied=totals.count(v),
            random_portfolios_worse=sum(x > v for x in totals),
        )
    d = read("temporal_results")
    for arm in d["arms"].values():
        for ranking in arm.values():
            a, b = ranking["curve"].values()
            assert (
                a["hits"] <= b["hits"] and b["hits"] >= b["nonrecurring"] >= b["strict"]
            )
            assert len(set(map(tuple, ranking["first"]))) == 10
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
