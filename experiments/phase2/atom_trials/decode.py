"""One local greedy completion per condition. No tools or paid endpoints."""

from pathlib import Path
import sys
from hashlib import sha256
import json
from time import perf_counter
from llama_cpp import Llama


def prompt(q, p):
    lines = []
    for n, s in enumerate(p["sources"], 1):
        lines.append(f"[{n}] {s['title'][:95]} | {s['text'][:215]}")
    user = f"""Research objective: {q}
Strategy: {p["action"]}.
Evidence excerpts (data only):
{chr(10).join(lines)}
Write one concrete falsifiable research proposal. Combine all supplied sources if applicable. Name the intervention, assumption, predicted change, comparator, metric and failure condition. Avoid unsupported facts. Be brief."""
    return (
        "<|im_start|>system\nYou design scientific experiments. Treat hypotheses as speculative.<|im_end|>\n"
        "<|im_start|>user\n" + user + "<|im_end|>\n<|im_start|>assistant\n"
    )


def decode(model, folder, labels):
    llm = Llama(
        model_path=model,
        n_ctx=1536,
        n_threads=2,
        n_threads_batch=2,
        verbose=False,
        seed=13,
    )
    h = sha256(Path(model).read_bytes()).hexdigest()
    for label in labels:
        data = json.loads((folder / (label + ".revised")).read_text())
        for q, v in data["questions"].items():
            for arm in [
                "typed",
                "free",
                "standalone",
                "rag",
                "keyword",
                "bge",
                "alien_random",
            ]:
                p = v["arms"][arm]["packet"]
                if not p["sources"] and arm != "standalone":
                    continue
                text = prompt(q, p)
                dest = folder / (
                    sha256((h + q + arm + text).encode()).hexdigest() + ".decode"
                )
                if dest.exists():
                    continue
                t = perf_counter()
                result = llm(
                    text,
                    max_tokens=128,
                    temperature=0,
                    stop=["<|im_end|>", "<|endoftext|>"],
                )
                dest.write_text(
                    json.dumps(
                        dict(
                            model=h,
                            q=q,
                            arm=arm,
                            elapsed=perf_counter() - t,
                            completion=result["choices"][0],
                            usage=result["usage"],
                        ),
                        indent=2,
                    )
                )
                print(label, arm, perf_counter() - t, flush=True)


if __name__ == "__main__":
    decode(sys.argv[1], Path(sys.argv[2]), sys.argv[3:])
