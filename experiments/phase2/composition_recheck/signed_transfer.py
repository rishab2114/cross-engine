"""Development-only signed paths over the complete Phase 2B atom inventory."""

import csv
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np

from atom_refs import inventory

# Clause templates are post hoc, restricted to explicit comparative language.
TERM = r"[a-z]+(?: [a-z]+){0,4}?"
RULES = [
    (
        rf"\beffect of ({TERM}) on ({TERM}) is (?:found to be )?(negative|positive)\b",
        None,
    ),
    (
        rf"\b(?:higher|increased) ({TERM}) (?:raises?|leads? to greater) ({TERM})(?= confirming|[.,;]|$)",
        1,
    ),
    (rf"^(?:a |an |the )?({TERM}) reduces ({TERM})(?= and |[.,;]|$)", -1),
]


def extract(a):
    text = a["span"].lower().strip()
    if re.search(r"\b(no|not|might|may|whether|would|could|if|never)\b", text):
        return None
    for pattern, sign in RULES:
        m = re.search(pattern, text)
        if m:
            x, y = m.group(1, 2)
            return dict(
                uid=a["uid"],
                work=a["work"],
                x=x,
                y=y,
                sign=sign or (-1 if m[3] == "negative" else 1),
                clause=a["span"][m.start() : m.end()],
                conditions="unresolved",
                status="inferred from wording",
            )


def chains(edges):
    return [
        dict(
            support=[a["uid"], b["uid"]],
            path=[a["x"], a["y"], b["y"]],
            sign=a["sign"] * b["sign"],
            status="speculative",
            assumptions=[
                "comparable measures",
                "lag order",
                "stable populations",
                "no confounding",
            ],
        )
        for a, b in itertools.permutations(edges, 2)
        if a["work"] != b["work"] and a["y"] == b["x"]
    ]


def forecast(y, signs):
    # u[t] is the absolute error of an expanding AR(1) forecast issued before t.
    # Predict y[t+1] from y[t] and u[t], with no future regressors.
    def fit(X, z):
        return np.linalg.lstsq(X, z, rcond=None)[0]

    def lagged(z):
        return np.column_stack([np.ones(len(z)), z])

    u = np.full(len(y), np.nan)
    for t in range(21, len(y)):
        u[t] = abs(y[t] - np.array([1, y[t - 1]]) @ fit(lagged(y[: t - 1]), y[1:t]))
    rows = []
    for t in range(99, len(y) - 1):
        X = lagged(y[21:t])
        z = y[22 : t + 1]
        v = u[21:t]
        nextrow = np.array([1, y[t]])
        ar = nextrow @ fit(X, z)
        a = fit(lagged(y[20:t]), u[21 : t + 1])[1]
        b = fit(np.column_stack([X, v]), z)[-1]
        resid = u[t] - nextrow @ fit(X, v)
        signed = b if np.sign(b) == signs[1] else 0
        # Separate test of the forward leg, versus a constant uncertainty forecast.
        unext = u[21 : t + 1].mean()
        slope = a if np.sign(a) == signs[0] else 0
        shifted = unext + slope * (y[t] - y[20:t].mean())
        rows.append(
            dict(
                t=t + 1,
                y=y[t + 1],
                ar=ar,
                persistence=y[t],
                unrestricted=ar + b * resid,
                reverse_only=ar + signed * resid,
                joint=ar + signed * resid if slope else ar,
                a=a,
                b=b,
                u=u[t + 1],
                constant=unext,
                recent=u[t],
                error_ar=max(0.0, np.array([1, u[t]]) @ fit(lagged(v), u[22 : t + 1])),
                forward=max(0.0, shifted),
            )
        )
    return rows


def summary(rows):
    def score(field, truth, baseline):
        losses = np.array([abs(r[field] - r[truth]) for r in rows])
        delta = losses - np.array([abs(r[baseline] - r[truth]) for r in rows])
        n = len(rows)
        starts = np.random.default_rng(71).integers(n, size=(4000, (n + 7) // 8))
        indices = ((starts[:, :, None] + np.arange(8)) % n).reshape(4000, -1)[:, :n]
        return dict(
            mae=float(losses.mean()),
            delta=float(delta.mean()),
            block95=np.quantile(delta[indices].mean(1), [0.025, 0.975]).tolist(),
        )

    return dict(
        origins=len(rows),
        positive_forward=sum(int(r["a"] > 0) for r in rows),
        negative_reverse=sum(int(r["b"] < 0) for r in rows),
        inflation={
            k: score(k, "y", "ar")
            for k in ("ar", "persistence", "unrestricted", "reverse_only", "joint")
        },
        forward_vs_error_ar=score("forward", "u", "error_ar"),
        uncertainty={
            k: score(k, "u", "constant")
            for k in ("constant", "forward", "recent", "error_ar")
        },
    )


def execute(path):
    raw = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if blob != "25175f7f706edeabe68d9791da0700fb60c93dbe":
        raise ValueError("macrodata blob mismatch " + blob)
    data = list(csv.DictReader(raw.decode().splitlines()))
    y = np.array([float(r["infl"]) for r in data[1:]])  # omit undefined initial growth
    atoms = inventory()
    edges = [e for a in atoms.values() if (e := extract(a))]
    paths = chains(edges)
    byid = {e["uid"]: e for e in edges}
    eligible = [
        p
        for p in paths
        if p["path"] == ["inflation", "inflation uncertainty", "inflation"]
    ]
    if len(eligible) != 1:
        raise ValueError("expected one supported path shape for the US proxy adapter")
    signs = [byid[k]["sign"] for k in eligible[0]["support"]]
    rows = forecast(y, signs)
    return dict(
        blob=blob,
        atoms=len(atoms),
        edges=edges,
        paths=paths,
        signs=signs,
        metrics=summary(rows),
    ), rows


if __name__ == "__main__":
    result, rows = execute(Path(sys.argv[1]))
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=False)
    (out / "signed.json").write_text(json.dumps(result, indent=2))
    (out / "predictions.json").write_text(json.dumps(rows))
    print(result["metrics"])
