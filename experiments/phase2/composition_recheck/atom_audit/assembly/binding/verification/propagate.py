"""Propagate a source argument reference across sentences. Keep original spans and claims."""

import json
import sys
from collections import Counter
from pathlib import Path

from assembly import save
from interfaces import load


def edge_candidates(frame, links):
    for role, (a, b) in enumerate(frame["spans"]):
        mention = (a, b - 1)
        row = links.get((frame["work"], mention))
        if not row:
            continue
        for name, key in [
            ("model", "antecedent"),
            ("selective", "antecedent"),
            ("exact", "exact"),
        ]:
            if row[key] is None or (name == "selective" and row["score"] <= 0):
                continue
            i, j = row[key]
            if j >= a:
                raise ValueError("antecedent must precede mention")
            yield (
                name,
                dict(
                    doc=frame["work"],
                    role=role,
                    source=frame["spans"],
                    prior=[i, j + 1],
                    status="hypothesized reference",
                ),
            )


def run(frames, links, test, out):
    docs = {d["doc_key"]: d for d in map(json.loads, test.open())}
    refs = {(x["doc"], tuple(x["mention"])): x for x in load(links)}
    options = []
    counts = {k: Counter() for k in ["model", "exact", "selective"]}
    for r in load(frames)["frames"]:
        d = docs[r["work"]]
        source = tuple(t for a, b in r["spans"] for t in (a, b - 1))
        confirmed = source in {
            tuple(e[:4]) for sent in d["relations"] for e in sent if e[4] == "USED-FOR"
        }
        for arm, e in edge_candidates(r, refs):
            a, b = e["source"][e["role"]]
            i, j = e["prior"]
            same = any(
                [a, b - 1] in group and [i, j - 1] in group for group in d["clusters"]
            )
            counts[arm].update(
                proposed=1,
                correct_reference=same,
                correct_source=confirmed,
                both=same and confirmed,
            )
            options.append(dict(arm=arm, **e))
    out.mkdir()
    save(out / "options.json", options)
    save(out / "stats.json", counts)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
