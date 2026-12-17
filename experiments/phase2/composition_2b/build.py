"""Phase 2B-lite: controlled representation comparison at matched evidence set and budget.
Same retrieved papers per question; arms differ only in how the evidence is shown (frozen before any output):
  T  titles + truncated abstracts      R  best-matching sentences      A  extracted atoms (purpose/mechanism/method spans)
Variants: base, and swap (source 1 replaced by a decoy paper from a different question, same field).
Usage: build.py select | atom_jobs | gen_jobs
"""
import json, random, re, sys
from pathlib import Path
from rank_bm25 import BM25Okapi
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "src"))
H = Path(__file__).parent
SEED, NQ, K, BUDGET = 20261217, 20, 5, 2500
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())

def select():
    qs = json.load(open(ROOT / "data/questions.json"))["main"]
    rng = random.Random(SEED)
    chosen = []
    for f in ("economics", "transport"):
        pool = [q for q in qs if q["field"] == f]; rng.shuffle(pool); chosen += sorted(pool[:NQ // 2], key=lambda q: q["qid"])
    docs = [json.loads(l) for l in open(ROOT / "data/corpus.jsonl")]
    out = []
    for q in chosen:
        sub = [d for d in docs if d["field"] == q["field"] and len(d.get("abstract", "")) >= 500]
        bm = BM25Okapi([tok(d["title"] + " " + d["abstract"]) for d in sub])
        sc = bm.get_scores(tok(q["topic"]))
        top = [sub[i] for i in sorted(range(len(sub)), key=lambda i: -sc[i])[:K]]
        out.append({"qid": q["qid"], "field": q["field"], "topic": q["topic"], "text": q["text"],
                    "papers": [{"id": d["id"], "title": d["title"], "year": d["year"], "abstract": d["abstract"]} for d in top]})
        print(q["qid"], q["topic"], [d["id"] for d in top])
    (H / "design.json").write_text(json.dumps({"seed": SEED, "k": K, "budget_chars": BUDGET, "questions": out}, indent=1))

def atom_jobs():
    from discovery import llm
    from discovery.budget import est_tokens
    d = json.load(open(H / "design.json"))
    papers = {p["id"]: p for q in d["questions"] for p in q["papers"]}
    existing = {p["id"] for p in json.load(open(ROOT / "experiments/phase2/atoms_pilot/papers.json"))}
    todo = [p for i, p in sorted(papers.items()) if i not in existing]
    print(len(papers), "papers;", len(todo), "need extraction")
    tpl = llm.template("atoms_extract.md")
    for n in range(0, len(todo), 10):
        b = todo[n:n + 10]
        items = "\n\n".join(f"- id: {p['id']}\n  title: {p['title']}\n  abstract: {p['abstract']}" for p in b)
        prompt = tpl.format(items=items); assert est_tokens(prompt) < 30000
        llm.write_job("atoms_2b", f"atoms_2b_{n // 10:04d}", prompt, {"ids": [p["id"] for p in b]})

if __name__ == "__main__":
    {"select": select, "atom_jobs": atom_jobs}[sys.argv[1]]()
