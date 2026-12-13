"""Small-corpus, inspectable composition from authorized abstract text."""
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "facets"))
from index import CUES, Index, views

RULES = dict(CUES, method=CUES["method"]+r"|propos\w*|framework|technique|introduce\w*|develop\w*|present\w*",
             mechanism=CUES["mechanism"]+r"|reduc\w*|increas\w*|decreas\w*|improv\w*|enables?",
             theory=r"theor\w*|hypothesi[sz]\w*|principle",
             assumption=r"assum\w*|provided that|under the condition",
             design=r"experiment\w*|trial\w*|evaluat\w*|compar\w*|benchmark\w*|control group",
             gap=r"lack\w*|unexplored|unclear|gap\w*|unknown|unresolved|open question|little is known|remains?\b.{0,30}challenge",
             limitation=CUES["limitation"]+r"|struggle\w*|fail\w*|insufficient|limited|difficult\w*|unreliable|bottleneck",
             complement=r"require\w*|need\w*|provide\w*|enable\w*|supply|produc\w*",
             contradiction=r"contradict\w*|inconsistent|conflict\w*|opposite|decreas\w*|increas\w*",
             transfer=r"transfer\w*|domain\w*|generaliz\w*|interdisciplinary|cross-disciplinary")
EFFECT = re.compile(r"\b(increas\w*|decreas\w*|reduc\w*|improv\w*|lower\w*|rais\w*)\s+(?:the )?([\w-]+(?: [\w-]+){0,2})", re.I)
UNCERTAIN = r"\b(may|could|might|possibly|potential\w*|suggest\w*|likely)\b"
NEG = r"\b(not|no|never|cannot|without|failed to)\b"
STOP = set("new study paper results based research approach proposed propose using methods model models method problem work existing present studies different challenges".split())


def atoms(p):
    rec = views(p)[1]
    for i, s in enumerate(rec["sentences"]):
        if not s.strip():
            continue
        tags = ["concept"] + [k for k,v in RULES.items() if re.search(r"\b(?:"+v+r")\b",s,re.I)]
        equations = re.findall(r"\b[A-Za-z]\w*\s*=\s*[-+*/()\w. ^]+",s)
        if equations:
            tags.extend(["equation","structure"])
        effects = [] if re.search(NEG,s,re.I) else [
            (-1 if v.lower().startswith(("decreas","reduc","lower")) else 1,obj.lower())
            for v,obj in EFFECT.findall(s)]
        yield dict(id=f"{p['id']}:{i}",work=p["id"],version=rec["hash"],url=p.get("url"),
                   text=s,context=" ".join(rec["sentences"][max(0,i-1):i+2]),tags=sorted(set(tags)),
                   effects=effects,equations=equations,variables=re.findall(r"\b[a-zA-Z]\b", " ".join(equations)),
                   qualified=bool(re.search(UNCERTAIN,s,re.I)),negated=bool(re.search(NEG,s,re.I)),
                   truncated=s.endswith(("…","...")))


def unique(rows):
    seen = set()
    for p in rows:
        keys = {re.sub(r"\W","",p["title"].casefold()),p.get("url") or p["id"]}
        if p["abstract"] and seen.isdisjoint(keys):
            yield p
            seen.update(keys)


class Discovery:
    def __init__(self, papers, question):
        self.q = question
        self.docs = list(unique(papers))
        self.index = Index(self.docs)
        self.a = [a for p in self.docs for a in atoms(p)]
        v = self.index.vectorizer
        self.x = v.transform([a["text"] for a in self.a])
        self.ctx = v.transform([a["context"] for a in self.a])
        self.rel = ((self.x+ self.ctx) @ v.transform([question]).T).toarray().ravel()/2
        self.links = (self.x @ self.x.T).toarray()
        self.names = v.get_feature_names_out()
        self.terms = [self.keywords(x) for x in self.x]
        self.tags = [set(a["tags"]) for a in self.a]
        self.masks = {k:np.array([k in t for t in self.tags])
                      for k in [*RULES,"equation","concept"]}
        self.masks["context"] = np.ones(len(self.a),bool)

    def keywords(self,x):
        order = sorted(zip(x.indices,x.data),key=lambda z:(-z[1],z[0]))
        return [str(self.names[i]) for i,_ in order if self.names[i] not in STOP]

    def search(self, query, facet, k=5):
        m = self.ctx if facet=="context" else self.x
        scores = (m @ self.index.vectorizer.transform([query]).T).toarray().ravel()
        return [(self.a[i]["id"],float(scores[i])) for i in np.argsort(-scores,kind="stable")
                if self.masks[facet][i] and scores[i]>0][:k]

    def edges(self,i,j):
        left,right = self.tags[i],self.tags[j]
        a,b = self.a[i],self.a[j]
        shared = self.keywords(self.x[i].multiply(self.x[j]))
        if not shared:
            return []
        ops = []
        if "method" in right:
            if "gap" in left:
                ops.append("gap")
            if left & {"constraint","limitation"}:
                ops.append("resolution")
            if "method" in left:
                ops.append("substitution")
        if "mechanism" in right and left & {"problem","gap","mechanism"}:
            ops.append("analogy")
        if re.search(r"\b(need\w*|require\w*)\b",a["text"],re.I) and re.search(
                r"\b(provide\w*|enable\w*|produc\w*|supply)\b",b["text"],re.I):
            ops.append("complement")
        if "structure" in left & right:
            ops.append("structural analogy")
        if any(x==y and s!=t for s,x in a["effects"] for t,y in b["effects"]):
            ops.append("opposed directions")
        return [(op,shared[0]) for op in ops]

    def generate(self,typed=True):
        """Bounded search. Keep every admitted triple including low rankings."""
        def pool(roles):
            return [int(i) for i in np.argsort(-self.rel,kind="stable")
                    if self.tags[i]&roles and self.terms[i] and not self.a[i]["truncated"]][:50]
        needs = pool({"problem","constraint","limitation","gap","structure","mechanism","complement","method"})
        tools = pool({"method","mechanism","structure","complement"})
        checks = pool({"design","finding","method","constraint","mechanism"})
        paths = []
        for j in tools:
            matches = sorted(checks,key=lambda k:-(self.links[j,k]+self.rel[k]))
            for i in needs:
                if self.a[i]["work"]==self.a[j]["work"]:
                    continue
                ops = self.edges(i,j) if typed else [("untyped","")]
                if not ops:
                    continue
                for k in matches:
                    if len({self.a[t]["work"] for t in (i,j,k)})<3:
                        continue
                    if typed and not (self.tags[k]&{"design","finding","constraint"} and self.links[j,k]>0):
                        continue
                    score = self.rel[i]+self.rel[j]+self.rel[k]+self.links[i,j]+self.links[j,k]
                    paths.append((float(score),i,j,k,ops))
                    break
        return sorted(paths,reverse=True)

    def proposal(self,path):
        score,i,j,k,ops = path
        a,b,c = [self.a[t] for t in (i,j,k)]
        joint = self.keywords(self.x[j].multiply(self.x[k]))
        def phrase(t):
            return next((s for s in self.terms[t] if " " in s),self.terms[t][0])
        terms = [phrase(t) for t in (i,j,k)]
        op,bridge = ops[0]
        action = {"substitution":"Replace the first approach with the second",
                  "resolution":"Test the second approach under the first limitation",
                  "gap":"Apply the second approach to the unresolved issue",
                  "opposed directions":"Stratify the opposing effects by the third source's conditions",
                  "structural analogy":"Map the first structure to the second and test invariance",
                  "analogy":"Transfer the second mechanism into the first setting",
                  "complement":"Supply the first requirement from the second source"}.get(op,"Combine the first two approaches")
        hits = [p["id"] for p in self.docs if all(t in p["abstract"].lower() for t in terms[:2])]
        conflicts = [d["id"] for d in self.a if any(x==y and s!=t for s,x in b["effects"] for t,y in d["effects"])]
        return dict(score=score,atoms=[a["id"],b["id"],c["id"]],terms=terms,relations=ops,
                    second_bridge=joint[:2],question=self.q,
                    hypothesis=f"{action} ({terms[0]} / {terms[1]}), using {terms[2]} as a proposed check.",
                    prediction="The transfer improves the stated objective over the stronger single approach on unseen cases.",
                    experiment="Compare control, each component and combination at equal resources. Block by source context. Reject improvement if the paired change is nonpositive.",
                    assumptions=["Shared terms have the same roles and units across contexts.","The third source provides a valid check for this objective."],
                    prior_term_hits=hits,possible_counterevidence=conflicts,
                    unresolved="Source claims, transfer, measurement validity and exact prior art require independent review.")
