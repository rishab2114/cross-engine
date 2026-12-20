"""Evidence sidecars. Diagnostic categories are hypotheses, never exclusions."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from interfaces import digest, infer, load, read_data, span

from assembly import save, sha
from qualify import extract, fit, links
from roles import predict, train_roles, triples


def triage(r, p):
    text = r["parent"]["text"].lower()
    flags = []
    if r["proposed_role"] == "unknown" and p["kind"] != "unknown":
        flags.append("possible_missed_relation")
    if r["unresolved_reference"] or p["reason"] in (
        "missing_agent",
        "generic_or_reference",
    ):
        flags.append("needs_context")
    if p["reason"] == "research_aim" or re.search(
        r"\b(aims?|objectives?|purpose|we investigate|this paper examines)\b", text
    ):
        flags.append("objective")
    if re.search(
        r"\b(previous|prior|literature|earlier|other studies|et al\b|systematic review)\b",
        text,
    ):
        flags.append("literature_summary")
    if re.search(
        r"\b(speculat\w*|hypothes\w*|conjectur\w*|might|could|possibly)\b", text
    ):
        flags.append("speculation_check_support")
    if p["kind"] == "unknown" and not flags:
        flags.append(
            "no_actionable_mechanism_candidate"
            if r["generic_subject"] or p["reason"] == "reporting_clause"
            else "unfamiliar_structure_candidate"
        )
    return flags or ["previous_hint"]


def roles(r):
    # Syntactic proxy, not a learned PropBank SRL system.
    s, o = span(r["subject"]), span(r["complement"])
    prep = (r["preposition"] or {}).get("text", "").lower()
    if r["passive"]:
        return dict(
            patient=s,
            agent=o if prep == "by" else None,
            oblique=o if prep != "by" else None,
        )
    return dict(subject=s, object=o if not prep else None, oblique=o if prep else None)


def claims(model, weights, text, offset=0):
    toks = list(re.finditer(r"\w+(?:[-']\w+)*|[^\w\s]", text))
    raw = extract(model, [t[0] for t in toks])

    def ref(e):
        t, i, j = e
        return [t, offset + toks[i].start(), offset + toks[j - 1].end()]

    arguments = predict([t[0] for t in toks], raw, weights)
    return dict(
        arguments=[[ref(a), ref(b), r] for a, b, r in sorted(arguments)],
        open_triples=[list(map(ref, x)) for x in sorted(triples(arguments))],
        spans=list(map(ref, raw)),
        modifiers=[[ref(a), ref(b)] for a, b in links(raw)],
    )


def bridge(atoms):
    # Exact shared argument is a join key only. No semantic equivalence is asserted.
    by_input = defaultdict(list)
    for r in atoms:
        by_input[r["subject"]["text"].casefold()].append(r)
    for r in atoms:
        obj = r["complement"]["text"].casefold()
        if len(obj) < 5 or r["unresolved_reference"] or r["passive"]:
            continue
        for s in by_input[obj]:
            if (
                s["uid"] == r["uid"]
                or s["unresolved_reference"]
                or s["generic_subject"]
                or s["passive"]
            ):
                continue
            yield dict(
                source=r["uid"],
                target=s["uid"],
                cross_work=r["work"] != s["work"],
                join=[span(r["complement"]), span(s["subject"])],
                status="lexical bridge only",
            )


def run(base, design, train, out):
    rows, docs = read_data(base / "build/propositions.json", design)
    vocab = load(base / "vocabulary.json")
    group = {k: g["id"] for g in vocab["groups"] for k in g["members"]}
    if not set(group) <= {r["uid"] for r in rows}:
        raise ValueError("foreign cluster")
    model = fit(load(train))
    weights = train_roles(load(train))
    out.mkdir()
    counts = Counter()
    first = Counter()
    packets = []
    cache = {}
    with (out / "atoms.jsonl").open("x") as f:
        for r in rows:
            p = infer(r)
            tags = triage(r, p)
            parent = r["parent"]
            key = (r["work"], parent["start"], parent["end"])
            if key not in cache:
                cache[key] = claims(model, weights, parent["text"], parent["start"])
            record = dict(
                uid=r["uid"],
                work=r["work"],
                version=r["version"],
                parent=span(parent),
                cluster=group.get(r["uid"]),
                triple=[span(r[k]) for k in ("subject", "predicate", "complement")],
                preposition=span(r["preposition"]) if r["preposition"] else None,
                role_proxy=roles(r),
                interface=p,
                triage=tags,
                modality=r["modal_cues"],
                negation=r["negation_cues"],
                conditions=list(map(span, r["condition_cues"])),
                attribution_review=r["attribution_review"],
                sentence_claims=cache[key],
            )
            print(json.dumps(record, sort_keys=True), file=f)
            if r["proposed_role"] == "unknown":
                counts.update(tags)
                first[tags[0]] += 1
                packets.append(
                    dict(
                        code=digest("triage/" + r["uid"]),
                        abstract=docs[r["work"]]["abstract"],
                        focus=span(r["predicate"]),
                        categories=None,
                        supporting_spans=None,
                        notes="",
                    )
                )
    save(out / "blind.json", sorted(packets, key=lambda x: x["code"]))
    candidates = list(bridge(rows))
    save(out / "bridges.json", candidates)
    save(
        out / "inventory.json",
        dict(
            works=len(docs),
            atoms=len(rows),
            training=sha(train),
            source=sha(base / "build/propositions.json"),
            vocabulary=sha(base / "vocabulary.json"),
            clustered=len(group),
            parents=len(cache),
            open_triples=sum(len(c["open_triples"]) for c in cache.values()),
            old_unknown=len(packets),
            overlap=counts,
            primary=first,
            bridges=len(candidates),
            cross_work=sum(x["cross_work"] for x in candidates),
            hashes={
                k: sha(out / k) for k in ["atoms.jsonl", "bridges.json", "blind.json"]
            },
        ),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
