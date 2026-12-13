"""Optional English dependency analysis. A grammatical match still needs scientific review."""

from collections import defaultdict
from functools import lru_cache
import re

VERBS = {
    "need": "need require lack".split(),
    "input": "use consume ingest incorporate".split(),
    "output": "extract generate produce compute predict estimate obtain provide return yield learn".split(),
}
ROLE = {word: role for role, words in VERBS.items() for word in words}
HEDGE = re.compile(
    r"\b(may|might|could|would|should|cannot|unable|fail\w*|struggl\w*|without|never|not|no|if|whether|potentially|aim\w*|intend\w*)\b",
    re.I,
)


@lru_cache(maxsize=1)
def parser():
    import spacy

    return spacy.load("en_core_web_sm", disable=["ner"])


def parse(doc):
    records = []

    def add(role, v, n):
        if n.pos_ not in {"NOUN", "PROPN"}:
            return
        mods = [t for t in n.lefts if t.dep_ in {"amod", "compound", "nummod"}]
        start = min([n.i] + [t.left_edge.i for t in mods])
        span = doc[start : n.i + 1]
        key = " ".join(t.lemma_.lower() if t.i == n.i else t.lower_ for t in span)
        # Without restrictive postmodifiers, "rates of X" can match "rates of Y".
        complex_object = any(t.dep_ in {"prep", "relcl"} for t in n.rights)
        reason = None
        if HEDGE.search(v.sent.text) or any(t.dep_ == "neg" for t in v.sent):
            reason = "check polarity or modality"
        elif complex_object or len(span) == 1:
            reason = "check scope or specificity"
        records.append(
            dict(
                role=role,
                verb=v.text,
                verb_offset=v.idx,
                phrase=span.text,
                offsets=[span.start_char, span.end_char],
                key=key,
                review=reason,
            )
        )

    for v in doc:
        if v.pos_ != "VERB" or v.lemma_ not in ROLE:
            continue
        role = ROLE[v.lemma_]
        for child in v.children:
            if child.dep_ in {"dobj", "nsubjpass"}:
                add(role, v, child)
            if child.dep_ == "prep" and child.lower_ == "from" and role == "output":
                for n in child.children:
                    if n.dep_ == "pobj":
                        add("input", v, n)
        if v.dep_ == "acl" and v.tag_ == "VBN" and role == "output":
            add(role, v, v.head)
    return records


def check(records):
    """One resource must satisfy both edges. Never combine unrelated provider outputs."""
    roles = ("need", "output", "input")
    if len(records) != 3:
        raise ValueError("Expected three source records")
    keys = [
        {r["key"] for r in group if r["role"] == role and not r["review"]}
        for group, role in zip(records, roles)
    ]
    common = sorted(set.intersection(*keys))
    return dict(
        status="directional candidate" if common else "unresolved",
        shared_resources=common,
        missing=[role for role, k in zip(roles, keys) if not k],
        roles=records,
    )


@lru_cache(maxsize=4096)
def analyze(text):
    return parse(parser()(text))


def annotate(row):
    if row["operator"] == "complement":
        row["direction_check"] = check([analyze(s["text"]) for s in row["sources"]])
        if not row["direction_check"]["shared_resources"]:
            row["evidence_status"] = (
                "Unresolved input/output mapping. Verify direction before interpreting the prediction."
            )
    return row


def find_chains(atoms, anchors, stats=None):
    """Enumerate matching triples around ranked need atoms. Inputs are local sentence records."""
    by_role = defaultdict(lambda: defaultdict(set))
    docs = parser().pipe((a["text"] for a in atoms), batch_size=64)
    for i, doc in enumerate(docs):
        for r in parse(doc):
            if not r["review"]:
                by_role[r["role"]][r["key"]].add(i)
    if stats is not None:
        stats["phrases"] = {role: len(keys) for role, keys in by_role.items()}
        stats["resolved_mentions"] = {
            role: sum(map(len, keys.values())) for role, keys in by_role.items()
        }
        for role in ("need", "input"):
            overlap = by_role[role].keys() & by_role["output"].keys()
            stats[role + "_output_distinct_work_keys"] = sum(
                any(
                    atoms[i]["work"] != atoms[j]["work"]
                    for i in by_role[role][key]
                    for j in by_role["output"][key]
                )
                for key in overlap
            )
    for i in anchors:
        for key, needs in by_role["need"].items():
            if i not in needs:
                continue
            for j in sorted(by_role["output"][key]):
                for k in sorted(by_role["input"][key]):
                    path = [i, j, k]
                    if len({atoms[n]["work"] for n in path}) == 3:
                        yield dict(
                            resource=key,
                            path=path,
                            sources=[atoms[n] for n in path],
                            status="directional candidate",
                        )
