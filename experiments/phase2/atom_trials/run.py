"""Usage: python run.py CSF_JSONL SELF_JSON BGE_ONNX TOKENIZER OUTPUT_DIR"""

import json
import sys
from pathlib import Path
from time import perf_counter
from itertools import combinations
from discover import Library, unique, historical, digest, ACTIONS
from dense import Encoder

QUESTIONS = [
    "Improve machine translation",
    "Improve sentiment classification",
    "Improve relation extraction",
]
SELF = "How can Cross Engine generate diverse scientific hypotheses with stronger evidence grounding?"


def packet(lib, entry):
    rows = []
    for n in entry.get("path", []):
        atom = lib.atoms[n]
        p = lib.papers[lib.owner[n]]
        rows.append(
            dict(
                id=p["id"],
                title=p["title"],
                year=p.get("year"),
                source=atom["source"],
                position=atom["position"],
                hash=digest(atom["text"]),
                text=atom["text"],
            )
        )
    return dict(
        operator=entry.get("operator", "none"),
        action=ACTIONS.get(entry.get("operator"), "propose a combination"),
        links=entry.get("links", []),
        sources=rows,
    )


def proxy(lib, later, q, src):
    analyzer = lib.v.build_analyzer()

    def terms(p):
        return set(analyzer(p["title"] + " " + " ".join(p["abstract"])))

    pairs = []
    idf = lib.v.idf_
    for row in src:
        phrases = [s for s in analyzer(row["title"]) if " " in s]
        if phrases:
            pairs.append(max(phrases, key=lambda t: idf[lib.v.vocabulary_[t]]))
    if not hasattr(lib, "previous"):
        lib.previous = [terms(p) for p in lib.papers]
        lib.subsequent = [(p["id"], terms(p)) for p in later]
    objective = set(analyzer(q.lower().removeprefix("improve ")))
    return [
        dict(
            pair=[a, b],
            earlier=sum({a, b} <= v for v in lib.previous),
            later=[i for i, v in lib.subsequent if objective | {a, b} <= v],
        )
        for a, b in combinations(pairs, 2)
        if a != b
    ]


def trial(papers, questions, enc, out, label, later=None):
    start = perf_counter()
    lib = Library(papers, legacy=True)
    indexed = perf_counter()
    vectors = enc.encode([p["title"] for p in papers])
    packed = perf_counter()
    stats = dict(
        works=len(papers),
        input_hash=digest(papers),
        roles={r: len(a) for r, a in lib.roles.items()},
        index_s=indexed - start,
        bge_s=packed - indexed,
        model=enc.hashes,
        questions={},
    )
    with (out / (label + ".bound")).open("w") as f:
        for a in lib.atoms:
            print(json.dumps(a), file=f)
    for q in questions:
        t = perf_counter()
        dense = (
            vectors
            @ enc.encode(
                ["Represent this sentence for searching relevant passages: " + q]
            )[0]
        )
        arms = lib.select(q, dense, replay_dec13=True)
        record = dict(selection_s=perf_counter() - t, arms={})
        for arm, paths in arms.items():
            pk = packet(lib, paths[0] if paths else {})
            if later and pk["sources"]:
                pk["proxy"] = proxy(lib, later, q, pk["sources"])
            record["arms"][arm] = dict(paths=paths, packet=pk)
        stats["questions"][q] = record
    (out / (label + ".revised")).write_text(json.dumps(stats, indent=2))


if __name__ == "__main__":
    csf, self_path, model, tok, folder = sys.argv[1:]
    out = Path(folder)
    out.mkdir(exist_ok=True, parents=True)
    enc = Encoder(model, tok)
    trial(list(unique(json.load(open(self_path)), legacy=True)), [SELF], enc, out, "self")
    old, later = historical(csf)
    trial(old, QUESTIONS, enc, out, "history", later)
