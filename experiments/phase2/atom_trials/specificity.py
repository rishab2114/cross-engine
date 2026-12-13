"""Post-hoc challenge of shared-topic links. Never deletes a proposal."""

from pathlib import Path
from collections import Counter
import json
import re
import sys


def tokens(text):
    return set(re.findall("[a-z]{4,}", text.lower()))


def audit(folder, label):
    atoms = [json.loads(l) for l in (folder / (label + ".bound")).open()]
    counts = Counter(t for a in atoms for t in tokens(a["text"]))
    data = json.loads((folder / (label + ".revised")).read_text())
    output = {}
    for q, rec in data["questions"].items():
        paths = rec["arms"]["typed"]["paths"]
        scores = []
        for i, p in enumerate(paths):
            words = []
            for link in p["links"]:
                words.append(
                    sorted(
                        t
                        for t in tokens(" ".join(link)) - tokens(q)
                        if counts[t] / len(atoms) < 0.05
                    )
                )
            scores.append(dict(rank=i + 1, bridges=words, passes=all(words)))
        output[q] = dict(
            first_survivor=next((s["rank"] for s in scores if s["passes"]), None),
            candidates=scores,
        )
    return output


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    print(
        json.dumps(
            {label: audit(folder, label) for label in ("history", "self")}, indent=1
        )
    )
