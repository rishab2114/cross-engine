"""Learn open span and qualification cues from SciClaim. Per-label BIO token perceptrons."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from assembly import metrics, save, sha


def features(tokens):
    w = ["<s>"] * 2 + [x.lower() for x in tokens] + ["</s>"] * 2
    for i, x in enumerate(tokens, 2):
        yield [str(j) + w[i + j] for j in range(-2, 3)] + [
            "ends" + w[i][-3:],
            "prefix" + w[i][:3],
            "digit" + str(any(c.isdigit() for c in x)),
            "bias",
            w[i - 1] + "|" + w[i],
            w[i] + "|" + w[i + 1],
        ]


def spans(d):
    return [(e["type"], e["start"], e["end"]) for e in d["entities"]]


def fit(train):
    types = sorted({t for d in train for t, _, _ in spans(d)})
    model = {t: defaultdict(lambda: [0, 0, 0]) for t in types}
    for _ in range(4):
        for d in train:
            fs = list(features(d["tokens"]))
            for t in types:
                tags = [0] * len(fs)
                for k, a, b in spans(d):
                    if k == t:
                        tags[a:b] = [1] + [2] * (b - a - 1)
                decode(fs, model[t], tags)
    return {k: dict(v) for k, v in model.items()}


def decode(fs, w, tags=None):
    prev = 0
    chunks = []
    for i, f in enumerate(fs):
        feats = f + ["prev" + str(prev)]
        scores = [0] * 3
        for key in feats:
            if key in w:
                for j, n in enumerate(w[key]):
                    scores[j] += n
        p = max(range(3 if prev else 2), key=scores.__getitem__)
        if tags is not None and p != tags[i]:
            for key in feats:
                w[key][tags[i]] += 1
                w[key][p] -= 1
        if p == 1:
            chunks.append([i, i + 1])
        if p == 2:
            chunks[-1][1] += 1
        prev = p
    return chunks


def extract(model, tokens):
    fs = list(features(tokens))
    return sorted((k, a, b) for k, w in model.items() for a, b in decode(fs, w))


def links(items):
    rel = [e for e in items if e[0] == "association"]
    for t, a, b in items:
        if t in ("association", "factor") or not rel:
            continue
        head = min(rel, key=lambda x: (max(a - x[2], x[1] - b, 0), x[1]))
        yield (head, (t, a, b))


def score(train, test, out):
    data = json.loads(train.read_text())
    evaluation = json.loads(test.read_text())
    if {tuple(d["tokens"]) for d in data} & {tuple(d["tokens"]) for d in evaluation}:
        raise ValueError("duplicate text")
    model = fit(data)
    counts = defaultdict(Counter)
    for d in evaluation:
        items = extract(model, d["tokens"])
        ref = spans(d)

        def add(t, p, g):
            counts[t].update(tp=len(p & g), n=len(p), g=len(g))

        for t in model:
            add(t, {x for x in items if x[0] == t}, {x for x in ref if x[0] == t})
        pairs = {
            (ref[r["head"]], ref[r["tail"]])
            for r in d["relations"]
            if ref[r["head"]][0] == "association"
            and ref[r["tail"]][0] not in ("association", "factor")
        }
        add("attached", set(links(items)), pairs)
        add("oracle_attachment", set(links(ref)), pairs)
    save(
        out,
        dict(
            train=sha(train),
            test=sha(test),
            n=len(evaluation),
            scores={k: metrics(v["tp"], v["n"], v["g"]) for k, v in counts.items()},
        ),
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
