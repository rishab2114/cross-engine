"""Conservative lexical bindings, never evidence of semantic compatibility."""

import re

BARRIERS = r"\b(?:struggle\w*|challeng\w*|lack\w*|difficult\w*|fail\w*|cannot|unable|not|never|without|insufficient|limited|limitation\w*|poor)\b"
ASSERT = r"\b(?:we|our|introduce\w*|present\w*|propos\w*|develop\w*|built|construct\w*|describ\w*|use\w*|provides|extracts|generates|integrat\w*|combines|yields|produce[sd]|enables|allows|predicts|learns)\b"
PATTERNS = dict(
    output=r"\b(?:yield|provid|generat|produc|extract|predict|learn|comput|estimat|obtain|return)\w*\s+",
    need=r"\b(?:requires?|needs?|depends? on|lack\w*|limited by|suffers? from|without|unable to|difficult to|struggle\w* to)\s+",
    input=r"\b(?:using|given|from|based on|via|with|takes?|uses?|through)\s+",
)


def slots(text):
    roles = {}
    for key, pattern in PATTERNS.items():
        roles[key] = [
            re.split("[,;:.]", text[m.end() :])[0].split()[:7]
            for m in re.finditer(pattern, text, re.I)
        ]
        roles[key] = [" ".join(x) for x in roles[key] if x]
    return roles


def evidence(a, role):
    if role in ("method", "mechanism", "complement"):
        if re.search(BARRIERS, a["text"], re.I) or not re.search(
            ASSERT, a["text"], re.I
        ):
            return False
    if role == "complement":
        return bool(a["slots"]["output"])
    if role == "constraint":
        return bool(a["slots"]["need"])
    return True
