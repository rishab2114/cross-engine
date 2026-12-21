"""Cross-sentence coreference ranking on SciERC, predicted entities or oracle mentions."""

import json
import sys
from pathlib import Path

from assembly import save, sha
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression


def features(x, y):
    s, a, b, t, words = x
    r, i, j, u, other = y
    left = set(words)
    right = set(other)
    return dict(
        same=words == other,
        kind=t + "-" + u,
        head=words[-1] == other[-1],
        first=words[0] == other[0],
        shared=len(left & right) / len(left | right),
        adjacent=s - r == 1,
        earlier=r == 0,
        distance=1 / (s - r),
        short=len(words) == 1,
        query=words[-1],
        pronoun=words[0]
        in {"it", "they", "these", "this", "that", "its", "their", "such"},
        subset=left <= right or right <= left,
        initial="".join(w[0] for w in other if w) == words[-1],
        start=a < 4,
    )


def cases(d, mode, external=None):
    pos = []
    words = []
    for k, s in enumerate(d["sentences"]):
        pos.extend([k] * len(s))
        words.extend(w.casefold() for w in s)
    cluster = {
        tuple(pair): c for c, group in enumerate(d["clusters"]) for pair in group
    }
    spans = {
        (a, b): k
        for line in (d["ner"] if external is None else external)
        for a, b, k in line
    }
    if mode == "oracle":
        for key in cluster:
            spans.setdefault(key, "other")
    items = [
        (pos[a], a, b, k, tuple(words[a : b + 1]))
        for (a, b), k in sorted(spans.items())
    ]
    for x in items:
        prior = [y for y in items if y[0] < x[0]]
        if not prior:
            continue
        ref = cluster.get(x[1:3])
        correct = {
            i
            for i, y in enumerate(prior)
            if ref is not None and cluster.get(y[1:3]) == ref
        }
        yield x, prior, correct


def learn_model(learn):

    model = LogisticRegression(C=1, solver="liblinear", random_state=73)
    v = DictVectorizer()
    examples = [
        (features(x, y), i in gold)
        for d in learn
        for x, p, gold in cases(d, "oracle")
        for i, y in enumerate(p)
    ]
    f, y = zip(*examples)
    model.fit(v.fit_transform(f), y)
    return v, model


def run(train, dev, pl, test, out):
    learn = list(map(json.loads, train.open()))
    v, model = learn_model(learn)
    report = {}
    links = []
    released = {d["doc_key"]: d for d in map(json.loads, pl.open())}
    for mode, path in [("oracle", dev), ("ner", dev), ("predicted", test)]:
        docs = list(map(json.loads, path.open()))
        if {x["doc_key"] for x in docs} & {x["doc_key"] for x in learn}:
            raise ValueError("overlap")
        rows = []
        universe = 0
        for d in docs:
            ext = None
            if mode == "predicted":
                z = released[d["doc_key"]]
                if z["sentences"] != d["sentences"]:
                    raise ValueError("alignment")
                ext = z["predicted_ner"]
            universe += sum(bool(g) for x, p, g in cases(d, "oracle"))
            for x, p, g in cases(d, mode, ext):
                feats = [features(x, y) for y in p]
                score = model.decision_function(v.transform(feats))
                exact = [i for i, t in enumerate(feats) if t["same"]]
                choices = {
                    "nearest": len(p) - 1,
                    "exact": exact[-1] if exact else None,
                    "model": int(score.argmax()),
                    "selective": int(score.argmax()) if max(score) > 0 else None,
                }
                rows.append((bool(g), choices, g))
                if mode == "predicted":
                    links.append(
                        dict(
                            doc=d["doc_key"],
                            mention=x[1:3],
                            antecedent=p[choices["model"]][1:3],
                            score=float(max(score)),
                            exact=None if not exact else p[exact[-1]][1:3],
                        )
                    )
        stats = {}
        for name in choices:
            hit = sum(c[name] in g for _, c, g in rows)
            count = sum(c[name] is not None for _, c, g in rows)
            stats[name] = dict(
                correct=hit,
                proposed=count,
                precision=hit / max(1, count),
                recall=hit / universe,
            )
        report[mode] = dict(
            docs=len(docs),
            reference=universe,
            reachable=sum(ok for ok, _, _ in rows),
            arms=stats,
        )
    out.mkdir()
    save(out / "links.json", links)
    save(
        out / "results.json",
        dict(hashes=[sha(p) for p in (train, dev, pl, test)], results=report),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
