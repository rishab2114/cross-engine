"""Adapters around existing canonical/packed.py and extractors.py. Input contains no gold fields."""

import json
import sys
from pathlib import Path

PL = "17tuOqpKDGNtWKioDwjGOVsTKwTntq2gR"


def sentences(d):
    for w, sp in zip(d["sentences"], d["predicted_ner"], strict=True):
        yield w, sp


def language(d, model):
    i = 0
    for words, sp in sentences(d):
        if 2 <= len(sp) <= 10:
            choices = [
                str(j) + ": " + " ".join(words[a - i : b - i + 1])
                for j, (a, b, _) in enumerate(sp)
            ]
            prompt = (
                "Which entity is USED FOR another? Return only JSON pairs of integer IDs [[means,purpose],...] or [] if none.\n"
                + " ".join(words)
                + "\n"
                + "\n".join(choices)
            )
            res = model.create_chat_completion(
                messages=[dict(role="user", content=prompt)],
                temperature=0,
                max_tokens=55,
                grammar=grammar,
            )
            raw = res["choices"][0]["message"]["content"]
            try:
                pairs = json.loads(raw)
            except ValueError:
                return [], i, 1
            edges = [
                [*sp[a][:2], *sp[b][:2]]
                for a, b in pairs
                if a != b and 0 <= a < len(sp) and 0 <= b < len(sp)
            ]
            return edges, i, len(pairs) - len(edges)
        i += len(words)
    return [], None, 0


if __name__ == "__main__":
    mode, root, target = sys.argv[1:4]
    root = Path(root)
    if mode == "qwen":
        from llama_cpp import Llama, LlamaGrammar

        grammar = LlamaGrammar.from_string(
            'root ::= "[" (pair ("," pair)*)? "]"\npair ::= "[" [0-9] "," [0-9] "]"',
            verbose=False,
        )
        m = Llama(model_path=target, n_threads=2, n_ctx=1024, verbose=False, seed=73)
    else:
        import torch

        torch.set_grad_enabled(False)
        if mode == "packed":
            from packed import Packed

            m = Packed(root)
        elif mode == "dy":
            from extractors import Dy

            m = Dy(Path(target))
        elif mode == "pure":
            from pure import Pure

            m = Pure(Path(target))
        else:
            raise ValueError(mode)
    with open(mode + ".jsonl", "x") as out:
        for x in list((root / PL).open())[
            : int(sys.argv[4]) if len(sys.argv) > 4 else None
        ]:
            doc = json.loads(x)
            d = {k: doc[k] for k in ("sentences", "predicted_ner")}
            if mode == "qwen":
                edges, start, bad = language(d, m)
            else:
                start = None
                bad = 0
                edges = m.predict(d)
                if mode == "dy":
                    edges = edges[1]
            print(
                json.dumps(dict(key=doc["doc_key"], edges=edges, start=start, bad=bad)),
                file=out,
                flush=True,
            )
