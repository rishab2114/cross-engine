"""Inspect syntax and standard-library equivalences. Never run source text as code."""

import ast
import heapq
import inspect
import json
import random
import re
import statistics
import sys
import time
from pathlib import Path

from discover import Index


def find_sites(text):
    out = []
    for f in ast.walk(ast.parse(text)):
        if not isinstance(f, ast.FunctionDef):
            continue
        for s in ast.walk(f):
            if (
                not isinstance(s, ast.Subscript)
                or not isinstance(s.slice, ast.Slice)
                or s.slice.lower
                or s.slice.step
                or not s.slice.upper
            ):
                continue
            if isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name):
                out.append(
                    dict(
                        function=f.name,
                        line=s.lineno,
                        operation=s.value.func.id,
                        structure="prefix",
                        expression=ast.unparse(s),
                    )
                )
    return out


def propose(site):
    for fn in (heapq.nsmallest, heapq.nlargest):
        desc = inspect.getdoc(fn)
        if (
            re.search(r"\b" + re.escape(site["operation"]) + r"\(", desc)
            and "[:" in desc
        ):
            yield dict(
                adapter=fn.__name__,
                source=desc,
                target=site,
                preconditions=[
                    "finite scores",
                    "nonnegative integer limit",
                    "stable order for ties",
                ],
            )


def check(fn):
    cases = 0
    for n in [0, 1, 10, 101]:
        for k in [0, 1, 3, 12, 128]:
            for keys in [
                list(range(n)),
                list(reversed(range(n))),
                [i % 4 for i in range(n)],
            ]:
                cases += 1
                if (
                    fn(k, range(n), key=keys.__getitem__)
                    != sorted(range(n), key=keys.__getitem__)[:k]
                ):
                    return False, cases
    return True, cases


def rank(index, q, facet, limit, fn):
    vec, x = index.views[facet]
    s = (x @ vec.transform([q]).T).toarray().ravel()
    ids = [i for i, v in enumerate(s) if v > 0]
    if limit < 0:
        return index.rank(q, facet, limit=limit)
    return [
        (index.rows[i]["id"], float(s[i])) for i in fn(limit, ids, key=lambda i: -s[i])
    ]


def timing(first, second, n):
    times = [[], []]
    for j in range(7):
        for i in [j % 2, 1 - j % 2]:
            fn = [first, second][i]
            t = time.process_time()
            for _ in range(n):
                fn()
            times[i].append((time.process_time() - t) / n)
    return dict(
        seconds=times, ratio=statistics.median(times[0]) / statistics.median(times[1])
    )


def run():
    sites = find_sites(Path("../discover.py").read_text())
    proposals = [p for site in sites for p in propose(site)]
    accepted = []
    for p in proposals:
        fn = {"nsmallest": heapq.nsmallest, "nlargest": heapq.nlargest}[p["adapter"]]
        ok, count = check(fn)
        p.update(matches=ok, cases=count)
        if ok and p["target"]["function"] == "rank":
            accepted.append(fn)
    report = dict(sites=sites, proposals=proposals)
    if not accepted:
        return report
    fn = accepted[0]
    source = json.loads(Path("../output/sources.json").read_text())
    idx = Index([a for a in source.values() if a["kind"] != "paper"])
    queries = [a["text"] for a in idx.rows if a["kind"] == "memory"]
    pairs = [(q, k, n) for q in queries for k in idx.views for n in (1, 3, 10)]

    def old():
        return [idx.rank(q, k, limit=n) for q, k, n in pairs]

    def new():
        return [rank(idx, q, k, n, fn) for q, k, n in pairs]

    assert old() == new()
    report.update(
        rows=len(idx.rows), matched_queries=len(pairs), end_to_end=timing(old, new, 1)
    )
    rng = random.Random(73)
    for size in [400, 20000]:
        scores = [rng.randrange(1000) for _ in range(size)]

        def baseline():
            return sorted(range(size), key=scores.__getitem__)[:3]

        def alt():
            return fn(3, range(size), key=scores.__getitem__)

        assert baseline() == alt()
        report[str(size)] = timing(baseline, alt, 10)
    return report


if __name__ == "__main__":
    with open(sys.argv[1], "x") as f:
        json.dump(run(), f, indent=2)
