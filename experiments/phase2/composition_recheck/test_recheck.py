import ast
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assess
import packets
import robustness

sys.path.pop(0)


@pytest.fixture(scope="module")
def jobs():
    return packets.build()


def test_packets(jobs, tmp_path):
    assert len(jobs) == len(set(j["id"] for j in jobs)) == 240
    rows = {j["key"]: j for j in jobs}
    atoms = packets.read("atoms_2b")
    for key, j in rows.items():
        assert "-2.5 %" not in j["prompt"]
        assert assess.check(j, "{}")["state"] == "incomplete"
        q, a, v = key.split("|")
        if v == "base":
            r = rows[f"{q}|{a}|repeat"]
            assert r["prompt"] == j["prompt"] and r["seed"] != j["seed"]
        if a == "whole":
            assert len(j["evidence"]) <= min(2500, len(rows[f"{q}|A|{v}"]["evidence"]))
            for line, k, selection in zip(
                j["evidence"].splitlines(), j["source_ids"], j["selected"], strict=True
            ):
                assert all(atoms[k][i]["span"] in line for i in selection)
    packets.export(tmp_path / "jobs")
    files = list((tmp_path / "jobs/requests").glob("*.json"))
    assert len(files) == 240 and all(
        set(json.loads(p.read_text())) == {"id", "prompt", "seed"} for p in files
    )


def test_numeric(monkeypatch):
    q = "The change was −3 mg [2] and 4 kg/day."
    monkeypatch.setattr(
        assess, "papers", lambda: {1: {"abstract": q}, 2: {"abstract": "different"}}
    )

    def check(value, n=1):
        return assess.literal(dict(slot=n, quote=q, quantity=value), [q, q], [1, 2])

    assert check("-3.0 mg")
    assert not any(check(s) for s in ["3 mg", "-3 kg", "2", "4 kg", "3mg", "2 mg"])
    assert not check("-3 mg", 2) and not check("-3 mg", True)


def test_calibration(jobs):
    js = [j for j in jobs if j["key"].startswith("econ04|A|")]
    data = dict.fromkeys(assess.FIELDS, "some text")
    data.update(
        output=dict(slot=1, quote="not an authentic quotation"),
        input=dict(slot=2, quote="also an invented quote"),
        claims=[],
        direction="increase",
        size=None,
    )
    replies = [
        dict(
            id=j["id"],
            answer=json.dumps(
                {
                    **data,
                    "direction": "decrease"
                    if j["key"].endswith("swap")
                    else "increase",
                }
            ),
        )
        for j in js
    ]
    r = assess.summarize(js, replies)
    assert r["by_arm"]["A"]["mean_excess"] == 0.25
    assert not any(x["two_distinct_quotes"] for x in r["rows"].values())
    assert assess.summarize(js, replies[:2])["by_arm"]["A"]["mean_excess"] is None
    with pytest.raises(ValueError):
        assess.summarize(js, replies * 2)
    assert assess.check(js[0], "{")["state"] == "invalid_json"
    assert assess.check(js[0], '{"abstain":"missing"}')["state"] == "abstained"


def test_sensitivity():
    r = robustness.synthetic()
    assert r["p"] < 0.05 < r["count_p"]
    for x in [[0.10000001], [float("nan")], [-1], []]:
        with pytest.raises(ValueError):
            robustness.integer_counts(x, 10)
    with pytest.raises(ValueError):
        robustness.paired([0.2], [0.1, 0.3], 10)
    assert robustness.paired([0.1], [0.1], 10)["count_p"] == 1
    result = dict(
        primary_G_vs_R=dict(p=0.04),
        key_secondary={},
        other_secondary={"x": dict(p=0.01, p_holm=0.06)},
        integer_count_sensitivity={
            "G_vs_R": dict(p=0.06),
            "x": dict(p=0.01, p_holm=0.07),
        },
    )
    assert [r["decision_changes"] for r in robustness.table(result)] == [True, False]


@pytest.mark.parametrize("value", ["false", None, 0, False, True])
def test_actual_label_body(value, tmp_path):
    # Compile only the pinned function to isolate its real branching from imports and study I/O.
    src = HERE.parents[2] / "src/discovery/study.py"
    node = next(
        n
        for n in ast.parse(src.read_text()).body
        if isinstance(n, ast.FunctionDef) and n.name == "label_ideas"
    )
    windows = ["pre2020", "post2019"]
    env = dict(
        DATA=tmp_path,
        WINDOWS=windows,
        idea_pair=lambda r: ("a", "b"),
        pair_key=lambda *a: "k",
        read_jsonl=lambda p: [{}],
        write_jsonl=lambda *a: None,
        jload=lambda p: {
            "k": {w: dict(count=1, candidates=["paper"]) for w in windows}
        },
        collect_judgments=lambda k: {
            "k": {"pre2020": {"match": False}, "post2019": {"match": value}}
        },
    )
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(src), "exec"), env)
    if type(value) is bool:
        assert env["label_ideas"]("fixture")[0]["hit"] is value
    else:
        with pytest.raises(ValueError, match="non-boolean"):
            env["label_ideas"]("fixture")


def test_misattribution(monkeypatch):
    q = "An adaptive controller updates prices."
    monkeypatch.setattr(
        assess,
        "papers",
        lambda: {i: {"abstract": q if i == 1 else "unrelated"} for i in range(1, 6)},
    )
    job = dict(
        source_ids=list(range(1, 6)),
        evidence="\n".join(
            f"[{i}] " + (q if i == 1 else "unrelated") for i in range(1, 6)
        ),
    )
    r = assess.check(
        job, json.dumps(dict(output=dict(slot=1, quote=q), input=dict(slot=2, quote=q)))
    )
    assert not r["two_distinct_quotes"]
    assert r["attribution"]["input"] == dict(declared=2, verbatim_slots=[1])
