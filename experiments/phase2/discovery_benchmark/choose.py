import itertools, json, sys, time
import numpy as np
from llama_cpp import Llama
from sklearn.feature_extraction.text import TfidfVectorizer

TASKS = {
    "cache": (
        "Minimize misses in an online object cache of capacity 64 for web requests. Evict the lowest score.",
        ["recency", "frequency", "decayed frequency"],
    ),
    "pack": (
        "Minimize bins in online bin packing. Rank feasible bins and choose the lowest score.",
        ["least remaining space", "earliest bin", "fewest items"],
    ),
}
parts = list(
    itertools.chain.from_iterable(
        itertools.combinations(range(3), n) for n in (1, 2, 3)
    )
)


def run(model, library):
    m = Llama(
        model_path=model,
        n_threads=1,
        n_threads_batch=1,
        logits_all=False,
        n_ctx=1024,
        verbose=False,
    )
    docs = json.load(open(library))
    ids = sorted(docs)
    texts = [docs[i]["text"] for i in ids]
    v = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    mat = v.fit_transform(texts)
    labels = "ABCDEFG"
    tokens = [m.tokenize(c.encode(), add_bos=False) for c in labels]
    assert all(len(t) == 1 for t in tokens)
    out = {}
    for key, (query, terms) in TASKS.items():
        options = [" + ".join(terms[j] for j in p) for p in parts]
        s = (mat @ v.transform([query + " " + " ".join(terms)]).T).toarray().ravel()
        hits = [i for i in np.argsort(-s, kind="stable") if s[i] > 0][:3]
        out[key] = {}
        for arm in ["standalone", "rag"]:
            start = time.monotonic()
            context = (
                ""
                if arm == "standalone"
                else "Reference notes:\n"
                + "\n".join(texts[i][:310] for i in hits)
                + "\n"
            )
            rows = []
            previous = []
            for shift in range(7):
                order = np.roll(np.arange(7), shift)
                listing = "\n".join(
                    labels[i] + ". " + options[j] for i, j in enumerate(order)
                )
                prompt = (
                    "<|im_start|>system\nYou select algorithms. Respond with a single capital letter.<|im_end|>\n<|im_start|>user\n"
                    + context
                    + query
                    + " Which rule will perform best?\n"
                    + listing
                    + "<|im_end|>\n<|im_start|>assistant\n"
                )
                ids_now = m.tokenize(prompt.encode(), add_bos=False, special=True)
                common = 0
                for left, right in zip(previous, ids_now[:-1]):
                    if left != right:
                        break
                    common += 1
                m.n_tokens = common
                m.eval(ids_now[common:])
                previous = ids_now
                assert m.n_tokens == len(ids_now)
                logits = m._ctx.get_logits()
                raw = np.array([logits[t[0]] for t in tokens], dtype=float)
                assert np.isfinite(raw).all() and np.ptp(raw) > 1e-6, raw
                rows.append(raw[np.argsort(order)].tolist())
            avg = np.mean(rows, axis=0)
            out[key][arm] = dict(
                options=options,
                passages=[] if arm == "standalone" else [ids[i] for i in hits],
                logits=rows,
                selected=np.argsort(-avg, kind="stable")[:3].tolist(),
                seconds=time.monotonic() - start,
            )
            print(key, arm, out[key][arm]["selected"], flush=True)
    return out


if __name__ == "__main__":
    with open(sys.argv[3], "x") as f:
        json.dump(run(*sys.argv[1:3]), f, indent=2)
