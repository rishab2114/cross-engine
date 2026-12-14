"""Exploratory actor/patient check. Use dependency overlap only to break displacement ties."""

import json
import sys

import duckdb
import numpy as np
import spacy

from controls import clean, movement
from counterexamples import minimal
from study import auc, collisions, compare, jaccard, tokens


def links(doc):
    roles = set()
    for v in doc:
        if v.pos_ != "VERB":
            continue
        for c in v.children:
            role = {"nsubj": "actor", "nsubjpass": "patient", "dobj": "patient"}.get(
                c.dep_
            )
            if role:
                for n in [c, *c.conjuncts]:
                    roles.add((v.lemma_, role, n.lower_))
    return roles


def evaluate(rows, parsed):
    observed = []
    for a, b, y in rows:
        left, right = parsed[tuple(a)], parsed[tuple(b)]
        if not left or not right:
            continue
        observed.append([movement(a, b)[1], jaccard(left, right), y])
    x, r, y = np.array(observed).T
    hybrid = np.array(rank_pairs(x, r))
    return {
        "n": len(rows),
        "covered": len(y),
        "positive": int(y.sum()),
        "movement": auc(y, x),
        "roles": auc(y, r),
        "hybrid": auc(y, hybrid),
        "hybrid_minus_movement": compare(y, hybrid, x),
    }


def rank_pairs(x, r):
    pairs = list(zip(x, r, strict=True))
    order = {pair: i for i, pair in enumerate(sorted(set(pairs)))}
    return [order[p] for p in pairs]


def run(path):
    data = duckdb.read_parquet(path).select("sentence1,sentence2,label").fetchall()
    rows = collisions([(tokens(a), tokens(b), int(y)) for a, b, y in data])
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    strings = sorted({tuple(s) for a, b, _ in rows for s in [a, b]})
    parsed = {
        s: links(doc)
        for s, doc in zip(
            strings,
            nlp.pipe((" ".join(w) for w in strings), batch_size=64),
            strict=True,
        )
    }
    examples = []
    for item in minimal():
        a, b = [links(nlp(item[k])) for k in ("before", "after")]
        examples.append(
            {
                "left": sorted(a),
                "right": sorted(b),
                "same": item["paraphrase"],
                "score": jaccard(a, b) if a and b else None,
            }
        )
    return {
        "model": nlp.meta["version"],
        "examples": examples,
        "all": evaluate(rows, parsed),
        "distinct": evaluate(list(clean(rows)), parsed),
    }


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=2))
