"""Independent text, role, structural and response views. No eligibility threshold."""

import re
from fractions import Fraction
from itertools import permutations

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

from representation import Inventory, cached


def roles(t):
    if t.kind == "balance":
        return [("state", t.output), ("inflow", t.inputs[0]), ("outflow", t.inputs[1])]
    if t.kind == "feedback":
        return [("state", t.output), ("reference", t.inputs[0])]
    return [("input", t.inputs[0]), ("output", t.output)]


def relations(t):
    """Signed adjacency between variable roles, including state persistence."""
    if t.kind == "balance":
        return np.array([[1, 0, 0], [1, 0, 0], [-1, 0, 0]], float)
    if t.kind == "feedback":
        gain = float(Fraction(t.parameters["gain"]))
        return np.array([[np.sign(1 - gain), 0], [np.sign(gain), 0]])
    sign = {"increase": 1, "decrease": -1}.get(t.operation, 0)
    if t.kind == "affine":
        sign = np.sign(float(Fraction(t.parameters["gain"])))
    return np.array([[0, sign], [0, 0]], float)


def probe(t):
    """Canonical numerical probe only. Magnitudes across units cannot establish transfer."""
    if t.kind == "affine":
        return [
            float(Fraction(t.parameters["gain"])) * x + float(t.parameters["offset"])
            for x in (-1, 0, 1)
        ]
    if t.kind == "feedback":
        return [1 - (1 - float(Fraction(t.parameters["gain"]))) ** i for i in (1, 2, 3)]
    return None


def align(a, b):
    left, right = roles(a), roles(b)
    A, B = relations(a), relations(b)
    n = max(len(left), len(right))
    # Exact permutation search for small relations with dummy roles. Squared
    # relational distortion restricted to bijections, not relaxed optimal transport.
    a0, b0 = (np.pad(m, ((0, n - len(m)), (0, n - len(m)))) for m in (A, B))
    alternatives = []
    for p in permutations(range(n)):
        mismatch = float(np.mean((a0 - b0[np.ix_(p, p)]) ** 2))
        mapping = [
            {"left_role": r, "left": x, "right_role": right[j][0], "right": right[j][1]}
            for (r, x), j in zip(left, p)
            if j < len(right)
        ]
        role_loss = n - sum(row["left_role"] == row["right_role"] for row in mapping)
        alternatives.append(
            {"mapping": mapping, "distortion": mismatch, "role_loss": role_loss}
        )
    alternatives.sort(key=lambda row: (row["role_loss"], row["distortion"]))
    flags = []
    for field in (
        "kind",
        "conditions",
        "assumptions",
        "input_unit",
        "output_unit",
        "parameters",
        "operation",
    ):
        if getattr(a, field) != getattr(b, field):
            flags.append(field)
    if not A.any() or not B.any():
        flags.append("incomplete relation")
    pa, pb = probe(a), probe(b)
    distance = (
        float(np.linalg.norm(np.subtract(pa, pb)))
        if a.kind == b.kind and pa and pb
        else None
    )
    return dict(
        left=a.key,
        right=b.key,
        **alternatives[0],
        alternatives=alternatives[1:],
        differences=flags,
        probe_distance=distance,
        status="inferred analogy only",
        unresolved=["objective", "causal validity", "transfer scope"],
    )


def fields(inv):
    yield from getattr(inv, "canonical_fields", ())
    for key, s in inv.spans.items():
        yield "atom", key, s.text
        yield "context", key, " ".join(s.context)
        for role in s.roles:
            if role not in ("context", "atom"):
                yield role, key, s.text
    for key, t in inv.transforms.items():
        yield "inputs", key, " ".join(t.inputs)
        if len(t.inputs) > 1:
            for role, value in roles(t)[1:]:
                yield role, key, value
        yield "output", key, t.output
        yield "operation", key, t.operation
        yield "state", key, t.state or ""
        yield "parameters", key, " ".join(f"{k} {v}" for k, v in t.parameters.items())
        yield "uncertainty", key, " ".join(t.uncertainty)
        yield "functional_roles", key, " ".join(r for r, _ in roles(t))
        yield "scope", key, " ".join((*t.conditions, *t.assumptions))
        yield "transformation", key, " ".join([*t.inputs, t.operation, t.output])


class Search:
    def __init__(self, inv: Inventory, encoder=None, cache=None):
        self.inv, self.encoder, self.cache = inv, encoder, cache
        self.rows = [row for row in fields(inv) if row[2].strip()]
        self.texts = sorted({s for _, _, s in self.rows})
        self.ids = {s: i for i, s in enumerate(self.texts)}
        self.v = TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", ngram_range=(1, 2))
        self.X = self.v.fit_transform(self.texts)
        self.bm = BM25Okapi([re.findall(r"\w+", t.lower()) for t in self.texts])
        self.E = cached(self.texts, encoder, cache) if encoder else None

    def query(self, question, limit=5):
        if not question.strip() or limit < 1:
            raise ValueError("Provide a question and positive limit")
        scores = {
            "lexical": (self.X @ self.v.transform([question]).T).toarray().ravel(),
            "bm25": self.bm.get_scores(re.findall(r"\w+", question.lower())),
        }
        if self.E is not None:
            scores["dense"] = self.E @ cached([question], self.encoder, self.cache)[0]
        result = {}
        for name, values in scores.items():
            pools = {}
            for role, key, s in self.rows:
                pools.setdefault(role, []).append(
                    {"id": key, "score": float(values[self.ids[s]])}
                )
            result[name] = {
                k: sorted(v, key=lambda h: (-h["score"], h["id"]))[:limit]
                for k, v in pools.items()
            }
        return result

    def analogies(self, key, limit=5):
        src = self.inv.transforms[key]
        rows = [align(src, t) for k, t in self.inv.transforms.items() if k != key]
        return sorted(
            rows,
            key=lambda r: (
                "incomplete relation" in r["differences"],
                r["role_loss"],
                r["distortion"],
                len(r["differences"]),
                r["right"],
            ),
        )[:limit]


def rank_bridges(index, proposals):
    """Score each hypothesized port binding without changing its evidence status."""
    scores = {}
    for p in proposals:
        if not p.get("links"):
            continue
        values = []
        for link in p["links"]:
            i, j = [index.ids[link[k]] for k in ("output", "input")]
            view = {"lexical": float(index.X[i].multiply(index.X[j]).sum())}
            if index.E is not None:
                view["dense"] = float(index.E[i] @ index.E[j])
            values.append(view)
        p["bridge_scores"] = values
        for name in values[0]:
            scores.setdefault(name, []).append(
                {"id": p["id"], "min_similarity": min(row[name] for row in values)}
            )
    return {
        k: sorted(v, key=lambda x: (-x["min_similarity"], x["id"]))
        for k, v in scores.items()
    }
