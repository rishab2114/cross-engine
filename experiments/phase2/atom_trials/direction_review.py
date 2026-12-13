"""Create a private review packet. Never include parser classifications or branch ranks."""

import json
from pathlib import Path
import random
import sys


def sample(folder):
    rows = []
    rng = random.Random(20261213)
    for label in ["history", "self"]:
        atoms = list(map(json.loads, (folder / (label + ".bound")).open()))
        indices = [
            i
            for i, a in enumerate(atoms)
            if set(a["roles"]) & {"method", "constraint", "complement"}
        ]
        chosen = set()
        rng.shuffle(indices)
        for i in indices:
            a = atoms[i]
            if a["work"] in chosen:
                continue
            rows.append(
                dict(
                    work=a["work"],
                    source=a["source"],
                    sentence=a["position"],
                    text=a["text"],
                    context=a["context"],
                    inputs=None,
                    outputs=None,
                    requirements=None,
                    polarity=None,
                    conditions=None,
                    uncertain=None,
                )
            )
            chosen.add(a["work"])
            if len(chosen) == 20:
                break
    rng.shuffle(rows)
    return rows


if __name__ == "__main__":
    print(json.dumps(sample(Path(sys.argv[1])), indent=2))
