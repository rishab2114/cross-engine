"""Reference replacements are diagnostic ceilings, never production inputs."""

import json
from collections import Counter, defaultdict
from pathlib import Path

import spacy
from scope_links import infer, targets

from evaluate_joint import data, offsets, overlay, project, raw_input, setup
from joint import A, P, Q, frames, reference, spans


def run():
    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    state, _ = setup(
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
    binding = Counter()
    scores = defaultdict(Counter)
    miss = Counter()
    ceiling = Counter()
    details = []
    for idx, (d, _, _) in enumerate(data("../../claims.json")):
        text = d["text"]
        row, x, off = raw_input(nlp, text)
        _, pool, _, _, _, _ = overlay(state, row, x, 1)
        source = offsets(d["tokens"], text)
        gold = {project(s, source) for s in spans(d) if s[0] in (A, P, Q)}
        full = {project(c, source) for c in frames(reference(d))["qualified"]}
        starts = {i: n for n, (i, j) in enumerate(off)}
        ends = {j: n + 1 for n, (i, j) in enumerate(off)}
        available = {
            (k, starts[i], ends[j]) for k, i, j in gold if i in starts and j in ends
        }
        possible = {project(s, off) for s in available}
        pred = {project(s, off) for s in pool}
        for s in gold:
            if s not in possible:
                miss[s[0]] += 1
        for c in full:
            missing = [s[0] for s in c if s not in pred]
            ceiling["+".join(sorted(missing)) or "none"] += 1
            if set(c) - possible:
                miss["qualified"] += 1
        for kinds in [(), (Q,), (A,), (P,), (A, P), (Q, A), (Q, P), (Q, A, P)]:
            corrected = {s for s in pool if s[0] not in kinds} | {
                s for s in available if s[0] in kinds
            }
            edges = infer(row, sorted(corrected), state[2], state[3])["scoped"]
            got = {project(c, off) for c in frames(edges)["qualified"]}
            if len(kinds) == 3:
                links = {project(e, off) for e in edges}
                for a, p, b, q in full:
                    errors = [
                        r
                        for e, r in [(a, "arg0"), (b, "arg1"), (q, "modifier")]
                        if (p, e, r) not in links
                    ]
                    binding["+".join(errors) or "correct"] += 1
            have = {project(s, off) for s in corrected}
            scores["+".join(kinds) or "baseline"].update(
                correct=len(got & full),
                predicted=len(got),
                available=sum(set(c) <= have for c in full),
                reference=len(full),
            )
            if not kinds:
                details.append(
                    dict(
                        row=idx,
                        spans=sorted(have),
                        qualified=sorted(got),
                        links=sorted(
                            project(e, off) for e in targets(corrected, edges)["links"]
                        ),
                    )
                )
    for path, obj in [
        (
            "interventions.json",
            dict(binding=binding, scores=scores, tokenization=miss, missing=ceiling),
        ),
        ("raw.json", details),
    ]:
        with open(path, "x") as f:
            json.dump(
                obj, f, sort_keys=True, indent=2 if isinstance(obj, dict) else None
            )


if __name__ == "__main__":
    run()
