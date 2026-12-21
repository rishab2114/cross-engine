"""Keep the released token boundaries. Parse syntax without labels."""

import json
import sys
from pathlib import Path

from assembly import save, sha


def parse(path, output):
    import spacy
    from spacy.tokens import Doc

    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    docs = (Doc(nlp.vocab, words=r["tokens"]) for r in json.loads(path.read_text()))
    rows = [
        [(t.text, t.tag_, t.dep_, t.head.i, t.shape_) for t in doc]
        for doc in nlp.pipe(docs, batch_size=32)
    ]
    save(output, dict(source=sha(path), pipeline=nlp.meta["version"], rows=rows))


if __name__ == "__main__":
    for name in sys.argv[1:]:
        p = Path(name)
        parse(p, Path(p.stem + ".syntax"))
