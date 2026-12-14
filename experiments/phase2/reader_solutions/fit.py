import json
import pickle
import sys
from pathlib import Path

from contextual_vectors import Context
from reader import Reader

if __name__ == "__main__":
    train, model, tokenizer, cache, output = sys.argv[1:]
    docs = list(map(json.loads, Path(train).read_text().splitlines()))
    reader = Reader(docs, Context(model, tokenizer, cache))
    reader.ctx = None
    with open(output, "xb") as f:
        pickle.dump(reader, f)
