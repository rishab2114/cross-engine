import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from resource_review import warnings
from resource_transfer import rank, routes


def item(i, role, key="rainfall", work=None):
    return {"i": i, "work": work or str(i), "role": role, "key": key}


def test_distinct_exact_right_edge():
    n = item(0, "need", "precipitation")
    p = item(1, "output")
    assert not routes([n, p, item(2, "input", "snow")])
    assert not routes([n, p, item(2, "input", work="1")])
    assert not routes([n, p, item(2, "input", work="0")])
    assert len(routes([n, p, item(2, "input")])) == 1


def test_best_positive_and_stable_ties():
    paths = routes(
        [item(0, "need"), item(3, "output"), item(2, "output"), item(5, "input")]
    )
    assert rank(paths, lambda n, x: 0) == []
    assert rank(paths, lambda n, x: 1)[0]["path"] == [0, 2, 5]
    assert rank(paths, lambda n, x: x["i"])[0]["path"] == [0, 3, 5]


def test_flags_are_not_verdicts():
    w = warnings(
        "daily rainfall",
        "monthly rainfall",
        "We hypothesize that totals provided by meteorologists suffice.",
    )
    assert w["unmatched_terms"] == ["daily"]
    assert len(w["questions"]) == 3
    assert "compatible" not in w
