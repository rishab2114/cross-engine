import hashlib
import json
import random
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pycrfsuite
import spacy
from evaluate_joint import offsets, overlay, raw_input, setup, view
from learner import examples, feats, reference, spans
from scope_links import attach, infer
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from spacy.tokens import Doc

from lab import lab

KINDS = ("factor", "association", "qualifier")


def checked(path, key):
    b = Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest() != key:
        raise ValueError("untrusted feedback")
    return json.loads(b)


def mask(words, i):
    return {
        str(j): words[i + j].lower() if 0 <= i + j < len(words) else "_"
        for j in [-2, -1, 1, 2]
    }


class Context:
    def __init__(self, docs):
        self.vec = DictVectorizer()
        freq = Counter(w.lower() for d in docs for w in d)
        x, y = zip(
            *[
                (mask(d, i), w.lower() if freq[w.lower()] >= 8 else "rare")
                for d in docs
                for i, w in enumerate(d)
            ]
        )
        self.model = LogisticRegression(max_iter=60, random_state=73).fit(
            self.vec.fit_transform(x), y
        )

    def features(self, row):
        w = [r[0] for r in row]
        probs = self.model.predict_proba(
            self.vec.transform([mask(w, i) for i in range(len(w))])
        )
        return [
            f + ["masked=" + self.model.classes_[j] for j in p.argsort()[-3:]]
            for p, f in zip(probs, feats(row))
        ]


def role_features(row, items):
    for p, e, f in examples(row, sorted(items)):
        if e[0] not in ("factor", "qualifier"):
            continue
        side = f["side"]
        f = dict(f)
        f.update(
            tag=row[p[1]][1],
            tree_side=side + str(f["tree"]),
            position=side + str(f["gap"]),
            voice=side + row[p[1]][1] + f["dep"],
        )
        yield p, e, f


def fit(rows, out):
    out.mkdir()
    for k in KINDS:
        m = pycrfsuite.Trainer(verbose=False)
        for d, row, x in rows:
            y = ["O"] * len(row)
            for t, a, b in spans(d):
                if t == k:
                    y[a:b] = ["B"] + ["I"] * (b - a - 1)
            m.append(x, y)
        m.set_params(
            {
                "max_iterations": 50,
                "c1": 0.05,
                "c2": 0.2,
                "feature.possible_transitions": True,
            }
        )
        m.train(str(out / (k + ".crf")))
    pairs = []
    for d, row, _ in rows:
        ref = reference(d)
        for p, e, f in role_features(row, [s for s in spans(d) if s[0] in KINDS]):
            pairs.append(
                (f, [int((p, e, k) in ref) for k in ["arg0", "arg1", "modifier"]])
            )
    vec = DictVectorizer()
    X = vec.fit_transform([f for f, y in pairs])
    models = [
        LogisticRegression(max_iter=300, solver="liblinear", random_state=73).fit(X, y)
        for y in zip(*(y for f, y in pairs))
    ]
    np.savez(
        out / "roles.npz",
        w=np.stack([m.coef_[0] for m in models]),
        b=np.array([m.intercept_[0] for m in models]),
    )
    (out / "columns.json").write_text(json.dumps(vec.get_feature_names_out().tolist()))


def restore(out):
    tags = {}
    for k in KINDS:
        t = pycrfsuite.Tagger()
        t.open(str(out / (k + ".crf")))
        tags[k] = t
    v = DictVectorizer()
    v.feature_names_ = json.loads((out / "columns.json").read_text())
    v.vocabulary_ = {k: i for i, k in enumerate(v.feature_names_)}
    with np.load(out / "roles.npz") as f:
        return tags, v, f["w"], f["b"]


def propose(model, x):
    items = set()
    unc = 0
    for k, t in model[0].items():
        a = None
        y = t.tag(x)
        unc += sum(1 - t.marginal(label, i) for i, label in enumerate(y)) / len(y)
        for i, label in enumerate(y + ["O"]):
            if a is not None and label != "I":
                items.add((k, a, i))
                a = None
            if a is None and label != "O":
                a = i
    return items, unc


def bind(m, row, items):
    _, v, w, b = m
    edges = set()
    pairs = list(role_features(row, items))
    if pairs:
        z = v.transform([f for _, _, f in pairs]) @ w.T + b
        for (p, e, _), s in zip(pairs, z):
            if e[0] == "qualifier":
                if s[2] > 0:
                    edges.add((p, e, "modifier"))
            else:
                j = int(s[:2].argmax())
                if s[j] > 0:
                    edges.add((p, e, "arg" + str(j)))
    return attach([r[0] for r in row], items, edges, "scoped")


def summarize(rows):
    out = {}
    for k in rows[0]:
        a, b, c = map(int, np.sum([r[k] for r in rows], axis=0))
        out[k] = [a, b, c, 2 * a / max(1, b + c)]
    return out


def compare(pred, gold):
    return {k: [len(s & gold[k]), len(s), len(gold[k])] for k, s in pred.items()}


def better(a, b):
    delta = [a[k][-1] - b[k][-1] for k in ["qualified", "triples", "spans"]]
    return min(delta) >= 0 and max(delta) > 0


def prepare(nlp, ds, ctx, raw=False):
    rows = []
    for d in ds:
        if raw:
            text = d["text"]
            row, x, off = raw_input(nlp, text)
        else:
            text = " ".join(d["tokens"])
            doc = nlp(Doc(nlp.vocab, words=d["tokens"]))
            row = [(t.text, t.tag_, t.dep_, t.head.i, t.shape_) for t in doc]
            x = doc.tensor.copy()
            off = offsets(d["tokens"], text)
        rows.append((row, ctx.features(row), list(feats(row)), x, off))
    return rows


def gold(d, raw=False):
    text = d["text"] if raw else " ".join(d["tokens"])
    return view(spans(d), reference(d), offsets(d["tokens"], text))


def run(out):
    out.mkdir()
    ds = checked(
        "../../../train.json",
        "a561593cedd2dc3bf6259a6002c5562a9bffeb4cb11d2f6f2d50235706fa8ec6",
    )
    val = checked(
        "../../val.json",
        "34185238c240720a205afdf7ce141ebf22689bd2b4da712411d62e249270abca",
    )
    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    ctx = Context([d["tokens"] for d in ds])
    sim, lab_results = lab()
    pool = prepare(nlp, ds, ctx)
    dev = prepare(nlp, val, ctx)
    aug = prepare(nlp, sim, ctx)
    order = list(range(len(ds)))
    random.Random(73).shuffle(order)
    selected = order[:48]
    history = {}
    champ = None

    def train(name, ids, feature=1, physics=False):
        if len(ids) != len(set(ids)) or not set(ids) <= set(order):
            raise ValueError("invalid feedback IDs")
        data = [(ds[i], pool[i][0], pool[i][feature]) for i in ids]
        if physics:
            data.extend((d, r[0], r[feature]) for d, r in zip(sim, aug, strict=True))
        fit(data, out / name)
        m = restore(out / name)
        scores = []
        for d, r in zip(val, dev, strict=True):
            items, _ = propose(m, r[feature])
            scores.append(compare(view(items, bind(m, r[0], items), r[4]), gold(d)))
        history[name] = dict(
            selected=list(ids), feature=feature, validation=summarize(scores)
        )
        print(name, history[name]["validation"]["qualified"], flush=True)
        return m

    for n in (48, 80, 112):
        name = "active" + str(n)
        m = train(name, selected)
        if champ is None or better(
            history[name]["validation"], history[champ]["validation"]
        ):
            champ = name
        history[name]["retained"] = champ
        if n < 112:
            ranked = sorted(
                ((-propose(m, pool[i][1])[1], i) for i in order if i not in selected)
            )
            selected.extend(i for _, i in ranked[:32])
    train("random112", order[:112])
    train("plain112", selected, 2)
    train("physics112", selected, 1, True)
    train("all238", order)
    train("plain238", order, 2)
    (out / "frozen.json").write_text(
        json.dumps(dict(history=history, champion=champ, lab=lab_results), indent=2)
    )
    evaluate(out, nlp, ctx, ds, val)


def evaluate(out, nlp, ctx, ds, val):
    frozen = json.loads((out / "frozen.json").read_text())
    models = {k: (restore(out / k), v["feature"]) for k, v in frozen["history"].items()}
    state, _ = setup(
        *map(
            Path,
            [
                "../../scope/vectors",
                "../../../train.json",
                "../../audit/models",
                "../../scope/contextual",
            ],
        )
    )
    pub = checked(
        "../../../claims.json",
        "6c5a43cf60dccc11f6bc81192093d941afbe0ad3509d4301a2d665e355382a81",
    )
    archive = Path("../../../claim.tgz")
    if (
        hashlib.sha256(archive.read_bytes()).hexdigest()
        != "0a22c7745df410bf742b8ec11e3cf4ac002aa241774b83e0405b4419a9f38f02"
    ):
        raise ValueError("archive")
    with tarfile.open(archive) as t:
        cord = json.load(t.extractfile("SciClaim-main/CORD-19/train_pos_cord_117.json"))

    def key(d):
        return "".join(d["tokens"]).lower()

    seen = {key(d) for d in ds + val}
    results = {}
    for label, docs, raw in [
        ("pubmed", pub, True),
        ("cord", cord, False),
        ("cord_raw", [d for d in cord if d.get("text")], True),
    ]:
        clean = [d for d in docs if key(d) not in seen]
        counts = defaultdict(list)
        receipts = []
        for idx, (d, (row, f, plain, x, off)) in enumerate(
            zip(clean, prepare(nlp, clean, ctx, raw), strict=True)
        ):
            base, pool, old, _, _, scope = overlay(state, row, x, 1)
            predictions = {
                "prior": view(base, old, off),
                "scope": view(pool, scope, off),
            }
            for name, (m, j) in models.items():
                items, _ = propose(m, f if j == 1 else plain)
                predictions[name] = view(items, bind(m, row, items), off)
                if name in ("all238", "plain238"):
                    predictions[name + "_prior_roles"] = view(
                        items,
                        infer(row, sorted(items), state[2], state[3])["scoped"],
                        off,
                    )
                predictions[name + "_fixed"] = view(pool, bind(m, row, pool), off)
            ref = gold(d, raw)
            for name, p in predictions.items():
                counts[name].append(compare(p, ref))
            receipts.append(
                dict(
                    index=idx,
                    proposals={
                        name: sorted(p["qualified"])
                        for name, p in predictions.items()
                        if p["qualified"]
                    },
                )
            )
        draws = np.random.default_rng(73).integers(0, len(clean), (2000, len(clean)))

        def bootstrap(name):
            a, b, c = np.array([r["qualified"] for r in counts[name]])[draws].sum(1).T
            return 2 * a / np.maximum(b + c, 1)

        diffs = {
            k: np.quantile(bootstrap(k) - bootstrap("prior"), [0.025, 0.975]).tolist()
            for k in counts
        }
        results[label] = dict(
            paired_delta_f1=diffs,
            n=len(clean),
            excluded=len(docs) - len(clean),
            arms={k: summarize(v) for k, v in counts.items()},
        )
        (out / (label + ".json")).write_text(json.dumps(receipts))
        print(
            label,
            {k: v["qualified"][:3] for k, v in results[label]["arms"].items()},
            flush=True,
        )
    (out / "results.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
