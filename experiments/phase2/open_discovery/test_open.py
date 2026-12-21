import pytest

from cache_lab import compile_portfolio, simulate, trace
from discover import Index, atom, explore, files


def test_trace():
    assert trace("shift", 7) == trace("shift", 7)
    assert trace("shift", 7) != trace("shift", 9)
    with pytest.raises(ValueError):
        simulate([], ("cost",), 0)


def test_cache():
    r = [(0, 10), (1, 1), (2, 1), (0, 10)]
    assert simulate(r, ("cost",), 2) == (12, 3)
    assert simulate(r, ("recent",), 2) == (22, 4)
    assert simulate(r, ("fifo",), 2) == (22, 4)
    assert simulate(r, ["fifo"], 2) == (22, 4)
    assert simulate(r, ("cost",), 1) == (22, 4)


def test_optional():
    a = [
        atom("cluster", str(i), "method using cache memory " + w)
        for i, w in enumerate(["eviction", "aging", "frequency"])
    ]
    a.append(atom("memory", "log", "cache eviction failed"))
    official = {"top_k_sequences": [dict(cluster_ids=[0, 1, 2], rank_fused=1)]}
    first = explore(Index(a), official)
    assert first == explore(Index(a[::-1]), official)
    second = explore(Index(a), official, "frequency")
    assert [p["ids"] for p in first] == [p["ids"] for p in second]
    assert {p["mode"] for p in first} == {"gap", "alien", "random"}


def test_evidence():
    a = atom("x", "source", "cache eviction with recency and frequency")
    evidence, candidates = compile_portfolio([a])
    assert ("popular", "recent") in candidates
    start, end = evidence["recent"][0]["span"]
    assert a["text"][start:end] == "recency"
    assert not compile_portfolio([atom("x", "other", "color frequency")])[0]


def test_read_only(tmp_path):
    p = tmp_path / "code.py"
    p.write_text('raise Exception()\ndef demo():\n    """Cache entries."""')
    assert list(files(p))[0]["text"] == "Cache entries."


def test_online_prefix():
    from online import POLICIES, episode

    req = trace("shift", 99, 110)
    seq = list(episode(req))
    assert seq[:65] == list(episode(req[:65]))
    for i, p in enumerate(POLICIES, 1):
        assert tuple(map(sum, zip(*(r[i] for r in seq)))) == simulate(req, p)
