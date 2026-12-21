"""Frozen English CNN features over the original tokenization. No labels used."""

import json
import sys
from pathlib import Path

import numpy as np
from assembly import save, sha


def encode(paths, out):
    import spacy
    from spacy.tokens import Doc

    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    out.mkdir()
    for p in paths:
        data = json.loads(p.read_text())
        texts = [x["tokens"] for x in data]
        docs = nlp.pipe((Doc(nlp.vocab, words=w) for w in texts), batch_size=48)
        matrices = []
        rows = []
        for w, d in zip(texts, docs, strict=True):
            if [t.text for t in d] != w:
                raise ValueError("token drift")
            matrices.append(d.tensor.copy())
            rows.append([(t.text, t.tag_, t.dep_, t.head.i, t.shape_) for t in d])
        target = out / (p.stem + ".npy")
        with target.open("xb") as f:
            np.save(f, np.concatenate(matrices))
        save(
            out / (p.stem + ".json"),
            dict(
                version=nlp.meta["version"],
                source=sha(p),
                vectors=sha(target),
                rows=rows,
            ),
        )


if __name__ == "__main__":
    encode(list(map(Path, sys.argv[2:])), Path(sys.argv[1]))
