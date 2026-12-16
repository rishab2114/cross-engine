"""Preflight for the v4 200k acquisition: feasibility counts only, no records acquired.

Uses the main checkout's budget-enforced OpenAlex client (every call logged, refused past the daily cap).
Cost: ~12 grouped count calls + ~84 stratum count calls + free entity lookups, about $0.01 at list price.

Checks:
  1. taxonomy: 252 subfields, 26 fields; subfields with zero topics/works (known: 1502, 3614)
  2. per-subfield availability in each date band via group_by (split by domain to stay under 200 groups)
  3. per targeted stratum availability per band (filter count, per_page=1)
  4. manually specified topic IDs resolve to the intended topics
Writes preflight.json beside this file. Exits nonzero if any band cannot fill its quota with margin.

Usage: PYTHONPATH=/home/user/cross-engine/src python experiments/phase1_final_200k/preflight.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from discovery import openalex as oa

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run200k", HERE / "run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)

BANDS = [(2000, 2009), (2010, 2019), (2020, run.END_YEAR)]
SUB_Q = (100, 150, 150)
NARROW_Q = (150, 300, 450)
MARGIN = 2.0  # need at least 2x quota available so seeded sampling + dedup can fill


def sid(x):
    return run.short_id(x)


def main():
    out = {"bands": BANDS, "margin": MARGIN}
    tax = []
    for page in (1, 2, 3):
        d = oa.get("subfields", {"per_page": 100, "page": page, "select": "id,display_name,field,domain,works_count"})
        tax.extend(d["results"])
    tax.sort(key=lambda x: int(sid(x)))
    out["taxonomy"] = {"n_subfields": len(tax), "n_fields": len({sid(x["field"]) for x in tax}),
                       "zero_work_subfields": [{"id": sid(x), "name": x["display_name"]} for x in tax
                                               if not x.get("works_count")]}

    # 2. per-subfield band counts
    counts = {}
    for lo, hi in BANDS:
        for dom in (1, 2, 3, 4):
            d = oa.get("works", {"filter": f"publication_year:{lo}-{hi},primary_topic.domain.id:{dom}",
                                 "group_by": "primary_topic.subfield.id", "per_page": 200})
            for g in d.get("group_by", []):
                counts.setdefault(str(g["key"]).rsplit("/", 1)[-1], {})[f"{lo}-{hi}"] = g["count"]
    short = []
    for x in tax:
        s = sid(x)
        for (lo, hi), q in zip(BANDS, SUB_Q):
            n = counts.get(s, {}).get(f"{lo}-{hi}", 0)
            if n < q * MARGIN:
                short.append({"subfield": s, "name": x["display_name"], "band": f"{lo}-{hi}", "available": n, "quota": q})
    out["subfield_shortfalls"] = short

    # 3. targeted strata
    by_name = {r["display_name"].casefold(): sid(r) for r in tax}
    narrow = [(k, "primary_topic.subfield.id:" + by_name[v.casefold()]) for k, v in run.COMBO_SUBFIELDS.items()]
    narrow += [(k, "primary_topic.id:" + v) for k, v in run.COMBO_TOPICS.items()]
    narrow += [(k, f"primary_topic.field.id:{a},topics.field.id:{b}") for k, (a, b) in run.COMBO_FIELD_PAIRS.items()]
    narrow += [("law_technology", "primary_topic.subfield.id:" + by_name[run.COMBO_LAW.casefold()] + ",topics.field.id:17")]
    rows = []
    for name, filt in narrow:
        for (lo, hi), q in zip(BANDS, NARROW_Q):
            d = oa.get("works", {"filter": f"{filt},publication_year:{lo}-{hi}", "per_page": 1, "select": "id"})
            n = d["meta"]["count"]
            rows.append({"stratum": name, "filter": filt, "band": f"{lo}-{hi}", "available": n, "quota": q,
                         "ok": n >= q * MARGIN})
    out["targeted"] = rows

    # 4. topic ids
    out["topics"] = {}
    for k, t in run.COMBO_TOPICS.items():
        d = oa.get(f"topics/{t}", {"select": "id,display_name,subfield,field"})
        out["topics"][k] = {"id": t, "display_name": d.get("display_name"),
                            "subfield": (d.get("subfield") or {}).get("display_name")}
    out["spent_today_usd"] = oa.spent_today_usd()
    (HERE / "preflight.json").write_text(json.dumps(out, indent=1))
    bad_t = [r for r in rows if not r["ok"]]
    print(json.dumps({"taxonomy": out["taxonomy"], "subfield_shortfalls": len(short),
                      "targeted_not_ok": bad_t, "topics": out["topics"]}, indent=1))
    return 1 if (short or bad_t) else 0


if __name__ == "__main__":
    sys.exit(main())
