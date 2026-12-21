import pytest

from lab import identify, lab
from learn_checked import better, checked, mask, reference, spans


def test_sim():
    docs, report = lab()
    assert {k: r["law"] for k, r in report.items()} == dict(
        lamp="inverse_square", spring="linear", cart="inverse", filter="attenuation"
    )
    for d in docs:
        p, x, y, q = spans(d)
        assert (p, x, "arg0") in reference(d) and (p, y, "arg1") in reference(d)
        assert (x[1] > y[1]) == ("by" in d["tokens"])
    with pytest.raises(ValueError):
        identify(lambda x: x**3)


def test_mask():
    assert mask(["a", "b", "c"], 1) == mask(["a", "x", "c"], 1)


def test_policy(tmp_path):
    def s(a, b, c):
        return dict(qualified=[a], triples=[b], spans=[c])

    assert not better(s(0.6, 0.4, 0.7), s(0.5, 0.5, 0.5))
    assert better(s(0.6, 0.5, 0.5), s(0.5, 0.5, 0.5))
    f = tmp_path / "feedback"
    f.write_text("[]")
    with pytest.raises(ValueError):
        checked(f, "wrong")
