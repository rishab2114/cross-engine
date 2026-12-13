"""Post-audit extraction for local review. Measured revisions remain in scoped.py."""

import json
import re
import sys
from hashlib import sha256
from pathlib import Path

from automatic import ACT, ASSUME, hit, read, sections
from bridge import vector_hits
from scoped import FALLBACK, enrich

COUNT = re.compile(
    r"\b(\d+(?:,\d{3})*)\s+(trees|neurons|rounds|folds|replicates|runs|simulations|clusters|participants|observations|subjects)\b",
    re.IGNORECASE,
)
OWNERS = re.compile(
    r"\b(random forest|boosted regression|neural network|support vector machine|linear regression|logistic regression)\b",
    re.IGNORECASE,
)


def extract(raw):
    for page, section, active, block in sections(raw):
        for m in re.finditer(r".+?(?:[.!?](?=\s+[A-Z])|$)", block):
            sentence = m.group().strip()
            counts = list(COUNT.finditer(sentence))
            if not 25 <= len(sentence) <= 1000 or ". . ." in sentence:
                continue
            fields = vector_hits(sentence)
            if (
                not fields
                and not counts
                and not active
                and not any(hit(p, sentence) for p in (ACT, ASSUME, FALLBACK))
            ):
                continue
            f = enrich(sentence)
            if counts:
                f["tags"] = sorted(set(f["tags"] + ["parameter"]))
                f["counts"] = [
                    {"value": c[1], "unit": c[2], "span": c.span()} for c in counts
                ]
                owners = sorted({t.lower() for t in OWNERS.findall(sentence)})
                if (
                    len(owners) == 1
                    and f["owner"] == "unresolved"
                    and "comparator" not in f["scope"]
                ):
                    f["owner"] = owners[0]
                elif owners:
                    f["owner"] = "ambiguous"
            f["vector_fields"] = fields
            if fields or f["tags"]:
                yield dict(
                    page=page,
                    section=section,
                    text=sentence,
                    sha=sha256(sentence.encode()).hexdigest(),
                    review_required=True,
                    **f,
                )


if __name__ == "__main__":
    for path in map(Path, sys.argv[1:]):
        version = sha256(path.read_bytes()).hexdigest()
        for row in extract(read(path)):
            print(json.dumps(dict(pdf=path.name, version=version, **row)))
