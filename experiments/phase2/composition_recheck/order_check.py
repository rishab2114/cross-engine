"""Change display order only, preserving IDs, decoding grammar, model and seed."""

import json
import random
import sys
from pathlib import Path
from unittest.mock import patch

import atom_refs as a
from ref_review import resolve


def reorder(j):
    lines = j["prompt"].splitlines()
    body = lines[-5:]
    if not all(s.startswith(f"[{i}] ") for i, s in enumerate(body, 1)):
        raise ValueError("unexpected packet")
    random.Random(73).shuffle(body)
    prompt = "\n".join(lines[:-5] + body)
    return dict(j, prompt=prompt, id=a.digest(j["key"] + prompt + str(j["seed"])))


def selected():
    return [
        j
        for j in a.jobs()
        if j["key"].split("|")[0] in ("econ04", "tran02")
        and j["key"].endswith(("base", "repeat"))
    ]


def compare(rows):
    previous = json.loads(Path(__file__).with_name("ref_responses.json").read_text())
    answers = {r["id"]: r for r in previous + rows}
    if len(answers) != len(previous) + len(rows):
        raise ValueError("duplicate")
    results = {}
    for j in selected():
        alt = reorder(j)
        l, r = [answers[t["id"]] for t in (j, alt)]
        if l["model_sha256"] != r["model_sha256"]:
            raise ValueError("model")

        def pair(t, ans):
            p = resolve(t, ans["answer"])
            return (
                [p["proposal"][k] for k in ("donor", "target")]
                if "proposal" in p
                else None
            )

        results[j["key"]] = [pair(j, l), pair(alt, r)]
    return results


if __name__ == "__main__":
    items = list(map(reorder, selected()))
    folder = Path(sys.argv[2])
    with patch.object(a, "jobs", return_value=items):
        a.run(Path(sys.argv[1]), folder)
    rows = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
    print(compare(rows))
    with (folder.parent / (folder.name + ".json")).open("x") as f:
        json.dump(rows, f, indent=2)
