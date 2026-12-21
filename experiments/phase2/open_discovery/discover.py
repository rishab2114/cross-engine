"""Problem-optional exploration over source-addressable text, code and Alien atoms."""

import ast
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

from cache_lab import run as cache_trial


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def atom(kind, source, text, **meta):
    return dict(
        kind=kind,
        source=source,
        text=text,
        id=digest(json.dumps([kind, source, text])),
        **meta,
    )


def files(path):
    text = path.read_text()
    if path.suffix == ".py":
        for node in ast.walk(ast.parse(text)):
            if isinstance(
                node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
            ) and ast.get_docstring(node):
                yield atom(
                    "code",
                    f"{path.name}:{node.lineno}:{node.name}",
                    ast.get_docstring(node),
                    version=digest(text),
                )
    else:
        for m in re.finditer(r"[^\n]{40,}", text):
            yield atom(
                "document",
                f"{path.name}:{m.start()}-{m.end()}",
                m[0],
                version=digest(text),
            )


def load(catalog, history, extra):
    d = json.loads(catalog.read_text())
    clusters = [
        atom("cluster", str(i), c["name"], context=c.get("description") or "")
        for i, c in d["clusters"].items()
    ]
    papers = [
        atom("paper", f"{a['paper_id']}:{i}", a["text"], cluster=a["cluster"])
        for i, a in enumerate(d["atom_assignments"])
    ]
    logs = [atom("memory", digest(p), p) for p in json.loads(history.read_text())]
    return clusters, papers, logs + [a for path in extra for a in files(path)]


def facets(a):
    text = a["text"]
    context = a.get("context", "") or ""
    clauses = re.split(r"(?<=[.!?])\s+|[;]|, (?=by |using |through |to )", text)

    def collect(pattern):
        return " ".join(c for c in clauses if re.search(pattern, c, re.I))

    return dict(
        concept=text,
        context=text + " " + context,
        method=collect(
            r"\b(using|by|through|via|apply|algorithm|strategy|method|model|function)\b"
        ),
        problem=collect(
            r"\b(lack|failed|lost|bottleneck|limitation|challenge|problem|error|errors|cost|failure|regression|weakness|missed|reduce|improve)\b"
        ),
    )


class Index:
    def __init__(self, atoms):
        self.rows = sorted(atoms, key=lambda x: x["id"])
        self.views = {}
        values = [facets(a) for a in self.rows]
        for key in values[0]:
            docs = [v[key] for v in values]
            vector = TfidfVectorizer(stop_words="english", sublinear_tf=True)
            try:
                matrix = vector.fit_transform(docs)
            except ValueError:
                continue
            self.views[key] = (vector, matrix)

    def rank(self, text, key, kind=None, limit=5):
        if key not in self.views:
            return []
        vector, matrix = self.views[key]
        scores = (matrix @ vector.transform([text]).T).toarray().ravel()
        ids = [
            i
            for i, r in enumerate(self.rows)
            if scores[i] > 0 and (kind is None or r["kind"] == kind)
        ]
        return [
            (self.rows[i]["id"], float(scores[i]))
            for i in sorted(ids, key=lambda i: -scores[i])[:limit]
        ]


def explore(index, official, objective=""):
    byid = {a["id"]: a for a in index.rows}
    groups = {int(a["source"]): a for a in index.rows if a["kind"] == "cluster"}
    proposals = []
    for seq in official["top_k_sequences"]:
        atoms = [groups[i] for i in seq["cluster_ids"]]
        proposals.append(
            dict(
                mode="alien",
                ids=[a["id"] for a in atoms],
                rank=seq["rank_fused"],
                status="unverified",
            )
        )
    for a in index.rows:
        if a["kind"] == "cluster":
            continue
        gap = facets(a)["problem"]
        query = gap or a["text"]
        for channel in ("concept", "method", "context", "problem"):
            hits = index.rank(query, channel, "cluster", 2)
            if not hits:
                continue
            source = byid[hits[0][0]]
            # A second hop crosses facets. Preserve both retrieval scores.
            second = next(
                (
                    hit
                    for hit in index.rank(
                        source["text"],
                        "method" if channel != "method" else "context",
                        "cluster",
                        3,
                    )
                    if hit[0] != source["id"]
                ),
                None,
            )
            if second:
                proposals.append(
                    dict(
                        mode="gap" if gap else "analogy",
                        ids=[a["id"], source["id"], second[0]],
                        channel=channel,
                        scores=[hits[0][1], second[1]],
                        status="unverified",
                    )
                )
    rng = random.Random(73)
    for _ in range(len(official["top_k_sequences"])):
        proposals.append(
            dict(
                mode="random",
                ids=rng.sample(sorted(a["id"] for a in groups.values()), 3),
                status="unverified",
            )
        )
    if objective:
        ranks = {
            key: dict(index.rank(objective, key, limit=len(index.rows)))
            for key in index.views
        }
        for p in proposals:
            p["objective"] = {
                k: max(s.get(i, 0) for i in p["ids"]) for k, s in ranks.items()
            }
    return proposals


def main(catalog, results, history, out, extra, objective="", cache=False):
    out.mkdir()
    clusters, papers, other = load(catalog, history, extra)
    source = clusters + other
    index = Index(source)
    official = json.loads(results.read_text())
    proposals = explore(index, official, objective)
    trial = (
        cache_trial(papers + other)
        if cache
        else dict(evidence={}, candidates=[], baseline=None, selected=None, summary={})
    )
    evidence = {e["atom"] for entries in trial["evidence"].values() for e in entries}
    selected = source + [p for p in papers if p["id"] in evidence]
    lookup = {a["id"]: a for a in selected}
    assert all(i in lookup for p in proposals for i in p["ids"])
    recipes = []
    for candidate in trial["candidates"]:
        keys = candidate.split("+")
        recipes.append(
            dict(
                mode="cache_transfer",
                ids=[trial["evidence"][k][0]["atom"] for k in keys],
                policy=candidate,
                hypothesis=f"Evict the lowest product of {' and '.join(keys)} scores to reduce total miss cost versus {trial['baseline']}.",
                assumptions=[
                    "equal-sized entries",
                    "miss cost observed on first request",
                    "history predicts reuse",
                ],
                test="paired synthetic streams, 16 entries, 800 requests",
                status="simulated",
                delta=trial["summary"]["overall"]["means"][candidate][0]
                - trial["summary"]["overall"]["means"][trial["baseline"]][0],
            )
        )
    proposals.extend(recipes)
    # Review queue: keep alternative directions even when terms don't align.
    cards = []
    for p in proposals:
        if p["mode"] != "gap" or lookup[p["ids"][0]]["kind"] != "memory":
            continue
        target, method, partner = [lookup[i] for i in p["ids"]]
        cards.append(
            dict(
                ids=p["ids"],
                channel=p["channel"],
                scores=p["scores"],
                trigger=facets(target)["problem"],
                transfer=method["text"],
                alternative=partner["text"],
                question="Can the first approach reduce the recorded failure, and does adding the second approach help?",
                design="Compare unchanged, first only, second only and combined on the same cases. Record gains and regressions separately.",
                uncertainty="No variable mapping or compatibility established.",
                status="unverified",
            )
        )
    cards.sort(key=lambda r: (-r["scores"][0], r["ids"]))
    (out / "review.json").write_text(json.dumps(cards, indent=2))
    summary = dict(
        catalog_hash=hashlib.sha256(catalog.read_bytes()).hexdigest(),
        config=official["config"],
        objective=objective,
        counts=Counter(a["kind"] for a in source + papers),
        modes=Counter(p["mode"] for p in proposals),
        baseline=trial["baseline"],
        selected=trial["selected"],
        summary=trial["summary"],
        evidence=trial["evidence"],
        recipes=recipes,
    )
    for name, obj in [
        ("summary", summary),
        ("proposals", proposals),
        ("sources", lookup),
        ("trial", trial),
    ]:
        (out / (name + ".json")).write_text(
            json.dumps(obj, sort_keys=True, indent=2 if name == "summary" else None)
        )
    print(summary["counts"], summary["modes"], trial["selected"], trial["baseline"])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    for key in ["catalog", "results", "history", "out"]:
        parser.add_argument(key, type=Path)
    parser.add_argument("extra", nargs="*", type=Path)
    parser.add_argument("--cache", action="store_true")
    parser.add_argument("--objective", default="")
    main(**vars(parser.parse_args()))
