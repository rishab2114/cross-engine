"""Independent inference adapter for Princeton PURE SciBERT approximate ctx0 relation head."""

import itertools
import json

import torch
from transformers import BertConfig, BertModel, BertTokenizer


class Pure:
    def __init__(self, root):
        self.t = BertTokenizer(vocab_file=str(root / "vocab.txt"), do_lower_case=True)
        self.codes = json.loads((root / "special_tokens.json").read_text())
        self.labels = json.loads((root / "label_list.json").read_text())
        self.w = torch.load(
            root / "pytorch_model.bin", map_location="cpu", weights_only=True
        )
        config = BertConfig.from_json_file(str(root / "config.json"))
        config._attn_implementation = "eager"
        self.bert = BertModel(config).eval()
        self.bert.load_state_dict(
            {
                k[5:]: v
                for k, v in self.w.items()
                if k.startswith("bert.") and not k.endswith("position_ids")
            }
        )

    def predict(self, d):
        edges = []
        start = 0
        for words, hits in zip(d["sentences"], d["predicted_ner"], strict=True):
            seq = [self.t.cls_token_id]
            loc = {}
            for i, word in enumerate(words, start):
                a = len(seq)
                seq.extend(self.t.convert_tokens_to_ids(self.t.tokenize(word)))
                loc[i] = (a, len(seq) - 1)
            start += len(words)
            seq.append(self.t.sep_token_id)
            pairs = list(itertools.permutations(hits, 2))
            n = len(seq)
            for i in range(0, len(pairs), 32):
                group = pairs[i : i + 32]
                ids = seq.copy()
                pos = list(range(n))
                for x, y in group:
                    for (a, b, k), role in zip((x, y), ("SUBJ", "OBJ")):
                        for j, side in enumerate(("START", "END")):
                            ids.append(
                                self.t.convert_tokens_to_ids(
                                    self.codes[f"{role}_{side}={k}"]
                                )
                            )
                            pos.append(loc[(a, b)[j]][j])
                m = len(ids)
                mask = torch.zeros(m, m)
                mask[:, :n] = 1
                for j in range(n, m, 4):
                    mask[j : j + 4, j : j + 4] = 1
                h = self.bert(
                    torch.tensor([ids]),
                    attention_mask=mask[None],
                    position_ids=torch.tensor([pos]),
                ).last_hidden_state[0]
                reps = torch.cat([h[n::4], h[n + 2 :: 4]], 1)
                reps = torch.nn.functional.layer_norm(
                    reps,
                    (reps.size(1),),
                    self.w["layer_norm.weight"],
                    self.w["layer_norm.bias"],
                    eps=1e-12,
                )
                logits = torch.nn.functional.linear(
                    reps, self.w["classifier.weight"], self.w["classifier.bias"]
                )
                for (x, y), label in zip(group, logits.argmax(1).tolist(), strict=True):
                    if self.labels[label] == "USED-FOR":
                        edges.append((*x[:2], *y[:2]))
        return edges
