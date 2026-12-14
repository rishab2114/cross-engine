import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from preflight import Proposal, advise


def proposal():
    return Proposal("a", "b", "c", "d", "e", "f", "g")


def test_missing_and_insufficient():
    assert "evidence" in advise(
        replace(proposal(), evidence=""), exposed=10, positive=5, changed=3
    )
    assert "diagnostic" in advise(proposal(), exposed=4, positive=4, changed=3)
    assert "diagnostic" in advise(proposal(), exposed=0, positive=0, changed=0)


def test_claim_consistency():
    p = replace(proposal(), invariant_reason="commutativity")
    assert "defer" in advise(p, exposed=9, positive=4, changed=0)
    with pytest.raises(ValueError):
        advise(p, exposed=9, positive=4, changed=1)
    with pytest.raises(ValueError):
        advise(proposal(), exposed=2, positive=3, changed=2)


def test_sensitivity_is_insufficient():
    opts = {"exposed": 10, "positive": 4, "changed": 5}
    assert "uncertain" in advise(proposal(), **opts, delta_interval=[-0.01, 0.05])
    assert "simpler" in advise(proposal(), **opts, delta_interval=[-0.1, -0.01])
    assert "replication" in advise(proposal(), **opts, delta_interval=[0.01, 0.1])


def test_invariants_and_multisets():
    pytest.importorskip("gensim")
    from study import collisions, evaluate, sanity

    assert sanity() < 1e-12
    assert collisions([(["a", "a", "b"], ["a", "b", "b"], 0)]) == []
    assert evaluate([])["arms"]["ordered"]["auc"] is None


def test_ambiguity():
    pytest.importorskip("gensim")
    pytest.importorskip("duckdb")
    from counterexamples import minimal

    rows = list(minimal())
    assert len({tuple(x["position_scores"].values()) for x in rows}) == 1
    assert len({x["movement"] for x in rows}) == 1
    assert {x["paraphrase"] for x in rows} == {True, False}


def test_review_preserves_input():
    from preflight import review

    x = {
        "id": "alternate",
        "proposal": {},
        "diagnostic": {"positive": 1, "changed": 2, "exposed": 4},
    }
    y = review(x)
    assert "evidence" in y["advice"] and y["id"] == "alternate"
    assert "advice" not in x


def test_ties():
    pytest.importorskip("duckdb")
    pytest.importorskip("gensim")
    pytest.importorskip("spacy")
    from roles import rank_pairs

    assert rank_pairs([1, 2, 1, 1], [1, 0, 1, 2]) == [0, 2, 0, 1]
