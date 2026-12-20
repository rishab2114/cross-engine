"""Audit grounded syntax, reranking and paired local-model decisions separately."""

import itertools
import json
import sys
from collections import Counter
from pathlib import Path

from enrich import digest, papers, read
from prefix import change, jobs
from structures import search

# Developer judgement of 27 'output' records, using the entire parent. Not training labels.
REVIEW = {
    "measured_or_modelled": "12ceae 6244d0 8ba076 9763bc a2f74c cfd0a9",
    "association_not_material_output": "493c3b 7de8ce bc1179",
    "input_or_acquisition": "4ea277",
    "generic_or_incomplete": "0a415d 1ec8ca 354032 716e23 75b44d a36aab a3de97 a65380 afcdc4 b4e186 bbe858",
    "other_outcome_or_aim": "11fafe 9bbb6f acd8be b9768a ec6cf8 f022a4",
}


def validation(rows):
    docs = papers()
    reviewed = {s: k for k, items in REVIEW.items() for s in items.split()}
    seen = {}
    for r in rows:
        s = docs[r["work"]]["abstract"]
        if digest(s) != r["version"]:
            raise ValueError("wrong source version")
        p = r["parent"]
        for a in [
            p,
            r["subject"],
            r["predicate"],
            r["complement"],
            r["preposition"],
            *r["condition_cues"],
        ]:
            if a is None:
                continue
            if (
                not p["start"] <= a["start"] < a["end"] <= p["end"] <= len(s)
                or s[a["start"] : a["end"]] != a["text"]
            ):
                raise ValueError("anchor mismatch")
        if r["proposed_role"] == "output":
            tag = r["uid"][:6]
            if tag in seen:
                raise ValueError("prefix collision")
            seen[tag] = reviewed.get(tag, "unreviewed")
    return dict(anchors_checked=len(rows), review=Counter(seen.values()), reviewed=seen)


def ranking(rows):
    records = {r["uid"]: r for r in rows}
    cases = []
    for q in read("design")["questions"]:
        works = [p["id"] for p in q["papers"]]
        groups = [[r for r in rows if r["work"] == w] for w in works]
        ranks = search(sum(groups, []), q["text"])
        # Exhaustively verify that the normalized input is identical on all 120 orders.
        keys = sorted(r["uid"] for g in groups for r in g)
        for perm in itertools.permutations(groups):
            if sorted(r["uid"] for g in perm for r in g) != keys:
                raise ValueError("input")
        if search(sum(groups[::-1], []), q["text"]) != ranks:
            raise ValueError("unstable")
        top = {}
        for k, order in ranks.items():
            a = order[0]
            top[k] = dict(**a, roles=[records[t]["proposed_role"] for t in a["pair"]])
        cases.append(dict(qid=q["qid"], n=len(ranks["context"]), top=top))
    return dict(
        questions=len(cases),
        pairs=sum(q["n"] for q in cases),
        positive_overlap={
            k: sum(q["top"][k]["bridge"] > 0 for q in cases)
            for k in ("context", "roles")
        },
        cases=cases,
    )


def paired(rows):
    byid = {(x["qid"], x["label"]): x for x in rows}
    if len(byid) != len(rows) or len(rows) != 40:
        raise ValueError("incomplete/duplicate")
    results = []
    for j in jobs():
        if not j["key"].endswith("|base"):
            continue
        q = j["key"].split("|")[0]
        a, b = [byid[q, k] for k in ("base", "moved")]
        if a["seed"] != b["seed"] or a["model"] != b["model"] or a["seed"] != j["seed"]:
            raise ValueError("unmatched")
        if (
            a["order"] != list(range(5))
            or sorted(b["order"]) != a["order"]
            or any(x == y for x, y in zip(a["order"], b["order"]))
        ):
            raise ValueError("permutation")
        for t in (a, b):
            if digest(change(j, t["order"])) != t["prompt"]:
                raise ValueError("prompt")

        def resolve(t):
            if not t["pair"]:
                return None
            return [j["refs"][k]["uid"] for k in t["pair"]]

        u, v = resolve(a), resolve(b)
        r = {"qid": q, "usable": bool(u and v)}
        if u and v:
            r.update(
                changed=u != v,
                disjoint=not bool(set(u) & set(v)),
                donor_changed=u[0] != v[0],
                target_changed=u[1] != v[1],
            )
            for t in (a, b):
                left, right = t["pair"]
                r[t["label"] + "_distinct"] = left[0] != right[0]
                r[t["label"] + "_first"] = ord(left[0]) - 65 == t["order"][0]
        results.append(r)
    counts = {
        k: sum(bool(r.get(k)) for r in results)
        for k in set().union(*(r.keys() for r in results)) - {"qid"}
    }
    x, n = counts.get("changed", 0), counts["usable"]
    interval = None
    if n:
        p = x / n
        z = 1.96
        center = (p + z * z / (2 * n)) / (1 + z * z / n)
        half = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
        interval = [center - half, center + half]
    return dict(counts=counts, change_wilson95=interval, cases=results)


if __name__ == "__main__":
    entries = json.loads(Path(sys.argv[1]).read_text())
    report = dict(validation=validation(entries), ranking=ranking(entries))
    if len(sys.argv) > 2:
        report["selection"] = paired(json.loads(Path(sys.argv[2]).read_text()))
    print(json.dumps(report, indent=2, sort_keys=True))
