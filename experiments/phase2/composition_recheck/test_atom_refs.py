import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from atom_refs import FIELDS, digest, inventory, jobs, read
from ref_review import evaluate, export, resolve

sys.path.pop(0)


@pytest.fixture(scope="module")
def cases():
    return {j["key"]: j for j in jobs()}


def test_identity(cases):
    abstracts = {
        p["id"]: p["abstract"] for q in read("design")["questions"] for p in q["papers"]
    }
    items = inventory()
    assert len({a["uid"] for a in items.values()}) == len(items) == 202
    for a in items.values():
        s = abstracts[a["work"]]
        assert s[a["start"] : a["end"]] == a["span"] and digest(s) == a["version"]
    assert len(cases) == len({j["id"] for j in cases.values()}) == 60
    assert sum(len(j["refs"]) for k, j in cases.items() if k.endswith("|base")) == 173
    for key, j in cases.items():
        for token, a in j["refs"].items():
            assert "(" + token + ' "' + a["span"] + '")' in j["prompt"]
        if key.endswith("|base"):
            repeat = cases[key[:-4] + "repeat"]
            swap = cases[key[:-4] + "swap"]
            assert repeat["prompt"] == j["prompt"] and repeat["seed"] != j["seed"]
            for tok in j["refs"].keys() & swap["refs"].keys():
                assert (j["refs"][tok]["uid"] == swap["refs"][tok]["uid"]) == (
                    tok[0] != "A"
                )


def answer(d="A1", t="B1"):
    p = dict.fromkeys(FIELDS, "unverified")
    return json.dumps(dict(p, donor=d, target=t, direction="increase"))


def test_resolution(cases):
    j = cases["econ04|refs|base"]
    assert resolve(j, answer())["state"] == "distinct"
    assert resolve(j, answer(t="A2"))["state"] == "same_work"
    assert resolve(j, answer(t="X1"))["state"] == "unavailable_pointer"
    assert resolve(j, '{"abstain":"unknown"}')["state"] == "abstained"
    assert resolve(j, '{"abstain":"unknown","abstain":"x"}')["state"] == "invalid_json"
    assert resolve(j, "[]")["state"] == "invalid_shape"
    assert resolve(j, "{}")["state"] == "incomplete"


def test_swapped_alias(cases, tmp_path):
    rows = [
        dict(
            id=cases["econ04|refs|" + v]["id"],
            answer=answer(),
            model_sha256="fixture",
            stop="stop",
        )
        for v in ("base", "repeat", "swap")
    ]
    r = evaluate(rows)
    assert r["triples"][0]["repeat_pair_same"] and not r["triples"][0]["swap_pair_same"]
    with pytest.raises(ValueError):
        evaluate(rows * 2)
    with pytest.raises(KeyError):
        evaluate([dict(rows[0], id="unknown")])
    with pytest.raises(ValueError):
        evaluate(rows[:2] + [dict(rows[-1], model_sha256="other")])
    for i, row in enumerate(rows):
        (tmp_path / f"{i}.json").write_text(json.dumps(row))
    out = tmp_path / "out"
    export(tmp_path, out)
    sheets = json.loads((out / "review.json").read_text())
    assert len(sheets) == 3 and all(
        set(s) == {"code", "answer", "sources", "ratings"} for s in sheets
    )
    assert evaluate(json.loads((out / "responses.json").read_text())) == r
