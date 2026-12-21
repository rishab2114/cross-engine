"""Controlled language probes. Entity boundaries supplied separately from the full extraction test."""

import re
import sys
from collections import Counter
from pathlib import Path

from assembly import save

from direction import assertion, judge
from scope_links import attach

DOMAINS = {
    "transport": ("congestion", "delays", "emissions", "rush hour", "weekends"),
    "economics": ("inflation", "prices", "costs", "recessions", "recoveries"),
    "physics": ("heating", "pressure", "volume", "compression", "expansion"),
    "computing": ("contention", "latency", "timeouts", "training", "inference"),
    "ecology": ("rainfall", "runoff", "erosion", "storms", "droughts"),
    "materials": ("loading", "strain", "deformation", "cooling", "annealing"),
}


def locate(words, phrase):
    tokens = phrase.split()
    starts = [i for i in range(len(words)) if words[i : i + len(tokens)] == tokens]
    if len(starts) != 1:
        raise ValueError(phrase)
    i = starts[0]
    return (i, i + len(tokens))


def challenge(path):
    import spacy

    nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])
    results = []
    counts = Counter()
    scope = []
    for domain, (a, b, c, s, t) in DOMAINS.items():

        def parse(text, verb, condition):
            doc = nlp(text)
            row = [(w.text, w.tag_, w.dep_, w.head.i, w.shape_) for w in doc]
            w = [x.text.lower() for x in doc]
            return assertion(
                row, locate(w, a), locate(w, verb), locate(w, b), [locate(w, condition)]
            )

        premise = parse(f"During {s}, {a} increases {b}.", "increases", s)
        for wanted, sentence, verb, cond in [
            ("aligned", f"During {s}, {b} is increased by {a}.", "increased", s),
            ("reversed", f"During {s}, {b} increases {a}.", "increases", s),
            (
                "negation_conflict",
                f"During {s}, {a} does not increase {b}.",
                "increase",
                s,
            ),
            ("opposed_direction", f"During {s}, {a} decreases {b}.", "decreases", s),
            ("different_scope", f"During {t}, {a} increases {b}.", "increases", t),
            ("modality_mismatch", f"During {s}, {a} may increase {b}.", "increase", s),
            ("different_relation", f"During {s}, {a} predicts {b}.", "predicts", s),
        ]:
            got = judge(premise, parse(sentence, verb, cond))
            results.append(dict(domain=domain, wanted=wanted, got=got))
            counts[wanted] += int(wanted == got)
        for form, text in [
            ("shared", f"during {s}, {a} increases {b} and raises {c}."),
            (
                "contrast",
                f"during {s}, {a} increases {b} but during {t} it raises {c}.",
            ),
            ("separate", f"during {s}, {a} increases {b}. it raises {c}."),
        ]:
            words = re.findall(r"\w+|[^\w\s]", text)
            p, r = [("association", *locate(words, v)) for v in ("increases", "raises")]
            q = ("qualifier", *locate(words, "during " + s))
            items = [p, r, q]
            edges = {(p, q, "modifier")}
            if form == "contrast":
                alt = ("qualifier", *locate(words, "during " + t))
                items.append(alt)
                edges.add((r, alt, "modifier"))
            truth = edges | ({(r, q, "modifier")} if form == "shared" else set())
            scope.append(
                dict(
                    domain=domain,
                    form=form,
                    **{
                        k: attach(words, items, edges, k) == truth
                        for k in ("base", "scoped", "broadcast")
                    },
                )
            )
    save(path, dict(cases=results, correct=counts, scope=scope))


if __name__ == "__main__":
    challenge(Path(sys.argv[1]))
