"""Score full archived arms and a separate matched prefix pilot, never impute missing outputs."""

import json
import sys
from collections import Counter
from pathlib import Path

from relation import gold

from assembly import metrics, save, sha
from models import PL


def evaluate(test, root, prior, folder, n, out):
    n = int(n)
    docs = list(map(json.loads, test.open()))
    full = {}
    for arm in ("packed", "dy", "gl"):
        log = json.loads((Path(__file__).parent / "archive" / (arm + ".json")).read_text())
        if log["source"] != sha(test) or log["documents"] != len(docs):
            raise ValueError("corpus mismatch")
        full[arm] = {
            k: metrics(*v[:3]) for k, v in log["stats"].items() if k in ("all", "uses")
        }
    old = json.loads((prior / "external.json").read_text())
    if json.loads((prior / "lock.json").read_text())["test"] != sha(test):
        raise ValueError("baseline mismatch")
    for arm in ("learned", "cue"):
        full[arm] = {"uses": metrics(*old["pl_marker"][arm]["counts"])}
    rows = {}
    for arm in ("packed", "dy", "pure", "qwen"):
        data = list(map(json.loads, (folder / (arm + ".jsonl")).open()))[:n]
        if len(data) != n:
            raise ValueError("incomplete pilot " + arm)
        rows[arm] = {x["key"]: x for x in data}
        if len(rows[arm]) != n:
            raise ValueError("duplicate")
    outputs = {}
    goldset = set()
    invalid = 0
    for released in map(json.loads, (root / PL).open()):
        key = released["doc_key"]
        if key not in rows["qwen"]:
            continue
        doc = next(x for x in docs if x["doc_key"] == key)
        if doc["sentences"] != released["sentences"]:
            raise ValueError("token drift")
        offset = rows["qwen"][key]["start"]
        invalid += rows["qwen"][key]["bad"]
        i = 0
        for sent in doc["sentences"]:
            if i == offset:
                break
            i += len(sent)
        else:
            raise ValueError("no common sentence")

        def select(edges):
            return {(key, *e) for e in edges if all(i <= z < i + len(sent) for z in e)}

        goldset.update(select(gold(doc)))
        for arm, answers in rows.items():
            outputs.setdefault(arm, set()).update(select(answers[key]["edges"]))
    votes = Counter(e for arm in ("packed", "dy", "pure") for e in outputs[arm])
    outputs["union"] = set(votes)
    outputs["two_votes"] = {e for e, c in votes.items() if c >= 2}
    save(
        out,
        dict(
            archived=full,
            documents=len(docs),
            source=sha(test),
            pilot_sentences=n,
            qwen_invalid=invalid,
            pilot={
                k: metrics(len(p & goldset), len(p), len(goldset))
                for k, p in outputs.items()
            },
        ),
    )


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:5]), sys.argv[5], Path(sys.argv[6]))
