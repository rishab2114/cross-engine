"""Blind review and exact interface scoring. Only consult predictions after adjudication."""

import sys
from pathlib import Path

from interfaces import code, digest, load, save

SIZES = {
    "unknown": 0,
    "context": 0,
    "association": 2,
    "influence": 2,
    "input": 1,
    "output": 1,
}
POS = {k for k, n in SIZES.items() if n}


def label(row, card):
    for k in ("title", "abstract", "focus"):
        if row[k] != card[k]:
            raise ValueError("changed source")
    kind = row["kind"]
    spans = row["spans"]
    if kind not in SIZES or not isinstance(spans, list) or len(spans) != SIZES[kind]:
        raise ValueError("kind or span count")
    raw = card["abstract"]
    for a, b in spans:
        if (
            type(a) != int
            or type(b) != int
            or not 0 <= a < b <= len(raw)
            or raw[a:b].strip() != raw[a:b]
        ):
            raise ValueError("span")
    ordered = sorted(spans)
    if len(spans) == 2 and ordered[0][1] > ordered[1][0]:
        raise ValueError("overlap")
    if kind == "association":
        spans = ordered
    if row["attribution"] not in ("authors", "other", "unclear") or any(
        type(row[k]) != bool for k in ("negated", "uncertain")
    ):
        raise ValueError("missing qualifications")
    return (kind, spans, row["negated"], row["uncertain"], row["attribution"])


def read(packet, cards, seen):
    name = packet["reviewer"]
    if not isinstance(name, str) or not name.strip() or name.strip().casefold() in seen:
        raise ValueError("distinct reviewer required")
    seen.add(name.strip().casefold())
    items = packet["items"]
    index = {i["code"]: i for i in items}
    if len(index) != len(items) or index.keys() != cards.keys():
        raise ValueError("missing, extra or duplicate codes")
    return {k: label(index[k], v) for k, v in cards.items()}


def measure(gold, pred):
    def stats(kinds):
        g = {k for k, v in gold.items() if v[0] in kinds}
        p = {k for k, v in pred.items() if v[0] in kinds}
        t = sum(gold[k][:2] == pred[k] for k in g & p)
        return dict(
            correct=t,
            predicted=len(p),
            reference=len(g),
            precision=t / len(p) if p else None,
            recall=t / len(g) if g else None,
            f1=2 * t / (len(p) + len(g)) if p or g else None,
        )

    ctx = [k for k, v in gold.items() if v[0] == "context"]
    fp = sum(pred[k][0] in POS for k in ctx)
    return dict(
        micro=stats(POS),
        pairs=stats({"association", "influence"}),
        by_kind={k: stats({k}) for k in POS},
        context_count=len(ctx),
        context_false_positives=fp,
        context_fpr=fp / len(ctx) if ctx else None,
    )


def score(folder, left, right, out, third=None):
    rows = load(folder / "review.json")
    cards = {r["code"]: r for r in rows}
    counts = load(folder / "counts.json")
    if len(cards) != len(rows) or len(cards) != counts["total"]:
        raise ValueError("inventory")
    seen = set()
    ref = read(load(left), cards, seen)
    alt = read(load(right), cards, seen)
    conflicts = {k: v for k, v in cards.items() if ref[k] != alt[k]}
    if conflicts and not third:
        save(out, dict(reviewer="", items=list(conflicts.values())))
        print("Needs adjudication", len(conflicts))
        return
    if third:
        ref.update(read(load(third), conflicts, seen))
    path = folder / "predictions.json"
    if digest(path.read_text()) != counts["digest"]:
        raise ValueError("prediction drift")
    pred = {
        code(uid): (
            r["kind"],
            sorted(r["spans"]) if r["kind"] == "association" else r["spans"],
        )
        for uid, r in load(path).items()
    }
    if pred.keys() != cards.keys():
        raise ValueError("prediction inventory")
    save(
        out, dict(total=len(cards), disagreements=len(conflicts), **measure(ref, pred))
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
