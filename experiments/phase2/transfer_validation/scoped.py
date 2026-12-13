"""Post-audit repair. Keep unresolved numeric strings out of trusted comparisons."""

import re

from automatic import ACT, ASSUME, facts, hit, sections, sha256

FALLBACK = r"\b(?:mesh|grid|cutoff|filtered|bandpass|tolerance|calibrated|assigned|surveyed|randomized|randomly|regression|treatment group|sample of|conditional on|trained for|batch size|confidence interval|standard errors?)\b"
SCOPES = [
    ("visualization", r"for visuali[sz]ation|for display"),
    (
        "comparator",
        r"\b(?:baseline model|compar(?:ed|ison)|prior work|other methods|unlike|previous studies)\b",
    ),
    ("reported result", r"we (?:observed|found|find|obtained)|our results"),
    ("training", r"train(?:ing|ed)|batch size|epochs?"),
    ("preprocessing", r"filtered|filtering|preprocess\w*|tokeniz\w*"),
    ("evaluation", r"evaluat\w*|test set|validation set"),
]
MODEL = r"\b(?:base|big|small|large|original|reference|baseline|standard|fiducial|auxiliary) (?:models?|systems?|configurations?)\b|\b(?:CBOW|[Ss]kip-gram|GloVe|word2vec|SBERT|VASP|SCAN|Transformer|ΛCDM)\b"
DAMAGE = r"\b10(?:[−+-]\s*\d+|\d{2,})\b|×\s*10|[þ�]|\d\s+\d{3}\b|(?:eV|km|Mpc)\s*(?:/|=|[a-z]+[−-]\d|[−-]\d)|[×±]|\d\s*%\s*[-–]"


def enrich(s):
    f = facts(s)
    if hit(r"\b(?:mesh|grid|cutoff|tolerance|bandpass)\b", s) and re.search(r"\d", s):
        f["tags"] = sorted(set(f["tags"] + ["parameter"]))
    if hit(r"\b(?:conditional on|assum\w*)\b", s):
        f["tags"] = sorted(set(f["tags"] + ["assumption"]))
    scopes = [name for name, pattern in SCOPES if hit(pattern, s)]
    owners = sorted(set(re.findall(MODEL, s)))
    if "visualization" in scopes:
        owner = "visualization only"
    elif len(owners) > 1 or ("comparator" in scopes and owners):
        owner = "ambiguous"
    elif owners:
        owner = owners[0]
    else:
        owner = "unresolved"
    review = bool(re.search(DAMAGE, s))
    if review:
        f["quantities"] = []
    f.update(
        scope=scopes,
        owner=owner,
        review_notation=review,
        condition_cues=[
            m.group()
            for m in re.finditer(
                r"\b(?:if|when|assuming|given|under|unless|conditional on|provided that)\b",
                s,
                re.IGNORECASE,
            )
        ],
    )
    return f


def extract(raw):
    rows = []
    for page, heading, active, block in sections(raw):
        if ". . ." in block:
            continue
        for m in re.finditer(r".+?(?:[.!?](?=\s+[A-Z])|$)", block):
            s = m.group().strip()
            if not 25 <= len(s) <= 1000:
                continue
            if not active and not any(hit(p, s) for p in (ACT, ASSUME, FALLBACK)):
                continue
            f = enrich(s)
            if f["tags"]:
                rows.append(
                    dict(
                        page=page,
                        section=heading,
                        text=s,
                        sha=sha256(s.encode()).hexdigest(),
                        **f,
                    )
                )
    return rows
