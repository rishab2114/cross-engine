import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import direction
from discover import Library
from cli import main


def papers():
    return [
        dict(id=str(i), title=str(i) + " study", abstract=[s])
        for i, s in enumerate(
            [
                "Simulation requires velocity measurements.",
                "The sensor cannot generate temperature readings.",
                "We propose a method using cost estimates.",
                "Orchards bloom quietly.",
            ]
        )
    ]


def test_unverified_paths_survive():
    lib = Library(papers())
    paths = lib.compose("offtopic", True)
    assert any(p["operator"] == "complement" and p["path"] == [0, 1, 2] for p in paths)
    assert any(not any(p["links"]) for p in paths)
    assert paths == lib.compose("offtopic", True)


def test_open_without_role_or_matching_terms():
    lib = Library(
        [dict(id="A", title="sky", abstract=["clouds", "tides", "minerals", "orbits"])]
    )
    for n in (2, 3, 4):
        paths = lib.compose("orthogonal", size=n)
        assert {p["operator"] for p in paths} == {"transfer", "serendipity"}
        assert all(len(set(p["path"])) == n and p["source_count"] == 1 for p in paths)


def test_review_cannot_remove_or_reorder(monkeypatch, tmp_path, capsys):
    f = tmp_path / "data.json"
    f.write_text(json.dumps(papers()))

    def run(*opts):
        monkeypatch.setattr(sys, "argv", ["cli.py", str(f), "simulation", *opts])
        main()
        return [json.loads(line) for line in capsys.readouterr().out.splitlines()]

    before = run()
    monkeypatch.setattr(direction, "analyze", lambda text: [])
    after = run("--direction")

    def fail(text):
        raise OSError("parser unavailable")

    monkeypatch.setattr(direction, "analyze", fail)
    broken = run("--direction")

    def identity(rows):
        return [
            (x["candidate_id"], x["rank"], x["sources"], x["hypothesis"]) for x in rows
        ]

    assert identity(before) == identity(after) == identity(broken)
    assert len(set(x["candidate_id"] for x in before)) == len(before)
    assert any(
        x.get("direction_check", {}).get("status") == "unresolved" for x in after
    )
    assert any(
        x.get("direction_check", {}).get("status") == "unavailable" for x in broken
    )
    assert all(len(x["sources"]) == 4 for x in run("--size", "4"))


def test_select_default_never_calls_legacy(monkeypatch):
    import numpy as np

    lib = Library(papers())

    def forbidden(*args):
        raise AssertionError("called research replay")

    monkeypatch.setattr(lib, "benchmark_compose", forbidden)
    assert lib.select("unknown", np.ones(4))["typed"]
