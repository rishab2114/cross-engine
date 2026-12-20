import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enrich import audit_old, inventory, papers, propositions, read
from evaluate import paired, validation
from packets_v2 import packets
from structures import hints, search

sys.path.pop(0)


@pytest.fixture(scope="module")
def nlp():
    import spacy

    return spacy.load("en_core_web_sm", disable=["ner"])


def parse(nlp, s):
    return list(propositions(nlp(s), dict(abstract=s, id="fixture"), [], "test"))


def test_role(nlp):
    r = parse(nlp, "The model predicts traffic delays.")[0]
    assert hints(r) == ("output", "traffic delays")
    p = parse(nlp, "Traffic delays are estimated by a model.")[0]
    assert p["passive"] and hints(p)[1] == "Traffic delays"
    assert (
        parse(nlp, "The planner requires demand estimates.")[0]["proposed_role"]
        == "input"
    )


def test_modal(nlp):
    r = parse(nlp, "Prior studies suggest that congestion may not reduce costs.")[0]
    assert r["negation_cues"] and r["modal_cues"] and r["attribution_review"]


def test_bad_offsets():
    s = list(inventory().values())[0]
    with pytest.raises(ValueError):
        audit_old([dict(s, end=0)], papers())


def test_prior_heads(nlp):
    rows = parse(nlp, "As an external factor, congestion leads to higher costs.")
    r = next(x for x in rows if x["lemma"] == "lead")
    assert r["complement"]["text"] == "higher costs"


def test_order(nlp):
    docs = papers()
    q = read("design")["questions"][0]
    rows = [
        r for p in q["papers"] for r in propositions(nlp(p["abstract"]), p, [], "test")
    ]
    a = search(rows, q["text"])
    assert a["roles"] and {tuple(t["pair"]) for t in a["roles"]} == {
        tuple(t["pair"]) for t in a["context"]
    }
    packet = next(packets(rows, q, docs))
    random.Random(5).shuffle(rows)
    assert a == search(rows, q["text"])
    assert next(packets(rows, q, docs)) == packet
    with pytest.raises(ValueError):
        search(rows + [rows[0]], q["text"])
    validation(rows)
    with pytest.raises(ValueError):
        validation([dict(rows[0], subject=rows[0]["subject"] | dict(text="invented"))])


def test_incomplete():
    with pytest.raises(ValueError):
        paired([])
