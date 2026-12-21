import json
from pathlib import Path

import pytest

from apply import aligned, project
from evidence import rank
from learner import ancestors, frames, load
from transfer import choose, pooling


def test_qualification_scope():
    a = ("factor", 0, 1)
    p = ("association", 1, 2)
    b = ("factor", 2, 3)
    q = ("qualifier", 3, 5)
    edges = {(p, a, "arg0"), (p, b, "arg1")}
    assert not frames(edges | {(("association", 6, 7), q, "modifier")})["qualified"]
    f = frames(edges | {(p, q, "modifier")})
    assert f["qualified"] == {(a, p, b, q)}
    assert not frames({(p, a, "arg1"), (p, b, "arg1")})["triples"]
    x = project(f, [(1, 2), (3, 6), (7, 8), (9, 10), (11, 12)])
    assert x["qualified"][0][-1] == ["qualifier", 9, 12]
    assert not aligned([6, 9], x["qualified"])
    assert len(aligned([4, 6], x["qualified"])) == 1


def test_cycle():
    assert ancestors([["a", "", "", 1], ["b", "", "", 0]], 0) == [0, 1]


def test_reject_cache(tmp_path):
    p = tmp_path / "data"
    q = tmp_path / "cache"
    p.write_text("[]")
    q.write_text('{"source":"other","rows":[]}')
    with pytest.raises(ValueError):
        load(p, q)


def test_selection():
    samples = [{"x", "y"}, {"x"}, {"y"}]
    assert choose(samples) == {"x", "y"}
    assert choose([set(), set(), {"a"}]) == set()
    assert pooling([{"a"}, {"b"}, {"c"}]) == set()
    assert choose(samples) in samples


def test_rank():
    x = dict(id=1, agreement=2, typed=1, coverage=0.1)
    assert rank(x) < rank(dict(x, agreement=1, coverage=0.9))
    assert rank(x) == rank(dict(x, gold=True))


def test_receipts():
    root = Path(__file__).parent
    a = json.loads((root / "audit/metrics.json").read_text())["tasks"]
    b = json.loads((root / "experiment/results.json").read_text())["tasks"]
    for k in b:
        assert a[k]["hybrid"] == b[k]["single"]
    assert a["qualifier"]["original"]["correct"] == 3
    assert a["triples"]["original"]["correct"] == 19
