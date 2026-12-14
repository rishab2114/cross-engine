"""Replay the actual CLI with and without review, publishing only aggregate counts."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

folder = Path(__file__).resolve().parents[1] / "phase2/atom_trials"
sys.path.insert(0, str(folder))
from run import SELF, digest, unique


def replay(path):
    papers = list(unique(json.loads(path.read_text())))
    if digest(papers) != json.loads((folder / "receipt.json").read_text())["self"]["input_hash"]:
        raise ValueError("Unexpected input snapshot")

    def generate(*flags):
        raw = subprocess.check_output([sys.executable, str(folder / "cli.py"), path, SELF, *flags])
        return [json.loads(line) for line in raw.splitlines()]

    rows = generate()
    annotated = generate("--direction")
    ids = [row["candidate_id"] for row in rows]
    if not rows or len(set(ids)) != len(ids):
        raise ValueError("Expected unique proposal IDs")

    def core(row):
        return {k: v for k, v in row.items() if k not in {"direction_check", "evidence_status"}}

    if list(map(core, rows)) != list(map(core, annotated)):
        raise ValueError("Review changed proposal content or order")

    def paths(arm):
        return [(r["operator"], r["sources"]) for r in rows
                if r["arm"] == arm and r["scoring"] == "shared_sampling"]

    if not paths("typed") or paths("typed") != paths("free"):
        raise ValueError("Unpaired exploration")

    return dict(input_hash=digest(papers), works=len(papers), records=len(ids),
                ordered_ids_sha256=sha256(json.dumps(ids).encode()).hexdigest(),
                paired_open_per_arm=len(paths("typed")), identical_except_annotations=True,
                direction=Counter(r["direction_check"]["status"] for r in annotated if "direction_check" in r),
                ordered_paths=len({tuple((a["version"], a["position"]) for a in r["sources"]) for r in rows}),
                hypothesis_strings=len({r["hypothesis"] for r in rows}),
                prediction_strings=len({r["prediction"] for r in rows}))


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]).resolve()), indent=2))
