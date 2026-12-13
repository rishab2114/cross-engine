import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from automatic import sections
from bridge import vector_hits
from inspect_methods import extract
from scoped import enrich


def test_reference_stop():
    sections_found = list(
        sections(
            "3 Methods\n\nWe trained for 20 epochs on new data.\nReferences\nWe trained for 100 epochs."
        )
    )
    assert len(sections_found) == 1
    assert sections_found[0][2]


def test_units():
    x = enrich("For visualization, we filtered the signals at 35–350 Hz.")
    assert x["owner"] == "visualization only"
    assert x["quantities"][0]["value"] == "35–350"
    assert x["quantities"][0]["unit"] == "Hz"
    for s in [
        "The tolerance was 10−5 eV.",
        "The length was 1013 km.",
        "The energy gradient is 0.007 eV/A.",
    ]:
        assert enrich(s)["review_notation"] and not enrich(s)["quantities"]


def test_variant():
    assert (
        enrich("We trained our base models for 100,000 steps.")["owner"]
        == "base models"
    )
    assert (
        enrich("We trained base models and big models for 100 steps.")["owner"]
        == "ambiguous"
    )
    assert enrich("We used a benchmark with 100 steps.")["owner"] == "unresolved"


def test_followup():
    rows = list(
        extract(
            "An ellipsis . . . example. For simplicity, we assume this map is bijective.\n\nA random forest averaged over 1000 trees."
        )
    )
    assert any("assumption" in x["tags"] for x in rows)
    assert rows[-1]["owner"] == "random forest"
    assert rows[-1]["counts"][0]["value"] == "1000"


def test_bridge():
    assert "word_output" in vector_hits("We train word embeddings using a corpus.")
    assert "word_output" not in vector_hits("We cannot train word embeddings.")


def test_update():
    pytest.importorskip("gensim")
    from transfer import update

    v = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, -1.0]])
    update(v, np.array([[0, 1]]), np.array([[2]]))
    assert v[0] @ v[1] > 0 and v[0] @ v[2] < 0


def test_matched_bootstrap():
    pytest.importorskip("gensim")
    from transfer import bootstrap

    pred = {
        key: [np.array([0, 1, 1, 1])]
        for key in ["list", "local", "plain", "shuffled", "dictionary"]
    }
    actual = bootstrap(np.array([1, 1, 1, 1]), pred)
    assert all(np.allclose(v, 0) for v in actual.values())
