"""Development checks only. Run next to receipt.json with local portfolio inputs."""

import json
import sys
from pathlib import Path
from binding import slots
from direction import analyze, check, parser
from sklearn.feature_extraction.text import TfidfVectorizer
from discover import OPTIONS


def overlap(sentences):
    analyze_words = TfidfVectorizer(**OPTIONS).build_analyzer()
    groups = [
        set(analyze_words(" ".join(slots(s)[role])))
        for s, role in zip(sentences, ["need", "output", "input"])
    ]
    a, b, c = groups
    return bool(a & b and b & c)


def audit(folder):
    panel = []
    for *texts, label in json.loads(Path("direction_cases.json").read_text()):
        result = check([analyze(t) for t in texts])
        panel.append(
            dict(
                expected=label,
                legacy_overlap=overlap(texts),
                match=bool(result["shared_resources"]),
                analysis=result,
            )
        )
    replay = []
    receipt = json.loads(Path("receipt.json").read_text())
    for label, d in receipt.items():
        atoms = list(map(json.loads, (folder / (label + ".bound")).open()))
        for q, data in d["questions"].items():
            for rank, p in enumerate(data["arms"]["typed"]["paths"], 1):
                if p["operator"] != "complement":
                    continue
                rows = [atoms[i] for i in p["path"]]
                assert [[a["work"], a["position"]] for a in rows] == p["references"]
                texts = [a["text"] for a in rows]
                result = check([analyze(t) for t in texts])
                replay.append(
                    dict(
                        question=q,
                        rank=rank,
                        path=p["path"],
                        legacy_overlap=overlap(texts),
                        shared=result["shared_resources"],
                        missing=result["missing"],
                        roles=[[r["role"] for r in group] for group in result["roles"]],
                    )
                )
    return dict(model=parser().meta["version"], cases=panel, replay=replay)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
