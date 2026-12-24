"""Post hoc tables for paper/SHORT_REPORT.md: separate rules for earlier and later matches, and where S2 hits come from.
Exploratory. Nothing here replaces the registered analysis."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import build
from discovery import analysis as an, main_run as mr
from discovery.study import read_jsonl


def main():
    facts, _ = mr.facts()
    rows = read_jsonl(mr.DATA / "ideas_main.jsonl")
    qids = [q["qid"] for q in json.loads((mr.DATA / "questions.json").read_text())["main"]]
    out = {"rule_pairs": {}, "s2_hit_sources": {m: Counter() for m in an.METHODS}}
    pre = lambda r: facts[mr.pair_key(*mr.idea_pair(r)) + "::pre2020"]
    post = lambda r: facts[mr.pair_key(*mr.idea_pair(r)) + "::post2019"]
    for e in ("primary", "S1", "S2"):
        for l in ("primary", "S1", "S2"):
            lab = [{**r, "hit": mr.hit(mr.unit_state(pre(r), e)[0], mr.unit_state(post(r), l)[0])} for r in rows]
            und = sum(r["hit"] is None for r in lab)
            if und:
                out["rule_pairs"][f"earlier={e}, later={l}"] = {"undetermined": und}
                continue
            rates = an.per_question_rates(lab, qids)
            a = {m: np.array([rates[m][q] for q in qids]) for m in an.METHODS}
            out["rule_pairs"][f"earlier={e}, later={l}"] = {
                "mean": {m: round(float(v.mean()), 4) for m, v in a.items()},
                **{f"{x}-{y}": {k: t[k] for k in ("mean_diff", "ci95", "p")}
                   for x, y in (("G", "R"), ("G", "P"), ("G", "RN"), ("RN", "B")) for t in [an.paired_test(a[x], a[y])]}}
    for r in rows:
        if mr.hit(mr.unit_state(pre(r), "S2")[0], mr.unit_state(post(r), "S2")[0]):
            out["s2_hit_sources"][r["method"]][build.stratum(pre(r)) or "no_earlier_match"] += 1
    (Path(__file__).parent / "posthoc.json").write_text(json.dumps(out, indent=1))
    for k, v in out["rule_pairs"].items():
        print(k, v if "undetermined" in v else {c: (round(100 * v[c]["mean_diff"], 2), round(v[c]["p"], 4)) for c in ("G-R", "G-P", "G-RN")})
    print({m: dict(c) for m, c in out["s2_hit_sources"].items()})


if __name__ == "__main__":
    main()
