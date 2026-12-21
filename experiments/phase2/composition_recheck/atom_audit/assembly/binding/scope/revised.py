"""Second exploratory arm. Re-encode both arguments and predicates, retaining alternative scopes."""

import sys
from pathlib import Path

from assembly import save
from interfaces import load
from learner import extract, readers

from bench import init, score
from phrases import predict, select
from scope_links import infer
from token_model import decode


def alternatives(state, row, v, threshold):
    crf, encoder, linker, args, context = state
    base = set(extract(crf, row))
    dense = decode(context, row, v)
    old = infer(row, sorted(base), linker, args)
    yield "prior_base", base, old["base"]
    contextual = {x for x in base if x[0] not in context} | dense
    extra = select(predict(encoder, v), threshold)
    union = contextual | extra | {x for x in base if x[0] == "qualifier"}
    for label, items in [("cnn", contextual), ("union", union)]:
        preds = infer(row, sorted(items), linker, args)
        yield label, items, preds["base"]
        yield label + "_coordinated", items, preds["base"] | preds["scoped"]
        yield label + "_bounded", items, preds["scoped"]


def setup(cache, training, models, cnn):
    state, seen = init(training, cache, models)
    return (*state, readers(cnn)), seen


if __name__ == "__main__":
    cache, training, models, cnn, calibration, out, *paths = map(Path, sys.argv[1:])
    state, seen = setup(cache, training, models, cnn)
    threshold = load(calibration)["selected"]
    out.mkdir()
    for p in paths:
        results = score(state, seen, p, cache, threshold, alternatives)
        save(out / (p.stem + ".json"), results)
        for task, stats in results["tasks"].items():
            print(
                p.stem,
                task,
                [(k, round(v["f1"] or 0, 3)) for k, v in stats.items() if "f1" in v],
                flush=True,
            )
