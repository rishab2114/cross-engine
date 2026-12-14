import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "m1")]
from repair import sentence_bounds, window


def test_local():
    s = [["a", "b"], ["c", "d", "e", "f"]]
    assert sentence_bounds(s) == [(0, 2)] * 2 + [(2, 6)] * 4
    for lo, hi in set(sentence_bounds(s)):
        for a in range(lo, hi):
            for b in range(a, hi):
                choices = window(a, b, lo, hi)
                assert (a, b) in choices
                assert all(
                    lo <= i <= j < hi
                    and i <= b
                    and j >= a
                    and abs(a - i) + abs(b - j) <= 2
                    for i, j in choices
                )


def test_preserved():
    data = json.loads((HERE / "outcomes.json").read_text())
    assert data["references"] == 214
    assert data["1"]["totals"]["original"][2:] == [3888, 45, 91, 10]
    assert data["1"]["totals"]["original"] == data["4"]["totals"]["original"]
    for key in ("1", "4"):
        check(data[key], 50)


def check(run, n):
    assert len(run["by_document"]) == n
    for r in run["by_document"]:
        assert len({stats[4] for stats in r.values()}) == 1
        assert r["expanded"][:5] == r["joint"][:5]
        assert r["expanded"][3] >= r["original"][3]
        for spans, correct, pairs, reachable, predicted, hits in r.values():
            assert spans >= correct and pairs >= reachable >= hits and predicted >= hits
    for name, totals in run["totals"].items():
        assert [sum(r[name][i] for r in run["by_document"]) for i in range(6)] == totals


def test_transfer():
    data = json.loads((HERE / "external.json").read_text())
    assert data["references"] == 3451
    check(data, 106)


def test_restricted():
    runs = json.loads((HERE / "restricted.json").read_text())
    for key, count, correct in (("dev", 91, 10), ("external", 1935, 104)):
        run = runs[key]
        assert run["totals"][0] == count
        assert run["totals"][2] == correct
        for n, changed, before, after, gain, loss in run["rows"]:
            assert after - before == gain - loss
            assert max(gain, loss) <= changed <= n
