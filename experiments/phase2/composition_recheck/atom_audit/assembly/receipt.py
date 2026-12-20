"""Index all review candidates using hashes and references. Do not include full texts."""

import json
import sys
from pathlib import Path

from assembly import save


def write(source, out):
    items = list(map(json.loads, source.open()))
    save(
        out,
        {
            tag: sorted(r["uid"] for r in items if tag in r["triage"])
            for tag in sorted({t for r in items for t in r["triage"]})
        },
    )


if __name__ == "__main__":
    write(*map(Path, sys.argv[1:]))
