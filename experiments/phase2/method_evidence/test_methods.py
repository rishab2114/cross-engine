import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from methods import ROOT, compare, extract
from probe import distance_features


def test_missing_is_unknown():
    assert compare({}, {"word_input"})["interface"] == "unknown"
    assert (
        compare({"word_output", "sentence_output"}, {"word_input"})["interface"]
        == "unknown"
    )
    assert not extract("We do not train word embeddings.", {"a": [1, 1]})


def test_scope_and_compatibility():
    raw = "We train word embeddings.\nWe use a lexicon as our dictionary corpus."
    first = extract(raw, {"train": [1, 1]})
    both = extract(raw, {"train": [1, 1], "resources": [2, 2]})
    target = {"resource_control", "word_input"}
    assert not compare(first, target)["extra_resource_review"]
    assert compare(both, target)["extra_resource_review"]
    assert both["dictionary_input"][0]["section"] == "resources"
    with pytest.raises(ValueError):
        extract(raw, {"bad": [1, 3]})


def test_width():
    for d in (2, 4):
        space = {"x": np.ones(d)}
        assert distance_features(space, ["x"], ["x"]) == pytest.approx([1, 0])
    with pytest.raises(ValueError):
        distance_features({"x": np.ones(2), "y": np.ones(3)}, ["x"], ["y"])


def test_incomplete():
    for space in [{}, {"x": np.zeros(2)}, {"x": np.array([np.nan])}]:
        with pytest.raises(ValueError):
            distance_features(space, ["x"], ["x"])


def test_controls():
    rows = json.loads((ROOT / "evidence.json").read_text())
    assert rows["chen"]["transfer"]["extra_resource_review"]
    assert "different interface" in rows["sbert"]["transfer"]["interface"]
    assert "glove_use" in rows["kenter"]["methods"]["evidence"]
