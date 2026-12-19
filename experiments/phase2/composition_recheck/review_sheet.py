"""Local review export. Keep private mapping separate from reviewer files."""

import json
import random
import sys
from pathlib import Path

from assess import papers, summarize
from packets import build, digest, read


def export(folder, out, version="v2"):
    jobs = build(version)
    responses = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
    summarize(jobs, responses)
    questions = {q["qid"]: q["text"] for q in read("design")["questions"]}
    byid = {j["id"]: j for j in jobs}
    random.Random(60219).shuffle(responses)
    rows = []
    mapping = {}
    for r in responses:
        j = byid[r["id"]]
        code = digest("review/" + j["id"])
        mapping[code] = j["key"]
        rows.append(
            dict(
                code=code,
                question=questions[j["key"].split("|")[0]],
                answer=r["answer"],
                sources=[
                    {k: papers()[i][k] for k in ("title", "abstract", "year")}
                    for i in j["source_ids"]
                ],
                ratings={
                    k: None
                    for k in (
                        "output_supported",
                        "input_supported",
                        "bridge_justified",
                        "assumptions_explicit",
                        "prediction_falsifiable",
                        "reported_measurements_supported",
                        "experiment_feasible",
                        "prior_test_reference",
                        "notes",
                    )
                },
            )
        )
    out.mkdir(parents=True, exist_ok=False)
    (out / "private.json").write_text(json.dumps(mapping))
    (out / "review.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    export(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
