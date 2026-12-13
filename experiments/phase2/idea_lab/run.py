import argparse
import json
from pathlib import Path
import time

import numpy as np

from alien_random import random_subset_selection
from engine import Discovery, unique


def compare(rows, question, encoder, out):
    start = time.perf_counter()
    d = Discovery(rows,question)
    results = {}
    def save(name, ids):
        results[name] = [d.a[i]["id"] for i in ids]
    def distinct(order):
        works = {}
        for i in order:
            works.setdefault(d.a[i]["work"],i)
        return list(works.values())[:3]
    order = np.argsort(-d.rel,kind="stable")
    save("random",random_subset_selection(distinct(range(len(d.a))) if len(d.docs)==3 else
        [next(i for i in order if d.a[i]["work"]==p["id"]) for p in d.docs],3,13))
    save("lexical",distinct(order))
    if encoder:
        vec = encoder.encode([question]+[a["text"] for a in d.a])
        save("dense",distinct(np.argsort(-(vec[1:]@vec[0]),kind="stable")))
    proposals = {}
    for name in ["free","typed"]:
        paths = d.generate(name=="typed")
        proposals[name] = [d.proposal(p) for p in paths]
        results[name] = proposals[name][0]["atoms"] if paths else []
    by_id = {a["id"]:i for i,a in enumerate(d.a)}
    receipt = dict(question=question,documents=len(d.docs),atoms=len(d.a),
                   coverage={k:int(m.sum()) for k,m in d.masks.items()},
                   seconds=time.perf_counter()-start,encoder=encoder.hashes if encoder else None,
                   candidates={k:len(v) for k,v in proposals.items()},
                   top={k:v[:3] for k,v in proposals.items()},rankings=results,
                   keys={k:[next((s for s in d.terms[by_id[i]] if " " in s),"") for i in v]
                         for k,v in results.items()})
    out.write_text(json.dumps(dict(atoms=d.a,proposals=proposals)))
    return receipt


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("papers",type=Path,help="JSON array of id, title, abstract, url, year")
    ap.add_argument("question")
    ap.add_argument("output",type=Path)
    ap.add_argument("--encoder",nargs=2)
    args = ap.parse_args()
    encoder = None
    if args.encoder:
        from dense import Encoder
        encoder = Encoder(*args.encoder)
    docs = list(unique(json.loads(args.papers.read_text())))
    args.output.mkdir(exist_ok=False)
    historical = [p for p in docs if p.get("year") and p["year"]<=2024]
    report = {}
    if len(historical)>=3:
        run = compare(historical,args.question,encoder,args.output/"early.json")
        later = [p for p in docs if (p.get("year") or 0)>2024]
        run["later_n"] = len(later)
        run["pair_hits"] = {k:[p["id"] for p in later if len(set(v[:2]))==2 and all(
            t and t in p["abstract"].lower() for t in v[:2])] for k,v in run["keys"].items()}
        report["early"] = run
    report["all"] = compare(docs,args.question,encoder,args.output/"all.json")
    (args.output/"receipt.json").write_text(json.dumps(report,indent=2)+"\n")
