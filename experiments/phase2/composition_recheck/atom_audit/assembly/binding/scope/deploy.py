"""Experimental evidence overlay. Preserve prior edges and all missing conditions explicitly."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from apply import project
from assembly import save, sha
from interfaces import load, read_data
from learner import extract, frames

from direction import assertion
from phrases import corpus, predict, select
from polarity import features, fit_sign
from revised import setup
from scope_links import infer
from token_model import decode


def overlay(state, row, v, threshold):
    old, encoder, linker, args, cnn = state
    existing = set(extract(old, row))
    dense = decode(cnn, row, v)
    proposed = select(predict(encoder, v), threshold)
    union = existing | {t for t in dense | proposed if t[0] == "qualifier"}
    baseline = infer(row, sorted(existing), linker, args)["base"]
    options = infer(row, sorted(union), linker, args)
    coordinated = options["scoped"] - options["base"]
    return existing, union, baseline, options["base"], coordinated, options["scoped"]


def run(base, binding, cache, cnn, calibration, out):
    state, _ = setup(cache, binding / "../train.json", binding / "audit/models", cnn)
    vec, sign_model = fit_sign(cache, binding / "../train.json")
    threshold = load(calibration)["selected"]
    rows, docs = read_data(
        base / "build/propositions.json", base / "../../composition_2b/design.json"
    )
    old = load(binding / "domain/frames.json")
    parsed = corpus(binding / "domain/sentences.json", cache)
    out.mkdir()
    counts = Counter()
    records = []
    by_key = {}
    for record, (d, row, v) in zip(old, parsed, strict=True):
        a, b = record["parent"]
        work = record["work"]
        raw = docs[work]["abstract"][a:b]
        words = list(re.finditer(r"\w+(?:[-']\w+)*|[^\w\s]", raw))
        offsets = [(a + t.start(), a + t.end()) for t in words]
        if [t[0] for t in words] != d["tokens"]:
            raise ValueError("text drift")
        existing, union, baseline, expanded, shared, bounded = overlay(
            state, row, v, threshold
        )
        if project(frames(baseline), offsets) != record["hybrid"]:
            raise ValueError("baseline drift")
        combined = baseline | expanded | shared
        counts["bounded_qualified"] += len(frames(bounded)["qualified"])
        counts["cross_boundary_warnings"] += len(combined - bounded)

        def loc(e):
            return [offsets[e[1]][0], offsets[e[2] - 1][1]]

        condition_spans = [e for e in sorted(union) if e[0] == "qualifier"]
        counts["new_spans"] += len(union - existing)
        counts["overlapping_pairs"] += sum(
            max(t[1], s[1]) < min(t[2], s[2])
            for j, t in enumerate(condition_spans)
            for s in condition_spans[:j]
        )
        counts["shared_additions"] += len(shared)
        counts["links_added"] += len(combined - baseline)
        counts["prior_qualified"] += len(frames(baseline)["qualified"])
        counts["alternative_qualified"] += len(frames(combined)["qualified"])
        candidates = []
        for u, p, w in sorted(frames(combined)["triples"]):
            cond = sorted(
                t[1:]
                for h, t, k in combined
                if h == p and t[0] == "qualifier" and (h, t, k) in bounded
            )
            r = assertion(row, u[1:], p[1:], w[1:], cond)
            counts["triples"] += 1
            counts["direction_resolved"] += r is not None
            flags = (
                None
                if r is None
                else dict(
                    relation=r.relation,
                    negated=r.negated,
                    sign=r.sign,
                    tentative=r.tentative,
                    order="symmetric"
                    if r.relation == "association"
                    else ("forward" if r.source == normalize(row, u) else "reverse"),
                )
            )
            sign = sign_model.predict(vec.transform([features(p, row)]))[0]
            counts[str(sign)] += 1
            if (
                r
                and r.sign
                and sign != "unmarked"
                and (r.sign == 1) != (sign == "sign+")
            ):
                counts["sign_disagreement"] += 1
            candidates.append(
                dict(
                    learned_sign=str(sign),
                    arguments=[loc(u), loc(p), loc(w)],
                    direction=flags,
                    conditions=[
                        dict(
                            span=loc(q),
                            in_scope=(p, q, "modifier") in bounded,
                            origin="prior"
                            if (p, q, "modifier") in baseline
                            else (
                                "coordination"
                                if (p, q, "modifier") in shared
                                else "additional_span"
                            ),
                        )
                        for q in condition_spans
                        if (p, q, "modifier") in combined
                    ],
                )
            )
        by_key[(work, a, b)] = len(records)
        records.append(
            dict(
                work=work,
                version=record["version"],
                parent=[a, b],
                qualifiers=[loc(e) for e in condition_spans],
                candidates=candidates,
            )
        )
    index = []
    for r in rows:
        i = by_key[(r["work"], r["parent"]["start"], r["parent"]["end"])]
        l, h = r["predicate"]["start"], r["predicate"]["end"]
        hits = [
            j
            for j, t in enumerate(records[i]["candidates"])
            if t["arguments"][1][0] < h and l < t["arguments"][1][1]
        ]
        index.append([r["uid"], i, hits])
    for name, data in [("records", records), ("index", index)]:
        with (out / (name + ".jsonl")).open("x") as f:
            for x in data:
                print(json.dumps(x, separators=(",", ":"), sort_keys=True), file=f)
    save(
        out / "summary.json",
        dict(
            counts=counts,
            occurrences=len(index),
            sentences=len(records),
            works=len(docs),
            hashes={n: sha(out / (n + ".jsonl")) for n in ("records", "index")},
        ),
    )


def normalize(row, e):
    from direction import clean

    return clean(" ".join(t[0] for t in row[e[1] : e[2]]))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
