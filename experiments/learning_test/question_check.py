"""Side check after test 6 (not a pass mark): is the unchanged engine misled by the wording of the standard question?
Same engine, same cases, but the question is only the topic's name."""
import gc, json, multiprocessing, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).parent)]
import engine_check as ec, test3
if __name__ == "__main__":
    R = test3.load_json(ec.OUT / "final_engine_rows.json.gz")[:120]; ec.E = ec.load(ec.test4.CUT); ec.Q = "{}"; gc.freeze()
    with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("fork")) as ex:
        N = list(ex.map(ec.one, R))
    o = {}
    for k, X in (("standard question", R), ("topic name only", N)):
        p = [tuple(x) for r in X for x in r["G"]["pairs"]]; c = max(sum(q in map(tuple, r["G"]["pairs"]) for r in X) for q in set(p))
        o[k] = {"cases": len(X), "pairs": len(p), "distinct_pairs": len(set(p)), "most_repeated_pair_in_cases": c, "pairs_naming_the_topic": float(np.mean([r["a"] in x for r in X for x in r["G"]["pairs"]])),
                "partner_in_pool": float(np.mean([r["b_in_pool"] for r in X])), "exact": sum(r["G"]["exact"] for r in X), "win_G": float(np.mean([r["win"]["G"] for r in X])), "win_G_without_pool": float(np.mean([r["win"]["G_without_pool"] for r in X]))}
    (ec.OUT / "question_check.json").write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))
