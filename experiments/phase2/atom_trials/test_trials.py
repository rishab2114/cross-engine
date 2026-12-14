import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from discover import extract, unique, Library, historical
from binding import evidence
import json


def paper(i, s):
    return dict(id=str(i), title="Study " + str(i), abstract=[s])


def test_binding():
    a = next(extract(paper(1, "Methods struggle to generate observations.")))
    assert "complement" in a["roles"] and not evidence(a, "complement")


def test_historical_chain():
    docs = [
        paper(1, "Simulation requires velocity measurements."),
        paper(2, "Our sensor generates velocity measurements."),
        paper(3, "We propose a method using velocity measurements."),
    ]
    lib = Library(docs)
    paths = [
        p
        for p in lib.benchmark_compose("simulation", True)
        if p["operator"] == "complement"
    ]
    assert paths and paths[0]["path"] == [0, 1, 2]
    docs[-1] = paper(3, "We propose a method using cost estimates.")
    assert not [
        p
        for p in Library(docs).benchmark_compose("simulation", True)
        if p["operator"] == "complement"
    ]


def test_context():
    p = paper(1, "Assuming gravity is fixed, x = 2 may hold.")
    p["abstract"].append("We test the model using simulations.")
    a = next(extract(p))
    assert a["context"] == p["abstract"] and a["uncertainty"] == ["may"]
    assert "x" in a["variables"] and "equation" in a["roles"]
    assert Library([p]).search("gravity", "assumption")[0][0]["position"] == 0


def test_dedup():
    assert len(list(unique([paper(1, "same"), paper(2, "same")]))) == 1


def test_time(tmp_path):
    f = tmp_path / "data"
    f.write_text(
        "\n".join(
            json.dumps(
                dict(
                    paper_id=str(i),
                    metadata=dict(year=y),
                    title=str(i),
                    abstract=[str(i)],
                )
            )
            for i, y in enumerate([2017, 2016, None, 2020])
        )
    )
    early, late = historical(f)
    assert [x["year"] for x in early] == [2016]
    assert [x["year"] for x in late] == [2017]


def test_scope_challenge():
    from adjudicate import challenge

    cases = challenge()
    assert all(x["reference"] == x["scoped"] for x in cases)
    assert sum(x["naive_conflict"] for x in cases) == 8
