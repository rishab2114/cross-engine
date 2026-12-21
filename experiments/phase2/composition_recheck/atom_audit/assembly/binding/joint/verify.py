"""Independent, standard-library audit against SciClaim annotations, without model imports."""

import json
import sys
from collections import Counter
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def check(d, record):
    text = d["text"]
    # Align by consuming successive literal tokens from the raw string.
    ends = []
    pos = 0
    for word in d["tokens"]:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if not text.startswith(word, pos):
            raise ValueError("alignment")
        ends.append((pos, pos + len(word)))
        pos += len(word)
    if text[pos:].strip():
        raise ValueError("tail")
    ents = [
        (e["type"], ends[e["start"]][0], ends[e["end"] - 1][1]) for e in d["entities"]
    ]
    relations = {(ents[r["head"]], ents[r["tail"]], r["type"]) for r in d["relations"]}

    def supported(c):
        a, p, b, q = c
        return a != b and all(
            (p, x, t) in relations
            for x, t in [(a, "arg0"), (b, "arg1"), (q, "modifier")]
        )

    counts = Counter()
    for key in ["generated", "generated_scope", "agreed"]:
        for claim in record[key]:
            c = list(map(tuple, claim))
            if [e[0] for e in c] != ["factor", "association", "factor", "qualifier"]:
                raise ValueError("schema")
            if any(
                not 0 <= a < b <= len(text) or not text[a:b].strip() for _, a, b in c
            ):
                raise ValueError("source")
            counts[key + "_predicted"] += 1
            counts[key + "_correct"] += int(supported(c))
            if supported(c) != (claim in record["exact"]):
                raise ValueError("score mismatch")
            if key == "generated_scope":
                a, p, b, q = c
                counts["reversed_supported"] += int(supported([b, p, a, q]))
                counts["missing_span"] += int(any(e not in ents for e in c))
                counts["ambiguous_roles"] += int(
                    any(
                        sum(h == p and r == role for h, _, r in relations) > 1
                        for role in ("arg0", "arg1")
                    )
                )
    return counts


def audit(seed):
    data = read("../../claims.json")
    rows = read(f"audit{seed}.json")["pubmed_raw"]
    if [r["row"] for r in rows] != list(range(len(data))):
        raise ValueError("incomplete")
    counts = Counter()
    for d, row in zip(data, rows, strict=True):
        counts.update(check(d, row))
    for k in ("generated", "generated_scope", "agreement"):
        tp, n = read(f"results{seed}.json")["pubmed_raw"]["metrics"][k]["qualified"][:2]
        prefix = "agreed" if k == "agreement" else k
        if [tp, n] != [counts[prefix + "_correct"], counts[prefix + "_predicted"]]:
            raise ValueError(k)
    return counts


if __name__ == "__main__":
    print(json.dumps({s: audit(s) for s in sys.argv[1:]}, indent=2))
