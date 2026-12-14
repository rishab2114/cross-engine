"""Token-aligned scientific roles and tentative, directed use relations."""

import functools
import operator
import re
from collections import Counter, defaultdict

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier

TYPES = ("Task", "Method", "Material", "Metric", "Generic", "OtherScientificTerm")


def train_labels(doc):
    out = ["O"] * sum(map(len, doc["sentences"]))
    # A BIO sequence can only represent one of two overlapping spans.
    for a, b, t in sorted(
        functools.reduce(operator.iadd, doc["ner"], []), key=lambda r: r[0] - r[1]
    ):
        if all(x == "O" for x in out[a : b + 1]):
            out[a : b + 1] = ["B" + t] + ["I" + t] * (b - a)
    return out


def decode(tags, sentences):
    spans = []
    offset = 0
    for sent in sentences:
        i = offset
        offset += len(sent)
        while i < offset:
            if tags[i] == "O":
                i += 1
                continue
            typ = tags[i][1:]
            j = i + 1
            while j < offset and tags[j] == "I" + typ:
                j += 1
            spans.append((i, j - 1, typ))
            i = j
    return spans


def pairs(spans, sentences):
    start = 0
    for s in sentences:
        entities = [p for p in spans if start <= p[0] <= p[1] < start + len(s)]
        for x in entities:
            for y in entities:
                if x != y:
                    yield x, y
        start += len(s)


def key(x, y):
    return (*x[:2], *y[:2])


def gold(doc):
    return {tuple(r[:4]) for s in doc["relations"] for r in s if r[4] == "USED-FOR"}


def between(words, x, y):
    a, b = sorted([x, y])
    return " ".join(words[a[1] + 1 : b[0]]).lower()


def pair_features(words, v, x, y):
    a, b = sorted([x, y])
    gap = between(words, x, y)
    mid = v[a[1] + 1 : b[0]]
    meta = [
        x[0] < y[0],
        len(mid) == 0,
        len(mid) <= 3,
        "for" in gap,
        "using" in gap,
        " to " in " " + gap + " ",
    ]
    meta += [z[2] == t for z in (x, y) for t in TYPES]
    return np.concatenate(
        [
            v[x[0]],
            v[y[0]],
            mid.mean(0) if len(mid) else np.zeros(v.shape[1], dtype="f"),
            np.array(meta, dtype="f") * 3,
        ]
    )


class Dictionary:
    def __init__(self, docs):
        lex = defaultdict(Counter)
        for d in docs:
            w = functools.reduce(operator.iadd, d["sentences"], [])
            for a, b, t in functools.reduce(operator.iadd, d["ner"], []):
                lex[" ".join(w[a : b + 1]).lower()][t] += 1
        self.lex = {k: v.most_common(1)[0][0] for k, v in lex.items()}

    def predict(self, sentences):
        spans = []
        n = 0
        for s in sentences:
            i = 0
            while i < len(s):
                for j in range(min(len(s), i + 12), i, -1):
                    tag = self.lex.get(" ".join(s[i:j]).lower())
                    if tag:
                        spans.append((n + i, n + j - 1, tag))
                        i = j
                        break
                else:
                    i += 1
            n += len(s)
        w = functools.reduce(operator.iadd, sentences, [])
        edges = {}
        for x, y in pairs(spans, sentences):
            gap = between(w, x, y)
            if re.search(r"\b(for|to)\b" if x < y else r"\b(via|using|with|by)\b", gap):
                edges[key(x, y)] = 1.0
        return spans, edges


def antecedent_features(w, v, x, y):
    u, z = [v[a : b + 1].mean(0) for a, b in (x, y)]
    first, last = [" ".join(w[a : b + 1]).casefold() for a, b in (x, y)]
    return [
        float(u @ z / (np.linalg.norm(u) * np.linalg.norm(z) + 1e-9)),
        np.log1p(y[0] - x[1]),
        first == last,
        first in last,
        last in first,
        w[x[1]].lower() == w[y[1]].lower(),
    ]


def preceding(sentences, mentions):
    start = 0
    for s in sentences:
        for y in mentions:
            if start <= y[0] < start + len(s):
                yield y, [x for x in mentions if x[1] < start]
        start += len(s)


class Reader:
    def __init__(self, docs, ctx):
        self.ctx = ctx
        self.dictionary = Dictionary(docs)
        vec = []
        tags = []
        relations = []
        labels = []
        antecedents = []
        same = []
        for d in docs:
            sentences = d["sentences"]
            v = ctx.encode(sentences)
            vec.append(v)
            tags.extend(train_labels(d))
            w = functools.reduce(operator.iadd, sentences, [])
            targets = gold(d)
            for x, y in pairs(functools.reduce(operator.iadd, d["ner"], []), sentences):
                relations.append(pair_features(w, v, x, y))
                labels.append(key(x, y) in targets)
            clusters = {tuple(m): i for i, c in enumerate(d["clusters"]) for m in c}
            for y, prior in preceding(sentences, sorted(clusters)):
                for x in prior:
                    antecedents.append(antecedent_features(w, v, x, y))
                    same.append(clusters[x] == clusters[y])
        self.coref = LogisticRegression(max_iter=500).fit(antecedents, same)
        self.names, tag_ids = np.unique(tags, return_inverse=True)
        self.tag = MLPClassifier(
            (96,), max_iter=24, early_stopping=True, n_iter_no_change=3, random_state=13
        ).fit(np.vstack(vec), tag_ids)
        self.relation = MLPClassifier(
            (48,), max_iter=18, early_stopping=True, n_iter_no_change=3, random_state=13
        ).fit(np.stack(relations), labels)

    def score_pairs(self, sentences, spans):
        v = self.ctx.encode(sentences)
        w = functools.reduce(operator.iadd, sentences, [])
        ps = list(pairs(spans, sentences))
        if not ps:
            return {}
        scores = self.relation.predict_proba(
            np.stack([pair_features(w, v, x, y) for x, y in ps])
        )[:, 1]
        return {key(x, y): float(p) for (x, y), p in zip(ps, scores, strict=True)}

    def predict(self, sentences):
        v = self.ctx.encode(sentences)
        prior, _ = self.dictionary.predict(sentences)
        spans = constrained(self.tag.predict_proba(v), self.names, sentences, prior)
        return spans, self.score_pairs(sentences, spans)

    def references(self, sentences, mentions):
        v = self.ctx.encode(sentences)
        w = functools.reduce(operator.iadd, sentences, [])
        for y, prior in preceding(sentences, sorted(mentions)):
            if prior:
                scores = self.coref.predict_proba(
                    [antecedent_features(w, v, x, y) for x in prior]
                )[:, 1]
                yield y, prior[-1], prior[int(scores.argmax())], float(scores.max())


def constrained(probs, names, sentences, prior):
    """Best legal BIO path with a soft exact-phrase bonus from training."""
    logp = np.log(np.maximum(probs, 1e-10))
    pos = {v: i for i, v in enumerate(names)}
    for a, b, t in prior:
        for i in range(a, b + 1):
            label = ("B" if i == a else "I") + t
            if label in pos:
                logp[i, pos[label]] += 1.25
    weights = np.zeros((len(names), len(names)))
    for i, before in enumerate(names):
        for j, after in enumerate(names):
            if after.startswith("I"):
                if before[1:] != after[1:]:
                    weights[i, j] = -np.inf
                else:
                    weights[i, j] = 0.45
    offset = 0
    result = []
    for sent in sentences:
        if not sent:
            continue
        scores = weights[pos["O"]] + logp[offset]
        trace = []
        for row in logp[offset + 1 : offset + len(sent)]:
            options = scores[:, None] + weights
            trace.append(options.argmax(0))
            scores = options.max(0) + row
        path = [scores.argmax()]
        for back in reversed(trace):
            path.append(back[path[-1]])
        result.extend(names[path[::-1]])
        offset += len(sent)
    return decode(result, sentences)


def procedure_baseline(sentences):
    """Project prior M1 procedure cues onto unique exact token boundaries only."""
    from types import SimpleNamespace

    from representation import parse

    edges = set()
    offset = 0
    for words in sentences:
        text = " ".join(words)
        op = parse(SimpleNamespace(text=text, uncertainty=()))
        if op and op.kind == "procedure":
            ports = []
            tokens = [x.casefold() for x in words]
            for label in (op.inputs[0], op.output):
                pieces = label.split()
                matches = [
                    i
                    for i in range(len(tokens))
                    if tokens[i : i + len(pieces)] == pieces
                ]
                if len(matches) == 1:
                    ports.extend(
                        [offset + matches[0], offset + matches[0] + len(pieces) - 1]
                    )
            if len(ports) == 4:
                edges.add(tuple(ports))
        offset += len(words)
    return edges
