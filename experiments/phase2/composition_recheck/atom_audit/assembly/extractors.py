"""Adapters for released predictions and weights. Exact span diagnostics only."""

import math
from hashlib import file_digest

import torch


def sha(path):
    with open(path, "rb") as f:
        return file_digest(f, "sha256").hexdigest()


class Dy:
    """Inference-only PyTorch port of the lightweight DyGIE++ SciERC heads.
    No AllenNLP runtime. One sentence per encoder call, mean subwords.
    """

    def __init__(self, root):
        from transformers import BertConfig, BertModel, BertTokenizerFast

        self.tok = BertTokenizerFast(
            vocab_file=str(root / "dyvocab.txt"), do_lower_case=False
        )
        w = torch.load(root / "dy.th", map_location="cpu", weights_only=True)
        weights = {
            k.split("transformer_model.")[1]: v
            for k, v in w.items()
            if "transformer_model." in k
        }
        size = weights["embeddings.word_embeddings.weight"].shape[0]
        if size != self.tok.vocab_size:
            raise ValueError((size, self.tok.vocab_size))
        self.encoder = BertModel(BertConfig(vocab_size=size))
        self.encoder.load_state_dict(weights)
        self.encoder.eval()
        self.w = w
        self.labels = (
            (root / "vocabulary/scierc__ner_labels.txt").read_text().splitlines()
        )
        self.rel = [""] + (
            root / "vocabulary/scierc__relation_labels.txt"
        ).read_text().splitlines()

    def linear(self, x, k):
        return torch.nn.functional.linear(x, self.w[k + ".weight"], self.w[k + ".bias"])

    def head(self, x, k, final=None):
        prefix = k + ("" if final else ".0._module") + "._linear_layers."
        for i in ["0", "1"]:
            x = self.linear(x, prefix + i).relu()
        return self.linear(x, final or k + ".1._module")

    def predict(self, doc):
        entities = []
        edges = []
        n = 0
        for s in doc["sentences"]:
            b = self.tok(s, is_split_into_words=True, return_tensors="pt")
            h = self.encoder(**b).last_hidden_state[0]
            indices = torch.tensor(
                [i if i is not None else len(s) for i in b.word_ids()]
            )
            x = (
                h.new_zeros(len(s) + 1, h.shape[-1]).index_add_(0, indices, h)[:-1]
                / indices.bincount()[:-1, None]
            )
            spans = [
                (i, j) for i in range(len(s)) for j in range(i, min(i + 8, len(s)))
            ]
            a, z = torch.tensor(spans).T
            v = torch.cat(
                [
                    x[a],
                    x[z],
                    self.w["_endpoint_span_extractor._span_width_embedding.weight"][
                        z - a
                    ],
                ],
                1,
            )

            def decode(t):
                return torch.cat([torch.zeros_like(t[..., :1]), t], dim=-1).argmax(-1)

            labels = decode(self.head(v, "_ner._ner_scorers.scierc__ner_labels"))
            for (i, j), tag in zip(spans, labels.tolist(), strict=True):
                if tag:
                    entities.append((n + i, n + j, self.labels[tag]))
            mention = self.head(
                v, "_relation._mention_pruners.scierc__relation_labels._scorer"
            ).flatten()
            ids = mention.topk(math.ceil(len(s) * 0.5)).indices
            u = v[ids]
            l, r = torch.broadcast_tensors(u[:, None, :], u[None, :, :])
            scores = self.head(
                torch.cat([l, r, l * r], -1),
                "_relation._relation_feedforwards.scierc__relation_labels",
                "_relation._relation_scorers.scierc__relation_labels",
            )
            rel = decode(
                scores + mention[ids][:, None, None] + mention[ids][None, :, None]
            )
            for i, j in torch.nonzero(rel == self.rel.index("USED-FOR")).tolist():
                edges.append(tuple(n + k for k in (*spans[ids[i]], *spans[ids[j]])))
            n += len(s)
        return entities, edges
