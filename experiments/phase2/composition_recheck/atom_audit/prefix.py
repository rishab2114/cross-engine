"""Paired selection probe. Same prompt and decoding grammar, stop after selection."""

import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atom_refs import digest, grammar, jobs

sys.path.pop(0)


def change(j, order):
    lines = j["prompt"].splitlines()
    body = lines[-5:]
    if not all(s.startswith(f"[{i}] ") for i, s in enumerate(body, 1)):
        raise ValueError("packet")
    return "\n".join(lines[:-5] + [body[i] for i in order])


def run(weights, out):
    from llama_cpp import Llama, LlamaGrammar

    with weights.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    if sha != "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db":
        raise ValueError("different checkpoint")
    out.mkdir(exist_ok=True)
    for j in jobs():
        q, _, v = j["key"].split("|")
        if v != "base":
            continue
        order = list(range(5))
        moved = order.copy()
        rng = random.Random("swap-" + q)
        while any(a == b for a, b in zip(order, moved)):
            rng.shuffle(moved)
        for label, indices in [("base", order), ("moved", moved)]:
            prompt = change(j, indices)
            file = out / (q + "-" + label + ".json")
            if file.exists():
                prev = json.loads(file.read_text())
                if (
                    prev["prompt"] != digest(prompt)
                    or prev["model"] != sha
                    or prev["seed"] != j["seed"]
                ):
                    raise ValueError("stale")
                continue
            start = time.monotonic()
            model = Llama(
                model_path=str(weights),
                n_threads=2,
                n_threads_batch=2,
                n_ctx=4096,
                seed=j["seed"],
                verbose=False,
            )
            try:
                reply = model(
                    "<|im_start|>user\n"
                    + prompt
                    + "<|im_end|>\n<|im_start|>assistant\n",
                    grammar=LlamaGrammar.from_string(grammar(j), verbose=False),
                    temperature=0.3,
                    max_tokens=24,
                    stop=["<|im_end|>", ',"donor_output"'],
                )["choices"][0]["text"]
            finally:
                model.close()
            hit = re.match(r'^\{"donor":"([A-E][1-3])","target":"([A-E][1-3])"', reply)
            entry = dict(
                qid=q,
                label=label,
                order=indices,
                prompt=digest(prompt),
                seed=j["seed"],
                model=sha,
                raw=reply,
                pair=list(hit.groups()) if hit else None,
            )
            with file.open("x") as f:
                json.dump(entry, f)
            print(
                q, label, entry["pair"], round(time.monotonic() - start, 1), flush=True
            )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
