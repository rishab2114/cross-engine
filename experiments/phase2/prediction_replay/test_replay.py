from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claude_checks as checks


def test_masks():
    packet = json.loads((HERE / "masked.json").read_text())
    assert len({x["id"] for x in packet}) == 40
    assert all(set(x) == {"id", "text_sha256", "context_sha256"} for x in packet)


def test_identity_and_counts():
    summary = json.loads((HERE / "summary.json").read_text())
    for name, reference in [
        ("original", HERE.parent / "atom_trials/open_run.json"),
        ("paired", HERE.parents[1] / "audit_dec14/cli_after.json"),
    ]:
        rows = list(
            map(json.loads, (HERE / (name + ".jsonl")).read_text().splitlines())
        )
        ids = [r["id"] for r in rows]
        assert len(set(ids)) == len(rows) == 80
        assert (
            sha256(json.dumps(ids).encode()).hexdigest()
            == json.loads(reference.read_text())["ordered_ids_sha256"]
        )
        assert len({r["prediction"] for r in rows}) == 2
        assert not any(
            r["flags"]["passes"] or r["flags"]["passes_strict"] for r in rows
        )
        for kind in ["single", "swap", "drop"]:
            group = [e for r in rows for e in r["effects"] if e["kind"] == kind]
            assert len(group) == 240
            assert all(e["exact_prediction"] and e["same"] for e in group)
            assert (
                sum(e["exact_hypothesis"] for e in group)
                == summary[name][kind]["exact_hypothesis"]
            )
            if kind == "swap":
                assert (
                    sum(e["matched"] for e in group) == summary[name][kind]["matched"]
                )
                assert all(
                    (0.75 <= e["length_ratio"] <= 1.25 and e["cosine"] > 0)
                    == e["matched"]
                    for e in group
                )


def test_changing_prediction_detected():
    base = "Intervention: vary rainfall\nPredicted change: temperature rises"
    changed = "Intervention: vary rainfall\nPredicted change: runoff decreases"
    assert not checks.same_prediction(base, changed)
