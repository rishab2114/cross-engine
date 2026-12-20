"""Scientific predicate argument labelling and open predicate triples, evaluated separately."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from assembly import metrics, save
from qualify import extract, fit, spans


def features(tokens, items):
    words = [x.lower() for x in tokens]
    for h, i, j in sorted(set(items)):
        if h != "association":
            continue
        for t, a, b in sorted(set(items)):
            if t != "factor":
                continue
            l, r = (b, i) if a < i else (j, a)
            sign = "L" if a < i else "R"
            gap = words[l:r]
            p = " ".join(words[i:j])
            yield (
                ((h, i, j), (t, a, b)),
                [
                    "bias",
                    sign,
                    sign + str(min(len(gap), 8)),
                    sign + "predicate=" + p,
                    "p=" + p,
                    sign + "gap=" + " ".join(gap),
                    sign + "pre=" + (words[a - 1] if a else "^"),
                    sign + "post=" + (words[b] if b < len(words) else "$"),
                ]
                + [sign + "w=" + s for s in gap],
            )


def gold(d):
    ref = spans(d)
    return {
        (ref[r["head"]], ref[r["tail"]], r["type"])
        for r in d["relations"]
        if r["type"] in ("arg0", "arg1")
        and ref[r["head"]][0] == "association"
        and ref[r["tail"]][0] == "factor"
    }


def predict(tokens, items, weights, ref=None):
    out = set()
    for (x, y), f in features(tokens, items):
        for role in ("arg0", "arg1"):
            w = weights[role]
            yes = sum(w.get(k, 0) for k in f) > 0
            triple = (x, y, role)
            if yes:
                out.add(triple)
            if ref is not None and (triple in ref) != yes:
                for k in f:
                    w[k] += 1 if triple in ref else -1
    return out


def train_roles(train):
    weights = {k: Counter() for k in ("arg0", "arg1")}
    for _ in range(5):
        for d in train:
            predict(d["tokens"], spans(d), weights, gold(d))
    return weights


def triples(p):
    return {
        (a, x, b)
        for x, a, r in p
        if r == "arg0"
        for y, b, s in p
        if x == y and s == "arg1" and a != b
    }


def benchmark(train, test, out):
    data = json.loads(train.read_text())
    model = fit(data)
    weights = train_roles(data)
    counts = defaultdict(Counter)
    for d in json.loads(test.read_text()):
        y = gold(d)
        for mode, items in [
            ("oracle", spans(d)),
            ("predicted", extract(model, d["tokens"])),
        ]:
            guess = predict(d["tokens"], items, weights)
            for name, g, p in [
                ("roles", y, guess),
                ("triples", triples(y), triples(guess)),
            ]:
                counts[mode + "_" + name].update(
                    tp=len(g & p), gold=len(g), pred=len(p)
                )
    save(out, {k: metrics(v["tp"], v["pred"], v["gold"]) for k, v in counts.items()})


if __name__ == "__main__":
    benchmark(*map(Path, sys.argv[1:]))
