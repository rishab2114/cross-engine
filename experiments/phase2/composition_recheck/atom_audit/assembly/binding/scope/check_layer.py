"""Score the exact deployment configurations in isolation."""

import sys
from pathlib import Path

from assembly import save
from interfaces import load

from bench import score
from deploy import overlay
from revised import setup


def layer(state, row, v, threshold):
    base, union, prior, expanded, added, bounded = overlay(state, row, v, threshold)
    yield "prior_base", base, prior
    yield "bounded", union, bounded
    yield "preserved", union, prior | expanded | added
    yield "no_sharing", union, prior | expanded
    yield "prior_plus_shared", union, prior | added


if __name__ == "__main__":
    cache, training, models, cnn, calibration, out, *paths = map(Path, sys.argv[1:])
    state, seen = setup(cache, training, models, cnn)
    threshold = load(calibration)["selected"]
    out.mkdir()
    for p in paths:
        save(out / (p.stem + ".json"), score(state, seen, p, cache, threshold, layer))
