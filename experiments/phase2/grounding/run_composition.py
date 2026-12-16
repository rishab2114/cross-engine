"""Apply the mechanical grounding verifier to the 28 schema-arm composition outputs.
Claims are extracted by regex from the 'Predicted Change' line; the only source text the generator saw was
the source titles, so a number is `observed` only if it appears inside a title, otherwise `guess`."""
import json
import re
from pathlib import Path

import verify as V

C = Path(__file__).resolve().parents[1] / "composition"
packets = {p["id"]: p for p in json.load(open(C / "packets.json"))}
outs = json.load(open(C / "outputs" / "schema.json"))
claims, sources = [], {}
for o in outs:
    pid = o["key"].split("::")[0]
    # keys in outputs are job keys; map to the packet by prefix
    pk = next((p for k, p in packets.items() if k.startswith(pid) or pid.startswith(k)), None)
    if pk is None:
        continue
    text = o["text"]
    m = re.search(r"Predicted Change:\s*(.+)", text)
    if not m:
        continue
    line = m.group(1)
    nums = re.findall(r"[-+−]?\d+(?:\.\d+)?", line)
    unit = "pp" if re.search(r"percentage point|pp\b", line) else ("%" if "%" in line else "")
    comp = (re.search(r"Comparator:\s*(.+)", text) or [None, ""])[1]
    metric = (re.search(r"Metric:\s*(.+)", text) or [None, ""])[1]
    srcs = {s["id"]: s["title"] for s in pk["sources"]}
    sources[pk["id"]] = srcs
    if not nums:
        claims.append({"packet_id": pk["id"], "source_hash": "", "span_start": None, "span_end": None, "value": None,
                       "unit": unit, "population": "", "comparator": comp[:80], "outcome": metric[:80],
                       "contrast_matches": "unclear", "status": "unknown"})
        continue
    v = nums[0]
    hit = None
    for sid, t in srcs.items():
        for mm in re.finditer(re.escape(v.lstrip("+−-")), t):
            hit = (sid, t, mm.start(), mm.end())
            break
        if hit:
            break
    if hit:
        sid, t, a, b = hit
        claims.append({"packet_id": pk["id"], "source_id": sid, "source_hash": V.sha256(t), "span_start": a,
                       "span_end": b, "value": v, "unit": unit, "population": "", "comparator": comp[:80],
                       "outcome": metric[:80], "contrast_matches": "unclear", "status": "observed"})
    else:
        claims.append({"packet_id": pk["id"], "source_hash": "", "span_start": None, "span_end": None, "value": v,
                       "unit": unit, "population": "", "comparator": comp[:80], "outcome": metric[:80],
                       "contrast_matches": "unclear", "status": "guess"})
rep = V.verify(claims, sources)
out = {"n_outputs": len(outs), "n_with_sources": sum(1 for p in packets.values() if p["sources"]),
       "claims": len(claims), "by_status": rep["by_status"], "ok": rep["ok"],
       "failures": [r for r in rep["records"] if not r["ok"]][:10]}
json.dump(out, open(Path(__file__).parent / "composition_results.json", "w"), indent=1)
print(json.dumps(out, indent=1))
