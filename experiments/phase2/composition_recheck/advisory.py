"""Local interest ranking with reversed-order replay. No filtering."""

import hashlib
import json
import sys
from pathlib import Path

from llama_cpp import Llama, LlamaGrammar

from atom_refs import digest


def run(path, weights, dest):
    study = json.loads(path.read_text())
    edges = {e["uid"]: e for e in study["edges"]}
    pool = {digest(json.dumps(p["support"])): p for p in study["paths"]}
    if len(pool) != 3:
        raise ValueError("three-path pilot")
    dest.mkdir(exist_ok=False)
    with weights.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    for v, ids in enumerate([list(pool), list(pool)[::-1]]):
        lines = [
            f"{i + 1}. "
            + " THEN ".join(edges[k]["clause"] for k in pool[uid]["support"])
            for i, uid in enumerate(ids)
        ]
        prompt = (
            "Rank these three speculative scientific chains by research interest. Treat observations as context-specific. Return most interesting first, then one concern and one proposed test for your first choice.\n"
            + "\n".join(lines)
        )
        g = LlamaGrammar.from_string(
            'root ::= ("123" | "132" | "213" | "231" | "312" | "321") "\\nConcern: " [a-zA-Z ,.-]{1,90} "\\nTest: " [a-zA-Z ,.-]{1,90}\n',
            verbose=False,
        )
        m = Llama(
            model_path=str(weights),
            n_ctx=2048,
            n_threads=2,
            n_threads_batch=2,
            seed=73,
            verbose=False,
        )
        try:
            res = m(
                "<|im_start|>user\n" + prompt + "<|im_end|>\n<|im_start|>assistant\n",
                grammar=g,
                max_tokens=140,
                temperature=0.3,
                stop=["<|im_end|>"],
            )["choices"][0]
            raw = res["text"]
            rank = (
                [ids[int(i) - 1] for i in raw[:3]]
                if sorted(raw[:3]) == list("123")
                else None
            )
            record = dict(
                sha=sha,
                seed=73,
                display=ids,
                prompt=prompt,
                raw=raw,
                rank=rank,
                stop=res["finish_reason"],
            )
            (dest / f"{v}.json").write_text(json.dumps(record, indent=2))
            print(raw, flush=True)
        finally:
            m.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
