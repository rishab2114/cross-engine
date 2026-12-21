import numpy as np
import pytest

from evaluate_joint import offsets, project
from joint import A, Joint, P, Q, tags, unpack
from verify import check


def test_boundaries():
    items = sorted([(A, 0, 2), (P, 2, 3), (Q, 1, 4), (A, 3, 4)])
    assert unpack(tags(items, 4).numpy()) == items
    assert offsets(["air", "air", "."], " air  air.") == [(1, 4), (6, 9), (9, 10)]
    with pytest.raises(ValueError):
        offsets(["air"], "airs")
    with pytest.raises(ValueError):
        project((Q, -1, 1), [(0, 1)])


def test_slots():
    net = Joint().eval()
    x = np.zeros((4, 96), dtype="float32")
    items = [(A, 0, 1), (A, 1, 2), (P, 2, 3), (Q, 3, 4)]
    for i in range(4):
        assert not net.decode(x, items[:i] + items[i + 1 :])[2]
    a, p, b, q = next(iter(net.decode(x, items)[2]))
    assert a != b and {a, p, b, q} == set(items)
    assert not net.decode(x, [])[2]


def test_check():
    d = dict(
        text="A raises B indoors",
        tokens=["A", "raises", "B", "indoors"],
        entities=[dict(type=k, start=i, end=i + 1) for i, k in enumerate([A, P, A, Q])],
        relations=[
            dict(head=1, tail=i, type=t)
            for i, t in [(0, "arg0"), (2, "arg1"), (3, "modifier")]
        ],
    )
    c = [(A, 0, 1), (P, 2, 8), (A, 9, 10), (Q, 11, 18)]
    r = dict(generated_scope=[c], generated=[], agreed=[], exact=[c])
    assert check(d, r)["generated_scope_correct"] == 1
    c[0], c[2] = c[2], c[0]
    with pytest.raises(ValueError):
        check(d, r)
    c[3] = (Q, 11, 19)
    with pytest.raises(ValueError):
        check(d, r)
