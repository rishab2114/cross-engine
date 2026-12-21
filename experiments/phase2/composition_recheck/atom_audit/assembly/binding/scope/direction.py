"""Conservative direction audit on supplied source spans. Never infer a causal effect from correlation."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Assertion:
    source: str
    target: str
    relation: str
    sign: int
    negated: bool
    tentative: bool
    conditions: tuple


def clean(s):
    return re.sub(r"^(?:a|an|the) ", "", " ".join(s.casefold().split()))


def judge(a, b):
    if a is None or b is None:
        return "unresolved"
    if a.relation != b.relation:
        return "different_relation"
    if (a.source, a.target) != (b.source, b.target):
        if (a.source, a.target) != (b.target, b.source):
            return "different_arguments"
        if a.relation != "association":
            return "reversed"
    if a.conditions != b.conditions:
        return "different_scope"
    if a.tentative != b.tentative:
        return "modality_mismatch"
    if a.sign != b.sign:
        if not a.sign or not b.sign or a.negated or b.negated:
            return "unresolved"
        return "opposed_direction"
    if a.negated != b.negated:
        return "negation_conflict"
    return "aligned"


def assertion(row, first, predicate, second, conditions=()):
    # Endpoints are token boundaries, not trusted role assignments.
    if any(
        not 0 <= l < h <= len(row) for l, h in [first, predicate, second, *conditions]
    ):
        raise ValueError("span")
    words = [r[0].casefold() for r in row]

    def text(s):
        return clean(" ".join(words[s[0] : s[1]]))

    def indices(s):
        return range(*s)

    if set(indices(first)) & set(indices(second)) or text(first) == text(second):
        return None
    i = next(
        (j for j in indices(predicate) if row[j][1].startswith("VB")), predicate[0]
    )
    verb = words[i]
    children = [j for j, w in enumerate(row) if w[3] == i and i != j]
    cues = {
        words[j] for j in children if row[j][2] in {"aux", "auxpass", "advmod", "neg"}
    }
    neg = bool(cues & {"not", "never", "n't"})
    modal = bool(
        cues & {"may", "might", "could", "would", "can", "possibly", "potentially"}
    )
    symmetric = bool(
        re.fullmatch(r"associat(?:e[ds]?|ing)|correlat(?:e[ds]?|ing)|related", verb)
    )
    sign = 0
    if (
        re.fullmatch(r"(?:increas|rais|improv|promot|enhanc|boost)e?[ds]?", verb)
        or "positively" in cues
    ):
        sign = 1
    elif (
        re.fullmatch(r"(?:decreas|reduc|lower|depress|inhibit|diminish)e?[ds]?", verb)
        or "negatively" in cues
    ):
        sign = -1
    if symmetric:
        relation = "association"
    elif verb.startswith("predict"):
        relation = "prediction"
    elif sign or re.fullmatch(r"(?:affect|influenc|caus|driv)e?[ds]?", verb):
        relation = "effect"
    else:
        return None
    passive = any(row[j][2] in {"auxpass", "nsubjpass"} for j in children)
    subj = []
    obj = []
    for s in [first, second]:
        for j in indices(s):
            dep, head = row[j][2:4]
            if head == i and dep in ("nsubj", "nsubjpass"):
                subj.append(s)
            if head == i and dep in ("dobj", "obj"):
                obj.append(s)
            if (
                dep == "pobj"
                and row[head][3] == i
                and (
                    (symmetric and words[head] in ("to", "with"))
                    or (passive and words[head] == "by")
                )
            ):
                obj.append(s)
    left, right = sorted((first, second))
    # A narrow surface fallback for a supplied predicate when noun/verb ambiguity breaks the parse.
    if left[1] <= i < right[0]:
        aux = words[left[1] : i]
        post = words[i + 1 : right[0]]
        simple = set(aux) <= {
            "is",
            "was",
            "are",
            "were",
            "has",
            "have",
            "been",
            "did",
            "do",
            "does",
            "can",
            "could",
            "may",
            "might",
            "would",
            "not",
            "never",
            "positively",
            "negatively",
            "significantly",
        }
        if simple:
            neg = neg or bool(set(aux) & {"not", "never"})
            modal = modal or bool(set(aux) & {"might", "can", "may", "could", "would"})
            if (
                not symmetric
                and post == ["by"]
                and set(aux) & {"is", "was", "are", "were", "been"}
            ):
                subj = [left]
                obj = [right]
                passive = True
            elif (
                not symmetric
                and not post
                and not set(aux) & {"is", "was", "are", "were", "been"}
            ):
                subj = [left]
                obj = [right]
                passive = False
    if len(subj) != 1 or len(obj) != 1 or subj[0] == obj[0]:
        return None
    u, v = text(subj[0]), text(obj[0])
    if passive and not symmetric:
        u, v = v, u
    if symmetric:
        u, v = sorted((u, v))
    return Assertion(
        u, v, relation, sign, neg, modal, tuple(sorted(text(q) for q in conditions))
    )
