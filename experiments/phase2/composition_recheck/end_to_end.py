"""Offline M1 and Phase 2 development replay. No study jobs, network or paid calls."""

import argparse
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

from atom_refs import digest, inventory, read
from order_check import compare
from ref_review import evaluate
from signed_transfer import execute
from prior_check import evidence

HERE = Path(__file__).resolve().parent
LAB = HERE / "m1_snapshot/discovery_lab"


def load(name):
    return json.loads((HERE / name).read_text())


def review(rows):
    docs = {p["id"]: p for q in read("design")["questions"] for p in q["papers"]}
    cards = []
    for k, r in rows.items():
        code = digest("roles-v1" + r["request_id"])
        record = dict(
            code=code,
            proposal=r.get("proposal"),
            roles={},
            ratings=dict.fromkeys(
                [
                    "donor_produces_output",
                    "target_uses_input",
                    "explicit_mapping",
                    "scope_conditions",
                    "measurable_falsifier",
                    "prior_test",
                    "evidence_notes",
                ]
            ),
        )
        for role in ("donor", "target"):
            if role not in r:
                continue
            a = r[role]
            d = docs[a["work"]]
            if d["abstract"][a["start"] : a["end"]] != a["span"]:
                raise ValueError(k)
            record["roles"][role] = dict(
                title=d["title"], abstract=d["abstract"], quote=a["span"]
            )
        cards.append(record)
    random.Random(19).shuffle(cards)
    return cards


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("macro", type=Path)
    cli.add_argument("dest", type=Path)
    cli.add_argument("--dense", nargs=2)
    cli.add_argument("--scierc", nargs=3, type=Path)
    args = cli.parse_args()
    out = args.dest.resolve()
    out.mkdir(parents=True, exist_ok=False)

    def save(file, data):
        with (out / file).open("x") as f:
            json.dump(data, f, indent=2, allow_nan=False)

    source = [p for q in read("design")["questions"] for p in q["papers"]]
    save("papers.json", source)
    # M1 receives abstracts without the Phase 2 atom annotations.
    cmd = [
        sys.executable,
        str(LAB / "episode.py"),
        str(out / "papers.json"),
        str(out / "m1"),
        load("m1_run.json")["question"],
    ]
    if args.dense:
        cmd.extend(["--dense", *args.dense])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    m = json.loads((out / "m1/manifest.json").read_text())
    if m["input_hash"] != load("m1_run.json")["input_hash"]:
        raise ValueError("unmatched corpus")
    for f, h in m["outputs"].items():
        if hashlib.sha256((out / "m1" / f).read_bytes()).hexdigest() != h:
            raise ValueError(f)
    controls = {}
    for script in ("check_math", "interventions"):
        controls[script] = json.loads(
            subprocess.check_output([sys.executable, str(LAB / (script + ".py"))])
        )
    report = evaluate(load("ref_responses.json"))
    save("reference_report.json", report)
    save("blind_review.json", review(report["rows"]))
    order = compare(load("reordered.json"))
    results, rows = execute(args.macro)
    save("signed.json", results)
    save("forecasts.json", rows)
    idx = {a["uid"]: a for a in inventory().values()}
    if not all(
        any(a["span"] in p["abstract"] and a["work"] == p["id"] for p in source)
        for a in idx.values()
    ):
        raise ValueError("unbound source")
    pool = {digest(json.dumps(p["support"])): p for p in results["paths"]}
    votes = load("advice.json")
    for v in votes:
        if set(v["display"]) != set(pool) or sorted(v["rank"]) != sorted(pool):
            raise ValueError("ranking mismatch")
    if votes[0]["display"] != votes[1]["display"][::-1]:
        raise ValueError("order mismatch")
    for k, p in pool.items():
        p["interest_ranks"] = [v["rank"].index(k) + 1 for v in votes]
        p["sources"] = [idx[u] for u in p["support"]]
        p["prior_art"] = evidence(p, results["edges"])
        p["novelty"] = "unknown"
    save("portfolio.json", pool)
    if args.scierc:
        from evidence_benchmark import assess

        save("evidence.json", assess(*args.scierc))
    save(
        "summary.json",
        dict(
            stage="spent development",
            model_calls="replayed",
            works=m["works"],
            passages=m["spans"],
            mapped=m["mapped_spans"],
            m1_proposals=m["proposals"],
            controls=controls,
            phase2_atoms=len(idx),
            original=report["states"],
            order=order,
            chains=len(pool),
            ranker_same_top=votes[0]["rank"][0] == votes[1]["rank"][0],
            scierc_replayed=bool(args.scierc),
            human_review="pending",
            forecast_metrics=results["metrics"],
        ),
    )


if __name__ == "__main__":
    main()
