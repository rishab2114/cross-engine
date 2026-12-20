"""Materialize a compact source-linked index without republishing source text."""

import json
import sys
from pathlib import Path

from enrich import digest, papers


def index(rows):
    docs = papers()
    works = {p: digest(record["abstract"]) for p, record in docs.items()}
    fields = ("parent", "subject", "predicate", "preposition", "complement")

    def loc(x):
        return [x["start"], x["end"]] if x else None

    items = {}
    for r in rows:
        if r["version"] != works[r["work"]]:
            raise ValueError("stale source")
        if r["uid"] in items:
            raise ValueError("duplicate uid")
        items[r["uid"]] = [
            r["work"],
            *(loc(r[k]) for k in fields),
            r["lemma"],
            r["proposed_role"],
            r["facets"],
        ]
    return dict(
        versions=works,
        columns=["work", *fields, "lemma", "role_hint", "facet_cues"],
        items=items,
    )


if __name__ == "__main__":
    r = index(json.loads(Path(sys.argv[1]).read_text()))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(r, f, separators=(",", ":"))
