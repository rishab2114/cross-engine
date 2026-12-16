"""Pooled retrieval comparison: abstract BM25 vs atom-facet BM25 vs RRF union.
Queries: 30 seeded papers that have a mechanism atom. Pool = top-3 of each retriever.
A blind judge labels each (query, candidate) pair from abstracts only. Labels are model-referenced.
Usage: retrieval_pool.py queue | eval"""
import json, random, re, sys, hashlib
from pathlib import Path
from rank_bm25 import BM25Okapi
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "src"))
H = Path(__file__).parent
papers = {p["id"]: p for p in json.loads((H / "papers.json").read_text())}
atoms = json.loads((H / "atoms.json").read_text())
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
ids = sorted(papers)
facet = {i: " ".join(a["label"] + " " + a["span"] for a in atoms.get(i, [])) for i in ids}
abst = {i: papers[i]["title"] + " " + papers[i]["abstract"] for i in ids}
SEED, NQ, K = 20261217, 30, 3

def ranks(qid, kind):
    docs = [i for i in ids if i != qid and (kind == "abs" or facet[i])]
    bm = BM25Okapi([tok(abst[i] if kind == "abs" else facet[i]) for i in docs])
    q = tok(abst[qid] if kind == "abs" else facet[qid])
    sc = bm.get_scores(q)
    return [d for _, d in sorted(zip(-sc, docs))]

def rrf(*lists, k=60):
    s = {}
    for l in lists:
        for r, d in enumerate(l): s[d] = s.get(d, 0) + 1 / (k + r + 1)
    return [d for d, _ in sorted(s.items(), key=lambda x: -x[1])]

def queries():
    mech = [i for i in ids if any(a["type"] == "mechanism" for a in atoms.get(i, []))]
    random.Random(SEED).shuffle(mech); return sorted(mech[:NQ])

def run(qid):
    a, f = ranks(qid, "abs"), ranks(qid, "facet")
    return {"abs": a, "facet": f, "union": rrf(a, f)}

def pid(q, c): return "P" + hashlib.sha256(f"{SEED}|{q}|{c}".encode()).hexdigest()[:8]

if sys.argv[1] == "queue":
    from discovery import llm
    pairs = []
    for q in queries():
        r = run(q); pool = set(r["abs"][:K]) | set(r["facet"][:K]) | set(r["union"][:K])
        pairs += [(q, c) for c in sorted(pool)]
    random.Random(SEED + 1).shuffle(pairs)
    print(len(pairs), "pairs")
    for n in range(0, len(pairs), 20):
        b = pairs[n:n + 20]
        body = "\n\n".join(f"- pair_id: {pid(q,c)}\n  A: {papers[q]['title']}. {papers[q]['abstract']}\n  B: {papers[c]['title']}. {papers[c]['abstract']}" for q, c in b)
        prompt = ("You are judging pairs of paper abstracts for a research study. Use only the text given; no web, no other files.\n"
                  "For each pair decide whether A and B rely on the SAME underlying mechanism, method or modelling idea (for example both use an error-correction model, "
                  "both exploit the same physical or economic effect), even if the topics differ. Sharing a topic or domain alone is not enough.\n"
                  "Labels: \"same_mechanism\", \"same_topic_only\", \"unrelated\".\n\n" + body +
                  "\n\nWrite only a JSON object: {\"judgments\": [{\"pair_id\": \"...\", \"label\": \"...\", \"reason\": \"<=20 words\"}]} one per pair, in order.")
        llm.write_job("atoms_judge", f"atoms_judge_{n//20:04d}", prompt, {"pairs": [[pid(q, c), q, c] for q, c in b]})
else:
    meta = {}
    for f in sorted((ROOT / "jobs/atoms_judge_meta").glob("*.json")):
        for p, q, c in json.loads(f.read_text())["pairs"]: meta[p] = (q, c)
    lab = {}
    for f in sorted((ROOT / "jobs/atoms_judge_out").glob("*.json")):
        for j in json.loads(f.read_text())["judgments"]: lab[j["pair_id"]] = j["label"]
    out = {"n_pairs": len(meta), "n_labelled": len(lab)}
    if len(lab) < len(meta): print(out); sys.exit()
    res = {m: {"hits": 0, "slots": 0, "cross_hits": 0, "cross_slots": 0, "q_any": 0} for m in ("abs", "facet", "union")}
    for q in queries():
        r = run(q)
        for m in res:
            top = r[m][:K]; ok = [lab[pid(q, c)] == "same_mechanism" for c in top]
            res[m]["hits"] += sum(ok); res[m]["slots"] += K; res[m]["q_any"] += any(ok)
            for c, o in zip(top, ok):
                if papers[c]["field"] != papers[q]["field"]: res[m]["cross_slots"] += 1; res[m]["cross_hits"] += o
    out["methods"] = {m: {**v, "precision_at_3": round(v["hits"] / v["slots"], 3)} for m, v in res.items()}
    out["label_counts"] = {l: sum(1 for v in lab.values() if v == l) for l in set(lab.values())}
    (H / "retrieval_results.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
