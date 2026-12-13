import json
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from direction import analyze, check, annotate, find_chains


@pytest.fixture
def model():
    pytest.importorskip("en_core_web_sm")


def test_same_resource_both_edges():
    def resource(role, key):
        return dict(role=role, key=key, review=None)

    r = check(
        [
            [resource("need", "red map")],
            [resource("output", "red map"), resource("output", "blue map")],
            [resource("input", "blue map")],
        ]
    )
    assert not r["shared_resources"] and not r["missing"]


def test_lexicon_direction_and_offsets(model):
    text = "We incorporate the sentiment knowledge extracted from sentiment lexicons."
    roles = analyze(text)
    assert any(
        r["role"] == "input" and r["phrase"] == "sentiment lexicons" for r in roles
    )
    assert any(
        r["role"] == "output" and r["phrase"] == "sentiment knowledge" for r in roles
    )
    assert not any(r["role"] == "output" and "lexicon" in r["phrase"] for r in roles)
    for r in roles:
        start, end = r["offsets"]
        assert text[start:end] == r["phrase"]


def test_chains(model):
    cases = json.loads(Path(__file__).with_name("direction_cases.json").read_text())
    docs = [dict(work=str(i), text=t) for i, t in enumerate(cases[0][:3])]
    assert [c["path"] for c in find_chains(docs, [0])] == [[0, 1, 2]]
    docs[2]["work"] = "1"
    assert not list(find_chains(docs, [0]))


def test_unresolved_is_preserved(model):
    a = dict(
        operator="complement",
        sources=[
            dict(text=t)
            for t in (
                "Our solver needs velocity estimates.",
                "We may generate velocity estimates.",
                "Our method uses velocity estimates.",
            )
        ],
    )
    result = annotate(a)
    assert len(result["sources"]) == 3
    assert result["direction_check"]["status"] == "unresolved"


def test_passive_and_nominal(model):
    assert (
        analyze("Boundary conditions are computed by the model.")[0]["role"] == "output"
    )
    assert not analyze("Our generation model is fast.")
