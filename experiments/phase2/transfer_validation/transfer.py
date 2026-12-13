"""Controlled small-scale method transfer. No retrieval from evaluation labels."""

import json
import re
import sys
import zipfile
from hashlib import sha256
from itertools import combinations, pairwise
from pathlib import Path

import numpy as np
from gensim.models import Word2Vec
from scipy.special import expit
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def pairs(texts, vocab):
    lists = []
    local = []
    for text in texts:
        words = [w for w in tokens(text) if w in vocab and w not in ENGLISH_STOP_WORDS]
        local.extend((a, b) for a, b in pairwise(words) if a != b)
        for m in re.finditer(
            r"\b[a-z]{3,}(?:,\s+[a-z]{3,})+(?:,?\s+(?:and|or)\s+[a-z]{3,})\b",
            text.lower(),
        ):
            group = [
                w for w in tokens(m[0]) if w in vocab and w not in ENGLISH_STOP_WORDS
            ]
            if len(group) >= 3:
                lists.extend(combinations(dict.fromkeys(group), 2))
    return lists, local


def synonyms(path, vocab):
    out = []
    with zipfile.ZipFile(path) as z:
        for pos in ["noun", "adj", "verb", "adv"]:
            for row in z.open("wordnet/data." + pos):
                if row[:1].isdigit():
                    fields = row.decode("latin1").split()
                    words = [
                        w.lower()
                        for w in fields[4 : 4 + 2 * int(fields[3], 16) : 2]
                        if w.lower() in vocab
                    ]
                    out.extend(combinations(dict.fromkeys(words), 2))
    return sorted(set(out))


def load(path):
    rows = [
        line.rstrip().split("\t")
        for line in path.read_text(encoding="utf-8-sig").splitlines()[1:]
    ]
    return [(tokens(a), tokens(b)) for _, _, _, a, b in rows], np.array(
        [int(x[0]) for x in rows]
    )


def update(v, pairs, neg, rate=0.025):
    # Accumulate both endpoint gradients before applying a mini-batch.
    for i in range(0, len(pairs), 32):
        a, b = pairs[i : i + 32].T
        targets = np.column_stack([b, neg[i : i + 32]])
        x, y = v[a], v[targets]
        delta = -expit(np.einsum("ij,ikj->ik", x, y))
        delta[:, 0] += 1
        np.add.at(v, a, rate * np.einsum("ik,ikj->ij", delta, y))
        np.add.at(v, targets, rate * delta[:, :, None] * x[:, None, :])


def features(xy, lookup):
    def vector(words):
        return np.mean([lookup[w] for w in words], axis=0)

    a, b = np.array([(vector(x), vector(y)) for x, y in xy]).transpose(1, 0, 2)
    return np.column_stack(
        [
            np.sum(a * b, axis=1)
            / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)),
            np.linalg.norm(a - b, axis=1),
        ]
    )


def predict(X, y):
    return (
        make_pipeline(StandardScaler(), SVC(C=1, gamma="scale"))
        .fit(X[: len(y)], y)
        .predict(X[len(y) :])
    )


def score(y, p):
    return np.array([(p == y).mean(), 2 * (p * y).sum() / (p.sum() + y.sum())])


def bootstrap(test, preds):
    rng = np.random.default_rng(13)
    keys = ["plain", "shuffled", "local", "dictionary"]
    draws = []
    # Paired sample weights shared by all runs.
    for _ in range(20):
        w = rng.multinomial(len(test), np.ones(len(test)) / len(test), size=100).astype(
            float
        )
        block = []
        for k in ["list"] + keys:
            p = np.array(preds[k], float).T
            acc = (w @ (p == test[:, None])) / len(test)
            f = 2 * (w @ (p * test[:, None])) / (w @ p + (w @ test)[:, None])
            block.append(np.column_stack([acc.mean(1), f.mean(1)]))
        draws.append(np.array([block[0] - b for b in block[1:]]))
    return {
        k: np.quantile(v, [0.025, 0.975], axis=0).tolist()
        for k, v in zip(keys, np.concatenate(draws, axis=1))
    }


def run(folder, history):
    raw = list(map(json.loads, history.open()))
    assert all(a["year"] <= 2016 for a in raw)
    texts = [a["text"] for a in raw]
    corpus = [tokens(t) for t in texts]
    train, y = load(folder / "train.tsv")
    test, z = load(folder / "test.tsv")
    xy = train + test
    words = [w for pair in xy for sent in pair for w in sent]

    def model(seed):
        m = Word2Vec(
            vector_size=50,
            min_count=2,
            window=8,
            sg=0,
            negative=10,
            workers=1,
            seed=seed,
        )
        m.build_vocab(corpus)
        return m

    vocab = model(13).wv.key_to_index
    lists, local = pairs(texts, vocab)
    dictionary = synonyms(folder / "wordnet.zip", vocab)
    n = min(len(lists), len(dictionary), len(local))
    assert n > 0

    def sentences(rows):
        return {tuple(t) for pair in rows for t in pair}

    report = {
        "hashes": {
            p.name: sha256(p.read_bytes()).hexdigest()
            for p in [
                history,
                folder / "train.tsv",
                folder / "test.tsv",
                folder / "wordnet.zip",
            ]
        },
        "abstracts": len({a["work"] for a in raw}),
        "vocabulary": len(vocab),
        "tokens": sum(map(len, corpus)),
        "train": len(y),
        "test": len(z),
        "positive_test": int(z.sum()),
        "test_token_coverage": np.mean(
            [w in vocab for pair in test for sent in pair for w in sent]
        ),
        "shared_sentences": len(sentences(train) & sentences(test)),
        "shared_pairs": len(
            {tuple(sorted(map(tuple, p))) for p in train}
            & {tuple(sorted(map(tuple, p))) for p in test}
        ),
        "embedding_overlap": len(set(map(tuple, corpus)) & sentences(xy)),
        "pair_pools": [len(lists), len(local), len(dictionary)],
        "aux_per_epoch": n,
    }
    known = sentences(train)
    clean = np.array([not (sentences([pair]) & known) for pair in test])
    preds = {k: [] for k in ["plain", "list", "shuffled", "local", "dictionary"]}
    for seed in range(13, 18):
        rng = np.random.default_rng(seed)

        def sample(pool, rng=rng):
            return np.array(
                [
                    (vocab[pool[i][0]], vocab[pool[i][1]])
                    for i in rng.choice(len(pool), n, replace=False)
                ]
            )

        lp = sample(lists)
        arms = {
            "plain": None,
            "list": lp,
            "shuffled": np.column_stack([lp[:, 0], rng.permutation(lp[:, 1])]),
            "local": sample(local),
            "dictionary": sample(dictionary),
        }
        negatives = rng.integers(len(vocab), size=(3, n, 10))
        orders = [rng.permutation(n) for _ in range(3)]
        unknown = {
            w: rng.normal(0, 0.1, 50).astype("f")
            for w in sorted(set(words) - vocab.keys())
        }
        for arm, extra in arms.items():
            m = model(seed)
            assert m.wv.key_to_index == vocab
            for epoch in range(3):
                m.train(
                    corpus,
                    total_examples=len(corpus),
                    epochs=1,
                    start_alpha=0.025 - 0.008 * epoch,
                    end_alpha=0.017 - 0.008 * epoch,
                )
                if extra is not None:
                    update(m.wv.vectors, extra[orders[epoch]], negatives[epoch])
            lookup = {w: m.wv[w] if w in vocab else unknown[w] for w in set(words)}
            preds[arm].append(predict(features(xy, lookup), y))
        print(seed, "done", file=sys.stderr, flush=True)
    report["metrics"] = ["accuracy", "positive_f1"]
    report["per_seed"] = {
        k: [score(z, p).tolist() for p in v] for k, v in preds.items()
    }
    report["means"] = {
        k: np.mean(v, axis=0).tolist() for k, v in report["per_seed"].items()
    }
    majority = int(y.mean() >= 0.5)
    report["majority"] = score(z, np.full_like(z, majority)).tolist()
    lex = np.array([[len(set(a) & set(b)) / len(set(a) | set(b))] for a, b in xy])
    report["jaccard_svc"] = score(z, predict(lex, y)).tolist()
    report["list_minus_paired_95"] = bootstrap(z, preds)
    sub = {k: [p[clean] for p in v] for k, v in preds.items()}
    clean_y = z[clean]
    report["disjoint"] = {
        "n": int(clean.sum()),
        "positive": int(clean_y.sum()),
        "means": {
            k: np.mean([score(clean_y, p) for p in v], axis=0).tolist()
            for k, v in sub.items()
        },
        "majority": score(clean_y, np.full_like(clean_y, majority)).tolist(),
        "jaccard_svc": score(clean_y, predict(lex, y)[clean]).tolist(),
        "list_minus_paired_95": bootstrap(clean_y, sub),
    }
    return report


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), indent=2))
