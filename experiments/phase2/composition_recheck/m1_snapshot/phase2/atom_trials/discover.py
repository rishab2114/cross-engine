"""Development-only, extractive discovery. No case vocabulary or answer keys."""

from collections import defaultdict
from hashlib import sha256
from binding import slots, evidence
import json
from pathlib import Path
import re
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "facets"))
from index import views, OPTIONS
from alien_control import random_subset_selection

EXTRA = dict(
    theory=r"theor\w*|hypothes\w*|postulat\w*",
    assumption=r"assum\w*|provided that|under the condition",
    equation=r"[A-Za-z]\s*=\s*[^=\s]|equations?",
    design=r"experiments?|randomized|control group|ablation|benchmark\w*|evaluat\w*",
    gap=r"unknown|open question|little is known|unexplored|remains?\b.{0,30}\bchallenge|lack\w*",
    method=r"propos\w*|present\w*|introduc\w*|develop\w*",
    constraint=r"need\w*|depend\w*|costly|expensive|suffer\w*|lack\w*",
    limitation=r"fail\w*|suffer\w*|lack\w*|expensive|poor",
    complement=r"produce\w*|provide\w*|generat\w*|yield\w*|extract\w*|output\w*",
    contradiction=r"contrary|unlike|in contrast|disagree\w*|contradict\w*|no significant",
    applicability=r"transfer\w*|across|generaliz\w*|adapt\w*|domains?",
)
OPS = {
    "analogy": ("problem", "mechanism", "applicability"),
    "complement": ("constraint", "complement", "method"),
    "substitution": ("method", "mechanism", "method"),
    "constraint": ("limitation", "method", "finding"),
    "mathematical": ("structure", "structure", "method"),
    "contradiction": ("finding", "contradiction", "design"),
    "multi": ("problem", "method", "finding"),
    "gap": ("gap", "method", "design"),
}
ACTIONS = dict(
    analogy="transfer the mechanism and check scope",
    complement="test whether the output satisfies the requirement before integration",
    substitution="replace the first method while holding its interface fixed",
    constraint="test the proposed method under the reported limitation",
    mathematical="map variable roles and check units before transferring structure",
    contradiction="vary a shared condition to distinguish conflicting results",
    multi="apply the method to the problem and test the reported outcome",
    gap="test the method on the unresolved question using the evaluation design",
)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def unique(rows, *, legacy=False):
    seen = set()
    for p in rows:
        keys = {
            ("id", str(p["id"])),
            ("title", re.sub(r"\W", "", p["title"].lower())),
            (
                "abstract",
                " ".join(" ".join(p["abstract"]).lower().split())
                if isinstance(p["abstract"], list)
                else " ".join(p["abstract"].lower().split()),
            ),
        }
        if p.get("doi"):
            keys.add(("doi", p["doi"].lower().removeprefix("https://doi.org/")))
        if not legacy:
            # Common titles alone are insufficient evidence of identity.
            keys = {k for k in keys if k[0] != "title"}
        collision = keys & seen
        if legacy:
            seen.update(keys)
        if not collision and p["title"].strip() and all(k[1] for k in keys):
            seen.update(keys)
            yield p


def historical(path):
    rows = []
    for line in open(path):
        x = json.loads(line)
        m = x["metadata"]
        if not re.fullmatch(r"19\d\d|20[01]\d", str(m.get("year"))):
            continue
        rows.append(
            dict(
                id=x["paper_id"],
                year=int(m["year"]),
                doi=m.get("doi"),
                title=x["title"],
                abstract=x["abstract"],
            )
        )
    data = list(unique(sorted(rows, key=lambda p: p["year"]), legacy=True))
    return [p for p in data if p["year"] <= 2016], [p for p in data if p["year"] > 2016]


def extract(p, *, legacy=False):
    _, rec = views({k: p[k] for k in ("id", "abstract", "title")} if legacy else p)
    labels = None if legacy else p.get("pred_labels")
    version = digest(p)
    sentences = rec["sentences"]
    for j, s in enumerate(sentences):
        roles = {k for k, ids in rec["spans"].items() if j in ids}
        roles.update(
            k for k, v in EXTRA.items() if (labels is None or k != "method") and re.search(r"\b(?:" + v + r")\b", s, re.I)
        )
        roles.update(["concept", "context"])
        yield dict(
            work=p["id"],
            year=p.get("year"),
            source=p.get("doi") or p.get("url"),
            version=version,
            **({"supplied_label": labels[j]} if labels is not None else {}),
            position=j,
            text=s,
            context=sentences[max(0, j - 1) : j + 2],
            roles=sorted(roles),
            slots=slots(s),
            variables=re.findall(r"\b[A-Za-z]\b(?=\s*[=<>])|\b\d+(?:\.\d+)?%?", s),
            relations=re.findall(
                r"\b(?:requires?|improves?|reduces?|increases?|produces?|decreases?|depends on|leads to)\b",
                s,
                re.I,
            ),
            uncertainty=re.findall(
                r"\b(?:may|might|could|suggest\w*|possibly|unclear|not|cannot|never|without)\b",
                s,
                re.I,
            ),
        )


class Library:
    def __init__(self, papers, *, legacy=False):
        self.papers = papers
        self.atoms = []
        self.owner = []
        self.roles = defaultdict(list)
        texts, concepts, self.first_atoms = [], [], []
        for i, p in enumerate(papers):
            keywords = "" if legacy else " ".join(p.get("keywords", []))
            concepts.append((p["title"] + " " + keywords).strip())
            start = len(self.atoms)
            self.first_atoms.append(start)
            for a in extract(p, legacy=legacy):
                for r in a["roles"]:
                    self.roles[r].append(len(self.atoms))
                self.owner.append(i)
                self.atoms.append(a)
            if len(self.atoms) == start:
                raise ValueError("Paper has no sentences")
            body = " ".join(a["text"] for a in self.atoms[start:])
            texts.append((p["title"] + " " + body + " " + keywords).strip())
        self.owner = np.array(self.owner)
        self.v = TfidfVectorizer(**OPTIONS)
        self.docs = self.v.fit_transform(texts)
        self.concepts = self.v.transform(concepts)
        self.X = self.v.transform([a["text"] for a in self.atoms])
        self.titles = self.v.transform([p["title"] for p in papers])
        self.terms = self.v.get_feature_names_out()
        self.bindings = {
            k: self.v.transform([" ".join(a["slots"][k]) for a in self.atoms])
            for k in ("output", "need", "input")
        }

    def search(self, q, role, k=5):
        ids = np.array(self.roles[role], dtype=int)
        if not len(ids):
            return []
        matrix = self.X[ids]
        if role == "context":
            matrix = self.v.transform([" ".join(self.atoms[i]["context"]) for i in ids])
        if role == "concept":
            # One representative per work. The score belongs to metadata.
            ids = np.array(self.first_atoms, dtype=int)
            matrix = self.concepts
        scores = (matrix @ self.v.transform([q]).T).toarray().ravel()
        def result(i):
            atom = self.atoms[ids[i]]
            if role == "concept":
                paper = self.papers[i]
                return dict(atom, score_basis="title_and_keywords",
                            title=paper["title"], keywords=paper.get("keywords", []))
            return atom

        return [
            (result(i), float(scores[i]))
            for i in np.argsort(-scores, kind="stable")[:k]
            if scores[i] > 0
        ]

    def bridge(self, i, j):
        shared = self.X[i].multiply(self.X[j]).tocsr()
        return [
            str(self.terms[shared.indices[k]]) for k in np.argsort(-shared.data)[:3]
        ]

    def compose(self, q, graph=False, *, width=4, size=None, seed=13):
        """Open discovery. The budget is per strategy, independent of evaluation."""
        from explore import generate

        return generate(self, q, graph, OPS, width, size, seed)

    def benchmark_compose(self, q, graph):
        """Original restricted Dec 13 comparator for research replay only."""
        score = (self.X @ self.v.transform([q]).T).toarray().ravel()
        candidates = []
        for op, roles in OPS.items():
            pools = [
                np.array(
                    [i for i in self.roles[r] if evidence(self.atoms[i], r)], dtype=int
                )
                for r in roles
            ]
            if any(not len(pool) for pool in pools):
                continue
            paths = [(0.0, [])]
            for pool in pools:
                nxt = []
                for total, path in paths:
                    values = score[pool].copy()
                    if path and graph:
                        edge = (self.X[pool] @ self.X[path[-1]].T).toarray().ravel()
                        if op == "complement":
                            left, right = (
                                ("need", "output")
                                if len(path) == 1
                                else ("output", "input")
                            )
                            edge = (
                                (
                                    self.bindings[right][pool]
                                    @ self.bindings[left][path[-1]].T
                                )
                                .toarray()
                                .ravel()
                            )
                        values += edge
                        values[edge <= 0] = -1
                    used = set(self.owner[path])
                    for pos in np.argsort(-values, kind="stable"):
                        if values[pos] <= 0 or len(used) >= len(path) + 4:
                            break
                        node = int(pool[pos])
                        if self.owner[node] not in used:
                            nxt.append((float(total + values[pos]), path + [node]))
                            used.add(self.owner[node])
                paths = sorted(nxt, reverse=True)[:4]
            for total, path in paths:
                candidates.append(
                    dict(
                        operator=op,
                        roles=roles,
                        path=path,
                        rank_score=total,
                        links=[self.bridge(i, j) for i, j in zip(path, path[1:])],
                        slot_map=[self.atoms[i]["slots"] for i in path]
                        if op == "complement"
                        else None,
                    )
                )
        return sorted(candidates, key=lambda x: -x["rank_score"])

    def select(self, q, dense, *, replay_dec13=False):
        query = self.v.transform([q])
        docs = (self.docs @ query.T).toarray().ravel()
        terms = (self.titles.sign() @ query.sign().T).toarray().ravel()
        scores = (self.X @ query.T).toarray().ravel()
        pools = {
            "keyword": np.argsort(-terms, kind="stable")[:3],
            "rag": np.argsort(-docs, kind="stable")[:3],
            "bge": np.argsort(-dense, kind="stable")[:3],
            "alien_random": random_subset_selection(
                list(range(len(docs))), min(3, len(docs)), 13
            ),
        }
        result = {"standalone": []}
        for arm, ids in pools.items():
            path = []
            for i in ids:
                nodes = np.flatnonzero(self.owner == i)
                path.append(int(nodes[scores[nodes].argmax()]))
            result[arm] = [dict(operator="open", path=path)]
        for arm in ["free", "typed"]:
            compose = self.benchmark_compose if replay_dec13 else self.compose
            result[arm] = compose(q, arm == "typed")
        return result
