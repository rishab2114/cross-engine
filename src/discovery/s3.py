"""S3: descriptive lexical quote-strength sensitivity (Amendment 9, 15 Dec 2026; owner-approved before labelling).

S3 = S2 AND the J1 quote has >= 6 content tokens AND contains every content token of BOTH concept names.
Reported beside S1/S2; never binding, never replaces them, never changes which work is queued.

Tokens: lower-case [a-z0-9]+, minus STOP (the stopword list of experiments/phase2/prediction_checks/checks.py,
copied verbatim so the registered pipeline does not import experiment code), then light stemming: strip a trailing
"ing", "es", "ed" or "s" when at least 4 characters remain, then a final "e" when at least 5 remain. A concept whose name is all stopwords keeps its raw tokens.
Negation audit: a quote is flagged when a negation cue occurs within 5 raw tokens of any concept token.
"""
from __future__ import annotations

import re

STOP = set("the a an of and or to in for with on by will be is are that this using use from as at its it "
           "their be been than into over under between more less".split())
NEG = re.compile(r"^(not|no|without|neither|nor|never|cannot|fail\w*|lack\w*)$")
MIN_CONTENT = 6
NEG_WINDOW = 5


def _stem(t: str) -> str:
    for suf in ("ing", "es", "ed", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            t = t[: -len(suf)]
            break
    return t[:-1] if t.endswith("e") and len(t) >= 5 else t  # influence/influences -> influenc


def raw_tokens(s: str | None) -> list[str]:
    return re.findall(r"[a-z0-9]+", (s or "").lower())


def content_tokens(s: str | None) -> list[str]:
    return [_stem(t) for t in raw_tokens(s) if t not in STOP]


def concept_tokens(name: str | None) -> set[str]:
    c = set(content_tokens(name))
    return c or {_stem(t) for t in raw_tokens(name)}


def quote_strong(quote: str | None, a: str, b: str) -> bool:
    q = content_tokens(quote)
    qs = set(q)
    ta, tb = concept_tokens(a), concept_tokens(b)
    return len(q) >= MIN_CONTENT and bool(ta) and bool(tb) and ta <= qs and tb <= qs


def negation_flag(quote: str | None, a: str, b: str) -> bool:
    raw = raw_tokens(quote)
    stems = [_stem(t) for t in raw]
    targets = concept_tokens(a) | concept_tokens(b)
    pos = [i for i, t in enumerate(stems) if t in targets]
    neg = [i for i, t in enumerate(raw) if NEG.match(t)]
    return any(abs(i - j) <= NEG_WINDOW for i in pos for j in neg)
