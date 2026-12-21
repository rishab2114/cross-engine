import json

import pytest

from everyday import Memory, answer
from learn import teach


def known():
    m = Memory()
    for name, place in [("May", "lake"), ("Tai", "studio")]:
        m.observe(
            [(1, f"{name} entered the {place}.")], f"Where is {name}?", place, "checked"
        )
    return m


def test_minimum():
    m = Memory()
    l = [(1, "Kai entered the room.")]
    m.observe(l, "Where is Kai?", "room", "checked")
    m.observe([(22, "KAI entered the room.")], "where is kai?", "room", "checked")
    assert not m.lexicon()
    with pytest.raises(ValueError):
        m.observe(l, "Where is Kai?", "hall", "checked")
    with pytest.raises(ValueError):
        m.observe(l, "Where is Kai?", "room", "prediction")


def test_dispute():
    m = known()
    prior = Memory.restore(json.loads(json.dumps(m.snapshot())))
    m.observe([(1, "Mae entered the attic.")], "Is Mae in the attic?", "no", "checked")
    assert not m.lexicon() and prior.lexicon() == {"entered": "move"}


def test_unseen():
    m = known()
    for event in (
        "Noa explored the park.",
        "Noa might enter the hall.",
        "The weather is fine.",
    ):
        assert answer([(1, event)], "Where is Noa?", m.lexicon())["answer"] == "unknown"


def test_held():
    m = known()
    for name, x in [("Max", "book"), ("Zoe", "cup")]:
        l = [(1, f"{name} lifted the {x}.")]
        q = f"What is {name} carrying?"
        m.observe(l, q, x, "checked")
        m.observe(l + [(2, f"{name} placed down the {x}.")], q, "nothing", "checked")
    story = list(
        enumerate(
            [
                "Nia entered the museum.",
                "Nia lifted the box.",
                "She entered the hotel.",
                "She placed down the box.",
                "She entered the park.",
            ],
            1,
        )
    )
    assert answer(story, "Where is the box?", m.lexicon())["answer"] == "hotel"
    assert (
        answer(story, "Where was the box before the hotel?", m.lexicon())["answer"]
        == "museum"
    )


def test_negation():
    a = {"is not in": "exclude"}
    lines = [(1, "Joe is not in the school.")]
    assert answer(lines, "Is Joe in the school?", a)["answer"] == "no"
    assert answer(lines, "Is Joe in the mall?", a)["answer"] == "unknown"


def test_group():
    story = [(2, "Kai and Ana entered the hall."), (4, "Then they entered the room.")]
    assert answer(story, "Where is Kai?", known().lexicon())["evidence"] == [2, 4]
    assert answer(story, "Where is Ana?", known().lexicon())["answer"] == "room"
    assert (
        answer([(4, story[1][1])], "Where is Ana?", known().lexicon())["answer"]
        == "unknown"
    )


def test_active():
    m = Memory()
    ds = [
        ([(1, f"{x} entered the park.")], f"Where is {x}?", "park", None)
        for x in ["a", "b", "c"]
    ]
    assert teach(m, [ds])[0] == [2]


def test_separate_snapshots():
    m = known()
    s = m.snapshot()
    restored = Memory.restore(s)
    restored.observe(
        [(1, "X entered the field.")], "Is X in the field?", "no", "checked"
    )
    assert restored.lexicon() == {}
    assert m.snapshot() == s
    assert Memory.restore(s).lexicon() == m.lexicon()
    m.observe([(1, "Y entered the yard.")], "Where is Y?", "yard", "checked")
    assert len(s["receipts"]) == 2
