"""Score independently returned question-review packets by experimental arm."""

import argparse
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

CRITERIA = (
    "donor_grounded",
    "target_grounded",
    "coherent_transfer",
    "measurable_comparison",
)
ALLOWED = {"yes", "no", "unsure"}


def check(key, rows):
    ids = [row["code"] for row in rows]
    if len(ids) != len(set(ids)) or set(ids) != set(key):
        raise ValueError("Reviewer must return exactly one row per blinded question")
    assessments = {}
    for row in rows:
        labels = {}
        for name in CRITERIA:
            value = row["assessment"].get(name)
            if value not in ALLOWED:
                raise ValueError(
                    f"{row['code']} missing or invalid {name}. Use yes, no or unsure."
                )
            labels[name] = value
        assessments[row["code"]] = labels
    return assessments


def score(key, reviews):
    if not reviews:
        raise ValueError("At least one completed review is required")
    validated = [check(key, rows) for rows in reviews]
    arms = defaultdict(lambda: defaultdict(lambda: dict(yes=0, no=0, unsure=0)))
    for review in validated:
        for code, labels in review.items():
            arm = key[code]["arm"]
            for criterion, value in labels.items():
                arms[arm][criterion][value] += 1
    agreement = defaultdict(lambda: dict(equal=0, total=0))
    for left, right in combinations(validated, 2):
        for code in key:
            for criterion in CRITERIA:
                agreement[criterion]["equal"] += int(
                    left[code][criterion] == right[code][criterion]
                )
                agreement[criterion]["total"] += 1
    return {"reviewers": len(validated), "ratings_by_arm": arms, "agreement": agreement}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", type=Path)
    parser.add_argument("reviews", type=Path, nargs="+")
    args = parser.parse_args()
    print(
        json.dumps(
            score(
                json.loads(args.key.read_text()),
                [json.loads(path.read_text()) for path in args.reviews],
            ),
            indent=2,
        )
    )
