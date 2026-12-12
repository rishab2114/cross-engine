"""Isolated Phase 1 scale/breadth diagnostic. No change to the frozen study.

Run from the existing checkout with its original corpus and a free OpenAlex key.
See README.md. Uses the current, unmodified Engine and candidate generators.
"""
from __future__ import annotations

import argparse
import re
from datetime import date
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
    "biology": 11,
    "humanities": 12,
    "genetics": 13,
    "business": 14,
    "chemical_engineering": 15,
    "chemistry": 16,
    "computer_science": 17,
    "decision_sciences": 18,
    "earth_planetary_sciences": 19,
    "energy": 21,
    "engineering": 22,
    "environment": 23,
    "immunology_microbiology": 24,
    "materials_science": 25,
    "mathematics": 26,
    "medicine": 27,
    "neuroscience": 28,
    "nursing": 29,
    "pharmacology_toxicology": 30,
    "physics": 31,
    "psychology": 32,
    "social_sciences": 33,
    "veterinary": 34,
    "dentistry": 35,
    "health_professions": 36,
}
COMBO_SUBFIELDS = {
    "biochemistry": "Biochemistry",
    "biophysics": "Biophysics",
    "biotechnology": "Biotechnology",
    "biomedical_engineering": "Biomedical Engineering",
    "mathematical_physics": "Mathematical Physics",
    "cognitive_neuroscience": "Cognitive Neuroscience",
    "health_informatics": "Health Informatics",
    "biomaterials": "Biomaterials",
    "materials_chemistry": "Materials Chemistry",
    "ecological_modeling": "Ecological Modeling",
    "environmental_chemistry": "Environmental Chemistry",
    "geophysics": "Geophysics",
    "human_computer_interaction": "Human-Computer Interaction",
    "operations_research": "Management Science and Operations Research"
}
COMBO_TOPICS = {
    "quantum_information": "T10020",
    "machine_learning_bioinformatics": "T12254",
    "behavioral_economics": "T10315"
}
COMBO_FIELD_PAIRS = {
    "economics_physics": [
        20,
        31
    ],
    "economics_environment": [
        20,
        23
    ],
    "economics_psychology": [
        20,
        32
    ],
    "social_science_computing": [
        33,
        17
    ],
    "biology_computing": [
        13,
        17
    ],
    "medicine_computing": [
        27,
        17
    ],
    "engineering_medicine": [
        22,
        27
    ],
    "energy_economics": [
        21,
        20
    ],
    "materials_environment": [
        25,
        23
    ],
    "neuroscience_computing": [
        28,
        17
    ]
}
COMBO_LAW = "Law"
COMBINATIONS = set(COMBO_SUBFIELDS) | set(COMBO_TOPICS) | set(COMBO_FIELD_PAIRS) | {"law_technology"}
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
QUESTIONS.update({
    "chemical_engineering": "How can competing reaction and transport processes be controlled under uncertain operating conditions?",
    "earth_planetary_sciences": "How do coupled physical processes shape the predictability of planetary and geological systems?",
    "energy": "How can distributed energy systems adapt to variable supply and demand?",
    "immunology_microbiology": "How do interactions among microbial communities and immune responses influence resilience?",
    "materials_science": "How do microstructure and processing history jointly determine material performance?",
    "nursing": "How can changing care environments affect adherence and patient outcomes?",
    "pharmacology_toxicology": "How can heterogeneous exposure and response mechanisms improve predictions of treatment and toxicity?",
    "social_sciences": "How do social networks and institutional incentives influence collective decisions?",
    "veterinary": "How do environmental and population factors shape animal health outcomes?",
    "dentistry": "How do material and microbial interactions influence oral health outcomes?",
    "health_professions": "How can resource constraints affect the reliability of rehabilitation and care delivery?",
    "biochemistry": "How do coupled biochemical pathways regulate responses to perturbations?",
    "biophysics": "How do physical constraints influence collective behavior in living systems?",
    "biotechnology": "How can adaptive control improve biological production under changing conditions?",
    "biomedical_engineering": "How can physical and computational models improve biomedical device design?",
    "mathematical_physics": "How can shared mathematical structures explain transitions across different physical systems?",
    "cognitive_neuroscience": "How do neural dynamics relate to learning and adaptive decision-making?",
    "health_informatics": "How can heterogeneous clinical data support reliable inference across institutions?",
    "biomaterials": "How do material properties and biological responses interact at interfaces?",
    "materials_chemistry": "How do chemical composition and microstructure interact to determine material properties?",
    "ecological_modeling": "How do feedbacks and spatial heterogeneity influence ecological resilience?",
    "environmental_chemistry": "How do transport and chemical transformation jointly determine environmental exposure?",
    "geophysics": "How can multiple indirect measurements resolve uncertainty in subsurface processes?",
    "human_computer_interaction": "How do interface design and cognitive limitations affect decision quality?",
    "operations_research": "How can resource allocation remain robust under uncertain and dependent disruptions?",
    "quantum_information": "How do physical constraints affect information processing and error resilience?",
    "machine_learning_bioinformatics": "How can learning methods generalize across biological datasets with differing distributions?",
    "behavioral_economics": "How do cognitive biases and feedback affect economic choices under uncertainty?",
})
QUESTIONS.update({
    "economics_physics": "How can statistical physics and interacting-agent models explain economic dynamics?",
    "economics_environment": "How can ecological feedback and environmental exposure be incorporated into economic models?",
    "economics_psychology": "How do cognitive mechanisms affect economic choices and market outcomes?",
    "social_science_computing": "How can computational models explain institutional and social network behavior?",
    "biology_computing": "How can computational methods identify transferable mechanisms in biological systems?",
    "medicine_computing": "How can computational models improve the reliability of medical evidence?",
    "engineering_medicine": "How can engineered systems and clinical constraints inform medical technology design?",
    "energy_economics": "How do economic incentives affect the reliability and adoption of energy technologies?",
    "materials_environment": "How do environmental exposures affect material performance and sustainability?",
    "neuroscience_computing": "How can computational learning mechanisms and neuroscience inform each other?",
    "law_technology": "How can computational methods support legal reasoning and regulatory analysis?"
})
BASE_HASH = "fdc748c33178e43256c2eb636044493da68197e5a3bae2d4ce6c0d79b0551763"
BASE_N, TARGET = 60000, 200000
END_YEAR = 2025
CORPUS_VERSION = "200k-2000-2025-v5-reviewed"

def short_id(obj):
    return str((obj or {}).get("id") or "").rsplit("/", 1)[-1]

def get_taxonomy(out):
    """Freeze official subfield metadata; never invent or silently substitute IDs."""
    path = out / "subfields.json"
    if path.exists():
        items = json.loads(path.read_text())
    else:
        key = os.environ.get("OPENALEX_API_KEY")
        if not key:
            raise RuntimeError("OPENALEX_API_KEY required to freeze taxonomy")
        items = []
        for page in (1, 2, 3):
            data = oa.get("subfields", {"per_page": 100, "page": page,
                "select": "id,display_name,field,domain", "api_key": key})
            items.extend(data["results"])
        items.sort(key=lambda x: int(short_id(x)))
    ids = {short_id(x) for x in items}
    fields = {short_id(x["field"]) for x in items}
    if len(items) != 252 or len(ids) != 252 or len({short_id(x["domain"]) for x in items}) != 4 or fields != {str(i) for i in range(11,37)}:
        raise ValueError("Unexpected OpenAlex taxonomy; review before acquisition")
    if not path.exists():
        atomic_json(path, items)
    return items

EMPTY = {"1502", "3614"}


def strata(taxonomy, proxies=None):
    proxies = proxies or {}
    """100,800 all-subfield + 25,200 interdisciplinary + 14,000 recent records."""
    by_name = {r["display_name"].casefold(): short_id(r) for r in taxonomy}
    narrow = [(k, "primary_topic.subfield.id:" + by_name[v.casefold()])
              for k,v in COMBO_SUBFIELDS.items()]
    narrow += [(k, "primary_topic.id:" + v) for k,v in COMBO_TOPICS.items()]
    narrow += [(k, f"primary_topic.field.id:{a},topics.field.id:{b}")
               for k,(a,b) in COMBO_FIELD_PAIRS.items()]
    narrow += [("law_technology", "primary_topic.subfield.id:" +
                by_name[COMBO_LAW.casefold()] + ",topics.field.id:17")]
    assert len(narrow) == 28
    # Period bands avoid forcing rare modern interdisciplinary topics into every early year.
    bands = [(2000,2009),(2010,2019),(2020,2025)]
    for name, filt in narrow:
        # A larger recent quota, but all bands must fill; explicit failure for sparse strata.
        for (lo,hi), quota in zip(bands, (150,300,450)):
            yield name, filt, lo, hi, quota
    for item in taxonomy:
        sid = short_id(item)
        if sid in EMPTY and proxies:
            for (lo,hi), quota in zip(bands, (100,150,150)):
                yield "proxy_" + sid, "primary_topic.id:" + "|".join(proxies[sid]), lo, hi, quota
            continue
        for (lo,hi), quota in zip(bands, (100,150,150)):
            yield "subfield_" + sid, "primary_topic.subfield.id:" + sid, lo, hi, quota
    for name, filt in old.FIELDS.items():
        yield name, filt, 2020, END_YEAR, 7000

def actual_field(work):
    topic = work.get("primary_topic") or {}
    sub = str((topic.get("subfield") or {}).get("id", "")).rsplit("/", 1)[-1]
    fld = str((topic.get("field") or {}).get("id", "")).rsplit("/", 1)[-1]
    if sub == "3313":
        return "transport"
    labels = {str(v): k for k, v in FIELDS.items()}
    labels["20"] = "economics"
    if fld not in labels:
        raise ValueError("OpenAlex primary field missing or unexpected")
    return labels[fld]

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

def doi(row):
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "",
                  (row.get("doi") or "").strip().casefold())


def matches(row, filt):
    values = {"primary_topic.id": {row["topic_id"]},
              "primary_topic.field.id": {row["primary_field_id"]},
              "primary_topic.subfield.id": {row["primary_subfield_id"]},
              "topics.field.id": {short_id(t.get("field")) for t in row["topic_assignments"]}}
    for clause in filt.split(","):
        key, expected = clause.split(":", 1)
        if not values[key].intersection(expected.split("|")):
            return False
    return True


def validate_shard(rows, name, lo, hi, seen, quota, filt=None, seen_dois=()):
    ids = {r["id"] for r in rows}
    dois = [doi(r) for r in rows if doi(r)]
    if (len(rows) != quota or len(ids) != quota or ids & seen or
        len(dois) != len(set(dois)) or set(dois).intersection(seen_dois) or
        any(r.get("sampling_stratum") != name or not lo <= r["year"] <= hi or not r["abstract"].strip()
            or (name.startswith("subfield_") and r.get("primary_subfield_id") != name[9:])
            for r in rows)):
        raise ValueError(f"Invalid or overlapping shard {name}/{lo}-{hi}")
    if filt:
        for r in rows:
            if (not matches(r, filt) or r["is_retracted"] is not False or
                    date.fromisoformat(r["publication_date"]).year != r["year"] or
                    "license" not in r or not r["id"]):
                raise ValueError("Invalid provenance or query mismatch")
    return ids


def plans(taxonomy, proxies):
    if (not isinstance(proxies, dict) or set(proxies) != EMPTY or
        any(not isinstance(v, list) or not v or len(v) > 50 or
            any(not isinstance(t, str) or not re.fullmatch(r"T[0-9]+", t) for t in v)
            for v in proxies.values())):
        raise ValueError("Both empty subfields require explicit reviewed thematic topic lists")
    plan = list(strata(taxonomy, proxies))
    if (len(plan) != 842 or len({(n,lo,hi) for n,_,lo,hi,_ in plan}) != 842 or
            sum(q for *_,q in plan) != TARGET - BASE_N or
            sum(q for n,_,_,_,q in plan if n.startswith("proxy_")) != 800):
        raise ValueError("Unexpected sampling plan")
    return plan


def verify_checkpoint(path, spec):
    receipt = json.loads(path.with_suffix(".json").read_text())
    if receipt != {"spec": spec, "sha256": digest(path)}:
        raise ValueError("Shard changed or query drifted")
    return read_rows(path)


def acquire(base_path, out, proxies):
    if (out / "manifest.json").exists() or (out / "corpus_200k.jsonl").exists():
        raise ValueError("Preserve existing expansion. Use a fresh directory.")
    if not proxies:
        raise ValueError("Supply reviewed proxy mappings before acquisition")
    rows = original(base_path)
    seen = {r["id"] for r in rows}
    seen_dois = {doi(r) for r in rows if doi(r)}
    key = os.environ.get("OPENALEX_API_KEY")
    shards = out / CORPUS_VERSION / "shards"
    shards.mkdir(parents=True, exist_ok=True)
    # The repo client's cost ledger and $0.90/day limit remain active.
    # Do not run concurrent clients on the same account near the cap.
    taxonomy = get_taxonomy(out)
    plan = plans(taxonomy, proxies)
    assert sum(q for _,_,_,_,q in plan) == TARGET - BASE_N
    for name, field_filter, lo, hi, quota in plan:
        path = shards / f"{name}-{lo}-{hi}.jsonl"
        spec = [CORPUS_VERSION, name, field_filter, lo, hi, quota, SEED, old.BASE_FILTER,
                digest(out / "subfields.json"), BASE_HASH]
        if path.exists():
            part = verify_checkpoint(path, spec)
        else:
            if not key:
                raise RuntimeError("Set OPENALEX_API_KEY to an existing free account key; no paid requests authorized.")
            part, local, local_dois = [], set(), set()
            for retry in range(4):
                n = min(10000, max(800, quota + 500))
                filt = f"{field_filter},from_publication_date:{lo}-01-01,to_publication_date:{hi}-12-31,{old.BASE_FILTER}"
                seed = int(hashlib.sha256(f"{SEED}:{name}:{lo}:{hi}:{retry}".encode()).hexdigest()[:7], 16)
                for page in range(1, (n + 99) // 100 + 1):
                    try:
                        data = oa.get("works", {"filter": filt, "sample": n, "seed": seed,
                            "per_page": 100, "page": page, "select": oa.WORK_SELECT + ",topics,publication_date,primary_location,is_retracted", "api_key": key})
                    except oa.BudgetExceeded:
                        raise
                    except Exception:
                        raise RuntimeError(f"OpenAlex acquisition failed for {name}/{lo}-{hi}; retry using the same output directory") from None
                    for w in data.get("results", []):
                        rec = old.slim(w, actual_field(w))
                        rec["sampling_stratum"] = name
                        rec["primary_subfield_id"] = short_id((w.get("primary_topic") or {}).get("subfield"))
                        rec["topic_assignments"] = w.get("topics") or []
                        rec.update(primary_field_id=short_id((w.get("primary_topic") or {}).get("field")),
                                   publication_date=w.get("publication_date"),
                                   license=(w.get("primary_location") or {}).get("license"),
                                   is_retracted=w.get("is_retracted"))
                        d = doi(rec)
                        if (not matches(rec, field_filter) or rec["is_retracted"] is not False or
                                not rec["publication_date"] or d in seen_dois or d in local_dois):
                            continue
                        if (rec["id"] in seen or rec["id"] in local or not rec["abstract"] or
                            not rec["year"] or not lo <= rec["year"] <= hi):
                            continue
                        part.append(rec)
                        if d:
                            local_dois.add(d)
                        local.add(rec["id"])
                        if len(part) == quota:
                            break
                    if len(part) == quota or not data.get("results"):
                        break
                if len(part) == quota:
                    break
            validate_shard(part, name, lo, hi, seen, quota, field_filter, seen_dois)
            atomic_rows(path, part)
            atomic_json(path.with_suffix(".json"), {"spec": spec, "sha256": digest(path)})
        seen.update(validate_shard(part, name, lo, hi, seen, quota, field_filter, seen_dois))
        seen_dois.update(doi(r) for r in part if doi(r))
        rows.extend(part)
        print(name, lo, hi, len(rows), flush=True)
    if len(rows) != TARGET or len(seen) != TARGET:
        raise ValueError("Corpus incomplete; no benchmark permitted")
    expanded = out / "corpus_200k.jsonl"
    atomic_rows(expanded, rows)
    atomic_json(out / "manifest.json", {"base_sha256": BASE_HASH, "base_commit": BASE_COMMIT,
        "expanded_sha256": digest(expanded), "total": len(rows), "field_counts": dict(Counter(r["field"] for r in rows)),
        "year_counts": dict(Counter(r["year"] for r in rows)), "seed": SEED,
        "fields": FIELDS, "interdisciplinary_strata": sorted(COMBINATIONS), "taxonomy_sha256": digest(out / "subfields.json"), "taxonomy_records": 252, "subfields_target": 250, "thematic_proxies": proxies, "subfields_sampled": len({r["sampling_stratum"] for r in rows if r.get("sampling_stratum", "").startswith("subfield_")}), "original_fields": old.FIELDS,
        "sampling_counts": dict(Counter(r.get("sampling_stratum", "original_" + r["field"]) for r in rows)), "corpus_version": CORPUS_VERSION,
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
    assert set(QUESTIONS) == set(FIELDS) | COMBINATIONS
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
    for group, subset in (("original_40", qs[:40]), ("new_53", qs[40:])):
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
    ap.add_argument("--reviewed-proxies", type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.stage == "acquire":
        acquire(args.base, args.out, json.loads(args.reviewed_proxies.read_text()) if args.reviewed_proxies else None)
    else:
        benchmark(args.base, args.out)

if __name__ == "__main__":
    main()
