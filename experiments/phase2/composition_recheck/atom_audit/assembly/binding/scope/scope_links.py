"""Claim-specific attachment. Sharing changes condition edges only."""

from collections import Counter

import roles
from learner import bind, frames


def between(x, y):
    return (x[2], y[1]) if x[1] < y[1] else (y[2], x[1])


def permits(words, x, y):
    l, h = between(x, y)
    return not any(
        w
        in {
            ".",
            ";",
            "?",
            "!",
            "whereas",
            "but",
            "however",
            "although",
            "instead",
            "except",
            "unless",
            "yet",
            "while",
            "versus",
        }
        for w in words[l:h]
    )


def attach(words, items, edges, mode):
    if mode == "base":
        return set(edges)
    words = [w.lower() for w in words]
    predicates = sorted(t for t in items if t[0] == "association")
    conditions = sorted(t for t in items if t[0] == "qualifier")
    other = {e for e in edges if e[1][0] != "qualifier"}
    pairs = {
        (p, q, "modifier")
        for p in predicates
        for q in conditions
        if p[2] <= q[1] or q[2] <= p[1]
    }
    if mode == "broadcast":
        return other | pairs
    if mode != "scoped":
        raise ValueError(mode)
    direct = {e for e in pairs & edges if permits(words, e[0], e[1])}
    added = set()
    for p, q, _ in direct:
        for x, y, k in pairs:
            if y != q or x == p or not permits(words, x, q) or not permits(words, x, p):
                continue
            # Never reassign one clause's condition across a competing scope.
            left = min(p[1], q[1], x[1])
            right = max(p[2], q[2], x[2])
            if any(t != q and t[1] < right and left < t[2] for t in conditions):
                continue
            if any(h == x and t != q for h, t, _ in direct):
                continue
            if not (q[2] <= min(p[1], x[1]) or q[1] >= max(p[2], x[2])):
                continue
            a, b = between(p, x)
            if any(w in {"and", "or", "also", "nor"} for w in words[a:b]):
                added.add((x, q, k))
    return other | direct | added


def infer(row, items, linker, args):
    words = [r[0] for r in row]
    edges = roles.predict(words, items, args) | {
        e for e in bind(linker, row, items) if e[2] == "modifier"
    }
    return {
        mode: attach(words, items, edges, mode)
        for mode in ("base", "scoped", "broadcast")
    }


def targets(items, edges):
    q = {x for x in items if x[0] == "qualifier"}
    links = {e for e in edges if e[1] in q}
    counts = Counter(e[1] for e in links)
    return dict(
        spans=q,
        links=links,
        shared={e for e in links if counts[e[1]] > 1},
        qualified=frames(edges)["qualified"],
    )
