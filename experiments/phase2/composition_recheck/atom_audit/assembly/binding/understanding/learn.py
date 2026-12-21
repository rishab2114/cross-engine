"""Select informative questions, acquire checked answers and replay earlier lessons."""

import json
import random
import sys
from collections import Counter
from pathlib import Path

from everyday import Memory, answer, events, query, save
from experiment import questions, signature


def relevant(lines, q, memory):
    mode, person, *_ = query(q)
    visited = set()
    for _, people, verb, obj, _ in reversed(list(events(lines))):
        if person not in people:
            continue
        if mode == "list":
            if obj in visited or obj in memory.places:
                continue
            visited.add(obj)
        yield verb
        if mode != "list":
            break


def check(lessons, lex):
    return [answer(l, q, lex)["answer"] == y for l, q, y in lessons]


def teach(memory, batches, active=True, budgets=None):
    trace = []
    lessons = []
    spent = []
    prior = memory.lexicon()
    for batch_id, ds in enumerate(batches):
        n = 0
        for l, q, truth, _ in ds:
            if budgets and n >= budgets[batch_id]:
                break
            if active and not any(w not in prior for w in relevant(l, q, memory)):
                continue
            before = answer(l, q, prior)["answer"]
            # Only now is the reference answer consumed. No supporting lines used.
            n += 1
            updates = memory.observe(l, q, truth, "training")
            new = memory.lexicon()
            lessons.append((l, q, truth))
            if new != prior:
                trace.append(
                    dict(
                        batch=batch_id,
                        asked=n,
                        episode=signature(l, q),
                        old_answer=before,
                        change={
                            w: new.get(w)
                            for w in sorted(set(new) | set(prior))
                            if new.get(w) != prior.get(w)
                        },
                        regressions=sum(
                            a and not b
                            for a, b in zip(check(lessons, prior), check(lessons, new))
                        ),
                    )
                )
                prior = new
        spent.append(n)
    return spent, trace


def evaluate(lex, tests):
    return {
        i: sum(answer(l, q, lex)["answer"] == y for l, q, y, _ in ds)
        for i, ds in tests.items()
    }


def run(root, out):
    out.mkdir()

    def data(task, split):
        return list(
            questions(
                root / "lists.txt"
                if task == 8
                else next(root.glob(f"qa{task}_*_{split}.txt"))
            )
        )

    batches = [data(t, "train") for t in (1, 8, 9)]
    tests = {t: data(t, "test") for t in (1, 2, 3, 6, 9, 11, 12, 13)}
    learned = Memory()
    spent, trace = teach(learned, batches)
    save(out / "memory.json", learned.snapshot())
    lex = Memory.restore(json.loads((out / "memory.json").read_text())).lexicon()
    comparisons = {}
    for name in ["active", "sequential", "random"]:
        if name == "active":
            agent = learned
        else:
            agent = Memory()
            rng = random.Random(73)
            ds = (
                [rng.sample(d, len(d)) for d in batches]
                if name == "random"
                else batches
            )
            teach(agent, ds, False, spent)
        comparisons[name] = dict(
            answers=evaluate(agent.lexicon(), tests), vocabulary=agent.lexicon()
        )
    replay = {}
    for i, rows in tests.items():
        c = Counter()
        for l, q, y, ref in rows:
            p = answer(l, q, lex)
            for k, lines in [("reference", ref), ("predicted", p["evidence"])]:
                c[k] += (
                    answer([(n, t) for n, t in l if n in lines], q, lex)["answer"] == y
                )
            c["exact"] += sorted(ref) == p["evidence"]
        replay[i] = c
    save(
        out / "active.json",
        dict(spent=spent, trace=trace, arms=comparisons, replay=replay),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
