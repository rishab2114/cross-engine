"""External model-label agreement and metadata checks after generation."""

from pathlib import Path
import json
import re
import sys
from collections import Counter


def verify(csf, folder):
    docs = {x["paper_id"]: x for x in map(json.loads, open(csf))}
    atoms = list(map(json.loads, (folder / "history.bound").open()))
    counts = Counter()
    flags = {}
    for a in atoms:
        p = docs[a["work"]]
        assert a["text"] == p["abstract"][a["position"]]
        assert a["year"] == int(p["metadata"]["year"]) <= 2016
        if re.search(r"\b20(?:1[789]|2\d)\b", a["source"] or ""):
            flags[a["work"]] = dict(
                year=a["year"], doi=a["source"], arxiv=p["metadata"]["arxiv_id"]
            )
        labels = p.get("pred_labels") or []
        if len(labels) != len(p["abstract"]):
            continue
        counts["aligned"] += 1
        y = labels[a["position"]]
        for role, tag in [
            ("method", "method_label"),
            ("finding", "result_label"),
            ("problem", "objective_label"),
        ]:
            guess = role in a["roles"]
            counts[role + "_reference"] += int(y == tag)
            counts[role + "_cue"] += int(guess)
            counts[role + "_both"] += int(guess and y == tag)
    data = json.loads((folder / "history.revised").read_text())
    selected = {
        s["id"]
        for r in data["questions"].values()
        for b in r["arms"].values()
        for s in b["packet"]["sources"]
    }
    return dict(
        matched_source_spans=len(atoms),
        agreement=counts,
        doi_review=flags,
        flagged_selected=sorted(selected.intersection(flags)),
    )


if __name__ == "__main__":
    print(json.dumps(verify(sys.argv[1], Path(sys.argv[2])), indent=2))
