"""Descriptive controls for pointer choice, never scientific support scores."""

import json
import re
from itertools import permutations
from pathlib import Path

from ref_review import FIELDS, evaluate, jobs


def controls(responses):
    report = evaluate(responses)
    packets = {j["key"]: j for j in jobs()}
    for key, row in report["rows"].items():
        refs = packets[key]["refs"]
        choices = list(permutations(refs, 2))

        def different(pair):
            return refs[pair[0]]["work"] != refs[pair[1]]["work"]

        row["uniform_distinct_probability"] = sum(map(different, choices)) / len(
            choices
        )
        row["first_two_distinct"] = different(choices[0])
        if "proposal" in row:
            p = row["proposal"]
            row["chose_first_two"] = (p["donor"], p["target"]) == choices[0]
            row["bare_references"] = [
                k for k in FIELDS if re.fullmatch(r"[A-E][1-3][.]?", p[k].strip(), re.I)
            ]
            row["repeated_fields"] = len(FIELDS) - len(
                {p[k].casefold().strip(" .") for k in FIELDS}
            )
    return report


if __name__ == "__main__":
    r = controls(json.loads(Path(__file__).with_name("ref_responses.json").read_text()))
    print(json.dumps(r, indent=2))
