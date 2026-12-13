"""Run the existing vector-specific rules without a paper-specific section manifest."""

import json
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from automatic import read

spec = spec_from_file_location(
    "prior_evidence",
    Path(__file__).resolve().parents[1] / "method_evidence" / "methods.py",
)
prior = module_from_spec(spec)
spec.loader.exec_module(prior)


def vector_hits(text):
    return prior.extract(text, {"candidate": [1, 1]})


def replay(folder):
    from inspect_methods import extract

    result = {}
    for name, keys in prior.CHECK.items():
        rows = list(extract(read(folder / (name + ".pdf"))))
        refs = {
            k: [
                {"page": r["page"], "sha": r["sha"], "owner": r["owner"]}
                for r in rows
                if k in r["vector_fields"]
            ]
            for k in keys
        }
        result[name] = {
            "hits": sum(bool(v) for v in refs.values()),
            "total": len(keys),
            "refs": refs,
        }
    return result


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
