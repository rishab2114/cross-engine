"""Combine disjoint execution shards after checking the model and variant plan."""
import argparse
import json
from pathlib import Path

from run import ARMS, PAIRS, make_prompt, parse, review_packet, save


def merge(sources, directories):
    metadata = [json.loads((folder / "model.json").read_text()) for folder in directories]
    if any(model != metadata[0] for model in metadata):
        raise ValueError("Shards used different model weights")
    expected = {(pair, arm) for pair in PAIRS for arm in ARMS}
    records = {}
    for folder in directories:
        for file in sorted(folder.glob("trial-*.json")):
            row = json.loads(file.read_text())
            variant = tuple(row["pair"]), row["arm"]
            if variant not in expected or variant in records:
                raise ValueError(f"Invalid or duplicate trial {variant}")
            _, reference = make_prompt(sources, *variant[0], variant[1])
            if row["prompt"] != reference or row["parsed"] != parse(row["response"]):
                raise ValueError(f"Prompt or output drift in {file}")
            records[variant] = row
    missing = expected - records.keys()
    if missing:
        raise ValueError(f"Missing trials: {sorted(missing)}")
    return metadata[0], [records[v] for v in sorted(records)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("shards", type=Path, nargs="+")
    args = parser.parse_args()
    sources = json.loads(args.sources.read_text())
    model, records = merge(sources, args.shards)
    packet, key = review_packet(sources, records)
    args.output.mkdir()
    save(args.output / "model.json", model)
    save(args.output / "results.json", records)
    save(args.output / "review-packet.json", packet)
    save(args.output / "review-key.json", key)
