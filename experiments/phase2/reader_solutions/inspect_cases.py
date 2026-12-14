"""First changed dev true positive in each direction, no manual choice."""

import functools
import json
import operator
import pickle
import sys
from pathlib import Path

from contextual_vectors import Context
from reader import gold

from repair import fit, predict

train, dev, model, tok, cache, local = sys.argv[1:]
with open(local, "rb") as f:
    reader = pickle.load(f)
reader.ctx = Context(model, tok, cache)
clf = fit(list(map(json.loads, Path(train).read_text().splitlines())), reader.ctx, 1)
cases = {}
for doc in map(json.loads, Path(dev).read_text().splitlines()):
    s = doc["sentences"]
    words = functools.reduce(operator.iadd, s, [])
    arms = predict(reader, clf, s)
    budget = sum(p >= 0.5 for p in arms["original"][1].values())

    def selected(name, arms=arms, budget=budget, doc=doc):
        scores = arms[name][1]
        return set(sorted(scores, key=lambda k: (-scores[k], k))[:budget]) & gold(doc)

    base, new = selected("original"), selected("replace")
    for label, change in [("gain", new - base), ("loss", base - new)]:
        if label in cases or not change:
            continue
        a, b, c, d = min(change)

        def spans(name, words=words, arms=arms, a=a, b=b, c=c, d=d):
            return [
                " ".join(words[i : j + 1])
                for i, j in arms[name][0]
                if (i <= b and j >= a) or (i <= d and j >= c)
            ]

        cases[label] = {
            "id": doc["doc_key"],
            "relation": [a, b, c, d],
            "args": [" ".join(words[a : b + 1]), " ".join(words[c : d + 1])],
            "original": spans("original"),
            "replace": spans("replace"),
        }
    if len(cases) == 2:
        break
print(json.dumps(cases, indent=2))
