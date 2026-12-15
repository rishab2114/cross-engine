"""Pre-registered analysis. Rebuilds every number in results/ from committed outputs.

    python -m discovery.analysis --set main
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

from . import llm
from .budget import Ledger
from .study import DATA, METHODS, RESULTS, SHORTLIST, collect_judgments, jload, read_jsonl

ALPHA = 0.05
PRIMARY = ("G", "R")                     # practical workflow comparison
KEY_SECONDARY = [("G", "P"), ("G", "RN")]  # path-ranking ablation; comparison under a shared filter
OTHER_SECONDARY = [("G", "B"), ("R", "B"), ("RN", "B")]
BOOT = 10_000
SEED = 11


def per_question_rates(rows, qids, metric="hit"):
    """Hit rate per (question, method) with a fixed denominator of SHORTLIST slots."""
    rate = {m: {} for m in METHODS}
    for q in qids:
        for m in METHODS:
            rs = [r for r in rows if r["qid"] == q and r["method"] == m]
            rate[m][q] = sum(1 for r in rs if r.get(metric) is True) / SHORTLIST
    return rate


def paired_test(x: np.ndarray, y: np.ndarray) -> dict:
    d = x - y
    rng = np.random.default_rng(SEED)
    boots = rng.choice(d, size=(BOOT, len(d)), replace=True).mean(1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    nz = d[d != 0]
    if len(nz) == 0:
        p, rbc = 1.0, 0.0
    else:
        res = stats.wilcoxon(x, y, zero_method="pratt", alternative="two-sided")
        p = float(res.pvalue)
        ranks = stats.rankdata(np.abs(nz))
        rbc = float((ranks[nz > 0].sum() - ranks[nz < 0].sum()) / ranks.sum())
    return {"mean_a": float(x.mean()), "mean_b": float(y.mean()), "mean_diff": float(d.mean()),
            "ci95": [float(lo), float(hi)], "p": p, "rank_biserial": rbc,
            "n_questions": int(len(d)), "n_nonzero": int(len(nz)),
            "wins_a": int((d > 0).sum()), "wins_b": int((d < 0).sum()), "ties": int((d == 0).sum())}


def integer_count_sensitivity(arr: dict, qids: list) -> dict:
    """Amendment 8 sensitivity (declared before unblinding). The registered paired_test ranks float
    rate differences, and binary rounding can split equal absolute differences into different ranks.
    Hits per question are integers over the fixed SHORTLIST denominator, so integer counts keep the
    same estimand exactly. Same Pratt zero handling, same Holm family; the primary result is unchanged."""
    counts = {m: np.rint(arr[m] * SHORTLIST).astype(int) for m in arr}
    for m in arr:
        if not np.allclose(counts[m], arr[m] * SHORTLIST, atol=1e-9):
            raise ValueError(f"rates for {m} are not integer counts over SHORTLIST")

    def one(a, b):
        x, y = counts[a], counts[b]
        d = x - y
        nz = d[d != 0]
        if len(nz) == 0:
            return {"p": 1.0, "rank_biserial": 0.0, "n_nonzero": 0}
        p = float(stats.wilcoxon(x, y, zero_method="pratt", alternative="two-sided").pvalue)
        ranks = stats.rankdata(np.abs(nz))
        return {"p": p, "rank_biserial": float((ranks[nz > 0].sum() - ranks[nz < 0].sum()) / ranks.sum()),
                "n_nonzero": int(len(nz))}

    out = {f"{a}_vs_{b}": one(a, b) for a, b in [PRIMARY, *KEY_SECONDARY]}
    fam = {f"{a}_vs_{b}": one(a, b) for a, b in OTHER_SECONDARY}
    for (k, t), pa in zip(fam.items(), holm([t["p"] for t in fam.values()])):
        t["p_holm"] = pa
    out.update(fam)
    return out


def sensitivity_decisions(primary: dict, key: dict, others: dict, sens: dict) -> dict:
    """Compare significance decisions between the registered test and the integer-count sensitivity."""
    reg = {f"{PRIMARY[0]}_vs_{PRIMARY[1]}": primary, **key, **others}
    res = {}
    for k, t in reg.items():
        pr = t.get("p_holm", t["p"]); ps = sens[k].get("p_holm", sens[k]["p"])
        res[k] = {"registered_significant": pr < ALPHA, "integer_count_significant": ps < ALPHA,
                  "decision_changes": (pr < ALPHA) != (ps < ALPHA)}
    return {"by_comparison": res, "any_decision_change": any(v["decision_changes"] for v in res.values()),
            "rule": "Registered result stands; any change is reported as primary_conclusion_not_robust (Amendment 8)."}


def holm(ps: list[float]) -> list[float]:
    order = np.argsort(ps)
    adj = [0.0] * len(ps)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def verdict(t: dict, a: str, b: str) -> str:
    if t["p"] < ALPHA:
        return f"{a} beats {b}" if t["mean_diff"] > 0 else f"{b} beats {a}"
    return "no detectable difference"


def _complete_mean(rows, key):
    values = [r.get(key) for r in rows]
    return float(np.mean(values)) if values and None not in values else None


def descriptives(rows, engine_df=None):
    out = {}
    for m in METHODS:
        rs = [r for r in rows if r["method"] == m]
        n = len(rs)
        if not n:
            continue
        pre = [r for r in rs if r.get("pre2020_match") is True]
        noearlier = [r for r in rs if r.get("pre2020_match") is False]
        post_any = [r for r in rs if r.get("post2019_match") is True]
        hits = [r for r in rs if r.get("hit") is True]
        cross = [r for r in rs if r.get("cross_field") is True]
        within = [r for r in rs if r.get("cross_field") is False]
        concepts = [c for r in rs for c in (r["a"], r["b"]) if c]
        pop = [math.log(engine_df[c]) for c in concepts if engine_df and c in engine_df]
        out[m] = {
            "n_ideas": n,
            "mean_ideas_per_question": n / len({r["qid"] for r in rs}),
            "shortlist_fill_rate": n / (SHORTLIST * len({r["qid"] for r in rs})),
            "share_with_graph_path": (sum(1 for r in rs if r.get("has_path")) / n) if m in ("G", "P") else None,
            "share_studied_by_2019": len(pre) / n,
            "share_no_earlier_match": len(noearlier) / n,
            "share_later_match_any": len(post_any) / n,
            "hit_share_of_ideas": len(hits) / n,
            "hit_rate_among_no_earlier_match": (sum(1 for r in noearlier if r.get("hit")) / len(noearlier)) if noearlier else None,
            "share_cooccur_zero_in_corpus": sum(1 for r in rs if r.get("cooccur_pre2020") == 0) / n,
            "share_unmapped_concepts": sum(1 for r in rs if not (r["a"] and r["b"])) / n,
            "mean_log_concept_freq_pre2020": float(np.mean(pop)) if pop else None,
            "share_cross_field": len(cross) / n,
            "hit_rate_cross_field": (sum(1 for r in cross if r.get("hit")) / len(cross)) if cross else None,
            "hit_rate_within_field": (sum(1 for r in within if r.get("hit")) / len(within)) if within else None,
            "distinct_concepts_per_idea": len(set(concepts)) / max(1, n),
            "mean_post2019_comention_count": _complete_mean(rs, "post2019_count"),
            "mean_pre2020_comention_count": _complete_mean(rs, "pre2020_count"),
        }
    return out


def judge_agreement() -> dict | None:
    j1, j2 = collect_judgments("judge"), collect_judgments("judge2")
    pairs = [(j1[k][w]["match"], j2[k][w]["match"]) for k in j2 for w in j2[k] if k in j1 and w in j1[k]]
    if not pairs:
        return None
    agree = sum(1 for a, b in pairs if bool(a) == bool(b))
    a = np.array([bool(x) for x, _ in pairs]); b = np.array([bool(y) for _, y in pairs])
    po = agree / len(pairs)
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    return {"n": len(pairs), "agreement": po, "cohen_kappa": float(kappa)}


def leakage(rows) -> dict | None:
    d = llm.JOBS / "leak_out"
    if not d.exists():
        return None
    ans = {}
    for p in d.glob("*.json"):
        for a in llm.parse_json(p.read_text())["answers"]:
            ans[a["item_id"]] = a
    if not ans:
        return None
    truth = {}
    for r in rows:
        if r.get("pair_key") and r["method"] != "B" and r.get("hit") is not None:
            truth[r["pair_key"]] = (r["pre2020_match"], r["post2019_match"])
    res = {}
    for i, key in enumerate(["before_2020", "in_2020_2024"]):
        tp = fp = fn = tn = unsure = unknown = 0
        for k, t in truth.items():
            if k not in ans:
                continue
            if t[i] is None:
                unknown += 1
                continue
            g = ans[k][key]
            if g == "unsure":
                unsure += 1
                continue
            y, pred = t[i], g == "yes"
            tp += y and pred; fp += (not y) and pred; fn += y and not pred; tn += (not y) and not pred
        n = tp + fp + fn + tn
        res[key] = {"n_answered": n, "n_unsure": unsure, "n_unknown_truth": unknown, "accuracy": (tp + tn) / n if n else None,
                    "recall_of_true_matches": tp / (tp + fn) if tp + fn else None,
                    "precision": tp / (tp + fp) if tp + fp else None,
                    "base_rate_true": (tp + fn) / n if n else None}
    # Among hits specifically: did the model 'know' about the later study?
    hits = [k for k, t in truth.items() if t == (False, True) and k in ans]
    res["hits_model_says_studied_2020_2024"] = (
        sum(1 for k in hits if ans[k]["in_2020_2024"] == "yes") / len(hits) if hits else None)
    res["n_hits_probed"] = len(hits)
    return res


def citation_accuracy() -> dict | None:
    d = llm.JOBS / "cite_out"
    if not d.exists():
        return None
    meta = {}
    for p in (llm.JOBS / "cite").glob("*.json"):
        meta.update(llm.read_meta("cite", p.stem)["methods"])
    by = defaultdict(lambda: defaultdict(int))
    for p in d.glob("*.json"):
        for j in llm.parse_json(p.read_text())["judgments"]:
            m = meta.get(j["item_id"])
            if m:
                by[m][j["supported"]] += 1
    return {m: {k: v / sum(c.values()) for k, v in c.items()} | {"n": sum(c.values())} for m, c in by.items()}


def cost() -> dict:
    led = Ledger(DATA / "budget_ledger.json")
    s = led.summary()
    setup_path = DATA / "setup_cost.json"
    if setup_path.exists():
        s["_setup"] = jload(setup_path)
    return s


def figures(rates, qids, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rng = np.random.default_rng(SEED)
    means, los, his = [], [], []
    for m in METHODS:
        x = np.array([rates[m][q] for q in qids])
        b = rng.choice(x, size=(BOOT, len(x)), replace=True).mean(1)
        means.append(x.mean()); los.append(x.mean() - np.percentile(b, 2.5)); his.append(np.percentile(b, 97.5) - x.mean())
    labels = {"G": "Graph paths", "P": "Pairwise graph", "R": "Retrieval +\nbrainstorm",
              "RN": "Retrieval +\nnovelty filter", "B": "Popularity\n(no LLM)"}
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar([labels[m] for m in METHODS], means, yerr=[los, his], capsize=4, color="#4C72B0")
    ax.set_ylabel("Retrospective match rate (of 10 slots)")
    ax.set_title("No earlier match found, later match found (2020–2024)")
    fig.tight_layout(); fig.savefig(out / "hit_rate_by_method.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    for a, b, col in [("G", "R", "#C44E52"), ("G", "RN", "#55A868")]:
        d = np.array([rates[a][q] - rates[b][q] for q in qids])
        ax.scatter(range(len(d)), sorted(d), s=14, label=f"{a} − {b}", color=col)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xlabel("Questions (sorted by difference)"); ax.set_ylabel("Difference in retrospective match rate")
    ax.legend(); fig.tight_layout(); fig.savefig(out / "paired_differences.png", dpi=150); plt.close(fig)


class IncompleteLabels(RuntimeError):
    pass


def validate_labels(ideas, rows):
    """A matching row count alone cannot bind a label to the generated idea."""
    def key(row):
        return row.get("qid"), row.get("method"), row.get("rank")

    expected = {key(r): r for r in ideas}
    if not ideas or len(expected) != len(ideas) or len(rows) != len(ideas):
        raise IncompleteLabels("Invalid generation or label inventory")
    for row in rows:
        original = expected.pop(key(row), None)
        if original is None or any(k not in row or row[k] != v for k, v in original.items()):
            raise IncompleteLabels("Duplicate, unexpected or altered generated idea")
        if type(row.get("hit")) is not bool:
            raise IncompleteLabels("Final hit must be a boolean")


def run(qset: str = "main", suffix: str = "", provisional: bool = False) -> dict:
    """Final analysis. Refuses unjudged ideas (review finding C06) unless provisional=True, in which case
    the whole output is stamped provisional. Empty planned shortlist slots are not unjudged ideas."""
    prov_path = DATA / f"labelled_{qset}{suffix}_PROVISIONAL.jsonl"
    rows = read_jsonl(prov_path if provisional and qset == "main" and prov_path.exists()
                      else DATA / f"labelled_{qset}{suffix}.jsonl")
    if qset == "main" and not provisional:
        # Codex audit P1: never report an absent, partial or stale main-run input as complete
        from .main_run import IncompleteGeneration, require_complete_generation
        man = require_complete_generation()
        if len(rows) != man["n_ideas"]:
            raise IncompleteGeneration(f"labelled file has {len(rows)} ideas; the generation manifest has {man['n_ideas']}")
        validate_labels(read_jsonl(DATA / "ideas_main.jsonl"), rows)
    qids = [q["qid"] for q in jload(DATA / "questions.json")[qset]]
    unjudged = sum(1 for r in rows if r.get("hit") is None)
    if unjudged and not provisional:
        raise IncompleteLabels(f"{unjudged} of {len(rows)} ideas are unjudged; finish adjudication or pass --provisional")
    try:
        from .engine import Engine
        df = Engine.load().graph.df
    except Exception:
        df = None
    rates = per_question_rates(rows, qids)
    arr = {m: np.array([rates[m][q] for q in qids]) for m in METHODS}
    primary = paired_test(arr[PRIMARY[0]], arr[PRIMARY[1]])
    primary["verdict"] = verdict(primary, *PRIMARY)
    key = {}
    for a, b in KEY_SECONDARY:
        t = paired_test(arr[a], arr[b])
        t["verdict"] = verdict(t, a, b)
        key[f"{a}_vs_{b}"] = t
    others = {f"{a}_vs_{b}": paired_test(arr[a], arr[b]) for a, b in OTHER_SECONDARY}
    adj = holm([t["p"] for t in others.values()])
    for (k, t), pa in zip(others.items(), adj):
        t["p_holm"] = pa
        a, b = k.split("_vs_")
        t["verdict"] = verdict({**t, "p": pa}, a, b)
    int_sens = integer_count_sensitivity(arr, qids)
    by_field = {}
    for f in ("econ", "tran"):
        fq = [q for q in qids if q.startswith(f)]
        by_field[f] = {f"{a}_vs_{b}": paired_test(np.array([rates[a][q] for q in fq]),
                                                  np.array([rates[b][q] for q in fq]))
                       for a, b in [PRIMARY, *KEY_SECONDARY]}
    out = {
        "qset": qset, "n_ideas": len(rows), "n_unjudged": unjudged,
        "status": "PROVISIONAL: completeness not certified" if provisional else "complete",
        "outcome_note": ("Pair-level retrospective match: a later paper explicitly studies the A-B link. It does not "
                         "show that the generated hypothesis was tested; see the hypothesis-level analysis."),
        "mean_hit_rate": {m: float(arr[m].mean()) for m in METHODS},
        "outcome_name": "retrospective match rate", "primary_G_vs_R": primary, "key_secondary": key, "other_secondary": others,
        "integer_count_sensitivity": int_sens,
        "integer_count_decisions": sensitivity_decisions(primary, key, others, int_sens),
        "by_field": by_field, "descriptives": descriptives(rows, df),
        "judge_agreement": judge_agreement() if qset == "pilot" else None, "leakage": leakage(rows),
        "citation_accuracy": citation_accuracy(), "cost": cost(),
        "per_question": {m: rates[m] for m in METHODS},
    }
    try:
        from . import controls
        if qset == "pilot" and (DATA / "controls.json").exists():
            out["control_recall"] = controls.recall(collect_judgments("judge"))
    except Exception as exc:  # controls exist only for the pilot
        out["control_recall_error"] = str(exc)
    sa = RESULTS / "search_audit.json"
    if qset == "pilot" and sa.exists():
        out["search_audit"] = jload(sa)
    RESULTS.mkdir(exist_ok=True)
    name = f"analysis_{qset}{suffix}{'_PROVISIONAL' if provisional else ''}.json"
    (RESULTS / name).write_text(json.dumps(out, indent=1))
    if qset == "main" and not provisional:
        destination = RESULTS / f"figures{suffix}" if suffix else RESULTS
        destination.mkdir(exist_ok=True)
        figures(rates, qids, destination)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="main")
    ap.add_argument("--suffix", default="")
    ap.add_argument("--provisional", action="store_true", help="allow unjudged ideas; output is stamped provisional")
    a = ap.parse_args()
    res = run(a.set, a.suffix, a.provisional)
    print(json.dumps({k: res[k] for k in ["mean_hit_rate", "primary_G_vs_R", "key_secondary"]}, indent=1))
