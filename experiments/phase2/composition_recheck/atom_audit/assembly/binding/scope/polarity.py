"""External check on signed associations. These signs alone do not encode causal direction."""

import sys
from collections import Counter
from pathlib import Path

from assembly import metrics, save
from learner import extract, readers
from qualify import spans
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

from phrases import corpus


def signed(d):
    items = spans(d)
    return {
        (items[e["entity"]], e["type"])
        for e in d["attributes"]
        if e["type"] in ("sign+", "sign-") and items[e["entity"]][0] == "association"
    }


def features(p, row):
    _, a, b = p
    words = [x[0].lower() for x in row]
    f = {"phrase": " ".join(words[a:b])}
    for i in range(max(a - 2, 0), min(b + 2, len(row))):
        pos = "inside" if a <= i < b else "before" if i < a else "after"
        f[pos + words[i]] = 1
        f[pos + words[i][:4]] = 1
    return f


def fit_sign(cache, train):
    examples = []
    for d, row, v in corpus(train, cache):
        for p in spans(d):
            if p[0] == "association":
                examples.append(
                    (
                        features(p, row),
                        next((s for e, s in sorted(signed(d)) if e == p), "unmarked"),
                    )
                )
    x, y = zip(*examples)
    vec = DictVectorizer()
    clf = LogisticRegression(max_iter=500, random_state=73).fit(vec.fit_transform(x), y)
    return vec, clf


def run(cache, train, models, out, *tests):
    crf = readers(models)
    vec, clf = fit_sign(cache, train)
    report = {}
    for test in tests:
        stats = {}
        for mode in [
            "prior_positive",
            "predicted_positive",
            "oracle_spans",
            "predicted",
        ]:
            c = Counter()
            for d, row, v in corpus(test, cache):
                items = extract(crf, row) if mode.startswith("predicted") else spans(d)
                gold = signed(d)
                got = set()
                for p in items:
                    if p[0] != "association":
                        continue
                    label = (
                        "sign+"
                        if mode.endswith("positive")
                        else clf.predict(vec.transform([features(p, row)]))[0]
                    )
                    if label != "unmarked":
                        got.add((p, label))
                c.update(
                    correct=len(got & gold),
                    n=len(got),
                    g=len(gold),
                    opposed=sum(
                        (e, "sign+" if t == "sign-" else "sign-") in gold
                        for e, t in got
                    ),
                )
            stats[mode] = dict(
                **metrics(c["correct"], c["n"], c["g"]), opposite=c["opposed"]
            )
        report[test.stem] = stats
    save(out, report)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
