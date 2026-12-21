"""Add source-located frames once per sentence. Never broadcast a qualifier to other predicates."""

import re
import sys
from collections import Counter
from pathlib import Path

import roles
from assembly import save, sha
from interfaces import read_data, span

from learner import bind, extract, fit, frames, load, readers
from parse import parse


def project(frame, offsets):
    def ref(e):
        label, i, j = e
        return [label, offsets[i][0], offsets[j - 1][1]]

    return {
        k: [
            list(map(ref, x[:2])) + [x[2]]
            if k in ("roles", "modifiers")
            else list(map(ref, x))
            for x in sorted(v)
        ]
        for k, v in frame.items()
    }


def aligned(focus, frame):
    return [x for x in frame if x[1][1] < focus[1] and focus[0] < x[1][2]]


def apply(base, design, train, models, output):
    rows, docs = read_data(base, design)
    cache = {}
    output.mkdir()
    for r in rows:
        a, b = span(r["parent"])
        key = (r["work"], a, b)
        cache.setdefault(key, []).append(r)
    sentences = []
    positions = []
    for work, a, b in cache:
        matches = list(
            re.finditer(r"\w+(?:[-']\w+)*|[^\w\s]", docs[work]["abstract"][a:b])
        )
        sentences.append(dict(tokens=[m[0] for m in matches]))
        positions.append([(a + m.start(), a + m.end()) for m in matches])
    path = output / "sentences.json"
    save(path, sentences)
    parse(path, output / "syntax")
    _, parsed = load(path, output / "syntax")
    data, syntax = load(train, Path("train.syntax"))
    model = readers(models)
    links = fit(data, syntax)
    arg = roles.train_roles(data)
    counts = Counter()
    records = []
    index = []
    for (key, group), row, offsets in zip(
        cache.items(), parsed, positions, strict=True
    ):
        items = extract(model, row)
        predicted = bind(links, row, items)
        hybrid = roles.predict([t[0] for t in row], items, arg) | {
            x for x in predicted if x[2] == "modifier"
        }
        cand = project(frames(hybrid), offsets)
        records.append(
            dict(
                work=key[0],
                version=group[0]["version"],
                parent=key[1:],
                hybrid=cand,
                alternative=project(frames(predicted), offsets),
            )
        )
        for k in cand:
            counts[k] += len(cand[k])
        for r in group:
            focus = span(r["predicate"])
            hits = aligned(focus, cand["triples"])
            qualified = aligned(focus, cand["qualified"])
            index.append(
                dict(
                    uid=r["uid"],
                    sentence=len(records) - 1,
                    focus=focus,
                    triples=hits,
                    qualified=qualified,
                )
            )
            counts["anchored"] += bool(hits)
            counts["qualified_anchored"] += bool(qualified)
            counts["old_unknown_anchored"] += (
                bool(hits) and r["proposed_role"] == "unknown"
            )
    save(output / "frames.json", records)
    save(output / "index.json", index)
    save(
        output / "summary.json",
        dict(
            works=len(docs),
            occurrences=len(index),
            sentences=len(records),
            counts=counts,
            source=sha(base),
            frames=sha(output / "frames.json"),
            index=sha(output / "index.json"),
        ),
    )


if __name__ == "__main__":
    apply(*map(Path, sys.argv[1:]))
