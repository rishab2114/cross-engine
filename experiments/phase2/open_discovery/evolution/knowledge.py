"""Evidence-linked processing of prose, delimited tables and JSON event records."""

import csv
import json
import re
import sys
from pathlib import Path

import spacy
from discover import Index, atom, digest


def records(path):
    version = digest(path.read_text())
    if path.suffix in (".csv", ".tsv", ".json", ".jsonl"):
        with path.open() as f:
            if path.suffix == ".json":
                rows = json.load(f)
            elif path.suffix == ".jsonl":
                rows = (json.loads(x) for x in f if x.strip())
            else:
                rows = csv.DictReader(
                    f, delimiter="\t" if path.suffix == ".tsv" else ","
                )
            for i, r in enumerate(rows):
                if isinstance(r, str):
                    r = {"text": r}
                if not isinstance(r, dict):
                    raise ValueError("expected records")
                text = r.get("text") or json.dumps(r, sort_keys=True)
                yield atom(
                    "record", f"{path.name}#{i}", text, version=version, fields=r
                )
    else:
        text = path.read_text()
        for m in re.finditer(r"\S[^\n]*(?:\n(?!\s*\n)[^\n]+)*", text):
            if len(m[0]) >= 25:
                yield atom(
                    "prose", f"{path.name}:{m.start()}-{m.end()}", m[0], version=version
                )


def frames(doc):
    chunks = {c.root.i: c for c in doc.noun_chunks}

    def role(t):
        x = chunks.get(t.i, doc[t.i : t.i + 1])
        return dict(text=x.text, span=[x.start_char, x.end_char], lemma=t.lemma_)

    for v in doc:
        if v.pos_ != "VERB":
            continue
        agents = []
        objects = []
        conditions = []
        for c in v.children:
            if c.dep_ == "nsubj":
                agents.append(role(c))
            if c.dep_ in ("dobj", "nsubjpass", "attr"):
                objects.append(role(c))
            if c.dep_ == "agent":
                agents.extend(role(t) for t in c.children if t.dep_ == "pobj")
            if (
                c.dep_ == "advcl"
                and any(
                    w.lower_ in ("if", "unless", "when", "while", "provided")
                    for w in c.children
                )
            ) or (
                c.dep_ == "prep"
                and c.lower_ in ("under", "during", "at", "within", "without")
            ):
                x = doc[c.left_edge.i : c.right_edge.i + 1]
                conditions.append(dict(text=x.text, span=[x.start_char, x.end_char]))
        if not (agents or objects):
            continue
        flags = [c.lower_ for c in v.children if c.dep_ == "neg" or c.tag_ == "MD"]
        yield dict(
            operation=v.lemma_,
            verb=[v.idx, v.idx + len(v)],
            agent=agents,
            affected=objects,
            condition=conditions,
            qualifiers=flags,
            shape=[len(agents), len(objects), len(conditions), bool(flags)],
            status="unverified",
        )


class Functional(Index):
    def __init__(self, atoms):
        from sklearn.feature_extraction.text import TfidfVectorizer

        super().__init__(atoms)
        for key in ("operation", "roles", "structure"):
            values = []
            for a in self.rows:
                words = []
                for f in a["frames"]:
                    if key == "operation":
                        words.append(f["operation"])
                    elif key == "roles":
                        words.extend(
                            r + "_" + v["lemma"]
                            for r in ("agent", "affected")
                            for v in f[r]
                        )
                    else:
                        words.append("frame_" + "_".join(map(str, f["shape"])))
                values.append(" ".join(words))
            if any(values):
                vec = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b")
                self.views[key] = (vec, vec.fit_transform(values))


def run(paths, out):
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    atoms = [a for path in paths for a in records(path)]
    for a, d in zip(
        atoms, nlp.pipe((a["text"] for a in atoms), batch_size=16), strict=True
    ):
        a["frames"] = list(frames(d))
        for f in a["frames"]:
            for k in ["agent", "affected", "condition"]:
                for x in f[k]:
                    assert a["text"][slice(*x["span"])] == x["text"]
    index = Functional(atoms)
    links = []
    for a in index.rows:
        if a["kind"] != "record":
            continue
        for f in a["frames"]:
            if not (f["agent"] and f["affected"]):
                continue
            matches = index.rank(f["operation"], "operation", "prose", 10)
            for i, s in matches:
                b = next(b for b in atoms if b["id"] == i)
                candidate = next(
                    (
                        g
                        for g in b["frames"]
                        if g["operation"] == f["operation"]
                        and g["shape"] == f["shape"]
                        and g["qualifiers"] == f["qualifiers"]
                    ),
                    None,
                )
                if candidate:
                    links.append(
                        dict(
                            source=a["source"],
                            target=b["source"],
                            operation=f["operation"],
                            source_verb=f["verb"],
                            target_verb=candidate["verb"],
                            status="structural analogy only",
                        )
                    )
                    break
    report = dict(views=sorted(index.views), links=links, counts={})
    for path in paths:
        subset = [
            a
            for a in atoms
            if a["source"].startswith((path.name + ":", path.name + "#"))
        ]
        fs = [f for a in subset for f in a["frames"]]
        report["counts"][path.name] = dict(
            records=len(subset),
            frames=len(fs),
            two_roles=sum(bool(f["agent"] and f["affected"]) for f in fs),
            conditions=sum(bool(f["condition"]) for f in fs),
            version=subset[0]["version"] if subset else None,
        )
    with out.open("x") as f:
        json.dump(report, f, indent=2)
    with out.with_suffix(".jsonl").open("x") as f:
        for a in atoms:
            f.write(json.dumps(a) + "\n")


if __name__ == "__main__":
    run(list(map(Path, sys.argv[2:])), Path(sys.argv[1]))
