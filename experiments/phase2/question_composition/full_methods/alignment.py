"""Small typed aspect-assignment comparator. Every candidate remains eligible."""

import json
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

STOP = set(
    "a an and as at be by can for from in is it of on or that the this to use with".split()
)
ROLES = {
    "purpose": ("purpose",),
    "method": ("method", "purpose"),
    "output": ("purpose", "method", "evaluation"),
    "condition": ("condition",),
    "evaluation": ("evaluation",),
}


def tokens(text):
    return set(re.findall(r"[a-z][a-z0-9]+", text.lower())) - STOP


def cosine(left, right):
    a, b = tokens(left), tokens(right)
    return len(a & b) / math.sqrt(len(a) * len(b)) if a and b else 0.0


def align(donor, target, similarity=None):
    incoming = list(donor)
    receiving = list(target)

    @lru_cache(None)
    def solve(i, used):
        if i == len(incoming):
            return 0.0, ()
        role = incoming[i]
        best = solve(i + 1, used)
        for j, dest in enumerate(receiving):
            if used & (1 << j) or dest not in ROLES[role]:
                continue
            value = (
                cosine(donor[role], target[dest])
                if similarity is None
                else similarity(role, dest)
            )
            if value == 0:
                continue
            total, tail = solve(i + 1, used | (1 << j))
            if total + value > best[0]:
                best = total + value, ((role, dest, value), *tail)
        return best

    total, matches = solve(0, 0)
    return {
        "score": total / max(len(incoming), len(receiving), 1),
        "matches": matches,
        "unmatched_donor": [k for k in donor if all(k != a for a, _, _ in matches)],
        "unmatched_target": [k for k in target if all(k != b for _, b, _ in matches)],
    }


def scores(sources):
    return [
        {
            "donor": a,
            "target": b,
            "lexical": cosine(sources[a]["raw"], sources[b]["raw"]),
            "alignment": align(sources[a]["atom"], sources[b]["atom"]),
        }
        for a in sources
        for b in sources
        if a != b
    ]


if __name__ == "__main__":
    path = Path(sys.argv[1])
    print(json.dumps(scores(json.loads(path.read_text())), indent=2))
