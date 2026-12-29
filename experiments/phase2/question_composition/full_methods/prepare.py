"""Generate the three frozen representations from exact PDF-derived anchors."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def normalize(text):
    text = re.sub(r"([A-Za-z])-\s*\n\s*([a-z])", r"\1\2", text)
    return " ".join(text.split())


def span(text, start, end, include_end=False):
    left = text.index(start)
    right = text.index(end, left + len(start))
    return text[left : right + (len(end) if include_end else 0)].strip()


def prepare(folder):
    output = {}
    for key, source in json.loads((ROOT / "source_specs.json").read_text()).items():
        path = folder / (source["arxiv"] + ".pdf")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != source["sha256"]:
            raise ValueError(f"Source digest mismatch: {path}")
        text = subprocess.check_output(
            ["pdftotext", source["layout"], str(path), "-"], text=True
        )
        raw = span(normalize(text), source["start"], source["end"])
        quotes = [
            {"role": role, "quote": span(raw, a, b, True)}
            for role, a, b in source["quotes"]
        ]
        output[key] = {
            "url": "https://arxiv.org/abs/" + source["arxiv"],
            "section": source["section"],
            "pdf_sha256": digest,
            "raw": raw,
            "quote": quotes,
            "atom": source["atom"],
        }
    return output


if __name__ == "__main__":
    folder, output = map(Path, sys.argv[1:])
    data = prepare(folder)
    with output.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
