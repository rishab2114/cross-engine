import json, hashlib, sys
from pathlib import Path


def read(p):
    return json.loads(Path(p).read_text())


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def save(p, d):
    with Path(p).open("x") as f:
        json.dump(d, f, indent=2)


root = Path(sys.argv[1])
s = read(root / "sources.json")
meta = read(root / "summary.json")
alien = read("alien_run/k3/beta_0.7/results.json")
rows = alien["top_k_sequences"]
assert (
    len({tuple(sorted(r["cluster_ids"])) for r in rows})
    == len(rows)
    == alien["config"]["n_candidate_sets"]
)
save(
    "alien_receipt.json",
    dict(
        config=alien["config"],
        manifest=sha("models/manifest.json"),
        top=rows[:10],
        all_triples=[r["cluster_ids"] for r in rows],
        raw_hash=sha("alien_run/k3/beta_0.7/results.json"),
    ),
)
examples = {}
for k, records in meta["evidence"].items():
    examples[k] = []
    for r in records:
        a = s[r["atom"]]
        term = a["text"][slice(*r["span"])]
        examples[k].append(dict(source=a["source"], phrase=term, id=a["id"]))
save(
    "provenance.json",
    dict(
        cues=examples,
        files={p.name: sha(p) for p in sorted(root.glob("*.json"))},
        review=[
            dict(
                ids=r["ids"],
                sources=[s[i]["source"] for i in r["ids"]],
                scores=r["scores"],
                channel=r["channel"],
            )
            for r in read(root / "review.json")
        ],
    ),
)
