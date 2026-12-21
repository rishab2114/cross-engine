"""Read-only raw sentence inference using the retained active model."""

import json
import sys
from pathlib import Path

import spacy

from learn_checked import Context, bind, checked, prepare, propose, restore, view


def inspect(out, sentences):
    name = json.loads((out / "frozen.json").read_text())["champion"]
    if name not in ("active48", "active80", "active112"):
        raise ValueError("checkpoint")
    model = restore(out / name)
    train = checked(
        "../../../train.json",
        "a561593cedd2dc3bf6259a6002c5562a9bffeb4cb11d2f6f2d50235706fa8ec6",
    )
    ctx = Context([d["tokens"] for d in train])
    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    for text in sentences:
        if not text.strip():
            continue
        row, f, _, _, off = prepare(nlp, [{"text": text}], ctx, True)[0]
        items, uncertainty = propose(model, f)
        found = view(items, bind(model, row, items), off)
        print(
            json.dumps(
                dict(
                    text=text,
                    checkpoint=name,
                    review_priority=uncertainty,
                    status="unverified",
                    offsets={k: sorted(v) for k, v in found.items()},
                )
            )
        )


if __name__ == "__main__":
    inspect(Path(sys.argv[1]), sys.argv[2:])
