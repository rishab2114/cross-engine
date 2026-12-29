"""Local, shared-model comparison with an arm-blind export."""

import argparse
import hashlib
import json
import random
from pathlib import Path

PAIRS = [("adam", "dmd"), ("bohb", "msdnet"), ("dmd", "bohb")]
ARMS = ("raw", "quote", "atom")
FIELDS = ("question", "comparator", "metric", "assumption")
GRAMMAR = r"""
root ::= "{\"question\":" string ",\"comparator\":" string ",\"metric\":" string ",\"assumption\":" string "}"
string ::= "\"" [^"\\\r\n]+ "\""
"""
INSTRUCTION = (
    "Propose one NEW experiment using an operation or idea from Source A on the "
    "problem in Source B. Give one specific question, a comparator, a measurable "
    "metric and one assumption. State uncertainty if needed. The proposal can be speculative. "
    "Return only the JSON object."
)


def save(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def parse(text):
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if not isinstance(obj, dict) or set(obj) != set(FIELDS):
        return None
    return obj if all(isinstance(v, str) and v.strip() for v in obj.values()) else None


def make_prompt(sources, donor, target, arm):
    def render(source):
        view = sources[source][arm]
        if isinstance(view, dict):
            return "\n".join(f"{k}: {v}" for k, v in view.items())
        if isinstance(view, list):
            return "\n".join(f"{r['role']}: {r['quote']}" for r in view)
        return view

    evidence = [render(donor), render(target)]
    prompt = (
        "<|im_start|>system\n" + INSTRUCTION + "<|im_end|>\n"
        "<|im_start|>user\nSource A:\n"
        + evidence[0]
        + "\nSource B:\n"
        + evidence[1]
        + "<|im_end|>\n<|im_start|>assistant\n"
    )
    return evidence, prompt


def review_packet(sources, records):
    order = list(records)
    random.Random(20261229).shuffle(order)
    packet = []
    key = {}
    for i, record in enumerate(order, 1):
        code = f"Q{i:02}"
        key[code] = {"pair": record["pair"], "arm": record["arm"]}
        packet.append(
            {
                "code": code,
                "sources": [
                    dict(url=sources[p]["url"], evidence=sources[p]["raw"])
                    for p in record["pair"]
                ],
                "submission": record["parsed"]
                or {"unparsed_response": record["response"]},
                "assessment": dict(
                    donor_grounded=None,
                    target_grounded=None,
                    coherent_transfer=None,
                    measurable_comparison=None,
                    evidence_notes=None,
                    prior_art=None,
                ),
            }
        )
    return packet, key


def generate(model_path, sources, output, shard=None):
    from llama_cpp import Llama, LlamaGrammar

    output.mkdir()
    with model_path.open("rb") as f:
        model_hash = hashlib.file_digest(f, "sha256").hexdigest()
    model = Llama(
        model_path=str(model_path),
        n_ctx=1024,
        n_threads=1,
        n_threads_batch=1,
        verbose=False,
    )
    save(
        output / "model.json",
        {"name": model.metadata.get("general.name"), "sha256": model_hash},
    )
    trial_plan = []
    for pair in PAIRS:
        for arm in ARMS:
            evidence, prompt = make_prompt(sources, *pair, arm)
            counts = [len(model.tokenize(s.encode(), add_bos=False)) for s in evidence]
            if any(n > 240 for n in counts):
                raise ValueError(f"Source cap exceeded in {pair}/{arm}: {counts}")
            trial_plan.append((pair, arm, prompt, counts))
    random.Random(73).shuffle(trial_plan)
    results = []
    for i, (pair, arm, prompt, counts) in enumerate(trial_plan):
        if shard is not None and i not in shard:
            continue
        model.reset()
        response = model.create_completion(
            prompt,
            grammar=LlamaGrammar.from_string(GRAMMAR, verbose=False),
            temperature=0,
            seed=73,
            max_tokens=160,
        )
        choice = response["choices"][0]
        record = {
            "pair": pair,
            "arm": arm,
            "evidence_tokens": counts,
            "prompt": prompt,
            "response": choice["text"],
            "finish": choice["finish_reason"],
            "usage": response["usage"],
            "parsed": parse(choice["text"]),
        }
        save(output / f"trial-{i:02}.json", record)
        results.append(record)
        print(pair, arm, choice["finish_reason"], bool(record["parsed"]), flush=True)
    packet, key = review_packet(sources, results)
    save(output / "results.json", results)
    save(output / "review-packet.json", packet)
    save(output / "review-key.json", key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--trial-range", nargs=2, type=int, metavar=("START", "STOP"))
    args = parser.parse_args()
    generate(args.model, json.loads(args.sources.read_text()), args.output,
             range(*args.trial_range) if args.trial_range else None)
