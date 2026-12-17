"""Mechanical scoring for Phase 2B-lite (frozen metrics, see PROTOCOL.md and build.py). No judge model is used.
Per (question, arm, variant): schema pass (prediction_checks.required_fields), abstention, cited source tags,
grounding (numbers outside the prediction/threshold fields that appear in the evidence text the arm saw).
Per (question, arm): swap survival (prediction_checks.same_prediction base vs swap, where both are non-abstaining).
Paired bootstrap over the 20 questions for arm contrasts. Exploratory, model-referenced, one generator family."""
import json, re, sys
from pathlib import Path
import numpy as np
H = Path(__file__).parent; ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "experiments/phase2/prediction_checks"))
import checks
SEED, BOOT = 20261217, 10000

def load():
    des = {d["key"]: d for d in json.load(open(H / "gen_design.json"))}
    ans = {}
    for f in sorted((ROOT / "jobs/gen_2b_out").glob("*.json")):
        for r in json.loads(f.read_text())["results"]:
            ans[r["key"]] = r["answer"]
    return des, ans

def row(des, text):
    ab = text.strip().upper().startswith("ABSTAIN")
    rf = checks.required_fields(text) if not ab else {}
    f = checks.parse(text)
    body = " ".join(v for k, v in f.items() if k not in ("predicted change", "failure condition"))
    nums = set(re.findall(r"\d+(?:\.\d+)?", body))
    evn = set(re.findall(r"\d+(?:\.\d+)?", des["evidence"]))
    tags = set(re.findall(r"\[(\d)\]", text))
    return {"abstain": ab, "parsed": bool(f), "passes": bool(rf.get("passes")), "passes_strict": bool(rf.get("passes_strict")),
            "missing": len(rf.get("missing_fields", [])) if rf else None, "n_tags": len({t for t in tags if 1 <= int(t) <= 5}),
            "cites_slot1": "1" in tags, "n_numbers": len(nums), "numbers_in_evidence": len(nums & evn),
            "chars": len(text)}

def boot(a, b, rng):
    d = np.array(a) - np.array(b); bs = rng.choice(d, size=(BOOT, len(d)), replace=True).mean(1)
    return {"diff": float(d.mean()), "ci95": [float(x) for x in np.percentile(bs, [2.5, 97.5])], "n": len(d)}

def main():
    des, ans = load(); rng = np.random.default_rng(SEED)
    missing = sorted(set(des) - set(ans))
    rows = {k: {**row(des[k], ans[k]), "qid": des[k]["qid"], "arm": des[k]["arm"], "variant": des[k]["variant"]} for k in ans if k in des}
    qids = sorted({d["qid"] for d in des.values()})
    out = {"n_expected": len(des), "n_answered": len(rows), "missing": missing, "per_arm": {}, "contrasts": {}}
    by = lambda arm, var, f: [f(rows[f"{q}|{arm}|{var}"]) if f"{q}|{arm}|{var}" in rows else None for q in qids]
    surv = {}
    for arm in "TRA":
        for var in ("base", "swap"):
            rs = [r for r in rows.values() if r["arm"] == arm and r["variant"] == var]
            n = len(rs)
            out["per_arm"][f"{arm}|{var}"] = {"n": n, **{k: round(sum(bool(r[k]) for r in rs) / n, 3) for k in ("abstain", "passes", "passes_strict")},
                "mean_chars": round(float(np.mean([r["chars"] for r in rs])), 0),
                "mean_sources_cited": round(float(np.mean([r["n_tags"] for r in rs])), 2),
                "grounding_numbers_in_evidence": f'{sum(r["numbers_in_evidence"] for r in rs)}/{sum(r["n_numbers"] for r in rs)}'}
        s = []
        for q in qids:
            b, w = ans.get(f"{q}|{arm}|base"), ans.get(f"{q}|{arm}|swap")
            s.append(None if b is None or w is None or b.strip().upper().startswith("ABSTAIN") or w.strip().upper().startswith("ABSTAIN")
                     else float(checks.same_prediction(b, w)))
        surv[arm] = s
        v = [x for x in s if x is not None]
        out["per_arm"][f"{arm}|swap_survival"] = {"defined_for": len(v), "survived": sum(v), "rate": round(sum(v) / len(v), 3) if v else None}
        out["per_arm"][f"{arm}|swap_cites_slot1"] = round(sum(r["cites_slot1"] for r in rows.values() if r["arm"] == arm and r["variant"] == "swap") / max(1, sum(1 for r in rows.values() if r["arm"] == arm and r["variant"] == "swap")), 3)
    for x, y in (("A", "R"), ("A", "T"), ("R", "T")):
        for met in ("passes_strict", "passes"):
            a, b = by(x, "base", lambda r: float(r[met])), by(y, "base", lambda r: float(r[met]))
            out["contrasts"][f"{x}-{y} {met}"] = boot([v for v in a if v is not None], [v for v in b if v is not None], rng) if None not in a + b else "incomplete"
        pair = [(p, q) for p, q in zip(surv[x], surv[y]) if p is not None and q is not None]
        out["contrasts"][f"{x}-{y} swap_survival"] = boot([p for p, _ in pair], [q for _, q in pair], rng) if pair else "undefined"
    (H / "results.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
