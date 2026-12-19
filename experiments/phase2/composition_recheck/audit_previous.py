"""Run with python audit_previous.py PATH_TO_PINNED_CROSS_ENGINE. No main results read."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon


def run(root):
    root = Path(root).resolve()
    base = root / "experiments/phase2/composition_2b"
    sys.path.insert(0, str(root / "experiments/phase2/prediction_checks"))
    import checks

    def read(name):
        return json.loads((base / (name + ".json")).read_text())

    des = {d["key"]: d for d in read("gen_design")}
    papers = {p["id"]: p for q in read("design")["questions"] for p in q["papers"]}
    atoms = read("atoms_2b")
    assert len(papers) == 100 and len(des) == 120
    assert all(
        a["span"] in papers[k]["abstract"] for k, rows in atoms.items() for a in rows
    )
    jobs = {}
    for f in sorted((root / "jobs/gen_2b_out").glob("*.json")):
        for r in json.loads(f.read_text())["results"]:
            assert r["key"] not in jobs
            jobs[r["key"]] = (f.name, r["answer"])
    assert jobs.keys() == des.keys()

    def digits(text):
        return set(re.findall(r"\d+(?:\.\d+)?", text))

    def strip(text):
        return re.sub(r"\[\d+(?:[,\s]+\d+)*\]", " ", text)

    report = {}
    for arm in "TRA":
        c = Counter()
        for k, d in des.items():
            if d["arm"] != arm or d["variant"] != "base":
                continue
            f, t = jobs[k]
            ev = d["evidence"]
            other = k[:-4] + "swap"
            g, w = jobs[other]
            own = des[other]["source_ids"]
            assert own[0] not in d["source_ids"] and own[1:] == d["source_ids"][1:]
            c["same_job"] += int(f == g)
            c["swap_survival"] += int(checks.same_prediction(t, w))
            c["base_pass"] += int(checks.required_fields(t)["passes"])
            c["swap_pass"] += int(checks.required_fields(w)["passes"])
            fields = checks.parse(t)
            c["prediction_says_guess"] += int(
                "guess" in fields.get("predicted change", "").lower()
            )
            c["evidence_chars"] += len(ev)
            body = " ".join(
                v
                for name, v in fields.items()
                if name not in ("predicted change", "failure condition")
            )
            for name, clean in [("raw", lambda s: s), ("no_indices", strip)]:
                a, b = digits(clean(body)), digits(clean(ev))
                c[name + "_total"] += len(a)
                c[name + "_matched"] += len(a & b)
            if arm == "A":
                slots = re.split(r"\n(?=\[\d\] )", ev)
                for pid, slot in zip(d["source_ids"], slots, strict=True):
                    group = atoms.get(pid, [])
                    c["total_spans"] += len(group)
                    c["complete_spans"] += sum(a["span"] in slot for a in group)
                    c["papers_with_loss"] += int(
                        any(a["span"] not in slot for a in group)
                    )
        for variant in ["base", "swap"]:
            assert (
                c[variant + "_pass"] / 20
                == read("results")["per_arm"][arm + "|" + variant]["passes"]
            )
        assert (
            f"{c['raw_matched']}/{c['raw_total']}"
            == read("results")["per_arm"][arm + "|base"][
                "grounding_numbers_in_evidence"
            ]
        )
        report[arm] = dict(c)
    # Synthetic fixture selected to illustrate the published numerical discrepancy.
    x = np.array([2] * 70 + [3] * 46 + [1] * 4)
    y = np.array([1] * 70 + [4] * 46 + [2] * 4)
    report["synthetic"] = {
        "n": len(x),
        "wins": int((x > y).sum()),
        "mean_rate_change": float(np.mean(x - y) / 10),
    }
    for label, u, v in [
        ("rates", x / 10, y / 10),
        ("counts", x, y),
        ("difference_first", (x - y) / 10, np.zeros(len(x))),
    ]:
        report["synthetic"][label] = dict(
            p=float(
                wilcoxon(u, v, zero_method="pratt", alternative="two-sided").pvalue
            ),
            magnitudes=list(map(float, np.unique(abs(u - v)))),
        )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
