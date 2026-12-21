"""Validation-only rollback drill. Reference test results are never read."""

import hashlib
import sys

from lab import lab
from learn_checked import (
    Context,
    Path,
    better,
    bind,
    checked,
    compare,
    gold,
    json,
    prepare,
    propose,
    restore,
    spacy,
    summarize,
    view,
)


def run(out):
    frozen = json.loads((out / "frozen.json").read_text())
    name = frozen["champion"]
    ds = checked(
        "../../../train.json",
        "a561593cedd2dc3bf6259a6002c5562a9bffeb4cb11d2f6f2d50235706fa8ec6",
    )
    val = checked(
        "../../val.json",
        "34185238c240720a205afdf7ce141ebf22689bd2b4da712411d62e249270abca",
    )
    ctx = Context([d["tokens"] for d in ds])
    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    dev = prepare(nlp, val, ctx)

    def score(m, docs, rows):
        counts = []
        sig = []
        for d, (row, f, _, _, off) in zip(docs, rows, strict=True):
            items, _ = propose(m, f)
            pred = view(items, bind(m, row, items), off)
            sig.append({k: sorted(v) for k, v in pred.items()})
            counts.append(compare(pred, gold(d)))
        return summarize(counts), hashlib.sha256(
            json.dumps(sig, sort_keys=True).encode()
        ).hexdigest()

    m = restore(out / name)
    before, digest = score(m, val, dev)
    if before != frozen["history"][name]["validation"]:
        raise ValueError("replay mismatch")
    # Adversarial candidate update disables directed links.
    m[3][:2] = -10000
    after, bad_digest = score(m, val, dev)
    if better(after, before) or digest == bad_digest:
        raise ValueError("failed corruption drill")
    replay = score(restore(out / name), val, dev)
    if replay != (before, digest):
        raise ValueError("rollback failure")
    docs, _ = lab()
    for d in docs:
        words = d["tokens"]
        words[0:] = [
            {
                "raises": "boosts",
                "increases": "amplifies",
                "raised": "boosted",
                "increased": "amplified",
                "decreases": "diminishes",
                "reduces": "lowers",
                "decreased": "diminished",
                "reduced": "lowered",
                "constant": "fixed",
            }.get(w, w)
            for w in words
        ]
    rows = prepare(nlp, docs, ctx)
    stress = {
        k: score(restore(out / k), docs, rows)[0] for k in ["active112", "physics112"]
    }
    report = dict(
        checkpoint=name,
        before=digest,
        damaged=bad_digest,
        restored=replay[1],
        damaged_metrics=after,
        paraphrases=stress,
    )
    with (out / "rollback.json").open("x") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
