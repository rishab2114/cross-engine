"""Run the released contextual tsASPIRE encoder on the four methods excerpts."""

import hashlib
import json
import math
import re
import sys
from pathlib import Path

from alignment import align


def contextual(model, tokenizer, text_segments):
    import torch

    ids = [tokenizer.cls_token_id]
    offsets = []
    for line in text_segments:
        parts = tokenizer.encode(line, add_special_tokens=False)
        if not parts:
            raise ValueError("Empty source segment")
        offsets.append((len(ids), len(ids) + len(parts)))
        ids.extend(parts)
    ids.append(tokenizer.sep_token_id)
    if len(ids) > model.config.max_position_embeddings:
        raise ValueError("Method excerpt exceeds encoder capacity")
    with torch.inference_mode():
        hidden = model(
            input_ids=torch.tensor([ids]), output_hidden_states=False
        ).last_hidden_state[0]
        return torch.stack([hidden[a:b].mean(dim=0) for a, b in offsets])


def run(path, model_dir):
    import torch
    from transformers import AutoModel, AutoTokenizer

    torch.set_num_threads(1)
    data = json.loads(path.read_text())
    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    model = AutoModel.from_pretrained(
        model_dir, local_files_only=True, trust_remote_code=False
    ).eval()
    records = {}
    for key, source in data.items():
        atoms = source["atom"]
        raw = re.split(r"(?<=[.!?])\s+(?=[A-Z])", source["raw"])
        records[key] = (
            contextual(model, tokenizer, raw),
            dict(
                zip(
                    atoms,
                    contextual(model, tokenizer, list(atoms.values())),
                    strict=True,
                )
            ),
        )
    pairs = []
    for donor, (left, roles_left) in records.items():
        for target, (right, roles_right) in records.items():
            if donor == target:
                continue

            def compare(a, b):
                similarity = torch.nn.functional.cosine_similarity(
                    roles_left[a], roles_right[b], dim=0
                ).item()
                return max(0.0, similarity)

            distances = torch.cdist(left, right)
            score = align(data[donor]["atom"], data[target]["atom"], similarity=compare)
            assert math.isfinite(distances.min().item()) and math.isfinite(
                score["score"]
            )
            pairs.append(
                {
                    "donor": donor,
                    "target": target,
                    "minimum_sentence_l2": distances.min().item(),
                    "typed_aspect_alignment": score,
                }
            )
    with (model_dir / "pytorch_model.bin").open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {
        "model": "allenai/aspire-contextualsentence-singlem-compsci",
        "weights_sha256": digest,
        "pairs": pairs,
    }


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), indent=2))
