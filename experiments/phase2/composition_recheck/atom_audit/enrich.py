"""Add anchored predicate interpretations beside the original Phase 2B records."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from structures import hints

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atom_refs import digest, inventory, read

sys.path.pop(0)

CUES = {
    "method": r"\b(?:model|analys[ie]s|regression|framework|estimators?|approach|survey|methods?|algorithm|data|technique|using|used|measured)\b",
    "purpose": r"\b(?:investigat\w*|examine\w*|aim\w*|objective|purpose|explore\w*|goal|seek\w*)\b",
    "finding": r"\b(?:results?|findings?|indicat\w*|show\w*|found|find|evidence|reveals?|observed|suggest\w*|demonstrate\w*|estimated)\b",
    "mechanism": r"\b(?:caus\w*|led to|leads? to|rais\w*|reduc\w*|increase\w*|decrease\w*|driv\w*|influenc\w*|impact\w*|effect\w*|via|due to|because|affect\w*)\b",
    "limitation": r"\b(?:lack\w*|unclear|cannot|limitation\w*|remain\w*|unknown|difficult\w*|barriers?)\b",
    "condition": r"\b(?:assum\w*|when|under|provided|depending|conditional|during|if|given|among|between|within)\b",
}
HEDGE = r"\b(?:may|might|would|could|should|can|suggest\w*|hypothesi\w*|potential\w*|possibly|likely|appears?|argue\w*|propos\w*)\b"
NEG = r"\b(?:no|never|without|not|neither|nor|lack\w*|cannot)\b"
ANAPHORA = r"^(?:it|its|they|their|this|these|those|which|that|we|he|she|such)\b"
VER = "dep-en-v1"


def papers():
    return {p["id"]: p for q in read("design")["questions"] for p in q["papers"]}


def matches(s, rx):
    return [m.group() for m in re.finditer(rx, s, re.I)]


def identity(*xs):
    return digest(json.dumps(xs, ensure_ascii=False))


def anchor(doc, a, b):
    if not 0 <= a < b <= len(doc):
        raise ValueError("offset")
    return dict(start=a, end=b, text=doc[a:b])


def node(doc, tok):
    return anchor(doc, tok.idx, tok.idx + len(tok))


def phrase(doc, tok):
    # Restrict the argument to its nominal core. Keep full scope in the parent.
    tokens = [tok] + [
        t for t in tok.lefts if t.dep_ in ("compound", "amod", "nummod", "poss", "neg")
    ]
    return anchor(doc, min(t.idx for t in tokens), tok.idx + len(tok))


def audit_old(records, docs):
    out = []
    for a in records:
        s = docs[a["work"]]["abstract"]
        l, r = a["start"], a["end"]
        if s[l:r] != a["span"] or digest(s) != a["version"]:
            raise ValueError("old record drift")
        left, right = s[:l].rstrip(), s[r:].lstrip()
        text = a["span"]
        flags = []
        if left and left[-1] not in ".?!":
            flags.append("open_left")
        if text[-1] not in ".?!" and right and right[0] not in ".?!":
            flags.append("open_right")
        if right.startswith(("’s", "'s")):
            flags.append("split_possessive")
        if re.match(ANAPHORA, text, re.I):
            flags.append("possible_reference")
        if matches(text, HEDGE) and not matches(a["label"], HEDGE):
            flags.append("hedge_not_in_label")
        if matches(text, NEG) and not matches(a["label"], NEG):
            flags.append("negation_not_in_label")
        roles = [k for k, rx in CUES.items() if matches(text, rx)]
        out.append(
            dict(
                uid=a["uid"],
                work=a["work"],
                type=a["type"],
                flags=flags,
                other_cues=[k for k in roles if k != a["type"]],
            )
        )
    return out


def propositions(doc, source, legacy, model):
    raw = source["abstract"]
    if raw != doc.text:
        raise ValueError("parser changed text")
    version = digest(raw)
    sents = list(doc.sents)
    for n, sent in enumerate(sents):
        text = sent.text
        if not text.strip():
            continue
        parent = anchor(raw, sent.start_char, sent.end_char)
        # No inherited subjects or inferred antecedents in this version.
        for v in sent:
            if v.pos_ not in ("VERB", "AUX") or v.dep_ not in (
                "ROOT",
                "ccomp",
                "advcl",
                "relcl",
                "conj",
                "acl",
            ):
                continue
            subj = next(
                (t for t in v.children if t.dep_ in ("nsubj", "nsubjpass")), None
            )
            if subj is None or subj.pos_ not in ("NOUN", "PROPN", "PRON"):
                continue
            obj = next(
                (
                    t
                    for t in v.children
                    if t.dep_
                    in ("dobj", "attr", "acomp", "oprd", "dative", "ccomp", "xcomp")
                ),
                None,
            )
            prep = None
            if obj is None:
                for p in v.children:
                    if p.i < v.i or p.dep_ not in ("prep", "agent"):
                        continue
                    obj = next((c for c in p.children if c.dep_ == "pobj"), None)
                    if obj is not None:
                        prep = node(raw, p)
                        break
            if obj is None:
                continue
            subject = phrase(raw, subj)
            complement = (
                phrase(raw, obj)
                if obj.pos_ not in ("VERB", "AUX")
                else anchor(
                    raw, obj.left_edge.idx, obj.right_edge.idx + len(obj.right_edge)
                )
            )
            pred = node(raw, v)
            evidence = [subject, pred, complement]
            if any(
                not (parent["start"] <= e["start"] < e["end"] <= parent["end"])
                for e in evidence
            ):
                continue
            facets = [k for k, rx in CUES.items() if matches(text, rx)] or ["context"]
            uncertainty = matches(text, HEDGE)
            negation = matches(text, NEG)
            scope = [
                anchor(raw, sent.start_char + m.start(), sent.start_char + m.end())
                for m in re.finditer(CUES["condition"] + r"[^.;,]{1,100}", text, re.I)
            ]
            uid = identity(
                VER, model, source["id"], version, subject, pred, prep, complement
            )
            overlap = [
                a["uid"]
                for a in legacy
                if a["start"] <= v.idx and v.idx + len(v) <= a["end"]
            ]
            record = dict(
                uid=uid,
                work=source["id"],
                version=version,
                location="abstract",
                parent=parent,
                previous=sents[n - 1].start_char if n else None,
                following=sents[n + 1].end_char if n + 1 < len(sents) else None,
                subject=subject,
                predicate=pred,
                preposition=prep,
                complement=complement,
                lemma=v.lemma_,
                passive=subj.dep_ == "nsubjpass",
                facets=facets,
                unresolved_reference=bool(re.match(ANAPHORA, subject["text"], re.I)),
                modal_cues=uncertainty,
                negation_cues=negation,
                condition_cues=scope,
                legacy_overlap=overlap,
                interpretation="unverified syntax",
                model=model,
            )
            role, operand = hints(record)
            record.update(
                proposed_role=role,
                argument=operand,
                attribution_review=bool(
                    re.search(
                        r"\b(?:they argue|previous|prior|earlier|et al|studies|according to|literature)\b",
                        text,
                        re.I,
                    )
                ),
                generic_subject=subj.lemma_.lower()
                in {
                    "study",
                    "paper",
                    "result",
                    "finding",
                    "article",
                    "research",
                    "analysis",
                    "author",
                },
                self_contained=False,
            )
            yield record


def run(out):
    import spacy

    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    model = f"spacy-{spacy.__version__}/en_core_web_sm-{nlp.meta['version']}"
    docs = papers()
    old = list(inventory().values())
    audit = audit_old(old, docs)
    items = {}
    for doc, source in zip(
        nlp.pipe([p["abstract"] for p in docs.values()]), docs.values(), strict=True
    ):
        for r in propositions(
            doc, source, [a for a in old if a["work"] == source["id"]], model
        ):
            if r["uid"] in items:
                raise ValueError("duplicate")
            items[r["uid"]] = r
    rows = sorted(items.values(), key=lambda r: r["uid"])
    new = [r for r in rows if not r["legacy_overlap"]]
    report = dict(
        works=len(docs),
        model=model,
        old=len(old),
        old_types=Counter(a["type"] for a in old),
        flags=Counter(k for a in audit for k in a["flags"]),
        additional_cues=sum(bool(a["other_cues"]) for a in audit),
        predicates=len(rows),
        candidate_roles=Counter(r["proposed_role"] for r in rows),
        parents=len({(r["work"], r["parent"]["start"]) for r in rows}),
        with_predicates=len({a["work"] for a in rows}),
        outside_old=len(new),
        works_outside_old=len({a["work"] for a in new}),
        unparsed=sorted(set(docs) - {a["work"] for a in rows}),
        facets=Counter(k for r in rows for k in r["facets"]),
        contextual_flags={
            k: sum(bool(r[k]) for r in rows)
            for k in (
                "unresolved_reference",
                "passive",
                "modal_cues",
                "negation_cues",
                "condition_cues",
            )
        },
    )
    out.mkdir(exist_ok=False)
    for file, data in [("audit", audit), ("propositions", rows), ("inventory", report)]:
        (out / (file + ".json")).write_text(json.dumps(data, indent=2))
    print(report)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
