"""Independent model support probe. Surface triples lose scope. No truth decisions."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from assembly import save, sha
from interfaces import load


def run(root, source, out):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    path = root / "model_quint8_avx2.onnx"
    cfg = load(root / "config.json")["id2label"]
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    model = ort.InferenceSession(
        str(path), sess_options=opts, providers=["CPUExecutionProvider"]
    )
    t = Tokenizer.from_file(str(root / "tokenizer.json"))
    t.enable_truncation(512, strategy="only_first")
    cards = load(Path("cards.json"))
    index = {x["uid"]: x for x in load(source)}
    review = load(Path("review.json"))["rows"]
    results = []
    counts = defaultdict(Counter)
    for i, c in enumerate(cards):
        a, b = c["parent"]
        text = c["abstract"][a:b]
        next_card = next(
            cards[(i + k) % len(cards)]
            for k in range(1, len(cards))
            if cards[(i + k) % len(cards)]["work"] != c["work"]
        )
        l, h = next_card["parent"]
        for j, triple in enumerate(index[c["uid"]]["triples"]):
            u, v, w = [c["abstract"][start:end] for _, start, end in triple]
            query = " ".join([u, v, w])
            record = dict(row=i, pair=j, source_match=review[i]["matches"][j])
            for arm, premise, hyp in [
                ("source", text, query),
                ("reverse", text, " ".join([w, v, u])),
                ("shuffled", next_card["abstract"][l:h], query),
            ]:
                tok = t.encode(premise, hyp)
                values = dict(
                    input_ids=tok.ids,
                    attention_mask=tok.attention_mask,
                    token_type_ids=tok.type_ids,
                )
                logits = model.run(
                    None,
                    {
                        x.name: np.array([values[x.name]], dtype=np.int64)
                        for x in model.get_inputs()
                    },
                )[0][0]
                label = cfg[str(int(logits.argmax()))]
                counts[arm][label] += 1
                if arm == "source":
                    counts[record["source_match"]][label] += 1
                record[arm] = label
            results.append(record)
    save(
        out,
        dict(
            model=sha(path),
            tokenizer=sha(root / "tokenizer.json"),
            counts=counts,
            results=results,
        ),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
