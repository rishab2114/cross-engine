import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from ref_controls import controls

sys.path.pop(0)


def test_pilot_controls():
    rows = controls(
        json.loads(Path(__file__).with_name("ref_responses.json").read_text())
    )["rows"]
    assert len(rows) == 6
    assert sum(v["chose_first_two"] for v in rows.values()) == 4
    assert sum(v["first_two_distinct"] for v in rows.values()) == 1
    assert len(rows["econ04|refs|swap"]["bare_references"]) == 8
    assert (
        abs(sum(v["uniform_distinct_probability"] for v in rows.values()) - 5.2) < 1e-9
    )
