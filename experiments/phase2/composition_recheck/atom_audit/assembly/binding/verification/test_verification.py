from pathlib import Path

import pytest
from interfaces import load

from audit import compare, diagnoses
from context import cases
from portfolio import mmr
from propagate import edge_candidates


def test_role_orientation():
    r = ["0", "directed", "A cost", "the price"]
    assert compare(r, "cost", "price") == "exact"
    assert compare(r, "price", "cost") == "reversed"
    r[1] = "association"
    assert compare(r, "price", "cost") == "exact"
    assert compare(r, "total cost", "price") == "partial"
    assert compare(r, "times", "cost") == "wrong_argument"


def test_missing_or_binding():
    d = dict(
        entities=[
            dict(type=t, start=i, end=i + 1)
            for i, t in enumerate(["factor", "association", "factor", "qualifier"])
        ],
        relations=[
            dict(type=k, head=1, tail=i)
            for k, i in [("arg0", 0), ("arg1", 2), ("modifier", 3)]
        ],
    )
    p = dict(spans=[[x["type"], x["start"], x["end"]] for x in d["entities"]], edges=[])
    assert diagnoses([d], [p])["category"] == {"binding_only": 1}
    p["spans"].pop()
    assert diagnoses([d], [p])["category"] == {"both": 1}
    p["spans"] = []
    assert diagnoses([d], [p])["category"] == {"span_only": 1}


def test_cross_sentence_only():
    d = dict(
        sentences=[["our", "data"], ["it"]],
        clusters=[[[1, 1], [2, 2]]],
        ner=[[[1, 1, "Material"]], [[2, 2, "Generic"]]],
    )
    x, p, g = list(cases(d, "ner"))[0]
    assert g == {0} and p[0][0] < x[0]
    assert not list(cases(d, "predicted", [[], [[2, 2, "Generic"]]]))


def test_routing():
    f = dict(work="w", spans=[[4, 6], [8, 9]])
    r = dict(antecedent=[0, 2], exact=None, score=-1)
    k = ("w", (4, 5))
    assert [arm for arm, _ in edge_candidates(f, {k: r})] == ["model"]
    r["antecedent"] = [4, 6]
    with pytest.raises(ValueError):
        list(edge_candidates(f, {k: r}))


def test_mmr():
    assert mmr(["a", "aa", "b"], 2) == ["a", "aa"]
    assert mmr(["a", "A", "b"], 2) == ["a", "b"]


def test_consistency():
    root = Path(__file__).parent
    a = load(root / "misses.json")
    r = load(root / "review.json")
    assert a["missed"] == sum(a["category"].values()) == len(a["errors"]) == 27
    assert sum(r["best"].values()) == 45
    assert sum(r["pairs"].values()) == 60
