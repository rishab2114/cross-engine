"""Pass the authorized 59-work JSON to reproduce. Emits no source text."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase2/atom_trials"))
from run import Library, SELF, unique, digest
from portfolio import proposals


def run(path):
    papers = list(unique(json.loads(path.read_text())))
    lib = Library(papers)
    typed = lib.compose(SELF, True, seed=13)
    free = lib.compose(SELF, False, seed=14)
    matched = lib.compose(SELF, False, seed=13)

    def agreement(other):
        pairs = [(x, y) for x, y in zip(typed, other, strict=True)
                 if x["operator"] in ("transfer", "serendipity")]
        return sum(x["path"] == y["path"] for x, y in pairs)

    arms = {"typed": {"paths": typed}, "free": {"paths": free}}
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "user.revised").write_text(json.dumps({"questions": {SELF: {"arms": arms}}}))
        (folder / "user.bound").write_text("".join(json.dumps(a) + "\n" for a in lib.atoms))
        rows = list(proposals(folder, "user"))
    return dict(input_hash=digest(papers), works=len(papers), atoms=len(lib.atoms),
                records=len(rows), ordered_paths=len({tuple(p["path"]) for p in typed + free}),
                hypothesis_strings=len({p["hypothesis"] for p in rows}),
                prediction_strings=len({p["prediction"] for p in rows}),
                open_paths_per_arm=sum(p["operator"] in ("transfer", "serendipity") for p in typed),
                open_paths_equal_at_cli_seeds=agreement(free),
                open_paths_equal_at_matched_seed=agreement(matched))


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
