"""Score frozen canonical transfer candidate lists against the spent SciERC split."""

import hashlib
import json
import math
import sys
from pathlib import Path


def assess(test, proposals, orders):
    data = json.loads(proposals.read_text())
    rankings = json.loads(orders.read_text())["orders"]
    docs = {r["doc_key"]: r for r in map(json.loads, test.read_text().splitlines())}
    labels = {}
    for uid, u in data["units"].items():
        doc = docs[u["work"]]
        h = hashlib.sha256(
            json.dumps([doc["doc_key"], doc["sentences"]], sort_keys=True).encode()
        ).hexdigest()
        if h != u["version"]:
            raise ValueError("wrong source version")
        tokens = sum(doc["sentences"], [])
        a, b, c, d = [
            int(i) for pair in u["locator"].split("/")[-2:] for i in pair.split(":")
        ]
        if not (0 <= a <= b < len(tokens) and 0 <= c <= d < len(tokens)):
            raise ValueError("invalid offsets")
        if u["text"] != " ".join(tokens[a : b + 1]) + " USED-FOR " + " ".join(
            tokens[c : d + 1]
        ):
            raise ValueError("bad source")
        entities = sum(doc["ner"], [])
        edge = [a, b, c, d, "USED-FOR"] in sum(doc["relations"], [])
        labels[uid] = (
            edge,
            edge and [a, b, "Method"] in entities and [c, d, "Task"] in entities,
        )
    pool = [tuple(p["support"]) for p in data["pairs"]]
    if len(set(pool)) != len(pool):
        raise ValueError("duplicate pair")

    def measure(order):
        if sorted(order) != sorted(pool):
            raise ValueError("candidate mismatch")
        report = {}
        for n, k in enumerate(("directed", "typed")):
            hits = [int(labels[a][n] and labels[b][n]) for a, b in order]
            total = sum(hits)

            def dcg(xs):
                return sum(x / math.log2(i + 2) for i, x in enumerate(xs[:20]))

            report[k] = dict(
                total=total,
                top20=sum(hits[:20]),
                precision20=sum(hits[:20]) / 20,
                recall20=sum(hits[:20]) / total if total else None,
                ndcg20=dcg(hits) / dcg(sorted(hits, reverse=True)) if total else None,
                first_rank=hits.index(1) + 1 if total else None,
            )
        return report

    return dict(
        inputs={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (test, proposals, orders)
        },
        candidates=len(pool),
        sources=len(labels),
        works=len({u["work"] for u in data["units"].values()}),
        rankings={
            "unranked": measure(pool),
            **{k: measure(list(map(tuple, v))) for k, v in rankings.items()},
        },
    )


if __name__ == "__main__":
    print(json.dumps(assess(*map(Path, sys.argv[1:])), indent=2))
