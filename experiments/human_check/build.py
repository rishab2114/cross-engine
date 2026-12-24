"""Blind human check of disputed matches. Post hoc: it does not change any registered result.

One item = one concept pair + the single paper judge J0 called a match. The reviewer sees no method, window,
rule or model verdict. The sample is stratified by why the rules disagree, so shares can be weighted back.
`python3 experiments/human_check/build.py` rewrites packet.html and packet.csv (same seed, same items).
The key is never written to disk: score.py rebuilds it from the seed. Reviewers should not open this folder's code."""
import csv, html, json, random, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[1] / "src"))
from discovery import main_run as mr

SEED = "human-check-1224"
SIZES = {("pre2020", "j1_no"): 30, ("pre2020", "other_paper"): 25, ("pre2020", "both_same"): 15,
         ("post2019", "j1_no"): 15, ("post2019", "other_paper"): 8, ("post2019", "both_same"): 7}


def stratum(f):
    """Why a J0 match does or does not survive S1/S2. None: not a J0 match, or J1 was never needed."""
    if mr.unit_state(f, "primary")[0] != "match" or f.get("J1") is None:
        return None
    if mr.unit_state(f, "S1")[0] != "match":
        return "j1_no"
    if mr.unit_state(f, "S2")[0] == "match":
        return "both_same"
    ref = f.get("A_paper") if mr.matched_list(f) == "A" else f.get("C_paper")
    return "other_paper" if str(f["J1"].get("paper_id")) != str(ref) else "bad_quote"


def sample():
    facts, _ = mr.facts()
    store = json.loads(mr.STORE.read_text())
    pools = {}
    for unit, f in sorted(facts.items()):
        s = stratum(f)
        if s:
            pools.setdefault((unit.rsplit("::", 1)[1], s), []).append(unit)
    rng, items = random.Random(SEED), []
    for st, n in SIZES.items():
        for unit in rng.sample(pools[st], n):
            lst = mr.matched_list(facts[unit])
            pid = facts[unit][f"{lst}_paper"]
            paper = next(p for p in store[f"{lst}::{unit}"]["papers"] if str(p["id"]) == str(pid))
            a, b = unit.rsplit("::", 1)[0].split(" || ")
            items.append({"unit": unit, "window": st[0], "stratum": st[1], "a": a, "b": b,
                          "title": paper["title"] or "", "abstract": paper.get("abstract") or ""})
    rng.shuffle(items)
    for i, it in enumerate(items, 1):
        it["item"] = f"H{i:03d}"
    return items, {k: len(v) for k, v in pools.items()}


PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Paper matching check</title><style>
body{font:17px/1.55 system-ui,sans-serif;max-width:720px;margin:0 auto;padding:20px 16px 60px;color:#1b1b1b;background:#fff}
h1{font-size:24px;margin:0 0 8px}h2{font-size:19px;margin:20px 0 6px;line-height:1.35}.pair{background:#eef3f8;padding:12px 14px;border-radius:6px}
button{font:inherit;padding:10px 16px;margin:4px 6px 4px 0;border:1px solid #777;border-radius:6px;background:#fff;color:#1b1b1b;cursor:pointer}
button[aria-pressed=true]{background:#174a7c;color:#fff;border-color:#174a7c}button:focus-visible,textarea:focus-visible{outline:3px solid #e39b16}
textarea{font:inherit;width:100%;box-sizing:border-box;height:60px}nav{margin-top:18px}label{display:block;margin-top:12px}</style>
<h1>Paper matching check</h1>
<details open><summary>Instructions</summary>
<p>For each item, read the paper's title and abstract. Answer one question: <b>does this paper study a link between A and B?</b></p>
<ul><li><b>Yes</b>: the title or abstract shows it studies a relationship, effect, association, mechanism or method linking A and B. Close synonyms count.</li>
<li><b>No</b>: it only mentions both, lists them among other topics, or uses one as background.</li>
<li><b>Unsure</b>: the abstract is not enough to tell.</li></ul>
<p>Use only the text shown. Please don't look the paper up, use an AI tool, or discuss items with another reviewer. Answers save in this browser. When you finish, download your answers and send the file back.</p></details>
<p id="prog" aria-live="polite"></p><main id="m"></main>
<nav><button id="prev">Previous</button><button id="next">Next</button><button id="gap">Next unanswered</button><button id="dl">Download answers</button></nav>
<script>const D=__DATA__,K="human-check-1224";let s={};try{s=JSON.parse(localStorage.getItem(K))||{}}catch(e){}
let i=Math.max(0,D.findIndex(d=>!(s[d.item]||{}).answer));const $=x=>document.getElementById(x);
const save=()=>{try{localStorage.setItem(K,JSON.stringify(s))}catch(e){}};const el=(t,x,c)=>{const e=document.createElement(t);e.textContent=x;if(c)e.className=c;return e};
function progress(){$("prog").textContent=`Item ${i+1} of ${D.length}. Answered: ${D.filter(d=>(s[d.item]||{}).answer).length}.`}
function show(){const d=D[i],m=$("m"),r=s[d.item]=s[d.item]||{};m.replaceChildren();const p=el("div","","pair");
p.append(el("div","A: "+d.a),el("div","B: "+d.b));m.append(p,el("h2",d.title),el("p",d.abstract||"(no abstract available)"));
for(const v of["Yes","No","Unsure"]){const b=el("button",v);b.setAttribute("aria-pressed",r.answer===v.toLowerCase());b.onclick=()=>{r.answer=v.toLowerCase();save();show()};m.append(b)}
const l=el("label","Note (optional)");const t=el("textarea","");t.value=r.note||"";t.oninput=()=>{r.note=t.value;save()};l.append(t);m.append(l);progress()}
$("prev").onclick=()=>{i=Math.max(0,i-1);show()};$("next").onclick=()=>{i=Math.min(D.length-1,i+1);show()};
$("gap").onclick=()=>{const j=D.findIndex(d=>!(s[d.item]||{}).answer);if(j>=0)i=j;show()};
$("dl").onclick=()=>{const q=x=>'"'+String(x||"").replace(/"/g,'""')+'"';const c=["item,answer,note",...D.map(d=>[d.item,(s[d.item]||{}).answer||"",q((s[d.item]||{}).note)].join(","))].join("\\n");
const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([c],{type:"text/csv"}));a.download="answers.csv";a.click()};show()</script></html>"""


def main():
    items, pools = sample()
    pub = [{k: html.unescape(it[k]) for k in ("item", "a", "b", "title", "abstract")} for it in items]
    (H / "packet.html").write_text(PAGE.replace("__DATA__", json.dumps(pub, ensure_ascii=False).replace("<", "\\u003c")))
    with open(H / "packet.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, ["item", "a", "b", "title", "abstract", "answer", "note"], restval="")
        w.writeheader(); w.writerows(pub)
    print(len(items), "items; pools", pools, "; no abstract:", sum(not p["abstract"] for p in pub))


if __name__ == "__main__":
    main()
