"""One fresh model context per request. Smoke test only. No external calls."""

import hashlib
import json
import sys
from pathlib import Path

from packets import build


def run(weights, out, version="v2"):
    from llama_cpp import Llama, LlamaGrammar
    from llama_cpp.llama_grammar import JSON_GBNF

    out.mkdir(parents=True, exist_ok=False)
    with weights.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    jobs = [
        j
        for j in build(version)
        if j["key"].split("|")[0] == "econ04"
        and j["key"].split("|")[1] in ("A", "whole")
    ]
    for j in jobs:
        model = Llama(
            model_path=str(weights),
            n_threads=2,
            n_threads_batch=2,
            n_ctx=4096,
            seed=j["seed"],
            verbose=False,
        )
        try:
            result = model(
                "<|im_start|>user\n"
                + j["prompt"]
                + "<|im_end|>\n<|im_start|>assistant\n",
                temperature=0.3,
                max_tokens=384 if version == "v1" else 640,
                grammar=None
                if version == "v1"
                else LlamaGrammar.from_string(JSON_GBNF, verbose=False),
                stop=["<|im_end|>"],
            )["choices"][0]
            row = dict(
                id=j["id"],
                answer=result["text"],
                model_sha256=sha,
                stop=result["finish_reason"],
            )
            (out / (row["id"] + ".json")).write_text(json.dumps(row))
            print(j["key"], row["stop"], len(row["answer"]), flush=True)
        finally:
            model.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
