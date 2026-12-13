"""Cheap descriptive checks. Reuse of wording does not establish entailment."""

import json
import re
import sys
from pathlib import Path
from collections import defaultdict


def grams(text, n=6):
    w = re.findall(r"[a-z0-9]+", text.lower())
    return set(tuple(w[i : i + n]) for i in range(len(w) - n + 1))


def summarize(folder):
    data = json.load(open("receipt.json"))
    metrics = defaultdict(list)
    for label, d in data.items():
        atoms = list(map(json.loads, (folder / (label + ".bound")).open()))
        for q, r in d["questions"].items():
            for arm, b in r["arms"].items():
                p = b["packet"]
                output = b["decode"]
                text = output["completion"]["text"]
                spans = (
                    [atoms[i]["text"] for i in b["paths"][0]["path"]]
                    if b["paths"]
                    else []
                )
                matches = [len(grams(s[:215]) & grams(text)) for s in spans]
                metrics[arm].append(
                    dict(
                        q=q,
                        shared_sixgrams_per_span=matches,
                        limited=output["completion"]["finish_reason"] == "length",
                        tokens=output["usage"]["total_tokens"],
                        seconds=output["elapsed"],
                        prior_pairs=len(p.get("proxy", [])),
                        later_only=sum(
                            not row["earlier"] and bool(row["later"])
                            for row in p.get("proxy", [])
                        ),
                    )
                )
    return metrics


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
