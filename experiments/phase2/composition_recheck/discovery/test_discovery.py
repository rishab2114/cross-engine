import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pytest

from challenge import fit, grid, group, mapped, predict, score, split
from holdout import fingerprint
from worlds import case, run, solve

sys.path.pop(0)


def test_split_groups():
    data = {i: ([float(i // 2), 1.0], i + 1) for i in range(40)}
    train, test = split(data)
    assert len(train) == 8 and len(test) == 24
    assert not {group(data[i][0]) for i in train} & {group(data[i][0]) for i in test}
    assert split({i: (x, -1) for i, (x, y) in data.items()}) == (train, test)


def test_symbolic():
    rng = np.random.default_rng(3)
    x = rng.normal(size=(50, 3))
    assert fit(x, x @ [0, 1, 2] + 12, grid(3))[0]["powers"] == [0, 1, 2]
    assert len(mapped([2, 0, 1], 3)) == 6
    assert set(mapped([2, 0, 1], 2)) == {(3, 0), (2, 1), (1, 2), (0, 3)}
    assert set(mapped([0, 0, 0], 3)) == {(0, 0, 0)}


def test_units():
    rng = np.random.default_rng(5)
    x = rng.uniform(1, 3, size=(12, 2))
    y = x[:, 0] ** 2 * x[:, 1]

    def transfer(x, y):
        return predict(x[:8], y[:8], x[8:], [2, 0, 1], [0, 0, 0])["forecasts"][
            "transfer"
        ]

    assert np.allclose(transfer(x, y), y[8:])
    assert np.allclose(transfer(x * [2, 0.1], y * 5), 5 * y[8:])


def test_prediction_integrity(tmp_path):
    (tmp_path / "hashes.json").write_text(json.dumps({"predictions.json": "fake"}))
    (tmp_path / "predictions.json").write_text("[]")
    with pytest.raises(ValueError, match="changed predictions"):
        score(tmp_path, tmp_path)
    assert fingerprint({"x": [1]}) != fingerprint({"x": [2]})


def test_worlds():
    r = run()
    assert len(r["rows"]) == 60
    assert r["checks"]["m1"] == dict(joint=12, conflict=12, missing=12)
    assert all(
        row["conditional"] == int(row["expected"] is not None) for row in r["rows"]
    )
    assert all(row["portfolio"] > 0 for row in r["rows"])
    ps, q, _ = case(0, "original")
    assert solve(list(reversed(ps)), q)["m1"] == "1/900"
