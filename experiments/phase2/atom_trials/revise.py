"""Recompute composition after role audit, leaving the other arms untouched."""

from run import packet, proxy, historical, unique, Library, digest
import sys
from pathlib import Path
import json
from time import perf_counter


def revise(papers, folder, label, later=None):
    old = json.loads((folder / (label + ".json")).read_text())
    assert old["input_hash"] == digest(papers)
    lib = Library(papers, legacy=True)
    atoms = folder / (label + ".atoms")
    with atoms.with_suffix(".bound").open("w") as f:
        for a in lib.atoms:
            print(json.dumps(a), file=f)
    for q, v in old["questions"].items():
        for arm in ("typed", "free"):
            t = perf_counter()
            paths = lib.benchmark_compose(q, arm == "typed")
            pk = packet(lib, paths[0] if paths else {})
            v["arms"][arm] = dict(
                paths=paths, packet=pk, selection_s=perf_counter() - t
            )
            if later and pk["sources"]:
                pk["proxy"] = proxy(lib, later, q, pk["sources"])
    (folder / (label + ".revised")).write_text(json.dumps(old, indent=2))


if __name__ == "__main__":
    csf, self_path, folder = sys.argv[1:]
    revise(list(unique(json.load(open(self_path)), legacy=True)), Path(folder), "self")
    old, later = historical(csf)
    revise(old, Path(folder), "history", later)
