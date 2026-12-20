"""Assemble typed evidence across context windows. No score imputation or truth gate."""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

ROLES = ("Method", "Task", "Material", "Metric")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, x):
    with path.open("x") as f:
        json.dump(x, f, sort_keys=True, indent=2)


def metrics(tp, n, g):
    return dict(
        correct=tp,
        predicted=n,
        gold=g,
        precision=tp / n if n else None,
        recall=tp / g if g else None,
        f1=2 * tp / (n + g) if n + g else None,
    )


def windows(sents, sections, n):
    return {
        "sentence": sents,
        "adjacent": [
            (sents[max(0, i - 1)][0], sents[min(len(sents) - 1, i + 1)][1])
            for i in range(len(sents))
        ],
        "block5": [
            (sents[i][0], sents[min(i + 4, len(sents) - 1)][1])
            for i in range(0, len(sents), 5)
        ],
        "section": sections,
        "document": [(0, n)],
    }


def assemble(doc, mentions, regions):
    """mentions are (start,end,role,canonical ID). Retain the narrowest witness per tuple."""
    result = {}
    for a, b in regions:
        groups = defaultdict(dict)
        for i, j, k, name in mentions:
            if a <= i < j <= b:
                groups[k].setdefault(name, (i, j))
        for key in product(*(groups[k] for k in ROLES)):
            if key not in result or b - a < result[key]["width"]:
                result[key] = dict(
                    work=doc,
                    width=b - a,
                    window=(a, b),
                    arguments={
                        k: dict(entity=v, span=groups[k][v]) for k, v in zip(ROLES, key)
                    },
                    status="co-occurrence only",
                )
    return result


def rank(query, train):
    freq = Counter()
    hits = Counter()
    dataset = Counter()
    no_dataset = Counter()
    metric = Counter()
    for work, rows in train.items():
        for method in {x[0] for x in rows}:
            freq[method] += 1
            dataset[method] += int(
                any(x[2] == query[1] for x in rows if x[0] == method)
            )
            metric[method] += int(any(x[3] == query[2] for x in rows if x[0] == method))
            no_dataset[method] += max(
                (x[1] == query[0]) + (x[3] == query[2]) for x in rows if x[0] == method
            )
            hits[method] += max(
                sum(a == b for a, b in zip(query, x[1:]))
                for x in rows
                if x[0] == method
            )
    return {
        "metric_only": sorted(freq, key=lambda m: (-metric[m], -freq[m], m)),
        "material_only": sorted(freq, key=lambda m: (-dataset[m], -freq[m], m)),
        "without_material": sorted(freq, key=lambda m: (-no_dataset[m], -freq[m], m)),
        "popularity": sorted(freq, key=lambda m: (-freq[m], m)),
        "shared_roles": sorted(freq, key=lambda m: (-hits[m], -freq[m], m)),
    }


def recover(gold, evidence, paired=False):
    # Leave one paper out. Hide all methods of a query together, merge duplicate targets.
    obs = defaultdict(list)
    per_work = defaultdict(Counter)
    for work, answers in gold.items():
        train = {k: v for k, v in evidence.items() if k != work}
        for q in sorted({x[1:] for x in answers}):
            ref = {x[0] for x in answers if x[1:] == q}
            for arm, order in rank(q, train).items():
                ranks = [i + 1 for i, m in enumerate(order) if m in ref]
                per_work[work][arm] += sum(i <= 5 for i in ranks)
                if arm == "shared_roles":
                    per_work[work]["total"] += len(ref)
                obs[arm].append(
                    [
                        len(ref),
                        len(ranks),
                        sum(i <= 5 for i in ranks),
                        1 / min(ranks) if ranks else 0,
                    ]
                )
    if paired:
        import random

        rng = random.Random(73)
        rows = [per_work[k] for k in sorted(per_work)]
        delta = []
        for _ in range(2000):
            draw = rng.choices(rows, k=len(rows))
            delta.append(
                sum(r["shared_roles"] - r["metric_only"] for r in draw)
                / sum(r["total"] for r in draw)
            )
        delta.sort()
        return dict(
            difference=(
                sum(r["shared_roles"] - r["metric_only"] for r in rows)
                / sum(r["total"] for r in rows)
            ),
            interval=[delta[49], delta[1949]],
            works=len(rows),
        )
    return {
        arm: dict(
            queries=len(rows),
            gold=sum(g),
            available=sum(a),
            hit5=sum(h),
            recall5=sum(h) / sum(g),
            mrr=sum(rr) / len(rows),
        )
        for arm, rows in obs.items()
        for g, a, h, rr in [zip(*rows)]
    }


def swap(rows):
    return {w: {(b, a, c, d) for a, b, c, d in r} for w, r in rows.items()}


def benchmark(path, out):
    docs = list(map(json.loads, path.open()))
    gold = {}
    evidence = defaultdict(dict)
    scores = defaultdict(Counter)
    example = None
    for d in docs:
        work = d["doc_id"]
        if work in gold:
            raise ValueError("duplicate document")
        gold[work] = {tuple(r[k] for k in ROLES) for r in d["n_ary_relations"]}
        names = defaultdict(set)
        for key, spans in d["coref"].items():
            for span in spans:
                names[tuple(span)].add(key)
        mentions = [
            (a, b, k, name) for a, b, k in d["ner"] for name in sorted(names[a, b])
        ]
        for mode, w in windows(d["sentences"], d["sections"], len(d["words"])).items():
            tuples = assemble(work, mentions, w)
            evidence[mode][work] = set(tuples)
            scores[mode].update(
                tp=len(gold[work] & set(tuples)), n=len(tuples), g=len(gold[work])
            )
            if mode == "document" and not example and tuples:
                example = tuples[sorted(tuples)[0]]
    save(
        out,
        dict(
            source=sha(path),
            works=len(gold),
            example=example,
            B={k: metrics(v["tp"], v["n"], v["g"]) for k, v in scores.items()},
            D={k: recover(gold, x) for k, x in evidence.items()},
            task_vs_metric=recover(swap(gold), swap(evidence["document"]), True),
            hidden_task={k: recover(swap(gold), swap(x)) for k, x in evidence.items()},
        ),
    )


if __name__ == "__main__":
    benchmark(*map(Path, sys.argv[1:]))
