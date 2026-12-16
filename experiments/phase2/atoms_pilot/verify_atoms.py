"""Mechanical check of extracted atoms: provenance only, no judgement of quality.

For every atom: type valid, span a verbatim substring of that paper's abstract (whitespace-normalised, case kept),
span <= 40 words, label <= 8 words, <= 3 atoms per paper. Reports faithfulness (fraction of spans verbatim) and
coverage (papers with >=1 atom, with a mechanism, with all three types). Invalid spans are listed, never repaired.
Usage: python verify_atoms.py  -> atoms.json (verified atoms only) and verify_report.json
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
TYPES = {"purpose", "mechanism", "method"}
norm = lambda s: re.sub(r"\s+", " ", s).strip()

papers = {p["id"]: p for p in json.loads((HERE / "papers.json").read_text())}
atoms, problems, per = {}, [], {}
outdir = ROOT / "jobs" / "atoms_pilot_out"
for f in sorted(outdir.glob("*.json")) if outdir.exists() else []:
    try:
        items = json.loads(f.read_text())["items"]
    except (ValueError, KeyError) as e:
        problems.append({"file": f.name, "error": f"unparseable: {e}"})
        continue
    for it in items:
        pid = it.get("id")
        if pid not in papers:
            problems.append({"file": f.name, "id": pid, "error": "unknown paper id"})
            continue
        ab = norm(papers[pid]["abstract"])
        good = []
        if len(it.get("atoms", [])) > 3:
            problems.append({"file": f.name, "id": pid, "error": "more than 3 atoms"})
        for a in it.get("atoms", [])[:3]:
            span, label, typ = norm(a.get("span", "")), norm(a.get("label", "")), a.get("type")
            err = None
            if typ not in TYPES:
                err = f"bad type {typ!r}"
            elif not span or span not in ab:
                err = "span is not verbatim in the abstract"
            elif len(span.split()) > 40:
                err = "span longer than 40 words"
            elif not label or len(label.split()) > 8:
                err = "label empty or longer than 8 words"
            if err:
                problems.append({"file": f.name, "id": pid, "type": typ, "error": err, "span": span[:80]})
            else:
                good.append({"type": typ, "span": span, "label": label, "start": ab.index(span)})
        atoms[pid] = good
        per[pid] = len(it.get("atoms", []))
tot = sum(per.values())
bad = sum(1 for p in problems if "type" in p)
rep = {"papers_in_set": len(papers), "papers_extracted": len(atoms), "atoms_proposed": tot, "atoms_verified": sum(len(v) for v in atoms.values()),
       "faithfulness_verbatim": round(1 - bad / tot, 4) if tot else None,
       "papers_with_atom": sum(1 for v in atoms.values() if v),
       "papers_with_mechanism": sum(1 for v in atoms.values() if any(a["type"] == "mechanism" for a in v)),
       "papers_with_all_three": sum(1 for v in atoms.values() if {a["type"] for a in v} == TYPES),
       "problems": problems[:50], "n_problems": len(problems)}
(HERE / "atoms.json").write_text(json.dumps(atoms, indent=1))
(HERE / "verify_report.json").write_text(json.dumps(rep, indent=1))
print(json.dumps({k: v for k, v in rep.items() if k != "problems"}, indent=1))
