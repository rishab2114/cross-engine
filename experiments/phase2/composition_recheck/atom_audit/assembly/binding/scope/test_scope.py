from dataclasses import replace

import numpy as np
import pytest

from direction import Assertion, assertion, judge
from phrases import proposals, select
from scope_links import attach, targets


def test_nested():
    items, x = proposals(np.ones((3, 96)))
    assert len(items) == len(x) == 6
    assert select([(items[1], 2), (items[2], 2)], 1) == {
        ("qualifier", 0, 2),
        ("qualifier", 0, 3),
    }


def test_overlap():
    p = ("association", 1, 3)
    q = ("qualifier", 2, 4)
    assert not attach("a b c d".split(), [p, q], {(p, q, "modifier")}, "scoped")


@pytest.mark.parametrize(
    "bridge,want",
    [
        ("and", True),
        ("or", True),
        ("but", False),
        ("whereas", False),
        (";", False),
        (".", False),
    ],
)
def test_shared(bridge, want):
    p = ("association", 2, 3)
    r = ("association", 4, 5)
    q = ("qualifier", 0, 1)
    links = {(p, q, "modifier")}
    result = attach(["today", "x", "rose", bridge, "fell"], [p, r, q], links, "scoped")
    assert ((r, q, "modifier") in result) == want
    assert len(targets([p, r, q], result)["shared"]) == 2 * want
    assert len(links) == 1


def test_competing():
    p = ("association", 2, 3)
    r = ("association", 6, 7)
    q = ("qualifier", 0, 1)
    z = ("qualifier", 4, 5)
    links = {(p, q, "modifier"), (r, z, "modifier")}
    assert (
        attach(
            "today x rose and yesterday x fell".split(), [p, r, q, z], links, "scoped"
        )
        == links
    )


def test_contradiction():
    a = Assertion("rain", "flow", "effect", 1, False, False, ("summer",))
    assert judge(a, replace(a, source="flow", target="rain")) == "reversed"
    assert judge(a, replace(a, negated=True)) == "negation_conflict"
    assert judge(a, replace(a, sign=-1)) == "opposed_direction"
    assert judge(a, replace(a, sign=-1, conditions=("winter",))) == "different_scope"
    assert judge(a, replace(a, sign=-1, negated=True)) == "unresolved"
    assert judge(None, a) == "unresolved"


def test_symmetric():
    a = Assertion("a", "b", "association", 0, False, False, ())
    assert judge(a, replace(a, source="b", target="a")) == "aligned"


def test_negated_scope():
    row = [
        (w, t, d, h, "")
        for w, t, d, h in [
            ("prices", "NNS", "nsubj", 3),
            ("do", "VBP", "aux", 3),
            ("not", "RB", "neg", 3),
            ("increase", "VB", "ROOT", 3),
            ("demand", "NN", "dobj", 3),
        ]
    ]
    a = assertion(row, (0, 1), (3, 4), (4, 5))
    assert a.negated and a.sign == 1
    with pytest.raises(ValueError):
        assertion(row, (0, 1), (3, 4), (4, 7))
