"""Full paired SciERC diagnostic. PL-Marker entity spans + logistic model vs lightweight DyGIE++."""

import json
import sys
from collections import Counter
from pathlib import Path

from assembly import metrics, save, sha


def run(test, folder, out):
    pred = {
        r["key"]: {tuple(e) for e in r["edges"]}
        for r in map(json.loads, Path("dy.jsonl").open())
    }
    docs = list(map(json.loads, test.open()))
    path = folder / "pl_marker.json"
    lock = json.loads((folder / "lock.json").read_text())
    if sha(path) != lock["hashes"]["pl_marker"] or sha(test) != lock["test"]:
        raise ValueError("drift")
    baseline = json.loads(path.read_text())
    if len(docs) != len(pred) or set(pred) != set(baseline):
        raise ValueError("incomplete")
    sums = {}
    for d in docs:
        key = d["doc_key"]
        a = pred[key]
        b = {tuple(e) for e in baseline[key]["learned"]}
        gold = {
            tuple(e[:4]) for sent in d["relations"] for e in sent if e[4] == "USED-FOR"
        }
        for name, p in dict(dy=a, sparse=b, both=a & b, either=a | b).items():
            sums.setdefault(name, Counter()).update(
                tp=len(gold & p), p=len(p), g=len(gold)
            )
    save(out, {k: metrics(v["tp"], v["p"], v["g"]) for k, v in sums.items()})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
