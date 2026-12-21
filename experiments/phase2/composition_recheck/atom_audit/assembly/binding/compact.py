"""Publish identifiers and offsets without original abstract text."""

import json
import sys
from pathlib import Path


def pack(path, out):
    data = json.loads(path.read_text())
    with out.open("x") as f:
        for r in data:
            print(json.dumps(r, separators=(",", ":")), file=f)


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
