"""Frozen bAbI pilot. Training receives answer feedback only."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from everyday import Memory, answer, fingerprint, query, save


def questions(path):
    story = []
    for line in path.read_text().splitlines():
        idx, text = line.split(" ", 1)
        idx = int(idx)
        if idx == 1:
            story = []
        if "\t" in text:
            q, y, s = text.split("\t")
            yield tuple(story), q.strip(), y.strip(), sorted(map(int, s.split()))
        else:
            story.append((idx, text))


def signature(lines, q):
    return fingerprint([[t for _, t in lines], q])


def last_place(lines, q, places):
    for _, s in reversed(lines):
        x = s.rstrip(".").split()[-1].lower()
        if x in places:
            k, _, *dest = query(q)
            return ("yes" if x == dest[0] else "no") if k == "yes" else x
    return "unknown"


def run(base, out):
    out.mkdir()
    hashes = {}

    def get(task, split):
        path = (
            base / "lists.txt"
            if task == 8
            else next(base.glob(f"qa{task}_*_{split}.txt"))
        )
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        return list(questions(path))

    train = {t: get(t, "train") for t in [1, 8, 9]}
    seen = {signature(l, q) for ds in train.values() for l, q, _, _ in ds}
    m = Memory()
    history = []
    examples = []
    snapshots = {}
    for task, rows in train.items():
        misses = Counter()
        for i, (l, q, y, _) in enumerate(rows, 1):
            before = m.lexicon()
            prediction = answer(l, q, before)
            updates = m.observe(l, q, y, "training")
            if prediction["answer"] != y:
                misses["miss"] += 1
                if len(examples) < 100:
                    examples.append([task, i, prediction["answer"], y, signature(l, q)])
            if before != m.lexicon():
                history.append([task, i, updates, m.lexicon()])
            if i in (10, 50, 200, 1000):
                snapshots[f"{task}.{i}"] = m.lexicon()
    save(out / "memory.json", m.snapshot())
    vocab = Memory.restore(json.loads((out / "memory.json").read_text())).lexicon()
    if vocab != m.lexicon():
        raise ValueError("replay")
    results = {}
    cases = []
    for task in [1, 2, 3, 6, 9, 11, 12, 13]:
        test = get(task, "test")
        c = Counter()
        for i, (l, q, y, evidence) in enumerate(test, 1):
            duplicate = signature(l, q) in seen
            c["total"] += 1
            c["overlap"] += int(duplicate)
            c["last_place"] += int(last_place(l, q, m.places) == y)
            for arm, lex, kwargs in [
                ("empty", {}, {}),
                ("full", vocab, {}),
                ("fixed_object", vocab, dict(carry=False)),
                ("no_history", vocab, dict(history=False)),
                ("no_coreference", vocab, dict(resolve=False)),
            ]:
                p = answer(l, q, lex, **kwargs)
                correct = p["answer"] == y
                c[arm] += int(correct)
                if arm == "full":
                    c["abstain"] += int(p["answer"] == "unknown")
                    c["support"] += int(p["evidence"] == evidence)
                    c["joint"] += int(correct and p["evidence"] == evidence)
                    c["novel_correct"] += int(correct and not duplicate)
                    if not correct or p["evidence"] != evidence:
                        cases.append([task, i, p["answer"], y, p["evidence"], evidence])
        results[task] = dict(c)
        print(task, dict(c), flush=True)
    save(
        out / "results.json",
        dict(
            hashes=hashes,
            history=history,
            snapshots=snapshots,
            verbs=dict(m.counts),
            results=results,
            training_misses=examples,
        ),
    )
    save(out / "errors.json", cases)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
