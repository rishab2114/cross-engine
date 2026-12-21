"""Attach earlier evidence spans to the 45 cases without changing original claims."""

import json
import sys
from pathlib import Path

from assembly import save
from interfaces import digest, load

from context import features, learn_model


def run(train, index, out):
    import spacy

    cards = load(Path("cards.json"))
    table = {x["uid"]: x for x in load(index)}
    v, m = learn_model(list(map(json.loads, train.open())))
    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    docs = {x["work"]: x["abstract"] for x in cards}
    cache = dict(zip(docs, nlp.pipe(docs.values()), strict=True))
    rows = []
    for i, c in enumerate(cards):
        doc = cache[c["work"]]
        if doc.text != c["abstract"]:
            raise ValueError("version")
        start, end = c["parent"]
        prior = []
        for k, s in enumerate(doc.sents):
            if s.end_char > start:
                break
            for n in s.noun_chunks:
                prior.append(
                    (
                        k,
                        n.start_char,
                        n.end_char,
                        "unknown",
                        tuple(t.text.lower() for t in n),
                    )
                )
        options = []
        for j, (a, p, b) in enumerate(table[c["uid"]]["triples"]):
            for role, (_, l, h) in enumerate((a, b)):
                if not start <= l < h <= end:
                    raise ValueError("scope")
                words = tuple(t.text.lower() for t in nlp.make_doc(doc.text[l:h]))
                if not words or not prior:
                    continue
                x = (k, l, h, "unknown", words)
                scores = m.decision_function(
                    v.transform([features(x, y) for y in prior])
                )
                best = int(scores.argmax())
                options.append(
                    dict(
                        pair=j,
                        role=role,
                        mention=[l, h],
                        antecedent=prior[best][1:3],
                        margin=float(scores[best]),
                    )
                )
        rows.append(
            dict(row=i, uid=c["uid"], version=digest(doc.text), options=options)
        )
    save(out, rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
