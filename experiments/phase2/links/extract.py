"""Dependency-based relation candidates. Preserve traceability to raw provider text."""
from hashlib import sha256
from html import unescape
import re

UP = set("increase raise enhance improve amplify accelerate exacerbate boost".split())
DOWN = set("decrease reduce lower mitigate diminish limit inhibit suppress minimize".split())
MAKE = set("generate produce create extract yield provide derive synthesize formulate predict".split())
USE = set("use require consume integrate combine leverage process analyze incorporate rely".split())
CHECK = set("test evaluate assess verify validate measure examine compare".split())


def clean(s):
    return " ".join(re.sub("<[^>]+>", " ", unescape(unescape(s))).split()).strip(" .\n") + "."


def dedup(rows):
    seen, removed = {}, {}
    for r in rows:
        text = clean(r["abstract"])
        keys = [r["url"],re.sub(r"\W","",r["title"].lower()),text[:250].lower()]
        same = next((seen[k] for k in keys if k in seen),None)
        if same is not None or len(text)<2:
            removed[r["id"]] = same
        else:
            for k in keys:
                seen[k] = r["id"]
    return [r for r in rows if r["id"] not in removed],removed


def noun(t):
    keep = {"compound","amod","nummod","poss","quantmod","npadvmod"}
    tokens = sorted([t]+[w for c in t.children if c.dep_ in keep for w in c.subtree],key=lambda w:w.i)
    phrase = " ".join(w.text.lower() if w.text.lower().endswith("ing") else w.lemma_.lower()
                      for w in tokens if not w.is_punct)
    for c in t.children:
        if c.text.lower()=="of":
            for w in c.children:
                if w.dep_=="pobj":
                    return phrase+" of "+noun(w)
    return phrase


def roles(v):
    subject = [c for c in v.children if c.dep_ in {"nsubj","nsubjpass"}]
    if not subject and v.dep_=="conj":
        subject = [c for c in v.head.children if c.dep_ in {"nsubj","nsubjpass"}]
    obj = [c for c in v.children if c.dep_=="dobj"]
    if subject and subject[0].dep_=="nsubjpass":
        return [w for c in v.children if c.text=="by" for w in c.children if w.dep_ in {"pobj","pcomp"}],subject
    if v.lemma_=="rely":
        obj = [w for c in v.children if c.text=="on" for w in c.children if w.dep_=="pobj"]
    return subject,obj


def extract(row, doc):
    spans = list(doc.sents)
    for pos,s in enumerate(spans):
        flags = []
        if s.text.rstrip().endswith("?") or re.search(r"\b(if|speculat\w*|unless)\b",s.text,re.I):
            flags.append("conditional")
        if re.search(r"\b(no|not|never|without|fail\w*|cannot|neither|nor|unlikely)\b|n't\b",s.text,re.I):
            flags.append("negation")
        if re.search(r"\b(may|might|could|possibly|hypothesi[sz]e|would|potentially|suggest\w*)\b",s.text,re.I):
            flags.append("uncertain")
        if "…" in s.text or "..." in s.text:
            flags.append("truncated")
        for v in s:
            verb = v.lemma_.lower()
            if v.pos_!="VERB" or verb not in UP|DOWN|USE|MAKE|CHECK:
                continue
            subjects,objects = roles(v)
            if not subjects or not objects:
                continue
            local = flags.copy()
            if re.search(r"\bwhether\b",s.text[:v.idx-s.start_char],re.I):
                local.append("conditional")
            if "negation" in local and re.search(r"\b(but|yet)\b",s.text,re.I):
                clauses = re.split(r"\b(?:but|yet)\b",s.text,flags=re.I)
                if len(clauses)==2 and v.idx-s.start_char<len(clauses[0]) and not re.search(
                        r"\b(no|not|never|without|fail\w*|cannot|neither|nor)\b|n't\b",clauses[0],re.I):
                    local.remove("negation")
            for obj in [objects[0],*objects[0].conjuncts]:
                source,target = noun(subjects[0]),noun(obj)
                if not source or not target:
                    continue
                kind = "use" if verb in USE else "check" if verb in CHECK else "make" if verb in MAKE else "effect"
                if subjects[0].pos_=="PRON" or source in {"study","paper","work","research","article"}:
                    source = row["title"]
                if kind=="effect" and source==row["title"]:
                    continue
                yield dict(id=f"{row['id']}:{pos}:{v.i}:{obj.i}",work=row["id"],source=source,
                           verb=verb,target=target,kind=kind,sign=int(verb in UP)-int(verb in DOWN),
                           flags=local,quote=s.text,context=[x.text for x in spans[max(0,pos-1):pos+2]],
                           offset=[s.start_char,s.end_char],url=row["url"],
                           raw_sha256=sha256(row["abstract"].encode()).hexdigest(),
                           actor_from_title=source==row["title"])
