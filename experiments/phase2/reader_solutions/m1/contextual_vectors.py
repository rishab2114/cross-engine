"""Local frozen token features. Only the token arrays enter this module."""

import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


def fingerprint(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


def filehash(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Context:
    def __init__(self, model, tokenizer, folder):
        self.hashes = [filehash(p) for p in (model, tokenizer)]
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(model), opt, providers=["CPUExecutionProvider"]
        )
        self.tokenizer = Tokenizer.from_file(str(tokenizer))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()

    def encode(self, sentences):
        key = fingerprint(["first-piece-v1", self.hashes, sentences])
        path = self.folder / (key + ".npz")
        if not path.exists():
            vectors = []
            for words in sentences:
                enc = self.tokenizer.encode(words, is_pretokenized=True)
                if len(enc.ids) > 512:
                    if len(words) < 2:
                        raise ValueError("Single token exceeds encoder budget")
                    split = len(words) // 2
                    vectors.append(self.encode([words[:split], words[split:]]))
                    continue
                feeds = {
                    name: np.array([getattr(enc, field)], dtype=np.int64)
                    for name, field in [
                        ("input_ids", "ids"),
                        ("attention_mask", "attention_mask"),
                        ("token_type_ids", "type_ids"),
                    ]
                }
                features = self.session.run(None, feeds)[0][0]
                indices = [
                    i
                    for i, w in enumerate(enc.word_ids)
                    if w is not None and (not i or enc.word_ids[i - 1] != w)
                ]
                if len(indices) != len(words):
                    raise ValueError("Tokenizer alignment error")
                vectors.append(features[indices])
            result = np.vstack(vectors)
            np.savez(
                path,
                x=result,
                key=key,
                checksum=hashlib.sha256(result.tobytes()).hexdigest(),
            )
        with np.load(path, allow_pickle=False) as saved:
            x = saved["x"]
            if (
                saved["key"].item() != key
                or len(x) != sum(map(len, sentences))
                or saved["checksum"].item() != hashlib.sha256(x.tobytes()).hexdigest()
            ):
                raise ValueError("Cache mismatch")
            return x


if __name__ == "__main__":
    import sys

    ctx = Context(*sys.argv[1:4])
    for path in sys.argv[4:]:
        with open(path) as f:
            print(
                path,
                sum(len(ctx.encode(json.loads(line)["sentences"])) for line in f),
                flush=True,
            )
