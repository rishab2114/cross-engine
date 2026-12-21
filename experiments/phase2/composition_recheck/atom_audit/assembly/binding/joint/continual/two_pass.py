"""Continue the retained learner with two batches. Score each snapshot read-only."""

import hashlib
import json
import sys
import tarfile
from pathlib import Path

import spacy

from learn_checked import (
    Context,
    better,
    bind,
    checked,
    compare,
    fit,
    gold,
    prepare,
    propose,
    restore,
    summarize,
    view,
)


def predict(m, r):
    row, x, _, _, off = r
    items, _ = propose(m, x)
    return view(items, bind(m, row, items), off)


def score(m, rows, refs):
    preds = [predict(m, r) for r in rows]
    return summarize([compare(p, g) for p, g in zip(preds, refs, strict=True)]), preds


def changes(old, new, refs):
    out = {}
    for task in refs[0]:

        def flatten(data):
            return {(i, x) for i, d in enumerate(data) for x in d[task]}

        a, b, y = map(flatten, (old, new, refs))
        out[task] = dict(
            gained=len((b - a) & y),
            lost=len((a - b) & y),
            kept=len(a & b & y),
            removed_wrong=len(a - b - y),
            added_wrong=len(b - a - y),
        )
    return out


def learn(base, out):
    ds = checked(
        "../../../train.json",
        "a561593cedd2dc3bf6259a6002c5562a9bffeb4cb11d2f6f2d50235706fa8ec6",
    )
    val = checked(
        "../../val.json",
        "34185238c240720a205afdf7ce141ebf22689bd2b4da712411d62e249270abca",
    )
    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    ctx = Context([d["tokens"] for d in ds])
    pool = prepare(nlp, ds, ctx)
    dev = prepare(nlp, val, ctx)
    ref = [gold(d) for d in val]
    frozen = json.loads((base / "frozen.json").read_text())
    ids = list(frozen["history"]["active112"]["selected"])
    champ = frozen["champion"]
    assert champ == "active80" and len(set(ids)) == len(ids) == 112
    checkpoints = {champ: base / champ}
    m = restore(checkpoints[champ])
    current = score(m, dev, ref)[0]
    assert current == frozen["history"][champ]["validation"]
    log = [dict(candidate=champ, retained=champ, validation=current)]
    for n in (144, 176):
        name = "active" + str(n)
        ranked = sorted(
            (-propose(m, pool[i][1])[1], i) for i in range(len(pool)) if i not in ids
        )
        added = [i for _, i in ranked[:32]]
        ids.extend(added)
        assert len(set(ids)) == len(ids) == n
        path = out / name
        fit([(ds[i], pool[i][0], pool[i][1]) for i in ids], path)
        candidate = restore(path)
        checkpoints[name] = path
        metrics = score(candidate, dev, ref)[0]
        if better(metrics, current):
            champ, m, current = name, candidate, metrics
        log.append(
            dict(candidate=name, retained=champ, added=added, validation=metrics)
        )
        print(name, champ, metrics["qualified"], flush=True)
    (out / "decisions.json").write_text(json.dumps(log, indent=2))
    return checkpoints, log, nlp, ctx, ds + val


def evaluate(out, checkpoints, log, nlp, ctx, development):
    pub = checked(
        "../../../claims.json",
        "6c5a43cf60dccc11f6bc81192093d941afbe0ad3509d4301a2d665e355382a81",
    )
    archive = Path("../../../claim.tgz")
    if (
        hashlib.sha256(archive.read_bytes()).hexdigest()
        != "0a22c7745df410bf742b8ec11e3cf4ac002aa241774b83e0405b4419a9f38f02"
    ):
        raise ValueError("archive")
    with tarfile.open(archive) as t:
        cord = json.load(t.extractfile("SciClaim-main/CORD-19/train_pos_cord_117.json"))
    seen = {"".join(d["tokens"]).lower() for d in development}
    result = {}
    for key, docs, raw in [
        ("pubmed", pub, True),
        ("cord", cord, False),
        ("cord_raw", [d for d in cord if d.get("text")], True),
    ]:
        assert not seen.intersection("".join(d["tokens"]).lower() for d in docs)
        rows = prepare(nlp, docs, ctx, raw)
        refs = [gold(d, raw) for d in docs]
        records = []
        previous = last = initial = None
        for decision in log:
            name = decision["candidate"]
            kept = decision["retained"]
            metrics, preds = score(restore(checkpoints[name]), rows, refs)
            retained, live = score(restore(checkpoints[kept]), rows, refs)
            if records:
                assert live == (preds if kept == name else previous)
            else:
                initial = previous = last = live
            records.append(
                dict(
                    candidate=name,
                    retained=kept,
                    metrics=metrics,
                    live=retained,
                    vs_previous_candidate=changes(last, preds, refs),
                    vs_previous_live=changes(previous, live, refs),
                    vs_start=changes(initial, live, refs),
                    qualified=[
                        (i, sorted(d["qualified"]))
                        for i, d in enumerate(preds)
                        if d["qualified"]
                    ],
                )
            )
            previous, last = live, preds
            print(key, name, metrics["qualified"], retained["qualified"], flush=True)
        result[key] = records
    (out / "scores.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    base, out = map(Path, sys.argv[1:])
    out.mkdir()
    evaluate(out, *learn(base, out))
