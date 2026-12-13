"""Scoped development extractor for vector methods. No LLM or network required."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
RULES = {
    "word_output": r"\b(?:train(?:s|ing)?|generates?|produce[sd]?) (?:the |two sets of )?word (?:embeddings|vectors)\b",
    "sentence_output": r"\bderive (?:[\w-]+ ){0,4}sentence embeddings?\b",
    "word_input": r"\b(?:from a set of|sets of|use|arbitrary number of) word embeddings\b",
    "pair_labels": r"\b(?:sentence pairs and associated labels|labell?ed (?:short )?text pairs|sentence pairs judged for semantic similarity)\b",
    "flexible_dimensions": r"regardless of the dimensionality of the word vectors",
    "oov_random": r"map OOV words to random vectors",
    "mean_terms": r"mean of the individual term vectors",
    "cosine": r"cosine[ -]similarity",
    "euclidean": r"Euclidean distance",
    "svc": r"Support Vector Classifier",
    "resource_control": r"no external sources of structured semanti(?:c|cal) knowledge are used",
    "dictionary_input": r"we use [^.]{0,120}as our dictionary corpus",
    "definition_assumption": r"assume that [^.]{1,120}occurrences of word definitions",
    "cooccurrence_input": r"matrix of word-word co-occurrence counts",
    "window": r"window (?:size|width)(?: of the \w+ model)? (?:is set to |of )(\d+)",
    "passes": r"\b(\d+) passes over",
    "pooling": r"default (?:pooling strategy|configuration) is (MEAN|MAX|CLS)\b",
    "batch": r"batch[ -]size of (\d+)",
    "snli": r"train \w+ on the combination of the SNLI",
    "glove_use": r"we use two sets of publicly available GloVe vectors",
}
CHECK = {
    "chen": [
        "word_output",
        "dictionary_input",
        "definition_assumption",
        "window=8",
        "passes=3",
    ],
    "kenter": [
        "word_input",
        "pair_labels",
        "flexible_dimensions",
        "oov_random",
        "mean_terms",
        "cosine",
        "euclidean",
        "svc",
        "resource_control",
    ],
    "glove": ["word_output", "cooccurrence_input"],
    "sbert": ["sentence_output", "pooling=MEAN", "batch=16", "snli"],
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalize(s):
    return re.sub(r"\s+", " ", s).strip()


def extract(raw, sections):
    lines = raw.split("\n")
    found = {}
    for section, (start, end) in sections.items():
        if not 1 <= start <= end <= len(lines):
            raise ValueError(section)
        text = normalize("\n".join(lines[start - 1 : end]))
        for role, rule in RULES.items():
            for m in re.finditer(rule, text, re.IGNORECASE):
                prefix = text[max(0, m.start() - 55) : m.start()].split(".")[-1]
                if re.search(
                    r"\b(?:not|never|cannot|unlikely to)\b", prefix, re.IGNORECASE
                ):
                    continue
                key = role + ("=" + m[1] if m.groups() else "")
                found.setdefault(key, []).append(
                    {
                        "section": section,
                        "nearby_methods": sorted(
                            {
                                t.lower()
                                for t in re.findall(
                                    r"\b(?:word2vec|cbow|skip-gram|glove|bert|sbert|roberta|svc)\b",
                                    text[max(0, m.start() - 210) : m.end() + 60],
                                    re.IGNORECASE,
                                )
                            }
                        ),
                        "span": list(m.span()),
                        "evidence_hash": digest(m[0].encode()),
                    }
                )
    return found


def scan(folder):
    results = {}
    for name, meta in json.loads((ROOT / "sources.json").read_text()).items():
        pdf = folder / (name + ".pdf")
        raw = subprocess.check_output(["pdftotext", str(pdf), "-"]).decode()
        if digest(raw.encode()) != meta["text_sha256"]:
            raise ValueError(f"Recheck section boundaries for {name} before extracting")
        item = {"pdf_hash": digest(pdf.read_bytes()), "text_hash": digest(raw.encode())}
        for arm, sections in [
            ("abstract", {"abstract": meta["abstract"]}),
            ("methods", meta["sections"]),
        ]:
            found = extract(raw, sections)
            item[arm] = {
                "evidence": found,
                "missing": sorted(set(CHECK[name]) - found.keys()),
            }
        results[name] = item
    return results


def compare(provider, consumer):
    """Absence in an excerpt is unknown. Never infer that a method has been tested."""
    outputs = {r for r in ("word_output", "sentence_output") if r in provider}
    status = "unknown"
    if "word_input" in consumer:
        if outputs == {"word_output"}:
            status = "candidate word interface"
        elif outputs == {"sentence_output"}:
            status = "sentence output needs a different interface"
    return {
        "interface": status,
        "extra_resource_review": "dictionary_input" in provider
        and "resource_control" in consumer,
        "dimension_rule": "separate vector spaces allowed"
        if "flexible_dimensions" in consumer
        else "unknown",
        "outcome": "unverified",
    }


if __name__ == "__main__":
    results = scan(Path(sys.argv[1]))
    for name, info in results.items():
        if name != "kenter":
            info["transfer"] = compare(
                info["methods"]["evidence"], results["kenter"]["methods"]["evidence"]
            )
    print(json.dumps(results, indent=2))
