import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from expand import partition, group, intervals, model, compare, ARMS

sys.path.pop(0)


def test_group_no_leakage():
    data = {i: ([float(i // 2), 1.0, 2.0], float(i)) for i in range(5400)}
    c, t = partition(data)
    assert (len(c), len(t)) == (2560, 280)
    key = lambda i: group(data[i][0])
    assert len(set(map(key, c))) == len(c)
    assert not set(map(key, c)) & set(map(key, t))
    assert partition({i: (x, 100000 - y) for i, (x, y) in data.items()}) == (c, t)


def test_joint_resampling_keeps_group_sizes():
    # In every group the sum is zero. Sampling individual rows would give a nonzero interval.
    d = np.array([[1.0, -1.0, 2.0, 2.0, -4.0]] * 4)
    ci = intervals(d, np.array([0, 0, 1, 1, 1]), B=105)
    assert all(np.allclose(v, [0.0, 0.0]) for v in ci.values())
    assert np.allclose(
        intervals(d + 3, np.array([0, 0, 1, 1, 1]), B=105)["joint"], [3.0, 3.0]
    )


def test_exact_cubic_recovery():
    x = np.random.default_rng(8).uniform(1.0, 4.0, (17, 3))
    y = 3 * x[:, 0] ** 2 * x[:, 2]
    mat, _ = model(list(zip(x[:8], y[:8])), x[8:], [2, 0, 1], [0, 0, 0])
    for a in ["transfer", "target_only", "cubic", "degree_transfer"]:
        assert np.allclose(mat[ARMS.index(a)], y[8:])
    assert np.array_equal(mat[ARMS.index("mean")], mat[ARMS.index("shuffled")])


def test_tie_rule():
    r = compare(np.array([-1.0, -1e-12, 0, 1e-12, 1.0]))
    assert [r[k] for k in ["wins", "ties", "losses"]] == [1, 3, 1]


def test_paired_receipt():
    root = Path(__file__).parent / "locked"
    rows = json.loads((root / "paired.json").read_text())
    report = json.loads((root / "results.json").read_text())
    diffs = np.array([r["transfer"] - r["cubic"] for r in rows])
    assert len(rows) == 320
    for k, v in compare(diffs).items():
        assert np.isclose(report["budgets"]["8"]["cubic"][k], v)
    assert report["primary"]["identical"] == compare(diffs)["ties"]
