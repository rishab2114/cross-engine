"""Exact phrase and relation extraction. Preserve overlapping labels across types."""

import json
from collections import defaultdict

import pycrfsuite
from assembly import sha
from qualify import spans
from roles import gold, triples
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression


def load(source, cache):
    x = json.loads(cache.read_text())
    data = json.loads(source.read_text())
    if sha(source) != x["source"] or len(data) != len(x["rows"]):
        raise ValueError("source drift")
    for d, row in zip(data, x["rows"]):
        if d["tokens"] != [w[0] for w in row]:
            raise ValueError("token drift")
    return data, x["rows"]


def feats(row):
    for i, (token, tag, dep, head, shape) in enumerate(row):
        f = [
            "bias",
            "head=" + row[head][0].lower(),
            "headtag=" + row[head][1],
            "shape=" + shape,
            "suffix=" + token.lower()[-3:],
            "tagdep=" + tag + dep,
            "dir=" + str(i < head),
        ]
        for j in range(-2, 3):
            k = i + j
            if 0 <= k < len(row):
                w, t, d, *_ = row[k]
                f.extend(
                    [
                        str(j) + key + v
                        for key, v in [("w", w.lower()), ("t", t), ("d", d)]
                    ]
                )
            else:
                f.append("boundary" + str(j))
        yield f


def build(data, rows, out):
    out.mkdir()
    fs = [list(feats(row)) for row in rows]
    tags = sorted({t for d in data for t, _, _ in spans(d)})
    for t in tags:
        crf = pycrfsuite.Trainer(verbose=False)
        for d, f in zip(data, fs, strict=True):
            y = ["O"] * len(f)
            for label, a, b in spans(d):
                if label == t:
                    y[a:b] = ["B"] + ["I"] * (b - a - 1)
            crf.append(f, y)
        crf.set_params(
            {
                "c1": 0.05,
                "c2": 0.2,
                "max_iterations": 90,
                "feature.possible_transitions": True,
            }
        )
        crf.train(str(out / (t + ".crf")))
    return readers(out)


def readers(out):
    models = {}
    for p in sorted(out.glob("*.crf")):
        tagger = pycrfsuite.Tagger()
        tagger.open(str(p))
        models[p.stem] = tagger
    if not models:
        raise ValueError("missing models")
    return models


def extract(models, row):
    fs = list(feats(row))
    items = []
    for label, m in models.items():
        start = None
        for i, y in enumerate(m.tag(fs) + ["O"]):
            if start is not None and y != "I":
                items.append((label, start, i))
                start = None
            if start is None and y != "O":
                start = i
    return sorted(items)


def ancestors(row, idx):
    chain = []
    while idx not in chain:
        chain.append(idx)
        idx = row[idx][3]
    return chain


def examples(row, items):
    for h in sorted(items):
        if h[0] != "association":
            continue
        _, i, j = h
        for e in sorted(items):
            k, a, b = e
            if k == "association":
                continue
            left = a < i
            lo, hi = (b, i) if left else (j, a)
            gap = row[lo:hi]
            root = next((u for u in range(a, b) if not a <= row[u][3] < b), a)
            path = ancestors(row, root)
            distance = min(
                (
                    path.index(v) + q
                    for q, v in enumerate(ancestors(row, i))
                    if v in path
                ),
                default=20,
            )
            mid = sum(lo <= x[1] < hi and x[0] == "association" for x in items)
            side = "L" if left else "R"
            f = {
                "kind": k,
                "side": side,
                "gap": str(min(hi - lo, 9)),
                "touch": hi == lo,
                "head": row[i][0].lower(),
                "dep": row[root][2],
                "direction": side + row[root][2],
                "predicate": side + row[i][0].lower(),
                "intervening": min(3, mid),
                "tree": min(distance, 10),
                "direct": i in path,
                "token": row[a][0].lower(),
                "before": row[a - 1][0].lower() if a else "^",
                "syntax": side + row[i][2],
            }
            for w, t, d, *_ in gap:
                f[side + "mid" + w.lower()] = True
            yield h, e, f


def reference(d):
    items = spans(d)
    return gold(d) | {
        (items[r["head"]], items[r["tail"]], "modifier")
        for r in d["relations"]
        if r["type"] == "modifier"
        and items[r["head"]][0] == "association"
        and items[r["tail"]][0] not in ("factor", "association")
    }


def fit(data, rows):
    training = defaultdict(list)
    for d, row in zip(data, rows, strict=True):
        y = reference(d)
        for h, e, f in examples(row, spans(d)):
            for t in ("arg0", "arg1") if e[0] == "factor" else ("modifier",):
                training[t].append((f, (h, e, t) in y))
    result = {}
    for t, pairs in training.items():
        f, y = zip(*pairs)
        v = DictVectorizer()
        result[t] = (
            v,
            LogisticRegression(
                C=1, max_iter=500, solver="liblinear", random_state=73
            ).fit(v.fit_transform(f), y),
        )
    return result


def bind(model, row, items):
    edges = set()
    for h, e, f in examples(row, items):
        for t, (v, m) in model.items():
            if (t == "modifier") == (e[0] == "factor"):
                continue
            if m.predict(v.transform([f]))[0]:
                edges.add((h, e, t))
    return edges


def frames(edges):
    args = {x for x in edges if x[2] != "modifier"}
    mods = edges - args
    trip = triples(args)
    return dict(
        roles=args,
        modifiers=mods,
        triples=trip,
        qualified={
            (a, p, b, m)
            for a, p, b in trip
            for h, m, _ in mods
            if h == p and m[0] == "qualifier"
        },
    )
