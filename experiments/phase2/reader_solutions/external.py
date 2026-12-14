import json
import pickle
import sys
from pathlib import Path

from audit_source import PARTS, adapt, load
from contextual_vectors import Context, filehash

from repair import run

train, root, model, tok, cache, local = sys.argv[1:]
with open(local, "rb") as f:
    reader = pickle.load(f)
reader.ctx = Context(model, tok, cache)
docs = []
files = [Path(root) / (p + ".jsonl") for p in PARTS]
for path in files:
    for r in load(path):
        d = adapt(r)
        for sentence in d["relations"]:
            for rel in sentence:
                rel[4] = rel[4].upper()
        docs.append(d)
assert len(docs) == 106
data = list(map(json.loads, Path(train).read_text().splitlines()))
res = run(data, docs, reader, 1)
res["inputs"] = {p.name: filehash(p) for p in files}
res["references"] = sum(
    len({tuple(r[:4]) for s in d["relations"] for r in s if r[4] == "USED-FOR"})
    for d in docs
)
print(res["totals"], res["change"])
Path("external.json").write_text(json.dumps(res) + "\n")
