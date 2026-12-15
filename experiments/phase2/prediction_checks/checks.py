"""Mechanical checks: is a proposal a source-specific, falsifiable prediction or a template restatement?

Three tests (Claude's reply to Codex, AGENT_DISCUSSION 15 Dec, item 3):
  1. required fields  - rule-based, needs only the proposal text (runs now)
  2. source swap      - regenerate with one source replaced by a matched decoy; a prediction that
                        survives unchanged is template-driven (harness: needs a generator + sources)
  3. leave one out    - if one source alone yields the same prediction, nothing was composed (harness)

The rules are authored heuristics, checked on fixtures in test_checks.py. They flag; they never delete.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys

FIELDS = ("intervention", "assumption", "predicted change", "comparator", "metric", "failure condition")
STOP = set("the a an of and or to in for with on by will be is are that this using use from as at its it "
           "their be been than into over under between more less".split())
METRIC_TERMS = re.compile(r"\b(accuracy|f1|f-score|bleu|rouge|meteor|auc|roc|mrr|ndcg|map|precision|recall|"
                          r"error rate|wer|perplexity|correlation|pearson|spearman|kappa|latency|runtime|"
                          r"throughput|rmse|mae|hit rate|recall@\d+|exact match|em)\b", re.I)
GENERIC_METRIC = re.compile(r"\b(a set of metrics|various metrics|standard metrics|metrics|performance|"
                            r"effectiveness|quality)\b", re.I)
GENERIC_COMPARATOR = re.compile(r"\b(traditional|existing|conventional|current|standard|baseline|"
                                r"state[- ]of[- ]the[- ]art) (approach|approaches|method|methods|system|systems|model|models)?\b", re.I)
# a comparator that names something specific (a number, a capitalised/acronym name, or a model/dataset/arm term)
# is concrete even if it also says "baseline" (code review #3)
SPECIFIC = re.compile(r"\d|\b[A-Z][A-Za-z0-9]*[A-Z0-9][A-Za-z0-9]*\b|\b[A-Z][a-z]+(?:[- ][A-Z][a-z]+)+\b|"
                      r"\b(shuffled|random|ablat\w*|identical|matched|same (?:data|tokens|budget)|without)\b")
DIRECTION = re.compile(r"\b(increase|increases|decrease|decreases|improve|improves|enhance|enhances|reduce|"
                       r"reduces|raise|raises|rise|rises|fall|falls|lower|lowers|higher|outperform|outperforms|exceed|exceeds|"
                       r"drop|drops|gain|gains|grow|grows|shrink|shrinks|declines?)\b", re.I)
NUMBER = re.compile(r"\d")
SIGNED = re.compile(r"(?:^|[\s(])[+\-\u2212]\s?\d")
NEGATION = re.compile(r"\b(not|no|fail|fails|failure|without|never|cannot|does not|will not)\b", re.I)


def parse(text: str) -> dict:
    """Split '**Field:** value' markdown into lower-cased field -> value."""
    out = {}
    names = "|".join(FIELDS)
    pat = rf"(?im)^\s*\**\s*({names})\s*:\s*\**\s*(.*?)(?=^\s*\**\s*(?:{names})\s*:|\Z)"
    for m in re.finditer(pat, text, re.S):
        out[m.group(1).strip().lower()] = " ".join(m.group(2).replace("**", " ").split())
    return out


def content(s: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z\-]{2,}", s.lower()) if w not in STOP}


def jaccard(a: str, b: str) -> float:
    x, y = content(a), content(b)
    return len(x & y) / len(x | y) if x | y else 0.0  # two empty strings are not evidence of sameness (review #2)


def required_fields(text: str) -> dict:
    f = parse(text)
    get = lambda k: f.get(k, "")
    flags = {}
    flags["missing_fields"] = [k for k in FIELDS if not get(k)]
    m = get("metric")
    flags["metric_concrete"] = bool(METRIC_TERMS.search(m)) or (bool(NUMBER.search(m)) and not GENERIC_METRIC.search(m))
    pc = get("predicted change")
    # a signed number ("+2.0 BLEU", "-3 pp") states a direction too (fixed 15 Dec after the schema pilot exposed it)
    flags["direction_stated"] = bool(DIRECTION.search(pc)) or bool(SIGNED.search(pc))
    flags["magnitude_stated"] = bool(NUMBER.search(pc))
    c = get("comparator")
    flags["comparator_concrete"] = bool(c) and (not GENERIC_COMPARATOR.search(c)
                                                or bool(SPECIFIC.search(re.sub(r"\[\d+(?:[,\s]+\d+)*\]", " ", c))))
    fc = get("failure condition")
    neg_stripped = NEGATION.sub(" ", fc)
    # a falsifier with a numeric threshold is a refutation rule, not a bare negation (code review #4)
    flags["falsifier_is_negated_prediction"] = bool(fc) and not NUMBER.search(fc) and max(jaccard(neg_stripped, pc),
                                                                 jaccard(neg_stripped, get("assumption"))) >= 0.5
    flags["falsifier_has_threshold"] = bool(NUMBER.search(fc))
    flags["prediction_restates_assumption"] = bool(pc) and jaccard(pc, get("assumption")) >= 0.6
    iv = get("intervention")
    others = [get(k) for k in FIELDS if k != "intervention" and get(k)]
    flags["intervention_repeated_in_fields"] = sum(jaccard(iv, o) >= 0.5 for o in others)
    flags["passes"] = (not flags["missing_fields"] and flags["metric_concrete"] and flags["direction_stated"]
                       and flags["comparator_concrete"] and not flags["falsifier_is_negated_prediction"]
                       and not flags["prediction_restates_assumption"])
    # strict: a usable prediction also commits to a size, either in the prediction or in the refutation rule
    flags["passes_strict"] = flags["passes"] and (flags["magnitude_stated"] or flags["falsifier_has_threshold"])
    return flags


# ---------- harness for tests 2 and 3 (needs a generator and source texts; not run here) ----------
def same_prediction(p: str, q: str, threshold: float = 0.7) -> bool:
    """Survival criterion: intervention and predicted change essentially unchanged."""
    a, b = parse(p), parse(q)
    keys = ("intervention", "predicted change")
    if not all(a.get(k) and b.get(k) for k in keys):  # unparsed output never counts as "the same" (review #2)
        return False
    return all(jaccard(a.get(k, ""), b.get(k, "")) >= threshold for k in keys)


def source_swap(generate, objective: str, sources: list[str], decoys: list[str]) -> dict:
    """generate(objective, sources) -> proposal text. decoys[i] is a topic/length-matched decoy for sources[i]."""
    base = generate(objective, sources)
    survived = [same_prediction(base, generate(objective, sources[:i] + [decoys[i]] + sources[i + 1:]))
                for i in range(len(sources))]
    return {"survives_swap": survived, "template_driven": all(survived)}


def leave_one_out(generate, objective: str, sources: list[str]) -> dict:
    base = generate(objective, sources)
    single = [same_prediction(base, generate(objective, [s])) for s in sources]
    return {"single_source_reproduces": single, "restates_single_source": any(single)}


def main(path: str) -> dict:
    raw = open(path, "rb").read()
    recs = json.loads(raw)
    rows = [{"id": r["id"], "objective": r["objective"], **required_fields(r["proposal"])} for r in recs]
    n = len(rows)
    agg = {k: sum(bool(r[k]) for r in rows) for k in
           ("metric_concrete", "direction_stated", "magnitude_stated", "comparator_concrete",
            "falsifier_is_negated_prediction", "falsifier_has_threshold", "prediction_restates_assumption", "passes",
            "passes_strict")}
    agg["any_missing_field"] = sum(bool(r["missing_fields"]) for r in rows)
    agg["intervention_repeated_in_3plus_fields"] = sum(r["intervention_repeated_in_fields"] >= 3 for r in rows)
    return {"input_sha256": hashlib.sha256(raw).hexdigest(), "n": n, "counts": agg, "rows": rows}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), indent=1))
