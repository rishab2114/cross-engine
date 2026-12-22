"""Pair a common model with flat retrieval and Cross Engine's facet traversal."""

import gzip
import hashlib
import itertools
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path

from discover import Index
from explore import cache, pack
from sklearn.feature_extraction.text import TfidfVectorizer

INPUTS = {
    "cache": (
        "Reduce cache misses for online web requests. Evict minimum weighted score.",
        "last access time, log lifetime frequency, log decayed frequency",
        (0, 1, 0),
    ),
    "packing": (
        "Reduce bin count for online packing. Select the feasible bin with minimum weighted score.",
        "residual capacity rank, creation order rank, item count rank",
        (1, 0, 0),
    ),
}
GRAMMAR = r"""
root ::= "[" rule "," rule "," rule "]"
rule ::= "[" number "," number "," number "]"
number ::= "-"? [0-4]
"""


def checked(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Input changed: {path}")
    return path


def retrieve(query, atoms):
    ordered = sorted(atoms, key=lambda a: a["id"])
    vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    matrix = vectorizer.fit_transform(a["text"] for a in ordered)
    scores = (matrix @ vectorizer.transform([query]).T).toarray().ravel()
    flat = sorted(range(len(ordered)), key=lambda i: -scores[i])[:2]
    index = Index(ordered)
    by_id = {a["id"]: a for a in ordered}
    first = index.rank(query, "problem", "cluster", 1)[0][0]
    linked = index.rank(by_id[first]["text"], "method", "cluster", 3)
    second = next(i for i, _ in linked if i != first)
    return {
        "flat": [ordered[i] for i in flat],
        "facets": [by_id[i] for i in (first, second)],
    }


def propose(model, library, output):
    from llama_cpp import Llama, LlamaGrammar

    atoms = list(
        json.loads(
            checked(
                library,
                "c8a39ab01312399d263a46e983e7d1fac430594909dd5aaa1091f147eb57fa1d",
            ).read_text()
        ).values()
    )
    engine = Llama(
        model_path=str(model), n_ctx=1024, n_threads=1, n_threads_batch=1, verbose=False
    )
    trials = {}
    for name, (objective, features, _) in INPUTS.items():
        trials[name] = {}
        for arm, docs in retrieve(objective + " " + features, atoms).items():
            notes = "\n".join(a["text"][:310] for a in docs)
            prompt = (
                "<|im_start|>system\nReturn only a JSON array. Do not explain.<|im_end|>\n"
                "<|im_start|>user\n"
                + objective
                + " The score components in order are: "
                + features
                + ". Propose three different weight vectors to compete with the default rule. "
                "Each integer weight is from -4 through 4 and can be negative. You may submit speculative rules. "
                "Reference notes:\n" + notes + "<|im_end|>\n<|im_start|>assistant\n"
            )
            result = engine.create_completion(
                prompt,
                max_tokens=80,
                temperature=0,
                seed=73,
                grammar=LlamaGrammar.from_string(GRAMMAR, verbose=False),
            )
            record = result["choices"][0]
            trials[name][arm] = {
                "prompt": prompt,
                "sources": [a["id"] for a in docs],
                "response": record["text"],
                "finish": record["finish_reason"],
                "usage": result["usage"],
            }
            print(name, arm, record["text"], flush=True)
    save(
        output,
        {
            "model": engine.metadata.get("general.name"),
            "sha256": hashlib.file_digest(model.open("rb"), "sha256").hexdigest(),
            "trials": trials,
        },
    )


def load_cache(path):
    checked(path, "14995aed0ba4558ab832613ebea9a3ef2d87cb4297fc67f5694e0032bbb6b788")
    ids, stream = {}, []
    filter_request = re.compile(
        rb'"GET\s+([^\s"?]+)(?:\?[^\s"]*)?(?:\s+[^"]*)?"\s+200\s+'
    )
    with gzip.open(path) as file:
        for line in file:
            hit = filter_request.search(line)
            if hit:
                stream.append(ids.setdefault(hit[1], len(ids)))
    size = 4096
    old = [i * (len(stream) - size) // 19 for i in range(20)]
    new = sorted([i + size for i in old[:-1]] + [old[0] + 2 * size])
    assert all(abs(i - j) >= size for i in new for j in old)
    assert all(b - a >= size for a, b in itertools.pairwise(new))
    return [(i, stream[i : i + size]) for i in new]


def load_pack(path):
    checked(path, "24ef075e7f6f26f55dddba907d2d4fc117b04ac543e0a35d595b3635435e1e02")
    tokens = iter(path.read_text().split())
    assert int(next(tokens)) == 20
    data = []
    for _ in range(20):
        name = next(tokens)
        capacity, count, reference = [int(next(tokens)) for _ in range(3)]
        items = [int(next(tokens)) for _ in range(count)]
        assert all(0 < value <= capacity for value in items)
        data.append((name, (capacity, items, reference)))
    assert next(tokens, None) is None
    return data


def canonical(rule):
    scale = math.gcd(*rule)
    return tuple(w // scale for w in rule) if scale else None


def parse(response, anchor):
    try:
        rows = json.loads(response)
    except ValueError:
        return [anchor]
    rules = [anchor]
    if not isinstance(rows, list) or len(rows) != 3:
        return rules
    for row in rows:
        if (
            isinstance(row, list)
            and len(row) == 3
            and all(type(x) is int and -4 <= x <= 4 for x in row)
        ):
            rule = canonical(row)
            if rule and rule not in rules:
                rules.append(rule)
    return rules


def experiment(name, records, candidates):
    fn = cache if name == "cache" else pack
    anchor = INPUTS[name][2]
    rng = random.Random(73)
    universe = sorted(
        {canonical(w) for w in itertools.product(range(-4, 5), repeat=3)}
        - {None, anchor}
    )
    models = {arm: parse(row["response"], anchor) for arm, row in candidates.items()}
    portfolios = {"anchor": [anchor], **models}
    for i in range(100):
        portfolios[f"random_{i}"] = [anchor, *rng.sample(universe, 3)]
    dev = {
        rule: [fn(case, rule) for _, case in records[:5]]
        for rule in sorted(set(itertools.chain.from_iterable(portfolios.values())))
    }
    picks = {
        arm: min(
            rules, key=lambda rule: (sum(dev[rule]), rule != anchor, rules.index(rule))
        )
        for arm, rules in portfolios.items()
    }
    test = {
        rule: [fn(case, rule) for _, case in records[5:]]
        for rule in sorted(set(picks.values()))
    }
    values = {arm: test[rule] for arm, rule in picks.items()}
    totals = {arm: sum(loss) for arm, loss in values.items()}
    comparisons = {}
    for comparator in ("flat", "anchor"):
        base = values[comparator]
        gains = [a - b for a, b in zip(base, values["facets"], strict=True)]
        comparisons[comparator] = {
            "fraction_improvement": sum(gains) / sum(base),
            "wins": sum(x > 0 for x in gains),
            "ties": gains.count(0),
            "losses": sum(x < 0 for x in gains),
        }
    return {
        "case_ids": [i for i, _ in records],
        "model_portfolios": models,
        "picks": picks,
        "totals": totals,
        "case_losses": values,
        "comparisons": comparisons,
        "random_mean": statistics.mean(
            v for k, v in totals.items() if k.startswith("random_")
        ),
        "dev": [{"rule": rule, "losses": loss} for rule, loss in dev.items()],
    }


def save(path, obj):
    with Path(path).open("x") as file:
        json.dump(obj, file, indent=2)


def main():
    mode, *args = sys.argv[1:]
    if mode == "propose":
        propose(*map(Path, args))
    elif mode == "score":
        proposals, nasa, bins, output = map(Path, args)
        trials = json.loads(proposals.read_text())["trials"]
        scores = {
            "cache": experiment("cache", load_cache(nasa), trials["cache"]),
            "packing": experiment("packing", load_pack(bins), trials["packing"]),
        }
        save(output, scores)
        for name, result in scores.items():
            print(
                name,
                {k: result["totals"][k] for k in ("anchor", "flat", "facets")},
                result["random_mean"],
                result["comparisons"],
            )
    else:
        raise ValueError(mode)


if __name__ == "__main__":
    main()
