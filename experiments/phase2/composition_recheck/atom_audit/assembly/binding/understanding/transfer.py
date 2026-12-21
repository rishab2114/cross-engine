"""Closed-loop vocabulary adaptation on renamed worlds. Truth comes from checked examples."""

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from everyday import Memory, answer, save
from experiment import questions
from learn import teach


def run(base, snapshot, out):
    known = json.loads(snapshot.read_text())
    agent = Memory.restore(known)
    verbs = sorted(agent.lexicon())
    labels = ["v" + str(i) for i in range(len(verbs))]
    random.Random(213).shuffle(labels)
    alias = dict(zip(verbs, labels))
    words = re.compile(
        r"\b(" + "|".join(map(re.escape, sorted(alias, key=len, reverse=True))) + r")\b"
    )

    def rename(l):
        return tuple((i, words.sub(lambda m: alias[m[0]], text)) for i, text in l)

    def rows(t, split):
        f = base / "lists.txt" if t == 8 else next(base.glob(f"qa{t}_*_{split}.txt"))
        return list(questions(f))

    train = [
        [(rename(l), q, y, None) for l, q, y, _ in rows(t, "train")] for t in (1, 8, 9)
    ]
    frozen = agent.lexicon()
    budget, trace = teach(agent, train)
    learned = agent.lexicon()
    if any(learned.get(k) != v for k, v in frozen.items()):
        raise ValueError("forgetting")
    scores = Counter()
    for t in (1, 2, 3, 6, 9, 11, 12, 13):
        for l, q, y, _ in rows(t, "test"):
            scores["n"] += 1
            renamed = rename(l)
            scores["unfamiliar_before"] += answer(renamed, q, frozen)["answer"] == y
            scores["unfamiliar_after"] += answer(renamed, q, learned)["answer"] == y
            scores["retained"] += answer(l, q, learned)["answer"] == y
    # Negative feedback can invalidate a candidate meaning, without overwriting the snapshot.
    probe = alias["moved to"]
    agent.observe(
        [(1, "Ari " + probe + " the lounge.")], "Is Ari in the lounge?", "no", "checked"
    )
    assert probe not in agent.lexicon()
    assert frozen == Memory.restore(known).lexicon()
    save(
        out,
        dict(
            seed=213,
            scores=scores,
            feedback=budget,
            aliases=alias,
            trace=trace,
            disputed=probe,
        ),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
