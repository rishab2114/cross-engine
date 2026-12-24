"""Score one or two returned answers.csv files: python3 experiments/human_check/score.py a.csv [b.csv]
Each reviewer is reported separately. 'Unsure' counts as not-yes, and is also shown on its own."""
import csv, json, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import build


def score(items, pools, ans):
    bad = {k: v for k, v in ans.items() if v not in ("yes", "no", "unsure", "")}
    ids = {it["item"] for it in items}
    if bad or set(ans) - ids:
        raise ValueError(f"unknown answers {bad} or items {sorted(set(ans) - ids)}")
    out = {"answered": sum(bool(ans.get(i)) for i in ids), "of": len(ids), "strata": {}}
    for st in build.SIZES:
        c = Counter(ans.get(it["item"], "") for it in items if (it["window"], it["stratum"]) == st)
        n = c["yes"] + c["no"] + c["unsure"]
        out["strata"]["/".join(st)] = {"n": n, "yes": c["yes"], "no": c["no"], "unsure": c["unsure"],
                                       "yes_share": c["yes"] / n if n else None}
    for w in ("pre2020", "post2019"):
        sts = [s for s in build.SIZES if s[0] == w]
        sh = [out["strata"]["/".join(s)]["yes_share"] for s in sts]
        tot = sum(pools[s] for s in sts)
        out[f"{w}_weighted_yes_share"] = None if None in sh else sum(x * pools[s] for x, s in zip(sh, sts)) / tot
    a, b = (out["strata"][f"pre2020/{s}"]["yes_share"] for s in ("j1_no", "other_paper"))
    if out["answered"] < out["of"]:
        out["reading"] = "incomplete"
    elif min(a, b) >= 0.7:
        out["reading"] = "disputed earlier matches are mostly real: the primary rule is closer"
    elif max(a, b) <= 0.3:
        out["reading"] = "disputed earlier matches are mostly not real: the strict rule is closer"
    else:
        out["reading"] = "unresolved"
    return out


def kappa(x, y):
    ks = [k for k in x if x[k] and y.get(k)]
    if not ks:
        return None
    po = sum(x[k] == y[k] for k in ks) / len(ks)
    pe = sum((sum(x[k] == v for k in ks) / len(ks)) * (sum(y[k] == v for k in ks) / len(ks)) for v in ("yes", "no", "unsure"))
    return {"n": len(ks), "agreement": po, "kappa": (po - pe) / (1 - pe) if pe < 1 else None}


if __name__ == "__main__":
    items, pools = build.sample()
    A = [{r["item"]: r["answer"].strip().lower() for r in csv.DictReader(open(p, newline=""))} for p in sys.argv[1:]]
    res = {p: score(items, pools, a) for p, a in zip(sys.argv[1:], A)}
    if len(A) == 2:
        res["between_reviewers"] = kappa(*A)
    print(json.dumps(res, indent=1))
