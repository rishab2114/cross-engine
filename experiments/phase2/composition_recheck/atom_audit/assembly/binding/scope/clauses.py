"""Development-only explicit condition frames. Does not replace the open extractor."""

import re
import sys
from collections import Counter
from pathlib import Path

from assembly import metrics, save
from learner import frames, reference
from qualify import spans

from crossfield import examples
from phrases import corpus
from scope_links import targets

START = {
    "during",
    "under",
    "among",
    "within",
    "after",
    "before",
    "at",
    "in",
    "when",
    "if",
    "for",
    "following",
}
STOP = {
    ".",
    ";",
    "?",
    "!",
    "but",
    "whereas",
    "however",
    "while",
    "although",
    "except",
    "unless",
    "yet",
}
EFFECT = re.compile(
    r"^(?:increases?|decreases?|raises?|reduces?|lowers?|boosts?|enhances?|improves?|affects?|inhibits?|predicts?|promotes?|drives?|limits?|accelerates?|slows?)$"
)


def segment(row, lo, hi):
    words = [t[0].lower() for t in row]
    if hi - lo < 4 or words[lo] not in START:
        return
    comma = next((k for k in range(lo + 1, hi) if words[k] == ","), None)
    if comma is None:
        # One fronted prepositional phrase ending at the head of its object.
        obj = next(
            (k for k in range(lo + 1, hi) if row[k][2] == "pobj" and row[k][3] == lo),
            None,
        )
        if obj is None:
            return
        end = obj + 1
        first = end
    else:
        end = comma
        first = end + 1
    if end - lo < 2 or end - lo > 24:
        return
    cond = ("qualifier", lo, end)
    subject = None
    start = first
    for j in range(first, hi + 1):
        if j < hi and words[j] not in {"and", "or", "nor"}:
            continue
        if start < j and words[start] in START:
            return
        verbs = [
            k
            for k in range(start, j)
            if (
                row[k][1] in {"VBZ", "VBP", "VBD", "VB"}
                and row[k][2] not in {"aux", "auxpass"}
            )
            or EFFECT.fullmatch(words[k])
        ]
        if verbs:
            k = verbs[0]
            if k > start:
                subject_end = k
                while subject_end > start and row[subject_end - 1][1] in {"RB", "MD"}:
                    subject_end -= 1
                if subject_end > start:
                    subject = ("factor", start, subject_end)
            if subject and k + 1 < j:
                predicate = ("association", k, k + 1)
                yield subject, predicate, ("factor", k + 1, j), cond
        start = j + 1


def clauses(row):
    start = 0
    result = set()
    for j in range(len(row) + 1):
        if j == len(row) or row[j][0].lower() in STOP:
            result.update(segment(row, start, j))
            start = j + 1
    return result


def evaluate(out, cache, cross, domain, *tests):
    out.mkdir()
    report = {}
    for p in (cross, *tests, domain):
        counts = Counter()
        matches = []
        records = []
        for i, (d, row, v) in enumerate(
            corpus(p, cache / "vectors" if p == cross else Path("vectors"))
        ):
            cand = clauses(row)
            if cand:
                records.append(dict(id=i, proposals=sorted(cand)))
            if p == domain:
                continue
            if p == cross:
                field, form, tokens, y = list(examples())[i]
                if tokens != d["tokens"]:
                    raise ValueError("fixture drift")
            else:
                y = targets(spans(d), reference(d))["links"]
            got = {(h, q, "modifier") for _, h, _, q in cand}
            counts.update(t=len(got & y), n=len(got), g=len(y))
            if p != cross:
                gt = frames(reference(d))["qualified"]
                counts.update(q=len(cand & gt), pred=len(cand), total=len(gt))
            matches.append(dict(row=i, true=len(got & y), pred=len(got), gold=len(y)))
        save(out / (p.stem + ".json"), records)
        report[p.stem] = dict(
            sentences=len(records), candidates=sum(len(r["proposals"]) for r in records)
        )
        if p != domain:
            report[p.stem].update(
                links=metrics(counts["t"], counts["n"], counts["g"]), rows=matches
            )
        if p != cross and p != domain:
            report[p.stem].update(
                qualified=metrics(counts["q"], counts["pred"], counts["total"])
            )
    save(out / "summary.json", report)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
