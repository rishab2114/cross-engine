"""Small corpus-only directed prior-art diagnostic. Never asserts novelty."""

from collections import defaultdict
import re


def terms(s):
    return re.sub(r"\brates?$", "", s.casefold()).strip()


def evidence(path, edges):
    target = [terms(s) for s in path["path"]]
    possible = defaultdict(dict)
    for i, (x, y) in enumerate(zip(target, target[1:])):
        for e in edges:
            if (terms(e["x"]), terms(e["y"])) == (x, y):
                possible[e["work"]][i] = e["uid"]
    both = {w: d for w, d in possible.items() if len(d) == 2}
    return dict(
        scope="Phase 2B extracted signed edges only, ignores timing and sign for screening",
        candidate_works=both,
        match="both directions or steps in one source"
        if both
        else "partial evidence only",
        exact_hypothesis="not established",
        novelty="unknown",
    )
