"""Automatic PDF evidence candidates. Run privately to see original sentences."""

import json
import re
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

METHOD = r"\b(?:method\w*|materials|procedure\w*|instrument\w*|experiment\w*|model\w*|training|architecture|data|setup|approach|analysis|analyses|observations?|measurements?|implementation|simulation\w*|optimization|calibration|extraction|algorithm\w*|evaluation|detectors?|samples?|design)\b"
ACT = r"\b(?:we|our team) (?:also |first |then )?(?:use[ds]?|adopt\w*|set|assum\w*|train\w*|fit\w*|measur\w*|select\w*|observ\w*|comput\w*|estimat\w*|perform\w*|apply|applied|choos\w*|chose|simulat\w*|consider\w*|evaluat\w*|calculat\w*|collect\w*)\b"
ASSUME = r"\b(?:assum(?:e[sd]?|ing|ptions?)|suppos(?:e|ing)|provided that|under the hypothesis|conditional on|presum\w*)\b"
PARAM = r"\b(?:batch[- ]size|learning rate|window (?:size|width)|dimension(?:ality)?|passes|iterations?|epochs?|threshold|sample size|resolution|frequency|temperature|duration|probability|noise level|luminosity|redshift|mass|distance|baseline|length|bandwidth|rate|exposure|dropout|layers?|heads?|parameters?)\b"
COMPARE = r"\b(?:baseline|previous(?:ly)?|earlier|compar(?:ed|ison|ing)|prior work|et al\.|unlike|instead of|versus|reference model|other methods)\b"
NUMBER = r"[+−-]?\d+(?:[.,]\d+)*(?:[eE][+−-]?\d+)?"
UNIT = r"(?:GHz|MHz|kHz|Hz|km|cm|mm|nm|μm|µm|m|kg|mg|g|ms|ns|s|sec|seconds?|minutes?|hours?|days?|years?|yr|Mpc|Gpc|pc|GeV|MeV|keV|eV|K|°C|MW|kW|W|V|dB|GB|MB|%|percent|epochs?|steps?|iterations?|passes|tokens?|layers?|heads?|samples?|trials?)"
MEASURE = re.compile(
    r"(?<![\w.])("
    + NUMBER
    + r"(?:\s*(?:±|–|to|-)\s*"
    + NUMBER
    + r")?)\s*("
    + UNIT
    + r")(?!\w)"
)


def hit(p, t):
    return bool(re.search(p, t, re.IGNORECASE))


def sections(raw):
    section = "unknown"
    active = False
    for page, body in enumerate(raw.split("\f"), 1):
        block = []

        def flush(block):
            return " ".join(" ".join(block).split())

        for line in body.split("\n") + [""]:
            t = line.strip()
            if re.fullmatch(
                r"(?:[IVX]+\.|\d+(?:\.\d+)*\.?)?\s*(?:references|bibliography|literature cited)",
                t,
                re.IGNORECASE,
            ):
                if block:
                    yield page, section, active, flush(block)
                return
            heading = (
                len(t) < 88
                and len(t.split()) <= 10
                and not t.endswith((".", ",", ";"))
                and (
                    re.match(r"^(?:\d+(?:\.\d+)*\.?|[IVX]+\.)\s+[A-Z]", t)
                    or (
                        not block
                        and len(t) > 3
                        and (
                            t.isupper()
                            or hit(METHOD, t)
                            or t.lower()
                            in {
                                "abstract",
                                "introduction",
                                "discussion",
                                "results",
                                "conclusion",
                            }
                        )
                    )
                )
            )
            if heading or not t:
                if block:
                    yield page, section, active, flush(block)
                block = []
                if heading:
                    section = t
                    active = hit(METHOD, t)
            elif not re.fullmatch(r"\d{1,4}\.?", t) or block:
                block.append(t)


def facts(text):
    neg = hit(r"\b(?:not|never|cannot|without|no)\b", text)
    own = hit(ACT, text)
    compare = hit(COMPARE, text)
    owner = (
        "ambiguous"
        if compare and own
        else "comparison"
        if compare
        else "author"
        if own
        else "unresolved"
    )
    measures = [
        {"value": m[1], "unit": m[2], "span": m.span()} for m in MEASURE.finditer(text)
    ]
    params = [m.group() for m in re.finditer(PARAM, text, re.IGNORECASE)]
    tags = []
    if hit(ASSUME, text):
        tags.append("assumption")
    if measures:
        tags.append("measurement")
    if params and re.search(NUMBER, text):
        tags.append("parameter")
    if hit(r"\b(?:using|given|input|trained on|based on|from the|consists of)\b", text):
        tags.append("input")
    if hit(
        r"\b(?:generat\w*|produc\w*|output\w*|predict\w*|obtain\w*|derive\w*|yield\w*)\b",
        text,
    ):
        tags.append("output")
    return {
        "tags": tags,
        "attribution": owner,
        "negation_cue": neg,
        "quantities": measures,
        "parameter_terms": params,
        "uncertainty": hit(
            r"\b(?:may|might|could|estimated|approximately|confidence|uncertain\w*)\b|±",
            text,
        ),
    }


def extract(raw):
    rows = []
    for page, title, active, block in sections(raw):
        for m in re.finditer(r".+?(?:[.!?](?=\s+[A-Z])|$)", block):
            s = m.group().strip()
            if not 25 <= len(s) <= 1000:
                continue
            if not active and not hit(ACT, s) and not hit(ASSUME, s):
                continue
            f = facts(s)
            if f["tags"]:
                rows.append(
                    dict(
                        page=page,
                        section=title,
                        selection="heading" if active else "sentence",
                        text=s,
                        sha=sha256(s.encode()).hexdigest(),
                        **f,
                    )
                )
    return rows


def read(pdf):
    return subprocess.check_output(["pdftotext", str(pdf), "-"]).decode()


if __name__ == "__main__":
    for p in sys.argv[1:]:
        for r in extract(read(p)):
            print(json.dumps(dict(pdf=Path(p).name, **r)))
