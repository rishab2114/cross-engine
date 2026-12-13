"""Generate public receipts without redistributing the input abstracts."""

from pathlib import Path
import json
import hashlib
import random
import sys


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def report(folder):
    decoded = {}
    for f in sorted(folder.glob("*.decode")):
        r = json.loads(f.read_text())
        decoded[(r["q"], r["arm"])] = r
    summary = {}
    blind = []
    for label in ["self", "history"]:
        data = json.loads((folder / (label + ".revised")).read_text())
        atoms = [json.loads(l) for l in (folder / (label + ".bound")).open()]
        for q, rec in data["questions"].items():
            for arm, bundle in rec["arms"].items():
                p = bundle["packet"]
                rows = p["sources"]
                ids = [s["id"] for s in rows]
                assert len(set(ids)) == len(rows)
                if label == "history":
                    assert all(s["year"] <= 2016 for s in rows)
                for s in rows:
                    assert digest(s.pop("text")) == s["hash"]
                for path in bundle["paths"]:
                    path.pop("slot_map", None)
                    path["references"] = [
                        [atoms[i]["work"], atoms[i]["position"]] for i in path["path"]
                    ]
                if rows:
                    for i, s in zip(bundle["paths"][0]["path"], rows, strict=True):
                        assert (
                            atoms[i]["work"] == s["id"]
                            and digest(atoms[i]["text"]) == s["hash"]
                        )
                p["prior_art_status"] = "unresolved"
                p["uncertainty"] = (
                    "Source compatibility, generalization and novelty unverified."
                )
                p["source_caveats"] = (
                    [atoms[i]["uncertainty"] for i in bundle["paths"][0]["path"]]
                    if rows
                    else []
                )
                p["review"] = (
                    "Check each inferred bridge against full passages. Seek opposite results at matched scope."
                )
                if not rows and arm != "standalone":
                    continue
                r = decoded[q, arm]
                bundle["decode"] = r
                text = r["completion"]["text"]
                review_id = digest([q, arm, text])[:12]
                bundle["review_id"] = review_id
                blind.append(
                    dict(
                        id=review_id,
                        objective=q,
                        proposal=text,
                        references=[
                            dict(work=s["id"], sentence=s["position"]) for s in rows
                        ],
                        grounding=None,
                        feasibility=None,
                        originality=None,
                        scientific_validity=None,
                        matches_later_relationship=None,
                        counterevidence=None,
                    )
                )
        summary[label] = data
    random.Random(634).shuffle(blind)
    Path("review.json").write_text(json.dumps(blind, indent=2) + "\n")
    Path("receipt.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    report(Path(sys.argv[1]))
