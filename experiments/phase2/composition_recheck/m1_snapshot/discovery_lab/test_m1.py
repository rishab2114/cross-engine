import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import duckdb
import pytest

from representation import Inventory, verify


def docs(*texts):
    return [
        {"id": str(i), "title": f"Work {i}", "abstract": s} for i, s in enumerate(texts)
    ]


def test_binding():
    a, b = docs("  First observation.  A = 3*B.", "A = 3*B.")
    a["passages"] = [
        {"section": "Methods", "subsection": "Setup", "text": "No change occurred."}
    ]
    inv = Inventory([a, b])
    assert len(inv.spans) == 4 and len(inv.transforms) == 1
    assert len(next(iter(inv.support.values()))) == 2
    first = list(inv.spans.values())[1]
    assert first.context[0] == "First observation." and first.start == 22
    with pytest.raises(ValueError):
        verify(first.model_copy(update={"start": 1}), a)
    with pytest.raises(ValueError):
        verify(first, dict(a, title="changed"))
    with duckdb.connect() as db:
        inv.store(db)
        assert db.execute("select count(*) from m1_links").fetchone() == (2,)


def test_uncertain():
    inv = Inventory(
        docs(
            "Heat does not increase demand.",
            "Heat may increase demand.",
            "Unexplained observation.",
        )
    )
    assert not inv.transforms and len(inv.spans) == 3


def test_zero_term_analogy():
    from alignment import Search

    data = Inventory(
        docs(
            "inventory[t+1] = inventory[t] + replenishment - demand.",
            "queue[t+1] = queue[t] + arrivals - processing.",
            "Temperature reduces flux.",
        )
    )
    ix = Search(data)
    key = next(iter(data.transforms))
    best = ix.analogies(key)[0]
    assert best["distortion"] == 0 and best["mapping"][2]["right"] == "processing"
    assert any(m["mapping"][1]["right"] == "processing" for m in best["alternatives"])
    assert all(
        r["score"] == 0 for r in ix.query("unrelated")["lexical"]["transformation"]
    )


def test_sign_and_behavior():
    from alignment import align

    a, b = Inventory(
        docs("height = 2*speed.", "level = -2*velocity.")
    ).transforms.values()
    pair = align(a, b)
    assert pair["distortion"] > 0 and pair["probe_distance"] > 0


def chain(*texts):
    from reasoning import compose

    inv = Inventory(docs(*texts))
    assert len(inv.transforms) == len(texts)
    return compose(inv, list(inv.transforms))


def test_symbolic():
    p = chain("y = 2*x + 3.", "z = -3*y + 1.")["prediction"]
    assert p["formula"] == "z = (-6)*x + (-8)"
    assert chain("y = 2*x.", "z = -3*y.", "w = -1*z.")["prediction"]["magnitude"] == "6"
    assert chain("y = 2*x.", "z = -3*v.")["status"] == "unresolved"
    assert not Inventory(docs("y = 2*x y.")).transforms


def test_units():
    first = "For each 2 kW increase in power, heat rises by 3 K."
    second = "For each 1 K increase in heat, flow falls by 4 L/s."
    assert chain(first, second)["prediction"]["magnitude"] == "-6"
    assert (
        chain(first, second.replace(" K ", " kg "))["prediction"]["magnitude"] is None
    )
    tail = "For each 2 mL/s increase in flow, distance rises by 1 m."
    assert chain(first, second, tail)["prediction"]["magnitude"] == "-3000"


def test_feedback():
    x = "The measurement of x is delayed by one step."
    p = chain(x, "x[t+1] = x[t] + 1.2*(r-x[t]).")["prediction"]
    assert (
        p["comparator"]["converges"] and p["direction"] == "not asymptotically stable"
    )
    assert (
        chain(x, "x[t+1] = x[t] + 0.8*(r-x[t]).")["prediction"]["direction"]
        == "converges"
    )


def test_intervention():
    second = "Heat reduces flow."
    for first in (
        "Power raises heat.",
        "Increasing power increases heat.",
        "Lowering power lowers heat.",
    ):
        assert chain(first, second)["prediction"]["direction"] == "decrease"
    assert chain("Power reduces heat.", second)["prediction"]["direction"] == "increase"
    assert chain("Under vacuum, power raises heat.", second)["status"] == "unresolved"
    assert (
        chain("Power raises heat.", "Pressure reduces flow.")["status"] == "unresolved"
    )


def test_replay(tmp_path):
    import json

    from episode import run

    src = tmp_path / "input.json"
    src.write_text(
        json.dumps(
            docs("Power raises heat.", "Heat reduces flow.", "Power reduces heat.")
        )
    )
    first, second = [run(src, tmp_path / name, "power flow") for name in ("a", "b")]
    assert first["outputs"]["portfolio.jsonl"] == second["outputs"]["portfolio.jsonl"]
    assert first["operators"]["sequence"] == 6
    assert first["proposals"]["conditional"] == 2
    with pytest.raises(FileExistsError):
        run(src, tmp_path / "a", "new")
    with duckdb.connect(str(tmp_path / "a" / "records.duckdb"), read_only=True) as db:
        rows = db.execute(
            "select payload from m1_proposals where operator='sequence'"
        ).fetchall()
        assert any(
            any(json.loads(row[0])["possible_counterevidence"].values()) for row in rows
        )


def test_missing():
    from reasoning import portfolio

    inv = Inventory(docs("Power does not raise heat.", "Heat reduces flow."))
    assert len(inv.spans) == 2 and not list(portfolio(inv))
    result = chain(
        "We use a classifier to identify relevant documents.",
        "Relevant documents increase recall.",
    )
    assert result["status"] == "unresolved"


def test_mixed_episode(tmp_path):
    from episode import run

    result = run(
        Path(__file__).with_name("demo.json"),
        tmp_path / "demo",
        "What changes when power increases?",
    )
    assert result["proposals"]["conditional"] == 4
    assert result["operators"]["feedback"] == 1
