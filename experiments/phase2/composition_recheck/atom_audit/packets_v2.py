"""Single-pair display for downstream generation. No list position or guessed labels."""

import json
import sys
from pathlib import Path

from enrich import digest, identity, papers, read
from structures import search


def card(record, docs):
    text = docs[record["work"]]["abstract"]
    if digest(text) != record["version"]:
        raise ValueError("version drift")
    p = record["parent"]
    if text[p["start"] : p["end"]] != p["text"]:
        raise ValueError("quote mismatch")
    return dict(
        id=record["uid"],
        work=record["work"],
        title=docs[record["work"]]["title"],
        quote=p["text"],
        before=text[record["previous"] : p["start"]]
        if record["previous"] is not None
        else "",
        after=text[p["end"] : record["following"]]
        if record["following"] is not None
        else "",
        unresolved=[
            k
            for k in (
                "unresolved_reference",
                "negation_cues",
                "modal_cues",
                "attribution_review",
                "condition_cues",
                "generic_subject",
            )
            if record[k]
        ],
    )


def packets(rows, q, docs):
    works = {p["id"] for p in q["papers"]}
    group = [r for r in rows if r["work"] in works]
    byid = {r["uid"]: r for r in group}
    for view, ranked in search(group, q["text"]).items():
        for rank, r in enumerate(ranked, 1):
            a, b = (byid[u] for u in r["pair"])
            yield dict(
                id=identity(q["qid"], r["pair"]),
                view=view,
                rank=rank,
                objective=q["text"],
                donor=card(a, docs),
                recipient=card(b, docs),
                candidate_bridge=[r["left"], r["right"]],
                instructions="These arguments are unverified. Cite the supplied sentences. Distinguish reported facts from speculation. Specify the output, input, conversion, conditions, competing explanations, comparator and refuting outcome. Mark gaps unknown.",
            )


if __name__ == "__main__":
    rows = json.loads(Path(sys.argv[1]).read_text())
    docs = papers()
    with Path(sys.argv[2]).open("x") as f:
        for q in read("design")["questions"]:
            for r in packets(rows, q, docs):
                if r["rank"] <= int(sys.argv[3]):
                    print(json.dumps(r), file=f)
