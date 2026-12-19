import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from end_to_end import load, review
from order_check import compare
from ref_review import evaluate
from signed_transfer import chains, extract, forecast

from prior_check import evidence

sys.path.pop(0)


def test_time_order():
    y = np.random.default_rng(3).normal(size=135)
    x = y.copy()
    x[115:] += 30
    a, b = forecast(y, [1, -1]), forecast(x, [1, -1])
    for i in range(16):
        for k in (
            "ar",
            "persistence",
            "joint",
            "reverse_only",
            "unrestricted",
            "forward",
            "constant",
            "recent",
            "error_ar",
            "a",
            "b",
        ):
            assert a[i][k] == b[i][k]
    assert a[15]["y"] != b[15]["y"]


def test_sign_and_source():
    a = extract(dict(span="Higher heat raises pressure.", uid="c", work="a"))
    b = extract(dict(span="Pressure reduces retention.", uid="d", work="b"))
    assert chains([a, b])[0]["sign"] == -1
    assert not chains([a, dict(b, work="a")])
    assert not chains([a, dict(b, x="pressure gradient")])
    assert (
        extract(dict(span="It is not true that higher heat raises pressure.")) is None
    )


def test_reviews():
    r = evaluate(load("ref_responses.json"))
    cards = review(r["rows"])
    assert len(cards) == 6 and all(not any(c["ratings"].values()) for c in cards)
    assert len(compare(load("reordered.json"))) == 4
    with pytest.raises(ValueError):
        compare(load("reordered.json") * 2)


def test_recovered_sources():
    from signed_transfer import inventory

    records = {a["uid"]: a for a in inventory().values()}
    for e in load("signed.json")["edges"]:
        assert extract(records[e["uid"]]) == e


def test_prior():
    study = load("signed.json")
    paths = study["paths"]
    assert sum(bool(evidence(p, study["edges"])["candidate_works"]) for p in paths) == 2
    assert all(evidence(p, study["edges"])["novelty"] == "unknown" for p in paths)
