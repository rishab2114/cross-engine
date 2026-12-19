"""Developer-visible evidence perturbations, not a scientific holdout."""

import json
from collections import Counter
from pathlib import Path

from bindings import investigate
from representation import Inventory


def run():
    base = json.loads(Path(__file__).with_name("measurement.json").read_text())
    template = base[0]["passages"][0]["text"]
    totals = Counter()
    errors = []
    for n in range(1, 13):
        original = template.replace("2 mA/W", f"{n} mA/W")
        for kind, text, expected in [
            ("control", original, -3 * n),
            (
                "rename",
                original.replace("k*x", "q*v")
                .replace("x denotes", "v represents")
                .replace("k =", "q ="),
                -3 * n,
            ),
            ("sign", original.replace(f"= {n}", f"= -{n}"), 3 * n),
            ("wrong unit", original.replace("mA/W", "mA/J"), None),
            ("other owner", original.replace("k =", "h ="), None),
            ("scope", original.replace("20 C", "25 C"), None),
            ("conflict", original + " k = -7 mA/W.", None),
            ("remove", original.split(" k =")[0], None),
            ("scale", original.replace("mA/W", "A/kW"), -3 * n),
            (
                "unknown assumption",
                original + " This may only hold under high load.",
                None,
            ),
        ]:
            base[0]["passages"][0]["text"] = text
            result = investigate(Inventory(base))
            actual = [
                p["prediction"]["magnitude"]
                for p in result["paths"]
                if p["status"] == "conditional"
            ]
            totals[kind] += 1
            if actual != ([] if expected is None else [str(expected)]):
                errors.append([n, kind, actual, expected])
    return {"cases": totals, "errors": errors}


if __name__ == "__main__":
    result = run()
    print(json.dumps(result))
    raise SystemExit(bool(result["errors"]))
