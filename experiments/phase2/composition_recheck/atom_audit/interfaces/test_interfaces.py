import pytest

from interfaces import code, digest, infer, load, save, verify
from review import label, measure, score


def row(x, v, y, p="", passive=False):
    raw = " ".join(filter(None, [x, v, p, y]))

    def loc(s):
        i = raw.index(s)
        return dict(start=i, end=i + len(s), text=s)

    return dict(
        version=digest(raw),
        parent=loc(raw),
        predicate=loc(v),
        subject=loc(x),
        complement=loc(y),
        preposition=loc(p) if p else None,
        lemma=v,
        passive=passive,
        negation_cues=[],
        modal_cues=[],
        condition_cues=[],
        attribution_review=False,
        unresolved_reference=False,
    )


def test_direction():
    r = row("prices", "affect", "demand", "by", True)
    a = infer(r)
    assert a["kind"] == "influence" and a["spans"][0][0] > a["spans"][1][0]
    assert infer(row("prices", "affect", "demand", "in", True))["kind"] == "unknown"
    r = row("prices", "associate", "demand", "with", True)
    r["negation_cues"] = ["not"]
    assert infer(r)["kind"] == "association" and "negation_cues" in infer(r)["flags"]


def test_source():
    r = row("prices", "affect", "demand")
    verify(r, r["parent"]["text"])
    r["subject"]["text"] = "price"
    with pytest.raises(ValueError):
        verify(r, r["parent"]["text"])


@pytest.mark.parametrize(
    "x,v,y",
    [
        ("comparison of models", "improve", "demand"),
        ("it", "affect", "prices"),
        ("prices", "affect", "demand?"),
        ("we", "quantify", "amounts"),
    ],
)
def test_abstain(x, v, y):
    assert infer(row(x, v, y))["kind"] == "unknown"


def test_counts():
    s = measure(
        {"a": ("context", []), "b": ("input", [[0, 1]])},
        {"a": ("output", [[0, 1]]), "b": ("unknown", [])},
    )
    assert s["context_fpr"] == 1 and s["micro"]["recall"] == 0


def test_conflict(tmp_path):
    d = tmp_path
    card = dict(code=code("x"), abstract="A affects B", title="t", focus=[2, 9])
    save(d / "review.json", [card])
    save(
        d / "predictions.json", {"x": dict(kind="influence", spans=[[0, 1], [10, 11]])}
    )
    save(
        d / "counts.json",
        dict(total=1, digest=digest((d / "predictions.json").read_text())),
    )
    a = dict(
        card,
        kind="influence",
        spans=[[0, 1], [10, 11]],
        negated=False,
        uncertain=False,
        attribution="authors",
    )
    for k in ("A", "B", "C"):
        save(d / k, dict(reviewer=k, items=[dict(a, uncertain=k == "B")]))
    for change in (
        dict(spans=[[0, 1], [0, 1]]),
        dict(abstract="X"),
        dict(negated=None),
    ):
        with pytest.raises(ValueError):
            label(dict(a, **change), card)
    save(d / "dup", dict(reviewer="D", items=[a, a]))
    for other in ("A", "dup"):
        with pytest.raises(ValueError):
            score(d, d / "A", d / other, d / "bad")
    score(d, d / "A", d / "B", d / "conflict")
    assert load(d / "conflict")["items"] == [card]
    score(d, d / "A", d / "B", d / "report", d / "C")
    assert load(d / "report")["pairs"]["correct"] == 1
    (d / "predictions.json").write_text("{}")
    with pytest.raises(ValueError):
        score(d, d / "A", d / "B", d / "bad", d / "C")
