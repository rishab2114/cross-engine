"""Post-ranking review prompts. Missing words can be harmless paraphrases."""

import json
import re
import sys
from hashlib import sha256
from pathlib import Path


def warnings(need, resource, provider):
    terms = lambda s: set(re.findall(r"[a-z0-9]+", s.lower()))
    missing = sorted(terms(need) - terms(resource))
    flags = []
    if missing:
        flags.append(
            "Check missing requirement terms against the source, including synonyms."
        )
    if re.search(
        r"\b(?:provided|learned|supplied|generated|produced) by\b",
        provider,
        re.IGNORECASE,
    ):
        flags.append(
            "Identify the actual provider. This sentence may attribute the output elsewhere."
        )
    if re.search(
        r"\b(?:hypothesi[sz]\w*|conjectur\w*|speculat\w*)\b", provider, re.IGNORECASE
    ):
        flags.append("Distinguish the reported hypothesis from a demonstrated result.")
    return {"unmatched_terms": missing, "questions": flags}


def packets(data, folder):
    for name in ("history", "self"):
        file = folder / (name + ".bound")
        if sha256(file.read_bytes()).hexdigest() != data[name]["digest"]:
            raise ValueError("Wrong source snapshot")
        atoms = list(map(json.loads, file.open()))
        for arm, rows in data[name]["arms"].items():
            for rank, r in enumerate(rows, 1):
                sources = [atoms[i] for i in r["path"]]
                if [[a["work"], a["position"]] for a in sources] != r["sources"]:
                    raise ValueError("Mismatched source IDs")
                yield dict(
                    corpus=name,
                    arm=arm,
                    rank=rank,
                    **r,
                    review=warnings(r["need"], r["resource"], sources[1]["text"]),
                    context=[s["context"] for s in sources],
                    compatible=None,
                    tested_before=None,
                    reviewer=None,
                )


if __name__ == "__main__":
    data = json.loads(Path("resource_results.json").read_text())
    for record in packets(data, Path(sys.argv[1])):
        print(json.dumps(record))
