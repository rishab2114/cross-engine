import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).parents[1] / "experiments/human_check"))
import build, score


def _items():
    out = []
    for (w, s), n in build.SIZES.items():
        out += [{"item": f"{w}{s}{i}", "window": w, "stratum": s} for i in range(n)]
    return out, {k: 100 for k in build.SIZES}


def test_stratum_separates_the_reasons_rules_disagree():
    f = {"A": "match", "A_paper": "W1", "J1": {"match": True, "paper_id": "W1", "quote_ok": True}}
    assert build.stratum(f) == "both_same"
    assert build.stratum({**f, "J1": {"match": False}}) == "j1_no"
    assert build.stratum({**f, "J1": {"match": True, "paper_id": "W2", "quote_ok": True}}) == "other_paper"
    assert build.stratum({"A": "match", "A_paper": "W1"}) is None


def test_readings_and_weights():
    items, pools = _items()
    yes = score.score(items, pools, {i["item"]: "yes" for i in items})
    assert yes["pre2020_weighted_yes_share"] == 1 and "primary rule" in yes["reading"]
    split = score.score(items, pools, {i["item"]: "yes" if i["stratum"] == "both_same" else "no" for i in items})
    assert split["pre2020_weighted_yes_share"] == pytest.approx(1 / 3) and "strict rule" in split["reading"]
    assert score.score(items, pools, {items[0]["item"]: "yes"})["reading"] == "incomplete"
    with pytest.raises(ValueError):
        score.score(items, pools, {"nope": "yes"})
    assert score.kappa({"a": "yes", "b": "no"}, {"a": "yes", "b": "no"})["kappa"] == 1
