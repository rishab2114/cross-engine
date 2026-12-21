"""Post-hoc manual scope categories for the 27 misses. No incorporation into training."""

import sys
from pathlib import Path

from assembly import save
from interfaces import load


def group(errors):
    categories = {
        "place": {27, 55, 77},
        "time_or_stage": {19, 26, 38, 59, 76, 90},
        "population_or_condition": {1, 3, 13, 25, 33, 68, 79, 88},
    }
    rows = errors["errors"]
    scopes = {(r["record"], tuple(r["reference"][3])) for r in rows}
    return dict(
        records=len({r["record"] for r in rows}),
        distinct_scopes=len(scopes),
        breakdown={
            k: dict(
                ids=sorted(ids),
                tuples=sum(x["record"] in ids for x in rows),
                unique=len({s for s in scopes if s[0] in ids}),
                missing=sum(
                    x["record"] in ids and "qualifier" in x["missing"] for x in rows
                ),
            )
            for k, ids in categories.items()
        },
    )


if __name__ == "__main__":
    save(Path(sys.argv[2]), group(load(Path(sys.argv[1]))))
