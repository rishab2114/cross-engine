"""Post-hoc diagnostics, never an acceptance rule. No access to main results."""

import json
import re
import sys
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from packets import build, read

CITE = re.compile(r"\[\s*\d+(?:\s*[,;–-]\s*\d+)*\s*\]")
UNITS = r"percentage points?|percent|%|basis points?|bps|kg|mg|g|km|m|hours?|minutes?|seconds?|USD|EUR"
QTY = re.compile(
    r"(?<![\w.,+−–-])([+−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|[+−-]?\.\d+)\s*("
    + UNITS
    + r")(?![\w/])"
)
FIELDS = ("bridge", "assumption", "intervention", "metric", "comparator", "falsifier")


@lru_cache
def papers():
    return {p["id"]: p for q in read("design")["questions"] for p in q["papers"]}


def quantity(match):
    return Decimal(match[1].replace(",", "").replace("−", "-")), match[2]


def present(item, slots, ids):
    if not isinstance(item, dict):
        return False
    n = item.get("slot")
    q = item.get("quote")
    return (
        type(n) is int
        and 1 <= n <= len(ids)
        and isinstance(q, str)
        and len(q.split()) >= 4
        and q in slots[n - 1]
        and q in papers()[ids[n - 1]]["abstract"]
    )


def literal(item, slots, ids):
    if not present(item, slots, ids):
        return False
    raw = item.get("quantity")
    m = QTY.fullmatch(raw.strip()) if isinstance(raw, str) else None
    if not m:
        return False
    text = CITE.sub(" ", item["quote"])
    for hit in QTY.finditer(text):
        if re.search(
            r"(?:[+−–-]|\b(?:minus|negative|to))\s*$", text[: hit.start()], re.I
        ):
            continue
        if re.match(r"\s*(?:/|per\b)", text[hit.end() :]):
            continue
        if quantity(hit) == quantity(m):
            return True
    return False


def clean(s):
    return " ".join(s.casefold().split()) if isinstance(s, str) else ""


def check(job, text):
    fence = (
        re.fullmatch(r"\s*```(?:json)?\s*(\{.*\})\s*```\s*", text, re.S)
        if isinstance(text, str)
        else None
    )
    try:
        r = json.loads(fence[1] if fence else text)
    except (ValueError, TypeError):
        return {"state": "invalid_json"}
    if not isinstance(r, dict):
        return {"state": "invalid_shape"}
    if clean(r.get("abstain")):
        return {"state": "abstained"}
    slots = re.split(r"\n(?=\[\d\] )", job["evidence"])
    ids = job["source_ids"]
    if len(slots) != 5 or any(
        not s.startswith(f"[{n}] ") for n, s in enumerate(slots, 1)
    ):
        raise ValueError("ambiguous evidence slots")
    roles = [r.get(k) for k in ("output", "input")]
    attribution = {}
    for name, role in zip(("output", "input"), roles, strict=True):
        if not isinstance(role, dict):
            continue
        hits = [i for i in range(1, 6) if present(dict(role, slot=i), slots, ids)]
        attribution[name] = dict(
            declared=role.get("slot") if type(role.get("slot")) is int else None,
            verbatim_slots=hits,
        )
    linked = (
        all(present(t, slots, ids) for t in roles)
        and roles[0]["slot"] != roles[1]["slot"]
    )
    claims = r.get("claims")
    shape = isinstance(claims, list)
    flags = [literal(c, slots, ids) for c in claims] if shape else []
    size = r.get("size")
    size_state = (
        "missing" if "size" not in r else "unknown" if size is None else "unverified"
    )
    valid = (
        all(
            isinstance(t, dict)
            and type(t.get("slot")) is int
            and 1 <= t["slot"] <= 5
            and clean(t.get("quote"))
            for t in roles
        )
        and all(clean(r.get(k)) for k in FIELDS)
        and r.get("direction") in ("increase", "decrease")
        and shape
        and "size" in r
    )
    fields = [
        clean(r.get(k)) for k in ("intervention", "metric", "comparator", "direction")
    ]
    return dict(
        state="structured" if valid else "incomplete",
        attribution=attribution,
        two_distinct_quotes=linked,
        quantity_matches=sum(flags),
        quantity_claims=len(flags),
        size=size_state,
        signature=fields if valid else None,
        uses_changed_slot=bool(linked and any(t["slot"] == 1 for t in roles)),
    )


def distance(a, b):
    def tokens(s):
        return set(re.findall(r"\w+", CITE.sub(" ", s)))

    values = []
    for s, t in zip(a, b, strict=True):
        x, y = tokens(s), tokens(t)
        values.append(1 - len(x & y) / len(x | y) if x | y else 0)
    return sum(values) / len(values)


def summarize(jobs, responses):
    design = {j["id"]: j for j in jobs}
    if len(design) != len(jobs):
        raise ValueError("duplicate job")
    rows = {}
    for r in responses:
        job = design[r["id"]]
        if job["key"] in rows:
            raise ValueError("duplicate response")
        rows[job["key"]] = check(job, r["answer"])
        rows[job["key"]].update(stop=r.get("stop"), model_sha256=r.get("model_sha256"))
    pairs = []
    for key, base in rows.items():
        if not key.endswith("|base"):
            continue
        prefix = key[:-4]
        a, b, c = [
            rows.get(prefix + v, {}).get("signature")
            for v in ("base", "repeat", "swap")
        ]
        if a and b and c:
            if (
                len(
                    {
                        rows[prefix + v]["model_sha256"]
                        for v in ("base", "repeat", "swap")
                    }
                )
                != 1
            ):
                raise ValueError("mixed models within triple")
            noise, change = distance(a, b), distance(a, c)
            pairs.append(
                dict(
                    key=key,
                    repeat_same=a == b,
                    swap_same=a == c,
                    repeat_distance=noise,
                    swap_distance=change,
                    excess=change - noise,
                    changed_slot_used=base["uses_changed_slot"],
                )
            )
    for row in rows.values():
        row.pop("signature", None)
    arms = {}
    for arm in ("A", "whole", "T", "R"):
        group = [r for r in pairs if r["key"].split("|")[1] == arm]
        arms[arm] = dict(
            complete=len(group),
            mean_excess=sum(r["excess"] for r in group) / len(group) if group else None,
        )
    return dict(
        by_arm=arms,
        expected=len(jobs),
        received=len(rows),
        states=Counter(r["state"] for r in rows.values()),
        exact_repeat_and_swap=pairs,
        rows=rows,
    )


def run(folder, out, version="v2"):
    responses = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
    result = summarize(build(version), responses)
    result["version"] = version
    with out.open("x") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
