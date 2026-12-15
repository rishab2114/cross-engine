"""Score the prediction-schema pilot with the mechanical checks (no reviewers; self-generated, model-referenced).

Criteria were fixed in CRITERIA before any output existed (see git history of this file):
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "prediction_checks"))
from checks import jaccard, parse, required_fields, same_prediction  # noqa: E402

CRITERIA = {
    "format_gate_works": "schema strict pass rate >= 0.50 AND at least 15 points above orig (same generator)",
    "not_template_driven": "under source swap, at most 3 of 10 packets survive all three swaps unchanged",
    "composes_not_restates": "under leave-one-out, at most 3 of 10 packets are reproduced by a single source",
    "example_leakage": "reported: share of falsifiers that copy the prompt's example threshold",
    "note": "magnitudes are demanded by the schema prompt, so magnitude_stated measures compliance, not grounding",
}
EXAMPLE = re.compile(r"gain below 1 point|95% CI including 0", re.I)


def split_data(text: str):
    """The 'Data:' field is not in checks.FIELDS; strip it so it cannot leak digits into the failure condition."""
    m = re.search(r"(?im)^\s*\**\s*data\s*:\s*\**", text)
    return (text[:m.start()], text[m.end():].strip()) if m else (text, "")


def load(name):
    p = HERE / "outputs" / f"{name}.json"
    return {r["key"]: r["text"] for r in json.loads(p.read_text())} if p.exists() else {}


def score_arm(outs: dict) -> dict:
    rows = []
    for key, text in sorted(outs.items()):
        abstain = text.strip().upper().startswith("ABSTAIN")
        body, data = split_data(text)
        f = required_fields(body)
        fc = parse(body).get("failure condition", "")
        rows.append({"key": key, "abstain": abstain, "data_named": bool(data), "guess_flagged": "guess" in text.lower(),
                     "falsifier_copies_example": bool(EXAMPLE.search(fc)),
                     **{k: f[k] for k in ("passes", "passes_strict", "magnitude_stated", "falsifier_has_threshold",
                                          "falsifier_is_negated_prediction", "comparator_concrete", "metric_concrete")},
                     "missing_fields": f["missing_fields"]})
    n = len(rows)
    keys = ("abstain", "passes", "passes_strict", "magnitude_stated", "falsifier_has_threshold",
            "falsifier_is_negated_prediction", "comparator_concrete", "metric_concrete", "data_named",
            "guess_flagged", "falsifier_copies_example")
    counts = {k: sum(bool(r[k]) for r in rows) for k in keys}
    counts["any_missing_field"] = sum(bool(r["missing_fields"]) for r in rows)
    return {"n": n, "counts": counts, "rows": rows}


def source_tests(base: dict, design: dict) -> dict:
    out = {}
    for test in ("swap", "loo"):
        variants = [load(f"{test}_{i}") for i in range(3)]
        per = {}
        for pid in design["source_test_packets"]:
            b = base.get(f"{pid}::schema")
            v = [variants[i].get(f"{pid}::{test}_{i}") for i in range(3)]
            if b is None or any(x is None for x in v):
                per[pid] = None
                continue
            b_body, vs = split_data(b)[0], [split_data(x)[0] for x in v]
            per[pid] = [same_prediction(b_body, x) for x in vs]
        done = {k: x for k, x in per.items() if x is not None}
        agg = (sum(all(x) for x in done.values()) if test == "swap" else sum(any(x) for x in done.values()))
        out[test] = {"per_packet": per, "n_complete": len(done),
                     ("survives_all_swaps" if test == "swap" else "single_source_reproduces"): agg}
    return out


def similarity(base: dict, design: dict) -> dict:
    """POST-HOC calibration (added after seeing 0/10 survival): mean content-word Jaccard of intervention and
    predicted change between the base schema output and (a) an independent re-run of the SAME prompt,
    (b) each swap variant, (c) each single-source variant. Without (a), "0 survive" has no noise floor."""
    retest = load("retest")
    fields = ("intervention", "predicted change")

    def sim(x, y):
        a, b = parse(split_data(x)[0]), parse(split_data(y)[0])
        if not all(a.get(k) and b.get(k) for k in fields):
            return None
        return sum(jaccard(a[k], b[k]) for k in fields) / len(fields)
    out = {}
    for name, getter in (("retest", lambda pid, i: retest.get(f"{pid}::retest") if i == 0 else None),
                         ("swap", lambda pid, i: load(f"swap_{i}").get(f"{pid}::swap_{i}")),
                         ("loo", lambda pid, i: load(f"loo_{i}").get(f"{pid}::loo_{i}"))):
        vals = []
        for pid in design["source_test_packets"]:
            b = base.get(f"{pid}::schema")
            for i in range(3):
                v = getter(pid, i)
                if b and v:
                    s_ = sim(b, v)
                    if s_ is not None:
                        vals.append(round(s_, 3))
        out[name] = {"n": len(vals), "mean": round(sum(vals) / len(vals), 3) if vals else None, "values": vals,
                     "same_prediction_at_0.7": sum(v >= 0.7 for v in vals)}
    return out


def main():
    design = json.loads((HERE / "design.json").read_text())
    orig, schema = load("orig"), load("schema")
    res = {"criteria": CRITERIA, "orig": score_arm(orig), "schema": score_arm(schema),
           "source_tests": source_tests(schema, design), "similarity_posthoc": similarity(schema, design),
           "checker_note": "direction_stated accepts signed numbers since 15 Dec (post-hoc fix); "
                           "results_prereg_checker.json holds the scores under the checker as fixed beforehand"}
    o, s = res["orig"], res["schema"]
    if o["n"] and s["n"]:
        ro, rs = o["counts"]["passes_strict"] / o["n"], s["counts"]["passes_strict"] / s["n"]
        st = res["source_tests"]
        res["verdicts"] = {
            "format_gate_works": rs >= 0.5 and rs - ro >= 0.15,
            "not_template_driven": (st["swap"]["survives_all_swaps"] <= 3) if st["swap"]["n_complete"] == 10 else None,
            "composes_not_restates": (st["loo"]["single_source_reproduces"] <= 3) if st["loo"]["n_complete"] == 10 else None,
        }
    (HERE / "results.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: (v["counts"] if isinstance(v, dict) and "counts" in v else v) for k, v in r.items()
                      if k != "criteria"}, indent=1)[:3000])
