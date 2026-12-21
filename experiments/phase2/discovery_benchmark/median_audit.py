"""Follow-up discrepancy check: compare the two central top-ten author scores."""

import itertools
import json

import numpy as np
import torch
from generation.scoring import load_availability_model

d = json.load(open("alignment.json"))
indices = set(d["indices"])
sets = [x for i, x in enumerate(itertools.combinations(range(191), 3)) if i in indices]
model, m = load_availability_model("temporal_availability_model")
bank = torch.load(
    "temporal_availability_model/author_embeddings.pt",
    map_location="cpu",
    weights_only=True,
)
seq = torch.tensor(
    [
        [
            w
            for w in m.cluster_ids_to_token_ids(list(x))
            if w not in (m.bos_token_id, m.eos_token_id)
        ]
        for x in sets
    ]
)
with torch.no_grad():
    scores = model.encode_sets(seq, torch.ones_like(seq)) @ bank.T
    vals = -scores.topk(10, dim=1).values.numpy()
y = np.array(d["unavailability"]["stored"])
res = {}
for key, x in [
    ("fifth", vals[:, 4]),
    ("sixth", vals[:, 5]),
    ("average", vals[:, 4:6].mean(1)),
]:
    res[key] = dict(
        correlation=np.corrcoef(y, x)[0, 1],
        max_abs_error=max(abs(x - y)),
        mean_abs_error=np.mean(abs(x - y)),
    )
print(json.dumps(res, indent=2))
