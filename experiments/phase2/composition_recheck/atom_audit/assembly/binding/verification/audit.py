"""Source-only check and decomposition of exact qualified tuple misses."""

import re
import sys
from collections import Counter
from pathlib import Path

from assembly import save, sha
from interfaces import load
from learner import frames, reference


def norm(x):
    return re.sub(r"^(?:a|an|the) ", "", " ".join(re.findall(r"\w+", x.casefold())))


def match(x, y):
    if x == y:
        return 2
    return int((" " + x + " ") in (" " + y + " ") or (" " + y + " ") in (" " + x + " "))


def compare(ref, a, b):
    kind = ref[1]
    if kind in ("context", "unclear"):
        return kind
    scores = []
    for x in ref[2].split(";"):
        for y in ref[3].split(";"):
            l, r = norm(x), norm(y)
            f = (match(l, norm(a)), match(r, norm(b)))
            rev = (match(l, norm(b)), match(r, norm(a)))
            if min(f) == 2 or (kind == "association" and min(rev) == 2):
                return "exact"
            if min(rev) == 2:
                scores.append("reversed")
            if min(f) > 0 or (kind == "association" and min(rev) > 0):
                scores.append("partial")
    return (
        "reversed"
        if "reversed" in scores
        else "partial"
        if scores
        else "wrong_argument"
    )


def check(cards, index, refs):
    table = {r["uid"]: r for r in index}
    results = []
    for i, (c, ref) in enumerate(zip(cards, refs, strict=True)):
        if i != int(ref[0]):
            raise ValueError("order")
        row = table[c["uid"]]
        if row["focus"] != c["focus"]:
            raise ValueError("drift")
        matches = []
        for triple in row["triples"]:
            (_, a, b), (_, s, t), (_, l, h) = triple
            if not (s < c["focus"][1] and t > c["focus"][0]):
                raise ValueError("predicate")
            matches.append(compare(ref, c["abstract"][a:b], c["abstract"][l:h]))
        results.append(
            dict(
                row=i,
                uid=c["uid"],
                work=c["work"],
                kind=ref[1],
                matches=matches,
                best=min(
                    matches,
                    key=[
                        "exact",
                        "partial",
                        "reversed",
                        "wrong_argument",
                        "unclear",
                        "context",
                    ].index,
                ),
            )
        )
    return dict(
        rows=results,
        works=len({r["work"] for r in results}),
        best=Counter(r["best"] for r in results),
        pairs=Counter(m for r in results for m in r["matches"]),
    )


def diagnoses(data, pred):
    errors = []
    total = 0
    for i, (d, p) in enumerate(zip(data, pred, strict=True)):
        gold = frames(reference(d))["qualified"]
        total += len(gold)
        mentions = set(map(tuple, p["spans"]))
        edges = {(tuple(x), tuple(y), k) for x, y, k in p["edges"]}
        for a, h, b, q in sorted(gold):
            required = [(h, a, "arg0"), (h, b, "arg1"), (h, q, "modifier")]
            labels = ["arg0", "predicate", "arg1", "qualifier"]
            missing = {
                k: (
                    "boundary"
                    if any(t == u and max(s, l) < min(e, r) for u, l, r in mentions)
                    else "absent"
                )
                for k, (t, s, e) in zip(labels, [a, h, b, q])
                if (t, s, e) not in mentions
            }
            binding = [
                k
                for x, y, k in required
                if x in mentions and y in mentions and (x, y, k) not in edges
            ]
            if not binding and not missing:
                continue
            category = (
                "binding_only" if not missing else "both" if binding else "span_only"
            )
            errors.append(
                dict(
                    record=i,
                    reference=[a, h, b, q],
                    missing=missing,
                    binding=binding,
                    category=category,
                )
            )
    return dict(
        total=total,
        missed=len(errors),
        category=Counter(e["category"] for e in errors),
        components=Counter(
            k + "_" + v for e in errors for k, v in e["missing"].items()
        ),
        edges=Counter(k for e in errors for k in e["binding"]),
        errors=errors,
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    pred = root / "audit/predictions.json"
    test = root / "../claims.json"
    m = load(root / "audit/metrics.json")
    if (sha(pred), sha(test)) != (m["predictions"], m["test"]):
        raise ValueError("version")
    save(Path("misses.json"), diagnoses(load(test), load(pred)))
    save(
        Path("review.json"),
        check(
            load(Path("cards.json")),
            load(root / "domain/index.json"),
            [
                line.split("|")
                for line in Path(__file__)
                .with_name("blind.psv")
                .read_text()
                .splitlines()
            ],
        ),
    )
