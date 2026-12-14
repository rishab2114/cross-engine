"""Offline development diagnostics. Run from the repository with PYTHONPATH=src."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.sparse import save_npz
from discovery.analysis import paired_test

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "phase2/atom_trials"), str(root / "audit_dec12")]
from discover import Library, unique
from index import Index
from signed_rank import count_contrast


def probe():
    papers = [
        dict(id="A", title="Optical calibration", keywords=["telescope"],
             abstract=["Alpha observations.", "Beta observations.", "Gamma observations."],
             pred_labels=["method_label", "result_label", "background_label"]),
        dict(id="B", title="Optical sensors", abstract=["Using a sensor improves precision."]),
        dict(id="C", title="Field study", abstract=["Our goal is accurate prediction."]),
    ]
    lib = Library(papers)
    ix = Index(papers)
    result = dict(
        paper_method=ix.records[0]["spans"]["method"],
        atom_method="method" in lib.atoms[0]["roles"],
        keyword_hits=[r["id"] for r in ix.search("telescope", "concept")],
        concept_top3=[a["work"] for a, _ in lib.search("optical", "concept", 3)],
    )
    with TemporaryDirectory() as folder:
        saved = Path(folder) / "index"
        ix.save(saved)
        result["before_swap"] = ix.search("sensor", "method")[0]["id"]
        save_npz(saved / "method.npz", ix.matrices["method"][[1, 0, 2]])
        try:
            result["after_swap"] = Index.load(saved).search("sensor", "method")[0]["id"]
        except ValueError as exc:
            if "integrity" not in str(exc):
                raise
            result["after_swap"] = "rejected"
    # A rejected bridge row joins two otherwise distinct records.
    bridge = dict(papers[1], id="A")
    result["accepted_ab"] = [p["id"] for p in unique(papers[:2])]
    result["accepted_a_bridge_b"] = [p["id"] for p in unique([papers[0], bridge, papers[1]])]

    def sample(graph, seed, query="optical"):
        return [p["path"] for p in lib.compose(query, graph, seed=seed, size=2)]

    result["pairs_same_seed_equal"] = sample(True, 13) == sample(False, 13)
    result["pairs_different_seeds_equal"] = sample(True, 13) == sample(False, 14)
    result["oov_queries_equal"] = sample(True, 13, "volcano") == sample(True, 13, "insurance")
    x, y = np.repeat([.4, .2], 20), np.full(40, .3)
    result["balanced_float_p"] = paired_test(x, y)["p"]
    result["balanced_count_p"] = count_contrast(x, y)["p"]
    return result


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
