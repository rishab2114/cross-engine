"""Score at character offsets. Never feed labels or reference tokens into raw inference."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import spacy
import torch
from deploy import overlay
from revised import setup
from scope_links import targets

from joint import A, Joint, P, frames, reference, spans
from train import data


def offsets(words, text):
    chars = [i for i, c in enumerate(text) if not c.isspace()]
    if "".join(words) != "".join(text[i] for i in chars):
        raise ValueError("source drift")
    pos = 0
    out = []
    for w in words:
        out.append((chars[pos], chars[pos + len(w) - 1] + 1))
        pos += len(w)
    return out


def project(x, off):
    if isinstance(x, str):
        return x
    if len(x) == 3 and isinstance(x[0], str):
        k, a, b = x
        if not 0 <= a < b <= len(off):
            raise ValueError("range")
        return k, off[a][0], off[b - 1][1]
    return tuple(project(y, off) for y in x)


def view(items, edges, off):
    t = targets(items, edges)
    t["triples"] = frames(edges)["triples"]
    for k in (A, P):
        t[k] = {e for e in items if e[0] == k}
    return {k: {project(e, off) for e in s} for k, s in t.items()}


def raw_input(nlp, text):
    doc = nlp(text)
    return (
        [(t.text, t.tag_, t.dep_, t.head.i, t.shape_) for t in doc],
        doc.tensor.copy(),
        [(t.idx, t.idx + len(t)) for t in doc],
    )


def detail(counter, gold, pred):
    for a, p, b, q in gold["qualified"]:
        missed = [
            name
            for name, item, key in [
                ("arg0", a, A),
                ("predicate", p, P),
                ("arg1", b, A),
                ("condition", q, "spans"),
            ]
            if item not in pred[key]
        ]
        for key in missed:
            counter[key] += 1
        if q not in pred["spans"]:
            counter[
                "partial_condition"
                if any(max(x[1], q[1]) < min(x[2], q[2]) for x in pred["spans"])
                else "no_overlap"
            ] += 1
        if missed:
            counter["any_missing"] += 1
        elif (a, p, b, q) in pred["qualified"]:
            counter["exact"] += 1
        else:
            counter["binding_only"] += 1
        if (a, p, b) in pred["triples"]:
            counter["core_exact"] += 1
        if (p, q, "modifier") in pred["links"]:
            counter["link_exact"] += 1


def score(ds, nlp, net, state, raw):
    counts = defaultdict(Counter)
    errors = defaultdict(Counter)
    records = []
    changed = 0
    for idx, (d, row, x) in enumerate(ds):
        if raw and not d.get("text"):
            continue
        text = d["text"] if raw else " ".join(d["tokens"])
        supplied = offsets(d["tokens"], text)
        if raw:
            row, x, off = raw_input(nlp, text)
        else:
            off = supplied
        changed += off != supplied
        base, pool, old, _, _, bounded = overlay(state, row, x, 1)
        prior = view(base, old, off)
        scope = view(pool, bounded, off)
        items, e, g = net.decode(x)
        joint = view(items, e, off)

        def pointers(g):
            return {project(y, off) for y in g}

        gen = pointers(g)
        _, _, proposals = net.decode(x, pool)
        hybrid = pointers(proposals)
        options = gen | hybrid
        agree = options & scope["qualified"]
        pred = {"prior": prior, "scope": scope, "joint": joint}
        for name, s in [
            ("generated", gen),
            ("generated_scope", hybrid),
            ("union", options),
            ("agreement", agree),
            ("disagreement", options - agree),
        ]:
            pred[name] = {"qualified": s}
        # Reference data enters scoring and the explicitly separated oracle intervention only.
        gold = view(spans(d), reference(d), supplied)
        if not raw:
            oi, oe, og = net.decode(x, spans(d))
            pred["oracle_spans"] = view(oi, oe, off)
            pred["oracle_generator"] = {"qualified": pointers(og)}
        for name, r in pred.items():
            if name in ("prior", "scope", "joint"):
                detail(errors[name], gold, r)
            for k, s in r.items():
                counts[name, k].update(
                    tp=len(s & gold[k]), pred=len(s), ref=len(gold[k])
                )
        records.append(
            dict(
                row=idx,
                generated=sorted(gen),
                generated_scope=sorted(hybrid),
                agreed=sorted(agree),
                exact=sorted(options & gold["qualified"]),
            )
        )
    result = {}
    for (name, k), c in counts.items():
        result.setdefault(name, {})[k] = [
            c["tp"],
            c["pred"],
            c["ref"],
            round(2 * c["tp"] / max(1, c["pred"] + c["ref"]), 4),
        ]
    return dict(
        n=len(records), changed=changed, metrics=result, breakdown=errors
    ), records


def run(seeds):
    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    state, seen = setup(
        *map(
            Path,
            [
                "../scope/vectors",
                "../../train.json",
                "../audit/models",
                "../scope/contextual",
            ],
        )
    )
    for seed in seeds:
        net = Joint()
        net.load_state_dict(torch.load(f"{seed}.pt", weights_only=True))
        net.eval()
        results = {}
        audit = {}
        for split, path in [
            ("pubmed", "../../claims.json"),
            ("cord", "../scope/cord.json"),
        ]:
            ds = data(path)
            if any(tuple(d["tokens"]) in seen for d, _, _ in ds):
                raise ValueError("train overlap")
            for raw in [True, False]:
                label = split + ("_raw" if raw else "_tokens")
                results[label], audit[label] = score(ds, nlp, net, state, raw)
                print(seed, label, results[label]["breakdown"], flush=True)
        for prefix, obj in [("results", results), ("audit", audit)]:
            with open(f"{prefix}{seed}.json", "x") as f:
                json.dump(
                    obj, f, sort_keys=True, indent=2 if prefix == "results" else None
                )


if __name__ == "__main__":
    run(sys.argv[1:])
