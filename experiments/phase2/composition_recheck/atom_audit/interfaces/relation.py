"""One independent relation diagnostic. No target labels at prediction time."""

import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

TRAIN = "04970819bd215fce8c60b3a64fccca15388b49eab2010bdc5f6d322b463568c3"
TEST = "7424da64e6214a90e39b09e47a74b3ded57dde86b4a7f848b3625d2c8ecdfbe1"
PL = "e5a743a18c7b917d7668ca4e551999cee632138736a3bdbed450b974fd90e3f0"


def read(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError("wrong corpus or version")
    docs = [json.loads(s) for s in raw.splitlines()]
    index = {d["doc_key"]: d for d in docs}
    if len(index) != len(docs):
        raise ValueError("duplicate document")
    return index


def save(path, x):
    with path.open("x") as f:
        json.dump(x, f, sort_keys=True, indent=2)


def gold(doc):
    return {
        tuple(r[:4]) for line in doc["relations"] for r in line if r[4] == "USED-FOR"
    }


def candidates(sentences, mentions):
    start = 0
    for tokens, spans in zip(sentences, mentions, strict=True):
        offsets = sorted({(a, b) for a, b, *_ in spans})
        if not all(start <= a <= b < start + len(tokens) for a, b in offsets):
            raise ValueError("misaligned entity")
        for (a, b), (c, d) in itertools.permutations(offsets, 2):
            yield (
                (a, b, c, d),
                describe(tokens, a - start, b - start, c - start, d - start),
            )
        start += len(tokens)


def describe(words, a, b, c, d):
    w = [s.lower() for s in words]
    forward = a < c
    l, r = (b, c) if forward else (d, a)
    gap = w[l + 1 : r]
    between = " ".join(gap)
    cue = (
        bool(
            re.search(
                r"\b(for|to|used to|used for|applied to)\b"
                if forward
                else r"\b(using|via|with|by|based on|through)\b",
                between,
            )
        )
        and len(gap) <= 6
    )
    stem = "F:" if forward else "R:"
    f = {
        stem: 1,
        stem + "dist" + str(min(len(gap), 7)): 1,
        stem + "gap:" + between: 1,
        stem + "cue": int(cue),
    }
    for tag, i, j in [("a", a, b), ("b", c, d)]:
        for name, x in [
            ("head", w[j]),
            ("first", w[i]),
            ("pre", w[i - 1] if i else "^"),
            ("next", w[j + 1] if j + 1 < len(w) else "$"),
        ]:
            f[tag + name + x] = 1
            f[stem + tag + name + x] = 1
        for word in w[i : j + 1]:
            f[tag + "word:" + word] = 1
    for x in gap:
        f[stem + "mid:" + x] = 1
    return f, cue


def fit(train):
    features = []
    y = []
    for doc in train.values():
        labels = gold(doc)
        for key, (f, _) in candidates(doc["sentences"], doc["ner"]):
            features.append(f)
            y.append(key in labels)
    vec = DictVectorizer()
    model = LogisticRegression(max_iter=800, solver="liblinear", random_state=73)
    model.fit(vec.fit_transform(features), y)
    return vec, model


def predict(records, vec, model):
    if not records:
        return dict(candidates=[], cue=[], learned=[])
    keys = [k for k, _ in records]
    p = model.predict_proba(vec.transform([f for _, (f, _) in records]))[:, 1]
    return dict(
        candidates=keys,
        cue=[k for k, (_, cue) in records if cue],
        learned=[k for k, s in zip(keys, p) if s >= 0.5],
    )


def chunks(nlp, sentences):
    from spacy.tokens import Doc

    mentions = []
    start = 0
    for tokens in sentences:
        doc = nlp(Doc(nlp.vocab, words=tokens))
        group = []
        for np_ in doc.noun_chunks:
            i = np_.start
            while i < np_.end and doc[i].pos_ in ("DET", "PUNCT"):
                i += 1
            if i < np_.end:
                group.append((i + start, np_.end - 1 + start))
        mentions.append(group)
        start += len(tokens)
    return mentions


def freeze(train_path, test_path, pl_path, out):
    import spacy

    train = read(train_path, TRAIN)
    test = read(test_path, TEST)
    pl = read(pl_path, PL)
    if set(train) & set(test):
        raise ValueError("document overlap")
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    vec, model = fit(train)
    out.mkdir(exist_ok=False)
    hashes = {}
    for mode in ("noun_chunks", "pl_marker", "oracle_spans"):
        predictions = {}
        for key, doc in test.items():
            s = doc["sentences"]
            if pl[key]["sentences"] != s:
                raise ValueError("source drift")
            if mode == "noun_chunks":
                spans = chunks(nlp, s)
            elif mode == "pl_marker":
                spans = pl[key]["predicted_ner"]
            else:
                spans = doc["ner"]
            predictions[key] = predict(list(candidates(s, spans)), vec, model)
        p = out / (mode + ".json")
        save(p, predictions)
        hashes[mode] = hashlib.sha256(p.read_bytes()).hexdigest()
    save(out / "lock.json", dict(train=TRAIN, test=TEST, pl=PL, hashes=hashes))


def rates(counts):
    t, p, g = counts.T
    return np.stack(
        [t / np.maximum(p, 1), t / np.maximum(g, 1), 2 * t / np.maximum(p + g, 1)],
        axis=-1,
    )


def score(test_path, out):
    test = read(test_path, TEST)
    report = {}
    for mode, h in json.loads((out / "lock.json").read_text())["hashes"].items():
        raw = (out / (mode + ".json")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != h:
            raise ValueError("prediction changed")
        pred = json.loads(raw)
        if set(pred) != set(test):
            raise ValueError("missing predictions")
        report[mode] = r = {}
        matrices = {}
        for arm in ("candidates", "cue", "learned"):
            counts = []
            reversed_only = 0
            for k in sorted(pred):
                y = gold(test[k])
                guesses = set(map(tuple, pred[k][arm]))
                counts.append([len(y & guesses), len(guesses), len(y)])
                reversed_only += sum((c, d, a, b) in y for a, b, c, d in guesses - y)
            mat = np.array(counts)
            matrices[arm] = mat
            agg = mat.sum(0)
            r[arm] = dict(
                counts=agg.tolist(),
                reverse_only=int(reversed_only),
                metrics=rates(agg).tolist(),
            )
        n = len(test)
        draws = np.random.default_rng(73).integers(n, size=(2000, n))
        delta = [rates(matrices[arm][draws].sum(1))[:, 2] for arm in ("learned", "cue")]
        r["f1_difference_ci95"] = np.quantile(
            delta[0] - delta[1], [0.025, 0.975]
        ).tolist()
    save(out / "external.json", report)
    print(json.dumps(report))


if __name__ == "__main__":
    {"freeze": freeze, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
