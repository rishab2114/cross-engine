"""SciERC PL-Marker subject/object inference port. See audit for deviations."""

import torch
from transformers import BertConfig, BertModel, BertTokenizer


class Packed:
    def __init__(self, root):
        self.t = BertTokenizer(
            vocab_file=str(root / "scivocab.txt"), do_lower_case=True
        )
        self.w = torch.load(root / "plre.bin", weights_only=True, map_location="cpu")
        config = BertConfig(vocab_size=len(self.t.vocab))
        config._attn_implementation = "eager"
        self.model = BertModel(config)
        self.model.load_state_dict(
            {k[5:]: v for k, v in self.w.items() if k.startswith("bert.")}
        )
        self.model.eval()

    def head(self, x, key):
        k = "re_classifier_" + key
        return torch.nn.functional.linear(x, self.w[k + ".weight"], self.w[k + ".bias"])

    def predict(self, r):
        ts = []
        offset = [0]
        edges = []
        for sentence in r["sentences"]:
            for token in sentence:
                ts.extend(self.t.tokenize(token))
                offset.append(len(ts))
        n = 0
        for s, hits in zip(r["sentences"], r["predicted_ner"], strict=True):
            left, right = offset[n], offset[n + len(s)]
            n += len(s)
            m = len(hits)
            if m < 2:
                continue
            spare = 252 - (right - left)
            if spare < 0:
                raise ValueError("sentence exceeds window")
            start = left - min(left, max(spare // 2, spare - (len(ts) - right)))
            segment = self.t.convert_tokens_to_ids(ts[start : start + 252])
            seq = [self.t.cls_token_id] + segment + [self.t.sep_token_id]
            spans = [(offset[a] - start + 1, offset[b + 1] - start) for a, b, _ in hits]
            ids = []
            pos = []
            for i, j in spans:
                x = seq[:i] + [1] + seq[i : j + 1] + [2] + seq[j + 1 :]
                size = len(x)
                ids.append(x + [3] * m + [4] * m)
                pos.append(
                    list(range(size))
                    + [k + (k >= i) + (k > j) for col in zip(*spans) for k in col]
                )
            mask = torch.zeros(size + 2 * m, size + 2 * m)
            mask[:, :size] = 1
            mask[size:, size:] = torch.eye(m).repeat(2, 2)
            h = self.model(
                torch.tensor(ids),
                position_ids=torch.tensor(pos),
                attention_mask=mask.expand(m, -1, -1),
            ).last_hidden_state
            a, b = torch.tensor(spans).T
            u = torch.cat([h[range(m), a], h[range(m), b + 2]], 1)
            v = torch.cat(h[:, size:].chunk(2, dim=1), dim=-1)
            z = (self.head(u, "m1")[:, None] + self.head(v, "m2")).log_softmax(-1)
            labels = (
                z + z.transpose(0, 1)[:, :, [0, 1, 2, 8, 9, 10, 11, 12, 3, 4, 5, 6, 7]]
            ).argmax(-1)
            for i, j in torch.nonzero(labels == 4).tolist():
                if i != j:
                    edges.append((*hits[i][:2], *hits[j][:2]))
        return edges
