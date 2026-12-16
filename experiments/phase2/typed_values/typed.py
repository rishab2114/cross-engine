"""Minimal typed quantity extraction and comparison (roadmap Phase 2A numeric fixtures).

Deterministic, no model. Ordinary text similarity cannot tell "5 mg" from "5 g", "5%" from "five percentage
points", or "+3" from "-3". This extracts value, sign, unit (normalised to a base unit within a dimension),
range, and keeps the original string. `compare` returns a named verdict and never says "match" unless value,
dimension, scale and sign agree. Equivalent numbers are not equivalent science: an estimand (what is measured)
must be supplied and must also agree. Scope: a fixture-level tool, not an extraction pipeline.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "twenty": 20, "fifty": 50, "hundred": 100}
# unit -> (dimension, factor to the dimension's base unit)
UNITS = {
    "ug": ("mass", 1e-6), "µg": ("mass", 1e-6), "mg": ("mass", 1e-3), "g": ("mass", 1.0), "kg": ("mass", 1e3),
    "mm": ("length", 1e-3), "cm": ("length", 1e-2), "m": ("length", 1.0), "km": ("length", 1e3),
    "ms": ("time", 1e-3), "s": ("time", 1.0), "sec": ("time", 1.0), "min": ("time", 60.0), "h": ("time", 3600.0),
    "hr": ("time", 3600.0), "hours": ("time", 3600.0), "hour": ("time", 3600.0),
    "%": ("percent", 1.0), "percent": ("percent", 1.0),
    "pp": ("percentage_point", 1.0), "percentage points": ("percentage_point", 1.0),
    "percentage point": ("percentage_point", 1.0), "pts": ("percentage_point", 1.0),
}
NUMTOK = r"(?:[-+−]?\d+(?:[.,]\d+)?|" + "|".join(WORDS) + r")"
UNITTOK = "|".join(sorted((re.escape(u) for u in UNITS), key=len, reverse=True))
RANGE = re.compile(rf"(?P<a>{NUMTOK})\s*(?P<u1>{UNITTOK})?\s*(?:-|–|to)\s*(?P<b>{NUMTOK})\s*(?P<u>{UNITTOK})?(?![A-Za-z])", re.I)
SINGLE = re.compile(rf"(?<![\w.])(?P<n>{NUMTOK})\s*(?P<u>{UNITTOK})?(?![A-Za-z])", re.I)


@dataclass(frozen=True)
class Quantity:
    raw: str
    value: float          # in the base unit of its dimension (or as written if unitless)
    value_as_written: float
    sign: int             # -1, 0, +1 (explicit sign or the sign of the value)
    unit: str             # as written, lowercased
    dimension: str        # mass, length, time, percent, percentage_point, or "" (unitless)
    high: float | None = None   # upper end of a range, in base units


def _num(tok: str) -> float:
    t = tok.strip().lower().replace("−", "-").replace(",", ".") if re.fullmatch(r"[-+−]?\d+,\d+", tok.strip()) \
        else tok.strip().lower().replace("−", "-")
    return float(WORDS[t]) if t in WORDS else float(t.replace(",", ""))


def extract(text: str) -> list[Quantity]:
    """All quantities in the text; ranges are one quantity with `high` set. Unitless numbers are returned too."""
    out, taken = [], []
    for rx in (RANGE, SINGLE):
        for m in rx.finditer(text):
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue
            taken.append((m.start(), m.end()))
            u = (m.group("u") or (m.groupdict().get("u1") if rx is RANGE else None) or "").lower()
            dim, f = UNITS.get(u, ("", 1.0))
            if rx is RANGE:
                a, b = _num(m.group("a")), _num(m.group("b"))
                out.append(Quantity(m.group(0).strip(), min(a, b) * f, min(a, b), 1 if min(a, b) > 0 else -1 if min(a, b) < 0 else 0,
                                    u, dim, max(a, b) * f))
            else:
                v = _num(m.group("n"))
                out.append(Quantity(m.group(0).strip(), v * f, v, (v > 0) - (v < 0), u, dim))
    return sorted(out, key=lambda q: text.find(q.raw))


def compare(a: Quantity, b: Quantity, estimand_a: str | None = None, estimand_b: str | None = None,
            rel_tol: float = 1e-9) -> str:
    """Verdicts: equivalent | sign_conflict | percent_vs_percentage_point | dimension_mismatch |
    scale_mismatch | different_value | range_mismatch | estimand_mismatch."""
    pair = {a.dimension, b.dimension}
    if pair == {"percent", "percentage_point"}:
        return "percent_vs_percentage_point"
    if a.dimension != b.dimension:
        return "dimension_mismatch"
    if a.sign and b.sign and a.sign != b.sign and (a.high is None) == (b.high is None):
        return "sign_conflict"
    if (a.high is None) != (b.high is None):
        return "range_mismatch"
    same = lambda x, y: abs(x - y) <= rel_tol * max(abs(x), abs(y), 1e-300)
    if not (same(a.value, b.value) and (a.high is None or same(a.high, b.high))):
        # same digits but a different scale (5 mg vs 5 g) is a distinct, more useful verdict than "different"
        if a.unit != b.unit and same(a.value_as_written, b.value_as_written):
            return "scale_mismatch"
        return "different_value"
    if estimand_a is not None and estimand_b is not None and estimand_a.strip().lower() != estimand_b.strip().lower():
        return "estimand_mismatch"
    return "equivalent"
