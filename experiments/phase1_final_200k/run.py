"""Isolated Phase 1 scale/breadth diagnostic. No change to the frozen study.

Run from the existing checkout with its original corpus and a free OpenAlex key.
See README.md. Uses the current, unmodified Engine and candidate generators.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import time
from collections import Counter
from pathlib import Path

from discovery import corpus as old, openalex as oa
from discovery.engine import Engine
from discovery.methods import candidates as cand

FIELDS = {
    "biology": 11, "humanities": 12, "genetics": 13, "business": 14,
    "chemistry": 16, "computer_science": 17, "decision_sciences": 18,
    "engineering": 22, "environment": 23, "mathematics": 26,
    "medicine": 27, "neuroscience": 28, "physics": 31, "psychology": 32,
}
QUESTIONS = {
    "biology": "How do heterogeneous populations adapt to repeated environmental disturbances?",
    "humanities": "How do institutional memory and cultural transmission influence the persistence of social norms?",
    "genetics": "How do interactions among inherited and environmental factors affect variability in phenotypes?",
    "business": "How do organizational information flows affect adaptation under market uncertainty?",
    "chemistry": "How do competing pathways and feedback influence selectivity in reaction networks?",
    "computer_science": "How can distributed learning systems adapt under changing data distributions?",
    "decision_sciences": "How can sequential decisions remain robust when uncertainty and constraints change?",
    "engineering": "How do interacting component failures propagate through complex engineered systems?",
    "environment": "How do ecological and human feedback mechanisms affect resilience to environmental shocks?",
    "mathematics": "What structures help characterize stability in coupled nonlinear dynamical systems?",
    "medicine": "How does heterogeneity in patient populations affect the reliability of treatment effect estimates?",
    "neuroscience": "How do adaptation and network connectivity influence responses to changing stimuli?",
    "physics": "How do interactions among components influence emergent transitions in complex systems?",
    "psychology": "How do feedback and uncertainty influence learning and collective decision making?",
}
BASE_HASH = "fdc748c33178e43256c2eb636044493da68197e5a3bae2d4ce6c0d79b0551763"
BASE_N, TARGET = 60000, 200000
END_YEAR = 2025
CORPUS_VERSION = "200k-2000-2025-v2"

def strata():
    """Exactly 126k new-domain papers and 14k recent original-domain papers."""
    for name, field in FIELDS.items():
        years = list(range(2000, END_YEAR + 1))
        q, rem = divmod(9000, len(years))
        for i, year in enumerate(years):
            yield name, f"primary_topic.field.id:{field}", year, q + (i >= len(years) - rem)
    for name, filt in old.FIELDS.items():
        years = list(range(2020, END_YEAR + 1))
        q, rem = divmod(7000, len(years))
        for i, year in enumerate(years):
            yield name, filt, year, q + (i >= len(years) - rem)
BASE_COMMIT = "eaa9781a45d556e7287458f101e4d2127a41d5eb"
SEED = 20261210

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def read_rows(path):
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]

def atomic_json(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)

def atomic_rows(path, rows):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    tmp.replace(path)

def original(path):
    if digest(path) != BASE_HASH:
        raise ValueError("Original corpus SHA256 differs from frozen Study 1 manifest; do not silently rebuild it.")
    rows = read_rows(path)
    if len(rows) != BASE_N or len({r["id"] for r in rows}) != BASE_N:
        raise ValueError("Original corpus count or identity mismatch")
    return rows

def validate_shard(rows, name, year, seen, quota):
    ids = {r["id"] for r in rows}
    if (len(rows) != quota or len(ids) != quota or ids & seen or
        any(r["field"] != name or r["year"] != year or not r["abstract"] for r in rows)):
        raise ValueError(f"Invalid or overlapping shard {name}/{year}")
    return ids

def acquire(base_path, out):
    rows = original(base_path)
    seen = {r["id"] for r in rows}
    key = os.environ.get("OPENALEX_API_KEY")
    shards = out / "shards"
    shards.mkdir(exist_ok=True)
    # The repo client's cost ledger and $0.90/day limit remain active.
    # Do not run concurrent clients on the same account near the cap.
    for name, field_filter, year, quota in strata():
        field = int(field_filter.rsplit(":", 1)[-1])
        path = shards / f"{name}-{year}.jsonl"
        if path.exists():
            part = read_rows(path)
        else:
            if not key:
                raise RuntimeError("Set OPENALEX_API_KEY to an existing free account key; no paid requests authorized.")
            part, local = [], set()
            for retry in range(4):
                n = max(800, quota + 300)
                filt = f"{field_filter},publication_year:{year},{old.BASE_FILTER}"
                seed = SEED + field * 10000 + year + retry * 1000000
                for page in range(1, (n + 99) // 100 + 1):
                    data = oa.get("works", {"filter": filt, "sample": n, "seed": seed,
                        "per_page": 100, "page": page, "select": oa.WORK_SELECT, "api_key": key})
                    for w in data.get("results", []):
                        rec = old.slim(w, name)
                        if (rec["id"] in seen or rec["id"] in local or not rec["abstract"] or
                            rec["year"] != year):
                            continue
                        part.append(rec)
                        local.add(rec["id"])
                        if len(part) == quota:
                            break
                    if len(part) == quota or not data.get("results"):
                        break
                if len(part) == quota:
                    break
            validate_shard(part, name, year, seen, quota)
            atomic_rows(path, part)
        seen.update(validate_shard(part, name, year, seen, quota))
        rows.extend(part)
        print(name, year, len(rows), flush=True)
    if len(rows) != TARGET or len(seen) != TARGET:
        raise ValueError("Corpus incomplete; no benchmark permitted")
    expanded = out / "corpus_200k.jsonl"
    atomic_rows(expanded, rows)
    atomic_json(out / "manifest.json", {"base_sha256": BASE_HASH, "base_commit": BASE_COMMIT,
        "expanded_sha256": digest(expanded), "total": len(rows), "field_counts": dict(Counter(r["field"] for r in rows)),
        "year_counts": dict(Counter(r["year"] for r in rows)), "seed": SEED,
        "fields": FIELDS, "original_fields": old.FIELDS, "corpus_version": CORPUS_VERSION,
        "publication_years": [2000, END_YEAR], "source": "OpenAlex titles/abstracts, 2000-2025, current metadata",
        "shards": {p.name: digest(p) for p in sorted(shards.glob("*.jsonl"))}})
    return expanded

def questions():
    p = old.DATA / "questions.json"
    # Use the original study's loader to preserve question selection.
    from discovery import study
    qs = list(study.questions("main"))
    if len(qs) != 40:
        raise ValueError(f"Expected 40 original questions, got {len(qs)}")
    return qs + [{"qid": "breadth_" + k, "text": v, "field": k} for k,v in QUESTIONS.items()]

def jaccard(a,b):
    a,b = set(a),set(b)
    return len(a & b) / len(a | b) if a | b else 1.0

def pair_set(r):
    return {tuple(sorted((p["a"],p["b"]))) for p in r["pairs"]}

def run_one(rows, label, out, qs, source_hash):
    dest = out / f"{label}_results.json"
    config = {"source_hash": source_hash, "base_commit": BASE_COMMIT, "questions": qs}
    if dest.exists():
        report = json.loads(dest.read_text())
        if report["config"] != config:
            raise ValueError("Refusing to resume a run with changed inputs")
    else:
        report = {"config": config, "questions": {}, "complete": False}
    if report["complete"]:
        return report
    started = time.monotonic()
    e = Engine(rows)
    g = e.graph
    report["graph"] = {"papers": len(rows), "vocab": len(g.vocab),
        "edges": len(g.edge_papers), "setup_seconds": e.setup_seconds}
    atomic_json(dest, report)
    for q in qs:
        qid = q["qid"]
        if qid in report["questions"]:
            continue
        result = {}
        for method, fn in (("G", cand.graph_paths), ("P", cand.pairwise), ("B", cand.popularity)):
            t = time.monotonic()
            pairs = fn(e, q["text"])
            result[method] = {"pairs": pairs, "seconds": time.monotonic() - t,
                "cross_field_pairs": sum(g.home_field(p["a"]) != g.home_field(p["b"]) for p in pairs),
                "supported_pairs": sum(bool(p.get("evidence_ids")) for p in pairs),
                "distinct_fields": sorted({g.home_field(p[k]) for p in pairs for k in ("a","b")})}
        result["retrieval_top20"] = [{"id": r["id"], "field": r["field"]} for r in e.retriever.search(q["text"], k=20)]
        report["questions"][qid] = result
        atomic_json(dest, report)
        print(label, qid, flush=True)
    report["complete"] = True
    report["last_session_seconds"] = time.monotonic() - started
    atomic_json(dest, report)
    return report

def benchmark(base_path, out):
    expanded = out / "corpus_200k.jsonl"
    manifest = json.loads((out / "manifest.json").read_text())
    if (manifest.get("corpus_version") != CORPUS_VERSION or manifest["total"] != TARGET
        or manifest["expanded_sha256"] != digest(expanded)):
        raise ValueError("Incomplete or changed expanded corpus")
    base = original(base_path)
    qs = questions()
    a = run_one(base, "60k", out, qs, BASE_HASH)
    del base
    rows = read_rows(expanded)
    if len(rows) != TARGET or len({r["id"] for r in rows}) != TARGET:
        raise ValueError("Invalid expanded corpus")
    b = run_one(rows, "200k", out, qs, manifest["expanded_sha256"])
    summary = {}
    for group, subset in (("original_40", qs[:40]), ("new_14", qs[40:])):
        summary[group] = {}
        for method in ("G","P","B"):
            aa = [a["questions"][q["qid"]][method] for q in subset]
            bb = [b["questions"][q["qid"]][method] for q in subset]
            summary[group][method] = {
                "mean_pair_jaccard": statistics.mean(jaccard(pair_set(x),pair_set(y)) for x,y in zip(aa,bb)),
                "cross_field_pairs_60k": sum(x["cross_field_pairs"] for x in aa),
                "cross_field_pairs_200k": sum(x["cross_field_pairs"] for x in bb),
                "candidate_count_60k": sum(len(x["pairs"]) for x in aa),
                "candidate_count_200k": sum(len(x["pairs"]) for x in bb),
                "supported_pairs_60k": sum(x["supported_pairs"] for x in aa),
                "supported_pairs_200k": sum(x["supported_pairs"] for x in bb),
                "candidate_seconds_60k": sum(x["seconds"] for x in aa),
                "candidate_seconds_200k": sum(x["seconds"] for x in bb)}
    atomic_json(out / "comparison.json", {"status": "complete", "summary": summary,
        "limitations": "CPU-only shortlist diagnostic; breadth, size and time coverage change jointly. Expanded corpus includes post-2019 papers and is not eligible for the frozen historical discovery evaluation. Existing popularity growth windows remain unchanged. No novelty, coherence, or hypothesis validation; no LLM generation or human evaluation."})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("acquire","benchmark"))
    ap.add_argument("--base", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.stage == "acquire":
        acquire(args.base, args.out)
    else:
        benchmark(args.base, args.out)

if __name__ == "__main__":
    main()
