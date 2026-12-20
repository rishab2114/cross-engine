"""Sidecar for frozen Phase 2B occurrence records. All model outputs are hypotheses."""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path


def digest(t):
    return hashlib.sha256(t.encode()).hexdigest()


def save(p, obj):
    with p.open("x") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, sort_keys=True)


def load(path):
    return json.loads(path.read_text())


def span(a):
    return [a["start"], a["end"]]


def verify(r, raw):
    if r["version"] != digest(raw):
        raise ValueError("version")
    l, h = span(r["parent"])
    for a in [
        r["parent"],
        r["predicate"],
        r["subject"],
        r["complement"],
        r["preposition"],
        *r["condition_cues"],
    ]:
        if a is None:
            continue
        s, t = span(a)
        if not 0 <= l <= s < t <= h <= len(raw) or raw[s:t] != a["text"]:
            raise ValueError("source mismatch")


def read_data(records, design):
    docs = {p["id"]: p for q in load(design)["questions"] for p in q["papers"]}
    rows = load(records)
    if len(set(r["uid"] for r in rows)) != len(rows):
        raise ValueError("duplicate")
    for r in rows:
        verify(r, docs[r["work"]]["abstract"])
    return rows, docs


ASSOC = {"associate": "with", "correlate": "with", "relate": "to", "link": "to"}
ACTION = {
    "raise",
    "reduce",
    "increase",
    "decrease",
    "lower",
    "affect",
    "improve",
    "influence",
    "cause",
    "drive",
    "enable",
    "determine",
    "contribute",
    "lead",
    "result",
    "favour",
    "favor",
    "promote",
    "limit",
    "facilitate",
    "prevent",
    "depend",
}
USE = {
    "use",
    "utilize",
    "employ",
    "apply",
    "incorporate",
    "require",
    "need",
    "base",
    "analyze",
    "analyse",
}
REPORT = {
    "show",
    "suggest",
    "report",
    "indicate",
    "find",
    "reveal",
    "conclude",
    "demonstrate",
    "argue",
    "present",
    "summarize",
}
AIM = {
    "examine",
    "investigate",
    "explore",
    "aim",
    "focus",
    "review",
    "discuss",
    "assess",
    "address",
}
PRON = re.compile(
    r"^(?:it|they|their|its|those|these|this|that|who|which|what|one|each|there|we|us|i|he|she|both|them|ourselves)$",
    re.I,
)
GENERIC = re.compile(
    r"^(?:effect|influence|impact|association|correlation|relationship|evidence|study|result|paper|analysis|factor|issue|finding|research|author|aspect|role|approach|article|possibility|information|purpose|part|thing|way|difference|improvement|means|field|reason|cause|data|variable|method|conclusion|comparison|sample|model|amount|size|type|provision)s?$",
    re.I,
)
OPERAND = re.compile(
    r"\b(?:data|dataset|samples?|survey\w*|model\w*|algorithm\w*|simulat\w*|matri\w*|statistic\w*|table\w*|design|regression|measure\w*|indices|estimat\w*|observations?|variables?|filter|indicator\w*|method\w*|technique\w*|framework|index|procedure)\b",
    re.I,
)
NOMINAL = re.compile(
    r"\b(?:model|algorithm|framework|regression|method|procedure|system|estimator)s?\b",
    re.I,
)
QUANTITY = re.compile(
    r"\b(?:costs?|rates?|growth|odds|probabilit\w*|change\w*|variance|trade-offs?|volume|demand|effects?|score\w*|prices?|value\w*|ridership|impacts?|amounts?|level\w*|risk|time|distances?|income|index|revenue|parameters?)\b",
    re.I,
)


def extend(r, a):
    """Restore contiguous nominal qualifiers. Never reach across the predicate."""
    parent = r["parent"]
    end = a["end"]
    limit = min(
        [parent["end"]]
        + [
            r[k]["start"]
            for k in ("predicate", "subject", "complement")
            if r[k]["start"] >= end
        ]
    )
    rest = parent["text"][end - parent["start"] : limit - parent["start"]]
    m = re.match(r"\s+of\s+[^,;:.?!]+", rest, re.I)
    if not m:
        return a
    suffix = re.split(
        r"\s+(?:and|but|which|where|that|when|by|during|for|using|was|is|are|were|has|have|may|can|will|would|should|to|through|depending|among|with|in)\b",
        m[0],
        flags=re.I,
    )[0].rstrip()
    if not 2 <= len(suffix.split()) <= 8:
        return a
    return dict(start=a["start"], end=end + len(suffix), text=a["text"] + suffix)


def infer(r):
    s, o = (extend(r, r[k]) for k in ("subject", "complement"))
    x = s["text"]
    v, p = r["lemma"], (r["preposition"] or {}).get("text", "").lower()
    passive = r["passive"]
    sentence = r["parent"]["text"]
    flags = [
        k
        for k in (
            "modal_cues",
            "negation_cues",
            "attribution_review",
            "condition_cues",
            "unresolved_reference",
        )
        if r[k]
    ]
    if (
        re.search(
            r"\b(?:aims?|explor\w*|investigat\w*|examin\w*|objective|seek\w*|whether|hypothes\w*)\b",
            sentence,
            re.I,
        )
        or "?" in sentence
    ):
        flags.append("possible_question")
    if re.search(
        r"\b(?:increase[ds]?|decrease[ds]?|higher|lower|positive\w*|negative\w*|more|less)\b",
        sentence,
        re.I,
    ):
        flags.append("inspect_direction")

    def output(kind, reason, *ends):
        if any(PRON.fullmatch(a["text"]) or GENERIC.fullmatch(a["text"]) for a in ends):
            return output("unknown", "generic_or_reference")
        if any(
            len(a["text"].split()) > 14
            or re.match(r"^(?:that|whether|how|if)\b", a["text"], re.I)
            for a in ends
        ):
            return output("unknown", "clausal_argument")
        if (
            len(ends) == 2
            and ends[0]["end"] > ends[1]["start"]
            and ends[1]["end"] > ends[0]["start"]
        ):
            return output("unknown", "overlap")
        return dict(
            kind=kind, reason=reason, spans=[span(a) for a in ends], flags=flags
        )

    # Syntactic association is symmetric. It never becomes an output-to-input edge.
    if v in ASSOC and p == ASSOC[v]:
        return output("association", "association_cue", s, o)
    if v == "predict" and not NOMINAL.search(x) and not passive:
        return output("association", "predictor_not_model", s, o)
    if v in ACTION:
        if x.lower().startswith(("comparison of", "analysis of", "results of")):
            return output("unknown", "reporting_clause")
        if passive and p != "by":
            return output("unknown", "missing_agent")
        if v in ("lead", "contribute") and p != "to":
            return output("unknown", "wrong_preposition")
        if v == "result" and p not in ("in", "from"):
            return output("unknown", "unspecified_direction")
        if v == "depend" and p != "on":
            return output("unknown", "unspecified_direction")
        if "possible_question" in flags:
            return output("unknown", "objective_or_uncertain_scope")
        if passive or v == "depend" or (v == "result" and p == "from"):
            return output("influence", "reverse_syntax", o, s)
        return output("influence", "forward_syntax", s, o)
    if v in USE:
        a = s if passive and v != "base" else o
        if v == "base" and p != "on":
            return output("unknown", "wrong_preposition")
        if not OPERAND.search(a["text"]):
            return output("unknown", "no_specific_operand")
        return output("input", "method_or_resource", a)
    if v in (
        "estimate",
        "measure",
        "calculate",
        "predict",
        "compute",
        "derive",
        "quantify",
        "generate",
        "produce",
    ):
        a = s if passive else o
        if QUANTITY.search(a["text"]):
            return output("output", "quantified_operand", a)
        return output("unknown", "no_specific_measure")
    if (
        v in REPORT | {"determine", "observe", "be"}
        and "possible_question" not in flags
    ):
        # Only explicit single coordinated pairs. Preserve the original assertion polarity separately.
        pairs = list(
            re.finditer(
                r"\b(?:relationship|correlation|association)\s+between\s+([^.,;:]+?)\s+and\s+([^.,;:]+)",
                sentence,
                re.I,
            )
        )
        if (
            len(pairs) == 1
            and pairs[0].start() >= r["predicate"]["end"] - r["parent"]["start"]
        ):
            m = pairs[0]
            right = re.split(
                r"\s+(?:among|during|in|within|across|for|after|before|while|which|when|using)\b",
                m[2],
                flags=re.I,
            )[0].rstrip()
            if not re.search(r"\band\b", right, re.I) and right:

                def part(i, text):
                    start = r["parent"]["start"] + m.start(i)
                    return dict(start=start, end=start + len(text), text=text)

                return output(
                    "association", "explicit_pair", part(1, m[1]), part(2, right)
                )
    if v in REPORT:
        return output("unknown", "reporting_clause")
    if v in AIM:
        return output("unknown", "research_aim")
    return output("unknown", "no_rule")


def code(uid):
    return digest("review-v1/" + uid)


def run(records, design, out):
    rows, docs = read_data(records, design)
    out.mkdir(exist_ok=False)
    cards = []
    predictions = {}
    changes = Counter()
    oldrole = Counter()
    reasons = Counter()
    for r in rows:
        uid = r["uid"]
        key = code(uid)
        a = infer(r)
        for l, h in a["spans"]:
            if not r["parent"]["start"] <= l < h <= r["parent"]["end"]:
                raise ValueError("endpoint outside parent")
        predictions[uid] = a
        if r["proposed_role"] == "unknown":
            changes[a["kind"]] += 1
            if a["kind"] == "unknown":
                reasons[a["reason"]] += 1
        else:
            oldrole[r["proposed_role"] + "->" + a["kind"]] += 1
        doc = docs[r["work"]]
        cards.append(
            dict(
                code=key,
                title=doc["title"],
                abstract=doc["abstract"],
                focus=span(r["predicate"]),
                kind=None,
                spans=None,
                negated=None,
                uncertain=None,
                attribution=None,
                notes="",
            )
        )
    save(out / "predictions.json", predictions)
    save(out / "review.json", sorted(cards, key=lambda r: r["code"]))
    summary = dict(
        total=len(rows),
        works=len(docs),
        on_original_unknown=changes,
        remaining=reasons,
        previous_hints=oldrole,
        current=Counter(a["kind"] for a in predictions.values()),
        digest=digest((out / "predictions.json").read_text()),
    )
    save(out / "counts.json", summary)
    print(summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
