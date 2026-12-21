"""Evaluate all stages from tokenized synthetic text without feeding any gold spans."""

import re
import sys
from collections import Counter
from pathlib import Path

from assembly import metrics, save
from interfaces import load

from challenge import DOMAINS, locate
from check_layer import layer
from encode import encode
from phrases import corpus
from revised import setup
from scope_links import targets


def examples():
    for field, (a, b, c, s, t) in DOMAINS.items():
        for form, text in [
            ("shared", f"During {s}, {a} increases {b} and raises {c}."),
            (
                "contrast",
                f"During {s}, {a} increases {b} but during {t} it raises {c}.",
            ),
            ("separate", f"During {s}, {a} increases {b}. It raises {c}."),
        ]:
            tokens = re.findall(r"\w+|[^\w\s]", text)
            w = [z.lower() for z in tokens]
            p, r = [("association", *locate(w, v)) for v in ("increases", "raises")]
            q = ("qualifier", *locate(w, "during " + s))
            gold = {(p, q, "modifier")}
            if form == "shared":
                gold.add((r, q, "modifier"))
            if form == "contrast":
                gold.add((r, ("qualifier", *locate(w, "during " + t)), "modifier"))
            yield field, form, tokens, gold


def run(cache, training, models, cnn, calibration, out):
    fixtures = list(examples())
    out.mkdir()
    path = out / "input.json"
    save(path, [dict(tokens=tokens) for _, _, tokens, _ in fixtures])
    encode([path], out / "vectors")
    state, _ = setup(cache, training, models, cnn)
    threshold = load(calibration)["selected"]
    data = []
    counts = Counter()
    for (field, form, _, gold), (_, row, v) in zip(
        fixtures, corpus(path, out / "vectors"), strict=True
    ):
        result = {}
        for arm, items, edges in layer(state, row, v, threshold):
            got = targets(items, edges)["links"]
            result[arm] = sorted(got)
            counts[arm, "t"] += len(got & gold)
            counts[arm, "p"] += len(got)
            counts[arm, "g"] += len(gold)
        data.append(dict(field=field, form=form, gold=sorted(gold), arms=result))
    save(
        out / "scores.json",
        {
            arm: metrics(counts[arm, "t"], counts[arm, "p"], counts[arm, "g"])
            for arm in data[0]["arms"]
        },
    )
    save(out / "cases.json", data)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
