"""Coverage diagnostic on all sentences, with no ranking or query filtering."""

import json
import sys
from pathlib import Path
from direction import find_chains


def scan(folder):
    totals = {}
    for label in ["self", "history"]:
        atoms = list(map(json.loads, (folder / (label + ".bound")).open()))
        stats = dict(sentences=len(atoms))
        stats["chains"] = [
            dict(
                resource=p["resource"],
                path=p["path"],
                works=[a["work"] for a in p["sources"]],
            )
            for p in find_chains(atoms, range(len(atoms)), stats)
        ]
        totals[label] = stats
    return totals


if __name__ == "__main__":
    print(json.dumps(scan(Path(sys.argv[1])), indent=2))
