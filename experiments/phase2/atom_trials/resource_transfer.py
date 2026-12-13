"""Development test of relaxed need matching with exact output-to-input grounding."""

import json
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path


def extract(folder):
    from direction import parse, parser

    for label in ["history", "self"]:
        path = folder / (label + ".bound")
        atoms = list(map(json.loads, path.open()))
        docs = parser().pipe((a["text"] for a in atoms), batch_size=64)
        mentions = []
        for i, doc in enumerate(docs):
            for r in parse(doc):
                if not r["review"]:
                    mentions.append(
                        {
                            "i": i,
                            "work": atoms[i]["work"],
                            "role": r["role"],
                            "key": r["key"],
                        }
                    )
        (folder / (label + ".roles")).write_text(
            json.dumps(
                {
                    "input_hash": sha256(path.read_bytes()).hexdigest(),
                    "mentions": mentions,
                }
            )
        )


def routes(mentions):
    needs = []
    other = defaultdict(lambda: defaultdict(list))
    for r in mentions:
        if r["role"] == "need":
            needs.append(r)
        else:
            other[r["role"]][r["key"]].append(r)
    edges = [
        (x, y)
        for key, xs in other["output"].items()
        for x in xs
        for y in other["input"].get(key, [])
        if x["work"] != y["work"]
    ]
    return [
        (n, x, y)
        for n in needs
        for x, y in edges
        if n["work"] not in {x["work"], y["work"]}
    ]


def rank(paths, similarity):
    best = {}
    for n, x, y in paths:
        key = n["i"], n["key"]
        path = [n["i"], x["i"], y["i"]]
        score = float(similarity(n, x))
        order = (-score, path, x["key"])
        if score > 0 and (key not in best or order < best[key][0]):
            best[key] = (
                order,
                {"score": score, "path": path, "need": n["key"], "resource": x["key"]},
            )
    return [r for _, r in sorted(best.values(), key=lambda pair: pair[0])]


def compare(folder, label, enc):
    file = folder / (label + ".bound")
    source = json.loads((folder / (label + ".roles")).read_text())
    if source["input_hash"] != sha256(file.read_bytes()).hexdigest():
        raise ValueError("Source mismatch")
    atoms = list(map(json.loads, file.open()))
    paths = routes(source["mentions"])
    result = {"paths": len(paths), "digest": source["input_hash"], "arms": {}}
    if not paths:
        return result
    for arm in ["tfidf", "phrase", "context"]:

        def view(r, arm=arm):
            return atoms[r["i"]]["text"] if arm == "context" else r["key"]

        strings = sorted(
            {view(r) for p in paths for r in p[:2]}, key=lambda s: (len(s), s)
        )
        mat = cosines(strings, enc if arm != "tfidf" else None)
        ids = {s: i for i, s in enumerate(strings)}
        rows = rank(
            paths,
            lambda n, x, mat=mat, ids=ids, view=view: mat[ids[view(n)], ids[view(x)]],
        )
        for row in rows:
            row["sources"] = [
                [atoms[i]["work"], atoms[i]["position"]] for i in row["path"]
            ]
        result["arms"][arm] = rows
    return result


def cosines(strings, enc):
    if enc:
        x = enc.encode(strings)
        return x @ x.T
    from sklearn.feature_extraction.text import TfidfVectorizer

    x = TfidfVectorizer(ngram_range=(1, 2)).fit_transform(strings)
    return (x @ x.T).toarray()


def challenge(enc):
    pairs = json.loads(Path("resource_pairs.json").read_text())
    results = {}
    for name, encoder in [("tfidf", None), ("phrase", enc)]:
        m = cosines([s for row in pairs for s in row], encoder)
        results[name] = [
            {
                "need": q,
                "paraphrase": float(m[3 * i, 3 * i + 1]),
                "near_miss": float(m[3 * i, 3 * i + 2]),
            }
            for i, (q, _, _) in enumerate(pairs)
        ]
    return results


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    if sys.argv[1] == "extract":
        extract(folder)
    elif sys.argv[1] == "compare":
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "facets"))
        from dense import Encoder

        enc = Encoder(*sys.argv[3:5])
        print(
            json.dumps(
                {
                    "encoder": enc.hashes,
                    "challenge": challenge(enc),
                    "history": compare(folder, "history", enc),
                    "self": compare(folder, "self", enc),
                },
                indent=1,
            )
        )
