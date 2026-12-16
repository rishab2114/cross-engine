"""Mechanical grounding verifier for per-claim records (agreed with Codex, AGENT_DISCUSSION 15 Dec).

It checks only what can be checked without judgement:
  * the source text hashes to `source_hash`;
  * `span_start`/`span_end` are valid bounds in that text;
  * for `observed`, the claimed value appears (numerically) inside the span, and the unit normalises;
  * status consistency: `observed` and `derived` need a span; `guess` and `unknown` must have none;
    `unknown` carries no value;
  * `contrast_matches` is one of yes/no/unclear. A yes/no filled by the generator itself is flagged, because
    whether a number measures the claimed contrast needs a human or a blinded judge from another family.

A record that passes is "span-consistent", not "true". Usage:
    python verify.py claims.json sources.json  ->  JSON report on stdout
claims.json: list of records; sources.json: {packet_id: {source_id: text}} or {packet_id: text}.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys

STATUSES = {"observed", "derived", "guess", "unknown"}
CONTRAST = {"yes", "no", "unclear"}
FIELDS = ("packet_id", "source_hash", "span_start", "span_end", "value", "unit", "population", "comparator",
          "outcome", "contrast_matches", "status")
UNIT_ALIASES = {
    "pp": "pp", "percentage point": "pp", "percentage points": "pp", "pts": "pp", "points": "pp", "point": "pp",
    "%": "%", "percent": "%", "per cent": "%", "pct": "%",
    "x": "x", "times": "x", "fold": "x",
    "s": "s", "sec": "s", "second": "s", "seconds": "s", "ms": "ms", "millisecond": "ms", "milliseconds": "ms",
    "min": "min", "minute": "min", "minutes": "min", "h": "h", "hr": "h", "hour": "h", "hours": "h",
    "m": "m", "metre": "m", "meter": "m", "metres": "m", "meters": "m", "km": "km",
    "kwh": "kWh", "mwh": "MWh", "kw": "kW", "mw": "MW", "w": "W",
    "l/s": "L/s", "lps": "L/s", "m3/h": "m3/h", "m3": "m3", "usd": "USD", "$": "USD",
    "": "", None: "",
}
NUM = re.compile(r"[-+−]?\d+(?:[.,]\d+)*")


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def norm_unit(u) -> str | None:
    key = (u or "").strip().lower()
    return UNIT_ALIASES.get(key, None if key else "")


def _num(s: str) -> float | None:
    s = s.replace("−", "-").replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def value_in_span(value, span: str) -> bool:
    """True if the claimed number occurs in the span (sign-insensitive, 1e-9 tolerance, ignores thousands commas)."""
    v = value if isinstance(value, (int, float)) else _num(str(value).strip().lstrip("+"))
    if v is None:
        return False
    return any(abs(abs(n) - abs(v)) < 1e-9 for n in (_num(m) for m in NUM.findall(span)) if n is not None)


def source_text(sources: dict, rec: dict) -> str | None:
    s = sources.get(rec.get("packet_id"))
    if isinstance(s, str):
        return s
    if isinstance(s, dict):
        if rec.get("source_id") in s:
            return s[rec["source_id"]]
        for t in s.values():  # match by hash when no source_id is given
            if sha256(t) == rec.get("source_hash"):
                return t
    return None


def check(rec: dict, sources: dict, generator_filled_contrast: bool = True) -> dict:
    errs, warns = [], []
    for f in FIELDS:
        if f not in rec:
            errs.append(f"missing field {f}")
    st = rec.get("status")
    if st not in STATUSES:
        errs.append(f"status {st!r} not in {sorted(STATUSES)}")
    cm = rec.get("contrast_matches")
    if cm not in CONTRAST:
        errs.append(f"contrast_matches {cm!r} not in {sorted(CONTRAST)}")
    elif cm != "unclear" and generator_filled_contrast:
        warns.append("contrast_matches filled by the generator; needs a human or blinded judge")
    if norm_unit(rec.get("unit")) is None:
        warns.append(f"unit {rec.get('unit')!r} not recognised")
    has_span = rec.get("span_start") is not None or rec.get("span_end") is not None
    if st in ("guess", "unknown") and has_span:
        errs.append(f"{st} must not cite a span")
    if st == "unknown" and rec.get("value") not in (None, ""):
        errs.append("unknown must not carry a value")
    if st in ("observed", "derived"):
        if not has_span:
            errs.append(f"{st} needs a span")
        else:
            text = source_text(sources, rec)
            if text is None:
                errs.append("source text not found for packet/source")
            else:
                if sha256(text) != rec.get("source_hash"):
                    errs.append("source_hash does not match the source text")
                a, b = rec.get("span_start"), rec.get("span_end")
                if not (isinstance(a, int) and isinstance(b, int) and 0 <= a < b <= len(text)):
                    errs.append(f"span bounds invalid: {a}..{b} for text of length {len(text)}")
                elif st == "observed" and not value_in_span(rec.get("value"), text[a:b]):
                    errs.append(f"value {rec.get('value')!r} does not appear in the cited span")
    return {"packet_id": rec.get("packet_id"), "status": st, "ok": not errs, "errors": errs, "warnings": warns}


def verify(claims: list, sources: dict, generator_filled_contrast: bool = True) -> dict:
    res = [check(r, sources, generator_filled_contrast) for r in claims]
    by = {}
    for r in res:
        b = by.setdefault(r["status"] or "invalid", {"n": 0, "ok": 0})
        b["n"] += 1
        b["ok"] += r["ok"]
    return {"n": len(res), "ok": sum(r["ok"] for r in res), "by_status": by, "records": res}


if __name__ == "__main__":
    claims = json.load(open(sys.argv[1]))
    sources = json.load(open(sys.argv[2]))
    print(json.dumps(verify(claims, sources), indent=1))
