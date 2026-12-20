"""Connect released Alien conceptual atoms to source-grounded contextual relations.
Transfer suggestions are never marked as assertions or scored as scientific truth.
"""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from assembly import assemble, save, sha
from models import PL
from qualify import extract, fit, links


def keys(s):
    return {w for w in re.findall(r"[a-z][a-z0-9-]+", s.lower()) if len(w) > 3}


def proposal(source, concept):
    return dict(
        status="speculative",
        intervention=concept["id"],
        target=source["purpose"],
        comparator=source["resource"] if source["role"] == "Method" else None,
        resource_role=source["role"],
        evaluation="method comparison"
        if source["role"] == "Method"
        else "resolve resource role before designing comparison",
        prediction="Lower held-out task loss at equal compute",
        assumptions=[
            "Compatible inputs and outputs",
            "Comparable loss and evaluation split",
        ],
        falsifier="No reduction against the source method on the same unseen examples",
        uncertainty="No compatibility, novelty or empirical improvement established",
    )


def integrate(root, folder, train, n, out, prior=None):
    records = [json.loads(x) for x in (root / PL).open()][:n]
    pred = {
        name: {
            x["key"]: x["edges"]
            for x in list(map(json.loads, (folder / (name + ".jsonl")).open()))[:n]
        }
        for name in (["dy"] if prior else ["packed", "dy", "pure"])
    }
    expected = {d["doc_key"] for d in records}
    if len(expected) != n or any(set(rows) != expected for rows in pred.values()):
        raise ValueError("incomplete or duplicate predictions")
    if prior:
        p = prior / "pl_marker.json"
        if (
            sha(p)
            != json.loads((prior / "lock.json").read_text())["hashes"]["pl_marker"]
        ):
            raise ValueError("drift")
        pred["PL_spans_sparse_head"] = {
            k: v["learned"] for k, v in json.loads(p.read_text()).items()
        }
    model = fit(json.loads(train.read_text()))
    frames = []
    index = defaultdict(set)
    examples = []
    for d in records:
        doc = d["doc_key"]
        words = sum(d["sentences"], [])
        version = sha_text(words)
        votes = defaultdict(list)
        for name, rows in pred.items():
            for e in rows[doc]:
                votes[tuple(e)].append(name)
        mentions = [
            (a, b + 1, k, " ".join(words[a : b + 1]))
            for line in d["predicted_ner"]
            for a, b, k in line
        ]
        types = {(a, b): k for a, b, k, _ in mentions}
        tuples = assemble(doc, mentions, [(0, len(words))])
        # Explicit provenance for every proposed method/task join, including unsupported alternatives.
        for row in tuples.values():
            args = row["arguments"]
            a, b = args["Method"]["span"]
            c, h = args["Task"]["span"]
            row.update(version=version, models=votes.get((a, b - 1, c, h - 1), []))
            examples.append(row)
        start = 0
        for sent in d["sentences"]:
            end = start + len(sent)
            claims = extract(model, sent)
            for (a, b, c, h), sources in sorted(votes.items()):
                if not start <= a < end:
                    continue
                if not all(start <= x < end for x in (a, b, c, h)):
                    raise ValueError("span")
                frame = dict(
                    work=doc,
                    version=version,
                    role=types.get((a, b + 1), "untyped"),
                    resource=" ".join(words[a : b + 1]),
                    purpose=" ".join(words[c : h + 1]),
                    spans=[[a, b + 1], [c, h + 1]],
                    models=sources,
                    claim_scope=[start, end],
                    sentence_modifiers=list(links(claims)),
                )
                for word in keys(frame["resource"] + " " + frame["purpose"]):
                    index[word].add(len(frames))
                frames.append(frame)
            start = end
    path = root / "papers/clusters_80.json"
    released = json.loads(path.read_text())["atom_assignments"]
    best = {}
    # Sparse lexical routing across released ideas, excluding the transfer evaluation entirely.
    for i, r in enumerate(released):
        terms = keys(r["text"])
        hits = Counter()
        for t in terms:
            if t in index:
                hits.update(index[t])
        for j, count in hits.items():
            if count < 2:
                continue
            score = count / (len(terms) ** 0.5)
            if score > best.get(j, (0, None))[0]:
                best[j] = (
                    score,
                    dict(
                        id=i,
                        work=r["paper_id"],
                        cluster=r["cluster"],
                        hash=sha_text(r["text"]),
                    ),
                )
    for j, (_, candidate) in best.items():
        frames[j].update(alien=candidate, proposal=proposal(frames[j], candidate))
    save(
        out,
        dict(
            idea_source=sha(path),
            concepts=len(released),
            docs=n,
            frames=frames,
            assembled=examples,
            proposals=len(best),
        ),
    )


def sha_text(x):
    import hashlib

    return hashlib.sha256(json.dumps(x, ensure_ascii=False).encode()).hexdigest()


if __name__ == "__main__":
    integrate(*map(Path, sys.argv[1:4]), int(sys.argv[4]), *map(Path, sys.argv[5:]))
