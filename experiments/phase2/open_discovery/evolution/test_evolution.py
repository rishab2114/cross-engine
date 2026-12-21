import json
import random
import sqlite3

import pytest
import spacy

from controls import bounded, car
from episodes import arc, choose, compile_policy, segmented
from knowledge import Functional, frames, records
from self_study import check, find_sites, heapq


def test_controls():
    for f in (car, arc, segmented, compile_policy(("recent",))):
        assert f([1, 2, 1, 2, 1], 2) == 2
        assert f([1, 2, 1, 2, 1], 1) == 5
        rng = random.Random(31)
        for c in (1, 2, 4, 10):
            keys = [rng.randrange(15) for _ in range(1000)]
            assert len(set(keys)) <= f(keys, c) <= len(keys)


def test_program():
    for bad in [(), ("code",), ("popular", "popular"), ('eval("x")',)]:
        with pytest.raises(ValueError):
            compile_policy(bad)
    rng = random.Random(42)
    seq = [rng.randrange(10) for i in range(300)]
    assert bounded(seq, 5, ("recent",)) == compile_policy(("recent",))(seq, 5)


def test_persistence(tmp_path):
    p = tmp_path / "history.db"
    db = sqlite3.connect(p)
    db.execute("create table attempts(source,episode,policy,misses)")
    db.executemany(
        "insert into attempts values(?,?,?,?)",
        [
            ("a", 0, "recent", 10),
            ("a", 0, "fade", 4),
            ("a", 1, "fade", 1000),
            ("a", 1, "recent", 1),
        ],
    )
    db.commit()
    db.close()
    with sqlite3.connect(p) as db:
        assert choose(db, "a", ["recent", "fade"], 1) == "fade"
        assert choose(db, "a", ["recent", "fade"], 2) == "recent"
        assert choose(db, "b", ["recent", "fade"], 2) == "recent"


def test_source():
    assert not find_sites("def f(x): return sorted(x)[2:5]")
    assert check(heapq.nsmallest)[0] and not check(heapq.nlargest)[0]


def test_roles(tmp_path):
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    examples = [
        "The manager approved the order.",
        "The order was approved by the manager.",
        "The manager did not approve the order.",
    ]
    paths = [tmp_path / ("events." + s) for s in ("csv", "jsonl", "json", "tsv")]
    data = [dict(text=t) for t in examples]
    for p in paths:
        p.write_text(
            {".json": json.dumps(data), ".jsonl": "\n".join(map(json.dumps, data))}.get(
                p.suffix, "text\n" + "\n".join(examples)
            )
        )
        atoms = list(records(p))
        for a in atoms:
            a["frames"] = list(frames(nlp(a["text"])))
            f = a["frames"][0]
            assert (
                f["agent"][0]["lemma"] == "manager"
                and f["affected"][0]["lemma"] == "order"
            )
        assert atoms[2]["frames"][0]["qualifiers"]
        idx = Functional(atoms)
        assert len(idx.rank("agent_manager", "roles")) == 3
        assert len(idx.rank("approve", "operation")) == 3
