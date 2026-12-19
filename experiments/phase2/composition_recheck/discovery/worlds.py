"""Constructed diagnostics. The solver receives only a question and shuffled sources."""

import json
import random
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "m1_snapshot" / "discovery_lab")
)
from reasoning import portfolio, slope
from representation import Inventory

sys.path.pop(0)


def case(i, variant):
    rng = random.Random(2000 + i)
    names = rng.sample(
        "amber birch coral dawn elm frost glen hazel iris jade kite linen maple night olive plum".split(),
        10,
    )
    x, m, y, d, e = names[5:] if variant == "rename" else names[:5]
    # Conversion factors come from the fixture, independent of reasoning.convert.
    a, b, factor = [
        ("mA", "A", Fraction(1, 1000)),
        ("kW", "W", 1000),
        ("cm", "mm", 10),
        ("s", "s", 1),
        ("km/h", "m/s", Fraction(5, 18)),
        ("Pa", "kPa", Fraction(1, 1000)),
    ][i % 6]
    n, u, v, w = rng.sample(range(1, 10), 4)
    first = -1 if i % 2 else 1
    second = -1 if (i // 2) % 2 else 1
    if variant == "intervene":
        second *= -1

    def sentence(name, source_unit, target, target_unit, dx, dy, sign):
        up, down = ("grows", "drops") if variant == "rename" else ("rises", "falls")
        return f"For each {dx} {source_unit} increase in {name}, {target} {up if sign > 0 else down} by {dy} {target_unit}."

    sources = [
        sentence(x, "N", m, a, n, u, first),
        sentence(
            m if variant != "missing" else d,
            "kg" if variant == "conflict" else b,
            y,
            "V",
            v,
            w,
            second,
        ),
        sentence(x, "N", e, a, v, n, -first),
        sentence(d, b, e, "V", w, u, -second),
    ]
    rng.shuffle(sources)
    papers = [
        dict(id=str(k), title="Measurement", abstract=t) for k, t in enumerate(sources)
    ]
    # Two sequential changes rather than a direct product of parsed slopes.
    delta_m = first * Fraction(u, n)
    delta_y = second * Fraction(w, v) * (factor * delta_m)
    expected = None if variant in ("conflict", "missing") else str(delta_y)
    return papers, (x, y), expected


def solve(papers, query):
    inv = Inventory(papers)
    proposals = list(portfolio(inv))
    matches = []
    for r in proposals:
        if r["operator"] != "sequence":
            continue
        ts = [inv.transforms[k] for k in r["transformations"]]
        if (ts[0].inputs[0], ts[-1].output) != query:
            continue
        if r["status"] == "conditional":
            matches.append((ts, r))
    out = dict(m1=None, naive=None, portfolio=len(proposals), conditional=len(matches))
    if matches:
        ts, r = matches[0]
        product = 1
        for t in ts:
            product *= slope(t)
        out.update(
            m1=r["prediction"]["magnitude"], naive=str(product), support=r["support"]
        )
    return out


def run():
    rows = []
    for i in range(12):
        for variant in ("original", "rename", "intervene", "conflict", "missing"):
            papers, query, expected = case(i, variant)
            rows.append(
                dict(
                    world=i, variant=variant, expected=expected, **solve(papers, query)
                )
            )

    def count(arm, variants):
        return sum(
            all(
                r[arm] == r["expected"]
                for r in rows
                if r["world"] == i and r["variant"] in variants
            )
            for i in range(12)
        )

    checks = {
        a: {
            v: count(a, choices)
            for v, choices in dict(
                joint=["original", "rename", "intervene"],
                conflict=["conflict"],
                missing=["missing"],
            ).items()
        }
        for a in ("m1", "naive")
    }
    return dict(checks=checks, rows=rows)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
