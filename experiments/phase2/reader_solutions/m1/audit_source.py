"""SciER PLM adapter with explicit index retention and overlap checks."""

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from contextual_vectors import Context, filehash

PARTS = ["test_ood", "test", "dev", "train"]


def load(path):
    with open(path) as f:
        return [json.loads(l) for l in f]


def adapt(row):
    doc = dict(row)
    if row["doc_tokens"] != [w for s in row["sentences"] for w in s]:
        raise ValueError("Token sequence mismatch")
    doc["doc_key"] = row["doc_id"]
    doc["sentences"] = [
        [
            w
            if w.strip() and not all(unicodedata.category(c) == "Co" for c in w)
            else "[UNK]"
            for w in s
        ]
        for s in row["sentences"]
    ]
    doc["replaced"] = sum(
        x != y
        for s, t in zip(row["sentences"], doc["sentences"], strict=True)
        for x, y in zip(s, t, strict=True)
    )
    n = 0
    for s, e, r in zip(doc["sentences"], doc["ner"], doc["relations"], strict=True):
        for a, b in [z[:2] for z in e] + [z[o : o + 2] for z in r for o in (0, 2)]:
            if not n <= a <= b < n + len(s):
                raise ValueError("Span is outside its sentence")
        n += len(s)
    return doc


def windows(doc):
    words = re.findall(
        r"\w+", " ".join(w for s in doc["sentences"] for w in s).casefold()
    )
    return {tuple(words[i : i + 8]) for i in range(len(words) - 7)}


def overlap(reference, candidates):
    index = {}
    sizes = []
    for i, d in enumerate(reference):
        wins = windows(d)
        sizes.append(len(wins))
        for win in wins:
            index.setdefault(win, []).append(i)
    prior = set()
    ids = set()
    shared = {
        tuple(w.casefold() for w in s)
        for d in reference
        for s in d["sentences"]
        if len(s) >= 8
    }
    for d in candidates:
        hits = Counter(i for win in windows(d) for i in index.get(win, []))
        frac = max((n / sizes[i] for i, n in hits.items()), default=0)
        key = re.sub(
            r"\W", "", "".join(w for s in d["sentences"] for w in s).casefold()
        )
        duplicate = key in prior or d["doc_key"] in ids
        prior.add(key)
        ids.add(d["doc_key"])
        yield {
            "overlap": frac,
            "identical_sentences": sum(
                tuple(w.casefold() for w in s) in shared for s in d["sentences"]
            ),
            "duplicate": duplicate,
            "excluded": duplicate or frac >= 0.5,
        }


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1])
    ctx = Context(*sys.argv[2:])
    for part in PARTS:
        p = root / (part + ".jsonl")
        for row in load(p):
            ctx.encode(adapt(row)["sentences"])
        print(part, filehash(p), flush=True)
